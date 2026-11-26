"""The parallel export of the runner ``tools/run_baseline.py`` writes, for every product,
the package the serial export writes.

Split from ``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import sys

import pytest

from helpers import counting_export, exported_sources, load_runner


@pytest.mark.parametrize("product", load_runner().product_names())
def test_parallel_export_writes_the_same_package(tmp_path, monkeypatch, product):
    runner = load_runner()
    # The pool pickles its function by module name, so the module must be findable.
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    model = runner.mx.read_model(runner.model_dir(runner.PRODUCTS_DIR / product))
    try:
        runner.export_model(model, tmp_path / "serial", 1)
        calls = counting_export(runner, monkeypatch)
        runner.export_model(model, tmp_path / "parallel", 24)
    finally:
        model.close()
    assert len(calls) == 1  # the parallel path ran, no fallback
    serial = exported_sources(tmp_path / "serial")
    assert serial and exported_sources(tmp_path / "parallel") == serial
