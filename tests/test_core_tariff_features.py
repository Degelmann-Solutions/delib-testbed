"""The read cells of the tariff features in the core (``docs/core.md``, "The tariff features").

The core's ``Projection`` reads seven columns of the schema that a tariff's rules ask about
in cells of their name: ``sales_channel()``, ``is_net_tariff()`` (the column ``net_tariff``),
``is_kollektiv()`` (``tariff_tier``), ``rating_age_shift()``, ``manual_adj_pp_init()``,
``special_terms_key()`` (``special_terms_id``) and ``coinsurance_share()``.

- On every shipped point of every product each cell gives what the point's column states,
  typed as the cell types it; the Kapitallebensversicherung inherits six of them and keeps
  its own ``manual_adj_pp_init``, which refuses a correction off an anniversary.
- Each cell reads its column: in a scratch copy of the Kapitallebensversicherung and of the
  Risikolebensversicherung one shipped point states another value the schema accepts in the
  cell's column, and the cell gives that value on the point and what it gives as shipped on
  a point the copy left as it was.

The values are settings of this test; the copies change shipped points only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

KLV = "kapitallebensversicherung"
RLV = "risikolebensversicherung"

# cell -> (column, how the cell types the column's value, another value as text, the point
# of the scratch copy that states it)
CELLS = {
    "sales_channel": ("sales_channel", str, "makler", 1),
    "is_net_tariff": ("net_tariff", lambda v: int(v) == 1, "1", 2),
    "is_kollektiv": ("tariff_tier", lambda v: v == "kollektiv", "kollektiv", 3),
    "rating_age_shift": ("rating_age_shift", int, "2", 4),
    "manual_adj_pp_init": ("manual_adj_pp_init", float, "-25.0", 20),
    "special_terms_key": ("special_terms_id", str, "sonder_a", 5),
    "coinsurance_share": ("coinsurance_share", float, "0.5", 6),
}
UNCHANGED = 7
INHERITED = {cell for cell in CELLS if cell != "manual_adj_pp_init"}


@pytest.mark.parametrize("product", sorted(MODELS))
def test_every_cell_gives_the_column_of_every_shipped_point(product, product_models):
    model = product_models(product)
    table = model.Data.model_point_table_dict()
    for point_id, row in table.items():
        if point_id in model.Data.model_point_refused():
            continue
        item = model.Projection[point_id]
        for cell, (column, typed, _value, _point) in CELLS.items():
            got = item.cells[cell]()
            assert got == typed(row[column]), (point_id, cell)
            assert type(got) is type(typed(row[column])), (point_id, cell)


def test_the_kapitallebensversicherung_inherits_the_cells_that_compute_the_same(product_models):
    model = product_models(KLV)
    for cell in CELLS:
        own = model.Projection.cells[cell]
        core = model.CoreProjection.cells[cell]
        if cell in INHERITED:
            assert own._is_derived() and own.formula is core.formula, cell
        else:
            assert own._is_defined() and "Override reason:" in (own.doc or ""), cell


@pytest.fixture(scope="module")
def copies(tmp_path_factory):
    """``{product: model}``: a scratch copy of KLV and of RLV, each cell's column changed on
    its point."""
    base = tmp_path_factory.mktemp("features")
    models = {}
    for product in (KLV, RLV):
        folder = product_copy(base, product)
        for column, _typed, value, point in CELLS.values():
            edit_point(folder, point, **{column: value})
        models[product] = mx.read_model(folder / MODELS[product], name=f"Features{product[:3]}")
    yield models
    for model in models.values():
        model.close()


@pytest.mark.parametrize("product", [KLV, RLV])
@pytest.mark.parametrize("cell", sorted(CELLS))
def test_the_cell_reads_its_column(copies, product_models, product, cell):
    column, typed, value, point = CELLS[cell]
    copy, shipped = copies[product].Projection, product_models(product).Projection
    assert copy[point].cells[cell]() == typed(value)
    assert shipped[point].cells[cell]() != typed(value)
    assert copy[UNCHANGED].cells[cell]() == shipped[UNCHANGED].cells[cell]()
