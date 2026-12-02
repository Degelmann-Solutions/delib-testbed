"""The reserve and the *Zinszusatzreserve* of the products whose hooks the block of the
account products and the Sofortrente gives its flows, and of BU and Pflege, whose reserves
are recursions of their own over their ledgers, run against run (``docs/core.md``, "The reserve and the
Zinszusatzreserve", rules 1 to 3, "The reserve of a product with claim cohorts").

- *Only the reserve moves:* the run of each product at the commit that brought the product's
  marker, ``RESERVE_PRODUCTS``, the commit whose hooks gave the reserve its flows, beside its
  run at the parent of that commit (both unpacked with ``git archive`` as
  ``tools/compare_parent.py`` unpacks a commit; the product as shipped beside ``HEAD`` while
  that commit is not yet made): every point raises nowhere, every check is true, and a value
  differs only in a column of the reserve (``RESERVE_COLUMNS``), on some point. The product
  as shipped runs with every check true; the rules of phase B after that commit change
  further columns on purpose, so the product as shipped is not held to the parent.
- *Both engines:* the product as shipped runs on the traced modelx model as well, every check
  true, with the hash of the export engine.
- *The Zinszusatzreserve where the interest lies above the Referenzzins* (oracle 3): a product
  none of whose shipped points states a *Rechnungszins* above the *Referenzzins* runs a
  scratch copy whose point ``FIXTURE_POINT`` states 3 %, in both engines, every check true;
  the frame of that point alone differs from the run as shipped, and its ``zzr`` is above 0
  in its first month.

Run against run, never against a stored number.
"""
from __future__ import annotations

import subprocess
import sys

import pytest

from helpers import (MODELS, ROOT, RUNNER, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
compare_parent = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")

# The products of the block and the definition their commit brought into their Projection.
RESERVE_PRODUCTS = {"sofortrente": "def res_pols",
                    "klassische_rentenversicherung": "def res_by_account",
                    "riester_rente": "def res_by_account",
                    "basisrente": "def res_by_account",
                    "indexpolice": "def res_by_account",
                    "berufsunfaehigkeit": "def res_sweep",
                    "pflegerentenversicherung": "def res_sweep"}
# The columns of the reserve.
RESERVE_COLUMNS = {"res_tariff", "zzr", "res_guar", "res_claim", "res_active"}
# The products none of whose shipped points states a Rechnungszins above the Referenzzins,
# and the point their scratch copy gives the fixture's 3 % (the Indexpolice: a point in force
# with an account; at the conclusion of a point on regular premiums the value of its future
# premiums at the Referenzzins may outweigh that of its benefits, and the core floors no
# Zinszusatzreserve at 0; BU: its point in claim at the valuation date; Pflege: its point in
# grade 3 at the valuation date).
FIXTURE_POINT: dict[str, int] = {"riester_rente": 1, "indexpolice": 8,
                                 "berufsunfaehigkeit": 7, "pflegerentenversicherung": 12}
FIXTURE_RATE = "0.0300"


def projection_file(product: str) -> str:
    return f"products/{product}/{MODELS[product]}/Projection/__init__.py"


def marker_commit(product: str) -> str | None:
    """The commit whose hooks gave the product's reserve its flows, the first that brought its
    marker; ``None`` before that commit."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           RESERVE_PRODUCTS[product], "--", projection_file(product)],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return found[0] if found else None


def reference_commit(product: str) -> str:
    """The commit before the product's hooks gave the reserve its flows, ``HEAD`` before
    that commit."""
    marker = marker_commit(product)
    return f"{marker}^" if marker else "HEAD"


def modelx_run(folder) -> tuple[int, dict[str, str], str]:
    done = subprocess.run([sys.executable, str(RUNNER), str(folder), "--engine", "modelx"],
                          cwd=ROOT, capture_output=True, text=True, timeout=3600)
    return done.returncode, parse_output(done.stdout), done.stderr


@pytest.fixture(scope="module")
def reserve_runs(tmp_path_factory):
    """``{(product, case): (exit status, output, stderr, written file)}``: each product at its
    reference commit, at its marker commit (``None`` before that commit), as shipped on the
    modelx engine, and its fixture copy in both engines."""
    def run(base):
        results = {}
        for product in RESERVE_PRODUCTS:
            tree = base / f"{product}-reference"
            compare_parent.unpack(reference_commit(product), tree)
            done = run_cache.run(tree, product, base / f"{product}-reference-out",
                                 timeout=1800)
            results[product, "reference"] = (done.returncode, parse_output(done.stdout),
                                             done.stderr,
                                             base / f"{product}-reference-out" / "result_cf.csv")
            results[product, "marker"] = None
            marker = marker_commit(product)
            if marker:
                tree = base / f"{product}-marker"
                compare_parent.unpack(marker, tree)
                done = run_cache.run(tree, product, base / f"{product}-marker-out",
                                     timeout=1800)
                results[product, "marker"] = (done.returncode, parse_output(done.stdout),
                                              done.stderr,
                                              base / f"{product}-marker-out" / "result_cf.csv")
            code, output, stderr = modelx_run(ROOT / "products" / product)
            results[product, "modelx"] = (code, output, stderr, None)
            if product in FIXTURE_POINT:
                folder = product_copy(base, product, f"{product}-fixture")
                edit_point(folder, FIXTURE_POINT[product], rechnungszins=FIXTURE_RATE)
                done = run_cache.run(ROOT, str(folder), base / f"{product}-fixture-out",
                                     timeout=1800)
                results[product, "fixture"] = (done.returncode, parse_output(done.stdout),
                                               done.stderr,
                                               base / f"{product}-fixture-out" / "result_cf.csv")
                results[product, "fixture-modelx"] = (*modelx_run(folder), None)
        return results

    return once_per_session(tmp_path_factory, "reserve-runs", run)


def table(data: bytes) -> tuple[list[str], dict[int, dict[int, list[str]]]]:
    lines = data.decode("ascii").split("\n")
    header = lines[0].split(",")
    rows: dict[int, dict[int, list[str]]] = {}
    for line in lines[1:-1]:
        fields = line.split(",")
        rows.setdefault(int(fields[0]), {})[int(fields[1])] = fields
    return header, rows


@pytest.mark.parametrize("product", sorted(RESERVE_PRODUCTS))
def test_only_the_reserve_moves(product, runs, reserve_runs):
    code, output, stderr, path = reserve_runs[product, "reference"]
    assert code == 0 and "FAILED" not in stderr, stderr
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0 and shipped_output["checks"] == "all true", shipped_stderr
    marker = reserve_runs[product, "marker"]
    if marker is not None:
        marker_code, marker_output, marker_stderr, shipped_path = marker
        assert marker_code == 0 and marker_output["checks"] == "all true", marker_stderr
    old_header, old = table(path.read_bytes())
    header, new = table(shipped_path.read_bytes())
    assert old_header == header and sorted(old) == sorted(new)
    moved = set()
    for point_id, months in old.items():
        assert sorted(months) == sorted(new[point_id]), point_id
        for t, fields in months.items():
            for column, value in zip(header[2:], fields[2:]):
                if new[point_id][t][header.index(column)] != value:
                    assert column in RESERVE_COLUMNS, (point_id, t, column)
                    moved.add(column)
    assert "res_tariff" in moved


@pytest.mark.parametrize("product", sorted(RESERVE_PRODUCTS))
def test_the_product_runs_in_both_engines(product, runs, reserve_runs):
    code, output, stderr, _path = reserve_runs[product, "modelx"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["engine"] == "modelx" and output["checks"] == "all true"
    assert output["sha256"] == runs[product][1]["sha256"]


@pytest.mark.parametrize("product", sorted(FIXTURE_POINT))
def test_the_fixture_s_interest_above_the_referenzzins_gives_a_zinszusatzreserve(
        product, runs, reserve_runs):
    point_id = FIXTURE_POINT[product]
    for case in ("fixture", "fixture-modelx"):
        code, output, stderr, _path = reserve_runs[product, case]
        assert code == 0 and "FAILED" not in stderr, (case, stderr)
        assert output["checks"] == "all true", case
    code, output, stderr, path = reserve_runs[product, "fixture"]
    assert output["sha256"] == reserve_runs[product, "fixture-modelx"][1]["sha256"]
    shipped = runs[product][3].read_bytes()
    assert differing(frames(shipped), frames(path.read_bytes())) == [point_id]
    header, rows = table(path.read_bytes())
    first = min(rows[point_id])
    assert float(rows[point_id][first][header.index("zzr")]) > 0.0
