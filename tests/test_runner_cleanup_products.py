"""The per-contract cleanup of the runner ``tools/run_baseline.py`` on every product: with
the collector off, no deleted point's item survives its ``del``.

Split from ``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import pytest

from helpers import ROOT, load_runner, run_without_garbage_collection


@pytest.mark.parametrize("product", load_runner().product_names())
def test_cleanup_frees_every_exported_itemspace_of_every_product(monkeypatch, product):
    folder = ROOT / "products" / product
    count, failures, keys, survivors = run_without_garbage_collection(folder, monkeypatch)
    assert failures == []
    assert keys == list(range(1, count + 1)) and count > 0
    assert survivors == []
