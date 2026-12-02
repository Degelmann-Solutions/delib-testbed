"""The keys a value or a row is given by: the tariff and the tariff generation
(``docs/core.md``, "The parameter files", "Values per tariff and generation").

- The core's read cells ``tariff_id()`` and ``tariff_generation()`` give, for every shipped
  point of every product, the text the model point table states in the column, also where
  the typed read of the table holds the generation as a number.
- Without a file ``param_keyed.csv`` a product has no value per tariff or generation, and
  where the file holds no row for a point's keys the ``Projection``'s ``param`` gives every
  item of every layer the value of ``data.param``; where it holds one (KLV's rows per
  generation), the value of the row of the pair, then of the tariff, then of the generation.
- In a scratch copy of RLV a row of ``param_keyed.csv`` gives its value to the points of its
  tariff, its generation or both and leaves every other point at the value of the tariff
  type; the row of the pair holds before a row for the tariff or for the generation.
- Every ``Projection`` of the core and of the ten products reads its parameters through its
  ``param("<item>")``, none through ``data.param``, so a row acts on a product's own cell
  too: RLV's claim expense of a point of the row's tariff.
- A table keyed by the year of issue or the policy year may carry the column
  ``tariff_generation``: in a scratch copy, a generation's own rows replace the rows of
  every generation of their keys for the points of that generation, in RLV's lapse rates
  and Sofort's *Höchstrechnungszins*; the loader and the dict cell of every generation
  read the rows of every generation, and a file whose rows are all of every generation
  reads as the file without the column. ``table_generations`` refuses a generation outside
  the list, a file without rows of every generation, a key twice in one generation and a
  key of a generation that no row of every generation has. The tables that may carry rows
  of a generation are those whose loader has the cells ``<table>_generations`` and
  ``<table>_dict_of`` in the product's ``Data``. The shipped ones carry rows of a generation
  where a rule gave them (BU's inception and claim-duration tables, FRV's cost table,
  Pflege's benefit scale): ``<table>_generations`` gives exactly the generations of the
  file's rows, the rows of every generation read as the table without them, and each such
  generation reads the keys of every generation, at least one at a value of its own. Every
  other shipped one carries none, and every lookup of such a table reads it through
  ``<table>_dict_of``, none through ``<table>_dict()``.
  A table keyed by the generation itself, KLV's ``deckrv_table.csv``, is not one of them.
- The loader refuses a file with other columns, a key outside its list, a row with ``-`` in
  both keys, an item of the core file, an item of no layer of the tariff type, a value that
  is no number, an item twice for one pair, and a row for a tariff beside one for a
  generation without the row of the pair, each with a ``ValueError`` naming the file.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import csv
import io

import modelx as mx
import pytest

from helpers import CORE_MODEL, MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

RLV = "risikolebensversicherung"
KEYED_HEADER = "tariff_id,tariff_generation,item,value,basis,provenance\n"
# Two shipped points of RLV: point 1 of the neutral tariff and generation, and schema
# point 15, the point of the keys group, of another tariff. Both carry the generation of
# their issue year, the neutral 2025 (decision of the owner, 2026-11-27); a scratch copy
# that needs a point of another generation gives point 15 the generation 2017.
NEUTRAL_POINT, OTHER_POINT = 1, 15
OTHER_GENERATION = "2017"


def give_other_point_another_generation(folder) -> None:
    """Give ``OTHER_POINT`` of a scratch copy the generation ``OTHER_GENERATION``."""
    edit_point(folder, OTHER_POINT, tariff_generation=OTHER_GENERATION)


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
    keyed = model.Data.param_keyed()
    if not model.Data.param_keyed_path().exists():
        assert keyed == {}
    item = model.Projection[NEUTRAL_POINT]
    keys = ((item.tariff_id(), item.tariff_generation()), (item.tariff_id(), "-"),
            ("-", item.tariff_generation()))
    for layer in model.Data.param_layers().values():
        for name, value in layer.items():
            rows = keyed.get(name, {})
            value = next((rows[key] for key in keys if key in rows), value)
            assert item.param(name) == value and type(item.param(name)) is type(value), name


def test_the_shipped_keys_of_the_two_points():
    columns, rows = read_points(PRODUCTS_DIR / RLV)
    keys = {point: (rows[point][columns.index("tariff_id")],
                    rows[point][columns.index("tariff_generation")])
            for point in (NEUTRAL_POINT, OTHER_POINT)}
    assert keys == {NEUTRAL_POINT: ("risiko_konstant", "2025"),
                    OTHER_POINT: ("risiko_linear", "2025")}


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
    give_other_point_another_generation(folder)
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


def add_generation_rows(path, own: list[list[str]]) -> None:
    """Give the table file ``path`` of a scratch copy the column ``tariff_generation``, first,
    with ``-`` on every row it had, and append the rows ``own``, each with its generation
    first."""
    rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8"))))
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["tariff_generation", *rows[0]])
    writer.writerows(["-", *row] for row in rows[1:])
    writer.writerows(own)
    path.write_text(out.getvalue(), encoding="utf-8")


def test_a_generation_has_its_own_lapse_rates(tmp_path, product_models):
    shipped = product_models(RLV)
    folder = product_copy(tmp_path, RLV)
    give_other_point_another_generation(folder)
    add_generation_rows(folder / "lapse_table.csv",
                        [["2017", "1", "0.5", "fixture"], ["2017", "3", "0.25", "fixture"]])
    copy = mx.read_model(folder / MODELS[RLV], name="GenerationLapseProbe")
    try:
        data = copy.Data
        assert data.lapse_table_generations() == ("2017",)
        assert data.lapse_table().equals(shipped.Data.lapse_table())
        assert data.lapse_table_dict() == shipped.Data.lapse_table_dict()
        assert data.lapse_table_dict_of("-") == shipped.Data.lapse_table_dict()
        own = data.lapse_table_dict_of("2017")["lapse_rate"]
        assert own == {**shipped.Data.lapse_table_dict()["lapse_rate"], 1: 0.5, 3: 0.25}
        other, neutral = copy.Projection[OTHER_POINT], copy.Projection[NEUTRAL_POINT]
        start = other.t_start()
        for t in range(start, start + 48):
            year = other.policy_year(t)
            rate = {1: 0.5, 3: 0.25}.get(year, shipped.Projection[OTHER_POINT].lapse_rate_base(t))
            assert other.lapse_rate_base(t) == rate, t
            assert neutral.lapse_rate_base(t) == shipped.Projection[NEUTRAL_POINT].lapse_rate_base(t)
    finally:
        copy.close()


def test_a_table_of_rows_of_every_generation_reads_as_without_the_column(tmp_path,
                                                                         product_models):
    shipped = product_models(RLV)
    folder = product_copy(tmp_path, RLV)
    add_generation_rows(folder / "lapse_table.csv", [])
    copy = mx.read_model(folder / MODELS[RLV], name="GenerationNoneProbe")
    try:
        assert copy.Data.lapse_table_generations() == ()
        assert copy.Data.lapse_table().equals(shipped.Data.lapse_table())
        assert copy.Data.lapse_table_dict_of("-") == shipped.Data.lapse_table_dict()
        assert [copy.Projection[OTHER_POINT].lapse_rate_base(t) for t in range(24)] == [
            shipped.Projection[OTHER_POINT].lapse_rate_base(t) for t in range(24)]
    finally:
        copy.close()


def generation_tables(data):
    """The tables keyed by the year of issue or the policy year that may carry rows per
    generation, in a product's ``Data``: those that have the cells ``<table>_generations()``
    and ``<table>_dict_of(generation)`` (docs/core.md, "Values per tariff and generation")
    and whose file the product names, the Reference ``<table>_file`` (``_table`` dropped)."""
    tables = []
    for name in data.cells:
        table = name[:-len("_generations")]
        file = (table[:-len("_table")] if table.endswith("_table") else table) + "_file"
        if (name.endswith("_generations") and f"{table}_dict_of" in data.cells
                and f"{table}_dict" in data.cells and file in data.refs):
            tables.append(table)
    return sorted(tables)


# Tables that can carry rows of a generation by product, at least: those the block of the
# generation tables made such tables (docs/vorbau.md, "Block 14"); ``generation_tables``
# finds them with the others in each product's Data.
GENERATION_TABLES = {
    "basisrente": ("charge_table", "rentenfaktor_table"),
    "berufsunfaehigkeit": ("inception_table", "claim_duration_table", "occupation_table"),
    "fondsgebundene_rentenversicherung": ("charge_table", "rentenfaktor_table"),
    "klassische_rentenversicherung": ("charge_table", "rentenfaktor_table", "decl_rate_table"),
    "pflegerentenversicherung": ("incidence_table", "care_table", "benefit_scale_table"),
}


@pytest.mark.parametrize("product", sorted(GENERATION_TABLES))
def test_the_tables_of_the_block_can_carry_rows_of_a_generation(product, product_models):
    assert set(GENERATION_TABLES[product]) <= set(generation_tables(product_models(product).Data))


def file_generations(data, table) -> tuple:
    """The generations the rows of the shipped file of ``table`` name in their column
    ``tariff_generation``, ``-`` dropped, in order; ``()`` for a file without the column."""
    file = (table[:-len("_table")] if table.endswith("_table") else table) + "_file"
    with (data.input_dir() / getattr(data, file)).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return tuple(sorted({row.get("tariff_generation", "-") for row in rows} - {"-"}))


# The tables whose rules gave them rows of a generation: BU's inception and reactivation
# rates of the Verbandstafel 1990 (1994) and of DAV 2021 I (2022 and 2025), FRV's acquisition
# charge of 40 per mille (2000 to 2013), Pflege's Leistungsstaffel (1994 to 2015).
SHIPPED_GENERATION_ROWS = {
    ("berufsunfaehigkeit", "inception_table"),
    ("berufsunfaehigkeit", "claim_duration_table"),
    ("fondsgebundene_rentenversicherung", "charge_table"),
    ("pflegerentenversicherung", "benefit_scale_table"),
}


@pytest.mark.parametrize("product", sorted(MODELS))
def test_no_shipped_table_has_rows_of_a_generation(product, product_models):
    data = product_models(product).Data
    assert generation_tables(data), product
    for table in generation_tables(data):
        generations = getattr(data, f"{table}_generations")()
        shared = getattr(data, f"{table}_dict")()
        assert getattr(data, f"{table}_dict_of")("-") == shared
        assert generations == file_generations(data, table), (product, table)
        assert bool(generations) == ((product, table) in SHIPPED_GENERATION_ROWS), (
            product, table)
        for generation in generations:
            own = getattr(data, f"{table}_dict_of")(generation)
            assert own.keys() == shared.keys(), (product, table, generation)
            for column in shared:
                assert own[column].keys() == shared[column].keys(), (product, table, column)
            assert any(own[column] != shared[column] for column in shared
                       if column != "provenance"), (product, table, generation)


def test_a_generation_has_its_own_hoechstrechnungszins(tmp_path, product_models):
    sofort = "sofortrente"
    shipped = product_models(sofort)
    folder = product_copy(tmp_path, sofort)
    give_other_point_another_generation(folder)
    add_generation_rows(folder / "hoechstrechnungszins_table.csv",
                        [["2017", "2025", "9999", "0.005", "fixture"]])
    copy = mx.read_model(folder / MODELS[sofort], name="GenerationBandProbe")
    try:
        assert copy.Data.hoechstrechnungszins_table_generations() == ("2017",)
        assert copy.Projection[OTHER_POINT].issue_year() == 2027
        assert copy.Projection[OTHER_POINT].hoechstrechnungszins() == 0.005
        assert (copy.Projection[NEUTRAL_POINT].hoechstrechnungszins()
                == shipped.Projection[NEUTRAL_POINT].hoechstrechnungszins())
    finally:
        copy.close()


@pytest.mark.parametrize("own, words", [
    ([["2026", "1", "0.5", "fixture"]], "has the tariff_generation '2026'"),
    ([["2017", "1", "0.5", "fixture"], ["2017", "1", "0.4", "fixture"]], "twice"),
    ([["2017", "99", "0.5", "fixture"]], "which no row of every generation has"),
], ids=["generation", "twice", "new_key"])
def test_table_generations_refuses_a_broken_table(tmp_path, own, words):
    folder = product_copy(tmp_path, RLV)
    add_generation_rows(folder / "lapse_table.csv", own)
    copy = mx.read_model(folder / MODELS[RLV], name="GenerationBrokenProbe")
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.lapse_table_generations()
    finally:
        copy.close()
    assert words in str(raised.value) and "lapse_table.csv" in str(raised.value)


def test_table_generations_refuses_a_table_without_rows_of_every_generation(tmp_path):
    folder = product_copy(tmp_path, RLV)
    path = folder / "lapse_table.csv"
    add_generation_rows(path, [])
    path.write_text(path.read_text(encoding="utf-8").replace("\n-,", "\n2017,"),
                    encoding="utf-8")
    copy = mx.read_model(folder / MODELS[RLV], name="GenerationNoCommonProbe")
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.lapse_table_generations()
    finally:
        copy.close()
    assert "no rows of every generation" in str(raised.value)



@pytest.mark.parametrize("product", sorted(MODELS))
def test_every_lookup_of_such_a_table_reads_the_rows_of_the_generation(product, product_models):
    tables = generation_tables(product_models(product).Data)
    sources = [CORE_MODEL / "Projection" / "__init__.py",
               PRODUCTS_DIR / product / MODELS[product] / "Projection" / "__init__.py"]
    for path in sources:
        text = path.read_text(encoding="utf-8")
        for table in tables:
            assert f"data.{table}_dict()" not in text, (path, table)
