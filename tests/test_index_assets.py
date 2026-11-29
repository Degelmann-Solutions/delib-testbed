"""The account of the Indexpolice on two indices, the switch of its index and the election of
its index arm (``docs/core.md``, "The assets of an account: funds and indices"; the
Indexpolice's ``technical-notes.md``, "Two indices, the switch of the index and the
election").

The account of an *Indexjahr* follows the indices of ``index_parts(k)``: the first index, or
the index ``index_id_next`` from the switch month ``index_switch_m`` on, and, where
``index_id2`` names one and ``index_share2`` is above 0, a second index with that share. Each
part is its share of the base and is credited at the rate of its own index; the credit is the
sum of the parts. The election of the index arm starts from ``elect_w_init`` on a point in
force and is elected in the steps of ``elect_step``. The values ``cap_quote``,
``quote_mth_pos`` and ``quote_min_return`` of the list ``payoff_form`` raise where a formula
reads the form. The oracle runs a working copy of the core and the product, run against run,
never against a stored number:

- *Two indices at 50 % each*, in the Cap and in the *Partizipationsquote* design: the credit
  of every year is the sum of the parts, each recomputed in the test from the monthly returns,
  the caps and the quotes of the shipped index tables; the account rolls forward with it;
  every check is true.
- *A switch of the index* at the index date of policy year 6: the years before it credit as
  shipped, the years from it on at the rate of the new index; a switch inside an *Indexjahr*
  raises.
- *An election from elect_w_init* on a point in force, in quarters: its first projected year
  elects the stated share and the years after it the path; a share off the steps raises.
- *Without a fixture nothing:* every shipped point follows one index with the whole account,
  switches nothing and elects its path.

The values of the fixtures are settings of this test; the tests read shipped points and
change a working copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

INDEX = "indexpolice"
POINTS = sorted(read_points(PRODUCTS_DIR / INDEX)[1])
CHECKS = ("check_av_roll_fwd", "check_index_credit", "check_lock_in", "check_net_cf",
          "check_pols_roll_fwd", "check_surplus_alloc")
SECOND = "houseidx_vol5"
# Two indices on point 1 (Cap design) and point 2 (Partizipationsquote design), both on
# eqidx_vol17 as shipped; a switch on point 4 at the index date of policy year 6 (policy month
# 61), one inside an Indexjahr on point 5; the election on point 8 (in force at the
# anniversary of policy year 9), one off its steps on point 13; a form of the list that no
# formula computes on point 11.
TWO_CAP, TWO_QUOTE, SWITCHED, INSIDE, ELECTED, OFF_STEP, FORM = 1, 2, 4, 5, 8, 13, 11
SWITCH_YEAR = 5
ELECTED_SHARE = "0.5"
FIXTURES = {
    TWO_CAP: {"index_id2": SECOND, "index_share2": "0.5"},
    TWO_QUOTE: {"index_id2": SECOND, "index_share2": "0.5"},
    SWITCHED: {"index_id_next": SECOND, "index_switch_m": str(12 * SWITCH_YEAR + 1)},
    INSIDE: {"index_id_next": SECOND, "index_switch_m": str(12 * SWITCH_YEAR + 2)},
    ELECTED: {"elect_w_init": ELECTED_SHARE, "elect_step": "0.25"},
    OFF_STEP: {"elect_w_init": "0.3", "elect_step": "0.25"},
    FORM: {"payoff_form": "cap_quote"},
}


def index_tables():
    """The monthly returns and the caps and quotes of the shipped index tables, by
    ``(index_id, t)``, read from the files, not through the model."""
    with open(PRODUCTS_DIR / INDEX / "index_return_table.csv", newline="",
              encoding="utf-8") as f:
        returns = {(row["index_id"], int(row["t"])):
                   [float(row["m%02d" % m]) for m in range(1, 13)] for row in csv.DictReader(f)}
    with open(PRODUCTS_DIR / INDEX / "index_param_table.csv", newline="",
              encoding="utf-8") as f:
        params = {(row["index_id"], int(row["t"])): (float(row["cap"]), float(row["quote"]))
                  for row in csv.DictReader(f)}
    return returns, params


RETURNS, PARAMS = index_tables()


def rate_of(key, k, form):
    """The *Indexrendite* of index ``key`` in year k, from the tables: the floored sum of the
    capped months in the Cap design, the floored quote times the compounded year otherwise."""
    cap, quote = PARAMS[(key, k)]
    if form == "quote":
        year = 1.0
        for r in RETURNS[(key, k)]:
            year = year * (1.0 + r)
        return max(quote * (year - 1.0), 0.0)
    return max(sum(min(r, cap) for r in RETURNS[(key, k)]), 0.0)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(INDEX).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-assets"), INDEX)
    for point_id, values in FIXTURES.items():
        edit_point(folder, point_id, **values)
    model = mx.read_model(folder / MODELS[INDEX], name="IndexAssetsFixture")
    yield model.Projection
    model.close()


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_the_account_follows_one_index_and_its_path(shipped, point_id):
    item = shipped[point_id]
    assert item.index_id2() == "-" and item.index_share2() == 0.0
    assert item.index_id_changes() == ()
    assert item.elect_step() == 0.0
    table = item.data.election_table_dict_of(
        item.table_generation(item.data.election_table_generations()))["w"]
    for k in range(item.k_start(), item.acc_len_y()):
        assert item.index_parts(k) == ((item.index_id(), 1.0),)
        assert item.index_id_year(k) == item.index_id()
        assert item.index_part_base_pp(k, 0) == item.index_base_pp(k)
        assert item.index_credit_part_pp(k, 0) == item.index_credit_pp(k)
        assert item.elect_index(k) == float(table[(item.elect_id(), k)])


@pytest.mark.parametrize("point_id", [TWO_CAP, TWO_QUOTE])
def test_on_two_indices_the_credit_is_the_sum_of_the_parts(changed, shipped, point_id):
    item, origin = changed[point_id], shipped[point_id]
    form = item.payoff_form()
    first = item.index_id()
    for k in range(item.k_start(), item.acc_len_y()):
        assert item.index_parts(k) == ((first, 0.5), (SECOND, 0.5))
        base = item.index_base_pp(k)
        parts = [item.index_credit_part_pp(k, i) for i in range(2)]
        assert item.index_part_base_pp(k, 0) + item.index_part_base_pp(k, 1) \
            == pytest.approx(base, rel=1e-15)
        w = item.elect_index(k)
        expected = [rate_of(first, k, form) * w * 0.5 * base,
                    rate_of(SECOND, k, form) * w * 0.5 * base]
        assert parts == pytest.approx(expected, rel=1e-12, abs=1e-12), k
        assert item.index_credit_pp(k) == pytest.approx(sum(expected), rel=1e-12, abs=1e-12)
        assert item.av_pp(k + 1) == pytest.approx(
            item.av_pp_at(k, "AFT_GUAR") + item.index_credit_pp(k) + item.surplus_credit_pp(k),
            rel=1e-15)
        assert item.index_credit_rate_of(first, k) == origin.index_credit_rate(k)
    assert any(item.index_credit_pp(k) != origin.index_credit_pp(k)
               for k in range(item.k_start(), item.acc_len_y()))
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_switch_at_an_index_date_credits_the_new_index_from_its_year_on(changed, shipped):
    item, origin = changed[SWITCHED], shipped[SWITCHED]
    first = item.index_id()
    assert item.index_id_changes() == ((12 * SWITCH_YEAR + 1, SECOND),)
    for k in range(item.k_start(), item.acc_len_y()):
        key = first if k < SWITCH_YEAR else SECOND
        assert item.index_id_year(k) == key and item.index_parts(k) == ((key, 1.0),)
        assert item.index_credit_rate(k) == pytest.approx(rate_of(key, k, "cap"),
                                                          rel=1e-12, abs=1e-15)
        if k < SWITCH_YEAR:
            assert item.index_credit_pp(k) == origin.index_credit_pp(k)
            assert item.av_pp(k + 1) == origin.av_pp(k + 1)
        else:
            assert item.index_cap(k) == origin.index_cap_of(SECOND, k)
    assert all(getattr(item, check)() for check in CHECKS)


def test_an_election_starts_from_elect_w_init_in_its_steps(changed, shipped):
    item, origin = changed[ELECTED], shipped[ELECTED]
    k = item.k_start()
    assert not item.is_new_business()
    assert item.elect_index(k) == float(ELECTED_SHARE) != origin.elect_index(k)
    assert item.surplus_credit_pp(k) == pytest.approx(
        (1.0 - float(ELECTED_SHARE)) * item.surplus_rate(k) * item.index_base_pp(k), rel=1e-15)
    assert item.index_credit_pp(k) == pytest.approx(
        item.index_credit_rate(k) * float(ELECTED_SHARE) * item.index_base_pp(k), rel=1e-15)
    for later in range(k + 1, item.acc_len_y()):
        assert item.elect_index(later) == origin.elect_index(later)
    assert all(getattr(item, check)() for check in CHECKS)


@pytest.mark.parametrize("point_id, word", [(INSIDE, "index_switch_m"),
                                            (OFF_STEP, "elect_step"),
                                            (FORM, "payoff_form 'cap_quote'")])
def test_a_switch_inside_an_indexjahr_an_election_off_its_steps_and_a_new_form_raise(
        changed, point_id, word):
    with pytest.raises(Exception) as raised:
        changed[point_id].index_credit_pp(changed[point_id].k_start())
    assert "ValueError" in str(raised.value) and word in str(raised.value), point_id
