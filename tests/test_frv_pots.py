"""The pots of FRV's account and its *Garantiestand* on the core's form (``docs/core.md``, "The
pots of an account, the Garantiestand and the Ablaufmanagement"; FRV's ``technical-notes.md``,
"The pots, the Garantiestand and the Ablaufmanagement").

Beside the *Fondsguthaben* ``av`` stand two pots, ``av_conv``, the conventional pot, credited
``int_rate("res")``, and ``av_guard``, the pot in the *Wertsicherungsfonds*. The core's static
allocation ``conv_alloc_share()``, 0.0, moves its share of the *Anlagebeitrag* into the
conventional pot, its reallocations ``pot_shift_columns()`` and, in the phase ``glide``,
``glide_shift_columns()`` move an amount between two pots; each is an entry of the core's
``account_move_columns()`` without a payment, so the checks of the account count it. The core's
ledger ``guar_value_pp`` is the *Garantiestand*, which in FRV follows the conventional pot. The
oracle runs a working copy of the core and the product, run against run, never against a
stored number:

- *A fixture share* on a new-business point and on the point in force: the premium splits, the
  pot grows with the interest, the *Garantiestand* follows it, the exits release it with the
  fund, every check is true.
- *A fixture reallocation* moves exactly its amount from the fund into the guard pot in its
  month, every month before as shipped; *a fixture movement of the glide* moves only in the
  months of the phase ``glide``.
- *Without a fixture nothing:* on every shipped point the lists are empty; the pots and the
  ledger are 0, but for the holding in the *Wertsicherungsfonds* of the point that states
  ``units_guard_init``, which opens ``av_guard``.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

FRV = "fondsgebundene_rentenversicherung"
# The share of the conventional pot on a new-business point and on the point in force, the
# interest of their reserve's bases; the reallocation of a point, its amount and month after
# the frame's start; the movement of the glide on the point with the rule standard.
SHARED, IN_FORCE, SHIFTED, GLIDING = 1, 6, 4, 8
SHARE, RATE = 0.3, 0.01
SHIFT, AFTER = 1000.0, 24
GLIDE = 100.0
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(FRV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("frv-pots"), FRV)
    for point_id in (SHARED, IN_FORCE):
        edit_point(folder, point_id, rechnungszins=str(RATE))
    model = mx.read_model(folder / MODELS[FRV], name="FrvPotsFixture")
    space = model.Projection
    space.cells["conv_alloc_share"].formula = (
        "def conv_alloc_share():\n"
        f"    return {SHARE!r} if point_id in ({SHARED}, {IN_FORCE}) else 0.0\n")
    space.new_cells(formula=(
        "def fixture_shift_pp(t):\n"
        f"    return {SHIFT!r} if t == t_start() + {AFTER} else 0.0\n"))
    space.new_cells(formula=(
        "def fixture_glide_pp(t):\n"
        f"    return {GLIDE!r}\n"))
    space.cells["pot_shift_columns"].formula = (
        "def pot_shift_columns():\n"
        f"    if point_id == {SHIFTED}:\n"
        "        return (('shift', fixture_shift_pp, 'av', 'av_guard'),)\n"
        "    return ()\n")
    space.cells["glide_shift_columns"].formula = (
        "def glide_shift_columns():\n"
        f"    if point_id == {GLIDING}:\n"
        "        return (('target', fixture_glide_pp, 'av', 'av_conv'),)\n"
        "    return ()\n")
    yield space
    model.close()


@pytest.mark.parametrize("point_id", [SHARED, IN_FORCE])
def test_a_fixture_share_splits_the_premium_and_the_pot_grows_with_the_interest(
        changed, shipped, point_id):
    item, before = changed[point_id], shipped[point_id]
    growth = (1.0 + RATE) ** (1.0 / 12.0)
    assert item.conv_growth_mth() == growth
    start, end = item.t_start(), item.payout_t()
    pot = 0.0
    for t in range(start, end):
        assert item.pols_if(t) == before.pols_if(t), t
        assert item.premiums(t) == before.premiums(t), t
        assert item.prem_to_av_pp(t) == before.prem_to_av_pp(t), t
        moved = SHARE * before.prem_to_av_pp(t)
        assert item.account_move_pp(t, "av_conv", "start") == pytest.approx(moved, rel=1e-12)
        assert item.account_move_pp(t, "av", "start") == pytest.approx(-moved, rel=1e-12)
        assert item.pot_pp(t, "av_conv") == pytest.approx(pot, rel=1e-10, abs=1e-9), t
        assert item.guar_value_pp(t) == pytest.approx(pot, rel=1e-10, abs=1e-9), t
        assert item.av_conv(t) == pytest.approx(pot * item.pols_if(t), rel=1e-10, abs=1e-9)
        assert item.guar_value(t) == pytest.approx(pot * item.pols_if(t), rel=1e-10,
                                                   abs=1e-9)
        assert item.av_guard(t) == 0.0, t
        pot = (pot + moved) * growth
        assert item.av_release_pp(t) == pytest.approx(
            item.av_pp_at(t, "BEF_DECR") + pot, rel=1e-12), t
        if t > start:
            assert item.av_pp(t) < before.av_pp(t), t
    assert pot > 0.0
    assert item.av_maturity_pp() == pytest.approx(
        item.av_pp_at(end - 1, "BEF_DECR") + pot, rel=1e-12)
    assert item.av_conv(end) == 0.0 and item.guar_value(end) == 0.0
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_fixture_reallocation_moves_exactly_its_amount(changed, shipped):
    item, before = changed[SHIFTED], shipped[SHIFTED]
    month = item.t_start() + AFTER
    for t in range(item.t_start(), month):
        assert item.av_pp_at(t, "BEF_DECR") == before.av_pp_at(t, "BEF_DECR"), t
        assert item.av_guard(t) == 0.0 and item.av_conv(t) == 0.0, t
    assert item.account_move_pp(month, "av", "end") == -SHIFT
    assert item.account_move_pp(month, "av_guard", "end") == SHIFT
    assert item.av_pp_at(month, "AFT_WD") == pytest.approx(
        before.av_pp_at(month, "AFT_WD") - SHIFT, rel=1e-12)
    assert item.pot_close_pp(month, "av_guard") == SHIFT
    assert item.av_guard(month + 1) == pytest.approx(SHIFT * item.pols_if(month + 1),
                                                     rel=1e-12)
    assert item.pot_close_pp(month + 1, "av_guard") == pytest.approx(
        SHIFT * (1.0 + item.fund_return_net_mth(month + 1)), rel=1e-12)
    assert item.guar_value(month + 1) == 0.0
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_fixture_movement_of_the_glide_moves_in_the_phase_alone(changed, shipped):
    item = changed[GLIDING]
    moved = 0
    for t in range(item.t_start(), item.payout_t()):
        amount = item.account_move_pp(t, "av_conv", "end")
        if item.is_glide_mth(t):
            assert amount == GLIDE and item.account_move_pp(t, "av", "end") == -GLIDE, t
            moved += 1
        else:
            assert amount == 0.0, t
            assert item.av_pp_at(t, "BEF_DECR") == shipped[GLIDING].av_pp_at(t, "BEF_DECR")
    assert moved == item.param("glide_months")
    assert item.guar_value(item.payout_t() - 1) > 0.0
    assert all(getattr(item, check)() for check in CHECKS)


def test_without_a_fixture_nothing_moves(shipped):
    _columns, rows = read_points(PRODUCTS_DIR / FRV)
    for point_id in rows:
        item = shipped[point_id]
        assert item.account_move_columns() == () and item.pot_move_columns() == ()
        held = float(item.model_point()["units_guard_init"]) > 0.0
        assert item.pot_accounts_used() == held
        for t in range(item.t_start(), item.payout_t() + 1):
            assert item.av_conv(t) == 0.0, (point_id, t)
            assert (item.av_guard(t) != 0.0) == (held and t < item.payout_t()), (point_id, t)
            assert item.guar_value(t) == 0.0, (point_id, t)
