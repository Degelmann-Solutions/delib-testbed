"""The premium pause that lowers the benefit in BU (``docs/core.md``, "The status and the
phases"; ``products/berufsunfaehigkeit/technical-notes.md``, "The premium pause").

A contract ``paused`` with ``pause_m_left`` above 0 and ``pause_effect`` ``benefit`` or
``reserve`` pays nothing in the pause; from its end on the premium stays and the monthly
*BU-Rente* falls by the missed instalments over the first-order value per 1 EUR of *BU-Rente*
at that month. Run against run on working copies of the product, never against a stored number:

- *Point 1 (monthly) set to paused for six months:* the missed instalments are the six
  instalments of the pause, the *BU-Rente* is whole in the pause and lower by the cut from its
  end on, the reserve of the active lives is the shipped one before the end and lower by the
  missed instalments in the month of the end.
- *``reserve``* is the same calculation as ``benefit``.
- *Another value of the column* (``term``) and *the point as shipped:* nothing changes, no error.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import numpy as np
import pytest

from helpers import MODELS, edit_point, product_copy

BU = "berufsunfaehigkeit"
POINT = 1
MONTHS = 6


def fixture(tmp_path_factory, name: str, **changes: str):
    folder = product_copy(tmp_path_factory.mktemp(name), BU)
    edit_point(folder, POINT, prem_status="paused", pause_m_left=str(MONTHS), **changes)
    return mx.read_model(folder / MODELS[BU], name=name)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection


@pytest.fixture(scope="module")
def paused(tmp_path_factory):
    model = fixture(tmp_path_factory, "BuPauseBenefitFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def reserve(tmp_path_factory):
    model = fixture(tmp_path_factory, "BuPauseReserveFixture", pause_effect="reserve")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def other(tmp_path_factory):
    model = fixture(tmp_path_factory, "BuPauseTermFixture", pause_effect="term")
    yield model.Projection
    model.close()


def test_the_missed_instalments_cut_the_rente_from_the_end_of_the_pause(paused, shipped):
    item, before = paused[POINT], shipped[POINT]
    end = item.pause_benefit_end_mth()
    assert end == item.duration_m_init() + MONTHS
    missed = item.pause_missed_pp()
    expected = sum(item.beitragsverrechnung() * item.prem_gross_pp(t) * item.prem_freq_load() / 12.0
                   for t in range(MONTHS))
    assert missed == pytest.approx(expected) and missed > 0.0
    unit = item.pup_unit_value(end)
    assert unit > 0.0
    cut = item.pause_rente_cut_mth()
    assert cut == pytest.approx(missed / unit) and cut > 0.0
    assert all(not item.prem_due(t) for t in range(MONTHS))
    for t in range(item.t_start(), item.proj_len()):
        full = before.bu_rente_pp(t)
        if item.duration_mth(t) < end:
            assert item.bu_rente_pp(t) == full, t
        else:
            assert item.bu_rente_pp(t) == pytest.approx(max(0.0, full - cut)), t
            assert item.bu_rente_pp(t) < full, t
            assert item.prem_due(t) == before.prem_due(t), t
    assert item.prem_gross_pp(MONTHS) == before.prem_gross_pp(MONTHS)


def test_the_reserve_of_the_active_lives_falls_by_the_missed_instalments_at_the_end(paused, shipped):
    item, before = paused[POINT], shipped[POINT]
    end = item.pause_benefit_end_mth()
    first = end - item.duration_m_init()
    for t in range(item.t_start(), first):
        assert item.res_tariff_pp(t) == before.res_tariff_pp(t), t
    assert item.res_tariff_pp(first) == pytest.approx(
        before.res_tariff_pp(first) - item.pause_missed_pp())
    cut = item.pause_rente_cut_mth()
    for t in range(first, item.proj_len()):
        s = item.duration_m_init() + t
        assert item.res_life_values(s)[0] == pytest.approx(
            before.res_life_values(s)[0] - cut * item.pup_unit_value(s)), t
        for a, b in zip(item.res_life_values(s)[1:], before.res_life_values(s)[1:]):
            assert np.array_equal(a, b), t


def test_reserve_is_the_same_calculation_as_benefit(paused, reserve):
    a, b = paused[POINT], reserve[POINT]
    assert b.pause_benefit_end_mth() == a.pause_benefit_end_mth() >= 0
    assert b.pause_rente_cut_mth() == a.pause_rente_cut_mth() > 0.0
    assert all(b.bu_rente_pp(t) == a.bu_rente_pp(t) for t in range(b.t_start(), b.proj_len()))


def test_another_value_of_the_column_changes_nothing(other, shipped):
    item, before = other[POINT], shipped[POINT]
    assert item.pause_effect() == "term"
    assert item.pause_benefit_end_mth() == -1
    assert item.pause_missed_pp() == item.pause_rente_cut_mth() == 0.0
    end = item.duration_m_init() + MONTHS
    for t in range(item.t_start(), item.proj_len()):
        assert item.bu_rente_pp(t) == before.bu_rente_pp(t), t
    for s in range(end - 1, end + 3):
        for a, b in zip(item.res_life_values(s), before.res_life_values(s)):
            assert np.array_equal(a, b), s


def test_a_point_that_is_not_paused_is_untouched(shipped):
    item = shipped[POINT]
    assert item.pause_effect() == "benefit"
    assert item.pause_benefit_end_mth() == -1
    assert item.pause_missed_pp() == item.pause_rente_cut_mth() == 0.0
