"""The transform cache of the runner ``tools/run_baseline.py`` on one product: a mutated cell
misses only its own piece, a bad entry is a miss and rewritten, a failed write leaves nothing,
and the cache key and its salt.

Split from ``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import sys

import pytest

from helpers import (RUNNER_FOLDER as FOLDER, RUNNER_PRODUCT as PRODUCT, exported_sources,
                     load_runner)


def test_a_mutated_cell_misses_only_its_own_piece(tmp_path, monkeypatch):
    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    cache = tmp_path / "cache"
    model = runner.mx.read_model(runner.model_dir(FOLDER))
    try:
        runner.export_model(model, tmp_path / "original", 24, cache)
        before = set(cache.iterdir())
        cell = model.Projection.cells["mort_rate_mth"]
        cell.formula = cell.formula.source.replace("1.0 / 12.0", "1.0 / 13.0")
        runner.export_model(model, tmp_path / "mutant_serial", 1)
        runner.export_model(model, tmp_path / "mutant", 24, cache)
    finally:
        model.close()
    assert len(set(cache.iterdir()) - before) == 1  # one new piece, every other one a hit
    assert exported_sources(tmp_path / "mutant") == exported_sources(tmp_path / "mutant_serial")
    assert exported_sources(tmp_path / "mutant") != exported_sources(tmp_path / "original")


def test_an_unreadable_cache_entry_is_a_miss(tmp_path, monkeypatch):
    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    cache = tmp_path / "cache"
    model = runner.mx.read_model(runner.model_dir(FOLDER))
    try:
        runner.export_model(model, tmp_path / "serial", 1)
        runner.export_model(model, tmp_path / "cold", 24, cache)
        entries = sorted(cache.iterdir())
        entries[0].write_bytes(b"not a pickle")
        runner.export_model(model, tmp_path / "repaired", 24, cache)
    finally:
        model.close()
    assert exported_sources(tmp_path / "repaired") == exported_sources(tmp_path / "serial")
    assert sorted(cache.iterdir()) == entries
    runner._cache_get(cache, entries[0].name)  # rewritten: readable again
    assert runner._cache_get(cache, entries[0].name) is not None


@pytest.mark.parametrize("entry", [None, ("code",), ({}, "a", "b"), ("not a dict", "code"),
                                   ({}, b"bytes"), [{}, "code"]])
def test_a_cache_entry_of_the_wrong_shape_is_a_miss_and_rewritten(tmp_path, monkeypatch, entry):
    import pickle

    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    cache = tmp_path / "cache"
    model = runner.mx.read_model(runner.model_dir(FOLDER))
    try:
        runner.export_model(model, tmp_path / "serial", 1)
        runner.export_model(model, tmp_path / "cold", 24, cache)
        entries = sorted(cache.iterdir())
        good = runner._cache_get(cache, entries[0].name)
        entries[0].write_bytes(pickle.dumps(entry))
        assert runner._cache_get(cache, entries[0].name) is None
        runner.export_model(model, tmp_path / "repaired", 24, cache)
    finally:
        model.close()
    assert exported_sources(tmp_path / "repaired") == exported_sources(tmp_path / "serial")
    assert sorted(cache.iterdir()) == entries
    assert runner._cache_get(cache, entries[0].name) == good


@pytest.mark.parametrize("fails", ["dump", "replace"])
def test_a_failed_cache_write_leaves_no_temporary_file(tmp_path, monkeypatch, fails):
    runner = load_runner()
    cache = tmp_path / "cache"

    def boom(*args, **kwargs):
        raise OSError("disk full")

    if fails == "dump":
        monkeypatch.setattr(runner.pickle, "dump", boom)
    else:
        monkeypatch.setattr(runner.os, "replace", boom)
    runner._cache_put(cache, "k" * 64, ({"f": None}, "code"))
    assert list(cache.iterdir()) == []


def test_run_product_with_a_transform_cache_gives_the_same_hash(tmp_path, monkeypatch):
    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    sha = runner.run_product(FOLDER)[2]
    for _ in range(2):  # cold, then warm
        _count, _checks, cached, failures, _lines, _digests = runner.run_product(
            FOLDER, workers=4, transform_cache=tmp_path / "cache")
        assert failures == [] and cached == sha


def test_transform_cache_needs_workers(tmp_path, capsys):
    runner = load_runner()
    with pytest.raises(SystemExit) as exc:
        runner.main([PRODUCT, "--transform-cache", str(tmp_path)])
    assert exc.value.code == 2
    assert "--transform-cache needs --workers > 1" in capsys.readouterr().err


def test_the_cache_key_changes_with_every_input_and_ignores_set_order():
    runner = load_runner()
    job = ("def f():\n    return 1\n", {"f", "g"}, {"h"})
    key = runner._cache_key(job, "salt")
    assert runner._cache_key(("def f():\n    return 1\n", {"g", "f"}, {"h"}), "salt") == key
    assert runner._cache_key(("def f():\n    return 2\n", job[1], job[2]), "salt") != key
    assert runner._cache_key((job[0], {"f"}, job[2]), "salt") != key
    assert runner._cache_key((job[0], job[1], {"h", "i"}), "salt") != key
    assert runner._cache_key(job, "other salt") != key


def test_the_salt_names_the_installed_libcst(monkeypatch):
    import importlib.metadata

    from modelx.export import exporter

    runner = load_runner()
    version = importlib.metadata.version("libcst")
    salt = runner._transformer_salt(exporter)
    assert version in salt.split("|") and "?" not in salt.split("|")
    monkeypatch.setattr(importlib.metadata, "version",
                        lambda name: "0.0.0" if name == "libcst" else version)
    other = runner._transformer_salt(exporter)
    assert "0.0.0" in other.split("|") and other != salt
    job = ("x = 1\n", set(), set())
    assert runner._cache_key(job, other) != runner._cache_key(job, salt)
