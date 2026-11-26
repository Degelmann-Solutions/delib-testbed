"""The surplus in streams (``docs/core.md``, "The surplus streams").

- The read cells: on every shipped point of every product ``surplus_use()`` and
  ``surplus_group()`` give the point's columns as the file writes them.
- Three streams, each its rate times its base: the interest, the risk and the cost surplus
  of a period, ``surplus_int_pp``, ``surplus_risk_pp`` and ``surplus_cost_pp``, and their
  sum ``surplus_total_pp``, which the use receives.
- The risk and the cost surplus are neutral: on every shipped point of every product their
  rates and bases are 0, and so are the streams; the total is the interest surplus, bit
  for bit.
- A rule's rate and base act on their stream alone: on the shipped points of KLV, read into
  a model of its own whose risk and cost streams have a rate and a base, each stream is
  its rate times its base and the total the sum of the three in their order.

The tests read shipped points only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, read_points

PRODUCTS = sorted(MODELS)


def table_text(product):
    """The shipped model point table of a product as text: ``{point_id: {column: field}}``."""
    columns, rows = read_points(PRODUCTS_DIR / product)
    return {point_id: dict(zip(columns, fields)) for point_id, fields in rows.items()}


def periods_of(item):
    """The periods a test reads on a point: the first and the last year of its frame."""
    start = item.k_start()
    return sorted({start, max(start, item.proj_len_y() - 1)})


def stream(item, name, k):
    """``(rate, base, stream)`` of one stream of a point in period k."""
    return (getattr(item, f"surplus_{name}_rate")(k),
            getattr(item, f"surplus_{name}_base_pp")(k),
            getattr(item, f"surplus_{name}_pp")(k))


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_read_cells_give_the_columns_of_the_point(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        assert item.surplus_use() == row["surplus_use"]
        assert item.surplus_group() == row["surplus_group"]
        assert type(item.surplus_group()) is str


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_risk_and_the_cost_surplus_are_neutral(product, product_models):
    model = product_models(product)
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        for k in periods_of(item):
            for name in ("risk", "cost"):
                assert stream(item, name, k) == (0.0, 0.0, 0.0)
                assert all(type(v) is float for v in stream(item, name, k))
            assert item.surplus_total_pp(k) == item.surplus_int_pp(k)
            rate, base, value = stream(item, "int", k)
            assert value == rate * base


def test_the_interest_surplus_of_the_core_is_neutral(product_models):
    for product in PRODUCTS:
        model = product_models(product)
        for point_id in read_points(PRODUCTS_DIR / product)[1]:
            item = model.Projection[point_id]
            for k in periods_of(item):
                assert stream(item, "int", k) == (0.0, 0.0, 0.0)
                assert item.surplus_total_pp(k) == 0.0


# A rule's rates and bases of the risk and the cost surplus, set for the test alone.

def _surplus_risk_rate(k):
    return 0.25


def _surplus_risk_base_pp(k):
    return 40.0 + k


def _surplus_cost_rate(k):
    return 0.125


def _surplus_cost_base_pp(k):
    return 8.0 * (k + 1)


def test_a_rate_and_a_base_act_on_their_stream_alone():
    product = "kapitallebensversicherung"
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="SurplusProbe")
    try:
        space = model.Projection
        space.surplus_risk_rate.formula = _surplus_risk_rate
        space.surplus_risk_base_pp.formula = _surplus_risk_base_pp
        space.surplus_cost_rate.formula = _surplus_cost_rate
        space.surplus_cost_base_pp.formula = _surplus_cost_base_pp
        for point_id in read_points(PRODUCTS_DIR / product)[1]:
            item = space[point_id]
            for k in periods_of(item):
                assert stream(item, "risk", k) == (0.25, 40.0 + k, 0.25 * (40.0 + k))
                assert stream(item, "cost", k) == (0.125, 8.0 * (k + 1), 0.125 * 8.0 * (k + 1))
                total = item.surplus_int_pp(k) + item.surplus_risk_pp(k) + item.surplus_cost_pp(k)
                assert item.surplus_total_pp(k) == total
                assert item.surplus_total_pp(k) == (
                    item.surplus_int_pp(k) + 0.25 * (40.0 + k) + 1.0 * (k + 1))
    finally:
        model.close()
