"""The status and the phases of a contract (``docs/core.md``, "The status and the phases").

- The read cells ``prem_status()`` and ``claim_status()`` give the columns of their names
  on every shipped point of every product, also in BU and Pflege, whose ``claim_status``
  checks the column against the states they compute.
- The premium state of a month, ``prem_status_mth(t)``: on every shipped point of every
  product the questions of a month answer by the state of the month, one of them at most,
  and a premium flows where the state is ``paying`` or the premium is single. In a scratch
  copy of RLV a deferral and a pause run out after the months the point states and the
  contract pays again, arrears runs out after the two months of RLV's item
  ``arrears_m_to_paid_up`` into the paid-up state, a waiver and a paid-up state hold over the frame, and an
  agreed paid-up month, set in the hook ``pup_start_mth()``, turns a paying contract
  paid-up from that month on, after a deferral too; the neutral hook is -1, none. Before
  the valuation month a point in force is ``paying``, as concluded, but where the agreed
  paid-up month lies before it.
- The phase of a month, ``claim_status_mth(t)``: on every shipped point of every product
  it is the state of the valuation date, but ``none``, which turns ``call_phase`` where the
  agreed call phase of ``call_from_m`` is in effect, and ``none`` and ``call_phase``, which
  turn ``annuity`` at *Rentenbeginn*, ``ret_start_mth()``, the hook ``payout_start_mth()``
  (the attained age ``ret_age`` in the core and the deferment period in RV and Sofort)
  moved by ``ret_shift_m``, or in RV, Basis and FRV the call in the call phase where it
  lies before; on a point without a shift that hook, or the call, is, in Basis, Riester, RV
  and Sofort, the month their own formulas start the annuity in (``t_conv()``,
  ``12 x aufschub_y()``, ``defer_mths()``), and on the points the tables had the classes
  without a *Rentenbeginn* have none, -1 (KLV overrides the hook with -1).
- The cells that decide the premium and the paid-up state ask the core. KLV: ``is_paid_up(k)``
  is the paid-up state in the first month of policy year k and the minimum benefit, the
  agreed election ``bfz_year()`` as before on every shipped point, and ``prem_pp(k)`` falls
  where the premium flows; a scratch point in a deferral of a year pays no premium in its
  first policy year and pays it in the second.
  RV: ``paid_up(k)`` is the paid-up state in the first month of policy year k, from the
  start of the policy year of the election ``pup_year()`` as before up to an agreed
  reinstatement (``reinstate_m``), from whose month on the contract pays again, and
  ``prem_pp(k)`` is the schedule where the premium flows, the single premium of a
  ``complete`` point too.
  FRV: ``prem_charged_inst_pp(t)`` falls where the premium flows, from the agreed month
  ``event_t(pup_m())`` on no more, and the single premium of a ``complete`` point falls;
  FRV overrides ``prem_flows`` so that the state ``waiver`` lets the premium flow, the
  disability rider paying it (``tests/test_rider_flows.py``).
  Riester: the contributions of a projection year flow where ``prem_flows(12 k)`` says
  so, before the start of the projection year of the election ``bfs_year()`` as before;
  Riester overrides ``prem_flows`` so that in the state ``waiver`` the contribution flows,
  the insurer paying it (``tests/test_rider_flows.py``).
  Basis: ``prem_status()`` is ``paid_up`` where the class column ``paidup_at_init`` says
  so, the column elsewhere; the paying and the paid-up cohort open by the paid-up state of
  the valuation month, and the year's premium and *Zuzahlung* fall where the premium flows.
  Index, RLV and Sofort: ``prem_due(t)`` asks ``prem_flows(t)``, which holds in every
  month of every shipped point, the single premium of a ``complete`` point too; a scratch
  point of RLV in a deferral of a year pays its first annual premium no more and its
  second as shipped.
  BU and Pflege: ``prem_due(t)`` asks ``prem_flows(t)``, which they override so that the
  state ``waiver`` of a point in claim lets the premium of the lives that are not waived
  flow, the count ``pols_prem`` taking out the waived as before; it holds in every month
  of every shipped point, and a scratch point of BU paid-up at the valuation date pays
  no premium.
- The cells of a claim's past and the origin of the waiver: ``karenz_m_left_init()`` and
  ``claim_pending_m_init()`` give the columns of their names on every shipped point of
  every product; ``waiver_from_claim()`` holds where the point states ``waiver`` with a
  ``claim_status`` other than ``none`` (the points of BU and Pflege in claim) and nowhere
  else. A scratch point of BU and of Pflege in the state ``waiver`` with ``claim_status``
  = ``none``, a waiver of the whole contract, pays no premium, where the points in claim
  let the premium of the lives not in claim flow.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, OLD_POINTS, PRODUCTS_DIR, edit_point, product_copy, read_points
from test_core_payout import called_start

RLV = "risikolebensversicherung"
KLV = "kapitallebensversicherung"
RV = "klassische_rentenversicherung"
FRV = "fondsgebundene_rentenversicherung"
RIESTER = "riester_rente"
BASIS = "basisrente"
INDEX = "indexpolice"
SOFORT = "sofortrente"
BU = "berufsunfaehigkeit"
PFLEGE = "pflegerentenversicherung"
# The questions of a month and the state each asks for.
QUESTIONS = {"is_prem_paying": "paying", "is_prem_paid_up": "paid_up",
             "is_prem_deferred": "deferred", "is_prem_paused": "paused",
             "is_prem_arrears": "arrears", "is_prem_waived": "waiver",
             "is_prem_dormant": "dormant"}


# The states in which a premium flows where a product overrides ``prem_flows``.
FLOWING = {"berufsunfaehigkeit": ("paying", "waiver"),
           "fondsgebundene_rentenversicherung": ("paying", "waiver"),
           "pflegerentenversicherung": ("paying", "waiver"),
           "riester_rente": ("paying", "waiver")}


def frame_months(item) -> list[int]:
    """The first two years and the last month of a point's frame."""
    start, end = item.t_start(), item.proj_len()
    return sorted(set(range(start, min(end, start + 24))) | {end - 1})


def answers(item, t) -> dict[str, bool]:
    return {question: item.cells[question](t) for question in QUESTIONS}


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cells_give_the_status_columns(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        assert item.prem_status() == fields[columns.index("prem_status")], (product, point_id)
        assert item.claim_status() == fields[columns.index("claim_status")], (product, point_id)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_questions_of_a_month_answer_by_its_state(product, product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        for t in frame_months(item):
            state = item.prem_status_mth(t)
            assert answers(item, t) == {q: state == s for q, s in QUESTIONS.items()}, (
                product, point_id, t)
            assert item.prem_flows(t) == (item.prem_form() == "single"
                                          or state in FLOWING.get(product, ("paying",)))


def test_the_neutral_hook_holds_no_election(product_models):
    for product in sorted(MODELS):
        assert product_models(product).Projection[1].pup_start_mth() == -1, product


# point -> (changed columns, the state of the first months, the month it changes, the
# state after)
STATES = {
    1: ({"prem_status": "deferred", "deferral_m_left": "5"}, "deferred", 5, "paying"),
    2: ({"prem_status": "paused", "pause_m_left": "3"}, "paused", 3, "paying"),
    3: ({"prem_status": "arrears", "arrears_pp_init": "100.0"}, "arrears", 2, "paid_up"),
    4: ({"prem_status": "waiver"}, "waiver", None, None),
    5: ({"prem_status": "paid_up"}, "paid_up", None, None),
}


@pytest.fixture(scope="module")
def states_copy(tmp_path_factory):
    """A scratch copy of RLV whose new-business points 1 to 5 state the states of
    ``STATES``, read as a modelx model."""
    folder = product_copy(tmp_path_factory.mktemp("states"), RLV)
    for point_id, (changes, *_rest) in STATES.items():
        edit_point(folder, point_id, **changes)
    model = mx.read_model(folder / MODELS[RLV], name="StatesProbe")
    yield model
    model.close()


@pytest.mark.parametrize("point_id", sorted(STATES))
def test_a_state_runs_out_or_holds_over_the_frame(states_copy, point_id):
    _changes, first, change, after = STATES[point_id]
    item = states_copy.Projection[point_id]
    assert item.duration_m_init() == 0 == item.t_start()
    for t in range(0, 36):
        state = first if change is None or t < change else after
        assert item.prem_status_mth(t) == state, t
        assert answers(item, t) == {q: state == s for q, s in QUESTIONS.items()}, t
        assert item.prem_flows(t) == (state == "paying"), t


# RLV's in-force point (144 elapsed months): state -> its changed columns.
IN_FORCE, ELAPSED = 8, 144
PAST = {"paid_up": {}, "deferred": {"deferral_m_left": "5"}, "waiver": {}}


@pytest.mark.parametrize("state", sorted(PAST))
def test_before_the_valuation_month_the_contract_is_as_concluded(tmp_path, state):
    folder = product_copy(tmp_path, RLV)
    edit_point(folder, IN_FORCE, prem_status=state, **PAST[state])
    model = mx.read_model(folder / MODELS[RLV], name="PastProbe")
    try:
        item = model.Projection[IN_FORCE]
        assert item.duration_m_init() == ELAPSED == item.t_start()
        assert item.prem_status_mth(0) == item.prem_status_mth(ELAPSED - 1) == "paying"
        assert item.prem_status_mth(ELAPSED) == state
        model.Projection.cells["pup_start_mth"].formula = lambda: 120
        item = model.Projection[IN_FORCE]
        assert item.prem_status_mth(119) == "paying"
        assert item.prem_status_mth(120) == item.prem_status_mth(ELAPSED - 1) == "paid_up"
    finally:
        model.close()


def test_an_agreed_paid_up_month_turns_the_contract_paid_up(states_copy):
    projection = states_copy.Projection
    projection.cells["pup_start_mth"].formula = lambda: 24
    try:
        paying, deferred = projection[6], projection[1]
        assert paying.prem_status() == "paying"
        assert [paying.prem_status_mth(t) for t in (0, 23, 24, 25)] == [
            "paying", "paying", "paid_up", "paid_up"]
        assert [deferred.prem_status_mth(t) for t in (4, 5, 23, 24)] == [
            "deferred", "paying", "paying", "paid_up"]
        assert paying.is_prem_paid_up(24) and not paying.prem_flows(24)
        assert paying.prem_flows(23)
        arrears = projection[3]
        assert arrears.prem_status_mth(1) == "arrears"
        assert arrears.prem_status_mth(24) == "paid_up"
    finally:
        projection.cells["pup_start_mth"].formula = lambda: -1


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_phase_of_a_month_is_the_state_but_none_turns_annuity(product, product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        state = item.claim_status()
        for t in frame_months(item):
            phase = item.claim_status_mth(t)
            expected = state
            if state == "none" and item.event_in_effect(item.call_from_m(), t):
                expected = "call_phase"
            if (expected in ("none", "call_phase") and item.has_ret_start()
                    and item.ret_start_mth() <= item.duration_mth(t)):
                expected = "annuity"
            assert phase == expected, (product, point_id, t)


# The month a product's own formulas start the annuity in, on its clock.
ANNUITY_START = {"basisrente": lambda item: item.t_conv(),
                 "riester_rente": lambda item: item.t_conv(),
                 "klassische_rentenversicherung": lambda item: 12 * item.aufschub_y(),
                 "sofortrente": lambda item: item.defer_mths()}


@pytest.mark.parametrize("product", sorted(ANNUITY_START))
def test_the_payout_phase_starts_where_the_formulas_start_the_annuity(product, product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        if item.claim_status() != "none":
            continue
        start = ANNUITY_START[product](item)
        # A call agreed from call_from_m (RV and Basis) starts the annuity before the hook,
        # at the first policy anniversary of the phase, not before call_min_age.
        hook = called_start(product, item, item.payout_start_mth())
        assert item.duration_mth(start) == hook, (product, point_id)
        if item.ret_shift_m() != 0:
            continue
        assert item.ret_start_mth() == hook
        if start > 0:
            assert item.claim_status_mth(start - 1) in ("none", "call_phase")
        assert item.claim_status_mth(start) == "annuity"


def test_the_core_counts_rentenbeginn_from_the_age(product_models):
    for product in sorted(set(MODELS) - {"klassische_rentenversicherung", "sofortrente"}):
        projection = product_models(product).Projection
        for point_id in range(1, OLD_POINTS[product] + 1):
            item = projection[point_id]
            assert item.payout_start_mth() == (
                12 * (item.ret_age() - item.issue_age()) if item.ret_age() > 0 else -1)
    for product in ("kapitallebensversicherung", "risikolebensversicherung",
                    "berufsunfaehigkeit", "pflegerentenversicherung"):
        projection = product_models(product).Projection
        for point_id in range(1, OLD_POINTS[product] + 1):
            assert projection[point_id].payout_start_mth() == -1, (product, point_id)


def test_klv_asks_the_core_whether_the_contract_is_paid_up(product_models):
    projection = product_models(KLV).Projection
    for point_id in read_points(PRODUCTS_DIR / KLV)[1]:
        item = projection[point_id]
        bfz = item.bfz_year()
        assert item.pup_start_mth() == (12 * bfz if bfz > 0 else -1), point_id
        for k in range(item.k_start(), item.proj_len_y()):
            elected = bfz > 0 and k >= bfz
            assert item.is_prem_paid_up(12 * k) == elected, (point_id, k)
            assert item.is_paid_up(k) == (elected and item.bfz_si_pp()
                                          >= item.param("bfz_min_sum")), (point_id, k)
            assert item.prem_flows(12 * k) == (not elected), (point_id, k)
    item = projection[11]
    assert item.bfz_year() == 10 and item.is_paid_up(10) and not item.is_paid_up(9)
    assert item.prem_pp(9) > 0.0 == item.prem_pp(10)


def test_a_deferral_stops_the_premium_of_klv(tmp_path, product_models):
    shipped = product_models(KLV).Projection[1]
    assert shipped.prem_pp(0) > 0.0 and shipped.prem_pp(1) > 0.0
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, 1, prem_status="deferred", deferral_m_left="12")
    model = mx.read_model(folder / MODELS[KLV], name="DeferralProbe")
    try:
        item = model.Projection[1]
        assert item.is_prem_deferred(11) and item.is_prem_paying(12)
        assert item.prem_pp(0) == 0.0 == item.premiums(0)
        assert item.prem_pp(1) == shipped.prem_pp(1)
        assert not item.is_paid_up(0)
    finally:
        model.close()


def test_rv_asks_the_core_whether_the_contract_is_paid_up(product_models):
    projection = product_models(RV).Projection
    for point_id in read_points(PRODUCTS_DIR / RV)[1]:
        item = projection[point_id]
        pup = item.pup_year()
        assert item.pup_start_mth() == (12 * (pup - 1) if pup > 0 else -1), point_id
        # An agreed reinstatement (reinstate_m, after the valuation date and after the paid-up
        # row) makes the contract pay again from policy month reinstate_m - 1 on; a year it
        # begins in counts as paid-up in its first month and pays the share of it that flows.
        reinstate = int(item.model_point()["reinstate_m"])
        acts = reinstate > item.duration_m_init()
        assert item.reinstate_start_mth() == (reinstate - 1 if acts else -1), point_id
        back = reinstate - 1 if pup > 0 and acts and reinstate - 1 > 12 * (pup - 1) else -1
        for k in range(item.k_start(), item.proj_len_y()):
            elected = pup > 0 and k >= pup - 1 and not (back >= 0 and 12 * k >= back)
            assert item.paid_up(k) == elected, (point_id, k)
            if back >= 0 and 12 * k < back < 12 * (k + 1):
                assert 0.0 <= item.prem_pp(k) <= item.prem_pp_sched(k), (point_id, k)
                continue
            assert item.prem_pp(k) == (0.0 if elected else item.prem_pp_sched(k)), (point_id, k)
    single = projection[2]
    assert single.prem_status() == "complete" and single.prem_form() == "single"
    assert single.prem_pp(0) == single.prem_pp_sched(0) > 0.0


def test_frv_asks_the_core_whether_the_premium_flows(product_models):
    projection = product_models(FRV).Projection
    for point_id in read_points(PRODUCTS_DIR / FRV)[1]:
        item = projection[point_id]
        m = item.pup_m()
        pup = item.event_t(m) if m > 0 else -1
        assert item.pup_start_mth() == pup, point_id
        if item.prem_form() == "single":
            assert item.prem_flows(item.t_start())
            continue
        for t in frame_months(item):
            assert item.prem_flows(t) == (not (pup >= 0 and t >= pup)), (point_id, t)
    item = projection[7]
    assert item.event_t(item.pup_m()) == 120 and item.prem_due(120)
    assert item.prem_charged_inst_pp(120) == 0.0 < item.prem_charged_inst_pp(119)


def test_index_asks_the_core_whether_the_premium_flows(product_models):
    projection = product_models(INDEX).Projection
    for point_id in read_points(PRODUCTS_DIR / INDEX)[1]:
        item = projection[point_id]
        m = item.pup_m()
        assert m == 0, point_id
        assert item.pup_start_mth() == -1, point_id
        for t in frame_months(item):
            assert item.prem_flows(t) == (item.prem_form() == "single"
                                          or item.prem_status_mth(t) == "paying"), (point_id, t)


def test_riester_asks_the_core_whether_the_contribution_flows(product_models):
    projection = product_models(RIESTER).Projection
    for point_id in read_points(PRODUCTS_DIR / RIESTER)[1]:
        item = projection[point_id]
        bfs = item.bfs_year()
        assert item.pup_start_mth() == (item.clock_offset_mth() + 12 * bfs if bfs >= 0
                                        else -1), point_id
        for k in range(0, item.proj_len_y()):
            assert item.prem_flows(12 * k) == (not (bfs >= 0 and k >= bfs)), (point_id, k)
    item = projection[10]
    assert item.bfs_year() == 3
    assert item.eigenbeitrag_pp(2) > 0.0 == item.eigenbeitrag_pp(3)


def test_basis_opens_its_cohorts_by_the_paid_up_state(product_models):
    columns, rows = read_points(PRODUCTS_DIR / BASIS)
    projection = product_models(BASIS).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        paid_up = fields[columns.index("paidup_at_init")] == "1"
        assert item.prem_status() == ("paid_up" if paid_up else
                                      fields[columns.index("prem_status")]), point_id
        assert item.is_prem_paid_up(item.t_start()) == paid_up, point_id
        assert item.pols_paying(0) == (0.0 if paid_up else item.pols_if_init()), point_id
        assert item.pols_paidup(0) == (item.pols_if_init() if paid_up else 0.0), point_id
        for k in range(0, min(3, item.proj_len_y())):
            flows = item.prem_form() == "single" or item.prem_status_mth(12 * k) == "paying"
            assert item.prem_flows(12 * k) == flows, (point_id, k)
            assert not (paid_up and flows), (point_id, k)
            if paid_up:
                assert item.prem_pp(k) == 0.0 == item.zuz_pp(k), (point_id, k)


@pytest.mark.parametrize("product", [INDEX, RLV, SOFORT, BU, PFLEGE])
def test_the_premium_flows_on_every_shipped_point(product, product_models):
    projection = product_models(product).Projection
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = projection[point_id]
        assert all(item.prem_flows(t) for t in frame_months(item)), point_id
        assert item.premiums(item.t_start()) == item.prem_inst_pp(item.t_start()) * item.pols_prem(
            item.t_start())


def test_a_deferral_stops_the_premium_of_rlv(tmp_path, product_models):
    shipped = product_models(RLV).Projection[1]
    assert shipped.prem_due(0) and shipped.prem_due(12) and shipped.premiums(0) > 0.0
    folder = product_copy(tmp_path, RLV)
    edit_point(folder, 1, prem_status="deferred", deferral_m_left="12")
    model = mx.read_model(folder / MODELS[RLV], name="RlvDeferralProbe")
    try:
        item = model.Projection[1]
        assert not item.prem_due(0) and item.premiums(0) == 0.0
        assert item.prem_due(12) and item.prem_inst_pp(12) == shipped.prem_inst_pp(12)
    finally:
        model.close()


@pytest.mark.parametrize("product, point_id", [(BU, 7), (PFLEGE, 12)])
def test_a_waiver_lets_the_premium_of_the_lives_not_waived_flow(product, point_id,
                                                                product_models):
    item = product_models(product).Projection[point_id]
    assert item.prem_status() == "waiver" and item.claim_status() != "none"
    assert all(item.is_prem_waived(t) and item.prem_flows(t) for t in frame_months(item))


def test_a_paid_up_state_stops_the_premium_of_bu(tmp_path, product_models):
    shipped = product_models(BU).Projection[1]
    assert shipped.prem_due(0) and shipped.premiums(0) > 0.0
    folder = product_copy(tmp_path, BU)
    edit_point(folder, 1, prem_status="paid_up")
    model = mx.read_model(folder / MODELS[BU], name="BuPaidUpProbe")
    try:
        item = model.Projection[1]
        assert not item.prem_flows(0) and not item.prem_due(0)
        assert item.premiums(0) == 0.0
    finally:
        model.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cells_of_a_claim_s_past_give_their_columns(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        for column in ("karenz_m_left_init", "claim_pending_m_init"):
            assert item.cells[column]() == int(fields[columns.index(column)]), (
                product, point_id, column)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_waiver_stems_from_the_claim_where_a_claim_runs(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    found = []
    for point_id, fields in rows.items():
        waiver = fields[columns.index("prem_status")] == "waiver"
        in_claim = fields[columns.index("claim_status")] != "none"
        assert projection[point_id].waiver_from_claim() == (waiver and in_claim), point_id
        found.append(waiver and in_claim)
    assert any(found) == (product in (BU, PFLEGE))


@pytest.mark.parametrize("product", [BU, PFLEGE])
def test_a_waiver_without_a_claim_stops_the_premium_of_the_contract(tmp_path, product,
                                                                     product_models):
    shipped = product_models(product).Projection[1]
    assert shipped.claim_status() == "none" and shipped.prem_due(0)
    assert shipped.premiums(0) > 0.0
    folder = product_copy(tmp_path, product)
    edit_point(folder, 1, prem_status="waiver")
    model = mx.read_model(folder / MODELS[product], name=f"WaiverProbe{product[:4]}")
    try:
        item = model.Projection[1]
        assert item.is_prem_waived(0) and not item.waiver_from_claim()
        assert not item.prem_flows(0) and not item.prem_due(0)
        assert item.premiums(0) == 0.0
    finally:
        model.close()
