"""The benefits after the annuitant's death in payment in the core (``docs/core.md``, "The
benefits after a death in payment"): the form of the benefit on death, the run-off of the
guarantee as a state of its own and the refund.

- *The read cell* ``annuity_death_form()`` gives the column on every shipped point of every
  product (Sofort reads it in its own cell, which refuses the forms it does not compute).
- *Without a fixture nothing:* on every shipped point of every product but RV and Sofort,
  which pay their annuity through the form, the hook of the amounts is 0.0, so the guarantee
  stream is 0 in every month; no shipped point but Sofort's pays a survivor's annuity
  (``tests/test_sofort_payout.py``), and RV's shipped points pay no refund.
- *The guarantee runs off:* in a scratch copy of RV whose hooks of the amounts carry fixed
  values (and whose share annuitised is 1, the *Überschussrente* the hook's in every month), a point ahead of its annuity with the form ``guarantee_period`` carries the
  deaths in payment into the run-off; the guarantee payments are the guaranteed instalment
  times the deaths in payment of the months before, computed in the test from the count in
  payment and the monthly rate, above 0 in the guarantee and 0 from its end on; a point set
  into ``guarantee_runoff`` at the valuation date starts in the state with every policy and
  ends exactly at the end of the guarantee left; a refund form lets nothing run on.
- *The survivor's annuity:* on a point ahead of its annuity with a second life alive and
  ``survivor_share``, the survivor's payments are the share of the annuity times the deaths
  in payment of the months before times the probability that the second life lives,
  computed in the test from the count in payment, the insured's monthly rate and the rates
  of the table factory for the second life on its own sex, year of birth and age, 0 while
  the guarantee runs on and lifelong after it; on the main role's table as shipped and in a
  copy whose tariff leads an annuity role of its own; nothing without a second life.
- *The values for the reserve:* per death in a month in payment the value at its end of the
  guarantee left, of the survivor's annuity and of the refund, on the bases of the purpose
  ``res``, computed in the test from the instalments, the interest and the first-order rates
  of the second life read off the table factory.
- *The refund:* ``premium_refund_less_annuity`` and ``capital_less_annuity`` pay the
  premiums or the capital less the annuities paid, computed in the test month by month, not
  below 0 and 0 outside the payout; another value of the list raises with its name where a
  formula reads the form.

The values of the fixtures are settings of this test; the tests read shipped points and
change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points
from test_event_form import add_cells, projection_file

RV = "klassische_rentenversicherung"
GUAR, SUR, CAPITAL = 100.0, 10.0, 30000.0
# point -> the columns the fixture changes
POINTS = {
    1: {"annuity_death_form": "premium_refund_less_annuity"},
    2: {"annuity_death_form": "capital_less_annuity"},
    6: {"claim_status": "guarantee_runoff", "annuity_duration_m_init": "24",
        "guarantee_m_left_init": "30"},
    7: {"annuity_death_form": "lump_sum"},
    22: {"survivor_share": "0.6"},
    4: {"lives": "2", "issue_age2": "43", "birth_year2": "1984", "sex2": "M",
        "survivor_share": "0.6"},
}
SURVIVOR_POINT, SHARE = 4, 0.6
ROLE_TABLE = "dav2008t_proxy"
GUARANTEE_POINT = 3          # as shipped: guarantee_period, 180 months, monthly in advance
REFUND_FORMS = {1: "premium_refund_less_annuity", 2: "capital_less_annuity"}

HOOKS = '''

def payout_guar_pp():
    """The guaranteed annuity a month a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return {guar}.get(point_id, 0.0)


def payout_sur_pp():
    """The annuity from surplus a month a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return {sur}.get(point_id, 0.0)


def payout_capital_pp():
    """The capital at Rentenbeginn a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return {capital}.get(point_id, 0.0)


def annuitised_share():
    """The share annuitised a test sets to 1.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return 1.0


def res_guar_pp_mth(t):
    """The reserve values the guaranteed annuity of the hook, as the core's hook does.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return payout_guar_pp_mth(t)


def payout_sur_pp_mth(t):
    """The annuity from surplus of the hook in every month.

    Override reason: the test sets the hook, tests/test_core_annuity_death.py
    """
    return payout_sur_pp()
'''


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


def read_copy(base, name, role=False):
    """A scratch copy of RV with the fixture's points and hooks, read as a modelx model; with
    ``role`` its tariff leads an annuity role of its own."""
    folder = product_copy(base, RV)
    if role:
        with (folder / "param_tariff_type.csv").open("a", encoding="utf-8") as handle:
            handle.write(f"annuity_mort_table,{ROLE_TABLE},Setzung,[std] test fixture\n")
    for point_id, columns in POINTS.items():
        edit_point(folder, point_id, **columns)
    paid = [*POINTS, GUARANTEE_POINT, 22]
    add_cells(projection_file(folder, RV), HOOKS.format(
        guar=dict.fromkeys(paid, GUAR), sur=dict.fromkeys(paid, SUR), capital={2: CAPITAL}))
    return mx.read_model(folder / MODELS[RV], name=name)


@pytest.fixture(scope="module")
def copy(tmp_path_factory):
    model = read_copy(tmp_path_factory.mktemp("annuity-death"), "AnnuityDeathProbe")
    yield model
    model.close()


@pytest.fixture(scope="module")
def role_copy(tmp_path_factory):
    model = read_copy(tmp_path_factory.mktemp("annuity-death-role"), "AnnuityDeathRole",
                      role=True)
    yield model
    model.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cell_gives_the_form_and_no_guarantee_is_paid_without_a_hook(
        product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        stated = fields[columns.index("annuity_death_form")]
        if product != "sofortrente":
            assert item.annuity_death_form() == stated, (product, point_id)
        for t in months(item):
            # RV, Sofort, Basis, Riester and FRV pay their guarantee through the form
            if product not in (RV, "sofortrente", "basisrente", "riester_rente",
                               "fondsgebundene_rentenversicherung"):
                assert item.claims_guarantee(t) == 0.0, (product, point_id, t)
            if product != "sofortrente":
                assert item.claims_survivor(t) == 0.0, (product, point_id, t)


def test_the_shipped_points_of_rv_pay_no_refund(product_models):
    projection = product_models(RV).Projection
    for point_id in read_points(PRODUCTS_DIR / RV)[1]:
        item = projection[point_id]
        for t in months(item):
            assert item.payout_refund(t) == 0.0, (point_id, t)


def test_the_deaths_in_payment_run_off_to_the_end_of_the_guarantee(copy):
    item = copy.Projection[GUARANTEE_POINT]
    assert item.annuity_death_form() == "guarantee_period"
    assert item.annuity_cycle() == 1 and item.annuity_timing() == "advance"
    start, end = item.annuity_start_mth(), item.guarantee_end_mth()
    assert start > item.t_start() and end == start + item.guarantee_period_m() < item.proj_len()
    died, paid = 0.0, []
    for t in months(item):
        runoff = item.pols_guar_runoff(t)
        assert runoff == pytest.approx(died if start <= t < end else 0.0, rel=1e-12, abs=0.0), t
        stream = item.claims_guarantee(t)
        if start <= t < end:
            assert stream == pytest.approx(GUAR * died, rel=1e-12, abs=0.0), t
        else:
            assert stream == 0.0, t
        if stream > 0.0:
            paid.append(t)
        died += item.pols_payout(t) * item.mort_rate_mth(t)
    assert paid[0] == start + 1 and paid[-1] == end - 1


def test_a_point_in_the_run_off_starts_in_the_state_and_ends_with_the_guarantee(copy):
    item = copy.Projection[6]
    assert item.claim_status() == "guarantee_runoff" and item.guarantee_m_left() == 30
    end = item.guarantee_end_mth()
    assert end == item.duration_m_init() + 30
    for t in months(item):
        if t < end:
            assert item.pols_guar_runoff(t) == item.pols_if_init(), t
            assert item.claims_guarantee(t) == GUAR * item.pols_if_init(), t
        else:
            assert item.pols_guar_runoff(t) == 0.0 == item.claims_guarantee(t), t
        assert item.annuity_refund_pp(t) == 0.0


@pytest.mark.parametrize("point_id", sorted(REFUND_FORMS))
def test_the_refund_is_the_base_less_the_annuities_paid_never_below_zero(point_id, copy):
    item = copy.Projection[point_id]
    assert item.annuity_death_form() == REFUND_FORMS[point_id]
    start = item.annuity_start_mth()
    assert item.t_start() < start < item.guarantee_end_mth()
    premiums, annuities, seen = item.prem_cum_pp_init(), item.annuity_paid_cum_pp_init(), set()
    for t in months(item):
        premiums += item.prem_inst_pp(t)
        # RV's refund is reduced by the guaranteed annuities only (its own payout_annuity_cum_pp)
        annuities += item.payout_guar_inst_pp(t)
        base = premiums if point_id == 1 else CAPITAL
        refund = item.annuity_refund_pp(t)
        assert refund >= 0.0
        if t < start:
            assert refund == 0.0, t
            continue
        assert refund == pytest.approx(max(0.0, base - annuities), rel=1e-12, abs=1e-9), t
        assert item.pols_guar_runoff(t) == 0.0, t
        assert item.payout_refund(t) == pytest.approx(
            refund * item.pols_payout(t) * item.mort_rate_mth(t), rel=1e-12, abs=0.0)
        seen.add(refund > 0.0)
    assert seen == {True, False}


def test_a_form_the_core_does_not_build_raises_with_its_name(copy):
    item = copy.Projection[7]
    t = item.annuity_start_mth()
    assert item.annuity_death_form() == "lump_sum"
    with pytest.raises(Exception, match="annuity_death_form lump_sum is not built"):
        item.annuity_refund_pp(t)
    with pytest.raises(Exception, match="annuity_death_form lump_sum is not built"):
        item.pols_guar_runoff(t)


def second_life_alive(model, item, table):
    """The probability that the second life lives at the start of each month of the frame,
    straight from the rates of the table factory: its own sex, year of birth and age, the
    best-estimate factor, the geometric twelfth and a rate of 1 in the anniversary month."""
    tables = model.CoreTables
    generational = tables.definition(table)[1] is not None
    alive = {item.t_start(): 1.0}
    for t in months(item):
        x = item.issue_age2() + item.duration_mth(t) // 12
        q = tables.q(table, item.sex2(), x, item.birth_year2() if generational else None)
        if q < 1.0:
            q = min(1.0, q * item.mort_be_factor())
        q_mth = ((1.0 if item.duration_mth(t) % 12 == 11 else 0.0) if q >= 1.0
                 else 1.0 - (1.0 - q) ** (1.0 / 12.0))
        alive[t + 1] = alive[t] * (1.0 - q_mth)
    return alive


@pytest.mark.parametrize("case", ["main_role", "annuity_role"])
def test_the_survivor_s_annuity_follows_the_rates_of_both_lives(case, copy, role_copy):
    model = copy if case == "main_role" else role_copy
    item = model.Projection[SURVIVOR_POINT]
    table = item.mort_table_name() if case == "main_role" else ROLE_TABLE
    assert item.annuity_role_led() == (case == "annuity_role")
    assert item.has_survivor() and item.sex2() != item.sex()
    assert item.annuity_death_form() == "guarantee_period"
    assert item.annuity_cycle() == 1 and item.annuity_esc_rate() == 0.0
    start, end = item.annuity_start_mth(), item.guarantee_end_mth()
    alive2 = second_life_alive(model, item, table)
    died, paid = 0.0, []
    for t in months(item):
        stream = item.claims_survivor(t)
        if t < end:
            assert stream == 0.0, t
        else:
            expected = SHARE * (GUAR + SUR) * died * alive2[t]
            assert stream == pytest.approx(expected, rel=1e-9, abs=0.0), t
            assert item.prob_alive2_annuity(t) == pytest.approx(alive2[t], rel=1e-12)
        if stream > 0.0:
            paid.append(t)
        died += item.pols_payout(t) * item.mort_rate_mth(t)
    assert start < end == paid[0] and paid[-1] > end + 12


def test_the_survivor_s_annuity_on_one_life_is_the_core_s_order_of_two(copy):
    """Without an annuity role the survivor's state is ``prob_only2_alive`` of the second
    decrement order, the first life's deaths in payment counted from Rentenbeginn on."""
    item = copy.Projection[SURVIVOR_POINT]
    for t in months(item):
        assert item.prob_alive2_annuity(t) == item.prob_alive2(t)
    item = copy.Projection[22]
    assert item.survivor_share() > 0.0 and item.lives() == 1 and not item.has_survivor()
    for t in months(item):
        assert item.claims_survivor(t) == 0.0


def first_order_alive2(model, item, table):
    """The first-order probability that the second life lives, straight from the table
    factory: the unisex blend at its year of birth and age, the geometric twelfth."""
    tables = model.CoreTables
    w = model.Data.param("unisex_mix_male")
    generational = tables.definition(table)[1] is not None
    year = item.birth_year2() if generational else None
    alive = {item.t_start(): 1.0}
    for t in months(item):
        m = item.duration_mth(t)
        x = item.issue_age2() + m // 12
        q_m, q_f = tables.q(table, "M", x, year), tables.q(table, "F", x, year)
        q = 1.0 if q_m >= 1.0 and q_f >= 1.0 else w * q_m + (1.0 - w) * q_f
        q_mth = (1.0 if m % 12 == 11 else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1.0 / 12.0)
        alive[t + 1] = alive[t] * (1.0 - q_mth)
    return alive


@pytest.mark.parametrize("case", ["main_role", "annuity_role"])
def test_the_reserve_values_the_guarantee_left_and_the_survivor_s_annuity(case, copy,
                                                                         role_copy):
    model = copy if case == "main_role" else role_copy
    item = model.Projection[SURVIVOR_POINT]
    table = item.mort_table_name() if case == "main_role" else ROLE_TABLE
    assert item.mort_tariff_unisex() == 1 and item.basis_set("res") == {}
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    start, end, last = item.annuity_start_mth(), item.guarantee_end_mth(), item.proj_len()
    alive2 = first_order_alive2(model, item, table)
    for t in (start - 1, start, start + 50, end - 1, end, end + 100, last - 1):
        rest = sum(GUAR * v ** (u - t - 1) for u in range(t + 1, min(end, last)))
        first = max(t + 1, end)
        survivor = sum(SHARE * GUAR * alive2[u] * v ** (u - t - 1) for u in range(first, last))
        if t < start:
            rest = survivor = 0.0
        assert item.res_guarantee_rest_pp(t) == pytest.approx(rest, rel=1e-12, abs=1e-12), t
        assert item.res_survivor_pp(t) == pytest.approx(survivor, rel=1e-12, abs=1e-12), t
        assert item.res_payout_death_pp(t) == pytest.approx(rest + survivor, rel=1e-12,
                                                            abs=1e-12), t
    assert item.res_guarantee_rest_pp(start) > 0.0 and item.res_survivor_pp(end) > 0.0


def test_the_reserve_values_the_refund_at_the_end_of_the_month_of_death(copy):
    for point_id in REFUND_FORMS:
        item = copy.Projection[point_id]
        for t in months(item):
            assert item.res_payout_death_pp(t) == item.annuity_refund_pp(t), (point_id, t)
            assert item.res_guarantee_rest_pp(t) == 0.0 == item.res_survivor_pp(t)
