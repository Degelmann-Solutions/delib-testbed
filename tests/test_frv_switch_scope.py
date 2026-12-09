"""The column of FRV's class ``fund_switch_scope`` and its read cell (``docs/core.md``, "The
assets of an account: funds and indices"; FRV's ``technical-notes.md``, "Model point
attributes").

The column says what the agreed fund switch at ``fund_switch_m`` to ``fund_alloc_next_id``
acts on: ``premium`` (the neutral value), ``capital`` or ``both``. FRV's read cell
``fund_switch_scope()`` gives it as text; no formula reads the cell, so every point computes
as without the column (``tests/test_schema_second_run.py``). The oracle:

- *The shipped points:* the cell gives ``premium`` on every point but schema point 23, the
  point of the tariff's own new columns, which states ``both``.
- *The schema:* each of the three values of the list is accepted, a value outside it is
  refused with the schema's range.
- *A working copy* states ``capital`` and ``both`` on two points, and the cell gives them;
  where a fourth value stands in the copy's list, so that the schema check lets it pass, the
  cell raises ``ValueError`` naming the column.

The values of the copy are settings of this test; the tests read shipped points and change a
working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

FRV = "fondsgebundene_rentenversicherung"
COLUMN = "fund_switch_scope"
VALUES = ("premium", "capital", "both")
POINTS = sorted(read_points(PRODUCTS_DIR / FRV)[1])
OWN_SCHEMA_POINT = 23
# The points of the working copy: one per value it states, and one with a value outside the
# shipped list that the copy's list holds.
CAPITAL, BOTH, OUTSIDE = 1, 2, 3
FOURTH = "shift"


@pytest.fixture(scope="module")
def changed(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("frv-switch-scope"), FRV)
    with (folder / "schema_values.csv").open("a", encoding="utf-8") as handle:
        handle.write(f"{COLUMN},{FOURTH},[std] test fixture\n")
    edit_point(folder, CAPITAL, **{COLUMN: "capital"})
    edit_point(folder, BOTH, **{COLUMN: "both"})
    edit_point(folder, OUTSIDE, **{COLUMN: FOURTH})
    model = mx.read_model(folder / MODELS[FRV], name="FrvSwitchScopeFixture")
    yield model
    model.close()


@pytest.mark.parametrize("point_id", POINTS)
def test_the_cell_gives_the_column_of_every_shipped_point(product_models, point_id):
    value = product_models(FRV).Projection[point_id].fund_switch_scope()
    assert value == ("both" if point_id == OWN_SCHEMA_POINT else "premium")
    assert type(value) is str


def test_the_schema_accepts_the_three_values_and_refuses_another(product_models):
    data = product_models(FRV).Data
    assert tuple(data.schema_columns()[COLUMN]["allowed"]) == VALUES
    for value in VALUES:
        assert data.schema_accepts(COLUMN, value), value
    assert data.schema_allowed(COLUMN) == "one of premium, capital, both"
    for value in (FOURTH, "Premium", "-", ""):
        assert data.schema_accepts(COLUMN, value) is False, value


def test_the_cell_gives_each_value_a_point_states(changed):
    assert changed.Data.model_point_refused() == {}
    assert changed.Projection[CAPITAL].fund_switch_scope() == "capital"
    assert changed.Projection[BOTH].fund_switch_scope() == "both"
    assert changed.Projection[OWN_SCHEMA_POINT].fund_switch_scope() == "both"


def test_the_cell_refuses_a_value_outside_its_list(changed):
    with pytest.raises(Exception) as raised:
        changed.Projection[OUTSIDE].fund_switch_scope()
    assert "ValueError" in str(raised.value) and f"{COLUMN} '{FOURTH}'" in str(raised.value)
