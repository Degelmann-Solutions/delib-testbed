"""The fondsgebundene RV on the payout of the core (``docs/core.md``, "The FRV on the payout
of the core").

- *The frame and the phase:* on every shipped point the frame runs to the end age of the
  table of the annuity role, ``proj_len() = 12 (annuity_omega_age() - issue_age)``;
  *Rentenbeginn* is the core's ``ret_start_mth``, the policy months ``12 (ret_age -
  issue_age)`` lengthened by an agreed extension of the deferment (``extend_term_m`` from
  ``extend_m``) or, in the call phase, the call at the first policy anniversary of the phase
  after the valuation date, not before ``call_min_age``, where that lies before it; the first
  month of the payout ``payout_t()``; the core's phase ``claim_status_mth`` turns
  ``annuity`` there, and the deferment ends in the month before. Schema point 19, in the
  call phase at the valuation date, defers as point 6 does up to its call.
- *The conversion:* at the end of the last month of the deferment the share
  ``annuitize_share`` of the *Fondsguthaben* is annuitised (``av_annuitised``) and the rest
  paid as capital (``claims_maturity``); the share is the column, and ``kapitalwahl`` true
  asks for the share 0: a scratch copy that states another share raises, naming both
  columns.
- *The annuitants:* in the payout the count in force is the policies converting times the
  probability of living, computed a second time from the rates of the table of the annuity
  role read straight off the table factory (at the year of birth where it is generational),
  times ``annuity_mort_be_factor`` of
  ``param_tariff_type.csv``, split geometrically; at the end of the frame nobody lives.
- *The annuity* (oracle 2): on every shipped point the instalment at *Rentenbeginn* is
  computed a second time from the *Fondsguthaben* at the end of the deferment, the share
  ``annuitize_share`` and the greater (``rf_form`` ``guar_max``) of the guaranteed factor
  of ``rentenfaktor_table.csv`` at the age at *Rentenbeginn* and the current factor, itself
  computed a second time from the rates of the table of the annuity role read straight off
  the table factory and the interest of the generation of ``generation_table.csv``, monthly
  in advance with the *Rentengarantiezeit* certain; the annuity paid (``claims_annuity``) is
  the instalment on the annuitants alive and, inside the guarantee, on those who died in
  payment; the capital annuitised is the premium of the first month of the payout and
  ``net_cf`` takes it in and pays the annuity and the expenses out.
- *The reserve* (oracle 3): ``res_tariff`` and ``zzr`` are 0 in the deferment, whose
  reserve is the fund; at *Rentenbeginn* the reserve per policy is the value of the
  guaranteed instalments, certain inside the guarantee and weighted by the first-order
  probability of living after it on the table of the annuity role read straight off the
  table factory, discounted at the contract's *Rechnungszins*; a scratch copy whose point 22
  states 2 %, above the *Referenzzins*, has that reserve and a *Zinszusatzreserve* above 0.
- *The shift:* a scratch copy gives point 21 the values of ``helpers.FRV_PAYOUT_POINTS``, a
  start twelve months early inside its window: the payout starts a year earlier; a start
  outside the window raises.

The values of the fixtures are settings of this test; the tests read shipped points and
change a scratch copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import (FRV_PAYOUT_POINTS, MODELS, PRODUCTS_DIR, edit_point, product_copy,
                     read_points, set_points)
from test_core_payout import called_start, extended_start

FRV = "fondsgebundene_rentenversicherung"
POINTS = sorted(read_points(PRODUCTS_DIR / FRV)[1])


def tariff_items() -> dict[str, str]:
    with open(PRODUCTS_DIR / FRV / "param_tariff_type.csv", newline="", encoding="utf-8") as f:
        return {row["item"]: row["value"] for row in csv.DictReader(f)}


def table_q(model, item, table: str, sex: str, x: int) -> float:
    """The rate of ``table`` read straight off the table factory: at the attained age ``x``,
    and at the year of birth of the point's column ``birth_year`` where the table is
    generational (the annuity role ``dav2004r_proxy``), as the core reads a generational
    table."""
    _law, trend_law, _names = model.CoreTables.definition(table)
    birth_year = int(item.model_point()["birth_year"]) if trend_law is not None else None
    return model.CoreTables.q(table, sex, x, birth_year)


@pytest.mark.parametrize("point_id", POINTS)
def test_the_frame_runs_to_the_annuity_table_s_end_and_the_phase_turns_at_rentenbeginn(
        point_id, product_models):
    model = product_models(FRV)
    item = model.Projection[point_id]
    table = tariff_items().get("annuity_mort_table", tariff_items()["mort_table"])
    assert item.proj_len() == 12 * (model.CoreTables.end_age(table) - item.issue_age())
    start = called_start(FRV, item,
                         extended_start(item, 12 * (item.ret_age() - item.issue_age())))
    assert item.payout_t() == item.ret_start_mth() == start and item.t_start() < start
    for t in (item.t_start(), start - 1):
        # The Ablaufmanagement is a phase of the deferment: a point whose rule glides is in
        # it in the last months before Rentenbeginn (tests/test_frv_glide.py).
        glide = item.glide_start_mth()
        phases = ("glide",) if 0 <= glide <= t else ("none", "call_phase")
        assert item.in_deferment(t) and item.claim_status_mth(t) in phases, t
    for t in (start, start + 1, item.proj_len() - 1):
        assert not item.in_deferment(t) and item.claim_status_mth(t) == "annuity", t
        assert item.prem_inst_pp(t) == 0.0 and item.charge_admin_fund(t) == 0.0, t
        assert (item.premiums(t) == 0.0) is (t != start or item.annuitised_share() == 0.0), t
        assert item.av_pp_at(t, "BEF_DECR") == 0.0 and item.claims(t, "MATURITY") == 0.0, t
    assert item.lapse_rate_mth(start - 1) == 0.0 == item.lapse_rate_mth(start)


@pytest.mark.parametrize("point_id", POINTS)
def test_the_share_annuitised_buys_the_annuity_and_the_rest_is_paid_as_capital(
        point_id, product_models):
    item = product_models(FRV).Projection[point_id]
    share = float(item.model_point()["annuitize_share"])
    assert item.annuitised_share() == share
    if item.kapitalwahl():
        assert share == 0.0
    last = item.payout_t() - 1
    # the capital at Rentenbeginn is the Fondsguthaben and the holding in the Wertsicherungsfonds
    released = item.pols_maturity(last) * item.av_release_pp(last)
    assert released > 0.0
    assert item.claims(last, "MATURITY") == pytest.approx(released * (1.0 - share), rel=1e-12)
    assert item.av_annuitised(last) == pytest.approx(released * share, rel=1e-12)
    assert item.claims(last, "MATURITY") + item.av_annuitised(last) == pytest.approx(
        item.av_releases(last) - (item.pols_death(last) + item.pols_lapse(last))
        * item.av_release_pp(last) - item.withdrawals(last), rel=1e-9)
    expected = item.pols_maturity(last) if share > 0.0 else 0.0
    assert item.pols_if(item.payout_t()) == expected


@pytest.mark.parametrize("point_id", POINTS)
def test_the_annuitants_die_on_the_table_of_the_annuity_role(point_id, product_models):
    model = product_models(FRV)
    item = model.Projection[point_id]
    if item.annuitised_share() == 0.0:
        assert all(item.pols_if(t) == 0.0 for t in range(item.payout_t(), item.proj_len()))
        return
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    factor = float(items["annuity_mort_be_factor"])
    alive = item.pols_maturity(item.payout_t() - 1)
    for t in range(item.payout_t(), item.proj_len()):
        assert item.pols_if(t) == pytest.approx(alive, rel=1e-9, abs=1e-15), t
        age = item.issue_age() + t // 12
        q = min(1.0, table_q(model, item, table, item.sex(), age) * factor)
        rate = (1.0 if t % 12 == 11 else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1.0 / 12)
        assert item.mort_rate_mth(t) == pytest.approx(rate, rel=1e-12), t
        alive = alive * (1.0 - rate)
    assert alive == 0.0


def test_the_call_phase_defers_up_to_rentenbeginn(product_models):
    """Schema point 19 states ``call_phase`` at the valuation date; it descends from point 6.
    It calls the annuity at the first policy anniversary after the valuation date, not before
    ``call_min_age``, where that lies before point 6's *Rentenbeginn*; up to the call its
    deferment is point 6's."""
    projection = product_models(FRV).Projection
    item, origin = projection[19], projection[6]
    assert item.claim_status() == "call_phase" and origin.claim_status() == "none"
    call = called_start(FRV, item, origin.payout_t())
    assert item.payout_t() == call and call < origin.payout_t()
    assert item.claim_status_mth(item.payout_t() - 1) == "call_phase"
    assert item.claim_status_mth(item.payout_t()) == "annuity"
    assert item.av_maturity_pp() == origin.av_pp_at(call - 1, "BEF_DECR")


@pytest.fixture(scope="module")
def payout_copy(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("frv-payout"), FRV)
    set_points(folder, {21: FRV_PAYOUT_POINTS[21]})
    edit_point(folder, 13, annuitize_share="0.5")
    edit_point(folder, 14, ret_shift_m="-60", ret_age_earliest="65")
    edit_point(folder, 22, rechnungszins="0.02")
    model = mx.read_model(folder / MODELS[FRV], name="FrvPayoutProbe")
    yield model
    model.close()


def test_a_shift_inside_the_window_moves_the_payout_and_outside_it_raises(payout_copy,
                                                                          product_models):
    item = payout_copy.Projection[21]
    origin = product_models(FRV).Projection[21]
    assert item.payout_t() == origin.payout_t() - 12
    assert item.claim_status_mth(item.payout_t()) == "annuity"
    assert item.claim_status_mth(item.payout_t() - 1) == ("glide" if item.ablauf_flag()
                                                           else "none")
    assert item.lapse_rate_mth(item.payout_t() - 1) == 0.0
    assert item.pols_if(item.payout_t()) == item.pols_maturity(item.payout_t() - 1)
    with pytest.raises(Exception) as raised:
        payout_copy.Projection[14].payout_t()
    assert "ValueError" in str(raised.value) and "ret_age_earliest" in str(raised.value)


def test_the_capital_choice_asks_for_the_share_nil(payout_copy):
    with pytest.raises(Exception) as raised:
        payout_copy.Projection[13].annuitised_share()
    message = str(raised.value)
    assert "ValueError" in message and "kapitalwahl" in message and "annuitize_share" in message


def generation_rate(item) -> float:
    """The Rechnungszins of the window of ``generation_table.csv`` that opens last among those
    open in the calendar year of *Rentenbeginn*, read straight off the file."""
    year = item.issue_year() + item.payout_t() // 12
    with open(PRODUCTS_DIR / FRV / "generation_table.csv", newline="", encoding="utf-8") as f:
        rows = [(int(row["first_issue_year"]), float(row["rechnungszins"]))
                for row in csv.DictReader(f)]
    open_rows = [row for row in rows if row[0] <= year] or [min(rows)]
    return max(open_rows)[1]


def table_factor(item, column: str) -> float:
    """The factor of ``rentenfaktor_table.csv`` at the age at *Rentenbeginn*, behind the last
    age of the point's ``rentenfaktor_id`` the factor of that age."""
    with open(PRODUCTS_DIR / FRV / "rentenfaktor_table.csv", newline="", encoding="utf-8") as f:
        rows = {int(row["annuity_age"]): float(row[column]) for row in csv.DictReader(f)
                if row["factor_id"] == item.rentenfaktor_id()}
    return rows[min(item.issue_age() + item.payout_t() // 12, max(rows))]


def current_factor(model, item) -> float:
    """The current *Rentenfaktor* a second time: ``10000 / (12 a)``, ``a`` the value of 1 euro
    a year paid monthly in advance from *Rentenbeginn*, the *Rentengarantiezeit* certain, on
    the unisex blend of the table of the annuity role read straight off the table factory and
    the generation's interest."""
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    w = float(items["unisex_mix_male"])
    rate = generation_rate(item)
    start, guarantee = item.payout_t(), item.guarantee_period_m()
    value, alive, n = 0.0, 1.0, 0
    while True:
        weight = 1.0 if n < guarantee else alive
        if weight == 0.0:
            break
        value += weight * (1.0 + rate) ** (-n / 12.0) / 12.0
        m = start + n
        q = (w * table_q(model, item, table, "M", item.issue_age() + m // 12)
             + (1.0 - w) * table_q(model, item, table, "F", item.issue_age() + m // 12))
        q = min(q, 1.0)
        alive *= ((0.0 if m % 12 == 11 else 1.0) if q >= 1.0
                  else (1.0 - q) ** (1.0 / 12.0))
        n += 1
    return 10000.0 / (12.0 * value)


@pytest.mark.parametrize("point_id", POINTS)
def test_the_annuity_is_the_capital_annuitised_times_the_factor(point_id, product_models):
    """Oracle 2: the instalment at *Rentenbeginn* a second time from the *Fondsguthaben*, the
    share and the greater of the factor of the table and the current factor."""
    model = product_models(FRV)
    item = model.Projection[point_id]
    start = item.payout_t()
    share = float(item.model_point()["annuitize_share"])
    if share == 0.0:
        assert item.payout_guar_pp() == 0.0 and item.annuity_mth_pp() == 0.0
        assert all(item.annuity_payments(t) == 0.0 for t in (start, item.proj_len() - 1))
        return
    assert item.rf_form() == "guar_max" and item.annuity_freq() == "monthly"
    assert item.annuity_timing() == "advance" and item.annuity_term_m() == 0
    guaranteed = table_factor(item, "rentenfaktor_guar")
    assert item.rf_guar() == guaranteed
    current = current_factor(model, item)
    assert item.rf_curr() == pytest.approx(current, rel=1e-9)
    # the capital is the Fondsguthaben and the holding in the Wertsicherungsfonds
    capital = item.av_release_pp(start - 1)
    # a final surplus allotment (term_bonus_pp_init above 0) raises the capital converted
    allotment = max(float(item.model_point()["term_bonus_pp_init"]), 0.0)
    instalment = (capital + allotment) * share * max(guaranteed, current) / 10000.0
    assert item.payout_guar_inst_pp(start) == pytest.approx(instalment, rel=1e-9)
    assert item.annuity_mth_pp() == pytest.approx(instalment, rel=1e-9)
    assert item.premiums(start) == pytest.approx(capital * share * item.pols_if(start),
                                                 rel=1e-12)
    end = start + item.guarantee_period_m()
    for t in (start, start + 1, end - 1, end, end + 1):
        died = item.pols_if(start) - item.pols_if(t)
        guarantee = died if t < end else 0.0
        # the surplus annuity of ``rentenzuwachs`` (point 18) is the rise of the annuity on
        # the annuitants alive, 0.0 on every other use
        surplus = item.payout_sur_pp_mth(t) * item.pols_payout(t)
        assert item.annuity_payments(t) == pytest.approx(
            item.payout_guar_inst_pp(t) * (item.pols_if(t) + guarantee) + surplus,
            rel=1e-9), t
        assert item.claims(t, "DEATH") == 0.0, t
        assert item.net_cf(t) == pytest.approx(
            item.premiums(t) - item.expenses(t) - item.annuity_payments(t), rel=1e-9), t


def reserve_value(model, item, rate: float) -> float:
    """Oracle 3: the value at *Rentenbeginn* of the guaranteed instalments, each certain inside
    the *Rentengarantiezeit* and weighted by the first-order probability of living after it,
    on the unisex blend of the table of the annuity role read straight off the table factory,
    discounted at ``rate`` on the month grid, monthly in advance."""
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    w = float(items["unisex_mix_male"])
    start, guarantee = item.payout_t(), item.guarantee_period_m()
    value, alive = 0.0, 1.0
    for t in range(start, item.proj_len()):
        n = t - start
        weight = 1.0 if n < guarantee else alive
        value += item.payout_guar_inst_pp(t) * weight * (1.0 + rate) ** (-n / 12.0)
        x = item.issue_age() + t // 12
        q = min(1.0, w * table_q(model, item, table, "M", x)
                + (1.0 - w) * table_q(model, item, table, "F", x))
        alive *= ((0.0 if t % 12 == 11 else 1.0) if q >= 1.0
                  else (1.0 - q) ** (1.0 / 12.0))
    return value


@pytest.mark.parametrize("point_id", POINTS)
def test_the_reserve_at_rentenbeginn_is_the_value_of_the_guaranteed_annuity(point_id,
                                                                           product_models):
    model = product_models(FRV)
    item = model.Projection[point_id]
    start = item.payout_t()
    for t in (item.t_start(), start - 1):
        assert item.res_tariff(t) == 0.0 == item.zzr(t), t
    if item.annuitised_share() == 0.0:
        assert item.res_tariff_pp(start) == 0.0
        return
    expected = reserve_value(model, item, item.rechnungszins())
    assert item.res_tariff_pp(start) == pytest.approx(expected, rel=1e-9)
    assert item.res_tariff(start) == item.res_tariff_pp(start) * item.pols_if(start)
    assert item.zzr(start) == 0.0


def test_the_reserve_stands_on_the_interest_of_the_contract_and_the_zzr_below_it(
        payout_copy):
    """Point 22 of the copy states a Rechnungszins of 2 %, above the Referenzzins."""
    model = payout_copy
    item = model.Projection[22]
    start = item.payout_t()
    assert item.rechnungszins() == 0.02
    expected = reserve_value(model, item, 0.02)
    assert item.res_tariff_pp(start) == pytest.approx(expected, rel=1e-9)
    low = reserve_value(model, item, item.zzr_ref_rate())
    assert 0.0 < item.zzr_pp(start) < low - item.res_tariff_pp(start)
