"""The klassische RV on the payout of the core (``docs/core.md``, "The klassische RV on the
payout of the core").

- *The annuity at Rentenbeginn:* on every shipped point ahead of its annuity, the guaranteed
  instalment of the first month in payment is computed a second time from the conversion
  capital, the share annuitised ``1 - kapitalwahl_rate`` and the applied *Rentenfaktor*, the
  greater of the guaranteed and the current factor of the columns and the table, per
  10 000 of capital; the guaranteed annuity paid is it times the policies converting, the
  in-force at *Rentenbeginn* over the share.
- *The factor and the present value:* RV's applied factor is the core's ``rf_applied``,
  the current factor ``rf_curr`` RV's table; the diagnostic ``annuity_due_factor`` is twelve
  times the core's present value at *Rentenbeginn* on the purpose ``annuity``.
- *The decomposition:* in every month the annuity payments are the guaranteed annuity of the
  living annuitants, their *Überschussrente* and the guarantee paid on after a death in
  payment; inside the *Rentengarantiezeit* the count paid on stays the count at its start,
  the guarantee payments are the guaranteed instalment times the deaths in payment of the
  months before, and from its end they are 0.
- *The survivor's annuity:* a scratch copy gives point 4 the tariff
  ``rente_hinterbliebene`` with a second life alive and ``survivor_share``; from the end of
  the guarantee its survivor's payments are the share of the instalments times the deaths
  in payment of the months before times the probability that the second life lives, read
  off the core's decrement order of two lives, and they are a part of the annuity payments;
  every shipped point pays none.
- *A point in payment:* in a scratch copy a shipped point is set into payment at the
  valuation date; it opens without an account of the deferment, its first instalment is
  ``annuity_pp_init / 12`` and ``annuity_sur_pp_init / 12``, and its guarantee ends after
  ``guarantee_m_left_init`` months.

The values of the fixture are settings of this test; the tests read shipped points and change
a scratch copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, OLD_POINTS, edit_point, product_copy
from test_rv_payout_runs import IN_PAYMENT, SURVIVOR

RV = "klassische_rentenversicherung"


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[RV] + 1))
def test_the_annuity_at_rentenbeginn_is_capital_times_share_times_factor(point_id,
                                                                        product_models):
    item = product_models(RV).Projection[point_id]
    start = item.annuity_start_mth()
    share = 1.0 - float(item.model_point()["kapitalwahl_rate"])
    assert item.annuitised_share() == share
    assert start == item.deferment_period_m() and item.t_start() < start < item.proj_len()
    factor = max(float(item.model_point()["rf_guar_pp"]), item.annuity_rate_curr())
    expected = item.capital_conv_pp() * share * factor / 10000.0
    assert item.payout_guar_inst_pp(start) == pytest.approx(expected, rel=1e-12, abs=0.0)
    converting = item.pols_if(start) / share if share > 0.0 else 0.0
    assert item.annuity_guar(start) == pytest.approx(expected * converting, rel=1e-12,
                                                     abs=0.0)
    assert item.payout_guar_inst_pp(start - 1) == 0.0 == item.annuity_guar(start - 1)


@pytest.mark.parametrize("point_id", [1, 3, 6, 10, 11])
def test_the_payments_are_the_annuity_the_surplus_and_the_guarantee(point_id, product_models):
    item = product_models(RV).Projection[point_id]
    start, end = item.annuity_start_mth(), item.guarantee_end_mth()
    assert item.guarantee_period_m() > 0 and end == start + item.guarantee_period_m()
    converting = item.pols_if(start) / item.annuitised_share()
    died, seen = 0.0, set()
    for t in months(item):
        paid = (item.annuity_guar(t) + item.claims_annuity_bonus(t) + item.claims_guarantee(t)
                + item.claims_survivor(t))
        assert item.annuity_payments(t) == paid, t
        assert item.claims_survivor(t) == 0.0, t
        if t < start:
            assert item.pols_annuity(t) == 0.0 == item.annuity_payments(t), t
            continue
        guar = item.payout_guar_inst_pp(t)
        assert item.claims_annuity_bonus(t) == item.payout_sur_inst_pp(t) * item.pols_payout(t)
        if t < end:
            assert item.pols_annuity(t) == pytest.approx(converting, rel=1e-12), t
            assert item.claims_guarantee(t) == pytest.approx(guar * died, rel=1e-12,
                                                             abs=1e-15), t
            seen.add(item.claims_guarantee(t) > 0.0)
        else:
            assert item.claims_guarantee(t) == 0.0, t
            assert item.pols_annuity(t) == item.pols_payout(t), t
        died += item.pols_payout(t) * item.mort_rate_mth(t)
    assert seen == {False, True}


@pytest.fixture(scope="module")
def in_payment(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rv-in-payment"), RV)
    point_id, changes = IN_PAYMENT
    edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[RV], name="RvInPayment")
    yield model
    model.close()


def test_a_point_in_payment_opens_from_its_stated_values(in_payment):
    point_id, changes = IN_PAYMENT
    item = in_payment.Projection[point_id]
    assert item.is_payout_init() and item.annuitised_share() == 1.0
    t0 = item.t_start()
    assert t0 == int(changes["duration_m_init"])
    assert item.annuity_start_mth() == t0 - int(changes["annuity_duration_m_init"])
    assert item.aufschub_y() * 12 <= item.annuity_start_mth()
    for k in range(item.k_start(), item.proj_len_y()):
        assert item.av_pp(k) == 0.0 == item.av_sur_pp(k) and item.prem_pp(k) == 0.0, k
    assert item.payout_guar_inst_pp(t0) == float(changes["annuity_pp_init"]) / 12.0
    assert item.payout_sur_inst_pp(t0) == float(changes["annuity_sur_pp_init"]) / 12.0
    assert item.annuity_payments(t0) == pytest.approx(
        (float(changes["annuity_pp_init"]) + float(changes["annuity_sur_pp_init"])) / 12.0
        * item.pols_if_init(), rel=1e-15)
    end = t0 + int(changes["guarantee_m_left_init"])
    assert item.guarantee_end_mth() == end
    for t in months(item):
        assert item.pols_commutation(t) == 0.0 and item.lapse_rate(t) == 0.0
        if t < end:
            assert item.pols_annuity(t) == pytest.approx(item.pols_if_init(), rel=1e-12), t
        else:
            assert item.claims_guarantee(t) == 0.0 and item.pols_guar_runoff(t) == 0.0, t
    assert item.claims_guarantee(end - 1) > 0.0
    assert item.check_annuity_guarantee() and item.check_av_roll_fwd()


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[RV] + 1))
def test_the_factor_and_the_present_value_are_the_core_s(point_id, product_models):
    item = product_models(RV).Projection[point_id]
    assert item.rf_form() == "guar_max" and item.rf_guar() == item.rf_guar_pp()
    assert item.rf_curr() == item.annuity_rate_curr()
    assert item.annuity_rate_appl() == item.rf_applied() == max(item.rf_guar_pp(),
                                                                 item.annuity_rate_curr())
    assert item.annuity_due_factor() == 12.0 * item.annuity_pv(item.annuity_start_mth(),
                                                               "annuity")
    assert item.annuity_due_factor() > 0.0


@pytest.fixture(scope="module")
def survivor(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rv-survivor"), RV)
    point_id, changes = SURVIVOR
    edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[RV], name="RvSurvivor")
    yield model
    model.close()


def test_the_survivor_s_annuity_of_the_tariff_is_the_core_s(survivor):
    point_id, changes = SURVIVOR
    item = survivor.Projection[point_id]
    share = float(changes["survivor_share"])
    assert item.tariff_id() == "rente_hinterbliebene" and item.has_survivor()
    start, end = item.annuity_start_mth(), item.guarantee_end_mth()
    died, paid = 0.0, []
    for t in months(item):
        stream = item.claims_survivor(t)
        if t < end:
            assert stream == 0.0, t
        else:
            inst = share * (item.payout_guar_pp_mth(t) + item.payout_sur_pp_mth(t)) * (
                item.annuitised_share())
            expected = inst * died * item.prob_alive2(t)
            assert stream == pytest.approx(expected, rel=1e-9, abs=1e-12), t
        assert item.annuity_payments(t) == (item.annuity_guar(t) + item.claims_annuity_bonus(t)
                                            + item.claims_guarantee(t) + stream), t
        if stream > 0.0:
            paid.append(t)
        died += item.pols_payout(t) * item.mort_rate_mth(t)
    assert start < end == paid[0] and paid[-1] > end + 12


REFUND = (1, {"annuity_death_form": "premium_refund_less_annuity", "guarantee_period_m": "0"})


@pytest.fixture(scope="module")
def refund(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("rv-refund"), RV)
    point_id, changes = REFUND
    edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[RV], name="RvRefund")
    yield model
    model.close()


def test_the_refund_on_death_in_payment_is_paid_in_the_death_claims(refund):
    point_id, changes = REFUND
    item = refund.Projection[point_id]
    share = item.annuitised_share()
    assert 0.0 < share < 1.0 and item.annuity_death_form() == changes["annuity_death_form"]
    start = item.annuity_start_mth()
    # the premiums of the deferment, the annuitised share of them, the guaranteed annuities paid
    premiums = sum(item.prem_inst_pp(t) for t in range(item.t_start(), start))
    base = share * (item.prem_cum_pp_init() + premiums)
    assert premiums > 0.0
    assert item.payout_prem_cum_pp(start - 1) == pytest.approx(base, rel=1e-12)
    paid, previous, seen = 0.0, None, set()
    for t in months(item):
        if t < start:
            assert item.claims(t, "DEATH") == item.benefit_death_pp(t) * item.pols_death(t)
            assert item.benefit_death_pp(t) == item.db_pp(item.duration(t))
            continue
        paid += item.payout_guar_inst_pp(t)
        assert item.payout_annuity_cum_pp(t) == pytest.approx(paid, rel=1e-12), t
        expected = max(0.0, base - paid)
        assert item.annuity_refund_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-9), t
        assert item.benefit_death_pp(t) == pytest.approx(expected / share, rel=1e-9, abs=1e-9)
        assert item.claims(t, "DEATH") == pytest.approx(item.payout_refund(t), rel=1e-9,
                                                         abs=1e-12), t
        assert item.claims_guarantee(t) == 0.0 and item.pols_guar_runoff(t) == 0.0, t
        if previous is not None:
            assert item.annuity_refund_pp(t) <= previous
            if previous > 0.0 and item.payout_guar_inst_pp(t) > 0.0:
                assert item.annuity_refund_pp(t) < previous
        previous = item.annuity_refund_pp(t)
        seen.add(previous > 0.0)
    assert seen == {False, True}
    assert item.annuity_refund_pp(start) < base
    for check in ("check_net_cf", "check_pols_roll_fwd", "check_decrement_closure",
                  "check_av_roll_fwd", "check_av_sur_roll_fwd", "check_prem_split",
                  "check_cv_floor", "check_annuity_conv", "check_annuity_guarantee"):
        assert getattr(item, check)(), check


def test_the_capital_form_refunds_the_annuitised_capital_and_the_other_forms_pay_nothing(
        refund, product_models):
    item = refund.Projection[REFUND[0]]
    start = item.annuity_start_mth()
    assert item.payout_capital_pp() == item.capital_conv_pp() * item.annuitised_share()
    neutral = product_models(RV).Projection[REFUND[0]]
    for t in (start, start + 12, neutral.proj_len() - 1):
        assert neutral.annuity_refund_pp(t) == 0.0 and neutral.benefit_death_pp(t) == 0.0
    assert neutral.annuity_death_form() == "guarantee_period"
