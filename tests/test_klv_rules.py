"""The rules of the Kapitallebensversicherung that the runs of the product alone do not show.

- No cell returns ``None``, which the traced modelx model refuses: where a point carries
  no part-payment plan, ``teil_plan()`` is ``"none"`` and ``teil_years()`` is empty, and
  where no switch of the surplus use acts, the new pool's ``pool_form("new")`` is ``"none"``.
- Under the tariff termfix the reserve rolls forward to the *Ablauf*: a policy dying in the last
  policy year keeps the sum, paid at the *Ablauf* that closes the year, and a policy dying after a
  *Beitragsfreistellung* keeps the paid-up sum, so ``check_res_roll_fwd`` holds on the shipped
  termfix points 15 and 24 and on a scratch termfix point made paid-up in its tenth policy year.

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


def test_the_termfix_reserve_rolls_forward_to_the_ablauf(product_models):
    projection = product_models(KLV).Projection
    for point_id in (15, 24):
        item = projection[point_id]
        assert item.termfix(), point_id
        n = int(item.policy_term())
        assert item.termfix_death_res(n) == item.sum_insured_pp(n - 1), point_id
        assert item.termfix_death_res(n + 1) == 0.0, point_id
        assert item.check_res_roll_fwd(), point_id


def test_a_paid_up_termfix_policy_keeps_the_paid_up_sum_on_death(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 15, pup_m="121")
    model = mx.read_model(folder / MODELS[KLV], name="TermfixPaidUpProbe")
    try:
        item = model.Projection[15]
        assert item.termfix() and item.is_paid_up(10) and not item.is_paid_up(9)
        assert item.sum_insured_pp(10) < item.sum_assured()
        assert item.termfix_death_res(12) == item.sum_insured_pp(11) * item.disc_factor_fwd(12, 13, "res")
        assert item.check_res_roll_fwd()
    finally:
        model.close()
