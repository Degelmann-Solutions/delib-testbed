"""The shift of the existing *Fondsguthaben* at the agreed fund switch of FRV
(``fund_switch_scope`` ``capital`` or ``both``; FRV's ``technical-notes.md``, "Fund switch").

Working copies of the product change four shipped points, each with the switch agreed for
six months after the valuation date (the policy month of the switch is the policy month at
the valuation date plus 7), once with the scope under test and once with ``premium``:

- *Point 6, single to ``mix_a``, ``capital``:* in the month of the switch the *Fondsguthaben*
  lies 70 to 30 in ``fonds_a`` and ``fonds_b``, equals the closing value of the month before,
  and the new money flows on into the fund of the contract.
- *Point 19, the same with ``both``:* the new money flows 70 to 30 from the switch.
- *Point 1, ``mix_a`` to ``single``, ``capital``:* the whole value lies in the fund of the
  contract from the switch, the new money flows on 70 to 30.
- *Point 3, ``mix_a`` to ``mix_b``, ``both``:* the account lies 30 to 70 from the switch, the
  new money too.
- *Scope ``premium``:* on each of the points no month is a shift month, the target share is the
  share of the new money, and the units stay in their funds.

Every check cell is true in every run.  The values of the copies are settings of this test.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

FRV = "fondsgebundene_rentenversicherung"
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")
SPLIT = {"mix_a": {"fonds_a": 0.7, "fonds_b": 0.3}, "mix_b": {"fonds_a": 0.3, "fonds_b": 0.7}}
# point: (start allocation, target allocation, scope, policy month of the switch)
CASES = {6: ("single", "mix_a", "capital", 103), 19: ("single", "mix_a", "both", 103),
         1: ("mix_a", "single", "capital", 7), 3: ("mix_a", "mix_b", "both", 7)}


def _build(tmp_path_factory, scoped):
    folder = product_copy(tmp_path_factory.mktemp("frv-fund-shift"), FRV)
    for point, (start, target, scope, month) in CASES.items():
        changes = {"fund_alloc_next_id": target, "fund_switch_m": str(month)}
        if start != "single":
            changes["fund_alloc_id"] = start
        if scoped:
            changes["fund_switch_scope"] = scope
        edit_point(folder, point, **changes)
    return mx.read_model(folder / MODELS[FRV], name="FrvFundShiftFixture" + str(scoped))


@pytest.fixture(scope="module")
def shifted(tmp_path_factory):
    model = _build(tmp_path_factory, True)
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def premium_only(tmp_path_factory):
    model = _build(tmp_path_factory, False)
    yield model.Projection
    model.close()


def _shares(item, allocation):
    if allocation == "single":
        return {item.fund_id(): 1.0}
    return SPLIT[allocation]


def _funds(item):
    return [name for name, _share in item.fund_alloc_shares()]


def _months(item):
    return range(item.t_start(), item.payout_t())


@pytest.mark.parametrize("point", CASES)
def test_the_whole_account_is_divided_by_the_target_in_the_month_of_the_switch(shifted, point):
    item = shifted[point]
    start, target, scope, month = CASES[point]
    switch_t = item.event_t(month)
    assert item.t_start() < switch_t < item.payout_t() and switch_t == item.t_start() + 6
    assert item.fund_shift_acts() is True
    assert [item.is_shift_mth(t) for t in range(item.t_start(), item.proj_len())].count(True) == 1
    assert item.is_shift_mth(switch_t)
    total, goal = item.av_pp(switch_t), _shares(item, target)
    assert total == pytest.approx(item.av_pp_at(switch_t - 1, "BEF_DECR"), rel=1e-12)
    assert total > 0
    for fund in _funds(item):
        assert item.fund_value_pp(switch_t, fund) == pytest.approx(
            goal.get(fund, 0.0) * total, rel=1e-9, abs=1e-9), fund
        assert item.fund_target_share_mth(switch_t, fund) == pytest.approx(goal.get(fund, 0.0), abs=1e-15)
    before = {f: item.fund_value_pp(switch_t - 1, f) for f in _funds(item)}
    assert {f: v for f, v in before.items() if v > 0}.keys() <= set(_shares(item, start))
    assert all(getattr(item, check)() for check in CHECKS)


@pytest.mark.parametrize("point", CASES)
def test_the_new_money_follows_the_scope(shifted, point):
    item = shifted[point]
    start, target, scope, month = CASES[point]
    switch_t = item.event_t(month)
    old, new = _shares(item, start), _shares(item, target)
    expected = new if scope == "both" else old
    assert item.prem_to_av_pp(switch_t) > 0
    for t in _months(item):
        want = expected if t >= switch_t else old
        money = item.prem_to_av_pp(t)
        for fund in _funds(item):
            assert item.fund_new_money_pp(t, fund) == pytest.approx(
                want.get(fund, 0.0) * money, rel=1e-12, abs=1e-12), (t, fund)
    after = {f: item.fund_value_pp(switch_t + 1, f) for f in _funds(item)}
    assert sum(after.values()) == pytest.approx(item.av_pp(switch_t + 1), rel=1e-12)
    for fund, share in new.items():
        assert after[fund] > 0 and share > 0


@pytest.mark.parametrize("point", CASES)
def test_the_scope_premium_leaves_the_units_in_their_funds(premium_only, point):
    item = premium_only[point]
    assert item.fund_switch_acts() is True and item.fund_shift_acts() is False
    switch_t = item.event_t(CASES[point][3])
    for t in _months(item):
        assert item.is_shift_mth(t) is False
        for fund in _funds(item):
            assert item.fund_target_share_mth(t, fund) == item.fund_share_mth(t, fund)
            if t > item.t_start():
                assert item.fund_value_pp(t, fund) == pytest.approx(
                    item.fund_value_pp_at(t - 1, fund, "BEF_DECR"), rel=1e-9, abs=1e-9)
    assert item.fund_value_pp(switch_t, "fonds_a") >= 0
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_shipped_point_has_no_shift_month(product_models):
    item = product_models(FRV).Projection[6]
    assert not item.fund_shift_acts()
    assert not any(item.is_shift_mth(t) for t in range(item.t_start(), item.proj_len()))
    assert item.fund_target_share_mth(3, item.fund_id()) == item.fund_share_mth(3, item.fund_id())
