"""The Riester-Rente on the payout of the core, run against run (``docs/core.md``, "The
Riester-Rente on the payout of the core").

- *Only the payout moves* (oracle 1): the run of Riester at the end of its block on the
  payout of the core (the commit of its report in ``docs/vorbau.md``, ``BLOCK``; Riester as
  shipped while that report is not yet made) beside the run of Riester at the commit before
  Riester read the payout of the core (the parent of the commit that made Riester's
  ``is_accum`` the core's ``in_deferment``, unpacked with ``git archive`` as
  ``tools/compare_parent.py`` unpacks a commit; ``HEAD`` while that commit is not yet made):
  every point raises nowhere, every check is true, and a value differs only in a column of
  the payout (``PAYOUT_COLUMNS``) and only from the month of the point's *Rentenbeginn* on.
  Every other product of the tree is compared by ``tools/compare_parent.py`` before each
  commit. Riester as shipped runs with every check true; the rules of phase B after the
  block change further columns on purpose, so Riester as shipped is not held to the commit
  before the block.
- *A Rentner, a survivor's annuity:* a scratch copy of Riester states point 8 in payment at
  the valuation date, another gives point 12 a second life with a survivor's share: each copy
  runs in both engines of the runner, every check true, and the frame of that point alone
  differs from the run as shipped.

Run against run, never against a stored number.
"""
from __future__ import annotations

import subprocess

import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, block_report_commit, edit_point, load_tool,
                     once_per_session, parse_output, product_copy)
from test_riester_payout import RENTNER, SURVIVOR
from test_rv_payout_runs import table
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
compare_parent = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")

RIESTER = "riester_rente"
PROJECTION = f"products/{RIESTER}/{MODELS[RIESTER]}/Projection/__init__.py"
# the heading of the report that closes the block of Riester on the payout of the core
BLOCK = "### Block 31: the Riester-Rente on the payout of the core"
# the columns of the payout and what follows from them: the annuity and its count, the
# Ueberschussrente, the guarantee, the survivor's annuity, the Teilkapital and the commutation
# at Rentenbeginn, the refund on death in payment, the annuity expense, and the net flows
# the columns of the reserve, which the hooks of the reserve move (tests/test_reserve_runs.py)
RESERVE_COLUMNS = {"res_tariff", "zzr"}
PAYOUT_COLUMNS = {"claims_annuity", "pols_annuity_pay", "claims_annuity_bonus",
                  "claims_survivor", "claims_lumpsum", "claims_commutation", "claims_death",
                  "expenses", "net_cf", "liability_cf"}
CASES = {"rentner": RENTNER, "survivor": SURVIVOR}


def reference_commit() -> str:
    """The commit before Riester read the payout of the core, ``HEAD`` before that commit."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           "return in_deferment(t)", "--", PROJECTION],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return f"{found[0]}^" if found else "HEAD"


@pytest.fixture(scope="module")
def riester_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: Riester at the reference
    commit and at the report of its block (``None`` before that report) and the two copies,
    each in the export engine and under ``--engine modelx``."""
    def run(base):
        tree = base / "reference"
        compare_parent.unpack(reference_commit(), tree)
        results = {}
        done = run_cache.run(tree, RIESTER, base / "reference-out", timeout=1800)
        results["reference"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "reference-out" / "result_cf.csv")
        results["block"] = None
        block = block_report_commit(BLOCK)
        if block:
            tree = base / "block"
            compare_parent.unpack(block, tree)
            done = run_cache.run(tree, RIESTER, base / "block-out", timeout=1800)
            results["block"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "block-out" / "result_cf.csv")
        for case, (point_id, changes) in CASES.items():
            folder = product_copy(base, RIESTER, case)
            edit_point(folder, point_id, **changes)
            done = run_cache.run(ROOT, str(folder), base / f"{case}-out", timeout=1800)
            results[case] = (done.returncode, parse_output(done.stdout), done.stderr,
                             base / f"{case}-out" / "result_cf.csv")
            done = run_cache.run(ROOT, str(folder), args=["--engine", "modelx"],
                                 timeout=1800)
            results[f"{case}-modelx"] = (done.returncode, parse_output(done.stdout),
                                         done.stderr, None)
        return results

    return once_per_session(tmp_path_factory, "riester-payout", run)


def test_only_the_payout_moves_and_only_from_rentenbeginn(runs, riester_runs, product_models):
    code, output, stderr, path = riester_runs["reference"]
    assert code == 0 and "FAILED" not in stderr, stderr
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[RIESTER]
    assert shipped_code == 0 and shipped_output["checks"] == "all true", shipped_stderr
    if riester_runs["block"] is not None:
        block_code, block_output, block_stderr, shipped_path = riester_runs["block"]
        assert block_code == 0 and block_output["checks"] == "all true", block_stderr
    old_header, old = table(path.read_bytes())
    header, new = table(shipped_path.read_bytes())
    assert old_header == header and sorted(old) == sorted(new)
    projection = product_models(RIESTER).Projection
    moved = set()
    for point_id, months in old.items():
        start = projection[point_id].annuity_start_mth()
        assert sorted(months) == sorted(new[point_id]), point_id
        for t, fields in months.items():
            for column, value in zip(old_header[2:], fields[2:]):
                if column in RESERVE_COLUMNS:
                    continue
                if new[point_id][t][header.index(column)] != value:
                    assert column in PAYOUT_COLUMNS, (point_id, t, column)
                    assert projection[point_id].duration_mth(t) >= start, (point_id, t, column)
                    moved.add(column)
    assert moved <= PAYOUT_COLUMNS and "claims_annuity" in moved


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_rentner_or_a_survivor_runs_and_changes_its_own_frame(case, runs, riester_runs):
    code, output, stderr, path = riester_runs[case]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    shipped = runs[RIESTER][3].read_bytes()
    assert differing(frames(shipped), frames(path.read_bytes())) == [CASES[case][0]]
    code, output, stderr, _path = riester_runs[f"{case}-modelx"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true" and output["engine"] == "modelx"
