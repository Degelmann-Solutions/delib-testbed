"""The Sofortrente on the payout of the core (``docs/core.md``, "The Sofortrente on the payout
of the core").

- *The single premium buys the agreed benefits:* on shipped points the present value of the
  agreed benefits is computed a second time straight from the table factory's rates and the
  point's *Rechnungszins*, month by month the first-order probability of living (the unisex
  blend of the two sexes at each life's year of birth, the geometric twelfth of the annual
  rate) times the discount: the guaranteed instalments of point 1, certain inside its
  *Rentengarantiezeit*, those of point 4 with its *Hinterbliebenenrente* to the second life
  after the annuitant's death, those of point 6 after its *Aufschubzeit* with the
  *Kapitalrückgewähr* of the single premium less the guaranteed instalments paid; with the
  loading of the annuity value it is the single premium after the acquisition loading.
- *The phase and the state in payment:* every shipped point starts its annuity at the core's
  ``annuity_start_mth()``, its deferment in months, and its guarantee ends at the core's
  ``guarantee_end_mth()``; the point in force derives its months in payment from its
  duration.
- *A point in payment with a guarantee left:* in a scratch copy point 1 is in payment at the
  valuation date (36 months paid, 84 of the guarantee left), and in another one in the
  run-off of the guarantee (the annuitant dead): the guarantee is paid exactly up to its end,
  on the deaths in payment and on every policy of the run-off, and nothing from its end on.

The values of the fixtures are settings of this test; the tests read shipped points and change
a scratch copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

SOFORT = "sofortrente"
TABLE = "dav2004r_proxy"
# point 1 in payment at the valuation date, 36 months paid, 84 of the 120 of its guarantee left
IN_PAYMENT = (1, {"duration_m_init": "36", "annuity_duration_m_init": "36",
                  "annuity_pp_init": "6000.0", "annuity_sur_pp_init": "600.0",
                  "guarantee_m_left_init": "84"})
# the same point in the run-off of the guarantee: its annuitant has died
RUNOFF = (1, {**IN_PAYMENT[1], "claim_status": "guarantee_runoff"})


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


def first_order_lives(item, tables, life: int, length: int) -> list[float]:
    """The first-order survival to the start of each month 0 .. length of a life, straight
    from the table factory: the unisex blend of the two sexes at the life's year of birth,
    the geometric twelfth of the annual rate, a rate of 1 in the last month of its year."""
    mix = item.unisex_mix_male()
    age0 = item.issue_age(life)
    cohort = item.birth_year(life)
    lives, alive = [1.0], 1.0
    for m in range(length):
        if alive > 0.0:
            x = age0 + m // 12
            q_m = tables.q(TABLE, "M", x, cohort)
            q_f = tables.q(TABLE, "F", x, cohort)
            q = 1.0 if q_m >= 1.0 and q_f >= 1.0 else mix * q_m + (1.0 - mix) * q_f
            if q >= 1.0:
                rate = 1.0 if m % 12 == 11 else 0.0
            else:
                rate = 1.0 - (1.0 - q) ** (1.0 / 12.0)
            alive = alive * (1.0 - rate)
        lives.append(alive)
    return lives


def priced_premium(item, value_per_unit: float, refund: float = 0.0) -> None:
    """R times the value per unit of instalment, loaded, and the refund leg are the single
    premium after the acquisition loading."""
    data = item.parent.parent.Data
    alpha, beta = data.param("load_acq_sp_once"), data.param("load_admin_annval_once")
    premium = float(item.model_point()["prem_gross_level_pp"])
    r = item.annuity_guar_inst_pp(0)
    assert r > 0.0 and item.annuity_inst_pp_init() == 0.0
    assert r * value_per_unit * (1.0 + beta) + refund == pytest.approx(
        premium * (1.0 - alpha), rel=1e-9, abs=0.0)


@pytest.fixture(scope="module")
def shipped(product_models):
    model = product_models(SOFORT)
    return model.Projection, model.CoreTables


def test_point_1_buys_its_guaranteed_instalments_and_the_guarantee(shipped):
    projection, tables = shipped
    item = projection[1]
    assert (item.annuity_freq(), item.annuity_timing(), item.guarantee_period_m()) == (
        "monthly", "advance", 120)
    assert item.annuity_death_form() == "none" and item.survivor_share() == 0.0
    rate = float(item.model_point()["rechnungszins"])
    assert item.int_rate("prem") == rate
    lives = first_order_lives(item, tables, 1, item.proj_len())
    value = sum((1.0 + rate) ** (-k / 12.0) * (1.0 if k < 120 else lives[k])
                for k in range(item.proj_len()))
    priced_premium(item, value)


def test_point_4_buys_its_instalments_and_the_survivors_annuity(shipped):
    projection, tables = shipped
    item = projection[4]
    assert item.survivor_share() == 0.6 and item.guarantee_period_m() == 0
    rate = float(item.model_point()["rechnungszins"])
    first = first_order_lives(item, tables, 1, item.proj_len())
    second = first_order_lives(item, tables, 2, item.proj_len())
    value = sum((1.0 + rate) ** (-k / 12.0)
                * (first[k] + 0.6 * (1.0 - first[k]) * second[k])
                for k in range(item.proj_len()))
    priced_premium(item, value)


def test_point_6_buys_its_deferred_instalments_and_the_refund(shipped):
    projection, tables = shipped
    item = projection[6]
    assert item.annuity_start_mth() == 60 == item.deferment_period_m()
    assert item.annuity_death_form() == "premium_refund_less_annuity"
    rate = float(item.model_point()["rechnungszins"])
    premium = float(item.model_point()["prem_gross_level_pp"])
    lives = first_order_lives(item, tables, 1, item.proj_len() + 1)
    value = sum((1.0 + rate) ** (-k / 12.0) * lives[k] for k in range(60, item.proj_len()))
    r = item.annuity_guar_inst_pp(0)
    refund = sum((1.0 + rate) ** (-t / 12.0) * (lives[t] - lives[t + 1])
                 * max(premium - (0 if t < 60 else t - 59) * r, 0.0)
                 for t in range(item.proj_len()))
    priced_premium(item, value, refund)
    assert item.check_equivalence()


@pytest.mark.parametrize("point_id", range(1, 15))
def test_the_payout_starts_at_the_cores_rentenbeginn(point_id, shipped):
    projection, _tables = shipped
    item = projection[point_id]
    start = item.annuity_start_mth()
    assert start == item.deferment_period_m() == item.payout_start_mth()
    assert item.guarantee_end_mth() == start + item.guarantee_period_m()
    if item.duration_m_init() > 0:
        assert item.is_payout_init()
        assert item.annuity_duration_m_init() == item.duration_m_init() - start
    for t in months(item):
        if t >= start:
            assert item.claim_status_mth(t) == "annuity" and item.is_in_payout(t), t
        else:
            assert item.claim_status_mth(t) == "none" and not item.is_in_payout(t), t
            assert item.annuity_payments(t) == 0.0 == item.payment_factor(t), t
    pay = [t for t in months(item) if item.is_annuity_pay_month(t)]
    assert pay and pay[1] - pay[0] == item.annuity_cycle()
    first = start + (item.annuity_cycle() - 1 if item.annuity_timing() == "arrears" else 0)
    assert pay[0] == max(first, item.t_start())


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory):
    """The scratch copies with point 1 in payment and in the run-off, read as models."""
    models = {}
    for name, (point_id, changes) in (("in-payment", IN_PAYMENT), ("runoff", RUNOFF)):
        folder = product_copy(tmp_path_factory.mktemp(name), SOFORT)
        edit_point(folder, point_id, **changes)
        models[name] = mx.read_model(folder / MODELS[SOFORT], name=f"Sofort_{name}".replace(
            "-", "_"))
    yield models
    for model in models.values():
        model.close()


def test_a_point_in_payment_pays_its_guarantee_exactly_up_to_its_end(fixtures):
    item = fixtures["in-payment"].Projection[1]
    assert item.is_payout_init() and item.t_start() == 36 == item.annuity_duration_m_init()
    assert item.annuity_start_mth() == 0 and item.guarantee_end_mth() == 120
    assert item.payout_guar_inst_pp(36) == pytest.approx(500.0, rel=1e-15)
    assert item.payout_sur_inst_pp(36) == pytest.approx(50.0, rel=1e-15)
    died = 0.0
    for t in months(item):
        inst = item.payout_guar_inst_pp(t) + item.payout_sur_inst_pp(t)
        assert item.pols_payout_died(t) == pytest.approx(died, rel=1e-12, abs=1e-15), t
        if t < 120:
            assert item.claims(t, "GUARANTEE") == pytest.approx(inst * died, rel=1e-12,
                                                                abs=1e-12), t
        else:
            assert item.claims(t, "GUARANTEE") == 0.0, t
        assert item.annuity_payments(t) == pytest.approx(
            inst * item.pols_if_init() * item.lives_if(t), rel=1e-12, abs=0.0), t
        died += item.pols_if_init() * item.lives_if(t) * item.mort_rate_mth(t)
    assert item.claims(119, "GUARANTEE") > 0.0
    for check in ("check_payment_factor", "check_guarantee_certain", "check_net_cf",
                  "check_annuity_roll_fwd", "check_refund_run_off", "check_equivalence"):
        assert getattr(item, check)(), check


def test_a_point_in_the_runoff_pays_the_guarantee_on_every_policy_up_to_its_end(fixtures):
    item = fixtures["runoff"].Projection[1]
    assert item.claim_status() == "guarantee_runoff" and item.guarantee_end_mth() == 120
    for t in months(item):
        assert item.annuity_payments(t) == 0.0, t
        inst = item.payout_guar_inst_pp(t) + item.payout_sur_inst_pp(t)
        if t < 120:
            assert inst > 0.0
            assert item.claims(t, "GUARANTEE") == pytest.approx(inst * item.pols_if_init(),
                                                                rel=1e-15), t
            assert item.pols_if(t) == item.pols_if_init(), t
        else:
            assert item.claims(t, "GUARANTEE") == 0.0 == inst, t
            assert item.pols_if(t) == 0.0, t
    for check in ("check_payment_factor", "check_guarantee_certain", "check_net_cf",
                  "check_lives_roll_fwd"):
        assert getattr(item, check)(), check


# --- the reserve (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1) ----------

NEW_BUSINESS = [p for p in range(1, 15) if p != 10]


@pytest.mark.parametrize("point_id", NEW_BUSINESS)
def test_the_reserve_at_conclusion_is_the_net_single_premium(point_id, shipped):
    """Oracle 2: the reserve at conclusion on the bases of the purpose ``res``, which are the
    bases of the premium on every shipped point, is the *Nettoeinmalbeitrag* less what the
    pricing loads beside the guaranteed benefits, the loading ``load_admin_annval_once`` of
    the annuity value, with the refund of a month's deaths paid at the end of that month, as
    the reserve pays it, where the pricing sum discounts it from the month's start."""
    projection, _tables = shipped
    item = projection[point_id]
    assert item.t_start() == 0 and item.annuity_inst_pp_init() == 0.0
    rate = item.int_rate("res")
    assert rate == item.int_rate("prem")
    assert item.annuity_mort_access_basis("M", "res") == item.annuity_mort_access_basis(
        "M", "prem")
    data = item.parent.parent.Data
    r = item.annuity_guar_inst_pp(0)
    loading = data.param("load_admin_annval_once") * r * item.annuity_factor()
    refund_end = 0.0
    if item.annuity_death_form() != "none":
        premium = float(item.model_point()["prem_gross_level_pp"])
        refund_end = sum((1.0 + rate) ** (-(t + 1) / 12.0)
                         * (item.tariff_lives(t) - item.tariff_lives(t + 1))
                         * max(premium - item.refund_units(t) * r, 0.0)
                         for t in range(item.proj_len()))
        assert refund_end > 0.0
    expected = item.net_single_prem() - loading - item.refund_pv() + refund_end
    assert item.res_tariff_pp(0) == pytest.approx(expected, rel=1e-9)
    assert item.res_tariff(0) == item.res_tariff_pp(0) * item.pols_if_init()


def test_the_reserve_of_the_runoff_is_the_guarantee_left(fixtures):
    """In the run-off of the guarantee every instalment up to its end is certain and the
    reserve counts every policy, ``pols_if_init()``."""
    item = fixtures["runoff"].Projection[1]
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    for t in (item.t_start(), 100, 119):
        expected = sum(v ** (m - t) * item.payout_guar_inst_pp(m) for m in range(t, 120))
        assert item.res_tariff_pp(t) == pytest.approx(expected, rel=1e-12), t
        assert item.res_pols(t) == item.pols_if_init()
    assert item.res_tariff_pp(120) == 0.0 == item.res_tariff(120)


def test_the_reserve_counts_the_living_annuitants(shipped):
    """``res_pols`` is the count of the policies whose annuitant lives, not the weight of a
    payment obligation ``pols_if``, which counts the guarantee after a death as well."""
    projection, _tables = shipped
    item = projection[1]
    for t in (0, 60, 119, 200):
        assert item.res_pols(t) == item.pols_if_init() * item.lives_if(t, 1), t
        assert item.res_tariff(t) == item.res_tariff_pp(t) * item.res_pols(t), t
    assert item.res_pols(60) < item.pols_if(60)
