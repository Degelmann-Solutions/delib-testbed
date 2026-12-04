"""A table with rows per generation acts on the points of that generation alone.

The tables of a product that can carry rows of their own for a generation (``docs/core.md``,
"Values per tariff and generation", "Rows of a table per generation") read the point's
generation through ``table_generation(data.<table>_generations())``. This file shows for the
tables the block of the generation tables made such tables (``docs/vorbau.md``, "Block 14")
that they do: a scratch copy of the product folder gives the generation of a shipped point
rows of its own in the table, every key of the rows of every generation with one value
column changed, and the runner runs the copy beside the run of the product as shipped
(``conftest.runs``); the written files and the cells are compared, run against run, never
against a stored number:

- the copy runs, every check true, on the same points;
- in the model of the copy the cells the table feeds (``CASES``) give on the point of the
  generation what they give as shipped with the value changed as in the copy, and on a point
  of another generation what they give as shipped;
- the frame of every point of another generation is the one it has as shipped;
- the frame of the point of the generation differs from the one it has as shipped where the
  quantities the table feeds reach the result frame, and is the one it has as shipped where
  they reach no result column. Every case moves its frame. FRV's guaranteed *Rentenfaktor*
  reaches it through the factor applied, ``rentenfaktor_applied()``, the greater of the
  guaranteed and the current factor, which the case names among its cells: since the current
  factor stands on the annuity role's table ``dav2004r_proxy`` (the item
  ``annuity_mort_table`` of ``param_tariff_type.csv``, 87a2a17), the guaranteed factor of the
  copy is the greater one on the point of the generation, and the annuity it buys reaches the
  columns ``claims_annuity`` and ``res_tariff``.

``CASES`` names the product, the table file, the value column, the change (a factor and a
shift on the value), the generation and its point, a point of another generation, the cells
with their arguments, and whether the frame moves. The changes are settings of this test.
The copies project shipped points only.

Four of these tables ship rows of generations of their own, which rules of phase B wrote
(``SHIPPED``: FRV's cost table, BU's inception and reactivation tables, Pflege's
*Leistungsstaffel*); the others ship rows of every generation only. In a table that ships
them, the copy keeps the rows of every generation and of the other generations as shipped and
gives the generation of the case, for every key of the rows of every generation, the row it
reads as shipped (its own where it has one) with the value changed, in place of the rows it
had.
"""
from __future__ import annotations

import csv
import io
from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, load_tool, parse_output, product_copy,
                     read_points)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
FRV = "fondsgebundene_rentenversicherung"
BASIS = "basisrente"
BU = "berufsunfaehigkeit"
PFLEGE = "pflegerentenversicherung"

# (product, table file, value column, factor, shift, generation, its point, a point of
# another generation, {cell: [argument tuples]}, whether the frame moves).
CASES = {
    "rv-charge-zillmer": (RV, "charge_table.csv", "charge_acq_bsum_once", 0.75, 0.0,
                          "2025", 1, 6, {"alpha_rate": [("res",)]}, True),
    "rv-charge-stornoabzug": (RV, "charge_table.csv", "stornoabzug_rate", 1.5, 0.0,
                              "2025", 1, 6, {"surr_charge_pp": [(1,), (2,)]}, True),
    "rv-rentenfaktor": (RV, "rentenfaktor_table.csv", "annuity_rate_curr", 1.5, 0.0,
                        "2005", 6, 1, {"annuity_rate_curr": [()]}, True),
    "rv-decl-rate": (RV, "decl_rate_table.csv", "decl_rate", 1.5, 0.0,
                     "2005", 6, 1, {"decl_rate": [(22,), (30,)]}, True),
    "frv-charge": (FRV, "charge_table.csv", "charge_acq_bsum_once", 1.5, 0.0,
                   "2025", 1, 6, {"alpha_rate": [("res",)]}, True),
    "frv-rentenfaktor": (FRV, "rentenfaktor_table.csv", "rentenfaktor_guar", 1.5, 0.0,
                         "2015", 6, 1, {"rentenfaktor_guar": [()], "rf_guar": [()],
                                        "rentenfaktor_applied": [()]},
                         True),
    "basis-charge": (BASIS, "charge_table.csv", "charge_acq_bsum_once", 0.75, 0.0,
                     "2025", 1, 8, {"alpha_rate": [("res",)]}, True),
    "basis-rentenfaktor": (BASIS, "rentenfaktor_table.csv", "rf_curr", 1.5, 0.0,
                           "2025", 1, 8, {"rentenfaktor_curr": [()]}, True),
    "bu-inception": (BU, "inception_table.csv", "inc_rate", 1.5, 0.0,
                     "2012", 6, 1, {"inc_rate_at_age": [(40,), (50,)]}, True),
    "bu-claim-duration": (BU, "claim_duration_table.csv", "recov_rate", 0.5, 0.0,
                          "2012", 6, 1, {"recov_rates": [()]}, True),
    "bu-occupation": (BU, "occupation_table.csv", "occ_factor", 1.5, 0.0,
                      "2012", 6, 1, {"occ_factor": [()]}, True),
    "pflege-incidence": (PFLEGE, "incidence_table.csv", "inc_rate", 1.5, 0.0,
                         "2007", 11, 1, {"tar_inc_rate": [(50,), (60,)]}, True),
    "pflege-care": (PFLEGE, "care_table.csv", "det_rate", 1.5, 0.0,
                    "2007", 11, 1, {"det_rate": [(1,), (2,), (3,), (4,)]}, True),
    "pflege-benefit-scale": (PFLEGE, "benefit_scale_table.csv", "benefit_pct", 0.8, 0.0,
                             "2007", 11, 1, {"benefit_pct": [(2,), (3,), (4,), (5,)]}, True),
}

# The tables that ship rows of generations of their own: (product, table file) -> (the key
# columns of the table, the generations the rules gave rows). FRV's cost table: the 40 per
# mille acquisition charge of the generations 2000 to 2013 (3c8c190); BU's inception and
# reactivation tables: the generation 1994 (d96e1e6, aeda01c) and the generations 2022 and
# 2025 (da4d33c, be1dc30); Pflege's Leistungsstaffel: the generations 1994 to 2015 (8ec1c33).
SHIPPED = {
    (FRV, "charge_table.csv"): (("cost_group",),
                                ("2000", "2005", "2007", "2008", "2012", "2013")),
    (BU, "inception_table.csv"): (("age",), ("1994", "2022", "2025")),
    (BU, "claim_duration_table.csv"): (("dur_year",), ("1994", "2022", "2025")),
    (PFLEGE, "benefit_scale_table.csv"): (("benefit_scale_id", "pflegegrad"),
                                          ("1994", "2004", "2007", "2009", "2012", "2013",
                                           "2015")),
}


def changed(text: str, factor: float, shift: float) -> str:
    return repr(float(text) * factor + shift)


def give_generation_rows(path, column: str, factor: float, shift: float,
                         generation: str, key: tuple[str, ...] = ()) -> None:
    """Give the table file ``path`` of a scratch copy rows of its own for ``generation``, for
    every key of the rows of every generation, the value of ``column`` changed to
    ``value * factor + shift``.

    A file without the column ``tariff_generation`` gets it, first, ``-`` on every row it
    had, and the generation's rows are those of every generation with the value changed. A
    file with the column (one of ``SHIPPED``, keyed by the columns ``key``) keeps its rows of
    every generation and of the other generations; the generation's rows are, key by key, the
    row it reads as shipped, its own or else the row of every generation, with the value
    changed, and they replace the rows it had."""
    rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8"))))
    header, body = rows[0], rows[1:]
    assert column in header
    if "tariff_generation" not in header:
        header, body = ["tariff_generation", *header], [["-", *row] for row in body]
        kept, reads = body, body
    else:
        assert header[0] == "tariff_generation" and key
        at_key = [header.index(name) for name in key]
        own = {tuple(row[i] for i in at_key): row for row in body if row[0] == generation}
        kept = [row for row in body if row[0] != generation]
        reads = [own.get(tuple(row[i] for i in at_key), row) for row in body if row[0] == "-"]
    at = header.index(column)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(kept)
    writer.writerows([generation, *row[1:at], changed(row[at], factor, shift), *row[at + 1:]]
                     for row in reads)
    path.write_text(out.getvalue(), encoding="utf-8")


@pytest.fixture(scope="module")
def table_runs(tmp_path_factory):
    """``{case: (folder, exit status, output, stderr, written file)}``: one scratch copy per
    case, run in parallel through the run cache, as ``conftest.runs`` runs the products."""
    base = tmp_path_factory.mktemp("generation")
    started = {}
    with ThreadPoolExecutor(max_workers=len(CASES)) as pool:
        for name, (product, file, column, factor, shift, generation, *_rest) in CASES.items():
            folder = product_copy(base, product, f"{product}-{name}")
            give_generation_rows(folder / file, column, factor, shift, generation,
                                 SHIPPED.get((product, file), ((), ()))[0])
            out = base / f"{name}-out"
            started[name] = (folder, pool.submit(run_cache.run, ROOT, str(folder), out,
                                                 timeout=900), out / "result_cf.csv")
        results = {}
        for name, (folder, future, path) in started.items():
            done = future.result()
            results[name] = (folder, done.returncode, parse_output(done.stdout), done.stderr,
                             path)
    return results


def generations(folder) -> dict[int, str]:
    columns, rows = read_points(folder)
    at = columns.index("tariff_generation")
    return {point_id: fields[at] for point_id, fields in rows.items()}


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_case_names_a_point_of_the_generation_and_one_of_another(name, product_models):
    product, file, column, _f, _s, generation, point, other, _cells, _moves = CASES[name]
    data = product_models(product).Data
    folder = data.input_dir()
    found = generations(folder)
    assert found[point] == generation and found[other] != generation
    table = file[:-len(".csv")]
    assert getattr(data, f"{table}_generations")() == SHIPPED.get((product, file), ((), ()))[1]
    assert column in getattr(data, f"{table}_dict")()


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_rows_of_a_generation_change_its_points_and_no_other(runs, table_runs, name):
    product, file, column, factor, shift, generation, point, other, _cells, moves = CASES[name]
    folder, code, output, stderr, path = table_runs[name]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    moved = differing(frames(shipped_path.read_bytes()), frames(path.read_bytes()))
    of_generation = {p for p, g in generations(folder).items() if g == generation}
    assert set(moved) <= of_generation, moved
    assert (point in moved) is moves, moved


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_cells_the_table_feeds_read_the_rows_of_the_generation(table_runs, product_models,
                                                                   name):
    product, file, column, factor, shift, generation, point, other, cells, _m = CASES[name]
    folder = table_runs[name][0]
    shipped = product_models(product)
    table = file[:-len(".csv")]
    model = mx.read_model(folder / MODELS[product], name="GenerationTableProbe")
    try:
        before = SHIPPED.get((product, file), ((), ()))[1]
        assert getattr(model.Data, f"{table}_generations")() == tuple(
            sorted({*before, generation}))
        own = getattr(model.Data, f"{table}_dict_of")(generation)[column]
        read = getattr(shipped.Data, f"{table}_dict_of")(generation)[column]
        assert own == {key: float(changed(repr(value), factor, shift))
                       for key, value in read.items()}
        for kept in before:
            if kept != generation:
                assert (getattr(model.Data, f"{table}_dict_of")(kept)
                        == getattr(shipped.Data, f"{table}_dict_of")(kept)), kept
        for cell, calls in cells.items():
            for args in calls:
                assert (model.Projection[other].cells[cell](*args)
                        == shipped.Projection[other].cells[cell](*args)), (cell, args)
                assert (model.Projection[point].cells[cell](*args)
                        != shipped.Projection[point].cells[cell](*args)), (cell, args)
    finally:
        model.close()
