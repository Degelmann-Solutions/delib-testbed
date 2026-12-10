"""The core's reserve of the Kapitallebensversicherung before an agreed *Beitragsfreistellung*.

The uplift of the election year is a flow of the month before the first paid-up month,
``bfz_res_month_pp`` of that month, which ``res_survival_pp`` of the month before subtracts; the reserve before
the election is the *Deckungskapital* of the paying contract. On the shipped point 11 the flow stands in one month
only, on point 12 (the election fails) it is zero. On scratch copies with an election on point 1 and a partial one
on point 9 the reserve follows ``res_pp`` in every policy year, and on point 1 the months before the flow are those
of the shipped point.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, product_copy, edit_point

KLV = "kapitallebensversicherung"


def months(item):
    return range(item.t_start(), item.proj_len())


def policy_year_starts(item):
    return [t for t in months(item) if item.duration_mth(t) % 12 == 0]


def test_the_flow_stands_in_one_month_on_point_11(product_models):
    item = product_models(KLV).Projection[11]
    t_s = [t for t in months(item) if item.duration_mth(t) == 12 * item.bfz_year()]
    assert len(t_s) == 1
    t_s = t_s[0]
    assert item.bfz_res_month_pp(t_s) > 0.0
    assert all(item.bfz_res_month_pp(t) == 0.0 for t in months(item) if t != t_s)
    assert item.res_survival_pp(t_s - 1) == -item.bfz_res_month_pp(t_s)
    for t in policy_year_starts(item):
        assert item.res_tariff_pp(t) == pytest.approx(item.res_pp(item.duration(t), "res"),
                                                      rel=1e-9, abs=1e-6), t
    assert item.check_res_roll_fwd() and item.check_net_cf()


def test_the_flow_is_zero_where_the_election_fails_on_point_12(product_models):
    item = product_models(KLV).Projection[12]
    assert item.bfz_fails()
    assert all(item.bfz_res_month_pp(t) == 0.0 for t in months(item))
    assert item.check_res_roll_fwd() and item.check_net_cf()


@pytest.mark.parametrize("point_id, changes", [(1, {"pup_m": "61"}),
                                                (9, {"pup_m": "121", "bfz_share": "0.5"})])
def test_the_reserve_follows_the_deckungskapital_on_a_scratch_election(product_models, tmp_path, point_id, changes):
    plain = product_models(KLV).Projection[point_id]
    shipped = {t: plain.res_tariff_pp(t) for t in months(plain)}
    assert all(plain.bfz_res_month_pp(t) == 0.0 for t in months(plain))

    folder = product_copy(tmp_path, KLV)
    edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[KLV], name=f"BfzReserveProbe{point_id}")
    try:
        item = model.Projection[point_id]
        for t in policy_year_starts(item):
            assert item.res_tariff_pp(t) == pytest.approx(item.res_pp(item.duration(t), "res"),
                                                           rel=1e-9, abs=1e-6), t
        t_s = next(t for t in months(item) if item.duration_mth(t) == 12 * item.bfz_year())
        assert item.bfz_res_month_pp(t_s) > 0.0
        assert all(item.bfz_res_month_pp(t) == 0.0 for t in months(item) if t != t_s)
        assert item.res_survival_pp(t_s - 1) == -item.bfz_res_month_pp(t_s)
        if point_id == 1:
            for t in range(item.t_start(), t_s):
                assert item.res_tariff_pp(t) == pytest.approx(shipped[t], abs=1e-6), t
        assert item.check_res_roll_fwd() and item.check_net_cf()
    finally:
        model.close()
