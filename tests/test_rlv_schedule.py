"""The sum of RLV on its plan (``docs/core.md``, "The sum on a plan and the paid-up term
assurance"; ``products/risikolebensversicherung/technical-notes.md``, "The sum on its plan").

The sum of a month is one cell, ``plan_sum_pp(t)``: the level of the sum (``sum_assured``, or
the level that gives ``sum_current_init`` at the valuation date) times the factor of the plan
of the month, the point's ``benefit_schedule_id`` and, from the agreed change of plan
``schedule_change_m`` on, the plan of the hook ``benefit_schedule_next()``. The oracle runs a
working copy of the core and the product, run against run, never against a stored number:

- *A sum at the valuation date and a change of plan* (``sum_current_init`` on the point in
  force, a change of plan on it and on a new-business point, the hook naming another plan of
  the shipped table): the sum is the shipped one scaled to the stated sum before the change
  and follows the new plan's factors from the month of the change on; every check is true.
- *A policy term beyond the rows of the plan:* the point is refused with the error that names
  ``benefit_schedule_id``, the plan and the year, not with a bare ``KeyError``.
- *Without a fixture nothing:* on every shipped point the plan of every month is the point's
  and the read cells give the columns.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import (MODELS, PRODUCTS_DIR, edit_point, product_copy, raised_value_error,
                     read_points)

RLV = "risikolebensversicherung"
# The point in force (konstant, 30 years, 144 months in force) with a stated sum at the
# valuation date and a change of plan; a new-business point (konstant, 25 years) with a
# change of plan alone; the plan the hook names from the change on, 30 rows.
IN_FORCE, NEW = 8, 3
CURRENT = 120000.0
CHANGE = {IN_FORCE: 200, NEW: 61}
NEXT_PLAN = "annuitaet_fallend_3pct"
# The point on linear_fallend (20 rows) whose term the fixture lengthens to 25 years.
SHORT = 4
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


def plan_factors() -> dict[tuple[str, int], float]:
    with (PRODUCTS_DIR / RLV / "benefit_schedule.csv").open(encoding="utf-8",
                                                            newline="") as handle:
        return {(row["schedule_id"], int(row["policy_year"])): float(row["benefit_factor"])
                for row in csv.DictReader(handle)}


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-schedule"), RLV)
    edit_point(folder, IN_FORCE, sum_current_init=str(CURRENT),
               schedule_change_m=str(CHANGE[IN_FORCE]))
    edit_point(folder, NEW, schedule_change_m=str(CHANGE[NEW]))
    model = mx.read_model(folder / MODELS[RLV], name="RlvScheduleFixture")
    model.Projection.cells["benefit_schedule_next"].formula = (
        f"def benefit_schedule_next():\n    return {NEXT_PLAN!r}\n")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def too_long(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-too-long"), RLV)
    edit_point(folder, SHORT, policy_term_m="300", prem_term_m="300")
    model = mx.read_model(folder / MODELS[RLV], name="RlvTooLongFixture")
    yield model.Projection
    model.close()


def test_a_sum_at_the_valuation_date_scales_the_plan_and_a_change_of_plan_follows_its_month(
        changed, shipped):
    item, before = changed[IN_FORCE], shipped[IN_FORCE]
    factors = plan_factors()
    start, change = item.t_start(), item.event_t(CHANGE[IN_FORCE])
    assert item.sum_current_init() == CURRENT and before.sum_current_init() == 0.0
    assert start < change < item.proj_len()
    assert item.benefit_pp(start) == pytest.approx(CURRENT, rel=1e-12)
    scale = CURRENT / before.benefit_pp(start)
    for t in range(start, change):
        assert item.benefit_schedule_mth(t) == before.benefit_schedule_id(), t
        assert item.benefit_pp(t) == pytest.approx(scale * before.benefit_pp(t), rel=1e-12), t
    level = item.sum_level_mth(change)
    assert level == pytest.approx(CURRENT / before.benefit_pp(start) * before.sum_assured(),
                                  rel=1e-12)
    for t in range(change, item.proj_len()):
        assert item.benefit_schedule_mth(t) == NEXT_PLAN, t
        expected = level * factors[NEXT_PLAN, item.policy_year(t)]
        assert item.plan_sum_pp(t) == pytest.approx(expected, rel=1e-12), t
        assert item.benefit_pp(t) == pytest.approx(expected * item.sum_uplift(t), rel=1e-12), t
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_change_of_plan_alone_leaves_the_months_before_it_as_shipped(changed, shipped):
    item, before = changed[NEW], shipped[NEW]
    factors = plan_factors()
    change = item.event_t(CHANGE[NEW])
    for t in range(item.t_start(), change):
        assert item.plan_sum_pp(t) == before.plan_sum_pp(t), t
        assert item.benefit_paid_pp(t) == before.benefit_paid_pp(t), t
    for t in range(change, item.proj_len()):
        assert item.plan_sum_pp(t) == pytest.approx(
            item.sum_assured() * factors[NEXT_PLAN, item.policy_year(t)], rel=1e-12), t
    assert any(item.benefit_pp(t) != before.benefit_pp(t)
               for t in range(change, item.proj_len()))
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_term_beyond_the_rows_of_its_plan_is_refused_by_name(too_long):
    item = too_long[SHORT]
    assert item.benefit_schedule_id() == "linear_fallend"
    message = "benefit_schedule_id 'linear_fallend' has no row for policy year 21"
    with pytest.raises(Exception) as raised:
        item.result_cf()
    assert raised_value_error(raised, message)
    assert message in str(raised.value)
    assert "KeyError" not in str(raised.value).split("Formula traceback:", 1)[0]


def test_without_a_fixture_every_month_follows_the_plan_of_the_point(shipped):
    columns, rows = read_points(PRODUCTS_DIR / RLV)
    for point_id, values in rows.items():
        item = shipped[point_id]
        assert item.sum_current_init() == 0.0 and item.schedule_change_m() == 0, point_id
        assert item.loan_rate_agreed() == float(values[columns.index("loan_rate_agreed")])
        assert item.loan_repay_rate() == float(values[columns.index("loan_repay_rate")])
        assert item.repay_free_m() == int(values[columns.index("repay_free_m")])
        assert item.benefit_schedule_next() == item.benefit_schedule_id(), point_id
        assert all(item.benefit_schedule_mth(t) == item.benefit_schedule_id()
                   for t in range(item.t_start(), item.proj_len())), point_id
