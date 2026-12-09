"""The *Indexjahr* of the Indexpolice, its index date inside the policy year and a point in
force inside it (``docs/core.md``, "The Indexjahr and the year begun of the Indexpolice"; the
Indexpolice's ``technical-notes.md``, "The Indexjahr and the year begun").

The *Indexjahr* begins in the calendar month ``index_month``, ``index_year_offset_m()``
months after the policy anniversary. Off the policy year the annual account splits each
policy year at its index date: the charge and the guaranteed interest of the year pro rata on
the months before it and from it on, the base of the *Indexjahr* struck on the balance at the
index date, the credit in the month the *Indexjahr* ends, the month before the next index
date. A point in force inside an *Indexjahr* brings the months elapsed
(``index_m_elapsed_init``), its return so far (``index_ytd_return_init``) and the premiums
credited since the index date (``av_prem_ytd_pp_init``); its account, its shadow account and
its checks open in the valuation month, at the count of that month, with the balance the
point states. The oracle runs a working copy of the core and the product, run against run,
never against a stored number:

- *A fixture point in the fifth month of an Indexjahr on the policy year* (four months
  elapsed), in the Cap design and in the *Partizipationsquote* design: the credit at the end
  of the *Indexjahr* follows from the return so far, the returns of the months to come read
  off the shipped point of the same index, the election and the account less the premiums
  since the index date; every check is true.
- *A fixture point with its index date five months after the anniversary,* in the Cap design
  and in the *Partizipationsquote* design: the credit of each *Indexjahr* falls in the month
  before the next index date, its return is that of the twelve months of the *Indexjahr* in
  the shipped index table, its base the balance at the index date it began on, without the
  premiums paid since; every check is true. A point in force at an anniversary inside such
  an *Indexjahr* and the schema point that stated an issue in July compute with every check
  true; a point that computes on the policy year computes as shipped.
- *A point whose months elapsed disagree with its clock* raises ``ValueError``.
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
CAP, QUOTE, DISAGREE = 8, 2, 13
FIXTURES = {
    CAP: {"duration_m_init": "100", "index_m_elapsed_init": str(ELAPSED),
          "index_ytd_return_init": "0.02", "av_prem_ytd_pp_init": "5000.0"},
    QUOTE: {"duration_m_init": "28", "issue_year": "2025",
            "index_m_elapsed_init": str(ELAPSED), "index_ytd_return_init": "0.05",
            "av_prem_ytd_pp_init": "2000.0", "av_pp_init": "7000.0",
            "prem_cum_pp_init": "7200.0", "lockin_pp_init": "100.0"},
}
# The index date five months after the anniversary (the calendar month 6 on a January issue):
# point 1 (Cap design) and point 15 (Partizipationsquote design), both new business; point 21
# (Cap design, in force at the anniversary of policy year 9), whose Indexjahr begun has run
# seven months at the valuation date, with its return so far and the premiums since.
OFFSET = 5
OFF_CAP, OFF_QUOTE, OFF_BEGUN, ON_YEAR = 1, 15, 21, 3
OFF_FIXTURES = {
    OFF_CAP: {"index_month": str(1 + OFFSET)},
    OFF_QUOTE: {"index_month": str(1 + OFFSET)},
    OFF_BEGUN: {"index_month": str(1 + OFFSET), "index_m_elapsed_init": str(12 - OFFSET),
                "index_ytd_return_init": "0.01", "av_prem_ytd_pp_init": "2000.0"},
}
SCHEMA_OFF, SCHEMA_DISAGREE = 16, 23


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(INDEX).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-year"), INDEX)
    for point_id, values in {**FIXTURES, **OFF_FIXTURES}.items():
        edit_point(folder, point_id, **values)
    set_points(folder, {SCHEMA_DISAGREE: INDEX_YEAR_POINTS[SCHEMA_DISAGREE],
                        SCHEMA_OFF: INDEX_YEAR_POINTS[SCHEMA_OFF]})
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
    assert item.index_year_first() == item.k_start()
    assert item.index_years() == tuple(range(item.k_start(), item.acc_len_y()))
    for k in range(item.k_start(), item.acc_len_y()):
        assert not item.index_year_begun(k)
        assert item.index_months_open(k) == tuple(range(1, 13))
        assert item.index_base_pp(k) == item.av_pp(k) == item.av_pp_at(k, "AT_INDEX")
        assert item.period_open_mth(k) == 12 * k
        assert item.pols_year_open(k) == item.pols_if(12 * k)
        assert item.index_date_mth(k) == 12 * k and item.index_credit_mth(k) == 12 * k + 11
        assert item.index_years_in(k) == (k,) and item.index_split_share(k) == 0.0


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


@pytest.mark.parametrize("point_id", [OFF_CAP, OFF_QUOTE])
def test_off_the_policy_year_the_credit_falls_in_the_month_before_the_index_date(
        changed, shipped, point_id):
    item, origin = changed[point_id], shipped[point_id]
    n = item.acc_len_y()
    assert item.index_year_offset_m() == OFFSET and item.is_new_business()
    assert item.index_year_first() == 0 and item.index_years() == tuple(range(n))
    assert [item.index_year_month(t) for t in range(12, 24)] \
        == list(range(13 - OFFSET, 13)) + list(range(1, 13 - OFFSET))
    credited = 0
    for j in range(n - 1):
        date = item.index_date_mth(j)
        assert date == 12 * j + OFFSET and item.index_year_month(date) == 1
        assert item.index_credit_mth(j) == item.index_date_mth(j + 1) - 1
        assert item.index_years_in(j + 1) == ((j,) if j + 1 < n - 1 else (j, j + 1))
        # The return: the twelve months of the Indexjahr in the shipped index table.
        assert item.index_months_open(j) == tuple(range(1, 13))
        if item.payoff_form() == "quote":
            rate = max(origin.index_quote(j) * origin.index_return_year(j), 0.0)
        else:
            rate = max(origin.index_sum(j), 0.0)
        assert item.index_credit_rate(j) == pytest.approx(rate, rel=1e-12, abs=1e-15)
        # The base: the balance at the index date the Indexjahr began on, the premium paid at
        # the anniversary before it in it with the charge and the interest of the five months
        # between, the premiums paid since it not.
        share = OFFSET / 12.0
        after_prem = item.av_pp_at(j, "AFT_PREM")
        charge = item.charge_admin_av_rate(j) * share * after_prem
        interest = item.int_rate("res") * share * (after_prem - charge)
        at_index = after_prem - charge + interest + item.index_credit_before_pp(j)
        assert item.av_pp(j) + item.prem_to_av_pp(j) == after_prem
        assert item.index_base_pp(j) == item.av_pp_at(j, "AT_INDEX") \
            == pytest.approx(at_index, rel=1e-15)
        credit = item.index_credit_pp(j) + item.surplus_credit_pp(j)
        assert item.index_credit_pp(j) == pytest.approx(
            rate * origin.elect_index(j) * at_index, rel=1e-12, abs=1e-12)
        # The month: in policy year j + 1, before its index date, on the survivors of that
        # month; the ledger takes it in that year.
        month = item.index_credit_mth(j)
        assert 12 * (j + 1) <= month < item.index_date_mth(j + 1)
        assert item.index_credit_before_pp(j + 1) == credit
        assert item.av_pp_at(j + 1, "AT_INDEX") == pytest.approx(
            item.av_pp_at(j + 1, "AFT_PREM") - item.av_charge_part_pp(j + 1, "before")
            + item.guar_int_part_pp(j + 1, "before") + credit, rel=1e-15)
        assert item.index_credit(j) == pytest.approx(
            item.index_credit_pp(j) * item.pols_if_at(month, "AFT_LAPSE"), rel=1e-15)
        assert (item.credit_cum_pp(j + 2) - item.credit_cum_pp(j + 1)
                - item.index_credit_end_pp(j + 1)) == pytest.approx(credit, rel=1e-9, abs=1e-9)
        credited += item.index_credit_pp(j) > 0.0
    assert credited > 0
    # The Indexjahr that Rentenbeginn cuts short is credited at its end, on its months.
    assert item.index_months_open(n - 1) == tuple(range(1, 13 - OFFSET))
    assert item.index_credit_mth(n - 1) == item.payout_t() - 1
    assert item.av_pp(n) == pytest.approx(
        item.av_pp_at(n - 1, "AFT_GUAR") + item.index_credit_pp(n - 1)
        + item.surplus_credit_pp(n - 1), rel=1e-15)
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_point_in_force_inside_an_indexjahr_off_the_policy_year(changed, shipped):
    item = changed[OFF_BEGUN]
    k = item.k_start()
    assert item.t_start() == 12 * k and item.index_year_month(item.t_start()) == 13 - OFFSET
    assert item.index_year_first() == k - 1 and item.index_year_begun(k - 1)
    assert item.index_months_open(k - 1) == tuple(range(13 - OFFSET, 13))
    assert item.index_split_share(k) == OFFSET / 12.0
    base = item.av_pp_init() - float(OFF_FIXTURES[OFF_BEGUN]["av_prem_ytd_pp_init"])
    assert item.index_base_pp(k - 1) == pytest.approx(base, rel=1e-15)
    assert item.index_credit_mth(k - 1) == 12 * k + OFFSET - 1
    assert item.index_years_in(k) == (k - 1,)
    assert item.index_credit_before_pp(k) == \
        item.index_credit_pp(k - 1) + item.surplus_credit_pp(k - 1)
    assert item.elect_index(k - 1) == item.elect_w_init()
    assert item.index_base_pp(k) == item.av_pp_at(k, "AT_INDEX")
    assert all(getattr(item, check)() for check in CHECKS)


def test_the_schema_point_issued_in_july_computes_off_the_policy_year(changed):
    item = changed[SCHEMA_OFF]
    assert item.index_year_offset_m() == 6 and item.index_m_elapsed_init() == 0
    assert item.index_date_mth(item.k_start()) == 12 * item.k_start() + 6
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_point_on_the_policy_year_computes_as_shipped(changed, shipped):
    item, origin = changed[ON_YEAR], shipped[ON_YEAR]
    assert item.index_year_offset_m() == 0
    assert item.result_cf().equals(origin.result_cf())


@pytest.mark.parametrize("point_id", [SCHEMA_DISAGREE, DISAGREE])
def test_months_elapsed_off_the_clock_raise(changed, point_id):
    with pytest.raises(Exception) as raised:
        changed[point_id].index_credit_pp(changed[point_id].index_year_first())
    assert "ValueError" in str(raised.value), point_id
    assert "index_m_elapsed_init" in str(raised.value), point_id
