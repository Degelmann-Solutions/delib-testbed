"""The status and the phases of a contract (``docs/core.md``, "The status and the phases").

- The read cells ``prem_status()`` and ``claim_status()`` give the columns of their names
  on every shipped point of every product, also in BU and Pflege, whose ``claim_status``
  checks the column against the states they compute.
- The premium state of a month, ``prem_status_mth(t)``: on every shipped point of every
  product the questions of a month answer by the state of the month, one of them at most,
  and a premium flows where the state is ``paying`` or the premium is single. In a scratch
  copy of RLV a deferral and a pause run out after the months the point states and the
  contract pays again, arrears, a waiver and a paid-up state hold over the frame, and an
  agreed paid-up month, set in the hook ``pup_start_mth()``, turns a paying contract
  paid-up from that month on, after a deferral too; the neutral hook is -1, none.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
# The questions of a month and the state each asks for.
QUESTIONS = {"is_prem_paying": "paying", "is_prem_paid_up": "paid_up",
             "is_prem_deferred": "deferred", "is_prem_paused": "paused",
             "is_prem_arrears": "arrears", "is_prem_waived": "waiver"}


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
            assert item.prem_flows(t) == (item.prem_form() == "single" or state == "paying")


def test_the_neutral_hook_holds_no_election(product_models):
    for product in sorted(MODELS):
        assert product_models(product).Projection[1].pup_start_mth() == -1, product


# point -> (changed columns, the state of the first months, the month it changes, the
# state after)
STATES = {
    1: ({"prem_status": "deferred", "deferral_m_left": "5"}, "deferred", 5, "paying"),
    2: ({"prem_status": "paused", "pause_m_left": "3"}, "paused", 3, "paying"),
    3: ({"prem_status": "arrears", "arrears_pp_init": "100.0"}, "arrears", None, None),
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
        assert arrears.prem_status_mth(24) == "arrears"
    finally:
        projection.cells["pup_start_mth"].formula = lambda: -1
