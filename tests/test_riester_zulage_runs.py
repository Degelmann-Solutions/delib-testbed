"""The Zulage of the Riester-Rente run by the runner, in both engines (``docs/core.md``, "The
Zulage of the Riester-Rente").

Each case is a working copy of the core and the product with one fixture of
``tests/test_riester_zulage.py``, run by the runner under the export engine and under
``--engine modelx`` beside the product as shipped: every check of every point is true, the
written file is another one than the file of the product as shipped, and both engines give
one hash. Outside the slim set, since each case runs the product twice.

The values of the fixtures are settings of this test; the copies change no shipped point.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from helpers import ROOT, TOOLS_DIR, load_tool, once_per_session, parse_output, product_copy
from helpers import MODELS
from test_riester_zulage import (LAG, NONE_ID, NONE_YEAR, RECLAIM_ON, RECLAIM_PP, RIESTER,
                                 set_core_item, set_eligibility)

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")


def lag_fixture(folder):
    set_core_item(folder, "zulage_lag_m", str(LAG))


def eligibility_fixture(folder):
    set_eligibility(folder, {(NONE_ID, NONE_YEAR): "none"})


def reclaim_fixture(folder):
    """The hooks of the reclaim rewritten in the copy's Riester ``Projection``."""
    path = folder / MODELS[RIESTER] / "Projection" / "__init__.py"
    text = path.read_text(encoding="utf-8")
    for cell, formula in (("zulage_reclaim_on", RECLAIM_ON), ("zulage_reclaim_pp", RECLAIM_PP)):
        start = text.index(f"def {cell}(")
        end = text.index("\n\n\ndef ", start)
        text = text[:start] + formula.rstrip("\n") + text[end:]
    path.write_text(text, encoding="utf-8")


# case -> the fixture written into the working copy
CASES = {
    "lag": lag_fixture,
    "eligibility": eligibility_fixture,
    "reclaim": reclaim_fixture,
}
ENGINES = {"export": [], "modelx": ["--engine", "modelx"]}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{(case, engine): (exit status, output, stderr, written file)}``: one working copy per
    case, run in both engines in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(CASES) * len(ENGINES)) as pool:
            for case, fixture in CASES.items():
                folder = product_copy(base, RIESTER, case)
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

    return once_per_session(tmp_path_factory, "riester-zulage", run)


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_copy_with_a_fixture_runs_in_both_engines_with_every_check_true(
        runs, case_runs, case):
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[RIESTER]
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
