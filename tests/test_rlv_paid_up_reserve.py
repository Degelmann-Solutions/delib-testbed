"""The reserve of RLV before an agreed *Beitragsfreistellung*
(``products/risikolebensversicherung/technical-notes.md``, "The paid-up contract").

Until the month of the *Beitragsfreistellung* the reserve is that of the paying contract; the
deduction acts from that month on. The product overrides the core's hook ``res_survival_pp(t)``,
which in the month before ``pup_start_t()`` carries the deduction, ``pup_reserve_pp()`` less
``pup_sum_pp() pup_unit_value()``, in the flows of the reserve alone. The oracle runs working
copies against the shipped points:

- *Point 6, paid in instalments, ``pup_m`` 14* (a month inside the policy year) and *point 2,
  paid annually, ``pup_m`` 61 and ``reinstate_m`` 97:* ``res_tariff_pp(t)`` equals the shipped
  point's in every month before ``pup_start_t()``; ``res_survival_pp`` is the deduction, above
  0.0, in the month before it and 0.0 in every other month; the reserve of the month of the
  *Beitragsfreistellung* is ``pup_sum_pp() pup_unit_value()``, and that of the month of the
  reinstatement the paid-up sum times ``reinstate_unit_value()``, the extra premium above 0.0.
- *Point 8 paid-up at the valuation date and every shipped point:* ``res_survival_pp(t)`` is 0.0
  in every month.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
AGREED = {6: {"pup_m": "14"}, 2: {"pup_m": "61", "reinstate_m": "97"}}
PAID_UP_POINT = 8
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


@pytest.fixture(scope="module")
def fixture(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rlv-paid-up-reserve"), RLV)
    for point_id, changes in AGREED.items():
        edit_point(folder, point_id, **changes)
    edit_point(folder, PAID_UP_POINT, prem_status="paid_up")
    model = mx.read_model(folder / MODELS[RLV], name="RlvPaidUpReserveFixture")
    yield model.Projection
    model.close()


@pytest.mark.parametrize("point_id", sorted(AGREED))
def test_the_reserve_before_the_beitragsfreistellung_is_that_of_the_paying_contract(
        fixture, shipped, point_id):
    item, before = fixture[point_id], shipped[point_id]
    s = item.pup_start_t()
    assert item.t_start() < s < item.proj_len()
    for t in range(item.t_start(), s):
        assert item.res_tariff_pp(t) == pytest.approx(before.res_tariff_pp(t), rel=1e-9,
                                                      abs=1e-6), t
    deduction = item.pup_reserve_pp() - item.pup_sum_pp() * item.pup_unit_value()
    assert deduction > 0.0
    assert item.res_survival_pp(s - 1) == pytest.approx(deduction, rel=1e-12)
    assert all(item.res_survival_pp(t) == 0.0
               for t in range(item.t_start(), item.proj_len()) if t != s - 1)
    assert item.res_tariff_pp(s) == pytest.approx(item.pup_sum_pp() * item.pup_unit_value(),
                                                  rel=1e-9, abs=1e-6)
    assert all(getattr(item, check)() for check in CHECKS)


def test_the_reserve_of_the_reinstatement_is_the_paid_up_sum_on_its_unit_value(fixture):
    item = fixture[2]
    r = item.reinstate_t()
    assert item.pup_start_t() < r < item.proj_len()
    assert item.reinstate_prem_add_pp() > 0.0
    assert item.res_tariff_pp(r) == pytest.approx(item.pup_sum_pp() * item.reinstate_unit_value(),
                                                  rel=1e-9, abs=1e-6)


def test_no_survival_amount_on_a_point_paid_up_at_the_valuation_date(fixture):
    item = fixture[PAID_UP_POINT]
    assert item.pup_start_t() == item.t_start()
    assert all(item.res_survival_pp(t) == 0.0 for t in range(item.t_start(), item.proj_len()))
    assert all(getattr(item, check)() for check in CHECKS)


def test_no_survival_amount_on_a_shipped_point(shipped):
    for point_id in read_points(PRODUCTS_DIR / RLV)[1]:
        item = shipped[point_id]
        assert all(item.res_survival_pp(t) == 0.0
                   for t in range(item.t_start(), item.proj_len())), point_id
