"""The *Deckungskapital* of BU on the first-order bases (``docs/core.md``, "The reserve of a
product with claim cohorts"; ``products/berufsunfaehigkeit/technical-notes.md``, "The
reserve").

BU's reserve is the value of a recursion of the product over its three ledgers, the active
lives, the claim cohorts by duration and the § 174 run-off, on the first-order rates of the
pricing run, at the interest of the purpose ``res``. The oracle computes the same values a
second time, directly from the first-order streams: it rolls the state of a month forward on
the first-order rates, month by month to the end of the cover, as the pricing run's shadow
ledgers roll a new-business life, and sums each month's *BU-Rente*, *Wiedereingliederungshilfe*
and reserve premium discounted to that month.

- *An active point:* the reserve per active life at the start of every 37th month and the last
  of a shipped point in force or new, with a *Karenzzeit*, a *Leistungsendalter* before the
  *Endalter*, the *Beitragsdynamik* and a stated premium among them, is the direct value of a
  unit active life from that month; ``res_tariff`` is it times the active lives plus the
  reserve of the lives in claim, ``res_claim``, 0.0 outside the frame.
- *A point in claim and the lives in claim of an active point:* ``res_claim`` at the start of
  every 37th month and the last is the direct value of the claim cohorts and the run-off of
  the best-estimate ledgers in that month, each cohort with its lives and the *BU-Rente* it
  carries, on the shipped point in claim at the valuation date and on active points whose
  lives fall into claim; ``res_tariff`` is the reserve of the active lives plus ``res_claim``.
- *The Zinszusatzreserve:* on every shipped point the interest of the reserve is not above the
  *Referenzzins*, and ``zzr`` is 0.0 in every month, without reading the window. On a scratch
  copy whose point in claim and whose active point in force state a *Rechnungszins* of 3 %,
  the *Zinszusatzreserve* of an active life and of the lives in claim in every 61st month and
  the last is the direct value at the *Referenzzins* for 180 months and at 3 % after them, less
  the direct value at 3 %, the same reserve premium on both sides; ``zzr`` is the first times
  the active lives plus the second, and above 0 in the first month.
- *The reserve premium* is the net premium of the equivalence: the value of the benefits and
  of 1 of the annual premium of an active life at inception are the present values of the
  pricing run, ``pv_rente_first() + pv_wiedereingl_first()`` and ``pv_prem_unit_first()``,
  on shipped points of every kind, whose interest of the purpose ``res`` is that of ``prem``.
- *New business:* the reserve of an active life at the conclusion of every new-business point
  is 0, up to the float order.

The tests read shipped points and a scratch copy of the product; no file of the repository is
written.
"""
from __future__ import annotations

import modelx as mx
import numpy as np
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy

BU = "berufsunfaehigkeit"


@pytest.fixture(scope="module")
def bu(product_models):
    return product_models(BU)


def points_of(model):
    return list(model.Data.model_point_table().index)


def direct_value(item, s0, active, pols, val, run_pols, run_val, ref=None, window=0):
    """The value at the start of month ``s0`` of the first-order clock of the reserve's
    streams of a state, rolled forward month by month to the end of the cover: ``active``
    lives, the claim cohorts ``pols`` and the *BU-Rente* they carry, ``val``, by duration
    (element ``z - 1``), and the run-off slots ``run_pols`` and ``run_val``. Each month the
    *BU-Rente* to the cohorts past the *Karenzzeit* and to the run-off, the
    *Wiedereingliederungshilfe* on the completed run-off, less the reserve premium of the
    active lives and the cohorts inside the *Karenzzeit*; then the deaths, the inceptions, the
    reactivations into the run-off and the returns to the active lives, as the shadow ledgers
    of the pricing run take them. With ``ref`` and ``window`` the first ``window`` months are
    discounted at ``ref`` and the months after them at the interest of the reserve."""
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    v_ref = v if ref is None else (1.0 + ref) ** (-1.0 / 12)
    prem = item.res_prem_net_pp()
    karenz, paid_end = item.karenz_m(), item.paid_dur_end()
    benefit_end, reint = item.benefit_end_mth(), item.wiedereingliederung_m()
    g = 1.0 + item.annuity_esc_rate()
    pols, val = np.array(pols, dtype=float), np.array(val, dtype=float)
    run_pols, run_val = list(run_pols), list(run_val)
    total, disc = 0.0, 1.0
    for s in range(s0, item.first_len()):
        n = len(pols)
        year =np.minimum(np.arange(n) // 12, len(item.recov_rates()) - 1)
        qd = np.array(item.mort_rate_dis_first_mth_year(item.age_first(s)))[year]
        r = np.array(item.recov_rate_first_mth_year())[year]
        qa, inc = item.mort_rate_first_mth(s), item.inc_rate_first_mth(s)
        unit = item.dyn_factor_first(s) * item.prem_pattern(item.policy_year_first(s)) / 12.0
        flows = -prem * unit * (active + pols[:karenz].sum())
        if s < benefit_end:
            flows += val[karenz:paid_end].sum() + sum(run_val)
        flows += reint * run_val[-1] * (1.0 - qa)
        total += disc * flows
        disc *= v_ref if s - s0 < window else v
        keep = (1.0 - qd) * (1.0 - r)
        step = np.where(np.arange(1, n + 1) % 12 == 0, g, 1.0)
        onset = active * (1.0 - qa) * inc
        new_pols, new_val = np.zeros(n + 1), np.zeros(n + 1)
        new_pols[1:], new_val[1:] = pols * keep, val * keep * step
        new_pols[0], new_val[0] = onset, onset * item.rente_inception_pp_first(s)
        if item.benefit_term_max_m():
            new_val[paid_end:] = 0.0
        back = run_pols[-1] * (1.0 - qa)
        run_pols = [(pols * (1.0 - qd) * r).sum()] + [x * (1.0 - qa) for x in run_pols[:-1]]
        run_val = [(val * (1.0 - qd) * r).sum()] + [x * (1.0 - qa) for x in run_val[:-1]]
        active = active * (1.0 - qa) * (1.0 - inc) + back
        pols, val = new_pols, new_val
    return total


def months_read(item, stride=37):
    months = list(range(0, item.proj_len()))
    return sorted(set(months[::stride]) | {months[-1]})


def check_neutral_hooks(item):
    """The one-off payments of the core's hooks are 0.0, as on every shipped point."""
    for s in range(0, item.first_len(), 13):
        for event in ("inception", "benefit_end", "reactivation"):
            assert item.res_lump_pp(s, event) == 0.0, (s, event)


ACTIVE_POINTS = (1, 4, 5, 6, 9, 13)
# The points the tests of the premium read: every kind of shipped point, each test within its
# time.
SOME_POINTS = (1, 4, 5, 6, 7, 8, 9, 10, 13, 14)


@pytest.mark.parametrize("point_id", ACTIVE_POINTS)
def test_the_reserve_of_an_active_life_is_the_value_of_its_streams(bu, point_id):
    item = bu.Projection[point_id]
    assert item.claim_status() == "none"
    check_neutral_hooks(item)
    slots = item.param("runoff_months")
    for t in months_read(item):
        s = item.duration_m_init() + t
        expected = direct_value(item, s, 1.0, [], [], [0.0] * slots, [0.0] * slots)
        assert item.res_tariff_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-6), t
        active = item.res_tariff_pp(t) * item.pols_actv(t)
        claim = item.res_claim(t)
        assert item.res_tariff(t) == (active if claim == 0.0 else active + claim), t
    assert item.res_tariff_pp(-1) == 0.0 and item.res_tariff_pp(item.proj_len()) == 0.0
    assert item.res_tariff(item.proj_len()) == 0.0


def test_the_reserve_premium_is_the_net_premium_of_the_equivalence(bu):
    checked = 0
    for point_id in SOME_POINTS:
        item = bu.Projection[point_id]
        if item.int_rate("res") != item.int_rate("prem"):
            continue
        plain = item.res_sweep(item.int_rate("res"), 0)
        assert plain[0][0] == pytest.approx(
            item.pv_rente_first() + item.pv_wiedereingl_first(), rel=1e-12), point_id
        assert plain[5][0] == pytest.approx(item.pv_prem_unit_first(), rel=1e-12), point_id
        assert item.res_prem_net_pp() == plain[0][0] / plain[5][0]
        checked += 1
    assert checked == len(SOME_POINTS)


def test_the_reserve_of_new_business_is_zero_at_conclusion(bu):
    new = 0
    for point_id in points_of(bu):
        item = bu.Projection[point_id]
        if not item.is_new_business():
            continue
        assert item.res_tariff_pp(0) == pytest.approx(
            0.0, abs=1e-12 * item.res_sweep(item.int_rate("res"), 0)[0][0]), point_id
        new += 1
    assert new > 0


CLAIM_POINTS = (7, 1, 5, 9)


@pytest.mark.parametrize("point_id", CLAIM_POINTS)
def test_the_reserve_of_the_lives_in_claim_is_the_value_of_their_streams(bu, point_id):
    item = bu.Projection[point_id]
    assert item.seed_karenz_m_left() == 0 and item.seed_ack_m_left() == 0
    check_neutral_hooks(item)
    in_claim = 0
    for t in months_read(item):
        s = item.duration_m_init() + t
        pols, val = item.dis_cohorts(t)
        run_pols, run_val = item.runoff_cohorts(t)
        expected = direct_value(item, s, 0.0, pols, val, run_pols, run_val)
        assert item.res_claim(t) == pytest.approx(expected, rel=1e-9, abs=1e-6), t
        active = item.res_tariff_pp(t) * item.pols_actv(t)
        assert item.res_tariff(t) == pytest.approx(active + item.res_claim(t),
                                                   rel=1e-12, abs=1e-9), t
        in_claim += item.pols_dis(t) > 0.0
    assert in_claim > 0
    assert item.res_claim(-1) == 0.0 and item.res_claim(item.proj_len()) == 0.0


def test_no_zzr_on_the_shipped_points_whose_interest_is_not_above_the_referenzzins(bu):
    for point_id in points_of(bu):
        item = bu.Projection[point_id]
        assert item.zzr_int_rate() == item.int_rate("res") <= item.zzr_ref_rate()
        for t in range(0, item.proj_len()):
            assert item.zzr_pp(t) == 0.0 and item.zzr_claim(t) == 0.0, (point_id, t)
            value = item.zzr(t)
            assert value == 0.0 and type(value) is float, (point_id, t)


def _raise_none():
    raise AssertionError("read")


def test_no_zzr_reads_the_window_where_the_interest_is_not_above_the_referenzzins():
    model = mx.read_model(PRODUCTS_DIR / BU / MODELS[BU], name="BuZzrUnread")
    try:
        space = model.Projection
        space.zzr_window_mth.formula = _raise_none
        for point_id in (1, 7):
            item = space[point_id]
            assert all(item.zzr(t) == 0.0 for t in range(0, item.proj_len())), point_id
    finally:
        model.close()


# The point the fixture gives an interest above the Referenzzins (a point in claim at the
# valuation date, in force), the fixture's interest and the months the test sums from.
FIXTURE_POINTS = (7, 6)
FIXTURE_RATE = "0.0300"


@pytest.fixture(scope="module")
def fixture_space(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-zzr"), BU)
    for point_id in FIXTURE_POINTS:
        edit_point(folder, point_id, rechnungszins=FIXTURE_RATE)
    model = mx.read_model(folder / MODELS[BU], name="BuZzrFixture")
    yield model.Projection
    model.close()


@pytest.mark.parametrize("point_id", FIXTURE_POINTS)
def test_the_zzr_at_an_interest_above_the_referenzzins_is_the_difference_of_the_values(
        fixture_space, point_id):
    item = fixture_space[point_id]
    rate, ref = item.int_rate("res"), item.zzr_ref_rate()
    assert rate == 0.03 and item.zzr_int_rate() == ref < rate
    window = item.zzr_window_mth()
    slots = item.param("runoff_months")
    for t in months_read(item, 61):
        s = item.duration_m_init() + t
        pols, val = item.dis_cohorts(t)
        run_pols, run_val = item.runoff_cohorts(t)
        states = {"active": (1.0, [], [], [0.0] * slots, [0.0] * slots),
                  "claim": (0.0, pols, val, run_pols, run_val)}
        zzr = {}
        for name, state in states.items():
            at_ref = direct_value(item, s, *state, ref=ref, window=window)
            at_rate = direct_value(item, s, *state)
            zzr[name] = at_ref - at_rate
        assert item.zzr_pp(t) == pytest.approx(zzr["active"], rel=1e-9, abs=1e-6), t
        assert item.zzr_claim(t) == pytest.approx(zzr["claim"], rel=1e-9, abs=1e-6), t
        active = item.zzr_pp(t) * item.pols_actv(t)
        assert item.zzr(t) == pytest.approx(active + item.zzr_claim(t), rel=1e-12, abs=1e-9), t
    assert item.zzr(0) > 0.0
