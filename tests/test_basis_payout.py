"""The Basisrente on the payout of the core (``docs/core.md``, "The Basisrente on the payout of
the core").

- *The phase:* on every shipped point *Rentenbeginn* is the core's ``ret_start_mth``, the
  policy months ``12 (ret_age - issue_age)``, or on a point in payment the start the core
  derives from the months in payment; the phase ``claim_status_mth`` turns ``annuity`` there,
  the premium, the *Zuzahlung* and the *Beitragsfreistellung* fall in the deferment alone,
  ``bf_rate`` only while the contract is *beitragspflichtig*.
- *The annuity at Rentenbeginn* (oracle 3): on every shipped point ahead of its annuity the
  guaranteed instalment of the first month in payment is computed a second time from the
  account, the *Deckungskapital* at the start of the conversion year grossed up by the
  *Schlussüberschussanteil* per policy converting, and the factor, the greater of the
  column ``rf_guar_pp`` and the insurer's table at the age at *Rentenbeginn*, read off
  ``rentenfaktor_table.csv``, times the option reduction of ``option_table.csv``, per
  10 000 of capital.
- *The decomposition:* in every month the annuity paid is the guaranteed instalment and the
  *Überschussrente* of the core times the count in payment; the guaranteed instalment is
  level, the *Überschussrente* nil in the first payout year and the rise by the bonus rate
  after it; ``volldynamisch`` in a scratch copy raises the whole annuity by ``sur_ann_growth`` a
  year with no extra annuity at *Rentenbeginn*; ``konstant`` raises in a scratch copy.
- *The factor and the present value:* Basis' applied *Rentenfaktor* is the core's
  ``rf_applied`` by ``rf_form`` times its option reduction, the guaranteed factor the column
  ``rf_guar_pp``, the current factor ``rf_curr`` the insurer's table; the diagnostic
  ``annuity_pv_first`` is the core's ``annuity_pv_of`` at *Rentenbeginn* at the *Rechnungszins*
  of the point's generation. Its first-order rate reads the unisex blend where the item
  ``mort_tariff_unisex`` of the point's generation is 1, the value of
  ``param_tariff_type.csv`` unless a row of ``param_keyed.csv`` names the generation, with the
  male share ``unisex_mix_male`` of ``param_tariff_type.csv``, and the insured's own sex where
  it is 0.
- *Rentner 8* (oracle 2): a scratch copy gives point 8 a *Rentengarantiezeit* of 120 months
  and continuations at the valuation date; the window is computed a second time from the
  values of the point, the months in payment ``duration_m_init - 12 (ret_age - issue_age)``
  and the period, so it ends that many months after *Rentenbeginn*, not 120 months after the
  valuation date; the continuations open at ``pols_gtd_init`` and grow by the deaths times
  ``elig_surv_prob``. A second point of the copy states ``guarantee_m_left_init``, which the
  window then follows.
- *The survivor's annuity:* a scratch copy gives point 12 a second life (alive, the neutral
  ``life2_alive_init``); from the end
  of its guarantee the survivor's payments are the share of the instalments times the deaths
  in payment of the months before times the probability that the second life lives, part of
  ``claims_survivor``; every shipped point pays none.

The values of the fixtures are settings of this test; the tests read shipped points and
change a scratch copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, OLD_POINTS, PRODUCTS_DIR, edit_point, product_copy, read_layer

BASIS = "basisrente"
# Rentner 8 with a guarantee of 120 months and continuations at the valuation date; point 22,
# the schema point of the same contract, with the rest of its guarantee stated.
GUARANTEE = {8: {"guarantee_period_m": "120", "pols_gtd_init": "0.05"},
             22: {"guarantee_period_m": "120", "guarantee_m_left_init": "30"}}
# point 12, a survivor's share of 0.6 and a guarantee of 240 months, with a second life alive
SURVIVOR = (12, {"lives": "2", "issue_age2": "52", "birth_year2": "1975", "sex2": "M"})


def tariff_type_value(item: str) -> str:
    """The value of ``item`` in Basis' ``param_tariff_type.csv``, as text."""
    rows = read_layer(PRODUCTS_DIR / BASIS / "param_tariff_type.csv")
    return rows.loc[rows["item"] == item, "value"].item()


def unisex_of_generation(tariff_id: str, generation: str) -> int:
    """``mort_tariff_unisex`` of a tariff and generation off the files: the row of
    ``param_keyed.csv`` that names the generation, for the tariff or for every tariff (``-``),
    else the value of ``param_tariff_type.csv``."""
    keyed = read_layer(PRODUCTS_DIR / BASIS / "param_keyed.csv")
    rows = keyed[(keyed["item"] == "mort_tariff_unisex")
                 & (keyed["tariff_generation"] == generation)
                 & keyed["tariff_id"].isin([tariff_id, "-"])]
    if len(rows):
        return int(rows["value"].iloc[0])
    return int(tariff_type_value("mort_tariff_unisex"))


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


def table(name: str, key: tuple[str, ...], value: str) -> dict:
    with (PRODUCTS_DIR / BASIS / name).open(encoding="utf-8", newline="") as handle:
        return {tuple(row[k] for k in key): float(row[value]) for row in csv.DictReader(handle)}


AHEAD = [p for p in range(1, OLD_POINTS[BASIS] + 1) if p != 8]


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[BASIS] + 1))
def test_the_phase_turns_annuity_at_the_core_s_rentenbeginn(point_id, product_models):
    item = product_models(BASIS).Projection[point_id]
    if item.is_payout_init():
        start = item.duration_m_init() - (item.duration_m_init() - 12 * (item.ret_age()
                                                                         - item.issue_age()))
        assert item.annuity_start_mth() == start == 12 * (item.ret_age() - item.issue_age())
    else:
        assert item.annuity_start_mth() == item.ret_start_mth() == 12 * (item.ret_age()
                                                                         - item.issue_age())
    t_conv = item.annuity_start_mth() - item.clock_offset_mth()
    assert item.t_conv() == t_conv
    for t in months(item):
        ahead = t < t_conv
        assert item.in_deferment(t) == ahead, t
        assert (item.claim_status_mth(t) == "annuity") == (not ahead), t
        if not ahead:
            assert not item.prem_due(t) and item.bf_rate(t) == 0.0, t
        elif not item.is_prem_paying(t):
            assert item.bf_rate(t) == 0.0, t
    for k in range(item.proj_len_y()):
        if 12 * k >= t_conv:
            assert item.zuz_pp(k) == 0.0 and item.prem_pp(k) == 0.0, k


@pytest.mark.parametrize("point_id", AHEAD)
def test_the_annuity_at_rentenbeginn_is_account_times_factor(point_id, product_models):
    item = product_models(BASIS).Projection[point_id]
    mp = item.model_point()
    k, t = item.k_conv(), item.t_conv()
    assert 0 <= k < item.proj_len_y() and t == 12 * k
    curr = table("rentenfaktor_table.csv", ("rf_scenario_id", "age"), "rf_curr")[
        (mp["rf_scenario_id"], str(item.issue_age() + item.annuity_start_mth() // 12))]
    option = table("option_table.csv", ("option_id", "option_key"), "factor")
    factor = (max(float(mp["rf_guar_pp"]), curr)
              * option[("guarantee_period", str(int(mp["guarantee_period_m"]) // 12))]
              * option[("survivor", "%.2f" % float(mp["survivor_share"]))])
    fund = item.av(k) * (1.0 + item.param("terminal_bonus_rate"))
    expected = fund / item.pols_if(t) * factor / 10000.0
    assert item.payout_guar_inst_pp(t) == pytest.approx(expected, rel=1e-12, abs=0.0)
    assert item.claims(t, "ANNUITY") == pytest.approx(expected * item.pols_if(t), rel=1e-12)
    assert item.payout_guar_inst_pp(t - 1) == 0.0 == item.claims(t - 1, "ANNUITY")


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[BASIS] + 1))
def test_the_annuity_is_the_guaranteed_part_and_the_surplus(point_id, product_models):
    item = product_models(BASIS).Projection[point_id]
    assert item.surplus_use_payout() == "teildynamisch"
    start = max(0, item.t_conv())
    guar = item.payout_guar_pp()
    seen = set()
    for t in months(item):
        paid = item.claims(t, "ANNUITY")
        assert paid == item.claims_annuity(t) + item.claims_annuity_bonus(t), t
        assert item.claims_survivor(t) == 0.0, t
        if t < start:
            assert paid == 0.0 and item.pols_payout(t) == 0.0, t
            continue
        assert item.pols_payout(t) == item.pols_if(t), t
        assert item.payout_guar_inst_pp(t) == guar, t
        sur = item.payout_sur_inst_pp(t)
        assert sur == pytest.approx(item.ann_mth_pp(t) - guar, rel=1e-12, abs=1e-12), t
        if item.t_conv() >= 0 and t < start + 12:
            assert sur == 0.0, t
        seen.add(sur > 0.0)
        assert paid == pytest.approx(item.ann_mth_pp(t) * item.pols_if(t), rel=1e-12,
                                     abs=1e-12), t
    assert True in seen


def test_a_use_of_the_surplus_not_built_raises(tmp_path):
    folder = product_copy(tmp_path, BASIS)
    edit_point(folder, 1, surplus_use_payout="konstant")
    model = mx.read_model(folder / MODELS[BASIS], name="BasisSurplusUseProbe")
    try:
        item = model.Projection[1]
        assert item.payout_sur_pp_mth(item.t_conv() - 1) == 0.0
        with pytest.raises(Exception, match="surplus_use_payout konstant is not built"):
            item.payout_sur_pp_mth(item.t_conv())
    finally:
        model.close()


def test_volldynamisch_raises_the_whole_annuity_by_the_item_a_year(tmp_path):
    folder = product_copy(tmp_path, BASIS)
    edit_point(folder, 1, surplus_use_payout="volldynamisch")
    model = mx.read_model(folder / MODELS[BASIS], name="BasisVolldynamischProbe")
    try:
        item = model.Projection[1]
        growth = float(tariff_type_value("sur_ann_growth"))
        assert growth == 0.015
        start = item.k_conv()
        assert 0 <= start < item.proj_len_y() - 1
        assert item.ann_guar_pp() == item.ann_conv_pp() > 0.0
        assert item.payout_sur_pp_mth(item.t_conv() - 1) == 0.0
        for t in range(12 * start, 12 * start + 12):
            assert item.claims_annuity_bonus(t) == 0.0, t
        for k in range(start, item.proj_len_y()):
            j = k - start
            assert item.ann_pp(k) == pytest.approx(item.ann_guar_pp() * 1.015 ** j,
                                                   rel=1e-12), k
            assert item.ann_sur_pp(k) == pytest.approx(item.ann_pp(k) - item.ann_guar_pp(),
                                                       abs=1e-9), k
        assert item.ann_sur_pp(start + 1) > 0.0
        checks = [n for n in dir(item) if n.startswith("check_") and not n.endswith("_resid")
                  and not item.cells[n].parameters]
        assert "check_annuity_roll_fwd" in checks and "check_conversion" in checks
        for name in checks:
            assert getattr(item, name)() is True, name
        assert item.payout_sur_pp_mth(item.t_conv() + 12) == pytest.approx(
            item.ann_sur_pp(start + 1) / item.param("ann_freq"), rel=1e-12)
    finally:
        model.close()


def test_teildynamisch_is_the_same_with_and_without_the_form(product_models):
    item = product_models(BASIS).Projection[1]
    start = item.k_conv()
    assert item.surplus_use_payout() == "teildynamisch"
    assert item.ann_guar_pp() == item.ann_conv_pp() == item.ann_pp(start)
    for k in range(start + 1, item.proj_len_y()):
        assert item.ann_pp(k) == item.ann_pp(k - 1) * (1.0 + item.ann_bonus_rate(k - 1)), k
        assert item.ann_sur_pp(k) == item.ann_pp(k) - item.ann_guar_pp(), k


@pytest.mark.parametrize("point_id", range(1, OLD_POINTS[BASIS] + 1))
def test_the_factor_and_the_present_value_are_the_core_s(point_id, product_models):
    item = product_models(BASIS).Projection[point_id]
    assert item.rf_form() == "guar_max"
    # the first-order rate reads the unisex blend or the own sex by the point's generation
    mp = item.model_point()
    unisex = unisex_of_generation(str(mp["tariff_id"]), str(mp["tariff_generation"]))
    assert item.mort_tariff_unisex() == unisex
    if unisex:
        assert item.unisex_mix_male() == float(tariff_type_value("unisex_mix_male"))
    assert item.annuity_pv_first() == item.annuity_pv_of(
        item.annuity_start_mth(), item.annuity_cycle(), item.annuity_timing(),
        item.guarantee_period_m(), item.annuity_term_m(), item.annuity_esc_rate(),
        item.generation_rechnungszins(), item.annuity_mort_access_basis("M", "annuity"),
        item.annuity_mort_access_basis("F", "annuity"))
    assert item.annuity_pv_first() > 0.0
    if item.is_payout_init():
        return
    assert item.rf_guar() == float(item.model_point()["rf_guar_pp"])
    assert item.rf_curr() == item.rentenfaktor_curr() > 0.0
    assert item.rentenfaktor_applied() == (max(item.rf_guar(), item.rf_curr())
                                           * item.rf_option_factor())


@pytest.fixture(scope="module")
def guarantee(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("basis-guarantee"), BASIS)
    for point_id, changes in GUARANTEE.items():
        edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[BASIS], name="BasisGuaranteeProbe")
    yield model
    model.close()


@pytest.mark.parametrize("point_id", sorted(GUARANTEE))
def test_the_guarantee_of_a_rentner_runs_from_rentenbeginn(point_id, guarantee):
    item = guarantee.Projection[point_id]
    changes = GUARANTEE[point_id]
    mp = item.model_point()
    assert item.is_payout_init()
    # the values of the point: the months in payment from ret_age, the period, the rest
    paid = int(mp["duration_m_init"]) - 12 * (int(mp["ret_age"]) - int(mp["issue_age"]))
    left = int(changes.get("guarantee_m_left_init", -1))
    if left < 0:
        left = max(0, int(changes["guarantee_period_m"]) - paid)
    assert 0 < left < int(changes["guarantee_period_m"])
    assert item.guarantee_m_left() == left and item.gtd_end_t() == left - 1
    seed = float(changes.get("pols_gtd_init", 0.0))
    expected, elig = seed, item.param("elig_surv_prob")
    for t in months(item):
        if t < left:
            assert item.pols_gtd(t) == pytest.approx(expected, rel=1e-12, abs=1e-15), t
            assert item.claims(t, "SURVIVOR") == pytest.approx(
                item.ann_mth_pp(t) * expected, rel=1e-12, abs=1e-15), t
        else:
            assert item.pols_gtd(t) == 0.0 == item.claims(t, "SURVIVOR"), t
        expected += item.pols_death(t) * elig
    assert item.pols_gtd(0) == seed
    assert item.check_annuity_roll_fwd() and item.check_no_capital() and item.check_net_cf()


@pytest.fixture(scope="module")
def survivor(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("basis-survivor"), BASIS)
    point_id, changes = SURVIVOR
    edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[BASIS], name="BasisSurvivorProbe")
    yield model
    model.close()


def test_the_survivor_s_annuity_in_payment_is_the_core_s(survivor):
    point_id, changes = SURVIVOR
    item = survivor.Projection[point_id]
    share = float(item.model_point()["survivor_share"])
    assert item.has_survivor() and share > 0.0
    start, end = item.t_conv(), item.gtd_end_t() + 1
    assert 0 < start < end
    died, paid = 0.0, []
    for t in months(item):
        stream = item.claims_survivor(t)
        if t < end:
            assert stream == 0.0, t
        else:
            inst = share * (item.payout_guar_pp_mth(t) + item.payout_sur_pp_mth(t))
            expected = inst * died * item.prob_alive2(t)
            assert stream == pytest.approx(expected, rel=1e-9, abs=1e-12), t
        assert item.claims(t, "SURVIVOR") == pytest.approx(
            item.ann_mth_pp(t) * item.pols_gtd(t) + stream, rel=1e-12, abs=1e-15), t
        if stream > 0.0:
            paid.append(t)
        if t >= start:
            died += item.pols_if(t) * item.mort_rate_mth(t)
    assert paid[0] == end and paid[-1] > end + 12
    assert item.check_no_capital() and item.check_net_cf()


def test_the_guaranteed_factor_follows_a_moved_rentenbeginn(tmp_path):
    """Points 1 and 2 of a scratch copy with ``ret_shift_m`` -12 and 12: the factor of the
    column is restated for the start that is, ``rf_guar() x annuity_pv(start) = column x
    annuity_pv(agreed)``, lower for the earlier start and higher for the later; a point
    without a shift reads exactly the column."""
    folder = product_copy(tmp_path, BASIS, name="BasisRfMoved")
    edit_point(folder, 1, ret_shift_m="-12")
    edit_point(folder, 2, ret_shift_m="12")
    model = mx.read_model(folder / MODELS[BASIS], name="BasisRfMoved")
    try:
        projection = model.Projection
        for point, sign in ((1, -1), (2, 1)):
            item = projection[point]
            stated = float(item.model_point()["rf_guar_pp"])
            agreed, actual = item.payout_start_mth(), item.ret_start_mth()
            assert actual == agreed + 12 * sign
            assert item.rf_guar() * item.annuity_pv(actual, "annuity") == pytest.approx(
                stated * item.annuity_pv(agreed, "annuity"), rel=1e-12)
            assert (item.rf_guar() < stated) if sign < 0 else (item.rf_guar() > stated)
            assert item.rf_guar_pp() == item.rf_guar() is not None
        for point in (3, 4):
            item = projection[point]
            assert item.ret_start_mth() == item.payout_start_mth()
            assert item.rf_guar() == float(item.model_point()["rf_guar_pp"])
    finally:
        model.close()
