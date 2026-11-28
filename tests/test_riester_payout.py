"""The Riester-Rente on the payout of the core (``docs/core.md``, "The Riester-Rente on the
payout of the core").

- *The phase:* on every shipped point *Rentenbeginn* is the core's ``ret_start_mth``, the
  policy months ``12 (ret_age - issue_age)``; the phase ``claim_status_mth`` turns
  ``annuity`` there, and the accumulation (``is_accum``), the contribution and the Zulage
  fall before it alone. Schema point 19, in the call phase at the valuation date,
  accumulates up to *Rentenbeginn* as point 6 does.
- *The shift:* a scratch copy gives point 21 the values of ``helpers.RIESTER_PAYOUT_POINTS``,
  a start twelve months early inside its window: the account converts a year earlier, and a
  start off a policy anniversary raises with its month.

The values of the fixtures are settings of this test; the tests read shipped points and
change a scratch copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import (MODELS, OLD_POINTS, PRODUCTS_DIR, RIESTER_PAYOUT_POINTS, edit_point,
                     product_copy, read_points, set_points)

RIESTER = "riester_rente"


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


POINTS = sorted(read_points(PRODUCTS_DIR / RIESTER)[1])


@pytest.mark.parametrize("point_id", POINTS)
def test_the_phase_turns_annuity_at_the_core_s_rentenbeginn(point_id, product_models):
    item = product_models(RIESTER).Projection[point_id]
    assert item.claim_status() in ("none", "call_phase")
    start = 12 * (item.ret_age() - item.issue_age())
    assert item.annuity_start_mth() == item.ret_start_mth() == start
    t_conv = start - item.clock_offset_mth()
    assert item.t_conv() == t_conv == 12 * item.k_conv() and 0 < t_conv < item.proj_len()
    for t in months(item):
        ahead = t < t_conv
        assert item.is_accum(t) == item.in_deferment(t) == ahead, t
        assert (item.claim_status_mth(t) == "annuity") == (not ahead), t
        if not ahead:
            assert not item.prem_due(t) and item.prem_inst_pp(t) == 0.0, t
    for k in range(item.proj_len_y()):
        assert item.is_accum_y(k) == (k < item.k_conv()), k
        if k > item.k_conv():
            assert item.zulage_pp(k) == 0.0 and item.eigenbeitrag_pp(k) == 0.0, k


def test_the_call_phase_accumulates_up_to_rentenbeginn(product_models):
    """Schema point 19 states ``call_phase`` at the valuation date; it descends from point 6."""
    projection = product_models(RIESTER).Projection
    item, origin = projection[19], projection[6]
    assert item.claim_status() == "call_phase" and origin.claim_status() == "none"
    assert item.t_conv() == origin.t_conv()
    for t in months(item):
        phase = "call_phase" if t < item.t_conv() else "annuity"
        assert item.claim_status_mth(t) == phase, t
        assert item.is_accum(t) == origin.is_accum(t), t
        assert item.prem_inst_pp(t) == origin.prem_inst_pp(t), t


@pytest.fixture(scope="module")
def shifted(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-shift"), RIESTER)
    set_points(folder, RIESTER_PAYOUT_POINTS)
    edit_point(folder, 22, ret_shift_m="-6")
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterShiftProbe")
    yield model
    model.close()


def test_a_shift_moves_the_conversion_and_off_the_anniversary_raises(shifted, product_models):
    item = shifted.Projection[21]
    origin = product_models(RIESTER).Projection[8]
    assert item.ret_shift_m() == -12 and item.ret_age_earliest() == 62
    assert item.ret_start_mth() == origin.ret_start_mth() - 12
    assert item.k_conv() == origin.k_conv() - 1 and item.t_conv() == origin.t_conv() - 12
    t = item.t_conv()
    assert item.is_accum(t - 1) and not item.is_accum(t)
    assert item.claim_status_mth(t) == "annuity"
    assert item.prem_inst_pp(t - 12) > 0.0 == item.prem_inst_pp(t)
    with pytest.raises(Exception, match="falls on no policy anniversary"):
        shifted.Projection[22].k_conv()
    assert OLD_POINTS[RIESTER] == 13
