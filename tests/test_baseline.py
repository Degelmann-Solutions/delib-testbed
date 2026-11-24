"""Every product runs on its shipped model points, and the written file reads back exactly.

For every product the runner runs on the shipped model points and writes its
``result_cf.csv`` to a temporary folder. The tests check the run itself (exit status, every
check true, every point of the model point table run) and read the written file back to
the hash the same run printed, which proves that the file round-trips exactly. Nothing is
compared with a stored value: the repository holds no result files and no pinned hashes
(``docs/vorbau.md``); whether a change moves a result is shown by comparing two runs.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys

import numpy as np
import pytest

from helpers import MODELS, PRODUCTS_DIR, ROOT, RUNNER, parse_output

PRODUCTS = sorted(MODELS)


def recipe_hash_of_csv(data: bytes) -> str:
    """The runner's hash recipe, recomputed from a written ``result_cf.csv``."""
    lines = data.decode("ascii").split("\n")
    assert lines[-1] == "", "the file ends with a line end"
    header = lines[0].split(",")
    assert header[:2] == ["point_id", "t"]
    columns = header[2:]
    rows: dict[int, list[list[str]]] = {}
    for line in lines[1:-1]:
        fields = line.split(",")
        assert len(fields) == len(header)
        rows.setdefault(int(fields[0]), []).append(fields[1:])
    assert list(rows) == sorted(rows), "points are ascending"
    digest = hashlib.sha256()
    for point_id, point_rows in rows.items():
        index = np.array([int(r[0]) for r in point_rows], dtype="<i8")
        values = np.array([[float(v) for v in r[1:]] for r in point_rows], dtype="<f8")
        digest.update((f"point_id={point_id}\n"
                       f"columns={','.join(columns)}\n"
                       f"shape={values.shape[0]},{values.shape[1]}\n").encode("utf-8"))
        digest.update(index.tobytes())
        digest.update(values.tobytes(order="C"))
    return digest.hexdigest()


def shipped_points(product: str) -> int:
    """The number of rows of the product's model point table."""
    text = (PRODUCTS_DIR / product / "model_point_table.csv").read_text(encoding="utf-8")
    return len([line for line in text.split("\n")[1:] if line])


@pytest.fixture(scope="session")
def runs(tmp_path_factory):
    """Run every product with ``--write`` to a temporary folder, all in parallel processes."""
    out = tmp_path_factory.mktemp("written")
    processes = {
        product: subprocess.Popen(
            [sys.executable, str(RUNNER), product, "--write", "--out", str(out / product)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for product in PRODUCTS}
    results = {}
    for product, process in processes.items():
        stdout, stderr = process.communicate(timeout=900)
        results[product] = (process.returncode, parse_output(stdout), stderr,
                            out / product / "result_cf.csv")
    return results


def test_every_product_folder_is_run():
    assert {p.name for p in PRODUCTS_DIR.iterdir() if p.is_dir()} == set(PRODUCTS)


@pytest.mark.parametrize("product", PRODUCTS)
def test_runner_finds_checks(runs, product):
    checks = runs[product][1]["check cells"].split(",")
    assert checks and all(name.startswith("check_") for name in checks)
    assert checks == sorted(set(checks))


@pytest.mark.parametrize("product", PRODUCTS)
def test_product_runs_every_shipped_point_with_all_checks_true(runs, product):
    code, output, stderr, _ = runs[product]
    assert code == 0, stderr
    assert output["checks"] == "all true"
    assert int(output["model points"]) == shipped_points(product)


@pytest.mark.parametrize("product", PRODUCTS)
def test_written_file_reads_back_to_the_printed_hash(runs, product):
    _, output, _, path = runs[product]
    written = path.read_bytes()
    assert b"\r" not in written
    assert recipe_hash_of_csv(written) == output["sha256"]
    assert len({line.split(b",", 1)[0] for line in written.split(b"\n")[1:-1]}) == (
        shipped_points(product))


@pytest.mark.parametrize("product", PRODUCTS)
def test_run_script_prints_without_error(product):
    """Each product's ``run.py``, the hand-run demo, exits 0 and prints its checks.

    No other test runs these scripts; Sofort's crashed at its check loop for nine days
    because it called the core's ``check_net_cf_tol(t)`` without ``t``.
    """
    done = subprocess.run([sys.executable, str(ROOT / "products" / product / "run.py")],
                          capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr
    assert "checks" in done.stdout
