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
- *a claim in its Karenzzeit:* point 12 with a *Karenzzeit* of six months of which two are
  left, beside the copy with the six months alone: the frame of point 12 alone another one,
  every check true, also under ``--engine modelx``;
- *a waiver of the whole contract:* point 1, new business struck by the equivalence, in the
  state ``waiver`` with ``claim_status`` ``none``: the frame of point 1 alone another one,
  every check true, also under ``--engine modelx``;
- *the states of the old law and the pending claim:* point 12 in the *Pflegestufe* ``ps2`` and
  point 1 in ``claim_pending``: the copy writes the file of the product as shipped, ``ps2``
  computing as ``pg3`` and the pending claim as an active life with premium, also under
  ``--engine modelx``;
- *read as a model:* the read cell of the origin keeps ``ps1`` to ``ps3`` and
  ``claim_pending``, ``claim_status`` maps the *Pflegestufen* one grade up; the waiver of the
  whole contract stops every premium, while the tariff
  strikes the *Beitrag* of the point as shipped on its own due dates and the benefits are
  those of the point as shipped; the claim in its *Karenzzeit* opens in the *Karenz* ledger at the clock
  of the months left, is paid nothing and pays its premium in those months, graduates after
  them into the paying ledger at the months of the *Karenzzeit* since onset, its counts those
  of the twin; more months left than the *Karenzzeit* are refused; the counters stand in the classes of the fixture at the valuation month,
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
    "karenz6": {CLAIM_POINT: {"karenz_m": "6"}},
    "karenz": {CLAIM_POINT: {"karenz_m": "6", "karenz_m_left_init": "2"}},
    "waiver": {1: {"prem_status": "waiver"}},
    "old-states": {CLAIM_POINT: {"claim_status": "ps2"},
                   1: {"claim_status": "claim_pending", "claim_pending_m_init": "2"}},
}
# case -> (fixture, the runner's further arguments)
RUN_CASES = {
    **{case: (case, []) for case in FIXTURES},
    "durations-modelx": ("durations", ["--engine", "modelx"]),
    "karenz-modelx": ("karenz", ["--engine", "modelx"]),
    "waiver-modelx": ("waiver", ["--engine", "modelx"]),
    "old-states-modelx": ("old-states", ["--engine", "modelx"]),
}
# the cases whose copy writes the file of the product as shipped
AS_SHIPPED = ("old-states", "old-states-modelx")
# case -> the case whose file it writes
SAME_FILE = {"durations": "pg2", "durations-modelx": "pg2", "karenz-modelx": "karenz",
             "waiver-modelx": "waiver"}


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


@pytest.mark.parametrize("case", sorted(set(RUN_CASES) - set(AS_SHIPPED)))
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


@pytest.mark.parametrize("case", AS_SHIPPED)
def test_a_pflegestufe_and_a_pending_claim_compute_as_their_states(runs, case_runs, case):
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[PFLEGE]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert path.read_bytes() == shipped_path.read_bytes()
    assert output["sha256"] == shipped_output["sha256"]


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


def test_a_claim_in_its_karenzzeit_is_paid_after_the_months_left(copy_of):
    projection = copy_of(FIXTURES["karenz"])
    item = projection[CLAIM_POINT]
    twin = copy_of(FIXTURES["karenz6"])[CLAIM_POINT]
    n = item.data.pflegegrad_count()
    t0 = item.t_start()
    init = item.pols_if_init()
    assert item.seed_karenz_m_left() == 2 and twin.seed_karenz_m_left() == 0
    assert projection[1].seed_karenz_m_left() == 0
    assert item.pols_karenz(t0, 3, 5) == init and item.pols_pg(t0, 3) == 0.0
    assert twin.pols_pg(t0, 3) == init and twin.pols_karenz(t0, 3, 5) == 0.0
    for t in (t0, t0 + 1):
        assert item.claims(t, "ANNUITY") == 0.0 < twin.claims(t, "ANNUITY"), t
        assert item.pols_waived(t) == 0.0 and item.pols_prem(t) == item.pols_if(t) > 0.0, t
        assert sum(item.pols_pg(t, g) for g in range(1, n + 1)) == 0.0, t
    for g in range(1, n + 1):
        graduates = item.pols_grad(t0 + 1, g)
        assert item.pols_pg(t0 + 2, g) == graduates, g
        assert item.pols_pg_onset(t0 + 2, g, 6) == graduates == item.pols_pg_ingrade(t0 + 2, g, 6)
    assert item.claims(t0 + 2, "ANNUITY") > 0.0
    for t in range(t0, t0 + 24):
        assert close(item.pols_if(t), twin.pols_if(t), init), t
        assert close(item.pols_death(t), twin.pols_death(t), init), t
    for check in check_cells(item):
        assert item.cells[check](), check


def test_more_months_left_than_the_karenzzeit_are_refused(copy_of):
    item = copy_of({CLAIM_POINT: {"karenz_m": "6", "karenz_m_left_init": "7"}})[CLAIM_POINT]
    with pytest.raises(Exception, match="karenz_m_left_init"):
        item.pols_if(item.t_start())


def test_a_waiver_without_a_claim_frees_the_whole_contract(product_models, copy_of):
    shipped = product_models(PFLEGE).Projection[1]
    item = copy_of(FIXTURES["waiver"])[1]
    assert shipped.premium_mth() == 0.0 and shipped.is_new_business()
    assert item.is_prem_waived(0) and not item.waiver_from_claim()
    assert item.premium_mth_pp() == shipped.premium_mth_pp() > 0.0
    assert item.tariff_annuity("prem") == shipped.tariff_annuity("prem")
    assert any(shipped.premiums(t) > 0.0 for t in range(24))
    for t in range(item.t_start(), item.proj_len()):
        assert item.prem_due_tariff(t) == shipped.prem_due_tariff(t), t
        assert not item.prem_due(t) and item.premiums(t) == 0.0, t
        assert item.claims(t, "ANNUITY") == shipped.claims(t, "ANNUITY"), t
        assert item.pols_if(t) == shipped.pols_if(t), t
    for check in check_cells(item):
        assert item.cells[check](), check


def test_the_tariff_s_due_dates_are_the_schedule_of_the_contract(product_models):
    projection = product_models(PFLEGE).Projection
    for point_id in projection.data.model_point_table().index:
        item = projection[point_id]
        for t in range(0, item.proj_len(), 7):
            assert item.prem_due(t) == (item.prem_due_tariff(t) and item.prem_flows(t)), (
                point_id, t)


@pytest.mark.parametrize("stage, grade", [("ps1", "pg2"), ("ps2", "pg3"), ("ps3", "pg4")])
def test_a_pflegestufe_is_read_as_the_grade_one_step_up(copy_of, stage, grade):
    item = copy_of({CLAIM_POINT: {"claim_status": stage}})[CLAIM_POINT]
    assert item.claim_status_origin() == stage and item.claim_status() == grade
    assert item.claim_status_mth(item.t_start()) == grade and item.waiver_from_claim()
    g = int(grade[2:])
    assert item.pols_pg(item.t_start(), g) == item.pols_if_init()


def test_a_pending_claim_counts_as_active_with_premium(product_models, copy_of):
    shipped = product_models(PFLEGE).Projection[1]
    item = copy_of(FIXTURES["old-states"])[1]
    assert item.claim_status_origin() == "claim_pending" == item.claim_status()
    assert item.claim_pending_m_init() == 2 and not item.waiver_from_claim()
    assert item.pols_act(0) == item.pols_if_init() == shipped.pols_act(0)
    assert item.premiums(0) == shipped.premiums(0) > 0.0
    for check in check_cells(item):
        assert item.cells[check](), check
    shipped_claim = product_models(PFLEGE).Projection[CLAIM_POINT]
    assert shipped_claim.claim_status_origin() == "pg3" == shipped_claim.claim_status()
