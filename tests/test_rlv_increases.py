"""The increases of RLV's sum on the core's form, each with a waiting period of its own
(``docs/core.md``, "The increases and the waiting period";
``products/risikolebensversicherung/technical-notes.md``, "The increases and their waiting
period").

The tranches of the *Nachversicherungsgarantie* are increases of the core's hook
``sum_increases()``, pairs ``(m, share)``; the sum of a month adds the shares of the increases
held (``sum_increase_factor``), and the § 161 VVG switch runs tranche by tranche, each on its
clock in months (``increase_tranches``, ``suicide_clock_mth``, ``in_suicide_window``). The base
cover's clock starts at the contract date (``contract_date_offset_m``) or at the month of
``suicide_clock_start_m``. The oracle runs a working copy of the core and the product, run
against run, never against a stored number:

- *An increase in month m* (the hook of the copy names one for a new-business point, in a
  month off the anniversary): the sum is the shipped one before m and rises by the share
  from m on; the increase's tranche is switched in its own waiting period from m on and the
  base cover is not; every check is true.
- *The clock of the base cover* (``suicide_clock_start_m`` on one point, a contract date after
  the technical start on another): the window of the base cover starts there.
- *Without a fixture nothing:* on every shipped point the sum of a month is the schedule's
  multiplier of its policy year, the base cover's clock starts at issue and the increases are
  the steps of the schedule; where a point agrees a *Nachversicherung* (``nv_m``, ``nv_sum``),
  its pair ``(nv_m, nv_sum / sum_assured)`` stands behind the steps and the sum of a month adds
  its share from its month on.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
# A new-business point on ``keine`` with an increase of a quarter of the sum in policy month
# 50, off the anniversary; a new-business point whose base cover's clock starts in policy
# month 25; one whose contract date lies six months after the technical start.
INCREASED, MONTH, SHARE = 1, 50, 0.25
CLOCK_POINT, CLOCK_M = 3, 25
OFFSET_POINT, OFFSET = 4, 6
# The point on ``nvg_zwei_erhoehungen``: steps at the anniversaries of policy years 6 and 12.
NVG = 9
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-increases"), RLV)
    edit_point(folder, CLOCK_POINT, suicide_clock_start_m=str(CLOCK_M))
    edit_point(folder, OFFSET_POINT, contract_date_offset_m=str(OFFSET))
    model = mx.read_model(folder / MODELS[RLV], name="RlvIncreaseFixture")
    model.Projection.cells["sum_increases"].formula = (
        "def sum_increases():\n"
        f"    return (({MONTH}, {SHARE!r}),) if point_id == {INCREASED} else ()\n")
    yield model.Projection
    model.close()


def test_an_increase_in_month_m_raises_the_sum_and_opens_its_own_window_from_m(changed,
                                                                                shipped):
    item, before = changed[INCREASED], shipped[INCREASED]
    share = item.param("suicide_share")
    start = item.event_t(MONTH)
    window = item.suicide_window_m()
    assert start % 12 != 0 and before.sum_increases() == ()
    assert start + window < item.proj_len()
    for t in range(item.t_start(), start):
        assert item.increase_tranches(t) == (), t
        assert item.plan_sum_pp(t) == before.plan_sum_pp(t), t
        assert item.sum_uplift(t) == before.sum_uplift(t) == 1.0, t
    for t in range(start, item.proj_len()):
        plan = item.plan_sum_pp(t)
        assert plan == before.plan_sum_pp(t), t
        assert item.increase_tranches(t) == ((start, SHARE),), t
        assert item.benefit_pp(t) == plan * (1.0 + SHARE), t
        inside = t < start + window
        assert item.in_suicide_window(start, t) is inside, t
        # The base cover's window is over (t >= 36 on the inception clock); the increase's
        # tranche alone is switched, for the twelve suicide_years months from its own month.
        assert not item.in_suicide_window(item.suicide_clock_base_mth(), t), t
        expected = plan * (1.0 + SHARE * ((1.0 - share) if inside else 1.0))
        assert item.benefit_paid_pp(t) == pytest.approx(expected, rel=1e-14), t
    assert all(getattr(item, check)() for check in CHECKS)


def test_the_clock_of_the_base_cover_starts_at_its_month_or_at_the_contract_date(changed,
                                                                                 shipped):
    share = changed[CLOCK_POINT].param("suicide_share")
    window = changed[CLOCK_POINT].suicide_window_m()
    for point_id, clock in ((CLOCK_POINT, CLOCK_M - 1), (OFFSET_POINT, OFFSET)):
        item, before = changed[point_id], shipped[point_id]
        assert item.suicide_clock_base_mth() == clock and before.suicide_clock_base_mth() == 0
        for t in range(item.t_start(), clock + window + 12):
            assert item.benefit_pp(t) == before.benefit_pp(t), (point_id, t)
            factor = (1.0 - share) if t < clock + window else 1.0
            assert item.suicide_factor(t) == pytest.approx(factor, rel=1e-14), (point_id, t)
        assert before.suicide_factor(window) == 1.0 != item.suicide_factor(window)
        assert all(getattr(item, check)() for check in CHECKS), point_id


def agreed_increase(item):
    """The pair of the agreed *Nachversicherung* of ``nv_m`` and ``nv_sum``, its share of the
    sum of the base cover; ``()`` where the point agrees none."""
    if item.nv_m() > 0 and item.nv_sum() > 0.0 and item.sum_assured() > 0.0:
        return ((item.nv_m(), item.nv_sum() / item.sum_assured()),)
    return ()


def test_without_a_fixture_the_increases_are_the_steps_of_the_schedule(shipped):
    _columns, rows = read_points(PRODUCTS_DIR / RLV)
    increased = 0
    for point_id in rows:
        item = shipped[point_id]
        assert item.suicide_clock_start_m() == 0 and item.contract_date_offset_m() == 0
        assert item.suicide_clock_base_mth() == 0, point_id
        agreed = agreed_increase(item)
        assert item.sum_increases()[len(item.sum_increases()) - len(agreed):] == agreed
        # the Nachversicherung adds its share from its month on, on the schedule's multiplier
        start = item.event_t(agreed[0][0]) if agreed else item.proj_len()
        increased += start < item.proj_len()
        for t in range(item.t_start(), item.proj_len()):
            expected = item.sum_uplift_y(item.duration(t))
            if t >= start:
                assert not item.is_prem_free(t), (point_id, t)
                expected = expected + agreed[0][1]
            assert item.sum_uplift(t) == expected, (point_id, t)
    assert increased
    item = shipped[NVG]
    assert [m for m, _share in item.sum_increases()] == [61, 133]
    assert [share for _m, share in item.sum_increases()] == [
        item.sum_uplift_y(5) - item.sum_uplift_y(4), item.sum_uplift_y(11) - item.sum_uplift_y(10)]
    assert item.increase_tranches(131) == ((60, item.sum_uplift_y(5) - item.sum_uplift_y(4)),)
    assert all(shipped[point_id].sum_increases() == agreed_increase(shipped[point_id])
               for point_id in rows if shipped[point_id].nvg_schedule_id() == "keine")
