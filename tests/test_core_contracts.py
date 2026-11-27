"""The contract and its slices (``docs/core.md``, "The contract and its slices").

- The read cells of the slice: on every shipped point of every product ``contract_id()``,
  ``slice_no()`` and ``slice_kind()`` give the point's columns as the file writes them, and
  ``is_stamm_slice()`` is whether the point's slice is of the kind ``stamm``.
- The slices of a contract: on every shipped point ``data.contract_points()`` names the
  lines of the table that state the point's ``contract_id``, and ``contract_slices()``
  groups them by ``slice_no`` in ascending order, the rows of a slice in the table's order;
  every slice of a contract reads the same slices.
- A contract of one slice computes as today: on every shipped point whose contract has one
  slice the count is 1, the *Stammscheibe* is the point's slice, and the sums are the
  point's own columns, bit for bit, ``contract_sum_assured()`` the point's
  ``sum_assured()``; the value of the slice in a column is the point's.
- A contract of several slices: every product ships one at least, the stamm slice of a
  point and a ``dynamik`` slice of a schema point, but a product whose formulas read the
  columns of the slice, which a scratch copy gives one (``several_slices``); its count is the
  number of its slices,
  its *Stammscheibe* the slice of the kind ``stamm``, and its sums add the columns of the
  slices in the order of ``slice_no``, the same on every slice.
- The books of a slice: Basis' points 6 and 14, one policy split into its paying and its
  premium-free cohort, are one slice; its sums take the value of the slice once, and a
  column in which the books differ has no value of the slice.
- No slice knows the computation of another: the cells of a contract evaluated on a point
  create no ``Projection`` item of another slice.

The tests read shipped points and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import (CARRIED_COLUMNS, MODELS, OLD_POINTS, PRODUCTS_DIR, edit_point, product_copy,
                     raised_value_error, read_points)

PRODUCTS = sorted(MODELS)


def table_text(product, folder=None):
    """The shipped model point table of a product as text: ``{point_id: {column: field}}``;
    with ``folder`` the table of that scratch copy."""
    columns, rows = read_points(folder or PRODUCTS_DIR / product)
    return {point_id: dict(zip(columns, fields)) for point_id, fields in rows.items()}


def several_slices(tmp_path, product):
    """The folder of a product with a contract of several slices: the product as shipped,
    or, where its formulas read the columns of the slice (``helpers.CARRIED_COLUMNS``) and its
    schema point of the group contract and slices is therefore a book of the slice of its point
    of descent (docs/core.md, "The contract and its slices", rule 6), a scratch copy in which
    that schema point is the slice 2 ``dynamik`` of the contract again."""
    if any(len(slices) > 1 for slices in contracts_of(table_text(product)).values()):
        return PRODUCTS_DIR / product
    assert {"contract_id", "slice_no", "slice_kind"} <= set(CARRIED_COLUMNS[product])
    folder = product_copy(tmp_path, product)
    edit_point(folder, OLD_POINTS[product] + 2, slice_no="2", slice_kind="dynamik")
    return folder


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_read_cells_of_the_slice_give_the_columns(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        assert item.contract_id() == row["contract_id"]
        assert item.slice_no() == int(row["slice_no"])
        assert item.slice_kind() == row["slice_kind"]
        assert item.is_stamm_slice() is (row["slice_kind"] == "stamm")


def contracts_of(rows):
    """``{contract_id: {slice_no: [point_id, ...]}}`` of a table as text, in the file's order."""
    contracts = {}
    for point_id, row in rows.items():
        contracts.setdefault(row["contract_id"], {}).setdefault(
            int(row["slice_no"]), []).append(point_id)
    return contracts


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_slices_of_a_contract_are_the_rows_of_its_contract_id(product, product_models):
    model = product_models(product)
    rows = table_text(product)
    contracts = contracts_of(rows)
    for point_id, row in rows.items():
        slices = contracts[row["contract_id"]]
        expected = {number: tuple(slices[number]) for number in sorted(slices)}
        assert model.Data.contract_points()[point_id] == tuple(
            p for p, r in rows.items() if r["contract_id"] == row["contract_id"])
        item = model.Projection[point_id]
        assert item.contract_slices() == expected
        assert list(item.contract_slices()) == sorted(item.contract_slices())
        assert point_id in item.contract_slices()[item.slice_no()]


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_contract_of_one_slice_computes_as_today(product, product_models):
    model = product_models(product)
    rows = table_text(product)
    contracts = contracts_of(rows)
    single = [point_id for point_id, row in rows.items()
              if len(contracts[row["contract_id"]]) == 1
              and len(contracts[row["contract_id"]][int(row["slice_no"])]) == 1]
    assert single
    for point_id in single:
        item = model.Projection[point_id]
        assert item.contract_slices() == {item.slice_no(): (point_id,)}
        assert item.contract_slice_count() == 1
        assert item.is_stamm_slice()
        assert item.contract_stamm_slice() == item.slice_no()
        point = item.model_point()
        for column in ("sum_assured", "prem_gross_level_pp"):
            total = item.contract_sum(column)
            assert type(total) is float and total.hex() == float(point[column]).hex()
        assert item.contract_sum_assured().hex() == item.sum_assured().hex()
        assert item.contract_prem_gross_level_pp().hex() == float(
            point["prem_gross_level_pp"]).hex()
        for column in ("slice_kind", "sum_assured", "prem_gross_level_pp", "pols_if_init",
                       "issue_age"):
            assert item.contract_slice_value(item.slice_no(), column) == point[column]


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_contract_of_several_slices_adds_its_slices(product, product_models, tmp_path):
    folder = several_slices(tmp_path, product)
    shipped = folder == PRODUCTS_DIR / product
    model = (product_models(product) if shipped
             else mx.read_model(folder / MODELS[product], name="SlicesProbe"))
    try:
        check_several_slices(model, table_text(product, folder))
    finally:
        if not shipped:
            model.close()


def check_several_slices(model, rows):
    several = {contract: slices for contract, slices in contracts_of(rows).items()
               if len(slices) > 1}
    assert several
    for contract, slices in several.items():
        stamm = [number for number, points in slices.items()
                 if rows[points[0]]["slice_kind"] == "stamm"]
        assert stamm == [1] and len(slices) == 2
        sums = {column: sum(float(rows[slices[number][0]][column]) for number in sorted(slices))
                for column in ("sum_assured", "prem_gross_level_pp")}
        for points in slices.values():
            for point_id in points:
                item = model.Projection[point_id]
                assert item.contract_id() == contract
                assert item.contract_slice_count() == len(slices)
                assert item.contract_stamm_slice() == 1
                assert item.is_stamm_slice() is (item.slice_no() == 1)
                assert item.contract_sum_assured() == sums["sum_assured"]
                assert item.contract_prem_gross_level_pp() == sums["prem_gross_level_pp"]
                for number, slice_points in slices.items():
                    assert item.contract_slice_value(number, "slice_kind") == rows[
                        slice_points[0]]["slice_kind"]


def test_the_books_of_a_slice_count_once(product_models):
    model = product_models("basisrente")
    rows = table_text("basisrente")
    assert rows[6]["policy_id"] == rows[14]["policy_id"] == rows[6]["contract_id"]
    assert rows[6]["contract_id"] == rows[14]["contract_id"]
    assert rows[6]["pols_if_init"] != rows[14]["pols_if_init"]
    for point_id in (6, 14):
        item = model.Projection[point_id]
        assert item.contract_slices() == {1: (6, 14)}
        assert item.contract_slice_count() == 1
        assert item.contract_stamm_slice() == 1
        assert item.contract_sum_assured() == float(rows[6]["sum_assured"])
        assert item.contract_prem_gross_level_pp() == float(rows[6]["prem_gross_level_pp"])
        assert item.contract_prem_gross_level_pp() == item.prem_gross_level_pp()
        with pytest.raises(Exception) as raised:
            item.contract_slice_value(1, "pols_if_init")
        assert raised_value_error(raised, "contract DE-BAS-0006: the rows of slice 1 state"
                                          " different values in pols_if_init")


@pytest.mark.parametrize("product", PRODUCTS)
def test_no_slice_knows_the_computation_of_another(product, tmp_path):
    """A fresh model, so that no other test has created an item of another point."""
    folder = several_slices(tmp_path, product)
    rows = table_text(product, folder)
    contracts = contracts_of(rows)
    point_id = next(point_id for point_id, row in rows.items()
                    if len(contracts[row["contract_id"]]) > 1)
    model = mx.read_model(folder / MODELS[product], name="ContractProbe")
    try:
        item = model.Projection[point_id]
        assert item.contract_slice_count() > 1
        item.contract_stamm_slice()
        item.contract_sum_assured()
        item.contract_prem_gross_level_pp()
        assert list(model.Projection.itemspaces) == [point_id]
    finally:
        model.close()
