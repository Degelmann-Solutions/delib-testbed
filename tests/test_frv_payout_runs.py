"""The fondsgebundene RV on the payout of the core, run against run (``docs/core.md``, "The
FRV on the payout of the core").

- *Only the payout moves* (oracle 1): the run of FRV at the end of its block on the payout
  of the core (the commit of its report in ``docs/vorbau.md``, ``BLOCK``; FRV as shipped
  while that report is not yet made) beside the run of FRV at the commit before FRV ran over
  the payout (the parent of the commit that gave FRV its ``payout_t``, unpacked with
  ``git archive`` as ``tools/compare_parent.py`` unpacks a commit; ``HEAD`` while that
  commit is not yet made): every point raises nowhere, every check is true, every row of the
  old run stands in the new one, the new rows lie from the point's *Rentenbeginn* on, and a
  value differs only from *Rentenbeginn* on, but ``claims_maturity`` in the last month of
  the deferment, whose end is *Rentenbeginn*, which is now the capital not annuitised.
  *Rentenbeginn* is ``payout_t()`` of the tree whose run is compared, the block's model read
  from its tree: a rule after the block moves it on purpose (the call of the annuity in the
  call phase before the agreed *Rentenbeginn*, ``payout_call_mth()``, on point 19). Every
  other product of the tree is compared by ``tools/compare_parent.py`` before each commit.
  FRV as shipped runs with every check true; the rules of phase B after the block change
  further columns on purpose, so FRV as shipped is not held to the commit before the block.
- *A share annuitised, a refund on death:* a scratch copy of FRV gives point 7 the share 0.5
  and the form ``capital_less_annuity``; it runs in both engines of the runner, every check
  true, and the frame of that point alone differs from the run as shipped.

Run against run, never against a stored number.
"""
from __future__ import annotations

import subprocess

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, block_report_commit, edit_point, load_tool,
                     once_per_session, parse_output, product_copy, read_points)
from test_rv_payout_runs import table
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
compare_parent = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")

FRV = "fondsgebundene_rentenversicherung"
PROJECTION = f"products/{FRV}/{MODELS[FRV]}/Projection/__init__.py"
# the heading of the report that closes the block of FRV on the payout of the core
BLOCK = "### Block 32: the fondsgebundene RV on the payout of the core"
CASES = {"share": (7, {"annuitize_share": "0.5",
                       "annuity_death_form": "capital_less_annuity"})}


def reference_commit() -> str:
    """The commit before FRV ran over the payout, ``HEAD`` before that commit."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           "def payout_t():", "--", PROJECTION],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return f"{found[0]}^" if found else "HEAD"


def payout_starts(tree) -> dict[int, int]:
    """``{point: payout_t()}``, the month of *Rentenbeginn* of every point of FRV in ``tree``,
    the model of that tree read for this alone and closed."""
    folder = tree / "products" / FRV
    model = mx.read_model(folder / MODELS[FRV], name="FrvPayoutBlock")
    try:
        return {point_id: model.Projection[point_id].payout_t()
                for point_id in read_points(folder)[1]}
    finally:
        model.close()


@pytest.fixture(scope="module")
def frv_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: FRV at the reference commit
    and at the report of its block (``None`` before that report) and the copy, in the export
    engine and under ``--engine modelx``; under ``"block-start"`` the month of *Rentenbeginn*
    of every point at the report of the block (``None`` before that report)."""
    def run(base):
        tree = base / "reference"
        compare_parent.unpack(reference_commit(), tree)
        results = {}
        done = run_cache.run(tree, FRV, base / "reference-out", timeout=1800)
        results["reference"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "reference-out" / "result_cf.csv")
        results["block"] = None
        results["block-start"] = None
        block = block_report_commit(BLOCK)
        if block:
            tree = base / "block"
            compare_parent.unpack(block, tree)
            done = run_cache.run(tree, FRV, base / "block-out", timeout=1800)
            results["block"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "block-out" / "result_cf.csv")
            results["block-start"] = payout_starts(tree)
        for case, (point_id, changes) in CASES.items():
            folder = product_copy(base, FRV, case)
            edit_point(folder, point_id, **changes)
            done = run_cache.run(ROOT, str(folder), base / f"{case}-out", timeout=1800)
            results[case] = (done.returncode, parse_output(done.stdout), done.stderr,
                             base / f"{case}-out" / "result_cf.csv")
            done = run_cache.run(ROOT, str(folder), args=["--engine", "modelx"],
                                 timeout=1800)
            results[f"{case}-modelx"] = (done.returncode, parse_output(done.stdout),
                                         done.stderr, None)
        return results

    return once_per_session(tmp_path_factory, "frv-payout", run)


def test_only_the_payout_moves_and_only_from_rentenbeginn(runs, frv_runs, product_models):
    code, output, stderr, path = frv_runs["reference"]
    assert code == 0 and "FAILED" not in stderr, stderr
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[FRV]
    assert shipped_code == 0 and shipped_output["checks"] == "all true", shipped_stderr
    if frv_runs["block"] is not None:
        block_code, block_output, block_stderr, shipped_path = frv_runs["block"]
        assert block_code == 0 and block_output["checks"] == "all true", block_stderr
    old_header, old = table(path.read_bytes())
    header, new = table(shipped_path.read_bytes())
    assert old_header == header and sorted(old) == sorted(new)
    # Rentenbeginn of the tree whose frame is compared: the block's, where its report is made
    starts = frv_runs["block-start"]
    if starts is None:
        projection = product_models(FRV).Projection
        starts = {point_id: projection[point_id].payout_t() for point_id in old}
    moved = set()
    for point_id, months in old.items():
        start = starts[point_id]
        assert set(months) <= set(new[point_id]), point_id
        assert all(t >= start for t in set(new[point_id]) - set(months)), point_id
        assert max(months) == start - 1, point_id
        for t, fields in months.items():
            for column, value in zip(old_header[2:], fields[2:]):
                if new[point_id][t][header.index(column)] != value:
                    assert t == start - 1 and column == "claims_maturity", (point_id, t, column)
                    moved.add(column)
    assert moved == {"claims_maturity"}


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_copy_runs_in_both_engines_and_changes_its_own_frame(case, runs, frv_runs):
    code, output, stderr, path = frv_runs[case]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    shipped = runs[FRV][3].read_bytes()
    assert differing(frames(shipped), frames(path.read_bytes())) == [CASES[case][0]]
    code, output, stderr, _path = frv_runs[f"{case}-modelx"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true" and output["engine"] == "modelx"
