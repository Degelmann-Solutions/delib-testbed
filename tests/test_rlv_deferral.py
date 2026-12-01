"""The deferral with back payment in RLV (``docs/core.md``, "The status and the phases"; the
deferral stock and its two hooks of the core, overridden by the product).

A point in force with a monthly *Zahlweise*, set to ``deferred`` for 3 months with 6 instalments of
back payment, pays no premium in the deferral, then repays the stock in six equal amounts. The oracle
runs a working copy of the product against the point as shipped, run against run:

- *No interest:* three months without premium, six equal back payments, summing per policy to three
  instalments plus ``deferred_prem_pp_init``; the stock afterwards is 0 and ``check_net_cf`` holds.
- *With interest (1):* the sum is higher by the interest.
- *The neutral value:* a point that is not deferred and has no opening stock repays nothing, raises
  nothing, and ``prem_deferred_cf`` is 0.0 in every month.

The tests read working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

RLV = "risikolebensversicherung"
IN_FORCE = 8
OPENING = 50.0
MONTHS_DEFERRED = 3
MONTHS_REPAID = 6


def fixture(tmp_path_factory, name: str, interest: str):
    folder = product_copy(tmp_path_factory.mktemp(name), RLV)
    edit_point(folder, IN_FORCE, prem_freq="monthly", prem_status="deferred",
               deferral_m_left=str(MONTHS_DEFERRED), deferral_instalments_left=str(MONTHS_REPAID),
               deferred_prem_pp_init=str(OPENING), **({"deferral_interest": interest}
                                                      if interest != "0" else {}))
    return mx.read_model(folder / MODELS[RLV], name=name)


@pytest.fixture(scope="module")
def plain(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvDeferralPlain", "0")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def interest(tmp_path_factory):
    model = fixture(tmp_path_factory, "RlvDeferralInterest", "1")
    yield model.Projection
    model.close()


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(RLV).Projection


def test_three_months_without_premium_then_six_equal_back_payments(plain):
    item = plain[IN_FORCE]
    s = item.t_start()
    assert item.deferral_stock_init_pp() == OPENING
    assert all(item.premiums(t) == 0.0 for t in range(s, s + MONTHS_DEFERRED))
    assert item.premiums(s + MONTHS_DEFERRED) > 0.0
    assert all(item.prem_deferred_cf(t) == 0.0 for t in range(s, s + MONTHS_DEFERRED))
    repaid = [item.deferral_repaid_pp(t) for t in range(s + MONTHS_DEFERRED,
                                                        s + MONTHS_DEFERRED + MONTHS_REPAID)]
    assert all(r == pytest.approx(repaid[0]) and r > 0.0 for r in repaid)
    assert all(item.deferral_repaid_pp(t) == 0.0
               for t in range(s + MONTHS_DEFERRED + MONTHS_REPAID, item.proj_len()))
    assert all(item.prem_deferred_cf(t) == item.deferral_repaid_pp(t) * item.pols_prem(t)
               for t in range(s, item.proj_len()))


def test_the_sum_is_three_instalments_plus_the_opening_stock_and_the_stock_ends_at_zero(plain):
    item = plain[IN_FORCE]
    s = item.t_start()
    instalment = (item.prem_pp(s) - item.prem_rebate_pp(s)) / 12
    assert instalment > 0.0
    assert [item.deferral_due_inst_pp(t) for t in range(s, s + 4)] == pytest.approx(
        [instalment] * 3 + [0.0])
    total = sum(item.deferral_repaid_pp(t) for t in range(s, item.proj_len()))
    assert total == pytest.approx(MONTHS_DEFERRED * instalment + OPENING)
    end = s + MONTHS_DEFERRED + MONTHS_REPAID
    assert item.deferral_stock_pp(end - 1) == pytest.approx(0.0, abs=1e-9)
    assert all(item.deferral_stock_pp(t) == 0.0 for t in range(end, item.proj_len()))
    assert item.check_net_cf()


def test_with_interest_the_sum_is_higher_by_the_interest(plain, interest):
    a, b = plain[IN_FORCE], interest[IN_FORCE]
    s = b.t_start()
    assert b.deferral_bears_interest() == 1 and a.deferral_bears_interest() == 0
    assert b.deferral_growth_mth() == pytest.approx((1.0 + b.int_rate("res")) ** (1 / 12))
    total_a = sum(a.deferral_repaid_pp(t) for t in range(s, a.proj_len()))
    total_b = sum(b.deferral_repaid_pp(t) for t in range(s, b.proj_len()))
    assert total_b > total_a
    assert b.deferral_stock_pp(s + MONTHS_DEFERRED + MONTHS_REPAID - 1) == pytest.approx(
        0.0, abs=1e-9)
    assert b.check_net_cf()


def test_a_point_without_deferral_or_stock_repays_nothing(shipped):
    item = shipped[IN_FORCE]
    assert item.deferral_stock_init_pp() == 0.0 and not item.deferral_stock_any()
    assert all(item.prem_deferred_cf(t) == 0.0 and item.deferral_stock_pp(t) == 0.0
               for t in range(item.t_start(), item.proj_len()))
