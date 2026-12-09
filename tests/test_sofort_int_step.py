"""The interest stair of the Sofortrente's tariff (``docs/core.md``, "The Sofortrente on the
payout of the core", "The interest stair of the tariff").

A point's key ``int_step_id`` names a row of the product's ``int_step_table.csv``: an
interest of its own, ``step_rate``, for the first ``step_m`` months from *Rentenbeginn*, the
*Rechnungszins* after them. The core reads it (``int_step``, ``int_step_disc``,
``annuity_pv_step_of``), and Sofort's pricing (the annuity factor, the survivor's leg and the
refund leg of the bisection) discounts on it. The product ships two stairs, ``treppe_a`` and
``treppe_b``; the neutral key ``none`` has no row: the constant rate stays the neutral branch,
the core's ``annuity_pv_of`` itself. The oracle reads working copies of the core and the
product, run against run, never against a stored number:

- *The shipped stair ``treppe_a``* on point 1 (monthly in advance, a guarantee of 120 months,
  *Rechnungszins* 1 %), its months and its interest read from the shipped table: the present
  value of the guaranteed instalments, computed here from the table factory's first-order
  rates and both interests, is the cell ``annuity_factor``, and the single premium after the
  acquisition loading buys it, loaded; every check is true.
- *The same stair on point 6* (a deferment of 60 months and the *Kapitalrückgewähr*): the
  deferment and the refund before *Rentenbeginn* stand at the *Rechnungszins*, the
  instalments and the refund after it on the stair, and the equivalence of the single
  premium holds.
- *A key without a row* raises naming it: the working copy's table keeps the row of
  ``treppe_a`` alone, and point 2 names ``treppe_b``.
- *Without a fixture* the core reads the shipped table's rows, no shipped point names a stair,
  and the stair's present value is the core's ``annuity_pv_of``.

The tests read shipped points and the shipped table and change a working copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points
from test_sofort_payout import first_order_lives, priced_premium

SOFORT = "sofortrente"
TABLE = "dav2004r_proxy"
POINTS = sorted(read_points(PRODUCTS_DIR / SOFORT)[1])
CHECKS = ("check_net_cf", "check_lives_roll_fwd", "check_annuity_roll_fwd",
          "check_refund_run_off", "check_payment_factor", "check_guarantee_certain",
          "check_equivalence", "check_death_option_xor")
TABLE_CSV = PRODUCTS_DIR / SOFORT / "int_step_table.csv"
with TABLE_CSV.open(encoding="ascii", newline="") as _handle:
    SHIPPED = {row["int_step_id"]: (int(row["step_m"]), float(row["step_rate"]))
               for row in csv.DictReader(_handle)}
KEY, ABSENT = "treppe_a", "treppe_b"
STEP_M, STEP_RATE = SHIPPED[KEY]


def keep_stair(folder):
    """The working copy's ``int_step_table.csv`` keeps its header and the row of ``KEY``."""
    path = folder / "int_step_table.csv"
    lines = path.read_bytes().decode("ascii").splitlines(keepends=True)
    kept = [lines[0]] + [line for line in lines[1:] if line.startswith(f"{KEY},")]
    assert len(kept) == 2
    path.write_bytes("".join(kept).encode("ascii"))


def stair_copy(base, points):
    """A working copy whose table holds the stair ``KEY`` alone and whose points state their
    keys."""
    folder = product_copy(base, SOFORT)
    keep_stair(folder)
    for point_id, key in points.items():
        edit_point(folder, point_id, int_step_id=key)
    return folder


def stair_disc(n: int, rate: float) -> float:
    """The discount of a payment n months after Rentenbeginn on the stair."""
    first = min(n, STEP_M)
    return (1.0 + STEP_RATE) ** (-first / 12.0) * (1.0 + rate) ** (-(n - first) / 12.0)


@pytest.fixture(scope="module")
def stair(tmp_path_factory):
    model = mx.read_model(stair_copy(tmp_path_factory.mktemp("stair"),
                                     {1: KEY, 6: KEY, 2: ABSENT}) / MODELS[SOFORT],
                          name="SofortStair")
    yield model
    model.close()


def test_the_present_value_on_the_stair_is_the_cell_and_the_premium_buys_it(stair):
    item = stair.Projection[1]
    tables = stair.CoreTables
    assert item.int_step() == (STEP_M, STEP_RATE) and item.int_step_id() == KEY
    rate = float(item.model_point()["rechnungszins"])
    lives = first_order_lives(item, tables, 1, item.proj_len())
    value = sum(stair_disc(k, rate) * (1.0 if k < 120 else lives[k])
                for k in range(item.proj_len()))
    assert item.annuity_factor() == pytest.approx(value, rel=1e-12)
    flat = sum((1.0 + rate) ** (-k / 12.0) * (1.0 if k < 120 else lives[k])
               for k in range(item.proj_len()))
    assert value < flat
    priced_premium(item, value)
    for check in CHECKS:
        assert getattr(item, check)(), check


def test_the_deferment_and_the_refund_before_rentenbeginn_stand_at_the_rechnungszins(stair):
    item = stair.Projection[6]
    tables = stair.CoreTables
    assert item.annuity_start_mth() == 60
    rate = float(item.model_point()["rechnungszins"])
    premium = float(item.model_point()["prem_gross_level_pp"])

    def disc(t):
        return (1.0 + rate) ** (-min(t, 60) / 12.0) * stair_disc(max(t - 60, 0), rate)

    lives = first_order_lives(item, tables, 1, item.proj_len() + 1)
    value = sum(disc(k) * lives[k] for k in range(60, item.proj_len()))
    r = item.annuity_guar_inst_pp(0)
    refund = sum(disc(t) * (lives[t] - lives[t + 1])
                 * max(premium - (0 if t < 60 else t - 59) * r, 0.0)
                 for t in range(item.proj_len()))
    assert item.refund_pv() == pytest.approx(refund, rel=1e-9)
    priced_premium(item, value, refund)
    for check in CHECKS:
        assert getattr(item, check)(), check


def test_a_key_without_a_row_raises_naming_it(stair):
    with pytest.raises(Exception, match="int_step_table.csv has no row for the int_step_id"
                                        f" {ABSENT}"):
        stair.Projection[2].int_step()


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_no_point_has_a_stair(point_id, product_models):
    item = product_models(SOFORT).Projection[point_id]
    assert item.int_step_id() == "none" and item.int_step() == (0, 0.0)
    assert set(SHIPPED) == {"treppe_a", "treppe_b"}
    assert item.parent.parent.Data.int_step_table() == SHIPPED
    args = (item.annuity_start_mth(), item.annuity_cycle(), item.annuity_timing(),
            item.guarantee_period_m(), item.annuity_term_m(), item.annuity_esc_rate(),
            item.int_rate("prem"), item.annuity_mort_access_basis("M", "prem"),
            item.annuity_mort_access_basis("F", "prem"))
    assert item.annuity_pv_step_of(*args) == item.annuity_pv_of(*args)
