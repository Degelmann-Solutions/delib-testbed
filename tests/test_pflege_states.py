"""The durations of a state in Pflege (``docs/core.md``, "The status and the phases";
``products/pflegerentenversicherung/technical-notes.md``, "The opening states and the
durations").

The paying ledger of each *Pflegegrad* is counted by its months since the onset of the claim
and by its months in the grade, up to ``dur_cap_m()`` with a collecting class above
(``pols_dur``); the counters are seeded from ``claim_duration_m_init`` and
``grade_duration_m_init`` and change no rate and no payment. The oracle runs a scratch copy
of the core and Pflege (the copy of the product folder follows the core's symlinks) with
one shipped point changed, run against run, never against a stored number:

- *a fixture per case:* point 12, the point in claim, stated in ``pg2`` with durations,
  beside a copy with point 12 in ``pg2`` alone; each copy runs, every check true, the frame
  of the changed point another one than as shipped and the frame of every other point the one
  it has as shipped (*without the fixture nothing*); the copy with durations writes the file
  of the copy without them, also under the runner's ``--engine modelx``;
- *read as a model:* the counters stand in the classes of the fixture at the valuation month,
  move as the transitions of the grade move the lives, collect the long durations in the top
  class and sum to the ledger of the grade; the exported model gives the counters the traced
  one gives.

The values of the fixtures are settings of this test; the copies change shipped points only.
"""
from __future__ import annotations

import importlib
import sys
from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

PFLEGE = "pflegerentenversicherung"
CLAIM_POINT = 12

# case -> {point: changed columns}
FIXTURES = {
    "pg2": {CLAIM_POINT: {"claim_status": "pg2"}},
    "durations": {CLAIM_POINT: {"claim_status": "pg2", "claim_duration_m_init": "30",
                                "grade_duration_m_init": "7"}},
}
# case -> (fixture, the runner's further arguments)
RUN_CASES = {
    **{case: (case, []) for case in FIXTURES},
    "durations-modelx": ("durations", ["--engine", "modelx"]),
}
# case -> the case whose file it writes
SAME_FILE = {"durations": "pg2", "durations-modelx": "pg2"}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case,
    run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for case, (fixture, args) in RUN_CASES.items():
                folder = product_copy(base, PFLEGE, case)
                for point_id, columns in FIXTURES[fixture].items():
                    edit_point(folder, point_id, **columns)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "pflege-states", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_with_a_fixture_changes_its_point_alone(runs, case_runs, case):
    fixture, _args = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[PFLEGE]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    assert differing(frames(shipped_path.read_bytes()), frames(path.read_bytes())) == sorted(
        FIXTURES[fixture])


@pytest.mark.parametrize("case", sorted(SAME_FILE))
def test_a_copy_writes_the_file_of_its_twin(case_runs, case):
    code, output, stderr, path = case_runs[case]
    twin_code, twin_output, twin_stderr, twin_path = case_runs[SAME_FILE[case]]
    assert code == 0 == twin_code, (stderr, twin_stderr)
    assert path.read_bytes() == twin_path.read_bytes()
    assert output["sha256"] == twin_output["sha256"]


# --------------------------------------------------------------------------- read as a model

def close(a, b, scale=1.0):
    return abs(a - b) <= 1e-12 * max(1.0, abs(scale))


def check_cells(item):
    return [name for name in item.cells
            if name.startswith("check_") and not item.cells[name].parameters]


@pytest.fixture
def copy_of(tmp_path):
    """``copy_of(changes)``: the model of a scratch copy of Pflege with the changed columns
    of ``{point: columns}``; closed after the test."""
    opened = []

    def read(changes):
        folder = product_copy(tmp_path, PFLEGE, f"copy{len(opened)}")
        for point_id, columns in changes.items():
            edit_point(folder, point_id, **columns)
        model = mx.read_model(folder / MODELS[PFLEGE], name=f"PflegeStates{len(opened)}")
        opened.append(model)
        return model.Projection

    yield read
    for model in opened:
        model.close()


def test_the_counters_open_empty_on_an_active_point_and_at_zero_as_shipped(product_models):
    projection = product_models(PFLEGE).Projection
    active = projection[1]
    c = active.dur_cap_m()
    assert c == 60
    onset, in_grade = active.pols_dur(active.t_start())
    assert not any(any(row) for row in onset) and not any(any(row) for row in in_grade)
    item = projection[CLAIM_POINT]
    t0 = item.t_start()
    assert item.claim_status() == "pg3" and item.claim_duration_m_init() == 0
    assert item.pols_pg_onset(t0, 3, 0) == item.pols_if_init() == item.pols_pg_ingrade(t0, 3, 0)
    assert item.pols_pg_onset(t0, 3, -1) == 0.0 == item.pols_pg_onset(t0, 3, c + 1)


def test_the_counters_follow_the_lives_of_the_paying_ledger(copy_of):
    item = copy_of(FIXTURES["durations"])[CLAIM_POINT]
    n = item.data.pflegegrad_count()
    c = item.dur_cap_m()
    t0 = item.t_start()
    init = item.pols_if_init()
    assert item.karenz_m() == 0
    assert item.pols_pg_onset(t0, 2, 30) == init == item.pols_pg_ingrade(t0, 2, 7)
    assert sum(item.pols_dur(t0)[0][1]) == init == sum(item.pols_dur(t0)[1][1])
    p = item.p_pg_age(item.age(t0), 2)
    assert item.pols_pg_onset(t0 + 1, 2, 31) == init * p[0] == item.pols_pg_ingrade(t0 + 1, 2, 8)
    assert item.pols_pg_onset(t0 + 1, 3, 31) == init * p[2] == item.pols_pg_ingrade(t0 + 1, 3, 0)
    assert item.pols_pg_onset(t0 + 1, 1, 31) == init * p[3] == item.pols_pg_ingrade(t0 + 1, 1, 0)
    # the seeded lives reach the collecting class after 30 months and stay in it
    assert item.pols_pg_onset(t0 + 29, 2, c) == 0.0 < item.pols_pg_onset(t0 + 30, 2, c)
    assert item.pols_pg_onset(t0 + 31, 2, c) > 0.0
    for t in range(t0, min(item.proj_len(), t0 + 120)):
        onset, in_grade = item.pols_dur(t)
        for g in range(1, n + 1):
            pg = item.pols_pg(t, g)
            assert len(onset[g - 1]) == c + 1 == len(in_grade[g - 1])
            assert close(sum(onset[g - 1]), pg, pg) and close(sum(in_grade[g - 1]), pg, pg), (t, g)
    for check in check_cells(item):
        assert item.cells[check](), check


def test_a_long_duration_is_seeded_into_the_collecting_class(copy_of):
    item = copy_of({CLAIM_POINT: {"claim_duration_m_init": "75", "grade_duration_m_init": "61"}})[
        CLAIM_POINT]
    t0 = item.t_start()
    c = item.dur_cap_m()
    assert item.pols_pg_onset(t0, 3, c) == item.pols_if_init() == item.pols_pg_ingrade(t0, 3, c)
    p = item.p_pg_age(item.age(t0), 3)
    assert item.pols_pg_onset(t0 + 1, 3, c) == item.pols_if_init() * p[0]


def test_the_exported_model_gives_the_counters_of_the_traced_one(tmp_path):
    folder = product_copy(tmp_path, PFLEGE, "export")
    edit_point(folder, CLAIM_POINT, **FIXTURES["durations"][CLAIM_POINT])
    model = mx.read_model(folder / MODELS[PFLEGE], name="PflegeStatesExport")
    try:
        traced = model.Projection[CLAIM_POINT]
        t = traced.t_start() + 40
        expected = traced.pols_dur(t)
        pkg = "_pflege_states_export"
        mx.export_model(model, tmp_path / pkg)
    finally:
        model.close()
    sys.path.insert(0, str(tmp_path))
    try:
        exported = importlib.import_module(pkg).mx_model
        exported.path = folder / MODELS[PFLEGE]
        assert exported.Projection[CLAIM_POINT].pols_dur(t) == expected
    finally:
        sys.path.remove(str(tmp_path))
        sys.modules.pop(pkg, None)
