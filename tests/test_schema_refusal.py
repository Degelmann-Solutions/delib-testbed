"""The check of the schema refuses a value outside a column's range, for every column of
every product, and accepts every value of every value list.

The tests call the check, the cells of the core's ``Data`` (``docs/core.md``, "The schema
of the model points"), and no projection: ``schema_accepts`` and ``schema_allowed`` on the
products as shipped, and ``model_point_refused`` on one scratch copy per product, in which
three shipped points are rewritten.

- Point 1 carries, in every column but ``point_id``, a value of the wrong kind: a text no
  list holds, a broken number, a number that is not whole, and no value at all in a column
  that accepts any text. The check refuses the point with one clause per column, in the
  order of the table, each naming the column, the value and the allowed range.
- Point 2 carries a value below the lower bound of every column that has one, point 3 a
  value above the upper bound; the check refuses each with the same message.
- The other points are refused in nothing.
- Every value of the list of a column is accepted, the list of the product's class for a
  column whose values the schema gives per class; ``-`` is accepted where the column may be
  empty or the list holds it.

A ``point_id`` that is no whole number concerns the table and no single point
(``tests/test_core_model_points.py``); here ``schema_accepts`` alone judges it.
"""
from __future__ import annotations

import modelx as mx
import pandas as pd
import pytest

from helpers import MODELS, product_copy, read_points, write_points

PRODUCTS = sorted(MODELS)
NO_VALUE = ""


def wrong_kind(entry: dict) -> str:
    """A text of the wrong kind for a column of the schema; none at all for a text column,
    which accepts every text."""
    if entry["allowed"] is not None:
        return "no_such_value"
    return {"int": "1.5", "number": "1.5x", "text": NO_VALUE}[entry["type"]]


def below(entry: dict) -> str | None:
    """A number below the column's lower bound, or at the bound it has to exceed."""
    if "min" in entry:
        return str(entry["min"] - 1) if entry["type"] == "int" else repr(entry["min"] - 0.5)
    if "above" in entry:
        return repr(entry["above"])
    return None


def above(entry: dict) -> str | None:
    """A number above the column's upper bound."""
    if "max" in entry:
        return str(entry["max"] + 1) if entry["type"] == "int" else repr(entry["max"] + 0.5)
    return None


def clause(data, column: str, text: str) -> str:
    if text == NO_VALUE:
        return f"column {column!r} has no value, allowed is {data.schema_allowed(column)}"
    return f"column {column!r} has the value {text!r}, allowed is {data.schema_allowed(column)}"


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_column_refuses_a_value_outside_its_range_with_the_message(tmp_path, product,
                                                                         product_models):
    shipped = product_models(product).Data
    schema = shipped.schema_columns()
    folder = product_copy(tmp_path, product)
    columns, rows = read_points(folder)
    assert set(columns) == set(schema)
    expected = {}
    for point_id, bad in ((1, wrong_kind), (2, below), (3, above)):
        clauses = []
        for at, column in enumerate(columns):
            text = None if column == "point_id" else bad(schema[column])
            if text is None:
                continue
            assert text != rows[point_id][at]
            rows[point_id][at] = text
            clauses.append(clause(shipped, column, text))
        assert clauses
        expected[point_id] = f"model point {point_id} is refused: " + "; ".join(clauses)
    write_points(folder, columns, rows)
    copy = mx.read_model(folder / MODELS[product], name="RefusalProbe")
    try:
        refused = copy.Data.model_point_refused()
        for column in columns[1:]:
            entry = schema[column]
            assert copy.Data.schema_accepts(column, wrong_kind(entry)) is False, column
            for bad in (below(entry), above(entry)):
                assert bad is None or copy.Data.schema_accepts(column, bad) is False, column
    finally:
        copy.close()
    assert sorted(refused) == [1, 2, 3]
    for point_id, message in expected.items():
        assert refused[point_id] == {"line": point_id, "message": message}
    assert refused[1]["message"].count("; column ") == len(columns) - 2
    assert shipped.schema_accepts("point_id", "1.5") is False
    assert shipped.schema_accepts("point_id", NO_VALUE) is False


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_bounds_of_a_column_are_its_own(product, product_models):
    """A value at a lower or an upper bound is accepted, one at a bound to exceed is not; a
    column without a bound accepts a number of either sign."""
    data = product_models(product).Data
    numbers = 0
    for column, entry in data.schema_columns().items():
        if entry["type"] not in ("int", "number"):
            assert not {"min", "above", "max"} & set(entry), column
            continue
        numbers += 1
        whole = entry["type"] == "int"
        for bound in ("min", "max"):
            if bound in entry:
                text = str(entry[bound]) if whole else repr(entry[bound])
                assert data.schema_accepts(column, text), (column, text)
        if "above" in entry:
            assert not data.schema_accepts(column, repr(entry["above"])), column
            assert data.schema_accepts(column, repr(entry["above"] + 0.5)), column
        if not {"min", "above"} & set(entry):
            assert data.schema_accepts(column, "-7"), column
        if "max" not in entry:
            assert data.schema_accepts(column, "1000000"), column
        assert not data.schema_accepts(column, "nan") and not data.schema_accepts(column, "1e")
    assert numbers


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_value_of_a_value_list_is_accepted(product, product_models):
    data = product_models(product).Data
    schema = data.schema_columns()
    lists = data.schema_values()
    described = pd.concat([
        pd.read_csv(data.schema_paths()[role], dtype=str, keep_default_na=False)
        for role in ("columns", "class_columns")])
    assert list(described["column"]) == list(schema)
    listed = 0
    for column, kind, name in zip(described["column"], described["type"], described["values"]):
        entry = schema[column]
        if kind not in ("list", "class_list"):
            assert entry["allowed"] is None and not name, column
            continue
        values = lists["values" if kind == "list" else "class_values"][name]
        assert entry["allowed"] == values and values, column
        for value in values:
            assert data.schema_accepts(column, value), (column, value)
        assert data.schema_accepts(column, "-") is (entry["empty"] or "-" in values), column
        assert data.schema_accepts(column, values[0].upper() + "_") is False, column
        assert data.schema_allowed(column).startswith("one of " + ", ".join(values)), column
        listed += 1
    assert listed
