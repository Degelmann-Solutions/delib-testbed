"""The modelx engine of the runner ``tools/run_baseline.py`` writes, for every product, what
the export engine writes.

The runs start together in separate processes in a session fixture. Split from
``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import subprocess
import sys

import pytest

from helpers import ROOT, RUNNER, load_runner, parse_output


@pytest.fixture(scope="session")
def modelx_runs(tmp_path_factory):
    """Every product run by name with ``--write`` under each engine, in parallel processes."""
    out = tmp_path_factory.mktemp("modelx_runs")
    processes = {
        (product, engine): subprocess.Popen(
            [sys.executable, str(RUNNER), product, "--engine", engine, "--write",
             "--out", str(out / engine / product)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for product in load_runner().product_names() for engine in ("modelx", "export")}
    results = {}
    for key, process in processes.items():
        stdout, stderr = process.communicate(timeout=1800)
        results[key] = (process.returncode, parse_output(stdout), stderr)
    return out, results


@pytest.mark.parametrize("product", load_runner().product_names())
def test_the_modelx_engine_writes_what_the_export_engine_writes(modelx_runs, product):
    out, results = modelx_runs
    code, output, stderr = results[product, "modelx"]
    assert code == 0, stderr
    assert output["engine"] == "modelx" and output["checks"] == "all true"
    code, exported, stderr = results[product, "export"]
    assert code == 0, stderr
    assert exported["engine"] == "export" and exported["checks"] == "all true"
    assert output["sha256"] == exported["sha256"]
    assert (out / "modelx" / product / "result_cf.csv").read_bytes() == (
        out / "export" / product / "result_cf.csv").read_bytes()
