"""The payout phase in the core (``docs/core.md``, "The payout phase"): *Rentenbeginn* as a
date, the call phase up to it, the state in payment at the valuation date and the questions
of a month.

- *The read cells* of the columns of the annuity phase (``ret_month``, ``ret_shift_m``,
  ``ret_age_earliest``, ``ret_age_latest``, ``call_from_m``, ``annuity_sur_pp_init``,
  ``annuity_duration_m_init``, ``guarantee_m_left_init``, ``annuity_paid_cum_pp_init``,
  ``capital_conv_pp_init``, ``annuity_term_m``, ``annuity_freq``, ``annuity_timing``) give
  the columns of their names on every shipped point of every product; Sofort's
  ``annuity_duration_m_init`` derives the months in payment from the duration where the
  column states 0.
- *Rentenbeginn as a date:* ``ret_start_mth()`` is the hook ``payout_start_mth()`` moved by
  ``ret_shift_m`` where the point has one, -1 where it has none, and in RV, Basis and FRV a
  call in the call phase where it lies before that start (the first policy anniversary of the
  phase after the valuation date, not before ``call_min_age`` of ``param_tariff_type.csv``);
  on the points the tables had it is the hook. A start before ``ret_age_earliest`` or after ``ret_age_latest`` raises
  with the name of the column, in a scratch copy of RV.
- *Without a state in payment, a shift or an agreed call phase* every cell is the constant of
  today: on the points the tables had, the points not in payment have no rest of a
  guarantee, no *Zeitrente* ends, the call phase of a point that states none never begins and
  the phase turns ``annuity`` at the hook.
- *The questions of a month* follow the columns: RV's point 22 in a scratch copy with the
  values of ``helpers.RV_PAYOUT_POINTS`` (RV reads the columns of the payout, which its
  schema points therefore take from the points they descend from), quarterly in arrears, a
  *Zeitrente* of 240 months with a guarantee of 120, *Rentenbeginn* moved twelve months
  earlier; Basis' point 22 in a scratch copy with the values of
  ``helpers.BASIS_PAYOUT_POINTS``, in payment at the valuation date with 24 months paid and
  36 of the guarantee left; RV's point 20 of the copy, in the call phase at the valuation date,
  and Basis' point 21, whose call phase begins in policy month 241, each turning ``annuity``
  at *Rentenbeginn*.
- *The extension and the call:* RV's point 21 of the copy agrees an extension of the
  deferment by 60 months from policy month 229, which moves *Rentenbeginn*
  (``deferment_extension_m``), and a call phase from policy month 241, whose call at the
  first policy anniversary of the phase starts the annuity before that start; a copy whose hook
  ``payout_call_mth`` names a month of the call phase starts the annuity there, one outside
  the phase or behind the agreed start leaves it, and a start that is no policy anniversary
  raises in RV, whose annual accounts strike the capital at one.

- *The annuity and its streams without a hook:* the hooks of the amounts are 0.0, so no
  instalment falls on any shipped point but RV's, which pays its annuity through the form;
  the share annuitised is 1, but in FRV and Riester, which read their columns of the capital
  choice; the escalation steps at each anniversary
  of *Rentenbeginn*, from the valuation date on a point in payment; the neutral count in
  payment is the count in force in the months in payment. The streams with hooks set stand
  in ``tests/test_payout_form.py``.

The tests read shipped points and change a scratch copy only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import (BASIS_PAYOUT_POINTS, MODELS, OLD_POINTS, PRODUCTS_DIR, RV_PAYOUT_POINTS,
                     edit_point, product_copy, read_points, set_points)
from test_event_form import add_cells, projection_file

RV = "klassische_rentenversicherung"
BASIS = "basisrente"

# read cell -> the type the cell gives the column as
READ_CELLS = {
    "ret_month": int, "ret_shift_m": int, "ret_age_earliest": int, "ret_age_latest": int,
    "call_from_m": int, "annuity_sur_pp_init": float, "annuity_duration_m_init": int,
    "guarantee_m_left_init": int, "annuity_paid_cum_pp_init": float,
    "capital_conv_pp_init": float, "annuity_term_m": int, "annuity_freq": str,
    "annuity_timing": str,
}
PAYOUT_STATES = ("annuity", "guarantee_runoff")
# The read cells a product overrides with a value derived where its column is neutral.
DERIVED_READ_CELLS = {("sofortrente", "annuity_duration_m_init"),
                      ("basisrente", "annuity_duration_m_init")}
SOFORT = "sofortrente"


def months(item) -> range:
    return range(item.t_start(), item.proj_len())


def tariff_item(product: str, name: str) -> str | None:
    """The value of the item ``name`` of the product's ``param_tariff_type.csv``, read
    straight off the file; None where the file has no such item."""
    with open(PRODUCTS_DIR / product / "param_tariff_type.csv", newline="",
              encoding="utf-8") as f:
        values = {row["item"]: row["value"] for row in csv.DictReader(f)}
    return values.get(name)


def extended_start(item, start: int) -> int:
    """The agreed start ``start``, in completed policy months, lengthened by an agreed
    extension of the deferment, from the columns: ``extend_term_m`` months where the
    extension of ``extend_m`` acts (after the valuation date) and holds from a month before
    that start, ``extend_m - 1 < start`` (the rules of RV, Basis, FRV and Riester on the
    core's ``deferment_extension_m``)."""
    fields = item.model_point()
    months_, m = int(fields["extend_term_m"]), int(fields["extend_m"])
    if months_ > 0 and m > int(fields["duration_m_init"]) and m - 1 < start:
        return start + months_
    return start


def called_start(product: str, item, start: int) -> int:
    """*Rentenbeginn* after a call in the call phase, from the columns and the item
    ``call_min_age`` of the product's ``param_tariff_type.csv`` (the rule of RV, Basis and
    FRV, their ``payout_call_mth``): in the call phase stated at the valuation date
    (``claim_status`` ``call_phase``) or agreed from ``call_from_m`` (after the valuation
    date), the first policy anniversary in the phase after the valuation date, not before
    the age ``call_min_age`` nor, where it is stated, ``ret_age_earliest``, takes the place
    of ``start``, the agreed and moved start, where it lies before it. ``start`` where the
    product has no such item or the point no call phase."""
    min_age = tariff_item(product, "call_min_age")
    if min_age is None:
        return start
    fields = item.model_point()
    duration, call_from = int(fields["duration_m_init"]), int(fields["call_from_m"])
    if fields["claim_status"] == "call_phase":
        first = duration + 1
    elif call_from > duration:
        first = max(call_from - 1, duration + 1)
    else:
        return start
    issue_age = int(fields["issue_age"])
    call = max(12 * ((first + 11) // 12), 12 * (int(min_age) - issue_age))
    if int(fields["ret_age_earliest"]) > 0:
        call = max(call, 12 * (int(fields["ret_age_earliest"]) - issue_age))
    return call if call < start else start


CALL_HOOK = '''

def payout_call_mth():
    """The month of a call a test sets on some points.

    Override reason: the test sets the hook, tests/test_core_payout.py
    """
    return {calls}.get(point_id, -1)
'''


def rv_payout_copy(base, name, calls=None):
    """A scratch copy of RV whose points carry the values of ``helpers.RV_PAYOUT_POINTS``,
    with the hook of a call where ``calls`` names months, read as a modelx model."""
    folder = product_copy(base, RV, name=name)
    set_points(folder, RV_PAYOUT_POINTS)
    if calls is not None:
        add_cells(projection_file(folder, RV), CALL_HOOK.format(calls=calls))
    return mx.read_model(folder / MODELS[RV], name=name)


@pytest.fixture(scope="module")
def rv_payout(tmp_path_factory):
    model = rv_payout_copy(tmp_path_factory.mktemp("rv-payout"), "RvPayoutPoints")
    yield model
    model.close()


@pytest.fixture(scope="module")
def basis_payout(tmp_path_factory):
    """A scratch copy of Basis whose points carry the values of ``helpers.BASIS_PAYOUT_POINTS``
    (Basis reads the columns of the payout, which its schema points therefore take from the
    points they descend from)."""
    folder = product_copy(tmp_path_factory.mktemp("basis-payout"), BASIS, name="BasisPayout")
    set_points(folder, BASIS_PAYOUT_POINTS)
    model = mx.read_model(folder / MODELS[BASIS], name="BasisPayoutPoints")
    yield model
    model.close()


def model_of(product, product_models, rv_payout):
    return rv_payout if product == RV else product_models(product)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cells_of_the_payout_phase_give_their_columns(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        for cell, kind in READ_CELLS.items():
            stated = kind(fields[columns.index(cell)])
            if (product, cell) in DERIVED_READ_CELLS and stated == 0:
                # Sofort and Basis derive the months in payment from the duration where the
                # column states none (docs/core.md, "The Sofortrente on the payout of the
                # core", "The Basisrente on the payout of the core")
                stated = max(0, item.duration_m_init() - item.ret_start_mth())
            assert item.cells[cell]() == stated, (product, point_id, cell)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_rentenbeginn_is_the_hook_moved_by_the_shift(product, product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        hook = item.payout_start_mth()
        assert item.has_ret_start() == (hook >= 0)
        # A call in the call phase (RV, Basis and FRV) takes the place of the agreed and
        # moved start where it lies before it.
        expected = called_start(product, item, hook + item.ret_shift_m()) if hook >= 0 else -1
        assert item.ret_start_mth() == expected, (product, point_id)
        if point_id <= OLD_POINTS[product]:
            assert item.ret_start_mth() == hook


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_a_state_in_payment_the_cells_are_the_constants_of_today(product,
                                                                        product_models):
    projection = product_models(product).Projection
    for point_id in range(1, OLD_POINTS[product] + 1):
        item = projection[point_id]
        assert item.is_payout_init() == (item.claim_status() in PAYOUT_STATES)
        assert item.annuity_end_mth() == -1
        assert item.call_from_m() == 0
        assert item.has_annuity_start() == (item.is_payout_init() or item.has_ret_start())
        if not item.is_payout_init():
            assert item.guarantee_m_left() == 0 and item.annuity_start_mth_init() == -1
            assert item.annuity_start_mth() == item.payout_start_mth()
        if not item.has_annuity_start():
            for t in (item.t_start(), item.proj_len() - 1):
                assert not item.is_in_payout(t) and not item.is_annuity_pay_month(t)
                assert not item.is_guarantee_running(t) and item.annuity_months(t) == -1


def test_the_questions_of_a_month_follow_a_point_ahead_of_its_annuity(rv_payout):
    """RV's point 22: quarterly in arrears, a Zeitrente, a guarantee, a start moved earlier."""
    item = rv_payout.Projection[22]
    assert item.claim_status() == "none" and item.ret_shift_m() < 0
    start = item.payout_start_mth() + item.ret_shift_m()
    assert item.annuity_start_mth() == start
    assert item.annuity_cycle() == 3 and item.annuity_timing() == "arrears"
    end = start + item.annuity_term_m()
    guarantee_end = start + item.guarantee_period_m()
    assert item.annuity_end_mth() == end and item.guarantee_end_mth() == guarantee_end
    assert start < guarantee_end < end < item.proj_len()
    for t in months(item):
        m = item.duration_mth(t)
        assert item.claim_status_mth(t) == ("annuity" if m >= start else "none")
        assert item.annuity_months(t) == (m - start if m >= start else -1)
        assert item.is_in_payout(t) == (start <= m < end), t
        assert item.is_annuity_pay_month(t) == (start <= m < end and (m - start) % 3 == 2), t
        assert item.is_guarantee_running(t) == (start <= m < guarantee_end), t


def test_the_questions_of_a_month_follow_a_point_in_payment(basis_payout):
    """Basis' point 22 of the copy: in payment at the valuation date, its guarantee left as
    stated."""
    item = basis_payout.Projection[22]
    assert item.is_payout_init() and item.guarantee_m_left_init() >= 0
    start = item.duration_m_init() - item.annuity_duration_m_init()
    assert item.annuity_start_mth_init() == start == item.annuity_start_mth()
    assert item.guarantee_m_left() == item.guarantee_m_left_init()
    guarantee_end = item.duration_m_init() + item.guarantee_m_left_init()
    end = start + item.annuity_term_m()
    assert item.guarantee_end_mth() == guarantee_end and item.annuity_end_mth() == end
    for t in months(item):
        m = item.duration_mth(t)
        assert item.claim_status_mth(t) == "annuity"
        assert item.is_in_payout(t) == (m < end), t
        assert item.is_annuity_pay_month(t) == (m < end and (m - start) % 3 == 2), t
        assert item.is_guarantee_running(t) == (m < guarantee_end), t


def test_the_derived_rest_of_the_guarantee_is_the_period_less_the_months_paid(product_models):
    """Sofort's point 10, in payment, with the neutral -1 in ``guarantee_m_left_init``."""
    item = product_models("sofortrente").Projection[10]
    assert item.is_payout_init() and item.guarantee_m_left_init() == -1
    assert item.guarantee_m_left() == max(
        0, item.guarantee_period_m() - item.annuity_duration_m_init())


@pytest.mark.parametrize(("product", "point_id"), [(RV, 20), (BASIS, 21)])
def test_a_call_phase_runs_up_to_rentenbeginn_and_turns_annuity(product, point_id,
                                                                product_models, rv_payout):
    """RV's point 20 is in the call phase at the valuation date; Basis' point 21 agrees it
    from policy month 241, ``call_from_m``."""
    item = model_of(product, product_models, rv_payout).Projection[point_id]
    start = item.ret_start_mth()
    stated = item.claim_status() == "call_phase"
    call = item.duration_m_init() if stated else item.call_from_m() - 1
    assert item.t_start() <= item.duration_mth(item.t_start()) <= call < start
    seen = set()
    for t in months(item):
        m = item.duration_mth(t)
        expected = "annuity" if m >= start else "call_phase" if m >= call else "none"
        assert item.claim_status_mth(t) == expected, t
        seen.add(expected)
    assert seen == ({"call_phase", "annuity"} if stated else {"none", "call_phase", "annuity"})


def test_a_start_outside_its_bounds_raises_with_the_name_of_the_column(tmp_path):
    """RV's point 22 moved past its latest age, and point 1 before its earliest."""
    folder = product_copy(tmp_path, RV)
    edit_point(folder, 22, ret_age_latest="65")
    edit_point(folder, 1, ret_age_earliest="68")
    model = mx.read_model(folder / MODELS[RV], name="PayoutBoundsProbe")
    try:
        projection = model.Projection
        with pytest.raises(Exception, match="ret_age_latest 65"):
            projection[22].ret_start_mth()
        with pytest.raises(Exception, match="ret_age_earliest 68"):
            projection[1].ret_start_mth()
        assert projection[2].ret_start_mth() == projection[2].payout_start_mth()
    finally:
        model.close()


# --------------------------------------------------------------------------- the annuity and its streams

SHARE_COLUMN = {"riester_rente": lambda item: 1.0 - item.teilkapital_share()}


@pytest.mark.parametrize("product", sorted(set(MODELS) - {RV, SOFORT, BASIS, "riester_rente",
                                                          "fondsgebundene_rentenversicherung",
                                                          "indexpolice"}))
def test_without_a_hook_the_payout_pays_nothing(product, product_models):
    """The neutral hooks of the amounts are 0.0: no instalment and no stream of the core in
    any month of any shipped point, and the share annuitised is 1 but where a product with a
    capital choice reads its own column. RV, Sofort, Basis, Riester, FRV and the Indexpolice
    pay their annuity through the form (``tests/test_rv_payout.py``,
    ``tests/test_sofort_payout.py``, ``tests/test_basis_payout.py``,
    ``tests/test_riester_payout.py``, ``tests/test_frv_payout.py``,
    ``tests/test_index_payout.py``)."""
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        assert item.payout_guar_pp() == 0.0 == item.payout_sur_pp()
        assert item.payout_guar_pp_changes() == () == item.payout_sur_pp_changes()
        share = SHARE_COLUMN.get(product, lambda item: 1.0)(item)
        assert item.annuitised_share() == share, (product, point_id)
        for t in (item.t_start(), item.proj_len() - 1):
            assert item.payout_guar_inst_pp(t) == 0.0 == item.payout_sur_inst_pp(t)


def test_the_escalation_steps_at_each_anniversary_of_rentenbeginn(rv_payout, basis_payout):
    """RV's point 22 ahead of its annuity, Basis' point 22 of the copy in payment, each at 1 %
    a year."""
    ahead = rv_payout.Projection[22]
    paying = basis_payout.Projection[22]
    for item, ref in ((ahead, 0), (paying, paying.annuity_duration_m_init())):
        rate = item.annuity_esc_rate()
        assert rate > 0.0
        start = item.annuity_start_mth()
        for t in months(item):
            d = item.duration_mth(t) - start
            steps = max(0, d // 12 - ref // 12) if d >= 0 else 0
            assert item.annuity_esc_steps(t) == steps, t
            assert item.annuity_esc_factor(t) == (1.0 + rate) ** steps


@pytest.mark.parametrize(("product", "point_id"), [("sofortrente", 10)])
def test_the_neutral_count_in_payment_is_the_count_in_force_in_the_months_in_payment(
        product, point_id, product_models):
    item = product_models(product).Projection[point_id]
    seen = set()
    for t in months(item):
        paying = item.is_in_payout(t) and item.claim_status_mth(t) == "annuity"
        assert item.pols_payout(t) == (item.pols_if(t) if paying else 0.0), t
        runoff = item.is_in_payout(t) and item.guarantee_runs_on(t)
        assert item.pols_guar_runoff(t) == (item.pols_payout_died(t) if runoff else 0.0), t
        seen.add(paying)
    assert True in seen


def test_an_agreed_extension_moves_rentenbeginn_and_the_call_phase_runs_up_to_it(rv_payout):
    """RV's point 21: the deferment of 264 months lengthened by 60 from policy month 229 on,
    the call phase from policy month 241. The extension moves the agreed start, the hook, to
    324; RV's call in the call phase (``payout_call_mth``) starts the annuity at the first
    policy anniversary of the phase, not before ``call_min_age``, where that lies before it."""
    item = rv_payout.Projection[21]
    assert (item.deferment_period_m(), item.extend_m(), item.extend_term_m()) == (264, 229, 60)
    assert item.deferment_extension_m(264) == 60
    assert item.deferment_extension_m(228) == 0
    assert item.payout_start_mth() == 324 == extended_start(item, 264)
    start = called_start(RV, item, 324)
    assert item.call_from_m() - 1 <= start < 324 and start % 12 == 0
    assert item.ret_start_mth() == start == item.annuity_start_mth()
    assert item.aufschub_y() == start // 12
    for t in months(item):
        expected = "annuity" if t >= start else "call_phase" if t >= 240 else "none"
        assert item.claim_status_mth(t) == expected, t
        assert item.in_deferment(t) == (t < start), t
    shipped = rv_payout.Projection[7]
    assert shipped.deferment_extension_m(264) == 0 and shipped.payout_start_mth() == 264


def test_a_call_in_the_call_phase_starts_the_annuity(tmp_path):
    """A hook of the call on RV's point 21 in its call phase and on point 20 in the phase from
    the valuation date start the annuity there; on points 1 and 3, without a phase, and on
    point 7, behind its start, the start stays."""
    calls = {21: 288, 20: 288, 1: 180, 7: 276, 3: 301}
    copy = rv_payout_copy(tmp_path, "RvCall", calls=calls)
    try:
        projection = copy.Projection
        assert projection[21].ret_start_mth() == 288 == projection[21].annuity_start_mth()
        assert projection[21].aufschub_y() == 24
        assert projection[21].claim_status_mth(287) == "call_phase"
        assert projection[21].claim_status_mth(288) == "annuity"
        item = projection[20]
        assert item.claim_status() == "call_phase" and item.duration_m_init() <= 288
        assert item.ret_start_mth() == 288
        assert projection[1].ret_start_mth() == projection[1].payout_start_mth() == 204
        assert projection[7].ret_start_mth() == 264
        assert projection[3].ret_start_mth() == projection[3].payout_start_mth() == 324
    finally:
        copy.close()


def test_a_start_off_the_anniversary_raises_in_rv(tmp_path):
    copy = rv_payout_copy(tmp_path, "RvCallOff", calls={21: 290})
    try:
        item = copy.Projection[21]
        assert item.ret_start_mth() == 290
        with pytest.raises(Exception, match="policy month 290 is no policy anniversary"):
            item.aufschub_y()
    finally:
        copy.close()
