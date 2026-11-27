"""The time axis in months (``docs/core.md``, "The time axis", "The policy year begun").

- The frame opens at the valuation month, ``t_start() = duration_m_init() - clock_offset_mth()``,
  on every shipped point of every product, and on a point whose elapsed months are a
  multiple of 12 on the anniversary, ``12 k_start()``.
- In a scratch copy of RLV, a point whose elapsed months are no multiple of 12 opens its
  frame in the month of its policy year begun: its first row, its opening count and its
  policy year; in one of Basis, on the clock of the anniversary before the valuation date,
  the frame opens the months of the year begun after ``t = 0``.
- ``is_anniv(t)`` is the last month of a policy year, the month after which the policy
  year steps, on every clock: on every shipped point of every product, BU's valuation
  months inside a policy year among them.
- A policy term that is no whole number of years ends the frame in its month: a scratch
  point of RLV runs to the month after its last anniversary that the term names and its
  survivors mature there; on Basis, whose horizon is an age, the months of a policy term
  move nothing.
- ``prem_term()`` holds the premium term to the policy term in months: a scratch point of
  RLV whose premium term runs months past its policy term is refused, one whose two terms
  end in the same month of a year begun is not.
- ``in_prem_term(t)``, the premium term on the month grid, is the whole years' test
  ``duration(t) < prem_term()`` on every shipped point of KLV and RLV, and on a scratch
  point of RLV whose premium term ends five months after an anniversary it ends in that
  month.
- The main premium due date: on every shipped point of every product, each of which
  states its main due month as the month of issue, ``is_main_due(t)`` is the policy
  anniversary and ``calendar_month(t)`` the month of issue moved on by the elapsed months;
  on a scratch point of RLV it falls in the calendar month the point states, also where
  the month of issue is another.
- The contract date: ``contract_duration_mth(t)`` is the completed policy months less the
  offset the point states, on every shipped point of every product, the schema points
  whose contract date follows the technical start among them where the product does not
  carry the column (a product that carries it states the offset of the point a schema
  point descends from, 0), and on a scratch point of RLV whose contract date precedes it.
- New business is a point without an elapsed month, ``is_new_business()``, on every shipped
  point of every product; the initial commission falls on new business alone: a scratch
  point of KLV a few months in force pays none in the frame's first month, where the
  shipped point pays it, and the acquisition expenses of KLV and Index, which read the
  cell, fall on the shipped point and not on the scratch one.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import CARRIED_COLUMNS, MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
BASIS = "basisrente"
KLV = "kapitallebensversicherung"
INDEX = "indexpolice"
# RLV's in-force point (144 elapsed months) and Basis' in-force point (216 elapsed months).
RLV_IN_FORCE, BASIS_IN_FORCE = 8, 6
KLV_NEW = 1   # a new-business point of KLV
RLV_NEW = 1   # a new-business point of RLV, 300 months of term
BASIS_TERM = 18   # Basis' schema point that states a policy term
RLV_SHORT_PREM = 6   # RLV's point with a premium term shorter than its policy term
BEGUN = 5   # months of a policy year begun


def scratch(tmp_path, product: str, name: str, point_id: int, **changes: str):
    """A scratch copy of a product with one point changed, read as a modelx model."""
    folder = product_copy(tmp_path, product)
    edit_point(folder, point_id, **changes)
    return mx.read_model(folder / MODELS[product], name=name)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_frame_opens_at_the_valuation_month(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        elapsed = int(fields[columns.index("duration_m_init")])
        assert item.t_start() == elapsed - item.clock_offset_mth(), (product, point_id)
        if elapsed % 12 == 0 and item.clock_offset_mth() % 12 == 0:
            assert item.t_start() == 12 * item.k_start(), (product, point_id)


def test_a_point_in_a_policy_year_begun_opens_in_its_month(tmp_path, product_models):
    shipped = product_models(RLV).Projection[RLV_IN_FORCE]
    elapsed = shipped.duration_m_init() + BEGUN
    copy = scratch(tmp_path, RLV, "BegunProbe", RLV_IN_FORCE, duration_m_init=str(elapsed))
    try:
        item = copy.Projection[RLV_IN_FORCE]
        assert item.t_start() == elapsed
        assert item.k_start() == shipped.k_start() == elapsed // 12
        assert item.result_cf().index[0] == elapsed
        assert item.pols_if(elapsed) == item.pols_if_init()
        assert item.pols_if(elapsed - 1) == 0.0
        assert item.policy_year(elapsed) == shipped.policy_year(shipped.t_start())
        assert item.proj_len() == shipped.proj_len()
    finally:
        copy.close()


def test_on_the_anniversary_clock_the_frame_opens_after_t_zero(tmp_path, product_models):
    shipped = product_models(BASIS).Projection[BASIS_IN_FORCE]
    assert shipped.t_start() == 0
    elapsed = shipped.duration_m_init() + BEGUN
    copy = scratch(tmp_path, BASIS, "BegunBasisProbe", BASIS_IN_FORCE,
                   duration_m_init=str(elapsed))
    try:
        item = copy.Projection[BASIS_IN_FORCE]
        assert item.clock_offset_mth() == 12 * (elapsed // 12)
        assert item.t_start() == BEGUN
        assert item.duration_mth(item.t_start()) == elapsed
    finally:
        copy.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_anniversary_month_is_the_last_of_its_policy_year(product, product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        start = item.t_start()
        for t in range(start, min(item.proj_len(), start + 24)):
            steps = item.policy_year(t + 1) == item.policy_year(t) + 1
            assert item.is_anniv(t) == steps, (product, point_id, t)


def test_bu_marks_the_anniversary_inside_its_valuation_year(product_models):
    item = product_models("berufsunfaehigkeit").Projection[7]
    assert item.duration_m_init() % 12 != 0 and item.t_start() == 0
    first = [t for t in range(12) if item.is_anniv(t)]
    assert first == [11 - item.duration_m_init() % 12]


def test_the_initial_commission_falls_on_new_business_alone(tmp_path, product_models):
    shipped = product_models(KLV).Projection[KLV_NEW]
    assert shipped.duration_m_init() == 0 and shipped.comm_init(shipped.t_start()) > 0.0
    copy = scratch(tmp_path, KLV, "CommProbe", KLV_NEW, duration_m_init=str(BEGUN))
    try:
        item = copy.Projection[KLV_NEW]
        assert item.t_start() == BEGUN and item.duration_init() == 0
        assert not item.is_new_business()
        assert item.comm_init(item.t_start()) == 0.0
    finally:
        copy.close()


def test_a_policy_term_begun_ends_the_frame_in_its_month(tmp_path, product_models):
    shipped = product_models(RLV).Projection[RLV_NEW]
    assert shipped.horizon_rest_mth() == 0
    term = shipped.policy_term_m() + BEGUN
    copy = scratch(tmp_path, RLV, "TermProbe", RLV_NEW, policy_term_m=str(term))
    try:
        item = copy.Projection[RLV_NEW]
        assert item.policy_term() == shipped.policy_term()
        assert item.horizon_rest_mth() == BEGUN
        assert item.proj_len() == term == shipped.proj_len() + BEGUN
        assert item.result_cf().index[-1] == term - 1
        assert item.pols_maturity(term - 2) == 0.0 < item.pols_maturity(term - 1)
    finally:
        copy.close()


def test_the_months_of_a_term_move_no_horizon_at_an_age(tmp_path, product_models):
    shipped = product_models(BASIS).Projection[BASIS_TERM]
    assert shipped.policy_term_m() % 12 == 0 < shipped.policy_term_m()
    copy = scratch(tmp_path, BASIS, "AgeHorizonProbe", BASIS_TERM,
                   policy_term_m=str(shipped.policy_term_m() + BEGUN))
    try:
        item = copy.Projection[BASIS_TERM]
        assert item.horizon_rest_mth() == 0
        assert item.proj_len() == shipped.proj_len()
    finally:
        copy.close()


def test_the_premium_term_is_held_to_the_policy_term_in_months(tmp_path, product_models):
    shipped = product_models(RLV).Projection[RLV_NEW]
    assert shipped.prem_term_m() == shipped.policy_term_m()
    longer = str(shipped.prem_term_m() + BEGUN)
    copy = scratch(tmp_path, RLV, "PremTermMonthsProbe", RLV_NEW, prem_term_m=longer)
    try:
        with pytest.raises(Exception, match="prem_term outside 1 .. policy_term"):
            copy.Projection[RLV_NEW].prem_term()
    finally:
        copy.close()
    copy = scratch(tmp_path / "both", RLV, "BothTermsProbe", RLV_NEW, prem_term_m=longer,
                   policy_term_m=longer)
    try:
        assert copy.Projection[RLV_NEW].prem_term() == shipped.prem_term()
    finally:
        copy.close()


@pytest.mark.parametrize("product", [KLV, RLV])
def test_the_premium_term_in_months_is_the_years_on_a_whole_term(product, product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        for t in range(item.t_start(), item.proj_len()):
            assert item.in_prem_term(t) == (item.duration(t) < item.prem_term()), (
                product, point_id, t)


def test_a_premium_term_begun_ends_in_its_month(tmp_path, product_models):
    shipped = product_models(RLV).Projection[RLV_SHORT_PREM]
    assert shipped.t_start() == 0 < shipped.prem_term_m() < shipped.policy_term_m()
    term = shipped.prem_term_m() + BEGUN
    copy = scratch(tmp_path, RLV, "PremMonthsProbe", RLV_SHORT_PREM, prem_term_m=str(term))
    try:
        item = copy.Projection[RLV_SHORT_PREM]
        assert [t for t in range(item.proj_len()) if item.in_prem_term(t)] == list(range(term))
    finally:
        copy.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_main_due_date_is_the_anniversary_where_the_point_states_so(product,
                                                                       product_models):
    _, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id in rows:
        item = projection[point_id]
        assert item.main_due_month() == item.issue_month(), (product, point_id)
        start = item.t_start()
        for t in range(start, min(item.proj_len(), start + 24)):
            assert item.is_main_due(t) == (item.duration_mth(t) % 12 == 0), (product, point_id, t)
            assert item.calendar_month(t) == (
                (item.issue_month() - 1 + item.duration_mth(t)) % 12 + 1), (product, point_id, t)


@pytest.mark.parametrize("column, value, due, months_after",
                         [("main_due_month", "4", 4, 3), ("issue_month", "7", 1, 6)],
                         ids=["april_on_january", "january_on_july"])
def test_the_main_due_date_falls_in_the_month_the_point_states(tmp_path, column, value, due,
                                                               months_after):
    copy = scratch(tmp_path, RLV, "MainDueProbe", RLV_NEW, **{column: value})
    try:
        item = copy.Projection[RLV_NEW]
        assert item.main_due_month() == due
        due_months = [t for t in range(36) if item.is_main_due(t)]
        assert due_months == [months_after, months_after + 12, months_after + 24]
        assert all(item.calendar_month(t) == due for t in due_months)
    finally:
        copy.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_contract_clock_counts_from_the_contract_date(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    offsets = set()
    for point_id, fields in rows.items():
        item = projection[point_id]
        offset = int(fields[columns.index("contract_date_offset_m")])
        offsets.add(offset)
        assert item.contract_date_offset_m() == offset
        for t in (item.t_start(), item.t_start() + 7):
            assert item.contract_duration_mth(t) == item.duration_mth(t) - offset
    assert len(offsets) > 1 or "contract_date_offset_m" in CARRIED_COLUMNS[product]


def test_a_contract_date_before_the_technical_start(tmp_path):
    copy = scratch(tmp_path, RLV, "ContractDateProbe", RLV_NEW, contract_date_offset_m="-3")
    try:
        item = copy.Projection[RLV_NEW]
        assert [item.contract_duration_mth(t) for t in range(3)] == [3, 4, 5]
    finally:
        copy.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_new_business_is_a_point_without_an_elapsed_month(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        elapsed = int(fields[columns.index("duration_m_init")])
        assert projection[point_id].is_new_business() == (elapsed == 0), (product, point_id)


@pytest.mark.parametrize("product, cell", [(KLV, "expenses_pp"), (INDEX, "exp_acq_pp")])
def test_the_acquisition_expense_falls_on_new_business_alone(tmp_path, product_models,
                                                            product, cell):
    shipped = product_models(product).Projection[1]
    assert shipped.is_new_business() and shipped.t_start() == 0
    copy = scratch(tmp_path, product, "AcqProbe", 1, duration_m_init=str(BEGUN))
    try:
        item = copy.Projection[1]
        assert getattr(item, cell)(BEGUN) < getattr(shipped, cell)(0)
        assert getattr(item, cell)(BEGUN) == getattr(shipped, cell)(BEGUN)
    finally:
        copy.close()
