"""A column joined with the cell of its name acts: another value gives another result.

The schema build added columns under names that cells of some products already had; a point
stated one value in the column and the model computed another under the name
(``docs/vorbau.md``, "What stays open"). The owner had them joined: the cell of the name
gives what the column states. This file shows, per product and column, that the column is
read. A scratch copy of the product folder has one column of one point the table had set to
another value the schema accepts; the runner runs the copy beside the run of the product as
shipped (``conftest.runs``), and the written files are compared, run against run, never
against a stored number:

- the copy runs, every check true;
- the frame of the changed point differs from the frame the point has as shipped;
- the frame of every other point is the one it has as shipped;
- and in the model of the copy the cell of the column's name gives the value the point
  states, and on a point the copy left as it was what it gives in the product as shipped:
  the value of the column or, where the column is neutral there, the value of the product's
  formula.

``CASES`` names the product, the column, the point, the value and the cell. The value is a
setting of this test, chosen within the column's bounds alone.
"""
from __future__ import annotations

import subprocess
import sys

import modelx as mx
import pytest

from helpers import (CARRIED_COLUMNS, MODELS, OLD_POINTS, ROOT, RUNNER, edit_point, parse_output,
                     product_copy, read_points)
from test_schema_second_run import differing, frames

# (product, column, point, value as text): ``birth_year`` in the three products whose table
# of the main or the second role is generational and read through the core's ``birth_year()``;
# ``prem_gross_level_pp`` in the three whose premium follows from the benefit where the column
# is 0, the neutral value every shipped point of theirs carries.
CASES = [
    ("basisrente", "birth_year", 1, "1980"),
    ("klassische_rentenversicherung", "birth_year", 1, "1975"),
    ("riester_rente", "birth_year", 1, "1975"),
    ("kapitallebensversicherung", "prem_gross_level_pp", 1, "1500.0"),
    ("risikolebensversicherung", "prem_gross_level_pp", 1, "900.0"),
    ("berufsunfaehigkeit", "prem_gross_level_pp", 1, "1500.0"),
]
IDS = [f"{product}-{column}" for product, column, _point, _value in CASES]


@pytest.fixture(scope="module")
def changed_runs(tmp_path_factory):
    """``{(product, column): (folder, exit status, output, stderr, written file)}``: one
    scratch copy per case with the one field changed, run in parallel processes."""
    base = tmp_path_factory.mktemp("read")
    processes = {}
    for product, column, point_id, value in CASES:
        folder = product_copy(base, product, f"{product}-{column}")
        edit_point(folder, point_id, **{column: value})
        out = base / f"{product}-{column}-out"
        processes[product, column] = (folder, subprocess.Popen(
            [sys.executable, str(RUNNER), str(folder), "--write", "--out", str(out)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True),
            out / "result_cf.csv")
    results = {}
    for key, (folder, process, path) in processes.items():
        stdout, stderr = process.communicate(timeout=900)
        results[key] = (folder, process.returncode, parse_output(stdout), stderr, path)
    return results


@pytest.mark.parametrize(("product", "column", "point_id", "value"), CASES, ids=IDS)
def test_a_case_changes_a_carried_column_of_a_point_the_table_had(product, column, point_id,
                                                                  value):
    assert column in CARRIED_COLUMNS[product]
    assert 1 <= point_id <= OLD_POINTS[product]


@pytest.mark.parametrize(("product", "column", "point_id", "value"), CASES, ids=IDS)
def test_another_value_in_the_column_changes_the_point_and_no_other(runs, changed_runs, product,
                                                                    column, point_id, value):
    folder, code, output, stderr, path = changed_runs[product, column]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    columns, rows = read_points(folder)
    assert rows[point_id][columns.index(column)] == value
    assert differing(frames(shipped_path.read_bytes()), frames(path.read_bytes())) == [point_id]


@pytest.mark.parametrize(("product", "column", "point_id", "value"), CASES, ids=IDS)
def test_the_cell_of_the_columns_name_gives_the_value_the_point_states(
        changed_runs, product_models, product, column, point_id, value):
    folder = changed_runs[product, column][0]
    shipped = product_models(product).Projection
    model = mx.read_model(folder / MODELS[product], name="ColumnReadProbe")
    try:
        projection = model.Projection
        assert projection[point_id].cells[column]() == float(value)
        assert shipped[point_id].cells[column]() != float(value)
        other = point_id + 1
        assert projection[other].cells[column]() == shipped[other].cells[column]()
    finally:
        model.close()
