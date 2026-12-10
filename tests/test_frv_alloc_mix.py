"""The allocation of FRV's premium to two funds, ``mix_a`` and ``mix_b``.

The oracle runs a working copy of the product with ``fund_alloc_id`` set on a new-business
point and on the point in force, run against run: the point runs, every check is true, the
*Fondsguthaben* is the sum of the two funds in every month, and the new money of a month
splits 70 to 30 under ``mix_a`` and 30 to 70 under ``mix_b``. The tests change working
copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

FRV = "fondsgebundene_rentenversicherung"
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")
NEW_BUSINESS, IN_FORCE = 1, 6
FUNDS = ("fonds_a", "fonds_b")


@pytest.fixture(scope="module", params=[("mix_a", 0.7), ("mix_b", 0.3)], ids=["mix_a", "mix_b"])
def mixed(request, tmp_path_factory):
    alloc, share_a = request.param
    folder = product_copy(tmp_path_factory.mktemp("frv-alloc-" + alloc), FRV)
    for point in (NEW_BUSINESS, IN_FORCE):
        edit_point(folder, point, fund_alloc_id=alloc)
    model = mx.read_model(folder / MODELS[FRV], name="FrvAlloc" + alloc)
    yield model.Projection, share_a
    model.close()


@pytest.mark.parametrize("point_id", [NEW_BUSINESS, IN_FORCE])
def test_two_funds_sum_to_the_account_and_split_the_new_money(mixed, point_id):
    space, share_a = mixed
    item = space[point_id]
    assert item.fund_multi()
    assert item.fund_alloc_shares() == (("fonds_a", share_a), ("fonds_b", 1.0 - share_a))
    months = range(item.t_start(), item.payout_t())
    for t in months:
        values = [item.fund_value_pp(t, fund) for fund in FUNDS]
        assert item.av_pp(t) == pytest.approx(sum(values), rel=1e-12, abs=1e-12)
        money = [item.fund_new_money_pp(t, fund) for fund in FUNDS]
        total = sum(money)
        assert total == pytest.approx(item.prem_to_av_pp(t), rel=1e-12, abs=1e-12)
        assert money[0] == pytest.approx(share_a * total, rel=1e-12, abs=1e-12)
        assert money[1] == pytest.approx((1.0 - share_a) * total, rel=1e-12, abs=1e-12)
    assert any(item.prem_to_av_pp(t) > 0 for t in months)
    assert all(getattr(item, check)() for check in CHECKS)


def test_the_hook_rejects_an_unknown_allocation_and_keeps_single(mixed):
    space, _ = mixed
    item = space[NEW_BUSINESS]
    with pytest.raises(Exception) as raised:
        item.fund_alloc_pairs("other")
    assert "ValueError" in str(raised.value)
    assert "fund_alloc_id 'other' names no funds" in str(raised.value)
    assert item.fund_alloc_pairs("single") == ((item.fund_id(), 1.0),)
