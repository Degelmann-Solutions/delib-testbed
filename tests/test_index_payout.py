"""The Indexpolice on the payout of the core (``docs/core.md``, "The Indexpolice on the payout
of the core").

- *The frame and the phase:* on every shipped point the frame runs to the end age of the
  table of the annuity role, ``proj_len() = 12 (annuity_omega_age() - issue_age)``;
  *Rentenbeginn* is the core's ``ret_start_mth``, the policy months ``12 (ret_age -
  issue_age)``, the first month of the payout ``payout_t()``, and the accumulation has
  ``acc_len_y() = payout_t() // 12`` policy years; the core's phase ``claim_status_mth``
  turns ``annuity`` there, and the accumulation ends in the month before.  Schema point 19,
  in the call phase at the valuation date, defers up to *Rentenbeginn* as point 6 does.  In
  the payout no premium falls due, nobody surrenders, and the account and the *Indexjahr*
  stand no more.
- *The conversion:* at the end of the last month of the accumulation the share
  ``annuitised_share()`` of the capital ``mat_pp`` buys the annuity and the rest is paid as
  capital (``claims_maturity``); the share follows ``ann_option``, 1 for ``annuity`` and 0
  for ``cash``, whatever the column ``annuitize_share`` states.
- *The annuitants:* in the payout the count in force is the policies converting times the
  probability of living, computed a second time from the rates of the table of the annuity
  role read straight off the table factory, the Rententafel ``annuity_mort_table`` read at the
  point's ``birth_year`` as a generational table is, times ``annuity_mort_be_factor`` of
  ``param_tariff_type.csv``, split geometrically; at the end of the frame nobody lives.
- *The annuity* (oracle 2): on every shipped point the instalment at *Rentenbeginn* is
  computed a second time from the capital ``mat_pp``, the share and the greater (``rf_form``
  ``guar_max``) of the guaranteed factor, the point's own ``rf_guar_pp`` where it is above 0,
  else the tariff item ``rentenfaktor_guar``, and the
  current factor, itself computed a second time from the unisex blend of the table of the
  annuity role read straight off the table factory at the year of birth and the interest of
  the generation of ``generation_table.csv``; ``claims_annuity`` is the instalment on the
  annuitants alive and ``net_cf`` pays it and the expenses. A point with ``ann_option`` ``cash`` pays the capital
  and no annuity (oracle 3).
- *The options of the form:* a scratch copy gives point 21 a quarterly *Zeitrente* in
  arrears rising by 1 %, a refund ``capital_less_annuity`` and the guaranteed factor alone
  (``helpers.INDEX_PAYOUT_POINTS``), the factor the contract states restated at the
  *Rentenbeginn* twelve months early by the ratio of the *Rentenbarwerte* of its annuity at
  the agreed and at the actual start on the contract's *Rechnungszins*, point 22 a *Rentengarantiezeit* that runs on after a
  death, and point 3 a second life with a survivor's share, who lives on the Rententafel at
  its own year of birth; each pays by the core's form.
- *The reserve:* in the accumulation the reserve per policy is the account ``av_pp`` and
  ``zzr`` is 0; at *Rentenbeginn* the reserve per policy is the value of the guaranteed
  instalments of the reserve, the guaranteed capital at the guaranteed factor
  (``res_guar_inst_pp``), on the first-order unisex
  blend of the table of the annuity role at the year of birth and at the contract's
  *Rechnungszins*, below the
  *Referenzzins*, so the *Zinszusatzreserve* is 0.
- *The shift:* a scratch copy gives point 21 the values of ``helpers.INDEX_PAYOUT_POINTS``, a
  start twelve months early inside its window: the payout starts a year earlier; a start
  outside the window and a start inside a policy year raise.

The values of the fixtures are settings of this test; the tests read shipped points and
change a scratch copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import (INDEX_PAYOUT_POINTS, MODELS, PRODUCTS_DIR, edit_point, product_copy,
                     read_points, set_points)

INDEX = "indexpolice"
COLUMNS, ROWS = read_points(PRODUCTS_DIR / INDEX)
POINTS = sorted(ROWS)


def column(point_id: int, name: str) -> str:
    """The field ``name`` of the shipped point ``point_id``, read straight off the file."""
    return ROWS[point_id][COLUMNS.index(name)]


def table_q(model, table: str, sex: str, x: int, birth_year: int) -> float:
    """The annual rate of the factory's ``table`` at ``sex`` and attained age ``x``, read at
    ``birth_year`` where the table is generational (its trend is not ``None``) and without a
    year of birth where it is a period table."""
    generational = model.CoreTables.definition(table)[1] is not None
    return model.CoreTables.q(table, sex, x, birth_year if generational else None)


def stated_factor(point_id: int) -> float:
    """The guaranteed *Rentenfaktor* the contract states: the point's column ``rf_guar_pp``
    where it is above 0, which takes precedence over the tariff, else the tariff item
    ``rentenfaktor_guar`` of ``param_tariff_type.csv``."""
    own = float(column(point_id, "rf_guar_pp"))
    return own if own > 0.0 else float(tariff_items()["rentenfaktor_guar"])


def tariff_items() -> dict[str, str]:
    with open(PRODUCTS_DIR / INDEX / "param_tariff_type.csv", newline="",
              encoding="utf-8") as f:
        return {row["item"]: row["value"] for row in csv.DictReader(f)}


@pytest.mark.parametrize("point_id", POINTS)
def test_the_frame_runs_to_the_annuity_table_s_end_and_the_phase_turns_at_rentenbeginn(
        point_id, product_models):
    model = product_models(INDEX)
    item = model.Projection[point_id]
    table = tariff_items().get("annuity_mort_table", tariff_items()["mort_table"])
    assert item.proj_len() == 12 * (model.CoreTables.end_age(table) - item.issue_age())
    start = 12 * (item.ret_age() - item.issue_age())
    assert item.payout_t() == item.ret_start_mth() == start and item.t_start() < start
    assert item.acc_len_y() == start // 12
    for t in (item.t_start(), start - 1):
        assert item.in_deferment(t) and item.claim_status_mth(t) in ("none", "call_phase"), t
    for t in (start, start + 1, start + 12, item.proj_len() - 1):
        assert not item.in_deferment(t) and item.claim_status_mth(t) == "annuity", t
        assert item.prem_inst_pp(t) == 0.0 and item.premiums(t) == 0.0, t
        assert item.lapse_rate_mth(t) == 0.0 and item.pols_lapse(t) == 0.0, t
        assert item.claims(t, "MATURITY") == 0.0 and item.claims(t, "LAPSE") == 0.0, t
    assert item.lapse_rate_mth(start - 1) == 0.0
    n = item.acc_len_y()
    assert item.av(n) == 0.0 and item.index_credit_pp(n) == 0.0
    assert item.result_index().index[-1] == n


@pytest.mark.parametrize("point_id", POINTS)
def test_the_share_annuitised_follows_ann_option_and_the_rest_is_paid_as_capital(
        point_id, product_models):
    item = product_models(INDEX).Projection[point_id]
    share = {"annuity": 1.0, "cash": 0.0}[item.ann_option()]
    assert item.annuitised_share() == share
    last = item.payout_t() - 1
    n = item.acc_len_y()
    capital = item.mat_pp(n - 1)
    assert capital == max(item.av_pp(n), item.guar_cap_pp(n)) > 0.0
    assert item.pols_maturity(last) > 0.0
    assert item.claims(last, "MATURITY") == pytest.approx(
        capital * (1.0 - share) * item.pols_maturity(last), rel=1e-12)
    expected = item.pols_maturity(last) if share > 0.0 else 0.0
    assert item.pols_if(item.payout_t()) == expected
    assert item.pols_next(last) == 0.0


@pytest.mark.parametrize("point_id", POINTS)
def test_the_annuitants_die_on_the_table_of_the_annuity_role(point_id, product_models):
    model = product_models(INDEX)
    item = model.Projection[point_id]
    if item.annuitised_share() == 0.0:
        assert all(item.pols_if(t) == 0.0 for t in range(item.payout_t(), item.proj_len()))
        return
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    factor = float(items["annuity_mort_be_factor"])
    assert factor == 1.0
    alive = item.pols_maturity(item.payout_t() - 1)
    for t in range(item.payout_t(), item.proj_len()):
        assert item.pols_if(t) == pytest.approx(alive, rel=1e-9, abs=1e-15), t
        age = item.issue_age() + t // 12
        q = min(1.0, table_q(model, table, item.sex(), age,
                             int(column(point_id, "birth_year"))) * factor)
        rate = (1.0 if t % 12 == 11 else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1.0 / 12)
        assert item.mort_rate_mth(t) == pytest.approx(rate, rel=1e-12), t
        alive = alive * (1.0 - rate)
    assert alive == 0.0


def test_the_call_phase_defers_up_to_rentenbeginn(product_models):
    """Schema point 19 states ``call_phase`` at the valuation date; it descends from point 6."""
    projection = product_models(INDEX).Projection
    item, origin = projection[19], projection[6]
    assert item.claim_status() == "call_phase" and origin.claim_status() == "none"
    assert item.payout_t() == origin.payout_t()
    assert item.claim_status_mth(item.payout_t() - 1) == "call_phase"
    assert item.claim_status_mth(item.payout_t()) == "annuity"
    assert item.mat_pp(item.acc_len_y() - 1) == origin.mat_pp(origin.acc_len_y() - 1)


@pytest.fixture(scope="module")
def payout_copy(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-payout"), INDEX)
    set_points(folder, {21: INDEX_PAYOUT_POINTS[21]})
    edit_point(folder, 14, ret_shift_m="-60", ret_age_earliest="65")
    edit_point(folder, 15, ret_shift_m="6")
    edit_point(folder, 16, ann_option="cash")
    model = mx.read_model(folder / MODELS[INDEX], name="IndexPayoutProbe")
    yield model
    model.close()


def test_a_shift_inside_the_window_moves_the_payout_and_outside_it_raises(payout_copy,
                                                                          product_models):
    item = payout_copy.Projection[21]
    origin = product_models(INDEX).Projection[21]
    assert item.payout_t() == origin.payout_t() - 12
    assert item.acc_len_y() == origin.acc_len_y() - 1
    assert item.claim_status_mth(item.payout_t()) == "annuity"
    assert item.claim_status_mth(item.payout_t() - 1) == "none"
    assert item.lapse_rate_mth(item.payout_t() - 1) == 0.0
    assert item.pols_if(item.payout_t()) == item.pols_maturity(item.payout_t() - 1)
    for point_id, word in ((14, "ret_age_earliest"), (15, "inside a policy year")):
        with pytest.raises(Exception) as raised:
            payout_copy.Projection[point_id].payout_t()
        assert "ValueError" in str(raised.value) and word in str(raised.value), point_id


def test_ann_option_leads_and_annuitize_share_is_read_by_no_formula(payout_copy,
                                                                    product_models):
    """Point 16 of the copy states ``cash`` beside the share 1.0 it states as shipped: the
    share is 0."""
    item = payout_copy.Projection[16]
    origin = product_models(INDEX).Projection[16]
    assert item.annuitised_share() == 0.0 and origin.annuitised_share() == 1.0
    last = item.payout_t() - 1
    assert item.claims(last, "MATURITY") == pytest.approx(
        origin.mat_pp(origin.acc_len_y() - 1) * origin.pols_maturity(last), rel=1e-12)
    assert all(item.pols_if(t) == 0.0 for t in range(item.payout_t(), item.proj_len()))


def generation_rate(item) -> float:
    """The Rechnungszins of the window of ``generation_table.csv`` that opens last among those
    open in the calendar year of *Rentenbeginn*, read straight off the file."""
    year = item.issue_year() + item.payout_t() // 12
    with open(PRODUCTS_DIR / INDEX / "generation_table.csv", newline="",
              encoding="utf-8") as f:
        rows = [(int(row["first_issue_year"]), float(row["rechnungszins"]))
                for row in csv.DictReader(f)]
    open_rows = [row for row in rows if row[0] <= year] or [min(rows)]
    return max(open_rows)[1]


def annuity_value(model, item, rate: float, start: int, guarantee: int, cycle: int = 1,
                  timing: str = "advance", term: int = 0, esc: float = 0.0) -> float:
    """The value at ``start`` of 1 euro a year in instalments of ``cycle / 12`` euros every
    ``cycle`` months, ``advance`` at the start of each cycle or ``arrears`` at its end, an
    instalment whose pay month lies in the first ``guarantee`` months certain, none from the
    term ``term`` on where it is above 0, rising by ``esc`` at each anniversary of the start;
    on the unisex blend of the table of the annuity role read straight off the table factory
    at the insured's year of birth (the read cell of the point's column ``birth_year``, so
    that a scratch copy is read at its own), discounted at ``rate`` on the month grid. The
    defaults are 1 euro a year paid monthly in advance for life."""
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    w = float(items["unisex_mix_male"])
    born = item.birth_year()
    value, alive, months, k = 0.0, 1.0, 0, 0
    while True:
        pay = k * cycle if timing == "advance" else k * cycle + cycle - 1
        if term > 0 and pay >= term:
            break
        at = k * cycle if timing == "advance" else (k + 1) * cycle
        while months < at and alive > 0.0:
            m = start + months
            x = item.issue_age() + m // 12
            q = min(1.0, w * table_q(model, table, "M", x, born)
                    + (1.0 - w) * table_q(model, table, "F", x, born))
            alive *= ((0.0 if m % 12 == 11 else 1.0) if q >= 1.0
                      else (1.0 - q) ** (1.0 / 12.0))
            months += 1
        weight = 1.0 if pay < guarantee else alive
        if weight == 0.0:
            break
        value += (cycle / 12.0 * (1.0 + esc) ** (k * cycle // 12)
                  * (1.0 + rate) ** (-at / 12.0) * weight)
        k += 1
    return value


@pytest.mark.parametrize("point_id", POINTS)
def test_the_annuity_is_the_capital_annuitised_times_the_factor(point_id, product_models):
    """Oracle 2: the instalment at *Rentenbeginn* a second time from the capital, the share
    and the greater of the guaranteed factor of the tariff and the current factor, itself
    computed a second time from the table factory and the generation's interest. Oracle 3:
    a point with ``ann_option`` ``cash`` pays the capital and no annuity."""
    model = product_models(INDEX)
    item = model.Projection[point_id]
    start = item.payout_t()
    last = start - 1
    capital = item.mat_pp(item.acc_len_y() - 1)
    if item.ann_option() == "cash":
        assert item.claims(last, "MATURITY") == pytest.approx(
            capital * item.pols_maturity(last), rel=1e-12)
        assert item.payout_guar_pp() == 0.0 and item.ann_monthly_pp() == 0.0
        assert all(item.claims_annuity(t) == 0.0 == item.annuity_outgo(t)
                   for t in range(start, item.proj_len()))
        return
    assert item.rf_form() == "guar_max" and item.annuity_freq() == "monthly"
    assert item.annuity_timing() == "advance" and item.annuity_term_m() == 0
    assert item.ret_start_mth() == 12 * (item.ret_age() - item.issue_age())
    guaranteed = stated_factor(point_id)
    assert item.rf_guar() == guaranteed
    current = 10000.0 / (12.0 * annuity_value(model, item, generation_rate(item), start,
                                              item.guarantee_period_m()))
    assert item.rf_curr() == pytest.approx(current, rel=1e-9)
    instalment = capital * 1.0 * max(guaranteed, current) / 10000.0
    assert item.payout_guar_inst_pp(start) == pytest.approx(instalment, rel=1e-12)
    assert item.ann_monthly_pp() == pytest.approx(instalment, rel=1e-12)
    for t in (start, start + 1, start + 12, item.proj_len() - 1):
        assert item.payout_guar_inst_pp(t) == pytest.approx(instalment, rel=1e-12), t
        assert item.claims_annuity(t) == pytest.approx(instalment * item.pols_if(t),
                                                       rel=1e-12), t
        assert item.claims_guarantee(t) == 0.0 == item.claims(t, "DEATH"), t
        assert item.net_cf(t) == pytest.approx(
            -item.expenses(t) - item.claims_annuity(t) - item.claims_annuity_bonus(t),
            rel=1e-12), t


@pytest.fixture(scope="module")
def options_copy(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("index-options"), INDEX)
    set_points(folder, {21: INDEX_PAYOUT_POINTS[21]})
    edit_point(folder, 22, guarantee_period_m="60", annuity_death_form="guarantee_period")
    # the second life of point 3, issued in 2027, is 43 then, born in 1984
    edit_point(folder, 3, lives="2", survivor_share="0.6",
               issue_age2="43", birth_year2="1984", sex2="M")
    model = mx.read_model(folder / MODELS[INDEX], name="IndexOptionsProbe")
    yield model
    model.close()


def test_a_zeitrente_in_arrears_with_guarantee_and_refund_pays_by_the_form(options_copy):
    """Point 21 of the copy states a quarterly *Zeitrente* in arrears rising by 1 %, a
    guarantee of 60 months, ``capital_less_annuity`` and ``guar_only``, and a start twelve
    months before the agreed *Rentenbeginn*."""
    item = options_copy.Projection[21]
    start = item.payout_t()
    assert item.annuity_cycle() == 3 and item.guarantee_period_m() == 60
    monthly = item.mat_pp(item.acc_len_y() - 1) * item.rf_guar() / 10000.0
    # the contract's factor is promised for the agreed Rentenbeginn and restated at the moved
    # one by the ratio of the Rentenbarwerte on the contract's bases
    agreed = 12 * (int(column(21, "ret_age")) - int(column(21, "issue_age")))
    assert start == agreed - 12
    form = dict(guarantee=60, cycle=3, timing="arrears", term=item.annuity_term_m(), esc=0.01)
    rate = item.rechnungszins()
    restated = (stated_factor(21) * annuity_value(options_copy, item, rate, agreed, **form)
                / annuity_value(options_copy, item, rate, start, **form))
    assert restated < stated_factor(21)
    assert item.rf_applied() == item.rf_guar() == pytest.approx(restated, rel=1e-9)
    assert item.payout_guar_inst_pp(start) == 0.0
    assert item.payout_guar_inst_pp(start + 2) == pytest.approx(3 * monthly, rel=1e-12)
    assert item.payout_guar_inst_pp(start + 14) == pytest.approx(3 * monthly * 1.01, rel=1e-12)
    end = start + item.annuity_term_m()
    assert item.payout_guar_inst_pp(end - 1) > 0.0 == item.payout_guar_inst_pp(end + 2)
    # a refund form lets nothing run on after a death
    assert all(item.claims_guarantee(t) == 0.0 for t in (start + 2, start + 59, start + 62))
    t = start + 5
    paid = sum(item.payout_guar_inst_pp(s) for s in range(start, t + 1))
    refund = max(0.0, item.payout_capital_pp() - paid)
    assert refund > 0.0
    assert item.claims(t, "DEATH") == pytest.approx(refund * item.pols_death(t), rel=1e-9)
    assert item.res_tariff_pp(start) > 0.0
    assert item.res_tariff_pp(start - 1) == item.av_pp(item.duration(start - 1))
    for t in (start, start + 2, end - 1, end + 2):
        assert item.net_cf(t) == pytest.approx(
            -item.expenses(t) - item.annuity_outgo(t) - item.claims(t, "DEATH"),
            rel=1e-12, abs=1e-9), t


def test_the_guarantee_runs_on_after_a_death_inside_it(options_copy):
    """Point 22 of the copy states a *Rentengarantiezeit* of 60 months, ``guarantee_period``."""
    item = options_copy.Projection[22]
    start = item.payout_t()
    for t in (start + 1, start + 59, start + 60, start + 61):
        died = item.pols_payout_start() - item.pols_if(t)
        guarantee = died if t < start + 60 else 0.0
        assert item.claims_guarantee(t) == pytest.approx(
            item.payout_guar_inst_pp(t) * guarantee, rel=1e-9), t
        assert item.claims(t, "DEATH") == 0.0, t
    assert item.claims_guarantee(start + 59) > 0.0


def test_a_survivor_s_annuity_follows_the_death_of_the_annuitant(options_copy):
    """Point 3 of the copy states a second life alive and a survivor's share of 0.6; the
    second life stands on the Rententafel, at its own sex, its year of birth and its age, times
    ``annuity_mort_be_factor``, computed a second time from the table factory."""
    item = options_copy.Projection[3]
    start = item.payout_t()
    assert item.has_survivor()
    items = tariff_items()
    table = items.get("annuity_mort_table", items["mort_table"])
    factor = float(items["annuity_mort_be_factor"])
    alive, living = 1.0, {}
    for t in range(item.t_start(), start + 121):
        living[t] = alive
        q = min(1.0, table_q(options_copy, table, "M", 43 + t // 12, 1984) * factor)
        alive *= 1.0 - ((1.0 if t % 12 == 11 else 0.0) if q >= 1.0
                        else 1.0 - (1.0 - q) ** (1.0 / 12.0))
    for t in (start, start + 1, start + 120):
        alive2 = living[t]
        assert item.prob_alive2_annuity(t) == pytest.approx(alive2, rel=1e-9), t
        expected = (0.6 * (item.payout_guar_inst_pp(t) + item.payout_sur_inst_pp(t))
                    * item.pols_payout_died(t) * alive2)
        assert item.claims_survivor(t) == pytest.approx(expected, rel=1e-9, abs=1e-12), t
        assert item.annuity_outgo(t) == pytest.approx(
            item.claims_annuity(t) + item.claims_annuity_bonus(t) + item.claims_survivor(t),
            rel=1e-12), t
    assert item.claims_survivor(start + 120) > 0.0


def reserve_value(model, item, rate: float) -> float:
    """The value at *Rentenbeginn* of the guaranteed instalments of the reserve
    (``res_guar_inst_pp``), monthly in advance, each
    weighted by the first-order probability of living on the unisex blend of the table of the
    annuity role read straight off the table factory, discounted at ``rate``."""
    start = item.payout_t()
    return (item.res_guar_inst_pp(start) * 12.0
            * annuity_value(model, item, rate, start, item.guarantee_period_m()))


@pytest.mark.parametrize("point_id", POINTS)
def test_the_reserve_in_payment_is_the_value_of_the_guaranteed_annuity(point_id,
                                                                     product_models):
    model = product_models(INDEX)
    item = model.Projection[point_id]
    start = item.payout_t()
    for t in (item.t_start(), start - 1):
        assert item.res_tariff_pp(t) == item.av_pp(item.duration(t)), t
        assert item.zzr(t) == 0.0, t
    if item.annuitised_share() == 0.0:
        assert item.res_tariff_pp(start) == 0.0
        return
    expected = reserve_value(model, item, item.rechnungszins())
    assert item.res_tariff_pp(start) == pytest.approx(expected, rel=1e-9)
    assert item.res_tariff(start) == item.res_tariff_pp(start) * item.pols_if(start)
    assert item.zzr(start) == 0.0 and item.rechnungszins() < item.zzr_ref_rate()
