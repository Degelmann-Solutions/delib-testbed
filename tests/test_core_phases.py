"""The status and the phases of a contract (``docs/core.md``, "The status and the phases").

- The read cells ``prem_status()`` and ``claim_status()`` give the columns of their names
  on every shipped point of every product, also in BU and Pflege, whose ``claim_status``
  checks the column against the states they compute.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import pytest

from helpers import MODELS, PRODUCTS_DIR, read_points


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cells_give_the_status_columns(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        assert item.prem_status() == fields[columns.index("prem_status")], (product, point_id)
        assert item.claim_status() == fields[columns.index("claim_status")], (product, point_id)
