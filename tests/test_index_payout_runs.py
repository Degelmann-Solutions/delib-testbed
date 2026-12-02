"""The Indexpolice on the payout of the core, run against run (``docs/core.md``, "The
Indexpolice on the payout of the core").

- *Only the payout moves* (oracle 1): the run of the Indexpolice at the end of its block on
  the payout of the core (the commit of its report in ``docs/vorbau.md``, ``BLOCK``; the
  Indexpolice as shipped while that report is not yet made) beside its run at the commit
  before it ran over the payout (the parent of the commit that gave it its ``payout_t``,
  unpacked with ``git archive`` as ``tools/compare_parent.py`` unpacks a commit; ``HEAD``
  while that commit is not yet made): every point raises nowhere, every check is true, every
  row of the old run stands in the new one, the new rows lie from the point's *Rentenbeginn*
  on, and a value differs only from the month of *Rentenbeginn* on, the last month of the
  accumulation, whose end is *Rentenbeginn*, and there only in ``claims_maturity``, now the
  capital not annuitised, and in ``net_cf`` and ``liability_cf`` with it. Every other
  product of the tree is compared by ``tools/compare_parent.py`` before each commit. The
  Indexpolice as shipped runs with every check true; the rules of phase B after the block
  change further columns on purpose, so the Indexpolice as shipped is not held to the commit
  before the block.
- *The tables by policy year end with the accumulation:* a scratch copy whose surrender,
  surplus, election, index-return and index-parameter tables hold no row from the longest
  accumulation of the shipped points on gives the run as shipped, every check true.
- *A capital choice and the options of the payout:* a scratch copy gives point 1
  ``ann_option`` ``cash``, another gives point 8 the values of ``helpers.INDEX_PAYOUT_POINTS``
  for schema point 21 (a start a year early, a quarterly *Zeitrente* in arrears rising by
  1 %, a guarantee, a refund, the guaranteed factor alone and a survivor's share); each runs
  in both engines of the runner, every check true, and the frame of that point alone
  differs from the run as shipped.

Run against run, never against a stored number.
"""
from __future__ import annotations

import csv
import subprocess

import pytest

from helpers import (INDEX_PAYOUT_POINTS, MODELS, PRODUCTS_DIR, ROOT, TOOLS_DIR,
                     block_report_commit, edit_point, load_tool, once_per_session, parse_output,
                     product_copy)
from test_rv_payout_runs import table
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
compare_parent = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")

INDEX = "indexpolice"
PROJECTION = f"products/{INDEX}/{MODELS[INDEX]}/Projection/__init__.py"
# the heading of the report that closes the block of the Indexpolice on the payout of the core
BLOCK = "### Block 33: the Indexpolice on the payout of the core"
# the columns of the reserve, which the hooks of the reserve move (tests/test_reserve_runs.py)
RESERVE_COLUMNS = {"res_tariff", "zzr", "res_guar"}
CASES = {"cash": (1, {"ann_option": "cash"}), "options": (8, INDEX_PAYOUT_POINTS[21])}
YEAR_TABLES = ("lapse_table.csv", "surplus_rate_table.csv", "election_table.csv",
               "index_return_table.csv", "index_param_table.csv")


def reference_commit() -> str:
    """The commit before the Indexpolice ran over the payout, ``HEAD`` before that commit."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           "def payout_t():", "--", PROJECTION],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return f"{found[0]}^" if found else "HEAD"


def longest_accumulation() -> int:
    """The most policy years up to *Rentenbeginn* of a shipped point, read off the table."""
    with open(PRODUCTS_DIR / INDEX / "model_point_table.csv", newline="",
              encoding="ascii") as f:
        return max(int(row["ret_age"]) - int(row["issue_age"]) for row in csv.DictReader(f))


def drop_late_rows(folder, first: int) -> None:
    """Drop the rows of the policy years ``first`` and later from the tables by policy year."""
    for name in YEAR_TABLES:
        path = folder / name
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader)
            rows = [row for row in reader if int(row[header.index("t")]) < first]
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)


@pytest.fixture(scope="module")
def index_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: the Indexpolice at the
    reference commit and at the report of its block (``None`` before that report), the copy
    without the late rows and the copy of the capital choice, this one in the export engine
    and under ``--engine modelx``."""
    def run(base):
        tree = base / "reference"
        compare_parent.unpack(reference_commit(), tree)
        results = {}
        done = run_cache.run(tree, INDEX, base / "reference-out", timeout=1800)
        results["reference"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "reference-out" / "result_cf.csv")
        results["block"] = None
        block = block_report_commit(BLOCK)
        if block:
            tree = base / "block"
            compare_parent.unpack(block, tree)
            done = run_cache.run(tree, INDEX, base / "block-out", timeout=1800)
            results["block"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "block-out" / "result_cf.csv")
        folder = product_copy(base, INDEX, "tables")
        drop_late_rows(folder, longest_accumulation())
        done = run_cache.run(ROOT, str(folder), base / "tables-out", timeout=1800)
        results["tables"] = (done.returncode, parse_output(done.stdout), done.stderr,
                             base / "tables-out" / "result_cf.csv")
        for case, (point_id, changes) in CASES.items():
            folder = product_copy(base, INDEX, case)
            edit_point(folder, point_id, **changes)
            done = run_cache.run(ROOT, str(folder), base / f"{case}-out", timeout=1800)
            results[case] = (done.returncode, parse_output(done.stdout), done.stderr,
                             base / f"{case}-out" / "result_cf.csv")
            done = run_cache.run(ROOT, str(folder), args=["--engine", "modelx"],
                                 timeout=1800)
            results[f"{case}-modelx"] = (done.returncode, parse_output(done.stdout),
                                         done.stderr, None)
        return results

    return once_per_session(tmp_path_factory, "index-payout", run)


def test_only_the_payout_moves_and_only_from_rentenbeginn(runs, index_runs, product_models):
    code, output, stderr, path = index_runs["reference"]
    assert code == 0 and "FAILED" not in stderr, stderr
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[INDEX]
    assert shipped_code == 0 and shipped_output["checks"] == "all true", shipped_stderr
    if index_runs["block"] is not None:
        block_code, block_output, block_stderr, shipped_path = index_runs["block"]
        assert block_code == 0 and block_output["checks"] == "all true", block_stderr
    old_header, old = table(path.read_bytes())
    header, new = table(shipped_path.read_bytes())
    assert old_header == header and sorted(old) == sorted(new)
    projection = product_models(INDEX).Projection
    last_month = {"claims_maturity", "net_cf", "liability_cf"}
    for point_id, months in old.items():
        start = projection[point_id].payout_t()
        assert set(months) <= set(new[point_id]), point_id
        assert all(t >= start for t in set(new[point_id]) - set(months)), point_id
        assert max(months) == start - 1, point_id
        for t, fields in months.items():
            for column, value in zip(old_header[2:], fields[2:]):
                if column in RESERVE_COLUMNS:
                    continue
                if new[point_id][t][header.index(column)] != value:
                    assert t == start - 1 and column in last_month, (point_id, t, column)


def test_no_table_by_policy_year_is_read_beyond_the_accumulation(runs, index_runs):
    code, output, stderr, path = index_runs["tables"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert path.read_bytes() == runs[INDEX][3].read_bytes()


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_copy_runs_in_both_engines_and_changes_its_own_frame(case, runs, index_runs):
    code, output, stderr, path = index_runs[case]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    shipped = runs[INDEX][3].read_bytes()
    assert differing(frames(shipped), frames(path.read_bytes())) == [CASES[case][0]]
    code, output, stderr, _path = index_runs[f"{case}-modelx"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true" and output["engine"] == "modelx"
