"""The *Deckungskapital* of Pflege on the first-order bases (``docs/core.md``, "The reserve of a
product with claim cohorts"; ``products/pflegerentenversicherung/technical-notes.md``, "The
reserve").

Pflege's reserve is the value of a coupled recursion of the product over its states, the
active lives, the *Karenz* ledger of each grade by its clock and the paying ledger of each
grade, the latter per life and per 1 of its escalation weight, on the first-order transitions
of the tariff's ledgers, at the interest of the purpose ``res``. The oracle computes the same
values a second time, directly from the first-order streams: it rolls the state of a month
forward on the first-order transitions, month by month to the end of the frame, as the
tariff's ledgers roll a new-business life, and sums each month's *Pflegerente* less the
reserve premium of the lives that pay, discounted to that month.

- *New business* (oracle a): the reserve of an active life at the conclusion of every
  new-business point is 0, up to the float order, and so are ``res_tariff`` and
  ``res_active`` there.
- *An active point and the point in grade 3* (oracle b): the reserve per active life at the
  start of every 37th month and the last of active points (a *Karenzzeit* with a *Wartezeit*,
  a *Leistungsdynamik*, a quarterly premium, an *Einmalbeitrag*, a point in force) is the
  direct value of a unit active life from that month; ``res_claim`` is the direct value of
  the best-estimate ledgers in care in that month, on those points and on point 12, in
  grade 3 at the valuation date; ``res_active`` is the reserve per active life times the
  active lives and ``res_tariff`` the sum of the two.
- *The Zinszusatzreserve* (oracle c): on every shipped point the interest of the reserve is
  not above the *Referenzzins*, and ``zzr`` is 0.0 in every month, without reading the
  window. On a scratch copy whose active point in force and whose point in grade 3 state a
  *Rechnungszins* of 3 %, the *Zinszusatzreserve* of an active life and of the lives in care
  in every 61st month and the last is the direct value at the *Referenzzins* for 180 months
  and at 3 % after them, less the direct value at 3 %, the same reserve premium on both
  sides; ``zzr`` is the first times the active lives plus the second, and above 0 in the
  first month.

The tests read a working copy of the core and the product; no file of the repository is
written.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy

PFLEGE = "pflegerentenversicherung"
# The points the fixture of the Zinszusatzreserve gives an interest above the Referenzzins, an
# active point in force and the point in grade 3 at the valuation date, and that interest.
FIXTURE_POINTS = (11, 12)
FIXTURE_RATE = "0.0300"


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return product_copy(tmp_path_factory.mktemp("pflege-reserve"), PFLEGE)


@pytest.fixture(scope="module")
def pflege(folder):
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeReserve")
    yield model
    model.close()


@pytest.fixture(scope="module")
def fixture_space(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("pflege-zzr"), PFLEGE)
    for point_id in FIXTURE_POINTS:
        edit_point(folder, point_id, rechnungszins=FIXTURE_RATE)
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeZzrFixture")
    yield model.Projection
    model.close()


def points_of(model):
    return list(model.Data.model_point_table().index)


def direct_value(item, t0, act, kar, pg, esc, ref=None, window=0):
    """The value at the start of month ``t0`` of the reserve's streams of a state, rolled
    forward month by month to the end of the frame on the first-order transitions: ``act``
    active lives, ``kar[g - 1][z - 1]`` lives in the *Karenz* ledger, ``pg[g - 1]`` lives in
    the paying ledger and ``esc[g - 1]`` their escalation weights. Each month the
    *Pflegerente* on the weights, less the reserve premium times the instalment units of the
    lives that pay (active, in the *Karenz* ledger, in a grade not waived) where the tariff's
    schedule lets a premium fall due; then the deaths, the entries into care, the moves of the
    *Karenz* clock, the graduations, the changes of grade and the reactivations. With ``ref``
    and ``window`` the first ``window`` months are discounted at ``ref`` and the months after
    them at the interest of the reserve."""
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    v_ref = v if ref is None else (1.0 + ref) ** (-1.0 / 12)
    n, k = len(pg), item.karenz_m()
    prem = item.res_prem_net_pp() * (1 if item.prem_form() == "single" else item.prem_cycle())
    rente = [item.rente_mth() * item.benefit_pct(g) for g in range(1, n + 1)]
    pays = [not item.waiver_flag(g) for g in range(1, n + 1)]
    share = [item.inc_share(g) for g in range(1, n + 1)]
    f = (1.0 + item.annuity_esc_rate()) ** (1.0 / 12.0)
    kar, pg, esc = [list(row) for row in kar], list(pg), list(esc)
    total, disc = 0.0, 1.0
    for t in range(t0, item.proj_len()):
        flows = sum(r * e for r, e in zip(rente, esc))
        if item.prem_due_tariff(t):
            paying = act + sum(sum(row) for row in kar)
            paying += sum(p for p, flag in zip(pg, pays) if flag)
            flows -= prem * paying
        total += disc * flows
        disc *= v_ref if t - t0 < window else v
        pa = item.tar_p_act(t)
        p = [item.tar_p_pg(item.age(t), g) for g in range(1, n + 1)]

        def into(values, g):
            """The lives of ``values`` by grade that the month's moves lead into grade g."""
            out = values[g - 1] * p[g - 1][0]
            if g > 1:
                out += values[g - 2] * p[g - 2][2]
            if g < n:
                out += values[g] * p[g][3]
            return out

        entry = [act * pa[2] * s for s in share]
        if k:
            grad = [into([row[k - 1] for row in kar], g) for g in range(1, n + 1)]
            new_kar = [[entry[g - 1]] + [into([row[z - 1] for row in kar], g)
                                         for z in range(1, k)] for g in range(1, n + 1)]
        else:
            grad, new_kar = entry, kar
        back = (pg[0] + sum(kar[0])) * p[0][3]
        act = act * pa[0] + back
        pg, esc = ([into(pg, g) + grad[g - 1] for g in range(1, n + 1)],
                   [f * into(esc, g) + grad[g - 1] for g in range(1, n + 1)])
        kar = new_kar
    return total


def unit_active(item):
    n, k = len(item.pols_ledger(item.t_start())[1]), item.karenz_m()
    return 1.0, [[0.0] * k for _ in range(n)], [0.0] * n, [0.0] * n


def in_care(item, t):
    _act, pg, esc, kar, _entry, _grad = item.pols_ledger(t)
    return 0.0, kar, pg, esc


def months_read(item, stride=37):
    months = list(range(item.t_start(), item.proj_len()))
    return sorted(set(months[::stride]) | {months[-1]})


def new_points():
    """The shipped points of new business, ``duration_m_init`` 0."""
    with (PRODUCTS_DIR / PFLEGE / "model_point_table.csv").open(encoding="ascii") as file:
        return [int(row["point_id"]) for row in csv.DictReader(file)
                if int(row["duration_m_init"]) == 0]


@pytest.mark.parametrize("point_id", new_points())
def test_the_reserve_of_new_business_is_zero_at_conclusion(pflege, point_id):
    item = pflege.Projection[point_id]
    assert item.is_new_business()
    assert item.res_prem_net_pp() == item.prem_net_level_pp("res")
    scale = item.tariff_benefit_pv("res")
    assert item.res_tariff_pp(0) == pytest.approx(0.0, abs=1e-12 * scale)
    assert item.res_claim(0) == 0.0
    assert item.res_active(0) == pytest.approx(0.0, abs=1e-12 * scale)
    assert item.res_tariff(0) == item.res_active(0)


# Active points: a Karenzzeit with a Wartezeit, a Leistungsdynamik, a quarterly premium, an
# Einmalbeitrag, a point in force.
ACTIVE_POINTS = (7, 8, 3, 6, 11)


@pytest.mark.parametrize("point_id", ACTIVE_POINTS)
def test_the_reserve_of_an_active_life_is_the_value_of_its_streams(pflege, point_id):
    item = pflege.Projection[point_id]
    assert item.claim_status() == "none"
    for t in months_read(item):
        expected = direct_value(item, t, *unit_active(item))
        assert item.res_tariff_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-6), t
        pp = item.res_tariff_pp(t)
        assert item.res_active(t) == (0.0 if pp == 0.0 else pp * item.pols_act(t)), t
        claim = item.res_claim(t)
        active = item.res_active(t)
        assert item.res_tariff(t) == (active if claim == 0.0 else active + claim), t
    assert item.res_tariff_pp(item.t_start() - 1) == 0.0
    assert item.res_tariff_pp(item.proj_len()) == 0.0
    assert item.res_tariff(item.proj_len()) == 0.0


# The point in grade 3 at the valuation date, and active points whose lives fall into care,
# with a Karenzzeit and with a Leistungsdynamik among them.
CLAIM_POINTS = (12, 7, 8, 11)


@pytest.mark.parametrize("point_id", CLAIM_POINTS)
def test_the_reserve_of_the_lives_in_care_is_the_value_of_their_streams(pflege, point_id):
    item = pflege.Projection[point_id]
    in_claim = 0
    for t in months_read(item):
        expected = direct_value(item, t, *in_care(item, t))
        assert item.res_claim(t) == pytest.approx(expected, rel=1e-9, abs=1e-6), t
        assert item.res_tariff(t) == pytest.approx(item.res_active(t) + item.res_claim(t),
                                                   rel=1e-12, abs=1e-9), t
        in_claim += item.pols_care(t) > 0.0
    assert in_claim > 0
    assert item.res_claim(item.t_start() - 1) == 0.0
    assert item.res_claim(item.proj_len()) == 0.0


def test_the_point_in_grade_3_has_the_reserve_of_its_lives_in_care(pflege):
    item = pflege.Projection[12]
    assert item.claim_status() == "pg3"
    t = item.t_start()
    assert item.pols_act(t) == 0.0 and item.res_active(t) == 0.0
    assert item.res_claim(t) > 0.0 and item.res_tariff(t) == item.res_claim(t)


def test_no_zzr_on_the_shipped_points_whose_interest_is_not_above_the_referenzzins(pflege):
    for point_id in points_of(pflege):
        item = pflege.Projection[point_id]
        assert item.zzr_int_rate() == item.int_rate("res") <= item.zzr_ref_rate()
        for t in range(item.t_start(), item.proj_len()):
            assert item.zzr_pp(t) == 0.0 and item.zzr_claim(t) == 0.0, (point_id, t)
            value = item.zzr(t)
            assert value == 0.0 and type(value) is float, (point_id, t)


def _raise_none():
    raise AssertionError("read")


def test_no_zzr_reads_the_window_where_the_interest_is_not_above_the_referenzzins(folder):
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeZzrUnread")
    try:
        space = model.Projection
        space.zzr_window_mth.formula = _raise_none
        for point_id in (1, 12):
            item = space[point_id]
            assert all(item.zzr(t) == 0.0
                       for t in range(item.t_start(), item.proj_len())), point_id
    finally:
        model.close()


@pytest.mark.parametrize("point_id", FIXTURE_POINTS)
def test_the_zzr_at_an_interest_above_the_referenzzins_is_the_difference_of_the_values(
        fixture_space, point_id):
    item = fixture_space[point_id]
    rate, ref = item.int_rate("res"), item.zzr_ref_rate()
    assert rate == 0.03 and item.zzr_int_rate() == ref < rate
    window = item.zzr_window_mth()
    for t in months_read(item, 61):
        zzr = {}
        for name, state in (("active", unit_active(item)), ("claim", in_care(item, t))):
            at_ref = direct_value(item, t, *state, ref=ref, window=window)
            at_rate = direct_value(item, t, *state)
            zzr[name] = at_ref - at_rate
        assert item.zzr_pp(t) == pytest.approx(zzr["active"], rel=1e-9, abs=1e-6), t
        assert item.zzr_claim(t) == pytest.approx(zzr["claim"], rel=1e-9, abs=1e-6), t
        active = item.zzr_pp(t) * item.pols_act(t)
        assert item.zzr(t) == pytest.approx(active + item.zzr_claim(t), rel=1e-12, abs=1e-9), t
    assert item.zzr(item.t_start()) > 0.0
