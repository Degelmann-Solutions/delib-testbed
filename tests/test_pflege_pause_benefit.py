"""The premium pause that lowers the benefit in Pflege (``docs/core.md``, "The status and the
phases"; ``products/pflegerentenversicherung/technical-notes.md``, "The premium pause").

A contract ``paused`` with ``pause_m_left`` above 0 and ``pause_effect`` ``benefit`` or
``reserve`` pays nothing in the pause; at its end the *Pflegerente* of the active lives falls
by the missed instalments over the first-order value of the *Pflegerente* at that month, the
premium stays. Run against run on working copies of the product, never against a stored number:

- *The active point in force set to paused for six months:* the missed instalments are the six
  instalments of the pause, the factor at the end is one minus their share of the value, the
  active lives carry the cut *Pflegerente* from the end on and the shipped one before; the
  *Pflegerente* paid to the lives in care at the end is the shipped one; every check is true.
- *``reserve``* is the same calculation as ``benefit``.
- *Another value of the column* (``term``) and *the point as shipped:* nothing changes, no error.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

PFLEGE = "pflegerentenversicherung"
POINT = 11
MONTHS = 6
CHECKS = ("check_esc_ledger", "check_net_cf", "check_pols_roll_fwd", "check_states",
          "check_waiver", "check_prem_equiv")


def fixture(tmp_path_factory, name: str, **changes: str):
    folder = product_copy(tmp_path_factory.mktemp(name), PFLEGE)
    edit_point(folder, POINT, prem_status="paused", pause_m_left=str(MONTHS), **changes)
    return mx.read_model(folder / MODELS[PFLEGE], name=name)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(PFLEGE).Projection


@pytest.fixture(scope="module")
def paused(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegePauseBenefitFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def reserve(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegePauseReserveFixture", pause_effect="reserve")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def other(tmp_path_factory):
    model = fixture(tmp_path_factory, "PflegePauseTermFixture", pause_effect="term")
    yield model.Projection
    model.close()


def test_the_missed_instalments_cut_the_rente_of_the_active_lives_at_the_end(paused, shipped):
    item, before = paused[POINT], shipped[POINT]
    end = item.pause_benefit_end_t()
    assert end == item.duration_m_init() + MONTHS - item.clock_offset_mth()
    missed = item.pause_missed_pp()
    expected = sum(before.premium_mth_pp_mth(t) * before.prem_cycle()
                   for t in range(item.t_start(), end) if before.prem_due_tariff(t))
    assert missed == pytest.approx(expected) and missed > 0.0
    value = item.res_rente_values(end, False)[0]
    assert value > 0.0
    factor = item.pause_rente_factor()
    assert factor == pytest.approx(1.0 - missed / value) and 0.0 < factor < 1.0
    assert not item.rente_ledger_neutral() and before.rente_ledger_neutral()
    assert all(not item.premiums(t) for t in range(item.t_start(), end))
    assert any(before.premiums(t) for t in range(item.t_start(), end))
    assert item.rente_act_factor(end) == pytest.approx(factor)
    for t in range(item.t_start(), item.proj_len()):
        if t != end:
            assert item.rente_act_factor(t) == 1.0, t
    for t in range(item.t_start(), end):
        assert item.rente_ledger(t) == before.rente_ledger(t), t
    count = before.pols_ledger(end)[0]
    assert item.rente_ledger(end)[0] == pytest.approx(factor * item.pols_ledger(end)[0], rel=1e-9)
    assert item.pols_ledger(end)[0] == pytest.approx(count)
    assert item.rente_ledger(end)[1] == before.rente_ledger(end)[1]


def test_the_premium_stays_after_the_pause(paused, shipped):
    item, before = paused[POINT], shipped[POINT]
    end = item.pause_benefit_end_t()
    for t in range(end, item.proj_len()):
        assert item.prem_due(t) == before.prem_due(t), t
        assert item.premium_mth_pp_mth(t) == before.premium_mth_pp_mth(t), t


def test_the_reserve_and_the_payment_follow_the_cut(paused, shipped):
    item, before = paused[POINT], shipped[POINT]
    end = item.pause_benefit_end_t()
    for t in range(item.t_start(), end):
        assert item.claims(t, "ANNUITY") == before.claims(t, "ANNUITY"), t
    assert item.res_active_value(end, False) < before.res_active_value(end, False)
    assert item.res_active_value(end + 12, False) < before.res_active_value(end + 12, False)


def test_every_check_holds(paused):
    item = paused[POINT]
    assert all(getattr(item, check)() for check in CHECKS)


def test_reserve_is_the_same_calculation_as_benefit(paused, reserve):
    a, b = paused[POINT], reserve[POINT]
    assert b.pause_benefit_end_t() == a.pause_benefit_end_t() >= 0
    assert b.pause_rente_factor() == a.pause_rente_factor() < 1.0


def test_another_value_of_the_column_changes_nothing(other, shipped):
    item, before = other[POINT], shipped[POINT]
    assert item.pause_effect() == "term"
    assert item.pause_benefit_end_t() == -1
    assert item.pause_missed_pp() == 0.0 and item.pause_rente_factor() == 1.0
    assert item.rente_ledger_neutral()
    for t in range(item.t_start(), item.proj_len(), 7):
        assert item.rente_act_factor(t) == 1.0, t
        assert item.claims(t, "ANNUITY") == before.claims(t, "ANNUITY"), t


def test_a_point_that_is_not_paused_is_untouched(shipped):
    item = shipped[POINT]
    assert item.pause_effect() == "benefit"
    assert item.pause_benefit_end_t() == -1
    assert item.pause_missed_pp() == 0.0 and item.pause_rente_factor() == 1.0
    assert item.rente_ledger_neutral()
