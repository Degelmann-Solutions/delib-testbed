"""The funds of FRV's *Fondsguthaben* on the core's allocation and FRV's fund table
(``docs/core.md``, "The assets of an account: funds and indices"; FRV's ``technical-notes.md``,
"The funds of the Fondsguthaben").

The core's read cells ``fund_id()`` and ``fund_alloc_id()`` and its hook
``fund_alloc_shares()``, ``((fund_id(), 1.0),)`` for the allocation ``single``, give the funds
of the account and their shares of the new money. FRV reads the gross return and the TER of a
fund from ``fund_table.csv`` where the table has rows for it, else from the scenario, and holds
the account in units and prices per fund where the allocation names more than one fund: the
*Fondsguthaben* is the sum of the funds. The oracle runs a working copy of the core and the
product, run against run, never against a stored number:

- *Two funds at 50 % each* (a fixture of the hook and fixture rows of the fund table) on a
  new-business point and on the point in force: every month outside the phase ``glide`` the
  balance after the return and the month's return credited are the sums of the funds,
  recomputed in the test from the returns and TERs of the fixture rows; every check is true.
- *One fund of the table* on a point: its net return is read off the fixture rows.
- *An allocation other than single* without a rule raises ``ValueError`` naming
  ``fund_alloc_id``.
- *Without a fixture nothing:* every shipped point holds one fund, ``composite``, which the
  shipped table, its header alone, does not name.

The values of the fixtures are settings of this test; the tests read shipped points and
change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

FRV = "fondsgebundene_rentenversicherung"
POINTS = sorted(read_points(PRODUCTS_DIR / FRV)[1])
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")
# The two funds of the fixture rows with their gross return and TER in every policy year; the
# points on two funds (new business, in force), the point on one fund of the table and the
# point with an allocation that names no funds.
FUNDS = {"fonds_a": (0.07, 0.005), "fonds_b": (0.02, 0.001)}
YEARS = 50
TWO, IN_FORCE, ONE, NAMELESS = 1, 6, 2, 3


def net_mth(fund):
    gross, ter = FUNDS[fund]
    return (1.0 + (gross - ter)) ** (1.0 / 12.0) - 1.0


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(FRV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("frv-funds"), FRV)
    with (folder / "fund_table.csv").open("a", encoding="utf-8") as handle:
        for fund, (gross, ter) in FUNDS.items():
            for year in range(1, YEARS + 1):
                handle.write(f"{fund},{year},{gross!r},{ter!r},[std] test fixture\n")
    edit_point(folder, ONE, fund_id="fonds_a")
    edit_point(folder, NAMELESS, fund_alloc_id="mix_a")
    model = mx.read_model(folder / MODELS[FRV], name="FrvFundsFixture")
    space = model.Projection
    space.cells["fund_alloc_shares"].formula = (
        "def fund_alloc_shares():\n"
        f"    if point_id in ({TWO}, {IN_FORCE}):\n"
        "        return (('fonds_a', 0.5), ('fonds_b', 0.5))\n"
        "    if fund_alloc_id() == 'single':\n"
        "        return ((fund_id(), 1.0),)\n"
        "    raise ValueError('fund_alloc_id ' + repr(fund_alloc_id()) + ' names no funds')\n")
    yield space
    model.close()


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_every_point_holds_one_fund_of_the_scenario(shipped, point_id):
    item = shipped[point_id]
    assert item.fund_id() == "composite" and item.fund_alloc_id() == "single"
    assert item.fund_alloc_shares() == (("composite", 1.0),)
    assert not item.fund_multi() and not item.fund_has_table("composite")
    for t in (item.t_start(), item.payout_t() - 1):
        assert item.fund_return_net_mth_of(t, "composite") == item.fund_return_net_mth(t)


@pytest.mark.parametrize("point_id", [TWO, IN_FORCE])
def test_on_two_funds_the_account_and_its_return_are_the_sums_of_the_funds(
        changed, shipped, point_id):
    item = changed[point_id]
    assert item.fund_multi()
    months = [t for t in range(item.t_start(), item.payout_t()) if not item.is_glide_mth(t)]
    assert months
    for t in months:
        prem = item.prem_to_av_pp(t)
        values = {fund: item.fund_value_pp(t, fund) for fund in FUNDS}
        assert item.av_pp(t) == pytest.approx(sum(values.values()), rel=1e-12)
        for fund in FUNDS:
            assert item.unit_price_of(t, fund) == pytest.approx(
                item.unit_price_open_of(t, fund) * (1.0 + net_mth(fund)), rel=1e-13)
        credited = sum((values[fund] + 0.5 * prem) * net_mth(fund) for fund in FUNDS)
        after = sum((values[fund] + 0.5 * prem) * (1.0 + net_mth(fund)) for fund in FUNDS)
        assert item.av_pp_at(t, "BEF_CHARGE") == pytest.approx(after, rel=1e-12, abs=1e-9)
        assert item.av_pp_at(t, "BEF_CHARGE") - item.av_pp(t) - prem == pytest.approx(
            credited, rel=1e-9, abs=1e-9)
    if point_id == IN_FORCE:
        start = item.t_start()
        assert item.av_pp(start) == pytest.approx(shipped[point_id].av_pp(start), rel=1e-15)
    assert item.av_pp(item.payout_t() - 1) != shipped[point_id].av_pp(item.payout_t() - 1)
    assert all(getattr(item, check)() for check in CHECKS)


def test_one_fund_of_the_table_earns_its_own_return(changed, shipped):
    item = changed[ONE]
    assert item.fund_has_table("fonds_a") and not item.fund_multi()
    for t in range(item.t_start(), item.payout_t()):
        if not item.is_glide_mth(t):
            assert item.fund_return_net_mth(t) == pytest.approx(net_mth("fonds_a"), rel=1e-15)
    assert item.av_pp(item.payout_t() - 1) != shipped[ONE].av_pp(item.payout_t() - 1)
    assert all(getattr(item, check)() for check in CHECKS)


def test_an_allocation_without_its_funds_raises(changed):
    with pytest.raises(Exception) as raised:
        changed[NAMELESS].av_pp(changed[NAMELESS].t_start())
    assert "ValueError" in str(raised.value) and "fund_alloc_id 'mix_a'" in str(raised.value)
