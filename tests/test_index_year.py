"""The *Indexjahr* of the Indexpolice and a point in force inside it (``docs/core.md``, "The
Indexjahr and the year begun of the Indexpolice"; the Indexpolice's ``technical-notes.md``,
"The Indexjahr and the year begun").

The *Indexjahr* begins in the calendar month ``index_month``; the account of the tariff is
annual on the policy year, so the *Indexjahr* runs with it, and an *Indexjahr* off it raises.
A point in force inside a policy year brings the months of the *Indexjahr* elapsed
(``index_m_elapsed_init``), its return so far (``index_ytd_return_init``) and the premiums
credited since the index date (``av_prem_ytd_pp_init``); its account, its shadow account and
its checks open in the valuation month, at the count of that month, with the balance the
point states, and the year's premium, paid at the anniversary before, is not charged again.
The oracle runs a working copy of the core and the product, run against run, never against a
stored number:

- *A fixture point in the fifth month of an Indexjahr* (four months elapsed), with a return
  so far and premiums since the index date, in the Cap design and in the
  *Partizipationsquote* design: the credit at the end of the *Indexjahr* follows from the
  return so far, the returns of the months to come read off the shipped point of the same
  index, the election and the account less the premiums since the index date; every check is
  true.
- *A point that states another Indexjahr*, off the policy year or with months elapsed that
  disagree with its clock, raises ``ValueError``.
- *Without a fixture nothing:* on every shipped point the *Indexjahr* runs with the policy
  year, no month of it has elapsed, the base is the opening balance and the annual quantities
  are weighted at the anniversary.

The values of the fixtures are settings of this test; the tests read shipped points and
change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import (INDEX_YEAR_POINTS, MODELS, PRODUCTS_DIR, edit_point, product_copy,
                     read_points, set_points)

INDEX = "indexpolice"
POINTS = sorted(read_points(PRODUCTS_DIR / INDEX)[1])
CHECKS = ("check_av_roll_fwd", "check_index_credit", "check_lock_in", "check_net_cf",
          "check_pols_roll_fwd", "check_surplus_alloc")
# The fixture points: point 8 (Cap design, in force at the anniversary of policy year 9) moved
# four months into that year, point 2 (Partizipationsquote design, new business) put in force
# four months into policy year 3; the elapsed months, the return so far and the premiums
# credited since the index date of each, and its balances where it was new business.
ELAPSED = 4
CAP, QUOTE, OFF, DISAGREE = 8, 2, 23, 13
FIXTURES = {
    CAP: {"duration_m_init": "100", "index_m_elapsed_init": str(ELAPSED),
          "index_ytd_return_init": "0.02", "av_prem_ytd_pp_init": "5000.0"},
    QUOTE: {"duration_m_init": "28", "issue_year": "2025",
            "index_m_elapsed_init": str(ELAPSED), "index_ytd_return_init": "0.05",
            "av_prem_ytd_pp_init": "2000.0", "av_pp_init": "7000.0",
            "prem_cum_pp_init": "7200.0", "lockin_pp_init": "100.0"},
}


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(INDEX).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-year"), INDEX)
    for point_id, values in FIXTURES.items():
        edit_point(folder, point_id, **values)
    set_points(folder, {OFF: INDEX_YEAR_POINTS[OFF], 16: INDEX_YEAR_POINTS[16]})
    edit_point(folder, DISAGREE, duration_m_init="52", index_m_elapsed_init="3")
    model = mx.read_model(folder / MODELS[INDEX], name="IndexYearFixture")
    yield model.Projection
    model.close()


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_the_indexjahr_runs_with_the_policy_year(shipped, point_id):
    item = shipped[point_id]
    assert item.index_month() == item.issue_month() == 1
    assert item.index_year_offset_m() == 0 and item.index_m_elapsed_init() == 0
    assert item.t_start() == 12 * item.k_start()
    assert [item.index_year_month(t) for t in range(item.t_start(), item.t_start() + 24)] \
        == list(range(1, 13)) * 2
    for k in range(item.k_start(), item.acc_len_y()):
        assert not item.index_year_begun(k)
        assert item.index_months_open(k) == tuple(range(1, 13))
        assert item.index_base_pp(k) == item.av_pp(k)
        assert item.period_open_mth(k) == 12 * k
        assert item.pols_year_open(k) == item.pols_if(12 * k)


@pytest.mark.parametrize("point_id", [CAP, QUOTE])
def test_a_point_in_the_fifth_month_of_an_indexjahr_opens_in_the_valuation_month(
        changed, point_id):
    item = changed[point_id]
    start, k = item.t_start(), item.k_start()
    assert start == 12 * k + ELAPSED and item.index_year_month(start) == ELAPSED + 1
    assert item.index_m_elapsed_init() == ELAPSED and item.index_year_begun(k)
    assert not item.index_year_begun(k + 1)
    assert item.period_open_mth(k) == start and item.period_open_mth(k + 1) == 12 * (k + 1)
    assert item.pols_year_open(k) == item.pols_if(start) == item.pols_if_init()
    assert item.av_pp(k) == item.av_pp_init()
    assert item.av(k) == item.av_pp_init() * item.pols_if_init()
    assert item.av_min_pp(k) == item.av_pp_init()
    assert item.prem_pp(k) == 0.0 and item.prem_to_av_pp(k) == 0.0
    assert item.av_pp_at(k, "AFT_PREM") == item.av_pp_init()
    assert all(item.premiums(t) == 0.0 for t in range(start, 12 * (k + 1)))
    assert item.premiums(12 * (k + 1)) > 0.0
    assert item.prem_gross_cum_pp(k + 1) == item.prem_cum_pp_init()
    assert item.credit_cum_pp(k) == item.lockin_pp_init()
    assert all(getattr(item, check)() for check in CHECKS)


def test_the_credit_of_the_indexjahr_begun_follows_from_its_return_so_far_cap(changed,
                                                                             shipped):
    item, origin = changed[CAP], shipped[CAP]
    k = item.k_start()
    assert item.index_months_open(k) == tuple(range(ELAPSED + 1, 13))
    ytd = float(FIXTURES[CAP]["index_ytd_return_init"])
    rate = max(ytd + sum(origin.index_return_capped(k, m) for m in range(ELAPSED + 1, 13)),
               0.0)
    base = item.av_pp_init() - float(FIXTURES[CAP]["av_prem_ytd_pp_init"])
    assert item.index_base_pp(k) == pytest.approx(base, rel=1e-15)
    assert item.index_credit_rate(k) == pytest.approx(rate, rel=1e-12, abs=1e-15)
    assert item.index_credit_pp(k) == pytest.approx(rate * origin.elect_index(k) * base,
                                                    rel=1e-12, abs=1e-12)
    assert item.av_pp(k + 1) == pytest.approx(
        item.av_pp_at(k, "AFT_GUAR") + item.index_credit_pp(k) + item.surplus_credit_pp(k),
        rel=1e-15)
    assert item.index_base_pp(k + 1) == item.av_pp(k + 1)
    for later in range(k + 1, item.acc_len_y()):
        assert item.index_sum(later) == origin.index_sum(later), later


def test_the_credit_of_the_indexjahr_begun_follows_from_its_return_so_far_quote(changed,
                                                                               shipped):
    item, origin = changed[QUOTE], shipped[QUOTE]
    k = item.k_start()
    assert item.payoff_form() == "quote"
    ytd = float(FIXTURES[QUOTE]["index_ytd_return_init"])
    year = 1.0 + ytd
    for m in range(ELAPSED + 1, 13):
        year = year * (1.0 + origin.index_return(k, m))
    rate = max(origin.index_quote(k) * (year - 1.0), 0.0)
    base = item.av_pp_init() - float(FIXTURES[QUOTE]["av_prem_ytd_pp_init"])
    assert rate > 0.0
    assert item.index_base_pp(k) == pytest.approx(base, rel=1e-15)
    assert item.index_credit_pp(k) == pytest.approx(rate * origin.elect_index(k) * base,
                                                    rel=1e-12)
    assert item.credit_cum_pp(k + 1) == pytest.approx(
        item.lockin_pp_init() + item.index_credit_pp(k) + item.surplus_credit_pp(k),
        rel=1e-15)


@pytest.mark.parametrize("point_id, word", [(OFF, "Indexjahr begins"), (16, "Indexjahr begins"),
                                            (DISAGREE, "index_m_elapsed_init")])
def test_an_indexjahr_off_the_policy_year_or_off_the_clock_raises(changed, point_id, word):
    with pytest.raises(Exception) as raised:
        changed[point_id].index_credit_pp(changed[point_id].k_start())
    assert "ValueError" in str(raised.value) and word in str(raised.value), point_id
