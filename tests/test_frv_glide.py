"""The *Ablaufmanagement* of FRV as a phase of the core (``docs/core.md``, "The pots of an
account, the Garantiestand and the Ablaufmanagement"; FRV's ``technical-notes.md``, "The pots,
the Garantiestand and the Ablaufmanagement").

The core's phase of a month, ``claim_status_mth(t)``, turns ``glide`` from the hook
``glide_start_mth()`` on, -1 in the core, and ``annuity`` at *Rentenbeginn*; FRV overrides the
hook with the start of the glide of its rule, ``payout_t() - glide_months`` where
``glide_rule_id`` glides, and its ramp of the gross return asks the phase. The oracle runs a
working copy of the core and the product, run against run, never against a stored number:

- *The phase on the shipped points:* the points whose rule glides are in ``glide`` in the
  last ``glide_months`` months of the *Aufschubzeit* and nowhere else; every other point never.
- *A fixture start* on a point without a rule: its phase turns ``glide`` from the month the
  hook names, and its gross return ramps there as the ramp of a point with the rule does,
  every month before as shipped, every check true.
- *A hook of -1* on a point with the rule: no month glides and the return is the scenario's.
- *A point that states* ``glide`` at the valuation date is in the phase from it on and turns
  ``annuity`` at *Rentenbeginn*.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

FRV = "fondsgebundene_rentenversicherung"
# A point with the rule standard, a point without one that the fixture lets glide, and a
# point without one that states glide at the valuation date.
RULED, FIXTURE, STATED = 8, 1, 3
CHECKS = ("check_net_cf", "check_prem_split", "check_units_roll_fwd", "check_av_roll_fwd",
          "check_benefit_funding", "check_pols_roll_fwd", "check_acq_charge")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(FRV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("frv-glide"), FRV)
    edit_point(folder, STATED, claim_status="glide")
    model = mx.read_model(folder / MODELS[FRV], name="FrvGlideFixture")
    model.Projection.cells["glide_start_mth"].formula = (
        "def glide_start_mth():\n"
        f"    if point_id == {RULED}:\n"
        "        return -1\n"
        f"    if point_id == {FIXTURE}:\n"
        "        return payout_t() - param('glide_months')\n"
        "    return -1\n")
    yield model.Projection
    model.close()


def test_the_points_with_a_rule_glide_in_the_last_months_alone(shipped):
    _columns, rows = read_points(PRODUCTS_DIR / FRV)
    months = shipped[RULED].param("glide_months")
    ruled = []
    for point_id in rows:
        item = shipped[point_id]
        end = item.payout_t()
        start = max(0, end - months) if item.ablauf_flag() else -1
        assert item.glide_start_mth() == start, point_id
        if item.ablauf_flag():
            ruled.append(point_id)
        for t in range(item.t_start(), min(item.proj_len(), end + 2)):
            phase = item.claim_status_mth(t)
            if t >= end:
                assert phase == "annuity", (point_id, t)
            elif start >= 0 and t >= start:
                assert phase == "glide" and item.is_glide_mth(t), (point_id, t)
            else:
                assert phase != "glide" and not item.is_glide_mth(t), (point_id, t)
    assert RULED in ruled


def test_a_fixture_start_lets_a_point_without_a_rule_glide_on_the_ramp(changed, shipped):
    item, before, ruled = changed[FIXTURE], shipped[FIXTURE], shipped[RULED]
    end, months = item.payout_t(), item.param("glide_months")
    mmkt = item.param("mmkt_return_ann")
    assert not item.ablauf_flag() and item.glide_start_mth() == end - months
    for t in range(item.t_start(), end):
        base = before.fund_return_gross_ann(t)
        if t < end - months:
            assert item.claim_status_mth(t) == "none", t
            assert item.fund_return_gross_ann(t) == base, t
            assert item.unit_price(t) == before.unit_price(t), t
        else:
            assert item.claim_status_mth(t) == "glide", t
            step = (months - (end - 1 - t)) / float(months)
            assert item.fund_return_gross_ann(t) == pytest.approx(
                base + (mmkt - base) * step, rel=1e-12), t
    assert item.fund_return_gross_ann(end - 1) == pytest.approx(mmkt, rel=1e-12)
    assert item.claim_status_mth(end) == "annuity"
    assert ruled.claim_status_mth(ruled.payout_t() - 1) == "glide"
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_hook_of_minus_one_stops_the_glide_of_a_point_with_a_rule(changed, shipped):
    item, before = changed[RULED], shipped[RULED]
    assert item.ablauf_flag() and item.glide_start_mth() == -1
    gliding = 0
    for t in range(item.t_start(), item.payout_t()):
        assert item.claim_status_mth(t) == "none", t
        table = item.data.fund_scenario_table_dict_of(
            item.table_generation(item.data.fund_scenario_table_generations()))
        assert item.fund_return_gross_ann(t) == float(
            table["gross_return_ann"][(item.scenario_id(), item.policy_year(t))]), t
        gliding += before.is_glide_mth(t)
    assert gliding == before.param("glide_months")
    assert all(getattr(item, check)() for check in CHECKS)


def test_a_point_stating_glide_is_in_the_phase_from_the_valuation_date(changed, shipped):
    item, before = changed[STATED], shipped[STATED]
    assert item.claim_status() == "glide" and not item.ablauf_flag()
    end, months = item.payout_t(), item.param("glide_months")
    for t in range(item.t_start(), end):
        assert item.claim_status_mth(t) == "glide", t
        if t < end - months:
            assert item.fund_return_gross_ann(t) == before.fund_return_gross_ann(t), t
    assert item.claim_status_mth(end) == "annuity"
    assert all(getattr(item, check)() for check in CHECKS)
