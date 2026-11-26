"""The per-contract cleanup of the runner ``tools/run_baseline.py`` on one product: every
point's ItemSpace is deleted, also of a raising point, and freed without garbage collection.

Split from ``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import re
import sys

import pytest

from helpers import (RUNNER_POINTS as N_POINTS, RUNNER_PRODUCT as PRODUCT, edit_point, load_runner,
                     product_copy, run_without_garbage_collection)


@pytest.mark.parametrize("engine", ["export", "modelx"])
@pytest.mark.parametrize("cleanup", [True, False])
def test_cleanup_deletes_every_itemspace_also_of_raising_points(tmp_path, monkeypatch, cleanup, engine):
    import importlib

    from modelx.core.space import UserSpace

    raises = product_copy(tmp_path, PRODUCT, "raises")
    edit_point(raises, 2, nvg_schedule_id="nosuch")
    edit_point(raises, 13, nvg_schedule_id="nosuch")
    deleted = []

    def spy_on(cls):
        original = cls.__delitem__

        def spy(self, key):
            deleted.append(key)
            return original(self, key)

        monkeypatch.setattr(cls, "__delitem__", spy)

    if engine == "modelx":
        spy_on(UserSpace)
    else:
        import_module = importlib.import_module

        def spying_import(name, *args, **kwargs):
            module = import_module(name, *args, **kwargs)
            if name.startswith("_delib_export_"):
                spy_on(type(module.mx_model.Projection))
            return module

        monkeypatch.setattr(importlib, "import_module", spying_import)
    runner = load_runner()
    count, _checks, _sha, failures, _lines, digests = runner.run_product(raises, cleanup=cleanup,
                                                                        engine=engine)
    assert count == N_POINTS
    assert {int(re.match(r"point (\d+):", f).group(1)) for f in failures} == {2, 13}
    assert sorted(digests) == [i for i in range(1, N_POINTS + 1) if i not in (2, 13)]
    assert deleted == (list(range(1, N_POINTS + 1)) if cleanup else [])
    assert not [k for k in sys.modules if k.startswith("_delib_export_")]
    assert not [p for p in sys.path if "delib-export-" in p]


def test_cleanup_frees_every_exported_itemspace_without_garbage_collection(tmp_path, monkeypatch):
    """With the collector off, no deleted point's item survives its ``del``: the runner broke
    the item's reference cycles first. Points 2 and 13 raise, so their release runs too."""
    raises = product_copy(tmp_path, PRODUCT, "raises")
    edit_point(raises, 2, nvg_schedule_id="nosuch")
    edit_point(raises, 13, nvg_schedule_id="nosuch")
    count, failures, keys, survivors = run_without_garbage_collection(raises, monkeypatch)
    assert count == N_POINTS and len(failures) == 2
    assert keys == list(range(1, N_POINTS + 1))
    assert survivors == []


def test_release_leaves_an_item_without_export_internals_alone():
    runner = load_runner()
    item = type("Item", (), {"_space": "kept", "_v_result_cf_columns": "kept"})()
    runner.release_item(item)
    assert item._space == "kept" and item._v_result_cf_columns == "kept"
