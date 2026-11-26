"""The riders on the contract (``docs/core.md``, "The riders").

- The read cells: on every shipped point of every product ``risk_rider_sum()``,
  ``accident_rider_sum()``, ``di_waiver()``, ``di_rider_annuity()``, ``care_rider_annuity()``
  and ``survivor_rider_annuity()`` give the point's columns, typed.
- The riders and where a contract insures them: ``riders()`` names the five riders of the
  core; on every shipped point a rider is agreed exactly where its columns state a value
  above 0 (the disability rider also where ``di_waiver`` is 1), and every product ships a
  point that insures all five, the schema point of the group benefit and premium; a name
  outside the riders raises ``ValueError``.
- When a rider stands: on every shipped point of every product a rider is in force in a
  month exactly where it is agreed and the premium state of the month is ``paying``; on
  Sofort's point that insures the riders, a single premium, none stands. On a model of RLV
  read for the test alone, an agreed *Beitragsfreistellung* ends every rider from its month
  on, a further state of the hook ``rider_prem_states`` keeps a rider standing in it, and
  the hook ``rider_end_mth`` ends one rider from its month on and leaves the others.
- No rider has a premium or a benefit: on every shipped point of every product every
  rider's premium and benefit are 0 in every month, so are its streams and their totals, and
  the result column ``claims_rider`` is 0.0; on a model of every product read for the test
  alone, the streams and the column on every shipped point, over every month of the point
  that insures the riders, read no column of a rider and do not ask whether a rider stands.
- A premium and a benefit act on their streams: on a model of RLV read for the test alone,
  whose hooks give each rider but one a premium and a benefit per policy, a rider's premium
  is its amount times the paying count and its benefit its amount times the count in force
  in every month it stands, and 0 in every other month and on every point that does not
  insure it; the totals add the riders in their order, the result column is the total of
  the benefits, and an agreed *Beitragsfreistellung* ends both streams; a name outside the
  riders raises ``ValueError``.

The tests read shipped points only; a hook is set on a model read for the test alone and
closed after it, and no file is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, raised_value_error, read_points

PRODUCTS = sorted(MODELS)
RLV = "risikolebensversicherung"
SOFORT = "sofortrente"
BU = "berufsunfaehigkeit"
RIDERS = ("risk", "accident", "di", "care", "survivor")
# The columns that state a rider, as the read cells give them: (column, cell, type).
READ_CELLS = (
    ("risk_rider_sum", "risk_rider_sum", float),
    ("accident_rider_sum", "accident_rider_sum", float),
    ("di_waiver", "di_waiver", int),
    ("di_rider_annuity", "di_rider_annuity", float),
    ("care_rider_annuity", "care_rider_annuity", float),
    ("survivor_rider_annuity", "survivor_rider_annuity", float),
)


def table_text(product):
    """The shipped model point table of a product as text: ``{point_id: {column: field}}``."""
    columns, rows = read_points(PRODUCTS_DIR / product)
    return {point_id: dict(zip(columns, fields)) for point_id, fields in rows.items()}


def agreed_in_text(row):
    """The riders a row of the table insures, read off the fields of its columns."""
    above = {column: float(row[column]) > 0.0 for column, _cell, _type in READ_CELLS}
    return {"risk": above["risk_rider_sum"],
            "accident": above["accident_rider_sum"],
            "di": above["di_rider_annuity"] or row["di_waiver"] == "1",
            "care": above["care_rider_annuity"],
            "survivor": above["survivor_rider_annuity"]}


def frame_of(item):
    """The months of a point's frame, ``t_start() .. proj_len() - 1``."""
    return range(item.t_start(), item.proj_len())


def some_months(item):
    """The months a test reads on a point that insures no rider: the first two of its frame
    and its last."""
    t = item.t_start()
    return [t, t + 1, item.proj_len() - 1]


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_read_cells_give_the_columns_of_the_point(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        for column, cell, kind in READ_CELLS:
            value = getattr(item, cell)()
            assert type(value) is kind, f"point {point_id}: {cell}"
            assert value == kind(float(row[column])), f"point {point_id}: {cell}"


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_rider_is_agreed_where_its_columns_state_it(product, product_models):
    model = product_models(product)
    every = []
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        assert item.riders() == RIDERS
        expected = agreed_in_text(row)
        assert {rider: item.rider_agreed(rider) for rider in RIDERS} == expected, point_id
        if all(expected.values()):
            every.append(point_id)
    assert every, f"{product}: no shipped point insures every rider"


@pytest.mark.parametrize("product", [RLV, SOFORT])
def test_a_name_outside_the_riders_raises(product, product_models):
    item = product_models(product).Projection[1]
    for name in ("term", "", "Risk"):
        for cell in (item.rider_agreed, item.rider_agreed_other):
            with pytest.raises(Exception) as raised:
                cell(name)
            assert raised_value_error(raised, "invalid rider"), (cell, name)


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_rider_stands_while_it_is_agreed_and_the_premium_runs(product, product_models):
    model = product_models(product)
    standing = 0
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        agreed = agreed_in_text(row)
        for rider in RIDERS:
            assert item.rider_prem_states(rider) == ("paying",)
            assert item.rider_end_mth(rider) == -1
            months = frame_of(item) if agreed[rider] else some_months(item)
            for t in months:
                in_force = item.rider_in_force(rider, t)
                assert in_force is (agreed[rider] and item.prem_status_mth(t) == "paying"), (
                    point_id, rider, t)
                standing += in_force
    if product == SOFORT:
        assert standing == 0
    else:
        assert standing > 0


# A rule's hooks, set for the test alone: an agreed Beitragsfreistellung 13 policy months
# after the valuation date, a rider that stands in the paid-up state, and a rider that ends
# 7 policy months after the valuation date.

def _pup_start_mth():
    return duration_m_init() + 13                                    # noqa: F821


def _rider_prem_states(rider):
    if rider == "accident":
        return ("paying", "paid_up")
    return ("paying",)


def _rider_end_mth(rider):
    if rider == "care":
        return duration_m_init() + 7                                 # noqa: F821
    return -1


def test_the_paid_up_state_and_the_rider_s_end_end_a_rider():
    model = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="RidersProbe")
    try:
        space = model.Projection
        space.pup_start_mth.formula = _pup_start_mth
        space.rider_prem_states.formula = _rider_prem_states
        space.rider_end_mth.formula = _rider_end_mth
        points = [point_id for point_id, row in table_text(RLV).items()
                  if all(agreed_in_text(row).values())]
        assert points
        for point_id in points:
            item = space[point_id]
            start = item.t_start()
            assert item.proj_len() > start + 13
            for t in frame_of(item):
                paid_up = t >= start + 13
                assert item.prem_status_mth(t) == ("paid_up" if paid_up else "paying")
                assert item.rider_in_force("accident", t) is True
                assert item.rider_in_force("care", t) is (t < start + 7)
                for rider in ("risk", "di", "survivor"):
                    assert item.rider_in_force(rider, t) is not paid_up, (point_id, rider, t)
    finally:
        model.close()


# The cells of a rider that read its columns or ask whether it stands: none is evaluated
# where no rider has a premium or a benefit.
CONDITION_CELLS = tuple(cell for _column, cell, _type in READ_CELLS) + (
    "rider_agreed", "rider_agreed_other", "rider_end_mth", "rider_prem_states",
    "rider_in_force")


@pytest.mark.parametrize("product", PRODUCTS)
def test_no_rider_has_a_premium_or_a_benefit(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        agreed = agreed_in_text(row)
        months = frame_of(item) if any(agreed.values()) else some_months(item)
        for t in months:
            for rider in RIDERS:
                assert item.rider_prem_inst_pp(rider, t) == 0.0
                assert item.rider_benefit_pp(rider, t) == 0.0
                assert item.rider_premiums(t, rider) == 0.0
                assert item.rider_claims(t, rider) == 0.0
            for total in (item.rider_premiums(t), item.rider_claims(t), item.claims_rider(t)):
                assert type(total) is float and total == 0.0, (point_id, t)


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_streams_without_an_amount_read_no_column_of_a_rider(product):
    """A model read for the test alone, so that no other test has evaluated a cell of a
    rider on its points."""
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="RidersNeutral")
    try:
        for point_id, row in table_text(product).items():
            item = model.Projection[point_id]
            months = frame_of(item) if any(agreed_in_text(row).values()) else some_months(item)
            for t in months:
                assert item.claims_rider(t) == 0.0
                assert item.rider_premiums(t) == 0.0
            for name in CONDITION_CELLS:
                assert len(getattr(item, name)) == 0, f"point {point_id}: {name}"
    finally:
        model.close()


# A rule's premiums and benefits per policy, set for the test alone; the rider ``care`` has
# none.

def _rider_prem_inst_pp(rider, t):
    return {"risk": 3.0, "accident": 0.5, "di": 2.25, "care": 0.0, "survivor": 1.5}[rider]


def _rider_benefit_pp(rider, t):
    return {"risk": 40.0, "accident": 0.25, "di": 6.5, "care": 0.0, "survivor": 12.0}[rider]


def test_a_premium_and_a_benefit_act_on_their_streams():
    model = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="RidersStreams")
    try:
        space = model.Projection
        space.rider_prem_inst_pp.formula = _rider_prem_inst_pp
        space.rider_benefit_pp.formula = _rider_benefit_pp
        space.pup_start_mth.formula = _pup_start_mth
        insuring = 0
        for point_id, row in table_text(RLV).items():
            item = space[point_id]
            agreed = agreed_in_text(row)
            start = item.t_start()
            for t in frame_of(item):
                premiums, claims = [], []
                for rider in RIDERS:
                    stands = agreed[rider] and t < start + 13
                    assert item.rider_in_force(rider, t) is stands, (point_id, rider, t)
                    p = _rider_prem_inst_pp(rider, t) * item.pols_prem(t) if stands else 0.0
                    b = _rider_benefit_pp(rider, t) * item.pols_if(t) if stands else 0.0
                    if rider == "care":
                        p = b = 0.0
                    assert item.rider_premiums(t, rider) == p, (point_id, rider, t)
                    assert item.rider_claims(t, rider) == b, (point_id, rider, t)
                    premiums.append(p)
                    claims.append(b)
                assert item.rider_premiums(t) == sum(premiums, 0.0)
                assert item.rider_claims(t) == sum(claims, 0.0)
                assert item.claims_rider(t) == item.rider_claims(t)
                insuring += item.claims_rider(t) > 0.0
            if all(agreed.values()):
                frame = item.result_cf()
                assert frame["claims_rider"].tolist() == [
                    item.rider_claims(t) for t in frame_of(item)]
            for cell in (item.rider_premiums, item.rider_claims):
                with pytest.raises(Exception) as raised:
                    cell(start, "term")
                assert raised_value_error(raised, "invalid rider")
        assert insuring > 0
    finally:
        model.close()
