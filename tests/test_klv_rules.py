"""The rules of the Kapitallebensversicherung that the runs of the product alone do not show.

- No cell returns ``None``, which the traced modelx model refuses: where a point carries
  no part-payment plan, ``teil_plan()`` is ``"none"`` and ``teil_years()`` is empty, and
  where no switch of the surplus use acts, the new pool's ``pool_form("new")`` is ``"none"``.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

KLV = "kapitallebensversicherung"


def test_no_cell_returns_none_on_the_modelx_model(product_models):
    projection = product_models(KLV).Projection
    for point_id in read_points(PRODUCTS_DIR / KLV)[1]:
        item = projection[point_id]
        assert item.teil_plan() == "none", point_id
        assert item.teil_years() == (), point_id
        assert item.teil_remaining_share(item.policy_term()) == 1.0, point_id
        assert item.pool_form("old") == item.surplus_use(), point_id
        if not item.surplus_switch_acts():
            assert item.pool_form("new") == "none", point_id
            assert item.pool_value_pp("new", item.k_start()) == 0.0, point_id


def test_a_part_payment_plan_still_names_its_plan(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, tariff_id="teilauszahlung", payout_plan_id="plan_b")
    model = mx.read_model(folder / MODELS[KLV], name="TeilProbe")
    try:
        item = model.Projection[1]
        assert item.teil_plan() == "plan_b"
        assert item.teil_years() == tuple(range(5, int(item.policy_term()), 5))
    finally:
        model.close()
