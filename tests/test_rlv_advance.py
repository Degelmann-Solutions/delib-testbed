"""The advance benefits of RLV on the core's form (``docs/core.md``, "The advance benefits";
``products/risikolebensversicherung/technical-notes.md``, "The advance benefits").

An advance or partial benefit falls at the rate of the core's hook ``adv_benefit_rate_mth(t)``,
0.0, among the policies in force and ends no contract; it pays the death benefit still open
(RLV's ``adv_benefit_pp``) into ``claims_advance``, which ``net_cf`` subtracts. Under the
tariff's effect ``reduce``, the neutral value of the hook ``adv_benefit_effect()``, the sum is
lessened by what was paid; under ``credit`` the sum stays and what was paid is set against the
death benefit. The counter starts at ``adv_benefit_count_init``. The oracle runs a working copy
of the core and the product, run against run, never against a stored number:

- *A fixture rate* on two new-business points from their second policy year, one of them
  crediting: the payment in ``claims_advance`` is the cases times the benefit still open, the
  sum is lessened (or, crediting, the death benefit), the count of the policies and the
  premium stay, every check is true.
- *Without a fixture nothing:* on every shipped point ``claims_advance`` is 0, nothing is
  advanced and the counter stays at its column.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, product_copy, read_points

RLV = "risikolebensversicherung"
# Two new-business points (25 years), the second crediting, the rate from month 12 on.
REDUCING, CREDITING = 1, 2
RATE, FROM = 0.001, 12
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-advance"), RLV)
    model = mx.read_model(folder / MODELS[RLV], name="RlvAdvanceFixture")
    model.Projection.cells["adv_benefit_rate_mth"].formula = (
        "def adv_benefit_rate_mth(t):\n"
        f"    return {RATE!r} if point_id in ({REDUCING}, {CREDITING}) and t >= {FROM} "
        "else 0.0\n")
    model.Projection.cells["adv_benefit_effect"].formula = (
        "def adv_benefit_effect():\n"
        f"    return 'credit' if point_id == {CREDITING} else 'reduce'\n")
    yield model.Projection
    model.close()


@pytest.mark.parametrize("point_id", [REDUCING, CREDITING])
def test_a_fixture_rate_pays_into_claims_advance_and_lessens_the_sum(changed, shipped,
                                                                     point_id):
    item, before = changed[point_id], shipped[point_id]
    assert item.prem_gross_level_pp() == before.prem_gross_level_pp()
    advanced = 0.0
    for t in range(item.t_start(), item.proj_len()):
        assert item.pols_if(t) == before.pols_if(t), t
        assert item.adv_benefit_cum_pp(t) == pytest.approx(advanced, rel=1e-12, abs=1e-9), t
        assert item.adv_benefit_count(t) == pytest.approx(RATE * max(0, t - FROM), abs=1e-12)
        open_pp = before.benefit_pp(t) - item.adv_benefit_cum_pp(t)
        if t < FROM:
            assert item.claims_advance(t) == 0.0, t
            assert item.benefit_pp(t) == before.benefit_pp(t), t
            assert item.benefit_paid_pp(t) == before.benefit_paid_pp(t), t
        else:
            assert item.adv_benefit_pp(t) == pytest.approx(open_pp, rel=1e-12), t
            assert item.claims_advance(t) == pytest.approx(
                item.pols_if(t) * RATE * open_pp, rel=1e-12), t
            assert item.claims_advance(t) > 0.0, t
        if t > FROM:
            assert item.benefit_paid_pp(t) == pytest.approx(
                max(0.0, before.benefit_paid_pp(t) - item.adv_benefit_cum_pp(t)), rel=1e-12), t
            assert item.benefit_paid_pp(t) < before.benefit_paid_pp(t), t
            if point_id == REDUCING:
                assert item.benefit_pp(t) == pytest.approx(open_pp, rel=1e-12), t
            else:
                assert item.benefit_pp(t) == before.benefit_pp(t), t
        assert item.net_cf(t) == pytest.approx(
            before.net_cf(t) + (before.claims(t) - item.claims(t))
            + (before.expenses(t) - item.expenses(t)) - item.claims_advance(t),
            rel=1e-9, abs=1e-6), t
        advanced = advanced + (RATE * open_pp if t >= FROM else 0.0)
    assert all(getattr(item, check)() for check in CHECKS)


def test_without_a_fixture_nothing_is_advanced(shipped):
    columns, rows = read_points(PRODUCTS_DIR / RLV)
    for point_id, values in rows.items():
        item = shipped[point_id]
        count = int(values[columns.index("adv_benefit_count_init")])
        assert item.adv_benefit_count_init() == count and item.adv_benefit_effect() == "reduce"
        for t in range(item.t_start(), item.proj_len()):
            assert item.claims_advance(t) == 0.0, (point_id, t)
            assert item.adv_benefit_cum_pp(t) == 0.0, (point_id, t)
            assert item.adv_benefit_count(t) == count, (point_id, t)
            assert item.benefit_pp(t) == item.benefit_sum_pp(t), (point_id, t)
