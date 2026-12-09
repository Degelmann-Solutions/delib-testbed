"""The guaranteed capital of the Indexpolice as an amount at the valuation date, the movements
that lower it and the shadow account the point states (``docs/core.md``, "The guaranteed
capital at the valuation date"; the Indexpolice's ``technical-notes.md``, "The guaranteed
capital and the shadow account at the valuation date").

Where the contract states the guaranteed capital as an amount, the core's
``guar_capital_pp()`` above 0, it is the guaranteed capital at the valuation date, and the
premiums and the credits add to it from then on; an entry of the core's account movements
that moves the guarantee moves it by its amount, so a withdrawal lowers it, and
``check_lock_in`` takes the entry from its step. The shadow account of the § 169 Abs. 3 floor
opens at ``av_min_pp_init`` where it is above 0. The oracle runs a working copy of the core
and the product, run against run, never against a stored number:

- *A fixture guaranteed capital with a withdrawal:* points 8 and 21 (21 descends from 8)
  state the same guaranteed capital, point 8 alone withdraws an amount that moves the
  guarantee; the guaranteed capital of both opens at the amount and follows the shipped
  point's steps, and that of point 8 falls by exactly the withdrawal in the year after it;
  every check is true.
- *A fixture shadow account:* point 13 states a shadow account above its account; the floor
  of the surrender value opens on it and binds.
- *Without a fixture nothing:* on every shipped point the guaranteed capital is the
  *Beitragsgarantie* and the ledger, and the shadow account opens at the account; where an
  agreed event of the point acts, the guaranteed capital moves from the year after its entry
  by the amount the point states: the guaranteed part ``guar_level`` of a *Zuzahlung*
  (``topup_amount``) and of a transfer in (``transfer_in_amount``) raises it, a partial
  withdrawal (``wd_amount``) lowers it.

The values of the fixtures are settings of this test; the tests read shipped points and
change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

INDEX = "indexpolice"
COLUMNS, ROWS = read_points(PRODUCTS_DIR / INDEX)
POINTS = sorted(ROWS)


def agreed_moves(item, point_id: int) -> dict[int, float]:
    """The years and amounts by which the agreed events of a shipped point move its
    guaranteed capital, from the point's columns: the guaranteed part ``guar_level`` of the
    *Zuzahlung* in ``topup_year()`` and of the transfer in in ``transfer_in_year()``, less the
    withdrawal in ``wd_year()``; a year of -1 is an event that does not act."""
    def field(name: str) -> float:
        return float(ROWS[point_id][COLUMNS.index(name)])
    level = field("guar_level")
    moves: dict[int, float] = {}
    for year, amount in ((item.topup_year(), level * field("topup_amount")),
                         (item.transfer_in_year(), level * field("transfer_in_amount")),
                         (item.wd_year(), -field("wd_amount"))):
        if year >= 0:
            moves[year] = moves.get(year, 0.0) + amount
    return moves
CHECKS = ("check_av_roll_fwd", "check_index_credit", "check_lock_in", "check_net_cf",
          "check_pols_roll_fwd", "check_surplus_alloc")
# The points with the stated capital, the one that withdraws, the year of the withdrawal after
# the first projected one, its amount, the capital; the point with the stated shadow account.
WITHDRAWS, KEEPS, AFTER, AMOUNT, CAPITAL = 8, 21, 2, 2000.0, 70000.0
SHADOW, SHADOW_INIT = 13, 12000.0


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(INDEX).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-guarantee"), INDEX)
    for point_id in (WITHDRAWS, KEEPS):
        edit_point(folder, point_id, guar_capital_pp=str(CAPITAL))
    edit_point(folder, SHADOW, av_min_pp_init=str(SHADOW_INIT))
    model = mx.read_model(folder / MODELS[INDEX], name="IndexGuaranteeFixture")
    space = model.Projection
    space.new_cells(formula=(
        "def fixture_wd_pp(k):\n"
        f"    return -{AMOUNT!r} if k == k_start() + {AFTER} else 0.0\n"))
    space.cells["account_move_columns"].formula = (
        "def account_move_columns():\n"
        f"    if point_id == {WITHDRAWS}:\n"
        "        return (('wd', fixture_wd_pp, 'av', 'end', 'claims_partial', True),)\n"
        "    return ()\n")
    yield space
    model.close()


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_the_guarantee_is_the_beitragsgarantie_and_the_ledger(shipped,
                                                                                point_id):
    item = shipped[point_id]
    assert item.guar_capital_pp() == 0.0 and item.av_min_pp_init() == 0.0
    assert item.av_min_pp(item.k_start()) == item.av_pp_init()
    moves = agreed_moves(item, point_id)
    moved = 0.0
    for k in range(item.k_start(), item.acc_len_y() + 1):
        assert item.account_move_guar_pp(k) == pytest.approx(moves.get(k, 0.0), rel=1e-12), k
        expected = item.guar_floor_pp(k) + item.credit_cum_pp(k)
        if moves:
            assert item.guar_cap_pp(k) == pytest.approx(expected + moved, rel=1e-12), k
        else:
            assert item.guar_cap_pp(k) == expected, k
        moved += moves.get(k, 0.0)
    assert item.guar_maturity_pp() == (item.guar_floor_pp(item.acc_len_y())
                                       + item.credit_cum_pp(item.k_start()))


def test_the_read_cells_of_the_guarantee_give_what_the_point_states(shipped):
    """Schema point 22 states a guarantee on the savings parts, on surrender, locked in
    yearly; no formula reads them, so it computes as point 9."""
    item, origin = shipped[22], shipped[9]
    assert (item.guarantee_base(), item.guarantee_scope(), item.lockin_rule()) == (
        "savings", "surrender", "annual")
    assert (origin.guarantee_base(), origin.guarantee_scope(), origin.lockin_rule()) == (
        "gross", "maturity", "none")
    assert item.mat_pp(item.acc_len_y() - 1) == origin.mat_pp(origin.acc_len_y() - 1)


def test_a_stated_capital_opens_the_guarantee_and_a_withdrawal_lowers_it_by_its_amount(
        changed, shipped):
    item, other, origin = changed[WITHDRAWS], changed[KEEPS], shipped[WITHDRAWS]
    start, end = item.k_start(), item.acc_len_y()
    year = start + AFTER
    for cell in (item, other):
        assert cell.guar_capital_pp() == CAPITAL
        assert cell.guar_cap_pp(start) == CAPITAL
    for k in range(start, end + 1):
        step = origin.guar_cap_pp(k) - origin.guar_cap_pp(start)
        assert other.guar_cap_pp(k) == pytest.approx(CAPITAL + step, rel=1e-12), k
    for k in range(start, year + 1):
        assert item.guar_cap_pp(k) == other.guar_cap_pp(k), k
    assert item.account_move_guar_pp(year) == -AMOUNT
    assert item.guar_cap_pp(year + 1) == pytest.approx(other.guar_cap_pp(year + 1) - AMOUNT,
                                                       rel=1e-12)
    assert (item.guar_cap_pp(year + 1) - item.guar_cap_pp(year)) == pytest.approx(
        other.guar_cap_pp(year + 1) - other.guar_cap_pp(year) - AMOUNT, rel=1e-9)
    assert item.check_lock_in_resid(year) == 0.0
    month = 12 * year + 11
    assert item.claims_partial(month) == pytest.approx(AMOUNT * item.pols_if(12 * year),
                                                       rel=1e-12)
    assert item.guar_maturity_pp() == other.guar_maturity_pp() == pytest.approx(
        CAPITAL + origin.guar_floor_pp(end) - origin.guar_floor_pp(start), rel=1e-12)
    for cell in (item, other):
        assert all(getattr(cell, check)() for check in CHECKS)


def test_a_stated_shadow_account_opens_the_floor_of_the_surrender_value(changed, shipped):
    item, origin = changed[SHADOW], shipped[SHADOW]
    k = item.k_start()
    assert item.av_min_pp_init() == SHADOW_INIT > item.av_pp_init()
    assert item.av_min_pp(k) == SHADOW_INIT and origin.av_min_pp(k) == origin.av_pp_init()
    assert item.av_pp(k) == origin.av_pp(k)
    assert item.av_min_pp_at(k, "AFT_PREM") - origin.av_min_pp_at(k, "AFT_PREM") \
        == pytest.approx(SHADOW_INIT - item.av_pp_init(), rel=1e-12)
    assert item.min_surr_pp(k) > item.av_pp_at(k, "AFT_GUAR")
    assert item.cv_pp(k) == item.min_surr_pp(k) - item.surr_charge_pp(k)
    assert item.cv_pp(k) > origin.cv_pp(k)
    assert all(getattr(item, check)() for check in CHECKS)
