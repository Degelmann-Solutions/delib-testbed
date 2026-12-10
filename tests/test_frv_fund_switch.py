"""The fund switch of FRV for future premiums (``fund_alloc_next_id``, ``fund_switch_m``,
``fund_switch_scope``; FRV's ``technical-notes.md``, "Fund switch").

The oracle runs a working copy of the product with a switch agreed for the policy month 2,
one month after the valuation date, on points with a running premium:

- *Scope ``premium``:* the new money flows wholly into the fund of the contract up to the
  month before the switch and 70 to 30 into ``fonds_a`` and ``fonds_b`` from it; the units
  held stay in their fund (the new funds hold nothing at the switch, the first fund keeps its
  value), and every check cell is true.
- *Scope ``capital``:* the new money flows on into the fund of the contract; the existing
  account, unlike with the other scope, is divided 70 to 30 over the new funds in the month of
  the switch (``tests/test_frv_fund_shift.py``).
- *A switch from ``single`` to ``single``* changes no result.

The values of the copy are settings of this test; the tests change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

FRV = "fondsgebundene_rentenversicherung"
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")
PREMIUM, CAPITAL, SAME = 1, 8, 9
SWITCH_M = 2
NEW_FUNDS = ("fonds_a", "fonds_b")


@pytest.fixture(scope="module")
def switched(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("frv-fund-switch"), FRV)
    edit_point(folder, PREMIUM, fund_alloc_next_id="mix_a", fund_switch_m=str(SWITCH_M))
    edit_point(folder, CAPITAL, fund_alloc_next_id="mix_a", fund_switch_m=str(SWITCH_M),
               fund_switch_scope="capital")
    edit_point(folder, SAME, fund_alloc_next_id="single", fund_switch_m=str(SWITCH_M))
    model = mx.read_model(folder / MODELS[FRV], name="FrvFundSwitchFixture")
    yield model.Projection
    model.close()


def _months(item):
    return range(item.t_start(), item.payout_t())


def test_the_trigger_reads_the_columns(switched, product_models):
    item = switched[PREMIUM]
    assert item.fund_alloc_next_id() == "mix_a" and item.fund_switch_m() == SWITCH_M
    assert item.fund_switch_acts() is True
    assert item.fund_alloc_shares() == ((item.fund_id(), 1.0), ("fonds_a", 0.0), ("fonds_b", 0.0))
    assert item.fund_next_share("fonds_a") == pytest.approx(0.7)
    assert item.fund_next_share(item.fund_id()) == 0.0
    shipped = product_models(FRV).Projection[PREMIUM]
    assert shipped.fund_switch_acts() is False
    assert shipped.fund_alloc_shares() == ((shipped.fund_id(), 1.0),)
    assert shipped.fund_share_mth(3, shipped.fund_id()) == 1.0


def test_the_premium_flows_into_the_new_allocation_from_the_switch_month(switched):
    item = switched[PREMIUM]
    first = item.fund_id()
    switch_t = item.event_t(SWITCH_M)
    assert item.t_start() < switch_t < item.payout_t()
    for t in _months(item):
        total = item.prem_to_av_pp(t)
        money = {fund: item.fund_new_money_pp(t, fund) for fund in (first, *NEW_FUNDS)}
        assert sum(money.values()) == pytest.approx(total, rel=1e-12, abs=1e-12)
        if t < switch_t:
            assert money[first] == pytest.approx(total, rel=1e-12, abs=1e-12)
            assert money["fonds_a"] == money["fonds_b"] == 0.0
        else:
            assert money[first] == 0.0
            assert money["fonds_a"] == pytest.approx(0.7 * total, rel=1e-12, abs=1e-12)
            assert money["fonds_b"] == pytest.approx(0.3 * total, rel=1e-12, abs=1e-12)
    assert item.prem_to_av_pp(switch_t) > 0 and item.prem_to_av_pp(switch_t - 1) > 0
    assert all(getattr(item, check)() for check in CHECKS)


def test_the_units_held_stay_in_their_fund(switched):
    item = switched[PREMIUM]
    first = item.fund_id()
    switch_t = item.event_t(SWITCH_M)
    assert item.fund_value_pp(switch_t, first) > 0
    for fund in NEW_FUNDS:
        assert item.fund_value_pp(switch_t, fund) == 0.0
    assert item.fund_value_pp(switch_t, first) == pytest.approx(item.av_pp(switch_t), rel=1e-12)
    for t in _months(item):
        values = [item.fund_value_pp(t, fund) for fund in (first, *NEW_FUNDS)]
        assert item.av_pp(t) == pytest.approx(sum(values), rel=1e-12, abs=1e-12)
    assert item.fund_value_pp(switch_t + 1, "fonds_a") > 0
    assert item.fund_value_pp(switch_t + 1, first) > 0


def test_the_scope_capital_keeps_the_new_money_in_the_fund_of_the_contract(switched):
    item = switched[CAPITAL]
    first = item.fund_id()
    assert item.fund_switch_acts() is True
    for t in _months(item):
        assert item.fund_share_mth(t, first) == 1.0
        assert item.fund_share_mth(t, "fonds_a") == 0.0
        assert item.fund_new_money_pp(t, first) == pytest.approx(item.prem_to_av_pp(t),
                                                                 rel=1e-12, abs=1e-12)
        assert item.fund_new_money_pp(t, "fonds_a") == 0.0
    switch_t = item.event_t(SWITCH_M)
    for t in _months(item):
        if t < switch_t:
            assert item.fund_value_pp(t, "fonds_a") == 0.0
    assert item.fund_value_pp(switch_t, "fonds_a") == pytest.approx(0.7 * item.av_pp(switch_t),
                                                                    rel=1e-9)
    assert item.fund_value_pp(switch_t, first) == 0.0
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_switch_from_single_to_single_changes_no_result(switched, product_models):
    item, shipped = switched[SAME], product_models(FRV).Projection[SAME]
    assert item.fund_switch_acts() is True and item.fund_alloc_shares() == shipped.fund_alloc_shares()
    for t in _months(shipped):
        for name in ("av_pp", "prem_to_av_pp", "units_pp", "pols_if"):
            assert getattr(item, name)(t) == getattr(shipped, name)(t), (name, t)
    assert all(getattr(item, check)() for check in CHECKS)
