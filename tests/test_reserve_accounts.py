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

The products: the klassische RV (``RV_POINTS``), the Riester-Rente (``RIESTER_POINTS``),
whose guaranteed capital is its own guaranteed account ``dk_pp`` at *Rentenbeginn* and whose
*Teilkapital* is paid there, and the Basisrente (``BASIS_POINTS``), whose account is two
blocks, the premium-paying and the premium-free, on the valuation clock, whose death in the
*Aufschubphase* pays the guaranteed capital to a permitted survivor where the survivor rider
is on, and whose options reduce the guaranteed *Rentenfaktor*; and the Indexpolice
(``INDEX_POINTS``), whose guaranteed capital at *Rentenbeginn* is floored at its guarantee at
maturity, whose death benefit is floored at the *Mindesttodesfallschutz*, and whose capital
not annuitised is paid at *Rentenbeginn*; the value of its guarantee at maturity,
``res_guar``, is computed a second time on the same bases.

The tests read shipped points only.
"""
from __future__ import annotations

import pytest

RV = "klassische_rentenversicherung"
# shipped points of the klassische RV: in force with an account and a Rechnungszins above
# the Referenzzins, new business with the death benefit of the account and no capital
# election, new business with a premium refund and a capital election
RV_POINTS = (6, 2, 1)
RIESTER = "riester_rente"
# shipped points of the Riester-Rente: new business with and without a Teilkapital, a point
# in force with an account
RIESTER_POINTS = (1, 2, 6)
BASIS = "basisrente"
# shipped points of the Basisrente: new business paying, with the survivor rider, a point in
# force with a Rechnungszins above the Referenzzins, a point that opens beitragsfrei
BASIS_POINTS = (1, 3, 6, 7)
INDEX = "indexpolice"
# shipped points of the Indexpolice: new business on regular premiums, a single premium taken
# as a Kapitalabfindung, two points in force with an account
INDEX_POINTS = (1, 7, 8, 13)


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


def riester_flows(item):
    """``(capital, value)`` of a point of the Riester-Rente: the guaranteed capital at
    *Rentenbeginn*, the account at the valuation date and the years' *Sparbeiträge* rolled
    at the interest of the purpose ``res``, and the value at the valuation date of its
    guaranteed flows: less the *Sparbeitrag* at the start of each year, the guaranteed account
    at the end of the year of a death on the annual tariff's rate, and at *Rentenbeginn* the
    *Teilkapital* and the guaranteed annuity of the share annuitised."""
    i = item.int_rate("res")
    n = item.k_conv()
    capital = item.dk_pp(0) * (1.0 + i) ** n
    value, alive, end = 0.0, 1.0, item.dk_pp(0)
    for k in range(n):
        inflow = item.prem_to_av_pp(k)
        capital += inflow * (1.0 + i) ** (n - k)
        end = (end + inflow) * (1.0 + i)
        q = item.mort_rate_tariff(12 * k + 11, "res")
        value += alive * (-inflow * (1.0 + i) ** -k + q * end * (1.0 + i) ** -(k + 1))
        alive *= 1.0 - q
    annuity = capital * item.rf_guar() / 10000.0 * item.annuitised_share() * 12.0
    start = item.annuity_start_mth()
    value += alive * (1.0 + i) ** -n * (item.teilkapital_share() * capital
                                        + annuity * item.annuity_pv(start, "res"))
    return capital, value


@pytest.mark.parametrize("point_id", RIESTER_POINTS)
def test_the_reserve_of_riester_is_the_value_of_its_guaranteed_flows(point_id,
                                                                    product_models):
    item = product_models(RIESTER).Projection[point_id]
    assert not item.is_payout_init() and not item.has_survivor() and item.k_conv() > 0
    capital, value = riester_flows(item)
    t_conv = 12 * item.k_conv()
    assert item.res_guar_capital_pp(t_conv) == pytest.approx(capital, rel=1e-9)
    assert item.res_guar_capital_pp(t_conv) == pytest.approx(item.dk_pp(item.k_conv()),
                                                             rel=1e-9)
    assert item.res_values(item.int_rate("res"), False)[0] == pytest.approx(value, rel=1e-9,
                                                                         abs=1e-6)
    for t in range(0, t_conv, 12):
        assert item.res_tariff_pp(t) == item.dk_pp(t // 12), t


def basis_flows(item):
    """``(capital, value)`` of a point of the Basisrente: the guaranteed capital at
    *Rentenbeginn*, the account per policy at the valuation date and the years' net inflows
    rolled at the interest of the purpose ``res``, and the value at the valuation date of its
    guaranteed flows: less the inflow at the start of each year, where the survivor rider is
    on the guaranteed capital at the end of the year of a death, weighted by the probability
    of a permitted survivor, on the annual tariff's rate, and at *Rentenbeginn* the guaranteed
    annuity the capital buys at the guaranteed *Rentenfaktor* reduced by the options."""
    i = item.int_rate("res")
    n = item.k_conv()
    start_value = item.av(0) / item.pols_if(0)
    capital = start_value * (1.0 + i) ** n
    rider = item.param("elig_surv_prob") if item.survivor_share() > 0.0 else 0.0
    value, alive, end = 0.0, 1.0, start_value
    for k in range(n):
        inflow = item.prem_to_av_pp(k)
        capital += inflow * (1.0 + i) ** (n - k)
        end = (end + inflow) * (1.0 + i)
        q = item.mort_rate_tariff(12 * k + 11, "res")
        value += alive * (-inflow * (1.0 + i) ** -k + q * rider * end * (1.0 + i) ** -(k + 1))
        alive *= 1.0 - q
    annuity = (capital * item.rf_guar() * item.rf_option_factor() / 10000.0
               * item.annuitised_share() * 12.0)
    value += alive * (1.0 + i) ** -n * annuity * item.annuity_pv(item.annuity_start_mth(),
                                                                   "res")
    return capital, value


@pytest.mark.parametrize("point_id", BASIS_POINTS)
def test_the_reserve_of_basis_is_the_value_of_its_guaranteed_flows(point_id, product_models):
    item = product_models(BASIS).Projection[point_id]
    assert not item.is_payout_init() and not item.has_survivor() and item.k_conv() > 0
    assert item.guarantee_period_m() == 0
    capital, value = basis_flows(item)
    t_conv = 12 * item.k_conv()
    assert item.res_guar_capital_pp(t_conv) == pytest.approx(capital, rel=1e-9)
    assert item.res_values(item.int_rate("res"), False)[0] == pytest.approx(value, rel=1e-9,
                                                                         abs=1e-6)
    for t in range(0, t_conv):
        assert item.res_by_account(t)
        k = t // 12
        assert item.res_tariff_pp(t) == item.av(k) / item.pols_if(12 * k), t
    assert not item.res_by_account(t_conv)


def index_flows(item):
    """``(capital, value, guarantee)`` of a point of the Indexpolice: the guaranteed capital
    at *Rentenbeginn*, the account at the valuation date and the years' net inflows rolled at
    the interest of the purpose ``res``, floored at the guarantee at maturity; the value at
    the valuation date of its guaranteed flows, less the inflow at the start of each year,
    the rolled account at the end of the year of a death, floored at the
    *Mindesttodesfallschutz*, on the annual tariff's rate, and at *Rentenbeginn* the capital
    not annuitised and the guaranteed annuity of the share annuitised at the guaranteed
    *Rentenfaktor*; and the value at the valuation date of the guarantee at maturity."""
    i = item.int_rate("res")
    ts, start = item.t_start(), item.payout_t()

    def disc(m):
        return (1.0 + i) ** (-(m - ts) / 12.0)

    rolled = item.av_pp(ts // 12) * (1.0 + i) ** ((start - ts) / 12.0)
    value, alive, end = 0.0, 1.0, item.av_pp(ts // 12)
    floor = item.death_min_rate() * item.beitragssumme()
    for k in range(ts // 12, start // 12):
        inflow = item.prem_to_av_pp(k)
        rolled += inflow * (1.0 + i) ** ((start - 12 * k) / 12.0)
        end = (end + inflow) * (1.0 + i)
        q = item.mort_rate_tariff(12 * k + 11, "res")
        value += alive * (-inflow * disc(12 * k) + q * max(end, floor) * disc(12 * k + 12))
        alive *= 1.0 - q
    guarantee = item.guar_floor_pp(item.acc_len_y()) + item.credit_cum_pp(item.k_start())
    capital = max(rolled, guarantee)
    share = item.annuitised_share()
    annuity = capital * item.rf_guar() / 10000.0 * share * 12.0
    value += alive * disc(start) * ((1.0 - share) * capital
                                    + (annuity * item.annuity_pv(start, "res") if share else 0.0))
    return capital, value, alive * disc(start) * guarantee


@pytest.mark.parametrize("point_id", INDEX_POINTS)
def test_the_reserve_of_the_indexpolice_is_the_value_of_its_guaranteed_flows(point_id,
                                                                           product_models):
    item = product_models(INDEX).Projection[point_id]
    assert not item.has_survivor() and item.annuity_death_form() in ("none",
                                                                     "guarantee_period")
    capital, value, guarantee = index_flows(item)
    ts, start = item.t_start(), item.payout_t()
    assert item.res_capital_conv_pp() == pytest.approx(capital, rel=1e-9)
    assert item.res_values(item.int_rate("res"), False)[0] == pytest.approx(value, rel=1e-9,
                                                                         abs=1e-6)
    assert item.res_guar(ts) == pytest.approx(guarantee * item.pols_if(ts), rel=1e-9)
    for t in range(ts, start, 12):
        assert item.res_by_account(t)
        assert item.res_tariff_pp(t) == item.av_pp(item.duration(t)), t
    assert not item.res_by_account(start) and item.res_guar(start) == 0.0
