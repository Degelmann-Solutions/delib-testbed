"""The limit of the dynamic of the Kapitallebensversicherung is the item ``dyn_min_prem_m``, not a literal.

``dyn_increase_year(k)`` raises nowhere at an anniversary after which fewer than ``dyn_min_prem_m()`` months of
premium payment remain. The item is 60 on the shipped file; a scratch copy with 120 moves the limit.
"""
from __future__ import annotations

import ast
import csv
import io

import modelx as mx

from helpers import MODELS, PRODUCTS_DIR, formula_cells, product_copy

KLV = "kapitallebensversicherung"
POINT = 21


def _item_row(folder):
    text = (folder / "param_tariff_type.csv").read_text(encoding="utf-8")
    return [r for r in csv.reader(io.StringIO(text)) if r and r[0] == "dyn_min_prem_m"]


def _years(item):
    return range(1, item.prem_term_m() // 12 + 2)


def test_the_item_is_an_int_equal_to_its_row_and_no_literal_is_left(product_models, tmp_path):
    item = product_models(KLV).Projection[POINT]
    (row,) = _item_row(product_copy(tmp_path, KLV))
    assert row[1] == "60" and row[2] == "Setzung"
    value = item.dyn_min_prem_m()
    assert type(value) is int and value == int(row[1])
    path = PRODUCTS_DIR / KLV / MODELS[KLV] / "Projection" / "__init__.py"
    (cell,) = [node for name, node in formula_cells(path) if name == "dyn_increase_year"]
    numbers = {n.value for n in ast.walk(cell) if isinstance(n, ast.Constant)
               and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)}
    assert numbers <= {0, 1, 3, 12}, numbers


def test_the_limit_holds_at_60_and_moves_with_the_item(product_models, tmp_path):
    shipped = product_models(KLV).Projection[POINT]
    assert shipped.dyn_rate() > 0
    limit = shipped.dyn_min_prem_m()
    raised = [k for k in _years(shipped) if shipped.dyn_increase_year(k)]
    assert raised
    for k in _years(shipped):
        if shipped.prem_term_m() - 12 * k < limit:
            assert shipped.dyn_increase_year(k) is False, k

    folder = product_copy(tmp_path, KLV)
    path = folder / "param_tariff_type.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("dyn_min_prem_m,60,", "dyn_min_prem_m,120,"),
                    encoding="utf-8")
    model = mx.read_model(folder / MODELS[KLV], name="DynMinPremProbe")
    try:
        item = model.Projection[POINT]
        assert item.dyn_min_prem_m() == 120
        for k in _years(item):
            if item.prem_term_m() - 12 * k < 120:
                assert item.dyn_increase_year(k) is False, k
        raised_120 = [k for k in _years(item) if item.dyn_increase_year(k)]
        assert set(raised_120) < set(raised)
    finally:
        model.close()
