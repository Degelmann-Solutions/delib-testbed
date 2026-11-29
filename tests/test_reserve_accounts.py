"""The reserve of the account products on the hooks of the core (``docs/core.md``, "The
reserve and the Zinszusatzreserve", rule 2), oracle 1: the reserve of shipped points computed
a second time straight from the guaranteed flows the account finances.

- *The guaranteed capital* at *Rentenbeginn* is the account at the valuation date and the
  year's net inflows to the account, each rolled forward at the interest of the purpose
  ``res`` to *Rentenbeginn*, summed here.
- *The value of the guaranteed flows* at the valuation date, without lapse and capital
  election, is summed here year by year: less the year's inflow at its start, the
  guaranteed death benefit of the year at its end on the annual tariff's rate, and at
  *Rentenbeginn* the guaranteed annuity the capital buys at the guaranteed *Rentenfaktor*,
  of the share annuitised, valued by the core's present value of the annuity on the purpose
  ``res``.
- *The reserve of the deferment is the account:* ``res_tariff_pp`` is the account per policy
  in every month of the deferment, and the core's value of the hooks' flows stands beside it
  for the *Zinszusatzreserve*.

The tests read shipped points only.
"""
from __future__ import annotations

import pytest

RV = "klassische_rentenversicherung"
# shipped points of the klassische RV: in force with an account and a Rechnungszins above
# the Referenzzins, new business with the death benefit of the account and no capital
# election, new business with a premium refund and a capital election
RV_POINTS = (6, 2, 1)


def rv_flows(item):
    """``(capital, value)``: the guaranteed capital at *Rentenbeginn* and the value at the
    valuation date of the guaranteed flows of a point of the klassische RV."""
    i = item.int_rate("res")
    ts, start = item.t_start(), item.annuity_start_mth()
    n = start // 12
    capital = item.av_pp(ts // 12) * (1.0 + i) ** ((start - ts) / 12.0)
    value, alive = 0.0, 1.0
    for k in range(ts // 12, n):
        inflow = item.prem_to_av_pp(k) - item.charge_from_av_pp(k)
        capital += inflow * (1.0 + i) ** ((start - 12 * k) / 12.0)
        q = item.mort_rate_tariff(12 * k + 11, "res")
        value -= alive * inflow * (1.0 + i) ** (-(12 * k - ts) / 12.0)
        value += alive * q * item.db_guar_pp(k) * (1.0 + i) ** (-(12 * k + 12 - ts) / 12.0)
        alive *= 1.0 - q
    annuity = capital * item.rf_guar() / 10000.0 * item.annuitised_share() * 12.0
    value += (alive * annuity * item.annuity_pv(start, "res")
              * (1.0 + i) ** (-(start - ts) / 12.0))
    return capital, value


@pytest.mark.parametrize("point_id", RV_POINTS)
def test_the_reserve_of_rv_is_the_value_of_its_guaranteed_flows(point_id, product_models):
    item = product_models(RV).Projection[point_id]
    assert not item.is_payout_init() and item.survivor_share() == 0.0
    capital, value = rv_flows(item)
    start = item.annuity_start_mth()
    assert item.res_guar_capital_pp(start) == pytest.approx(capital, rel=1e-9)
    assert item.res_values(item.int_rate("res"), False)[0] == pytest.approx(value, rel=1e-9,
                                                                         abs=1e-6)


@pytest.mark.parametrize("point_id", RV_POINTS)
def test_the_reserve_of_rv_in_the_deferment_is_its_account(point_id, product_models):
    item = product_models(RV).Projection[point_id]
    start = item.annuity_start_mth()
    for t in range(item.t_start(), start):
        assert item.res_by_account(t)
        assert item.res_tariff_pp(t) == item.av_pp(item.duration(t)), t
    assert not item.res_by_account(start)
    assert item.res_tariff_pp(start) == item.res_values(item.int_rate("res"), False)[
        start - item.t_start()]
