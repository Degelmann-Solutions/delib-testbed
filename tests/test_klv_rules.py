"""The rules of the Kapitallebensversicherung that the runs of the product alone do not show.

- No cell returns ``None``, which the traced modelx model refuses: where a point carries
  no part-payment plan, ``teil_plan()`` is ``"none"`` and ``teil_years()`` is empty, and
  where no switch of the surplus use acts, the new pool's ``pool_form("new")`` is ``"none"``.
- Under the tariff termfix the reserve rolls forward to the *Ablauf*: a policy dying in the last
  policy year keeps the sum, paid at the *Ablauf* that closes the year, and a policy dying after a
  *Beitragsfreistellung* keeps the paid-up sum, so ``check_res_roll_fwd`` holds on scratch
  termfix points, points 1 and 10 under the tariff termfix (the tariff the schema points 15
  and 24 stated before ``tariff_id`` was carried), and on point 1 under termfix made paid-up in
  its tenth policy year.
- A point whose state changes against its election runs without a recursion: a point paid-up at
  the valuation date with its election still to come is not paid-up before the election year, so
  the paid-up sum is bought without asking for itself, and a reserve-carried pause at the
  valuation date of a point elected paid-up before it leaves the reserve that bought the paid-up
  sum alone. Both are scratch points cut down from a larger table of points.
- A year whose first-order death rate is a certainty, which the *Sterbegeld*'s term to age 100
  reaches on the tables of generation 1942, closes the reserve at the next year's, and an agreed
  *Beitragsfreistellung* that would fall after the *Ablauf* never falls; both scratch points
  are cut down from a larger table of points, where they raised a ``ZeroDivisionError``.
- A reinstatement needs the paid-up sum its premium is struck on: a point paid-up by its state
  without one is not reinstated, one with it is, and a point paid-up with its sum releases no
  reserve at an election still to come; ``check_res_roll_fwd`` holds on each, scratch points cut
  down from a larger table of points where it was false.
- A premium pattern over a premium term no longer than its half-premium phase is refused in
  every year, a scratch point cut down from a larger table of points.
- A premium dynamic (``dyn_rate`` above 0 with ``dyn_form`` ``premium``, set on a scratch copy of a shipped
  point) raises the premium at every anniversary after the valuation date by the rate against the premium of
  the year before, but not at an anniversary after which fewer than 60 months of premium payment remain,
  buys an additional sum on each increase, and keeps the reserve rolling forward and the checks true; under
  the form ``benefit`` (the form of the shipped points that carry a rate) it raises the sum in the same years
  by the rate and the premium by the premium of the additional sum; with the rate 0 it changes nothing and
  raises no error.
- Every shipped point carries the generation of its *Beginnjahr*: the youngest generation of
  ``deckrv_table.csv`` at or before its ``issue_year`` (decision of the owner, 2026-11-27), and
  keeps to the *Höchstrechnungszins* of that generation.
- A key of the *Bewertungsreserven* (``bwr_key_init`` above 0, shipped points 19 and 24) starts at that value at the Stichtag, grows at
  each later anniversary by the *Deckungskapital*, and a half of 2 % of it is paid with the *Ablauf*; at 0 it is zero.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

KLV = "kapitallebensversicherung"


def test_no_cell_returns_none_on_the_modelx_model(product_models):
    projection = product_models(KLV).Projection
    for point_id in read_points(PRODUCTS_DIR / KLV)[1]:
        item = projection[point_id]
        assert item.teil_plan() == "none", point_id
        assert item.teil_years() == (), point_id
        assert item.teil_remaining_share(item.policy_term()) == 1.0, point_id
        assert item.pool_form("old") == item.surplus_use(), point_id
        if not item.surplus_switch_acts():
            assert item.pool_form("new") == "none", point_id
            assert item.pool_value_pp("new", item.k_start()) == 0.0, point_id


def test_a_part_payment_plan_still_names_its_plan(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, tariff_id="teilauszahlung", payout_plan_id="plan_b")
    model = mx.read_model(folder / MODELS[KLV], name="TeilProbe")
    try:
        item = model.Projection[1]
        assert item.teil_plan() == "plan_b"
        assert item.teil_years() == tuple(range(5, int(item.policy_term()), 5))
    finally:
        model.close()


def test_the_termfix_reserve_rolls_forward_to_the_ablauf(tmp_path):
    folder = product_copy(tmp_path, KLV)
    for point_id in (1, 10):
        edit_point(folder, point_id, tariff_id="termfix")
    model = mx.read_model(folder / MODELS[KLV], name="TermfixProbe")
    try:
        for point_id in (1, 10):
            item = model.Projection[point_id]
            assert item.termfix(), point_id
            n = int(item.policy_term())
            assert item.termfix_death_res(n) == item.sum_insured_pp(n - 1), point_id
            assert item.termfix_death_res(n + 1) == 0.0, point_id
            assert item.check_res_roll_fwd(), point_id
    finally:
        model.close()


def test_a_paid_up_termfix_policy_keeps_the_paid_up_sum_on_death(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, tariff_id="termfix", pup_m="121")
    model = mx.read_model(folder / MODELS[KLV], name="TermfixPaidUpProbe")
    try:
        item = model.Projection[1]
        assert item.termfix() and item.is_paid_up(10) and not item.is_paid_up(9)
        assert item.sum_insured_pp(10) < item.sum_assured()
        assert item.termfix_death_res(12) == item.sum_insured_pp(11) * item.disc_factor_fwd(12, 13, "res")
        assert item.check_res_roll_fwd()
    finally:
        model.close()


# Point 1 moved two years into its term, the valuation in policy year 2.
TWO_YEARS_IN = {"issue_year": "2025", "birth_year": "1988", "duration_m_init": "24"}


def test_a_paid_up_point_with_an_election_to_come_runs(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, prem_status="paid_up", pup_m="61", **TWO_YEARS_IN)
    model = mx.read_model(folder / MODELS[KLV], name="PaidUpAheadProbe")
    try:
        item = model.Projection[1]
        assert item.bfz_year() == 5 and item.is_prem_paid_up(24)
        assert not any(item.is_paid_up(k) for k in range(2, 5))
        assert item.is_paid_up(5) == (item.bfz_si_pp() >= item.param("bfz_min_sum"))
        assert len(item.result_cf()) > 0
    finally:
        model.close()


def test_a_reserve_carried_pause_after_an_election_runs(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, prem_status="paused", pup_m="13", pause_m_left="3",
               pause_effect="reserve", **TWO_YEARS_IN)
    model = mx.read_model(folder / MODELS[KLV], name="PauseAfterElectionProbe")
    try:
        item = model.Projection[1]
        assert item.bfz_year() == 1 and item.pause_deficit_pv(0, "surr") == 0.0
        assert len(item.result_cf()) > 0
    finally:
        model.close()


def test_every_shipped_point_carries_the_generation_of_its_issue_year(product_models):
    with open(PRODUCTS_DIR / KLV / "deckrv_table.csv", newline="") as table:
        generations = [int(row["generation"]) for row in csv.DictReader(table)]
    columns, rows = read_points(PRODUCTS_DIR / KLV)
    year, generation = columns.index("issue_year"), columns.index("tariff_generation")
    projection = product_models(KLV).Projection
    for point_id, row in rows.items():
        expected = max(g for g in generations if g <= int(row[year]))
        assert row[generation] == str(expected), point_id
        assert projection[point_id].check_rechnungszins_cap(), point_id


def test_a_sterbegeld_point_runs_through_its_year_of_certain_death(tmp_path):
    """Point 62 of the larger table cut down: a *Sterbegeld* of generation 1942, whose term to
    age 100 reaches the age at which the first-order rate is a certainty."""
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, tariff_id="sterbegeld", tariff_generation="1942", sex="F",
               issue_age="40", birth_year="1987")
    model = mx.read_model(folder / MODELS[KLV], name="SterbegeldProbe")
    try:
        item = model.Projection[1]
        certain = [k for k in range(item.k_start(), item.proj_len_y())
                   if item.tariff_q_year(k, "res") >= 1.0]
        assert certain
        for k in certain:
            assert item.res_pp_at(k, "AFT_INT") == item.res_pp(k + 1, "res")
        assert len(item.result_cf()) > 0
        assert item.check_res_roll_fwd()
    finally:
        model.close()


def test_an_election_after_the_ablauf_never_falls(tmp_path):
    """Point 1774 of the larger table cut down: a single premium of a six-year term whose
    agreed *Beitragsfreistellung* would fall in its twelfth policy year."""
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, prem_form="single", prem_term_m="12", policy_term_m="72",
               pup_m="144")
    model = mx.read_model(folder / MODELS[KLV], name="LateElectionProbe")
    try:
        item = model.Projection[1]
        assert item.pup_m() == 144 and item.bfz_year() == 0 and item.bfz_si_pp() == 0.0
        assert not any(item.is_paid_up(k) for k in range(item.proj_len_y()))
        assert len(item.result_cf()) > 0
        assert item.check_res_roll_fwd()
    finally:
        model.close()


def test_a_reinstatement_needs_the_paid_up_sum_it_is_struck_on(tmp_path):
    """Point 989 of the larger table cut down: paid-up by its state from issue, with a
    reinstatement month and no paid-up sum, is not reinstated; with a paid-up sum it is, and the
    reserve rolls forward over the reinstatement either way."""
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, prem_status="paid_up", reinstate_m="166")
    edit_point(folder, 3, prem_status="paid_up", reinstate_m="166", paid_up_si_init="20000.0")
    model = mx.read_model(folder / MODELS[KLV], name="ReinstateProbe")
    try:
        bare, held = model.Projection[1], model.Projection[3]
        assert bare.paid_up_si_init() == 0.0 and bare.reinstate_year() == -1
        assert held.paid_up_at_valuation() and held.reinstate_year() == 14
        for item in (bare, held):
            assert len(item.result_cf()) > 0
            assert item.check_res_roll_fwd()
    finally:
        model.close()


def test_a_point_paid_up_with_its_sum_releases_nothing_at_its_election(tmp_path):
    """Point 1181 of the larger table cut down: paid-up at the valuation date with a paid-up sum
    and an agreed election still to come."""
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, prem_status="paid_up", pup_m="61", paid_up_si_init="2000.0",
               **TWO_YEARS_IN)
    model = mx.read_model(folder / MODELS[KLV], name="PaidUpElectionProbe")
    try:
        item = model.Projection[1]
        assert item.paid_up_at_valuation() and item.bfz_year() == 5
        assert item.pu_share(item.bfz_year() - 1) == 1.0
        assert item.bfz_uplift_pp(item.bfz_year() - 1) == 0.0
        assert item.check_res_roll_fwd()
    finally:
        model.close()


def test_a_premium_pattern_needs_a_second_phase(tmp_path):
    """Point 468 of the larger table cut down: a rising premium over a premium term no longer
    than its half-premium phase is refused, not paid at half the level premium throughout."""
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, premium_pattern_id="steigend_a", prem_term_m="60")
    model = mx.read_model(folder / MODELS[KLV], name="PatternProbe")
    try:
        item = model.Projection[1]
        assert item.prem_term() == item.prem_pattern_years() == 5
        for k in (0, item.prem_term() - 1):
            with pytest.raises(Exception, match="longer than prem_pattern_years"):
                item.prem_pattern_factor(k)
    finally:
        model.close()


DYN_YEARS = range(0, 27)


def dyn_years_of(item):
    """The policy years with an increase of the dynamic of a point on the neutral columns of the
    dynamic but the rate and the form: every anniversary after the valuation date inside the
    premium term (2026-11-27), but none after which fewer than 60 months of premium payment
    remain (``dyn_end_m`` 0, never, the rule of 2026-11-27)."""
    return [item.k_start() < k < item.prem_term() and item.prem_term_m() - 12 * k >= 60
            for k in DYN_YEARS]


def test_a_premium_dynamic_raises_premium_and_sum_at_every_anniversary_after_the_valuation(tmp_path):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, dyn_rate="0.03")
    model = mx.read_model(folder / MODELS[KLV], name="DynPremiumProbe")
    try:
        item = model.Projection[1]
        n = int(item.prem_term())
        assert item.dyn_active() and item.k_start() == 0 and item.dyn_end_m() == 0
        years = dyn_years_of(item)
        assert [item.dyn_increase_year(k) for k in DYN_YEARS] == years
        assert any(years) and not all(years[:n])
        assert [item.dyn_rate_year(k) for k in DYN_YEARS] == [0.03 if y else 0.0 for y in years]
        level = item.prem_gross_level_pp()
        for k in range(n):
            raised = sum(years[:k + 1])
            assert item.prem_level_pp(k) == pytest.approx(level * 1.03 ** raised), k
            assert item.prem_pp(k) == pytest.approx(
                level * 1.03 ** raised * item.prem_freq_load_mth(12 * k)), k
        assert item.prem_pp(n) == 0.0
        # each increase buys a sum; the sum insured is the contractual sum plus all of them
        adds = [item.dyn_sum_add_pp(k) for k in range(n)]
        assert all((a > 0.0) is years[k] for k, a in enumerate(adds))
        assert all(a == 0.0 for k, a in enumerate(adds) if not years[k])
        for k in range(n):
            assert item.sum_insured_pp(k) == pytest.approx(item.sum_assured() + sum(adds[:k + 1])), k
        # the extra premium is the premium of the extra sum: the first increase buys about the sum
        # the premium of issue buys, in proportion to the premium and the shorter term
        ratio = item.sum_assured() / level
        assert adds[1] / item.dyn_prem_add_pp(1) == pytest.approx(ratio, rel=0.05)
        assert adds[1] / item.dyn_prem_add_pp(1) < ratio
        assert item.check_res_roll_fwd()
        assert len(item.result_cf()) > 0
    finally:
        model.close()


def test_the_premium_dynamic_acts_only_with_a_rate_and_the_form_premium(tmp_path, product_models):
    """With the rate 0 the dynamic changes nothing under either form. Under the form ``benefit``
    with a rate it acts since the rule of 2026-11-27: in the same years as under ``premium`` the
    sum insured rises by the rate against the year before, and the premium by the premium that
    buys the additional sum, the premium of issue itself unraised."""
    shipped = product_models(KLV).Projection
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, dyn_form="benefit", dyn_rate="0.03")
    edit_point(folder, 2, dyn_form="benefit")
    model = mx.read_model(folder / MODELS[KLV], name="DynNeutralProbe")
    try:
        for point_id in (2, 3):
            item, base = model.Projection[point_id], shipped[point_id]
            assert not item.dyn_active(), point_id
            for k in DYN_YEARS:
                assert item.dyn_increase_year(k) is False and item.dyn_rate_year(k) == 0.0, (point_id, k)
                assert item.dyn_prem_factor(k) == 1.0 and item.dyn_sum_pp(k) == 0.0, (point_id, k)
                assert item.prem_level_pp(k) == base.prem_level_pp(k), (point_id, k)
                assert item.sum_insured_pp(k) == base.sum_insured_pp(k), (point_id, k)
        # the form benefit with a rate raises the sum and buys the premium of each increase
        item, base = model.Projection[1], shipped[1]
        assert item.dyn_active() and item.dyn_form() == "benefit" and item.dyn_end_m() == 0
        years = dyn_years_of(item)
        assert any(years)
        assert [item.dyn_increase_year(k) for k in DYN_YEARS] == years
        n = int(item.prem_term())
        for k in range(n):
            raised = sum(years[:k + 1])
            assert item.dyn_prem_factor(k) == 1.0, k
            assert item.sum_insured_pp(k) == pytest.approx(base.sum_insured_pp(k) * 1.03 ** raised), k
            extra = [item.dyn_prem_add_pp(j) for j in range(k + 1)]
            assert all((p > 0.0) is years[j] for j, p in enumerate(extra)), k
            assert item.prem_level_pp(k) == pytest.approx(base.prem_level_pp(k) + sum(extra)), k
        assert item.check_res_roll_fwd()
        # the shipped points that carry a rate carry the form benefit, and the dynamic acts on them
        for point_id in (21, 24):
            assert shipped[point_id].dyn_rate() == 0.03 and shipped[point_id].dyn_form() == "benefit"
            assert shipped[point_id].dyn_active(), point_id
    finally:
        model.close()


def test_the_bewertungsreserven_key_grows_at_the_anniversaries_and_pays_with_the_ablauf(product_models):
    """Points 19 and 24 carry ``bwr_key_init``: the key starts at it at the Stichtag, grows at each later anniversary by the
    *Deckungskapital* and a half of 2 % of it is paid at the *Ablauf*; a point at 0 has a zero key and a zero participation."""
    projection = product_models(KLV).Projection
    for point_id in (19, 24):
        item = projection[point_id]
        last = item.proj_len() - 1
        assert item.bwr_key(0) == 150.0
        first = item.duration(0) + 1
        assert item.bwr_key(12 * first - item.duration_mth(0) - 1) == 150.0
        key_at_first = item.bwr_key(12 * first - item.duration_mth(0))
        assert key_at_first == pytest.approx(150.0 + max(0.0, item.res_pp(first, "res")))
        key = 150.0 + sum(max(0.0, item.res_pp(k, "res")) for k in range(first, item.duration(last) + 1))
        assert item.bwr_key(last) == pytest.approx(key)
        assert item.bwr_key(last) > key_at_first
        assert item.bwr_key_part_pp(last) == pytest.approx(0.5 * 0.02 * key)
        assert item.bwr_key_part_pp(last) > 0.0
        assert item.maturity_total_pp(last) > item.bwr_key_part_pp(last)
    neutral = projection[1]
    assert neutral.bwr_key(neutral.proj_len() - 1) == 0.0
    assert neutral.bwr_key_part_pp(neutral.proj_len() - 1) == 0.0


def test_the_core_reserve_follows_the_deckungskapital_through_a_withdrawal_and_a_premium_adjustment(
        product_models, tmp_path):
    """Point 21 carries a withdrawal (``wd_m`` 85) and a premium adjustment (``prem_adj_m`` 37). The core's reserve is
    the *Deckungskapital* in the first month of every policy year; the flows from the event on carry it, so the event
    itself leaves the reserve as a flow of ``res_survival_pp`` at the end of the month before it, and the reserve
    premium does not count it a second time. Without the withdrawal the reserve before it is the same, and in its month
    higher by the amount; on a point without an event the flow is zero."""
    item = product_models(KLV).Projection[21]
    for t in range(0, item.proj_len(), 12):
        assert item.res_tariff_pp(t) == pytest.approx(item.res_pp(item.duration(t), "res"), rel=1e-9, abs=1e-6), t
    t_w = item.event_t(item.wd_m())
    k = item.duration(t_w)
    assert item.res_survival_pp(t_w - 1) == item.wd_amount() == 2000.0
    assert item.res_prem_pp(t_w) == (1.0 - item.pu_share(k)) * item.prem_credit_pp(k) * item.wd_factor(k)
    t_p = item.event_t(item.premium_change_m())
    assert item.res_survival_pp(t_p - 1) == -item.prem_adj_jump_pp() != 0.0
    assert item.check_res_roll_fwd() and item.check_net_cf()
    shipped = [item.res_tariff_pp(t) for t in range(item.proj_len())]
    amount = item.wd_amount()

    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 21, wd_m="0", wd_amount="0.0")
    model = mx.read_model(folder / MODELS[KLV], name="NoWithdrawalProbe")
    try:
        bare = model.Projection[21]
        for t in range(bare.proj_len()):
            if t < t_w:
                assert bare.res_tariff_pp(t) == pytest.approx(shipped[t], abs=1e-6), t
            elif t == t_w:
                assert bare.res_tariff_pp(t) - shipped[t] == pytest.approx(amount, abs=1e-6)
    finally:
        model.close()

    plain = product_models(KLV).Projection[1]
    assert all(plain.res_survival_pp(t) == 0.0 for t in range(plain.proj_len() - 1))
