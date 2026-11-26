"""The keys a value or a row is given by: the tariff and the tariff generation
(``docs/core.md``, "The parameter files", "Values per tariff and generation").

- The core's read cells ``tariff_id()`` and ``tariff_generation()`` give, for every shipped
  point of every product, the text the model point table states in the column, also where
  the typed read of the table holds the generation as a number.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import pytest

from helpers import MODELS, PRODUCTS_DIR, read_points


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_read_cells_give_the_text_the_point_states(product, product_models):
    columns, rows = read_points(PRODUCTS_DIR / product)
    projection = product_models(product).Projection
    for point_id, fields in rows.items():
        item = projection[point_id]
        for column in ("tariff_id", "tariff_generation"):
            value = getattr(item, column)()
            assert type(value) is str and value == fields[columns.index(column)], (
                product, point_id, column)
