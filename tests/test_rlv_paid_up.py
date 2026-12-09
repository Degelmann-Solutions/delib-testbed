"""The *Beitragsfreistellung* of RLV on its *Deckungskapital* (``docs/core.md``, "The sum on a
plan and the paid-up term assurance"; ``products/risikolebensversicherung/technical-notes.md``,
"The paid-up contract").

A contract free of premium, ``paid_up`` at the valuation date or from the agreed ``pup_m``
through the core's hook ``pup_start_mth()``, pays no premium and insures from the month of the
*Beitragsfreistellung* on the paid-up sum: the reserve of the paying contract in that month,
less the deduction of the tariff, divided by the first-order value there of the death benefit
per 1 EUR of sum on the course of the plan. Where the paid-up sum misses the minimum of the
tariff, the contract leaves in that month with the reserve less the deduction as its surrender
value, ``claims_surrender``. The oracle runs working copies of the core and the product, run
against run, never against a stored number:

- *A point paid-up at the valuation date* (``paid_up`` on the point in force): no premium; the
  paid-up sum is the shipped reserve at the valuation date less the share
  ``charge_surr_av_once`` of the tariff type deducted from it (the rule of 2026-11-30) over
  the value per 1 EUR of sum, which the test computes a second time, from the annual
  first-order rates and the factors of the plan's file; the reserve there is the shipped
  reserve less that share and later the paid-up sum times the direct value; every check true.
- *An agreed Beitragsfreistellung* (``pup_m`` on a new-business point on ``konstant`` and on one
  on ``linear_fallend``, in a month whose reserve is above 0): before its month the point is
  the point as shipped, from it no premium and the paid-up sum on the course of the plan.
- *A minimum the paid-up sum misses* (items ``pup_min_sum`` and ``pup_deduction_pp`` of the
  tariff type set in a copy): the contract leaves in the month of the *Beitragsfreistellung*,
  the surrender value the reserve less the deduction, the amount and the share
  ``charge_surr_av_once`` of the reserve; every check true.
- *Without a fixture nothing:* on every shipped point no month is free of premium, no surrender
  of a paid-up contract is listed and ``claims_surrender`` is 0; the only further exit listed is
  the agreed exchange into a capital-forming insurance where ``convert_m`` acts, paying nothing
  and leaving in its month alone.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
# The point in force (konstant, 144 months in force) the fixtures make paid-up at the valuation
# date; the new-business points with an agreed Beitragsfreistellung and its policy month.
IN_FORCE = 8
AGREED = {1: 61, 4: 13}
MINIMUM, DEDUCTION = 1.0e9, 50.0
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


def plan_factors() -> dict[tuple[str, int], float]:
    with (PRODUCTS_DIR / RLV / "benefit_schedule.csv").open(encoding="utf-8",
                                                            newline="") as handle:
        return {(row["schedule_id"], int(row["policy_year"])): float(row["benefit_factor"])
                for row in csv.DictReader(handle)}


def set_item(folder, item: str, value: str) -> None:
    """The row ``item`` of the copy's tariff-type file with ``value``, whatever value it
    ships with (``pup_min_sum`` 2500.0 since the rule of 2026-12-01)."""
    path = folder / "param_tariff_type.csv"
    lines = path.read_bytes().decode("utf-8").split("\n")
    rows = [n for n, line in enumerate(lines) if line.startswith(item + ",")]
    assert len(rows) == 1, item
    rest = lines[rows[0]].split(",", 2)[2]
    lines[rows[0]] = f"{item},{value},{rest}"
    path.write_bytes("\n".join(lines).encode("utf-8"))


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def paid_up(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-paid-up"), RLV)
    edit_point(folder, IN_FORCE, prem_status="paid_up")
    for point_id, month in AGREED.items():
        edit_point(folder, point_id, pup_m=str(month))
    model = mx.read_model(folder / MODELS[RLV], name="RlvPaidUpFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def minimum(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-paid-up-minimum"), RLV)
    edit_point(folder, IN_FORCE, prem_status="paid_up")
    set_item(folder, "pup_min_sum", repr(MINIMUM))
    set_item(folder, "pup_deduction_pp", repr(DEDUCTION))
    model = mx.read_model(folder / MODELS[RLV], name="RlvPaidUpMinimumFixture")
    yield model.Projection
    model.close()


def unit_value(item, s: int) -> float:
    """The first-order value at the start of month ``s``, an anniversary, of the death benefit
    per 1 EUR of sum on the course of the plan: the annual tariff, ``sum_y v^(y - y0 + 1)
    p(y0, y) q1(y) f(y)`` over the policy years ``y0 .. n - 1``, the death benefit at the end of
    the policy year, the factors read from the plan's file."""
    factors = plan_factors()
    plan = item.benefit_schedule_id()
    v = 1.0 / (1.0 + item.int_rate("res"))
    y0 = item.duration(s)
    assert 12 * y0 == item.duration_mth(s)
    total, alive, disc = 0.0, 1.0, 1.0
    for y in range(y0, item.proj_len_y()):
        q = item.mort_rate_tariff(12 * y, "res")
        disc *= v
        total += disc * alive * q * factors[plan, y + 1]
        alive *= 1.0 - q
    return total


def test_a_point_paid_up_at_the_valuation_date_insures_the_sum_its_reserve_buys(paid_up, shipped):
    item, before = paid_up[IN_FORCE], shipped[IN_FORCE]
    s = item.t_start()
    assert before.is_prem_paying(s) and before.premiums(s) > 0.0
    assert item.prem_free_start_mth() == item.duration_m_init() == item.pup_start_t() > 0
    assert all(item.premiums(t) == 0.0 and item.prem_charged_inst_pp(t) == 0.0
               for t in range(s, item.proj_len()))
    pup = item.pup_sum_pp()
    assert 0.0 < pup < before.sum_assured()
    # the share charge_surr_av_once of the reserve is deducted, the rest buys the paid-up sum
    kept = 1.0 - item.param("charge_surr_av_once")
    assert 0.0 < kept < 1.0
    assert pup == pytest.approx(kept * before.res_tariff_pp(s) / unit_value(item, s), rel=1e-9)
    assert item.res_tariff_pp(s) == pytest.approx(kept * before.res_tariff_pp(s), rel=1e-9)
    for t in range(s, item.proj_len()):
        assert item.benefit_pp(t) == pup * item.benefit_factor(t), t
    for t in range(s, item.proj_len(), 12):
        assert item.res_tariff_pp(t) == pytest.approx(pup * unit_value(item, t), rel=1e-9,
                                                      abs=1e-9), t
    assert item.exit_other_columns() == () and not item.pup_surrendered()
    assert all(item.claims_surrender(t) == 0.0 for t in range(s, item.proj_len()))
    assert all(getattr(item, check)() for check in CHECKS)


@pytest.mark.parametrize("point_id", sorted(AGREED))
def test_an_agreed_beitragsfreistellung_holds_from_its_month_on(paid_up, shipped, point_id):
    item, before = paid_up[point_id], shipped[point_id]
    assert item.pup_m() == AGREED[point_id] and before.pup_m() == 0
    s = item.pup_start_t()
    assert s == item.pup_start_mth() == AGREED[point_id] - 1
    assert item.t_start() < s < item.proj_len()
    for t in range(item.t_start(), s):
        assert item.premiums(t) == before.premiums(t), t
        assert item.benefit_pp(t) == before.benefit_pp(t), t
        assert item.res_tariff_pp(t) == pytest.approx(before.res_tariff_pp(t), rel=1e-9,
                                                      abs=1e-6), t
    assert any(before.premiums(t) > 0.0 for t in range(s, item.proj_len()))
    assert all(item.premiums(t) == 0.0 for t in range(s, item.proj_len()))
    pup = item.pup_sum_pp()
    kept = 1.0 - item.param("charge_surr_av_once")
    assert pup == pytest.approx(kept * before.res_tariff_pp(s) / unit_value(item, s), rel=1e-9)
    assert item.res_tariff_pp(s) == pytest.approx(kept * before.res_tariff_pp(s), rel=1e-9)
    factors = plan_factors()
    for t in range(s, item.proj_len()):
        assert item.benefit_pp(t) == pytest.approx(
            pup * factors[item.benefit_schedule_id(), item.policy_year(t)], rel=1e-12), t
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_missed_minimum_surrenders_the_contract_at_its_reserve(minimum, shipped):
    item, before = minimum[IN_FORCE], shipped[IN_FORCE]
    s = item.pup_start_t()
    assert item.pup_surrendered() and 0.0 < item.pup_sum_pp() < MINIMUM
    reserve = before.res_tariff_pp(s)
    value = reserve - DEDUCTION - item.param("charge_surr_av_once") * reserve
    assert item.pup_surrender_pp(s) == pytest.approx(value, rel=1e-9)
    assert item.exit_other_columns()[0][3] == "claims_surrender"
    left = item.pols_if_at(s, "AFT_DEATH") - item.pols_lapse(s)
    assert item.pols_exit_other(s) == left > 0.0
    assert item.claims_surrender(s) == pytest.approx(value * left, rel=1e-12)
    assert item.pols_if(s + 1) == 0.0
    assert all(item.claims_surrender(t) == 0.0 for t in range(s + 1, item.proj_len()))
    assert all(getattr(item, check)() for check in CHECKS)
    for t in range(s, item.proj_len()):
        assert item.claims(t, "LAPSE") == item.claims(t, "MATURITY") == 0.0, t


def test_no_shipped_point_is_free_of_premium(shipped):
    """No shipped point is paid-up or surrenders; the one further exit a shipped point lists is
    the agreed exchange into a capital-forming insurance, where its ``convert_m`` acts
    (``technical-notes.md``, "The exchange into a capital-forming insurance"): the entry
    ``("convert", convert_rate, convert_pp, "")``, the rate 1.0 in the month of the exchange
    alone and no payment."""
    exchanged = 0
    for point_id in read_points(PRODUCTS_DIR / RLV)[1]:
        item = shipped[point_id]
        assert item.pup_m() == 0, point_id
        assert item.pup_start_mth() == -1 and item.pup_start_t() == -1, point_id
        assert item.pup_sum_pp() == 0.0, point_id
        exits = item.exit_other_columns()
        assert all(name != "pup_surrender" for name, *_ in exits), point_id
        frame = range(item.t_start(), item.proj_len())
        if item.event_acts(item.convert_m()):
            exchanged += 1
            assert [(name, column) for name, _, _, column in exits] == [("convert", "")], point_id
            month = item.event_t(item.convert_m())
            assert all(item.convert_rate(t) == (1.0 if t == month else 0.0) for t in frame), point_id
            assert all(item.convert_pp(t) == 0.0 for t in frame), point_id
        else:
            assert exits == (), point_id
        assert not any(item.is_prem_free(t) or item.claims_surrender(t) != 0.0
                       for t in frame), point_id
    assert exchanged
