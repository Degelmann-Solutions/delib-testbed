"""The contract and its slices (``docs/core.md``, "The contract and its slices").

- The read cells of the slice: on every shipped point of every product ``contract_id()``,
  ``slice_no()`` and ``slice_kind()`` give the point's columns as the file writes them, and
  ``is_stamm_slice()`` is whether the point's slice is of the kind ``stamm``.

The tests read shipped points only.
"""
from __future__ import annotations

import pytest

from helpers import MODELS, PRODUCTS_DIR, read_points

PRODUCTS = sorted(MODELS)


def table_text(product):
    """The shipped model point table of a product as text: ``{point_id: {column: field}}``."""
    columns, rows = read_points(PRODUCTS_DIR / product)
    return {point_id: dict(zip(columns, fields)) for point_id, fields in rows.items()}


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_read_cells_of_the_slice_give_the_columns(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        assert item.contract_id() == row["contract_id"]
        assert item.slice_no() == int(row["slice_no"])
        assert item.slice_kind() == row["slice_kind"]
        assert item.is_stamm_slice() is (row["slice_kind"] == "stamm")
