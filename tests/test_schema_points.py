"""The schema points: every product ships points with values in its new columns, and they run.

Stage A5 of the schema build (``docs/vorbau.md``) added ten points behind the points each
model point table had. A schema point descends from one of the first ten points
(``helpers.SCHEMA_POINTS``): it takes that point's value in every column the product's
formulas read (``helpers.CARRIED_COLUMNS``), has a ``policy_id`` of its own, and carries
values that are not neutral in new columns, which the core checks and no formula reads.

- The points a table had stand first, under the ids 1 to n, and the ten schema points
  behind them, each under a ``policy_id`` no other point has; every point is its own
  contract unless a schema point says otherwise.
- A schema point equals the point it descends from in every carried column.
- Every new column of a product carries a value that is not neutral on at least one schema
  point, unless the schema leaves the column one value; every group of the schema has a
  schema point, and so have the columns of the product's own.
- The schema refuses no point, and every value a schema point sets is one its column
  accepts beside the neutral one; no value changes the type the typed read gives a column.
- Every shipped point runs, with the neutral values and with the others: the run of the
  product as shipped (``conftest.runs``) raises on no point and writes rows for each.

What a schema point computes is the matter of ``tests/test_schema_second_run.py``, what the
check refuses of ``tests/test_schema_refusal.py``. Nothing here is compared with a stored
result.
"""
from __future__ import annotations

import pandas as pd
import pytest

from helpers import (CARRIED_COLUMNS, CORE_MODEL, MODELS, OLD_POINTS, PRODUCTS_DIR, SCHEMA_POINTS,
                     neutral_value, new_columns, read_points, values_set)

PRODUCTS = sorted(MODELS)


def test_every_product_has_ten_schema_points():
    assert sorted(OLD_POINTS) == sorted(SCHEMA_POINTS) == sorted(CARRIED_COLUMNS) == PRODUCTS
    for product in PRODUCTS:
        n = OLD_POINTS[product]
        assert SCHEMA_POINTS[product] == {n + i: i for i in range(1, 11)}


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_points_a_table_had_stand_first_and_the_schema_points_behind(product):
    columns, rows = read_points(PRODUCTS_DIR / product)
    n = OLD_POINTS[product]
    assert list(rows) == list(range(1, n + 11))
    assert list(rows)[n:] == list(SCHEMA_POINTS[product])
    policy, contract = columns.index("policy_id"), columns.index("contract_id")
    own = [rows[point_id][policy] for point_id in SCHEMA_POINTS[product]]
    assert len(set(own)) == 10 and not set(own) & {rows[i][policy] for i in range(1, n + 1)}
    for point_id in range(1, n + 1):
        assert rows[point_id][contract] == rows[point_id][policy], point_id


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_schema_point_takes_the_carried_columns_from_the_point_it_descends_from(product):
    columns, rows = read_points(PRODUCTS_DIR / product)
    carried = CARRIED_COLUMNS[product]
    assert len(set(carried)) == len(carried) and set(carried) < set(columns)
    assert not {"point_id", "policy_id"} & set(carried)
    for point_id, parent in SCHEMA_POINTS[product].items():
        for column in carried:
            at = columns.index(column)
            assert rows[point_id][at] == rows[parent][at], (point_id, column)
        assert values_set(product, columns, rows, point_id), point_id


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_new_column_has_a_value_that_is_not_neutral_on_a_schema_point(product,
                                                                           product_models):
    """A column no schema point sets is one the schema leaves a single value: the list of
    its class holds the neutral value alone."""
    data = product_models(product).Data
    columns, rows = read_points(PRODUCTS_DIR / product)
    set_somewhere = {column for point_id in SCHEMA_POINTS[product]
                     for column in values_set(product, columns, rows, point_id)}
    schema = data.schema_columns()
    for column in new_columns(product, columns):
        if column in set_somewhere:
            continue
        allowed = schema[column]["allowed"]
        assert allowed is not None and len(allowed) == 1 and not schema[column]["empty"], column


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_group_of_the_schema_has_a_schema_point(product):
    """One schema point per group sets columns of that group alone; a last one sets the new
    columns of the product's own or, where the product has none, columns of every group."""
    core = pd.read_csv(CORE_MODEL / "Data" / "schema_columns.csv", dtype=str,
                       keep_default_na=False)
    group_of = dict(zip(core["column"], core["group"]))
    groups = list(dict.fromkeys(core["group"]))
    columns, rows = read_points(PRODUCTS_DIR / product)
    found = []
    for point_id in SCHEMA_POINTS[product]:
        found.append({group_of.get(column, "class")
                      for column in values_set(product, columns, rows, point_id)})
    assert found[:9] == [{group} for group in groups]
    own_new = [column for column in new_columns(product, columns) if column not in group_of]
    assert found[9] == ({"class"} if own_new else set(groups))


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_schema_accepts_every_point_and_every_value_a_schema_point_sets(product,
                                                                           product_models):
    data = product_models(product).Data
    assert data.model_point_refused() == {}
    columns, rows = read_points(PRODUCTS_DIR / product)
    assert sorted(data.model_point_table_dict()) == sorted(rows)
    for point_id in SCHEMA_POINTS[product]:
        for column, value in values_set(product, columns, rows, point_id).items():
            neutral = neutral_value(product, columns, rows, point_id, column)
            assert data.schema_accepts(column, value) and data.schema_accepts(column, neutral)
            assert value != neutral


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_schema_point_leaves_the_types_of_the_points_before_it(product, product_models):
    """The typed read infers a column's type from all its rows: no value of a schema point
    turns a column of whole numbers into one of floats or of text."""
    table = product_models(product).Data.model_point_table()
    before = pd.read_csv(PRODUCTS_DIR / product / "model_point_table.csv", index_col="point_id",
                         nrows=OLD_POINTS[product])
    assert list(before.index) == list(range(1, OLD_POINTS[product] + 1))
    assert dict(before.dtypes) == dict(table.dtypes)


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_shipped_point_runs_with_neutral_values_and_with_others(runs, product):
    code, output, stderr, path = runs[product]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    _columns, rows = read_points(PRODUCTS_DIR / product)
    written: dict[int, int] = {}
    for line in path.read_bytes().decode("ascii").split("\n")[1:-1]:
        point_id = int(line.split(",", 1)[0])
        written[point_id] = written.get(point_id, 0) + 1
    assert list(written) == list(rows)
    assert all(count > 0 for count in written.values())
    assert set(SCHEMA_POINTS[product]) < set(written)
