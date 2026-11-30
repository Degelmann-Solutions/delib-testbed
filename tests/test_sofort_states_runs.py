"""The Sofortrente's further states at the valuation date and its interest stair run by the
runner, in both engines (``docs/core.md``, "The Sofortrente on the payout of the core").

Each case is a working copy of the core and the product with one fixture of
``tests/test_sofort_states.py`` or the stair of ``tests/test_sofort_int_step.py``, run by the runner under the export engine and under
``--engine modelx`` beside the product as shipped: every check of every point is true, the
written file is another one than the file of the product as shipped, and both engines give
one hash. Outside the slim set, since each case runs the product twice.

The values of the fixtures are settings of this test; the copies change no shipped point.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from helpers import ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session, parse_output
from helpers import product_copy
from test_sofort_int_step import KEY, ROW
from test_sofort_states import FIXTURES, SOFORT

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")


def point_fixture(name):
    point_id, changes = FIXTURES[name]
    return lambda folder: edit_point(folder, point_id, **changes)


def stair_fixture(folder):
    """The stair of ``tests/test_sofort_int_step.py`` on points 1 and 6."""
    with (folder / "int_step_table.csv").open("a", encoding="ascii") as handle:
        handle.write(ROW)
    for point_id in (1, 6):
        edit_point(folder, point_id, int_step_id=KEY)


# case -> the fixture written into the working copy
CASES = {**{name: point_fixture(name) for name in FIXTURES}, "stair": stair_fixture}
ENGINES = {"export": [], "modelx": ["--engine", "modelx"]}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{(case, engine): (exit status, output, stderr, written file)}``: one working copy per
    case, run in both engines in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(CASES) * len(ENGINES)) as pool:
            for case, fixture in CASES.items():
                folder = product_copy(base, SOFORT, case)
                fixture(folder)
                for engine, args in ENGINES.items():
                    out = base / f"{case}-{engine}-out"
                    started[case, engine] = pool.submit(
                        run_cache.run, ROOT, str(folder), out, args=args,
                        timeout=1800), out / "result_cf.csv"
            results = {}
            for key, (future, path) in started.items():
                done = future.result()
                results[key] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "sofort-states", run)


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_copy_with_a_fixture_runs_in_both_engines_with_every_check_true(
        runs, case_runs, case):
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[SOFORT]
    assert shipped_code == 0, shipped_stderr
    hashes = set()
    for engine in ENGINES:
        code, output, stderr, path = case_runs[case, engine]
        assert code == 0 and "FAILED" not in stderr, stderr
        assert output["model points"] == shipped_output["model points"]
        assert output["checks"] == "all true"
        assert path.read_bytes() != shipped_path.read_bytes()
        hashes.add(output["sha256"])
    assert len(hashes) == 1
