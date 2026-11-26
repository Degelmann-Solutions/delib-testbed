"""The keys a value or a row is given by: the tariff and the tariff generation
(``docs/core.md``, "The parameter files", "Values per tariff and generation").

- The core's read cells ``tariff_id()`` and ``tariff_generation()`` give, for every shipped
  point of every product, the text the model point table states in the column, also where
  the typed read of the table holds the generation as a number.
- Without a file ``param_keyed.csv`` no product has a value per tariff or generation, and
  the ``Projection``'s ``param`` gives every item of every layer the value of ``data.param``.
- In a scratch copy of RLV a row of ``param_keyed.csv`` gives its value to the points of its
  tariff, its generation or both and leaves every other point at the value of the tariff
  type; the row of the pair holds before a row for the tariff or for the generation.
- Every ``Projection`` of the core and of the ten products reads its parameters through its
  ``param("<item>")``, none through ``data.param``, so a row acts on a product's own cell
  too: RLV's claim expense of a point of the row's tariff.
- The loader refuses a file with other columns, a key outside its list, a row with ``-`` in
  both keys, an item of the core file, an item of no layer of the tariff type, a value that
  is no number, an item twice for one pair, and a row for a tariff beside one for a
  generation without the row of the pair, each with a ``ValueError`` naming the file.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import CORE_MODEL, MODELS, PRODUCTS_DIR, product_copy, read_points

RLV = "risikolebensversicherung"
KEYED_HEADER = "tariff_id,tariff_generation,item,value,basis,provenance\n"
# Two shipped points of RLV: point 1 of the neutral tariff and generation, and schema
# point 15, the point of the keys group, of another tariff and generation.
NEUTRAL_POINT, OTHER_POINT = 1, 15


def write_keyed(folder, *rows: str, header: str = KEYED_HEADER) -> None:
    """Write ``param_keyed.csv`` into a scratch copy of a product folder, one line per row."""
    (folder / "param_keyed.csv").write_text(
        header + "".join(f"{row},Setzung,[std] test fixture\n" for row in rows),
        encoding="utf-8")


def keyed_error(folder, name: str) -> str:
    """The text of the loader's error on ``param_keyed()`` in a scratch copy of RLV."""
    copy = mx.read_model(folder / MODELS[RLV], name=name)
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.param_keyed()
    finally:
        copy.close()
    return str(raised.value)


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


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_the_file_param_gives_the_value_of_the_tariff_type(product, product_models):
    model = product_models(product)
    assert not model.Data.param_keyed_path().exists()
    assert model.Data.param_keyed() == {}
    item = model.Projection[NEUTRAL_POINT]
    for layer in model.Data.param_layers().values():
        for name, value in layer.items():
            assert item.param(name) == value and type(item.param(name)) is type(value), name


def test_the_shipped_keys_of_the_two_points():
    columns, rows = read_points(PRODUCTS_DIR / RLV)
    keys = {point: (rows[point][columns.index("tariff_id")],
                    rows[point][columns.index("tariff_generation")])
            for point in (NEUTRAL_POINT, OTHER_POINT)}
    assert keys == {NEUTRAL_POINT: ("risiko_konstant", "2025"),
                    OTHER_POINT: ("risiko_linear", "2017")}


@pytest.mark.parametrize("rows, other", [
    (["risiko_linear,-,unisex_mix_male,0.25"], 0.25),
    (["-,2017,unisex_mix_male,0.25"], 0.25),
    (["risiko_linear,-,unisex_mix_male,0.25", "-,2017,unisex_mix_male,0.75",
      "risiko_linear,2017,unisex_mix_male,0.125"], 0.125),
    (["risiko_konstant,2017,unisex_mix_male,0.25"], None),
    (["risiko_tilgungsplan,-,unisex_mix_male,0.25"], None),
], ids=["tariff", "generation", "pair_first", "pair_of_neither", "another_tariff"])
def test_a_row_gives_its_value_to_the_points_it_names(tmp_path, product_models, rows, other):
    shipped = product_models(RLV).Data.param("unisex_mix_male")
    folder = product_copy(tmp_path, RLV)
    write_keyed(folder, *rows)
    copy = mx.read_model(folder / MODELS[RLV], name="KeyedProbe")
    try:
        assert copy.Projection[NEUTRAL_POINT].param("unisex_mix_male") == shipped
        assert copy.Projection[NEUTRAL_POINT].unisex_mix_male() == shipped
        expected = shipped if other is None else other
        assert copy.Projection[OTHER_POINT].param("unisex_mix_male") == expected
        assert copy.Projection[OTHER_POINT].unisex_mix_male() == expected
        assert copy.Data.param("unisex_mix_male") == shipped
        assert copy.Projection[OTHER_POINT].param("check_tol") == 1e-08
    finally:
        copy.close()


def test_a_value_keeps_its_notation(tmp_path):
    folder = product_copy(tmp_path, RLV)
    write_keyed(folder, "risiko_linear,-,expense_claim_pp_once,300")
    copy = mx.read_model(folder / MODELS[RLV], name="KeyedIntProbe")
    try:
        value = copy.Projection[OTHER_POINT].param("expense_claim_pp_once")
        assert value == 300 and type(value) is int
        assert copy.Data.param_keyed() == {
            "expense_claim_pp_once": {("risiko_linear", "-"): 300}}
    finally:
        copy.close()


@pytest.mark.parametrize("rows, header, words", [
    (["risiko_linear,-,unisex_mix_male,0.25"],
     "tariff,tariff_generation,item,value,basis,provenance\n", "has the columns"),
    (["gemischt,-,unisex_mix_male,0.25"], KEYED_HEADER, "has the tariff_id 'gemischt'"),
    (["-,2026,unisex_mix_male,0.25"], KEYED_HEADER, "has the tariff_generation '2026'"),
    (["-,-,unisex_mix_male,0.25"], KEYED_HEADER, "every tariff and every generation"),
    (["risiko_linear,-,check_tol,1e-6"], KEYED_HEADER, "is a core item of"),
    (["risiko_linear,-,dav2008t_proxy_m_a,0.001"], KEYED_HEADER, "is a tables item of"),
    (["risiko_linear,-,probe_item,1.0"], KEYED_HEADER, "stands in no file of the tariff type"),
    (["risiko_linear,-,unisex_mix_male,abc"], KEYED_HEADER, "has the value 'abc'"),
    (["risiko_linear,-,unisex_mix_male, "], KEYED_HEADER, "has no value in"),
    ([" risiko_linear,-,unisex_mix_male,0.25"], KEYED_HEADER, "has the tariff_id"),
    (["risiko_linear,-, unisex_mix_male,0.25"], KEYED_HEADER, "padded with whitespace"),
    (["risiko_linear,-,unisex_mix_male,0.25", "risiko_linear,-,unisex_mix_male,0.5"],
     KEYED_HEADER, "stands twice for tariff_id 'risiko_linear'"),
    (["risiko_linear,-,unisex_mix_male,0.25", "-,2017,unisex_mix_male,0.5"],
     KEYED_HEADER, "none for the pair"),
], ids=["columns", "tariff", "generation", "both_every", "core_item", "tables_item",
        "no_layer", "no_number", "no_value", "padded_key", "padded_item", "twice", "no_pair"])
def test_the_loader_refuses_a_broken_file(tmp_path, rows, header, words):
    folder = product_copy(tmp_path, RLV)
    write_keyed(folder, *rows, header=header)
    message = keyed_error(folder, "KeyedBrokenProbe")
    assert "ValueError" in message or "param_keyed.csv" in message
    assert words in message, message
    assert str(folder / "param_keyed.csv") in message


def test_every_projection_reads_its_parameters_through_its_param():
    paths = [CORE_MODEL / "Projection" / "__init__.py",
             *(PRODUCTS_DIR / product / model / "Projection" / "__init__.py"
               for product, model in MODELS.items())]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert 'data.param("' not in text, path
        assert path.parent.parent.name == "Core" or 'param("' in text, path


def test_a_row_acts_on_a_cell_of_the_product(tmp_path, product_models):
    shipped = product_models(RLV).Projection
    folder = product_copy(tmp_path, RLV)
    write_keyed(folder, "risiko_linear,-,expense_claim_pp_once,500.0")
    copy = mx.read_model(folder / MODELS[RLV], name="KeyedCellProbe")
    try:
        for t in range(12):
            deaths = copy.Projection[OTHER_POINT].pols_death(t)
            assert deaths == shipped[OTHER_POINT].pols_death(t) > 0.0
            assert copy.Projection[OTHER_POINT].expenses_claim(t) == 500.0 * deaths
            assert (copy.Projection[NEUTRAL_POINT].expenses_claim(t)
                    == shipped[NEUTRAL_POINT].expenses_claim(t))
    finally:
        copy.close()
