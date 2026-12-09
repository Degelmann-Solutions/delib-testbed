"""The Riester-Rente on the payout of the core (``docs/core.md``, "The Riester-Rente on the
payout of the core").

- *The phase:* on every shipped point *Rentenbeginn* is the core's ``ret_start_mth``, the
  policy months ``12 (ret_age - issue_age)``, lengthened by an agreed extension of the
  deferment (``extend_term_m`` months from ``extend_m``, where it acts before that start);
  the phase ``claim_status_mth`` turns
  ``annuity`` there, and the accumulation (``is_accum``), the contribution and the Zulage
  fall before it alone. Schema point 19, in the call phase at the valuation date,
  accumulates up to *Rentenbeginn* as point 6 does.
- *The Rentenfaktor* (oracle 2): on every shipped point the current factor at *Rentenbeginn*
  is computed a second time from the annuitant table, read straight off the table factory
  (``q`` of ``annuity_mort_table`` at the birth year, the unisex blend at ``unisex_mix_male``),
  the *Verrentungszins* ``annuity_rechnungszins`` and the margin ``rentenfaktor_margin`` of
  ``param_tariff_type.csv``, month by month the probability of living times the discount,
  monthly in advance with the *Rentengarantiezeit* certain; the applied factor is the greater
  of it and ``rf_guar_pp``.
- *The decomposition:* on every shipped point the annuity paid (``claims_annuity``) is the
  core's guaranteed instalment on the annuitants alive and on the run-off of the guarantee,
  their count ``pols_annuity_pay``; the instalment at *Rentenbeginn* is the capital less the
  *Teilkapital* times the applied factor per 10 000; inside the guarantee the count is the
  policies converting, after it the annuitants alive; no surplus and no survivor's annuity
  is paid.
- *A Rentner at the valuation date* (oracle 3): a scratch copy states point 8 in payment
  (``claim_status`` ``annuity``): from the first month it pays ``annuity_pp_init`` a year in
  monthly instalments and its *Überschussrente* ``annuity_sur_pp_init``, its guarantee runs
  out after ``guarantee_m_left_init`` months, and it has no account, no contribution, no
  Zulage and no lump sum. The trigger is the state alone: schema point 21 states an annuity
  in ``annuity_pp_init`` with ``claim_status`` ``none`` and accumulates as point 8.
- *The survivor's annuity:* the copy gives point 12 (no guarantee) a second life and a
  survivor's share: after the annuitant's death in payment the second life is paid the share
  of the instalment, on the annuitant's deaths in payment and its own probability of living
  on the annuitant table at ``annuity_mort_be_factor``, read straight off the table factory.
- *The shift:* a scratch copy gives point 21 the values of ``helpers.RIESTER_PAYOUT_POINTS``,
  a start twelve months early inside its window: the account converts a year earlier, and a
  start off a policy anniversary raises with its month.

The values of the fixtures are settings of this test; the tests read shipped points and
change a scratch copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import (MODELS, OLD_POINTS, PRODUCTS_DIR, RIESTER_PAYOUT_POINTS, edit_point,
                     product_copy, read_points, set_points)
from test_core_payout import extended_start

RIESTER = "riester_rente"


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


POINTS = sorted(read_points(PRODUCTS_DIR / RIESTER)[1])


@pytest.mark.parametrize("point_id", POINTS)
def test_the_phase_turns_annuity_at_the_core_s_rentenbeginn(point_id, product_models):
    item = product_models(RIESTER).Projection[point_id]
    assert item.claim_status() in ("none", "call_phase")
    start = extended_start(item, 12 * (item.ret_age() - item.issue_age()))
    assert item.annuity_start_mth() == item.ret_start_mth() == start
    t_conv = start - item.clock_offset_mth()
    assert item.t_conv() == t_conv == 12 * item.k_conv() and 0 < t_conv < item.proj_len()
    for t in months(item):
        ahead = t < t_conv
        assert item.is_accum(t) == item.in_deferment(t) == ahead, t
        assert (item.claim_status_mth(t) == "annuity") == (not ahead), t
        if not ahead:
            assert not item.prem_due(t) and item.prem_inst_pp(t) == 0.0, t
    for k in range(item.proj_len_y()):
        assert item.is_accum_y(k) == (k < item.k_conv()), k
        if k > item.k_conv():
            assert item.zulage_pp(k) == 0.0 and item.eigenbeitrag_pp(k) == 0.0, k


def test_the_call_phase_accumulates_up_to_rentenbeginn(product_models):
    """Schema point 19 states ``call_phase`` at the valuation date; it descends from point 6."""
    projection = product_models(RIESTER).Projection
    item, origin = projection[19], projection[6]
    assert item.claim_status() == "call_phase" and origin.claim_status() == "none"
    assert item.t_conv() == origin.t_conv()
    for t in months(item):
        phase = "call_phase" if t < item.t_conv() else "annuity"
        assert item.claim_status_mth(t) == phase, t
        assert item.is_accum(t) == origin.is_accum(t), t
        assert item.prem_inst_pp(t) == origin.prem_inst_pp(t), t


@pytest.fixture(scope="module")
def shifted(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-shift"), RIESTER)
    set_points(folder, RIESTER_PAYOUT_POINTS)
    edit_point(folder, 22, ret_shift_m="-6")
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterShiftProbe")
    yield model
    model.close()


def test_a_shift_moves_the_conversion_and_off_the_anniversary_raises(shifted, product_models):
    item = shifted.Projection[21]
    origin = product_models(RIESTER).Projection[8]
    assert item.ret_shift_m() == -12 and item.ret_age_earliest() == 62
    assert item.ret_start_mth() == origin.ret_start_mth() - 12
    assert item.k_conv() == origin.k_conv() - 1 and item.t_conv() == origin.t_conv() - 12
    t = item.t_conv()
    assert item.is_accum(t - 1) and not item.is_accum(t)
    assert item.claim_status_mth(t) == "annuity"
    assert item.prem_inst_pp(t - 12) > 0.0 == item.prem_inst_pp(t)
    with pytest.raises(Exception, match="falls on no policy anniversary"):
        shifted.Projection[22].k_conv()
    assert OLD_POINTS[RIESTER] == 13


def tariff_items() -> dict[str, str]:
    with (PRODUCTS_DIR / RIESTER / "param_tariff_type.csv").open(encoding="utf-8",
                                                                 newline="") as handle:
        return {row["item"]: row["value"] for row in csv.DictReader(handle)}


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[RIESTER] + 1))
def test_the_rentenfaktor_is_struck_on_table_interest_and_margin(point_id, product_models):
    model = product_models(RIESTER)
    item = model.Projection[point_id]
    tables = model.CoreTables
    items = tariff_items()
    table, male = items["annuity_mort_table"], float(items["unisex_mix_male"])
    rate, margin = float(items["annuity_rechnungszins"]), float(items["rentenfaktor_margin"])
    mp = item.model_point()
    issue_age, birth = int(mp["issue_age"]), int(mp["birth_year"])
    start = 12 * (int(mp["ret_age"]) - issue_age)
    guarantee = int(mp["guarantee_period_m"])
    assert (mp["annuity_freq"], mp["annuity_timing"]) == ("monthly", "advance")
    assert int(mp["annuity_term_m"]) == 0 and float(mp["annuity_esc_rate"]) == 0.0
    value, alive, n = 0.0, 1.0, 0
    while True:
        weight = 1.0 if n < guarantee else alive
        if weight == 0.0:
            break
        value += 1.0 / 12.0 * (1.0 + rate) ** (-n / 12.0) * weight
        m = start + n
        x = issue_age + m // 12
        q = (male * tables.q(table, "M", x, birth)
             + (1.0 - male) * tables.q(table, "F", x, birth))
        if tables.q(table, "M", x, birth) >= 1.0 and tables.q(table, "F", x, birth) >= 1.0:
            q = 1.0
        q_mth = (1.0 if m % 12 == 11 else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1.0 / 12.0)
        alive *= 1.0 - q_mth
        n += 1
    factor = (1.0 - margin) * 10000.0 / (12.0 * value)
    assert item.ann_factor() == pytest.approx(value, rel=1e-12)
    assert item.rf_curr() == pytest.approx(factor, rel=1e-12)
    assert item.rentenfaktor_curr() == item.rf_curr()
    assert mp["rf_form"] == "guar_max"
    assert item.rentenfaktor_applied() == max(float(mp["rf_guar_pp"]), item.rf_curr())


AHEAD = [p for p in POINTS]


@pytest.mark.parametrize("point_id", AHEAD)
def test_the_annuity_is_the_core_s_guaranteed_instalment_on_the_count_paid(point_id,
                                                                          product_models):
    item = product_models(RIESTER).Projection[point_id]
    t_conv = item.t_conv()
    commuted = item.is_kleinbetrag()
    expected = 0.0 if commuted else ((item.capital_conv_pp() - item.teilkapital_pp())
                                     * item.rentenfaktor_applied() / 10000.0)
    assert item.payout_guar_inst_pp(t_conv) == pytest.approx(expected, rel=1e-12, abs=0.0)
    assert item.annuity_month_pp() == pytest.approx(expected, rel=1e-12, abs=0.0)
    end = t_conv + item.guarantee_period_m()
    for t in months(item):
        paid = item.claims(t, "ANNUITY")
        assert paid == item.claims_annuity(t) + item.claims_guarantee(t), t
        assert item.claims_annuity_bonus(t) == 0.0 == item.claims_survivor(t), t
        assert item.annuity_outgo(t) == 0.0, t
        count = item.pols_annuity_pay(t)
        if t < t_conv or commuted:
            assert paid == 0.0 and count == 0.0, t
            continue
        assert count == item.pols_payout(t) + item.pols_guar_runoff(t), t
        assert item.pols_payout(t) == item.pols_if(t), t
        if t < end:
            assert count == pytest.approx(item.pols_conv(), rel=1e-12), t
        else:
            assert item.pols_guar_runoff(t) == 0.0, t
        assert paid == pytest.approx(expected * count, rel=1e-12, abs=1e-12), t


# point 8 in payment at the valuation date; point 12, without a guarantee, with a second life
RENTNER = (8, {"claim_status": "annuity", "annuity_pp_init": "2400.0",
               "annuity_sur_pp_init": "120.0", "guarantee_m_left_init": "36",
               "annuity_duration_m_init": "24"})
SURVIVOR = (12, {"survivor_share": "0.6", "lives": "2", "issue_age2": "45",
                 "birth_year2": "1979", "sex2": "M"})


@pytest.fixture(scope="module")
def payout_copy(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-payout"), RIESTER)
    for point_id, changes in (RENTNER, SURVIVOR):
        edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterPayoutProbe")
    yield model
    model.close()


def test_a_rentner_pays_its_stated_annuity_from_the_first_month_and_has_no_account(
        payout_copy):
    item = payout_copy.Projection[RENTNER[0]]
    changes = RENTNER[1]
    annual, surplus = float(changes["annuity_pp_init"]), float(changes["annuity_sur_pp_init"])
    left = int(changes["guarantee_m_left_init"])
    assert item.is_payout_init() and item.k_conv() < 0 and item.annuitised_share() == 1.0
    assert item.guarantee_m_left() == left
    for t in months(item):
        assert not item.is_accum(t), t
        assert item.payout_guar_inst_pp(t) == annual / 12.0, t
        assert item.payout_sur_inst_pp(t) == surplus / 12.0, t
        assert item.premiums(t) == 0.0 == item.zulagen(t), t
        for kind in ("DEATH", "LAPSE", "TRANSFER", "LUMPSUM", "COMMUTATION"):
            assert item.claims(t, kind) == 0.0, (t, kind)
        assert item.claims(t, "ANNUITY") == pytest.approx(
            annual / 12.0 * item.pols_annuity_pay(t), rel=1e-12), t
        assert item.claims_annuity_bonus(t) == pytest.approx(
            surplus / 12.0 * item.pols_if(t), rel=1e-12), t
        if t < left:
            assert item.pols_annuity_pay(t) == pytest.approx(item.pols_if_init(), rel=1e-12), t
        else:
            assert item.pols_annuity_pay(t) == item.pols_if(t), t
    assert sum(item.payout_guar_inst_pp(t) for t in range(12)) == pytest.approx(annual,
                                                                                rel=1e-12)
    assert item.claims(0, "ANNUITY") == annual / 12.0 * item.pols_if_init()
    for k in range(item.proj_len_y()):
        assert item.av_total_pp(k) == 0.0 and item.zulage_pp(k) == 0.0, k
        assert item.prem_to_av_pp(k) == 0.0, k
    for check in ("check_net_cf", "check_av_roll_fwd", "check_guar_roll_fwd",
                  "check_pols_roll_fwd", "check_conversion", "check_zulage_lag"):
        assert item.cells[check](), check


def test_the_trigger_of_a_rentner_is_the_state_alone(product_models):
    """Schema point 21 states an annuity with ``claim_status`` ``none``: it accumulates as
    point 8, whose frame it gives."""
    projection = product_models(RIESTER).Projection
    item, origin = projection[21], projection[8]
    assert item.claim_status() == "none" and float(item.model_point()["annuity_pp_init"]) > 0.0
    assert not item.is_payout_init() and item.k_conv() == origin.k_conv()
    assert item.payout_guar_pp() == origin.payout_guar_pp() and item.payout_sur_pp() == 0.0


def test_the_survivor_is_paid_the_share_on_the_annuitant_table(payout_copy):
    model = payout_copy
    item = model.Projection[SURVIVOR[0]]
    tables = model.CoreTables
    share = float(SURVIVOR[1]["survivor_share"])
    table = tariff_items()["annuity_mort_table"]
    factor = float(tariff_items()["annuity_mort_be_factor"])
    assert item.has_survivor() and item.guarantee_period_m() == 0
    t_conv = item.t_conv()
    alive, died, seen = 1.0, 0.0, False
    for t in months(item):
        if t >= t_conv:
            inst = item.payout_guar_inst_pp(t)
            assert item.survivor_guar_inst_pp(t) == pytest.approx(share * inst, rel=1e-12), t
            expected = share * inst * died * alive
            assert item.claims_survivor(t) == pytest.approx(expected, rel=1e-10, abs=1e-12), t
            assert item.annuity_outgo(t) == item.claims_annuity_bonus(t) + item.claims_survivor(t)
            seen = seen or expected > 0.0
            died += item.pols_payout(t) * item.mort_rate_mth(t)
        q = tables.q(table, "M", item.age2(t), int(SURVIVOR[1]["birth_year2"]))
        q = q if q >= 1.0 else min(1.0, q * factor)
        q_mth = (1.0 if item.is_anniv(t) else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1 / 12)
        assert item.survivor_mort_rate_mth2(t) == pytest.approx(q_mth, rel=1e-12), t
        alive *= 1.0 - q_mth
    assert seen
