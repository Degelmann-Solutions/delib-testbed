"""The core's reserve of the Kapitallebensversicherung through a top-up of the effect ``benefit`` or ``prem_buyout``.

A scratch copy of the product carries a top-up of 5000.0 in month 37 on point 1 (``benefit``) and on point 3
(``prem_buyout``). The flows of the reserve from the top-up's month on carry its effect, so the reserve there is the
*Deckungskapital* after it; the top-up itself is a flow of ``res_survival_pp`` at the end of the month before, and
``res_prem_pp`` does not count it a second time. The reserve of every month before is that of the shipped point.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, product_copy, edit_point

KLV = "kapitallebensversicherung"


@pytest.mark.parametrize("point_id, effect", [(1, "benefit"), (3, "prem_buyout")])
def test_the_core_reserve_follows_the_deckungskapital_through_a_topup(product_models, tmp_path, point_id, effect):
    plain = product_models(KLV).Projection[point_id]
    shipped = [plain.res_tariff_pp(t) for t in range(plain.proj_len())]
    assert all(plain.topup_res_month_pp(t) == 0.0 for t in range(plain.proj_len()))
    assert all(plain.res_survival_pp(t) == 0.0 for t in range(plain.proj_len() - 1))

    folder = product_copy(tmp_path, KLV)
    edit_point(folder, point_id, topup_m="37", topup_amount="5000.0", topup_effect=effect)
    model = mx.read_model(folder / MODELS[KLV], name=f"TopupReserveProbe{point_id}")
    try:
        item = model.Projection[point_id]
        for t in range(0, item.proj_len(), 12):
            assert item.res_tariff_pp(t) == pytest.approx(item.res_pp(item.duration(t), "res"),
                                                           rel=1e-9, abs=1e-6), t
        t_z = item.event_t(item.topup_m())
        assert item.topup_res_month_pp(t_z) > 0.0
        if effect == "prem_buyout":
            assert item.topup_res_month_pp(t_z) == item.topup_amount()
        assert item.res_survival_pp(t_z - 1) == -item.topup_res_month_pp(t_z)
        assert item.res_prem_pp(t_z) > 0.0
        for t in range(t_z):
            assert item.res_tariff_pp(t) == pytest.approx(shipped[t], abs=1e-6), t
        assert item.check_res_roll_fwd() and item.check_net_cf()
    finally:
        model.close()
