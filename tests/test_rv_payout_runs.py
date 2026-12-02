"""The klassische RV on the payout of the core, run against run (``docs/core.md``, "The
klassische RV on the payout of the core").

- *Only the payout moves:* the run of RV at the end of its block on the payout of the core
  (the commit of its report in ``docs/vorbau.md``, ``BLOCK``; RV as shipped while that
  report is not yet made) beside the run of RV at the commit before RV read the payout of
  the core (the parent of the commit that brought RV's ``in_deferment``, unpacked with
  ``git archive`` as ``tools/compare_parent.py`` unpacks a commit; ``HEAD`` while that
  commit is not yet made): every point raises nowhere, every check is true, and a value
  differs only in a column of the payout (``PAYOUT_COLUMNS``) and only from the month of the
  point's *Rentenbeginn* on (the *Kapitalabfindung* from the month before it, at whose end
  it is paid). Every other product of the tree is compared by ``tools/compare_parent.py``
  before each commit. RV as shipped runs with every check true; the rules of phase B after
  the block change further columns on purpose, so RV as shipped is not held to the commit
  before the block.
- *A point in payment, a survivor's annuity:* a scratch copy of RV sets a shipped point
  into payment at the valuation date (``claim_status`` ``annuity`` with its values in
  payment), another gives a point the tariff ``rente_hinterbliebene`` with a second life and
  ``survivor_share``: each copy runs, every check true, and the frame of that point alone
  differs from the run as shipped.

Run against run, never against a stored number.
"""
from __future__ import annotations

import subprocess

import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, block_report_commit, edit_point, load_tool,
                     once_per_session, parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
compare_parent = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")

RV = "klassische_rentenversicherung"
PROJECTION = f"products/{RV}/{MODELS[RV]}/Projection/__init__.py"
# the heading of the report that closes the block of RV on the payout of the core
BLOCK = "### Block 28: the klassische RV on the payout of the core"
# the columns of the payout and what follows from them
PAYOUT_COLUMNS = {"pols_annuity", "annuity_payments", "annuity_guar", "claims_annuity_bonus",
                  "claims_guarantee", "claims_survivor", "claims_commutation", "net_cf",
                  "liability_cf"}
# the columns of the reserve, which the hooks of the reserve move (tests/test_reserve_runs.py)
RESERVE_COLUMNS = {"res_tariff", "zzr"}
IN_PAYMENT = (1, {"claim_status": "annuity", "duration_m_init": "240",
                  "annuity_duration_m_init": "36", "annuity_pp_init": "6000.0",
                  "annuity_sur_pp_init": "600.0", "guarantee_m_left_init": "84"})
SURVIVOR = (4, {"tariff_id": "rente_hinterbliebene", "lives": "2", "issue_age2": "43",
                "birth_year2": "1984", "sex2": "M", "survivor_share": "0.6"})
CASES = {"in-payment": IN_PAYMENT, "survivor": SURVIVOR}


def reference_commit() -> str:
    """The commit before RV read the payout of the core, ``HEAD`` before that commit."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           "def in_deferment", "--", PROJECTION],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return f"{found[0]}^" if found else "HEAD"


@pytest.fixture(scope="module")
def rv_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: RV at the reference commit
    and at the report of its block (``None`` before that report) and the copy with a point
    in payment."""
    def run(base):
        tree = base / "reference"
        compare_parent.unpack(reference_commit(), tree)
        results = {}
        done = run_cache.run(tree, RV, base / "reference-out", timeout=1800)
        results["reference"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "reference-out" / "result_cf.csv")
        results["block"] = None
        block = block_report_commit(BLOCK)
        if block:
            tree = base / "block"
            compare_parent.unpack(block, tree)
            done = run_cache.run(tree, RV, base / "block-out", timeout=1800)
            results["block"] = (done.returncode, parse_output(done.stdout), done.stderr,
                                base / "block-out" / "result_cf.csv")
        for case, (point_id, changes) in CASES.items():
            folder = product_copy(base, RV, case)
            edit_point(folder, point_id, **changes)
            done = run_cache.run(ROOT, str(folder), base / f"{case}-out", timeout=1800)
            results[case] = (done.returncode, parse_output(done.stdout), done.stderr,
                             base / f"{case}-out" / "result_cf.csv")
        return results

    return once_per_session(tmp_path_factory, "rv-payout", run)


def table(data: bytes) -> tuple[list[str], dict[int, dict[int, list[str]]]]:
    lines = data.decode("ascii").split("\n")
    header = lines[0].split(",")
    rows: dict[int, dict[int, list[str]]] = {}
    for line in lines[1:-1]:
        fields = line.split(",")
        rows.setdefault(int(fields[0]), {})[int(fields[1])] = fields
    return header, rows


def test_only_the_payout_moves_and_only_from_rentenbeginn(runs, rv_runs, product_models):
    code, output, stderr, path = rv_runs["reference"]
    assert code == 0 and "FAILED" not in stderr, stderr
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[RV]
    assert shipped_code == 0 and shipped_output["checks"] == "all true", shipped_stderr
    if rv_runs["block"] is not None:
        block_code, block_output, block_stderr, shipped_path = rv_runs["block"]
        assert block_code == 0 and block_output["checks"] == "all true", block_stderr
    old_header, old = table(path.read_bytes())
    header, new = table(shipped_path.read_bytes())
    assert set(old_header) <= set(header) and sorted(old) == sorted(new)
    projection = product_models(RV).Projection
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
                    first = start - 1 if column == "claims_commutation" else start
                    assert projection[point_id].duration_mth(t) >= first, (point_id, t, column)
                    moved.add(column)
    assert moved <= PAYOUT_COLUMNS


@pytest.mark.parametrize("case", sorted(CASES))
def test_a_point_in_payment_or_with_a_survivor_runs_and_changes_its_own_frame(case, runs,
                                                                             rv_runs):
    code, output, stderr, path = rv_runs[case]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    shipped = runs[RV][3].read_bytes()
    assert differing(frames(shipped), frames(path.read_bytes())) == [CASES[case][0]]
