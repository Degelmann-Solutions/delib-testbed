"""The transform cache of the runner ``tools/run_baseline.py`` writes, for every product, the
package the serial export writes, cold and warm.

Split from ``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import sys

import pytest

from helpers import counting_export, exported_sources, load_runner


def no_pool(runner, monkeypatch) -> None:
    """Make any process pool raise, so an export that needs a transform fails loudly."""
    class NoPool:
        def __init__(self, *args, **kwargs):
            raise AssertionError("a transform ran although every piece was cached")

    monkeypatch.setattr(runner, "ProcessPoolExecutor", NoPool)


@pytest.mark.parametrize("product", load_runner().product_names())
def test_cached_export_writes_the_same_package_cold_and_warm(tmp_path, monkeypatch, product):
    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    cache = tmp_path / "cache"
    model = runner.mx.read_model(runner.model_dir(runner.PRODUCTS_DIR / product))
    try:
        runner.export_model(model, tmp_path / "serial", 1)
        calls = counting_export(runner, monkeypatch)
        runner.export_model(model, tmp_path / "cold", 24, cache)
        assert len(calls) == 1  # the parallel path ran, no fallback
        assert any(cache.iterdir())
        no_pool(runner, monkeypatch)
        runner.export_model(model, tmp_path / "warm", 24, cache)
        assert len(calls) == 2
    finally:
        model.close()
    serial = exported_sources(tmp_path / "serial")
    assert serial and exported_sources(tmp_path / "cold") == serial
    assert exported_sources(tmp_path / "warm") == serial
