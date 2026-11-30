"""BU's pending claims and its AU state run by the runner, in both engines (``docs/core.md``,
"The status and the phases", "The pending claim and the AU benefit").

Each case is a working copy of the core and the product with the fixture of
``tests/test_bu_pending.py`` or of ``tests/test_bu_au.py``, run by the runner under the export
engine and under ``--engine modelx`` beside the product as shipped: every check of every point
is true, the written file is another one than the file of the product as shipped, and both
engines give one hash. Outside the slim set, since each case runs the product twice.

The values of the fixtures are settings of those tests; the copies change no shipped file.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from helpers import ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session, parse_output
from helpers import product_copy
from test_bu_au import BU_RATE, KARENZ, LONGEST
from test_bu_pending import BU, DECISION, SEEDED, SHARE, set_items

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")


def pending_fixture(folder):
    set_items(folder, claim_decision_m=str(DECISION), claim_accept_share=str(SHARE))
    edit_point(folder, SEEDED, claim_status="claim_pending", claim_pending_m_init="2")


def au_fixture(folder):
    set_items(folder, au_bu_rate=str(BU_RATE))
    edit_point(folder, LONGEST, claim_status="au_claim", au_m_max="24", au_m_used_init="20")
    edit_point(folder, KARENZ, claim_status="au_claim", au_m_max="24", au_m_used_init="2")


CASES = {"pending": pending_fixture, "au": au_fixture}
ENGINES = {"export": [], "modelx": ["--engine", "modelx"]}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{(case, engine): (exit status, output, stderr, written file)}``: one working copy per
    case, run in both engines in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(CASES) * len(ENGINES)) as pool:
            for case, fixture in CASES.items():
                folder = product_copy(base, BU, case)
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

    return once_per_session(tmp_path_factory, "bu-pending", run)


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_copy_with_a_fixture_runs_in_both_engines_with_every_check_true(
        runs, case_runs, case):
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[BU]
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
