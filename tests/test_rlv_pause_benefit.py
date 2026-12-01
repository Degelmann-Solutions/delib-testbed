"""The premium pause that lowers the benefit in RLV (``docs/core.md``, "The status and the
phases"; ``products/risikolebensversicherung/technical-notes.md``, "The premium pause").

A contract ``paused`` with ``pause_m_left`` above 0 and ``pause_effect`` ``benefit`` or
``reserve`` pays nothing in the pause; from its end on the premium stays and the sum falls by the
missed instalments over the first-order value per 1 EUR of sum at that month. Run against run on
working copies of the product, never against a stored number:

- *Point 4 (monthly) set to paused for six months:* the missed instalments are the six
  instalments of the pause, the sum is whole in the pause and lower by the cut from its end on,
  the reserve death benefit with it; the premium after the pause is that of the shipped point.
- *``reserve``* is the same calculation as ``benefit``.
- *Another value of the column* (``term``) and *the point as shipped:* nothing changes, no error.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

RLV = "risikolebensversicherung"
POINT = 4
MONTHS = 6


def fixture(tmp_path_factory, name: str, **changes: str):
    folder = product_copy(tmp_path_factory.mktemp(name), RLV)
    edit_point(folder, POINT, prem_status="paused", pause_m_left=str(MONTHS), **changes)
    return mx.read_model(folder / MODELS[RLV], name=name)


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def paused(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvPauseBenefitFixture")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def reserve(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvPauseReserveFixture", pause_effect="reserve")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def other(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvPauseTermFixture", pause_effect="term")
    yield model.Projection
    model.close()


def test_the_missed_instalments_cut_the_sum_from_the_end_of_the_pause(paused, shipped):
    item, before = paused[POINT], shipped[POINT]
    end = item.pause_benefit_end_mth()
    assert end == item.duration_m_init() + MONTHS
    missed = item.pause_missed_pp()
    assert missed == pytest.approx(MONTHS * item.prem_gross_level_pp() / 12, rel=0.2)
    assert all(item.premiums(t) == 0.0 for t in range(item.t_start(), end))
    unit = item.pause_unit_value()
    assert unit > 0.0
    cut = item.pause_sum_cut_pp()
    assert cut == pytest.approx(missed / unit) and cut > 0.0
    for t in range(item.t_start(), item.proj_len()):
        full = before.benefit_paying_pp(t)
        if t < end:
            assert item.benefit_sum_pp(t) == full, t
        else:
            assert item.benefit_sum_pp(t) == pytest.approx(
                full - cut * item.benefit_factor(t)), t
            assert item.res_death_pp(t) == pytest.approx(
                before.res_death_pp(t) - cut * item.benefit_factor(12 * item.duration(t))), t
            assert item.premiums(t) == before.premiums(t), t
    assert item.prem_gross_level_pp() == before.prem_gross_level_pp()


def test_reserve_is_the_same_calculation_as_benefit(paused, reserve):
    a, b = paused[POINT], reserve[POINT]
    assert b.pause_benefit_end_mth() == a.pause_benefit_end_mth() >= 0
    assert b.pause_sum_cut_pp() == a.pause_sum_cut_pp() > 0.0
    assert all(b.benefit_sum_pp(t) == a.benefit_sum_pp(t) for t in range(b.t_start(), b.proj_len()))


def test_another_value_of_the_column_changes_nothing(other, shipped):
    item, before = other[POINT], shipped[POINT]
    assert item.pause_effect() == "term"
    assert item.pause_benefit_end_mth() == -1
    assert item.pause_missed_pp() == item.pause_unit_value() == item.pause_sum_cut_pp() == 0.0
    for t in range(item.t_start(), item.proj_len()):
        assert item.benefit_sum_pp(t) == before.benefit_sum_pp(t), t
        assert item.res_death_pp(t) == before.res_death_pp(t), t


def test_a_point_that_is_not_paused_is_untouched(shipped):
    item = shipped[POINT]
    assert item.pause_effect() == "benefit"
    assert item.pause_benefit_end_mth() == -1
    assert item.pause_missed_pp() == item.pause_unit_value() == item.pause_sum_cut_pp() == 0.0
    assert all(item.benefit_sum_pp(t) == item.benefit_paying_pp(t)
               for t in range(item.t_start(), item.proj_len()))
