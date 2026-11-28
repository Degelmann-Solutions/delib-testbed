"""The benefits after the annuitant's death in payment in the core (``docs/core.md``, "The
benefits after a death in payment"): the form of the benefit on death, the run-off of the
guarantee as a state of its own and the refund.

- *The read cell* ``annuity_death_form()`` gives the column on every shipped point of every
  product (Sofort reads it in its own cell, which refuses the forms it does not compute).
- *Without a fixture nothing:* on every shipped point of every product the hook of the
  amounts is 0.0, so the guarantee stream is 0 in every month, and RV's shipped points pay
  no refund.
- *The guarantee runs off:* in a scratch copy of RV whose hooks of the amounts carry fixed
  values, a point ahead of its annuity with the form ``guarantee_period`` carries the
  deaths in payment into the run-off; the guarantee payments are the guaranteed instalment
  times the deaths in payment of the months before, computed in the test from the count in
  payment and the monthly rate, above 0 in the guarantee and 0 from its end on; a point set
  into ``guarantee_runoff`` at the valuation date starts in the state with every policy and
  ends exactly at the end of the guarantee left; a refund form lets nothing run on.
- *The refund:* ``premium_refund_less_annuity`` and ``capital_less_annuity`` pay the
  premiums or the capital less the annuities paid, computed in the test month by month, not
  below 0 and 0 outside the payout; another value of the list raises with its name where a
  formula reads the form.

The values of the fixtures are settings of this test; the tests read shipped points and
change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points
from test_event_form import add_cells, projection_file

RV = "klassische_rentenversicherung"
GUAR, SUR, CAPITAL = 100.0, 10.0, 30000.0
# point -> the columns the fixture changes
POINTS = {
    1: {"annuity_death_form": "premium_refund_less_annuity"},
    2: {"annuity_death_form": "capital_less_annuity"},
    6: {"claim_status": "guarantee_runoff", "annuity_duration_m_init": "24",
        "guarantee_m_left_init": "30"},
    7: {"annuity_death_form": "lump_sum"},
}
GUARANTEE_POINT = 3          # as shipped: guarantee_period, 180 months, monthly in advance
REFUND_FORMS = {1: "premium_refund_less_annuity", 2: "capital_less_annuity"}

HOOKS = '''

def payout_guar_pp():
    """The guaranteed annuity a month a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return {guar}.get(point_id, 0.0)


def payout_sur_pp():
    """The annuity from surplus a month a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return {sur}.get(point_id, 0.0)


def payout_capital_pp():
    """The capital at Rentenbeginn a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return {capital}.get(point_id, 0.0)
'''


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


@pytest.fixture(scope="module")
def copy(tmp_path_factory):
    """A scratch copy of RV with the fixture's points and hooks, read as a modelx model."""
    folder = product_copy(tmp_path_factory.mktemp("annuity-death"), RV)
    for point_id, columns in POINTS.items():
        edit_point(folder, point_id, **columns)
    paid = [*POINTS, GUARANTEE_POINT]
    add_cells(projection_file(folder, RV), HOOKS.format(
        guar=dict.fromkeys(paid, GUAR), sur=dict.fromkeys(paid, SUR), capital={2: CAPITAL}))
    model = mx.read_model(folder / MODELS[RV], name="AnnuityDeathProbe")
    yield model
    model.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cell_gives_the_form_and_no_guarantee_is_paid_without_a_hook(
        product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        stated = fields[columns.index("annuity_death_form")]
        if product != "sofortrente":
            assert item.annuity_death_form() == stated, (product, point_id)
        for t in months(item):
            assert item.claims_guarantee(t) == 0.0, (product, point_id, t)


def test_the_shipped_points_of_rv_pay_no_refund(product_models):
    projection = product_models(RV).Projection
    for point_id in read_points(PRODUCTS_DIR / RV)[1]:
        item = projection[point_id]
        for t in months(item):
            assert item.payout_refund(t) == 0.0, (point_id, t)


def test_the_deaths_in_payment_run_off_to_the_end_of_the_guarantee(copy):
    item = copy.Projection[GUARANTEE_POINT]
    assert item.annuity_death_form() == "guarantee_period"
    assert item.annuity_cycle() == 1 and item.annuity_timing() == "advance"
    start, end = item.annuity_start_mth(), item.guarantee_end_mth()
    assert start > item.t_start() and end == start + item.guarantee_period_m() < item.proj_len()
    died, paid = 0.0, []
    for t in months(item):
        runoff = item.pols_guar_runoff(t)
        assert runoff == pytest.approx(died if start <= t < end else 0.0, rel=1e-12, abs=0.0), t
        stream = item.claims_guarantee(t)
        if start <= t < end:
            assert stream == pytest.approx(GUAR * died, rel=1e-12, abs=0.0), t
        else:
            assert stream == 0.0, t
        if stream > 0.0:
            paid.append(t)
        died += item.pols_payout(t) * item.mort_rate_mth(t)
    assert paid[0] == start + 1 and paid[-1] == end - 1


def test_a_point_in_the_run_off_starts_in_the_state_and_ends_with_the_guarantee(copy):
    item = copy.Projection[6]
    assert item.claim_status() == "guarantee_runoff" and item.guarantee_m_left() == 30
    end = item.guarantee_end_mth()
    assert end == item.duration_m_init() + 30
    for t in months(item):
        if t < end:
            assert item.pols_guar_runoff(t) == item.pols_if_init(), t
            assert item.claims_guarantee(t) == GUAR * item.pols_if_init(), t
        else:
            assert item.pols_guar_runoff(t) == 0.0 == item.claims_guarantee(t), t
        assert item.annuity_refund_pp(t) == 0.0


@pytest.mark.parametrize("point_id", sorted(REFUND_FORMS))
def test_the_refund_is_the_base_less_the_annuities_paid_never_below_zero(point_id, copy):
    item = copy.Projection[point_id]
    assert item.annuity_death_form() == REFUND_FORMS[point_id]
    start = item.annuity_start_mth()
    assert item.t_start() < start < item.guarantee_end_mth()
    premiums, annuities, seen = item.prem_cum_pp_init(), item.annuity_paid_cum_pp_init(), set()
    for t in months(item):
        premiums += item.prem_inst_pp(t)
        annuities += item.payout_guar_inst_pp(t) + item.payout_sur_inst_pp(t)
        base = premiums if point_id == 1 else CAPITAL
        refund = item.annuity_refund_pp(t)
        assert refund >= 0.0
        if t < start:
            assert refund == 0.0, t
            continue
        assert refund == pytest.approx(max(0.0, base - annuities), rel=1e-12, abs=1e-9), t
        assert item.pols_guar_runoff(t) == 0.0, t
        assert item.payout_refund(t) == pytest.approx(
            refund * item.pols_payout(t) * item.mort_rate_mth(t), rel=1e-12, abs=0.0)
        seen.add(refund > 0.0)
    assert seen == {True, False}


def test_a_form_the_core_does_not_build_raises_with_its_name(copy):
    item = copy.Projection[7]
    t = item.annuity_start_mth()
    assert item.annuity_death_form() == "lump_sum"
    with pytest.raises(Exception, match="annuity_death_form lump_sum is not built"):
        item.annuity_refund_pp(t)
    with pytest.raises(Exception, match="annuity_death_form lump_sum is not built"):
        item.pols_guar_runoff(t)
