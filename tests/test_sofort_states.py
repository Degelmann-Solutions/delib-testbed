"""The Sofortrente's further states at the valuation date (``docs/core.md``, "The payout
phase", "The Sofortrente on the payout of the core").

A point states its state in payment by ``claim_status``: ``annuity`` (the annuitant lives and
is paid), ``guarantee_runoff`` (the annuitant has died, the guarantee runs), and now
``survivor_annuity`` (the annuitant has died, the *Hinterbliebenenrente* is paid) and
``payout_suspended`` (the annuitant lives, the payment is suspended); ``life2_alive_init`` 0
states a second life that has died. The core opens the lives at the valuation date from
them (``life1_alive_init``, ``life2_alive_init``) and the floor of the guarantee
(``guarantee_runs_on``); Sofort's survival paths ``lives_if`` start there. The oracle reads
working copies of the core and the product, run against run, never against a stored number:

- *survivor_annuity*, point 4 (60 % to the second life) in payment for 36 months: only the
  second life is paid, from the first month of the frame, the share of the stated annuity on
  its own survival path; the annuitant is paid nothing, no guarantee and no refund falls, and
  every check is true.
- *payout_suspended*, point 1 in payment with 84 months of its guarantee left: nothing is
  paid in any month, the annuitant's survival and the count run on as for the point in
  payment, and the reserve is the value of the guaranteed instalments the contract would pay
  on the annuitant's first-order survival, no guarantee and no refund beside them; every
  check is true.
- *life2_alive_init 0*, point 4 at conclusion: the second life's survival is 0, the contract
  pays and prices no *Hinterbliebenenrente*, and the single premium buys the annuitant's
  annuity alone.
- *Without a fixture nothing:* on every shipped point both lives that are there are alive at
  the valuation date, and no point states one of the two new states.

The values of the fixtures are settings of this test; the tests read shipped points and
change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

SOFORT = "sofortrente"
POINTS = sorted(read_points(PRODUCTS_DIR / SOFORT)[1])
CHECKS = ("check_net_cf", "check_lives_roll_fwd", "check_annuity_roll_fwd",
          "check_refund_run_off", "check_payment_factor", "check_guarantee_certain",
          "check_equivalence", "check_death_option_xor")
IN_PAYMENT = {"duration_m_init": "36", "annuity_duration_m_init": "36",
              "annuity_pp_init": "6000.0", "annuity_sur_pp_init": "600.0"}
# fixture -> (point, the columns it states)
FIXTURES = {
    "survivor": (4, {**IN_PAYMENT, "claim_status": "survivor_annuity"}),
    "suspended": (1, {**IN_PAYMENT, "guarantee_m_left_init": "84",
                      "claim_status": "payout_suspended"}),
    "dead2": (4, {"life2_alive_init": "0"}),
}


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(SOFORT).Projection


@pytest.fixture(scope="module")
def copies(tmp_path_factory):
    """The working copies of the fixtures, read as models."""
    models = {}
    for name, (point_id, changes) in FIXTURES.items():
        folder = product_copy(tmp_path_factory.mktemp(name), SOFORT)
        edit_point(folder, point_id, **changes)
        models[name] = mx.read_model(folder / MODELS[SOFORT], name=f"SofortStates_{name}")
    yield models
    for model in models.values():
        model.close()


def item_of(copies, name):
    return copies[name].Projection[FIXTURES[name][0]]


def test_a_survivor_in_payment_alone_is_paid_from_the_first_month(copies):
    item = item_of(copies, "survivor")
    start = item.t_start()
    assert start == 36 and item.is_payout_init() and item.annuity_start_mth() == 0
    assert item.life1_alive_init() == 0 and item.life2_alive_init() == 1
    assert item.has_survivor() and item.survivor_share() == 0.6
    alive2, surplus = 1.0, 50.0
    for t in months(item):
        assert item.claim_status_mth(t) == "survivor_annuity" and not item.is_in_payout(t), t
        assert item.lives_if(t, 1) == 0.0 == item.prob_alive1(t), t
        assert item.annuity_payments(t, "ANNUITANT") == 0.0, t
        assert item.claims(t) == 0.0 and not item.guarantee_runs_on(t), t
        assert item.lives_if(t, 2) == pytest.approx(alive2, rel=1e-12, abs=1e-300), t
        if t > start and item.annuity_months(t) % 12 == 0:
            surplus *= 1.0 + item.surplus_growth()
        paid = 0.6 * (500.0 + surplus) * item.pols_if_init() * alive2
        assert item.annuity_payments(t, "SURVIVOR") == pytest.approx(paid, rel=1e-12,
                                                                    abs=1e-12), t
        assert item.pols_if(t) == pytest.approx(item.pols_if_init() * alive2, rel=1e-12,
                                                abs=1e-300), t
        alive2 *= 1.0 - item.mort_rate_mth(t, 2)
    assert item.annuity_payments(start, "SURVIVOR") == pytest.approx(
        0.6 * 550.0 * item.pols_if_init(), rel=1e-15)
    for check in CHECKS:
        assert getattr(item, check)(), check


def test_a_suspended_payout_pays_nothing_and_its_reserve_runs_on(copies):
    item = item_of(copies, "suspended")
    start = item.t_start()
    assert start == 36 and item.is_payout_init() and item.guarantee_end_mth() == 120
    assert item.life1_alive_init() == 1
    alive = 1.0
    for t in months(item):
        assert item.is_payout_suspended(t) and not item.is_annuity_pay_month(t), t
        assert item.annuity_payments(t) == 0.0 == item.claims(t), t
        assert item.expenses_claim(t) == 0.0 and not item.guarantee_runs_on(t), t
        assert item.lives_if(t, 1) == pytest.approx(alive, rel=1e-12, abs=1e-300), t
        assert item.pols_if(t) == item.pols_if_init() * item.lives_if(t, 1), t
        assert item.res_pols(t) == item.pols_if_init() * item.lives_if(t, 1), t
        alive *= 1.0 - item.mort_rate_mth(t, 1)
    assert item.res_death_pp(start) == 0.0
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    for t in (start, 119, 240):
        expected, survival = 0.0, 1.0
        for m in range(t, item.proj_len()):
            assert item.is_annuity_due_month(m), m
            expected += v ** (m - t) * 500.0 * survival
            survival *= 1.0 - item.res_mort_mth(m)
        assert item.res_tariff_pp(t) == pytest.approx(expected, rel=1e-9), t
    for check in CHECKS:
        assert getattr(item, check)(), check


def test_a_second_life_dead_at_the_valuation_date_is_neither_paid_nor_priced(copies,
                                                                              shipped):
    item = item_of(copies, "dead2")
    origin = shipped[4]
    assert item.survivor_share() == 0.6 and item.life2_alive_init() == 0
    assert not item.has_survivor() and item.survivor_factor() == 0.0
    assert origin.has_survivor() and origin.survivor_factor() > 0.0
    for t in months(item):
        assert item.lives_if(t, 2) == 0.0 == item.prob_alive2_annuity(t), t
        assert item.annuity_payments(t, "SURVIVOR") == 0.0, t
        assert item.annuity_payments(t, "ANNUITANT") > origin.annuity_payments(t, "ANNUITANT")
        if t == 120:
            break
    data = item.parent.parent.Data
    alpha, beta = data.param("load_acq_sp_once"), data.param("load_admin_annval_once")
    premium = float(item.model_point()["prem_gross_level_pp"])
    lives = [item.tariff_lives(k, 1) for k in range(item.proj_len())]
    rate = item.int_rate("prem")
    value = sum((1.0 + rate) ** (-k / 12.0) * lives[k] for k in range(item.proj_len()))
    assert item.annuity_guar_inst_pp(0) * value * (1.0 + beta) == pytest.approx(
        premium * (1.0 - alpha), rel=1e-9)
    for check in CHECKS:
        assert getattr(item, check)(), check


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_the_lives_there_are_alive_at_the_valuation_date(point_id, shipped):
    item = shipped[point_id]
    start = item.t_start()
    assert item.claim_status() in ("annuity", "none")
    assert item.life1_alive_init() == 1 and item.lives_if(start, 1) == 1.0
    assert not item.is_payout_suspended(start)
    if item.survivor_share() > 0.0:
        assert item.has_survivor() and item.lives_if(start, 2) == 1.0
    else:
        assert item.lives_if(start, 2) == 0.0
    for t in (start, start + 1, start + 13):
        assert item.is_annuity_due_month(t) == item.is_annuity_pay_month(t), t
