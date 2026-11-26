"""The parallel export of the runner ``tools/run_baseline.py`` on one product: one worker
leaves modelx alone, modelx is restored when the export raises, and a transform raising in a
child falls back to the serial export.

Split from ``tests/test_runner.py`` with the other files ``tests/test_runner_*.py``.
"""
from __future__ import annotations

import sys

import pytest

from helpers import RUNNER_FOLDER as FOLDER, counting_export, exported_sources, load_runner


def originals(runner):
    from modelx.export import exporter
    return vars(exporter.SpaceTranslator)["class_defs"], exporter.FormulaTransformer


def test_one_worker_exports_without_replacing_class_defs(monkeypatch):
    runner = load_runner()
    from modelx.export import exporter
    class_defs, _ = originals(runner)
    seen = []
    export = runner.mx.export_model

    def watched(*args, **kwargs):
        seen.append(vars(exporter.SpaceTranslator)["class_defs"])
        return export(*args, **kwargs)

    monkeypatch.setattr(runner.mx, "export_model", watched)
    failures = runner.run_product(FOLDER, workers=1)[3]
    assert failures == [] and seen == [class_defs]


def test_parallel_export_restores_modelx_also_when_it_raises(tmp_path, monkeypatch):
    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    before = originals(runner)
    model = runner.mx.read_model(runner.model_dir(FOLDER))
    try:
        runner.export_model(model, tmp_path / "ok", 4)
        assert originals(runner) == before

        def boom(*args, **kwargs):
            raise RuntimeError("cannot export this model")

        monkeypatch.setattr(runner.mx, "export_model", boom)
        with pytest.raises(RuntimeError, match="cannot export this model"):
            runner.export_model(model, tmp_path / "raises", 4)
        assert originals(runner) == before
    finally:
        model.close()


def test_a_transform_raising_in_a_child_falls_back_to_the_serial_export(tmp_path, monkeypatch,
                                                                         capsys):
    import os

    runner = load_runner()
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    from modelx.export import exporter
    transformer = exporter.FormulaTransformer
    parent = os.getpid()

    def raises_in_a_child(*args):
        if os.getpid() != parent:
            raise RuntimeError("transform failed in a child")
        return transformer(*args)

    model = runner.mx.read_model(runner.model_dir(FOLDER))
    try:
        runner.export_model(model, tmp_path / "serial", 1)
        runner.export_model(model, tmp_path / "parallel", 4)
        assert capsys.readouterr().err == ""  # a parallel export that succeeds prints nothing
        monkeypatch.setattr(exporter, "FormulaTransformer", raises_in_a_child)
        calls = counting_export(runner, monkeypatch)
        class_defs = vars(exporter.SpaceTranslator)["class_defs"]
        runner.export_model(model, tmp_path / "fallback", 4)
        assert exporter.FormulaTransformer is raises_in_a_child
        assert vars(exporter.SpaceTranslator)["class_defs"] is class_defs
    finally:
        model.close()
    assert len(calls) == 2  # the parallel export, then the serial one
    assert capsys.readouterr().err.splitlines() == [
        "parallel export raised RuntimeError: transform failed in a child; exporting serially"]
    assert exported_sources(tmp_path / "fallback") == exported_sources(tmp_path / "serial")
    _count, _checks, sha, failures, _lines, _digests = runner.run_product(FOLDER, workers=4)
    assert failures == [] and sha == runner.run_product(FOLDER)[2]
