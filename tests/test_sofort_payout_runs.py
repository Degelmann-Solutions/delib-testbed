"""The Sofortrente on the payout of the core, run against run (``docs/core.md``, "The
Sofortrente on the payout of the core").

- *Only the payout moves:* the run of Sofort at the end of its block on the payout of the
  core (the commit of its report in ``docs/vorbau.md``, ``BLOCK``; Sofort as shipped while
  that report is not yet made) beside the run of Sofort at the commit before Sofort read the
  payout of the core (the parent of the commit that brought Sofort's ``annuitant_alive``,
  unpacked with ``git archive`` as ``tools/compare_parent.py`` unpacks a commit; ``HEAD``
  while that commit is not yet made): every point raises nowhere, every check is true, and a
  value differs only in a column of the payout (``PAYOUT_COLUMNS``: the annuity, the
  guarantee, the refund and the survivor's payments, the obligation weight and the expenses
  on it and the streams that sum them) and only from the month of the point's *Rentenbeginn*
  on; the premiums and every month before *Rentenbeginn* stay as they were; the reserve and
  the *Zinszusatzreserve* (``RESERVE_COLUMNS``) are compared in
  ``tests/test_reserve_runs.py``. Every other product of the tree is compared by
  ``tools/compare_parent.py`` before each commit. Sofort as shipped runs with every check
  true; the rules of phase B after the block change further columns on purpose, so Sofort as
  shipped is not held to the commit before the block.
- *A point in payment, a point in the run-off:* scratch copies of Sofort set point 1 into
  payment at the valuation date with a guarantee left, and into the run-off of the guarantee
  (``tests/test_sofort_payout.py``, ``IN_PAYMENT`` and ``RUNOFF``): each copy runs in both
  engines of the runner, every check true, and the frame of that point alone differs from
  the run as shipped.

Run against run, never against a stored number.
"""
from __future__ import annotations

import subprocess
import sys

import pytest

from helpers import (MODELS, ROOT, RUNNER, TOOLS_DIR, block_report_commit, edit_point,
                     load_tool, once_per_session, parse_output, product_copy)
from test_schema_second_run import differing, frames
from test_sofort_payout import IN_PAYMENT, RUNOFF

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
compare_parent = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")

SOFORT = "sofortrente"
PROJECTION = f"products/{SOFORT}/{MODELS[SOFORT]}/Projection/__init__.py"
# the heading of the report that closes the block of Sofort on the payout of the core
BLOCK = "### Block 29: the Sofortrente on the payout of the core"
# the columns of the payout and what follows from them
PAYOUT_COLUMNS = {"pols_if", "annuity_payments", "claims_guarantee", "claims_refund",
                  "claims_survivor", "expenses", "liability_cf", "net_cf"}
CASES = {"in-payment": IN_PAYMENT, "runoff": RUNOFF}
# the columns of the reserve, which the hooks of the reserve move from the conclusion on
# (tests/test_reserve_runs.py)
RESERVE_COLUMNS = {"res_tariff", "zzr"}


def reference_commit() -> str:
    """The commit before Sofort read the payout of the core, ``HEAD`` before that commit."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           "def annuitant_alive", "--", PROJECTION],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return f"{found[0]}^" if found else "HEAD"


@pytest.fixture(scope="module")
def sofort_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: Sofort at the reference
    commit and at the report of its block (``None`` before that report) and the copies with
    point 1 in payment and in the run-off, each copy in both engines."""
    def run(base):
        tree = base / "reference"
        compare_parent.unpack(reference_commit(), tree)
        results = {}
        done = run_cache.run(tree, SOFORT, base / "reference-out", timeout=1800)
        results["reference"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "reference-out" / "result_cf.csv")
        results["block"] = None
        block = block_report_commit(BLOCK)
        if block:
            tree = base / "block"
            compare_parent.unpack(block, tree)
            done = run_cache.run(tree, SOFORT, base / "block-out", timeout=1800)
            results["block"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "block-out" / "result_cf.csv")
        for case, (point_id, changes) in CASES.items():
            folder = product_copy(base, SOFORT, case)
            edit_point(folder, point_id, **changes)
            done = run_cache.run(ROOT, str(folder), base / f"{case}-out", timeout=1800)
            results[case] = (done.returncode, parse_output(done.stdout), done.stderr,
                             base / f"{case}-out" / "result_cf.csv")
            done = subprocess.run([sys.executable, str(RUNNER), str(folder), "--engine",
                                   "modelx"], cwd=ROOT, capture_output=True, text=True,
                                  timeout=1800)
            results[f"{case}-modelx"] = (done.returncode, parse_output(done.stdout),
                                         done.stderr, None)
        return results

    return once_per_session(tmp_path_factory, "sofort-payout", run)


def table(data: bytes) -> tuple[list[str], dict[int, dict[int, list[str]]]]:
    lines = data.decode("ascii").split("\n")
    header = lines[0].split(",")
    rows: dict[int, dict[int, list[str]]] = {}
    for line in lines[1:-1]:
        fields = line.split(",")
        rows.setdefault(int(fields[0]), {})[int(fields[1])] = fields
    return header, rows


def test_only_the_payout_moves_and_only_from_rentenbeginn(runs, sofort_runs, product_models):
    code, output, stderr, path = sofort_runs["reference"]
    assert code == 0 and "FAILED" not in stderr, stderr
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[SOFORT]
    assert shipped_code == 0 and shipped_output["checks"] == "all true", shipped_stderr
    if sofort_runs["block"] is not None:
        block_code, block_output, block_stderr, shipped_path = sofort_runs["block"]
        assert block_code == 0 and block_output["checks"] == "all true", block_stderr
    old_header, old = table(path.read_bytes())
    header, new = table(shipped_path.read_bytes())
    assert old_header == header and sorted(old) == sorted(new)
    projection = product_models(SOFORT).Projection
    moved = set()
    for point_id, months in old.items():
        start = projection[point_id].annuity_start_mth()
        assert sorted(months) == sorted(new[point_id]), point_id
        for t, fields in months.items():
            for column, value in zip(header[2:], fields[2:]):
                if column in RESERVE_COLUMNS:
                    continue
                if new[point_id][t][header.index(column)] != value:
                    assert column in PAYOUT_COLUMNS, (point_id, t, column)
                    assert projection[point_id].duration_mth(t) >= start, (point_id, t,
                                                                           column)
                    moved.add(column)
    assert moved <= PAYOUT_COLUMNS and "premiums" not in moved


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_point_in_payment_or_in_the_runoff_runs_and_changes_its_own_frame(case, runs,
                                                                           sofort_runs):
    code, output, stderr, path = sofort_runs[case]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    shipped = runs[SOFORT][3].read_bytes()
    assert differing(frames(shipped), frames(path.read_bytes())) == [CASES[case][0]]
    code, output, stderr, _path = sofort_runs[f"{case}-modelx"]
    assert code == 0 and output["checks"] == "all true", stderr
    assert output["sha256"] == sofort_runs[case][1]["sha256"]
