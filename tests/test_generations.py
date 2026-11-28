"""The tariff generations of the nine classes beside the KLV (decision of the owner, 2026-11-27).

- Every class but the KLV has a ``generation_table.csv``: one row per generation, a value of
  the shared list ``tariff_generation``, with its window of issue years (``first_issue_year``
  to ``last_issue_year``), its *Rechnungszins* and a provenance. The generations ascend, a
  generation is named by a year no later than the first of its window, and the windows follow
  one another without a gap or an overlap. The KLV keys its generations by
  ``deckrv_table.csv`` instead (``tests/test_klv_rules.py``).
- Every shipped point, schema points included, carries the generation whose window holds its
  ``issue_year``, its own ``rechnungszins`` is not above the rate of that generation, and the
  product carries the column ``tariff_generation`` (``helpers.CARRIED_COLUMNS``).
- The Sofortrente has no check of the point's rate against the *Höchstrechnungszins*: no cell
  ``check_tariff_int_rate`` and none among the runner's checks, and a scratch point in force
  since 1990 at 4 % runs with every check true.
- The Basisrente reads the rate of the point's generation from its table in
  ``generation_rechnungszins()``, a number on every shipped point, which no other formula reads:
  a scratch point given another generation gets that generation's rate and the same results.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import ast
import csv
import textwrap

import modelx as mx
import pytest

from helpers import (CARRIED_COLUMNS, CORE_MODEL, MODELS, PRODUCTS_DIR, edit_point, load_runner,
                     product_copy, read_points)

KLV = "kapitallebensversicherung"
BASIS = "basisrente"
SOFORT = "sofortrente"
CLASSES = sorted(product for product in MODELS if product != KLV)
TABLE = "generation_table.csv"
COLUMNS = ["tariff_generation", "first_issue_year", "last_issue_year", "rechnungszins",
           "provenance"]

run_baseline = load_runner()


def generations(product: str) -> dict[str, tuple[float, int, int]]:
    """The product's generations: ``{generation: (rechnungszins, first, last issue year)}``,
    in the file's order."""
    with (PRODUCTS_DIR / product / TABLE).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == COLUMNS, product
        rows = list(reader)
    assert rows, product
    for row in rows:
        assert row["provenance"].strip(), (product, row["tariff_generation"])
    return {row["tariff_generation"]: (float(row["rechnungszins"]), int(row["first_issue_year"]),
                                       int(row["last_issue_year"])) for row in rows}


def names_read(cell) -> set[str]:
    """The names and attributes a cell's formula reads, its docstring aside."""
    tree = ast.parse(textwrap.dedent(cell.formula.source))
    return ({node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
            | {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)})


def shared_list() -> set[str]:
    """The values of the shared list ``tariff_generation`` in the core's ``schema_values.csv``."""
    with (CORE_MODEL / "Data" / "schema_values.csv").open(encoding="utf-8", newline="") as handle:
        return {row[1] for row in csv.reader(handle) if row and row[0] == "tariff_generation"}


def test_every_class_but_the_klv_has_a_generation_table():
    assert sorted(p.name for p in PRODUCTS_DIR.iterdir() if (p / TABLE).is_file()) == CLASSES
    assert not (PRODUCTS_DIR / KLV / TABLE).exists()


@pytest.mark.parametrize("product", CLASSES)
def test_the_windows_follow_one_another_without_a_gap(product):
    table = generations(product)
    names = list(table)
    assert names == sorted(names, key=int) and len(set(names)) == len(names), product
    windows = [table[name][1:] for name in names]
    for name, (first, last) in zip(names, windows):
        assert int(name) <= first <= last, (product, name)
    for (_, last), (first, _) in zip(windows, windows[1:]):
        assert first == last + 1, (product, last, first)
    for name, (rate, _, _) in table.items():
        assert 0.0 < rate <= 0.04, (product, name)


@pytest.mark.parametrize("product", CLASSES)
def test_the_generations_are_values_of_the_shared_list(product):
    listed = shared_list()
    assert listed
    assert set(generations(product)) <= listed, product


@pytest.mark.parametrize("product", CLASSES)
def test_every_shipped_point_lies_in_the_window_of_its_generation(product):
    table = generations(product)
    columns, rows = read_points(PRODUCTS_DIR / product)
    year, generation = columns.index("issue_year"), columns.index("tariff_generation")
    rate = columns.index("rechnungszins")
    assert rows
    for point_id, row in rows.items():
        assert row[generation] in table, (product, point_id, row[generation])
        own_rate, first, last = table[row[generation]]
        assert first <= int(row[year]) <= last, (product, point_id, row[year])
        assert float(row[rate]) <= own_rate + 1e-12, (product, point_id, row[rate])
    assert "tariff_generation" in CARRIED_COLUMNS[product], product


def test_the_sofortrente_has_no_check_of_the_rate_against_the_cap(product_models):
    model = product_models(SOFORT)
    assert "check_tariff_int_rate" not in model.Projection.cells
    checks = run_baseline.check_names(model)
    assert checks and "check_tariff_int_rate" not in checks


def test_a_sofortrente_point_in_force_since_1990_at_4_percent_runs(tmp_path):
    """Point 10, in force since 2012, moved to an issue in 1990 at 4 %, below 2012 and above
    the cap of its year of issue, with the generation of that year."""
    folder = product_copy(tmp_path, SOFORT)
    columns, rows = read_points(folder)
    point = rows[10]
    shift = int(point[columns.index("issue_year")]) - 1990
    assert shift > 0
    edit_point(folder, 10, issue_year="1990",
               birth_year=str(int(point[columns.index("birth_year")]) - shift),
               duration_m_init=str(int(point[columns.index("duration_m_init")]) + 12 * shift),
               rechnungszins="0.04", tariff_generation="1987")
    model = mx.read_model(folder / MODELS[SOFORT], name="SofortBefore2012Probe")
    try:
        assert not model.Data.model_point_refused()
        item = model.Projection[10]
        assert item.issue_year() == 1990 and item.rechnungszins() == 0.04
        assert item.rechnungszins() > item.hoechstrechnungszins()
        assert len(item.result_cf()) > 0
        for name in run_baseline.check_names(model):
            assert getattr(item, name)() is True, name
    finally:
        model.close()


def test_the_basisrente_reads_the_rate_of_the_generation_of_each_point(product_models):
    table = generations(BASIS)
    model = product_models(BASIS)
    for point_id in model.Data.model_point_table().index.tolist():
        item = model.Projection[point_id]
        value = item.generation_rechnungszins()
        assert isinstance(value, float), point_id
        assert value == table[item.tariff_generation()][0], point_id
    for space in (model.Projection, model.Data):
        for name, cell in space.cells.items():
            # the diagnostic first-order present value alone reads it
            if name not in ("generation_rechnungszins", "annuity_pv_first"):
                assert "generation_rechnungszins" not in names_read(cell), name
    readers = sorted(name for space in (model.Projection, model.Data)
                     for name, cell in space.cells.items()
                     if "generation_table_dict" in names_read(cell))
    assert readers == ["generation_rechnungszins"]


def test_another_generation_gives_its_rate_and_the_same_results(tmp_path, product_models):
    shipped = product_models(BASIS).Projection[1]
    assert shipped.tariff_generation() == "2025"
    folder = product_copy(tmp_path, BASIS)
    edit_point(folder, 1, tariff_generation="2017")
    model = mx.read_model(folder / MODELS[BASIS], name="BasisGenerationProbe")
    try:
        item = model.Projection[1]
        assert item.generation_rechnungszins() == generations(BASIS)["2017"][0]
        assert item.generation_rechnungszins() != shipped.generation_rechnungszins()
        assert item.result_cf().equals(shipped.result_cf())
    finally:
        model.close()
