"""The Basisrente on the payout of the core (``docs/core.md``, "The Basisrente on the payout of
the core").

- *The factor and the present value:* Basis' applied *Rentenfaktor* is the core's
  ``rf_applied`` by ``rf_form`` times its option reduction, the guaranteed factor the column
  ``rf_guar_pp``, the current factor ``rf_curr`` the insurer's table; the diagnostic
  ``annuity_pv_first`` is the core's ``annuity_pv_of`` at *Rentenbeginn* at the *Rechnungszins*
  of the point's generation.

The tests read shipped points and change a scratch copy only.
"""
from __future__ import annotations

import pytest

from helpers import OLD_POINTS

BASIS = "basisrente"


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[BASIS] + 1))
def test_the_factor_and_the_present_value_are_the_core_s(point_id, product_models):
    item = product_models(BASIS).Projection[point_id]
    assert item.rf_form() == "guar_max"
    # Basis leads no male share of a unisex blend: the first-order rate is the own sex's
    assert item.mort_tariff_unisex() == 0
    assert item.annuity_pv_first() == item.annuity_pv_of(
        item.annuity_start_mth(), item.annuity_cycle(), item.annuity_timing(),
        item.guarantee_period_m(), item.annuity_term_m(), item.annuity_esc_rate(),
        item.generation_rechnungszins(), item.annuity_mort_access_basis("M", "annuity"),
        item.annuity_mort_access_basis("F", "annuity"))
    assert item.annuity_pv_first() > 0.0
    if item.is_payout_init():
        return
    assert item.rf_guar() == float(item.model_point()["rf_guar_pp"])
    assert item.rf_curr() == item.rentenfaktor_curr() > 0.0
    assert item.rentenfaktor_applied() == (max(item.rf_guar(), item.rf_curr())
                                           * item.rf_option_factor())
