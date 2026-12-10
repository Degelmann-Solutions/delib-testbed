"""The annual rise of the annuity of the Indexpolice under ``surplus_use_payout``
``volldynamisch`` (``products/indexpolice/technical-notes.md``, "The annuity in payment").

The Indexpolice overrides the core's ``payout_sur_pp_mth(t)``: from the second year of payment
the guaranteed annuity ``payout_guar_pp()`` times ``(1.015 ** j - 1)``, ``j`` the completed
years of payment, none in the first year; the core pays it into ``claims_annuity_bonus``. The
tests read the shipped model, run against run, never against a stored number:

- point 1 annuitises under ``volldynamisch``: ``claims_annuity_bonus`` is 0 in the first year
  of payment, ``payout_sur_pp_mth(t)`` is the guaranteed annuity times ``1.015 ** j - 1`` in
  every month of the payout, the column is above 0 in a later pay month, every check is true;
- point 7 takes the capital in cash: the cell is the core's amount and the column 0.0 in every
  month;
- point 18 states ``teildynamisch``: the cell is the core's amount and the column 0.0.
"""
from __future__ import annotations

import pytest

from helpers import ROOT, read_points
from test_transfer_columns import check_cells

INDEX = "indexpolice"
GROWTH = 0.015


def item_of(product_models, point_id):
    return product_models(INDEX).Projection[point_id]


def test_the_annuity_rises_each_year_from_the_second_year_of_payment(product_models):
    item = item_of(product_models, 1)
    assert item.surplus_use_payout() == "volldynamisch"
    guar = item.payout_guar_pp()
    assert guar > 0.0
    frame = item.result_cf_dict()["claims_annuity_bonus"]
    start = item.payout_t()
    later = []
    for t in range(start, item.proj_len()):
        j = item.annuity_months(t) // 12
        assert item.payout_sur_pp_mth(t) == pytest.approx(guar * (1.0 + GROWTH) ** j - guar), t
        if j == 0:
            assert frame[t] == 0.0, t
        elif item.is_annuity_pay_month(t) and item.pols_payout(t) > 0.0:
            assert frame[t] > 0.0, t
            later.append(t)
    assert later
    assert all(frame[t] == 0.0 for t in range(item.t_start(), start))
    for name in check_cells(item):
        assert item.cells[name](), name


@pytest.mark.parametrize("point_id", [7, 18])
def test_a_cash_point_and_another_use_pay_no_surplus_annuity(product_models, point_id):
    item = item_of(product_models, point_id)
    assert point_id in read_points(ROOT / "products" / INDEX)[1]
    assert item.surplus_use_payout() != "volldynamisch" or item.payout_guar_pp() == 0.0
    for t in range(item.t_start(), item.proj_len()):
        assert item.payout_sur_pp_mth(t) == 0.0, t
    assert set(item.result_cf_dict()["claims_annuity_bonus"].values()) == {0.0}
