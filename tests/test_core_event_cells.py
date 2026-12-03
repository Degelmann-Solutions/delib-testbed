"""The read cells of the common event columns (``docs/core.md``, "The agreed events").

- Every product has the fifteen read cells of the core: on every shipped point each gives the
  value of its column of ``model_point_table.csv`` in its type, ``int``, ``float`` or
  ``str``; on a point whose column holds the neutral value the neutral value; and on the
  schema point that carries the agreed events (the first schema point with a transfer in) the
  value that point states.
- The cells KLV and FRV had of the same names override the core's and give the value of the
  column too; every other product derives the core's cell.
- ``prem_adj_factor_agreed()`` is the column ``prem_adj_factor`` on every point of KLV, also
  where KLV's own ``prem_adj_factor()`` gives the factor of an exit from the collective.

The tests read shipped points only.
"""
from __future__ import annotations

import pytest

from helpers import MODELS, PRODUCTS_DIR, SCHEMA_POINTS, read_points

PRODUCTS = sorted(MODELS)

# (cell, column, type, neutral value of the schema)
CELLS = [
    ("change_m", "change_m", int, 0),
    ("prem_freq_next", "prem_freq_next", str, "-"),
    ("prem_adj_m", "prem_adj_m", int, 0),
    ("prem_adj_factor_agreed", "prem_adj_factor", float, 1.0),
    ("nv_m", "nv_m", int, 0),
    ("nv_sum", "nv_sum", float, 0.0),
    ("reinstate_m", "reinstate_m", int, 0),
    ("topup_amount", "topup_amount", float, 0.0),
    ("wd_amount", "wd_amount", float, 0.0),
    ("transfer_in_m", "transfer_in_m", int, 0),
    ("transfer_in_amount", "transfer_in_amount", float, 0.0),
    ("transfer_out_m", "transfer_out_m", int, 0),
    ("transfer_allowed", "transfer_allowed", int, 1),
    ("dyn_end_m", "dyn_end_m", int, 0),
    ("increment_basis", "increment_basis", str, "inception"),
]
CELL_NAMES = [cell for cell, _column, _type, _neutral in CELLS]

# The products' read cells of the same names, overrides of the core's.
OVERRIDES = {
    "kapitallebensversicherung": {"change_m", "prem_adj_m", "reinstate_m", "topup_amount",
                                  "wd_amount", "dyn_end_m", "increment_basis"},
    "fondsgebundene_rentenversicherung": {"topup_amount", "wd_amount"},
}


def event_point(product, columns, rows):
    """The schema point of the product that carries the agreed events: the first with a
    transfer in."""
    return next(point_id for point_id in SCHEMA_POINTS[product]
                if rows[point_id][columns.index("transfer_in_m")] != "0")


@pytest.mark.parametrize("product", PRODUCTS)
@pytest.mark.parametrize("cell, column, kind, neutral", CELLS, ids=CELL_NAMES)
def test_a_read_cell_gives_its_column(product, cell, column, kind, neutral, product_models):
    model = product_models(product)
    columns, rows = read_points(PRODUCTS_DIR / product)
    seen_neutral = False
    for point_id, fields in rows.items():
        value = getattr(model.Projection[point_id], cell)()
        expected = kind(fields[columns.index(column)])
        assert type(value) is kind, (point_id, cell)
        assert value == expected, (point_id, cell)
        if expected == neutral:
            seen_neutral = True
            assert value == neutral, (point_id, cell)
    assert seen_neutral, cell
    point_id = event_point(product, columns, rows)
    value = getattr(model.Projection[point_id], cell)()
    assert value == kind(rows[point_id][columns.index(column)]), (point_id, cell)


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_event_point_states_events_the_cells_give(product, product_models):
    """The schema point of the agreed events gives a value other than the neutral one in the
    cells of the event months and of the payments, so the read cells are seen to read."""
    model = product_models(product)
    columns, rows = read_points(PRODUCTS_DIR / product)
    item = model.Projection[event_point(product, columns, rows)]
    for cell in ("prem_adj_m", "prem_adj_factor_agreed", "nv_m", "transfer_in_m",
                 "transfer_in_amount", "transfer_out_m", "transfer_allowed", "dyn_end_m"):
        neutral = next(n for c, _col, _k, n in CELLS if c == cell)
        assert getattr(item, cell)() != neutral, cell


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_products_own_read_cells_override_the_core_s(product, product_models):
    model = product_models(product)
    for cell in CELL_NAMES:
        product_cell = model.Projection.cells[cell]
        core_cell = model.CoreProjection.cells[cell]
        if cell in OVERRIDES.get(product, ()):
            assert not product_cell._is_derived(), (product, cell)
        else:
            assert product_cell._is_derived(), (product, cell)
            assert product_cell.formula is core_cell.formula, (product, cell)


def test_klv_s_agreed_factor_is_the_column_beside_its_own_factor(product_models):
    product = "kapitallebensversicherung"
    model = product_models(product)
    columns, rows = read_points(PRODUCTS_DIR / product)
    assert model.Projection.cells["prem_adj_factor_agreed"]._is_derived()
    for point_id, fields in rows.items():
        item = model.Projection[point_id]
        column = float(fields[columns.index("prem_adj_factor")])
        assert item.prem_adj_factor_agreed() == column, point_id
        if item.collective_exit_year() >= 0:
            assert item.prem_adj_factor() == item.collective_exit_factor(), point_id
        else:
            assert item.prem_adj_factor() == column, point_id
