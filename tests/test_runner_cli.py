"""The command line of the runner ``tools/run_baseline.py``: its modes, output lines, exit
statuses, usage errors and failures, on scratch copies of one product.

The runs start together in separate processes in a session fixture, so the tests wait for
the slowest run only. Split from ``tests/test_runner.py`` with the other files
``tests/test_runner_*.py``.
"""
from __future__ import annotations

import re
import subprocess
import sys

import pytest

from helpers import (ROOT, RUNNER, RUNNER_FOLDER as FOLDER, RUNNER_POINTS as N_POINTS,
                     RUNNER_PRODUCT as PRODUCT, edit_point, folder_hashes, load_runner,
                     parse_output, product_copy)


def guarded() -> dict[str, str]:
    """The product folder and the core, which the product reaches through symlinks."""
    hashes = folder_hashes(FOLDER)
    hashes.update({f"core/{k}": v for k, v in folder_hashes(ROOT / "core").items()})
    return hashes


@pytest.fixture(scope="session")
def runs(tmp_path_factory):
    """Run the runner in parallel processes and collect exit code, output and stderr.

    ``write_a`` and ``write_b`` run the product by name with ``--write`` to two folders.
    ``false_check`` is a scratch copy whose point 1 is in force for its whole term, so its
    policy roll-forward check is false; it also asks for ``--write``. ``raises`` is a
    scratch copy in which points 2 and 13 name a schedule of the
    *Nachversicherungsgarantie* that does not exist, a key the schema of the model points does
    not hold a list for, so that the points raise inside the projection.
    ``path_write`` is a scratch copy named like the product, with ``--write`` and no ``--out``,
    ``name_write`` the product by name with the same.
    ``write_nc`` and ``raises_nc`` repeat ``write_a`` and ``raises`` with ``--no-cleanup``.
    ``write_mx`` and ``raises_mx`` repeat them with ``--engine modelx``, ``write_mx_nc`` also
    with ``--no-cleanup``; ``bad_engine`` names an engine that does not exist. ``write_w4``
    and ``raises_w4`` repeat ``write_a`` and ``raises`` with ``--workers 4``; ``workers_0``,
    ``workers_mx`` and ``workers_nc`` are the usage errors of ``--workers``.
    """
    tmp_path = tmp_path_factory.mktemp("runner")
    false_check = product_copy(tmp_path, PRODUCT, "false_check")
    edit_point(false_check, 1, duration_m_init="300")
    raises = product_copy(tmp_path, PRODUCT, "raises")
    edit_point(raises, 2, nvg_schedule_id="nosuch")
    edit_point(raises, 13, nvg_schedule_id="nosuch")
    named = product_copy(tmp_path / "named", PRODUCT)

    out = tmp_path / "out"
    commands = {
        "write_a": [PRODUCT, "--write", "--out", str(out / "a")],
        "write_b": [PRODUCT, "--write", "--out", str(out / "b")],
        "false_check": [str(false_check), "--write", "--out", str(out / "false_check")],
        "raises": [str(raises)],
        "write_nc": [PRODUCT, "--no-cleanup", "--write", "--out", str(out / "c")],
        "raises_nc": [str(raises), "--no-cleanup"],
        "write_mx": [PRODUCT, "--engine", "modelx", "--write", "--out", str(out / "m")],
        "raises_mx": [str(raises), "--engine", "modelx"],
        "write_mx_nc": [PRODUCT, "--engine", "modelx", "--no-cleanup", "--write", "--out", str(out / "mnc")],
        "bad_engine": [PRODUCT, "--engine", "foo"],
        "write_w4": [PRODUCT, "--workers", "4", "--write", "--out", str(out / "w4")],
        "raises_w4": [str(raises), "--workers", "4"],
        "workers_0": [PRODUCT, "--workers", "0"],
        "workers_mx": [PRODUCT, "--workers", "2", "--engine", "modelx"],
        "workers_nc": [PRODUCT, "--workers", "2", "--no-cleanup"],
        "unknown": ["nosuch"],
        "path_write": [str(named), "--write"],
        "name_write": [PRODUCT, "--write"],
    }
    before = guarded()
    processes = {
        name: subprocess.Popen([sys.executable, str(RUNNER), *args], cwd=ROOT,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for name, args in commands.items()}
    results = {}
    for name, process in processes.items():
        stdout, stderr = process.communicate(timeout=900)
        results[name] = (process.returncode, parse_output(stdout), stderr)
    results["before"] = before
    results["after"] = guarded()
    results["out"] = out
    return results


def test_happy_path_prints_count_hash_time_and_all_true(runs):
    code, output, stderr = runs["write_a"]
    assert code == 0, stderr
    assert int(output["model points"]) == N_POINTS
    assert re.fullmatch(r"[0-9a-f]{64}", output["sha256"])
    assert re.fullmatch(r"\d+\.\d s", output["wall time"])
    assert output["checks"] == "all true"
    assert output["cleanup"] == "on"
    assert output["engine"] == "export"
    assert "FAILED" not in stderr


def test_engine_cleanup_and_workers_are_the_first_three_output_lines(runs):
    for name, engine, workers in (("write_a", "export", "1"), ("write_mx", "modelx", "1"),
                                  ("write_w4", "export", "4")):
        assert list(runs[name][1].items())[:3] == [
            ("engine", engine), ("cleanup", "on"), ("workers", workers)]


def test_write_twice_gives_identical_bytes(runs):
    a = runs["out"] / "a" / "result_cf.csv"
    b = runs["out"] / "b" / "result_cf.csv"
    assert a.read_bytes() == b.read_bytes()
    assert runs["write_a"][1]["sha256"] == runs["write_b"][1]["sha256"]
    lines = a.read_bytes().split(b"\n")
    assert lines[0].startswith(b"point_id,t,")
    assert lines[-1] == b"" and b"\r" not in a.read_bytes()


def test_false_check_exits_1_names_point_and_check_and_writes_nothing(runs):
    code, output, stderr = runs["false_check"]
    assert code == 1
    assert "point 1: check_pols_roll_fwd is false" in stderr
    assert int(output["model points"]) == N_POINTS
    assert not (runs["out"] / "false_check").exists()


def test_raising_point_exits_1_and_the_other_points_still_run(runs):
    code, output, stderr = runs["raises"]
    assert code == 1
    failed = [line for line in stderr.splitlines() if line.startswith("FAILED ")]
    assert failed, stderr
    assert "FAILED point 2: result_cf raised KeyError: ('nosuch', 1)" in failed, stderr
    assert not any("FormulaError" in line for line in failed), stderr
    assert any(line.startswith("FAILED point 13: result_cf raised ") for line in failed), stderr
    assert {re.match(r"FAILED point (\d+):", line).group(1) for line in failed} == {"2", "13"}
    assert int(output["model points"]) == N_POINTS
    assert output["sha256"] != runs["write_a"][1]["sha256"]


def test_raising_point_under_modelx_is_wrapped_in_a_formula_error(runs):
    code, output, stderr = runs["raises_mx"]
    assert code == 1
    assert output["engine"] == "modelx"
    failed = [line for line in stderr.splitlines() if line.startswith("FAILED ")]
    assert "FAILED point 2: result_cf raised FormulaError: KeyError: ('nosuch', 1)" in failed, stderr
    assert {re.match(r"FAILED point (\d+):", line).group(1) for line in failed} == {"2", "13"}
    assert output["sha256"] == runs["raises"][1]["sha256"]


def test_unknown_product_gives_usage_and_exit_2(runs):
    code, output, stderr = runs["unknown"]
    assert code == 2
    assert stderr.startswith("usage: run_baseline.py")
    assert "nosuch" in stderr
    assert output == {}


def test_unknown_engine_gives_usage_and_exit_2(runs):
    code, output, stderr = runs["bad_engine"]
    assert code == 2
    assert stderr.startswith("usage: run_baseline.py")
    assert "--engine" in stderr and "foo" in stderr
    assert output == {}


@pytest.mark.parametrize("name, folder", [("write_mx", "m"), ("write_mx_nc", "mnc")])
def test_modelx_engine_gives_the_same_hash_and_bytes(runs, name, folder):
    code, output, stderr = runs[name]
    assert code == 0, stderr
    assert output["engine"] == "modelx"
    assert output["cleanup"] == ("on" if name == "write_mx" else "off")
    assert output["sha256"] == runs["write_a"][1]["sha256"]
    assert (runs["out"] / folder / "result_cf.csv").read_bytes() == (
        runs["out"] / "a" / "result_cf.csv").read_bytes()


def test_runs_leave_the_product_folder_untouched(runs):
    assert runs["after"] == runs["before"]


@pytest.mark.parametrize("name", ["path_write", "name_write"])
def test_write_without_out_is_a_usage_error_and_writes_nothing(runs, name):
    code, output, stderr = runs[name]
    assert code == 2
    assert stderr.startswith("usage: run_baseline.py")
    assert "--write needs --out" in stderr
    assert output == {}
    assert not (ROOT / "baseline").exists()
    assert not list(ROOT.glob("result_cf.csv")) and not list(FOLDER.glob("result_cf.csv"))


def test_no_cleanup_gives_the_same_hash_and_bytes(runs):
    code, output, stderr = runs["write_nc"]
    assert code == 0, stderr
    assert output["cleanup"] == "off"
    assert output["sha256"] == runs["write_a"][1]["sha256"]
    assert (runs["out"] / "c" / "result_cf.csv").read_bytes() == (
        runs["out"] / "a" / "result_cf.csv").read_bytes()


def test_no_cleanup_gives_the_same_failures(runs):
    def failed(name):
        return [line for line in runs[name][2].splitlines() if line.startswith("FAILED ")]
    code, output, _ = runs["raises_nc"]
    assert code == 1
    assert output["cleanup"] == "off" and runs["raises"][1]["cleanup"] == "on"
    assert failed("raises_nc") == failed("raises") and failed("raises")
    assert output["sha256"] == runs["raises"][1]["sha256"]


def test_failing_export_is_one_failure_and_main_writes_nothing(tmp_path, monkeypatch, capsys):
    runner = load_runner()

    def boom(*args, **kwargs):
        raise RuntimeError("cannot export this model")

    monkeypatch.setattr(runner.mx, "export_model", boom)
    count, _checks, _sha, failures, lines, digests = runner.run_product(FOLDER)
    assert count == N_POINTS
    assert failures == ["export raised RuntimeError: cannot export this model"]
    assert lines == [] and digests == {}
    out = tmp_path / "out"
    assert runner.main([PRODUCT, "--write", "--out", str(out)]) == 1
    captured = capsys.readouterr()
    assert captured.out.splitlines()[0] == "engine: export"
    assert "checks: 1 failure(s)" in captured.out
    assert "FAILED export raised RuntimeError: cannot export this model" in captured.err
    assert "nothing written" in captured.err
    assert not out.exists()


def test_keep_lines_chooses_the_collected_lines_and_leaves_hash_and_digests_alone(runs):
    runner = load_runner()
    written = (runs["out"] / "a" / "result_cf.csv").read_bytes().decode("ascii").splitlines()
    _, _, sha_none, failures, lines_none, digests_none = runner.run_product(FOLDER, keep_lines=False)
    assert failures == [] and lines_none == []
    _, _, sha_three, failures, lines_three, digests_three = runner.run_product(FOLDER, keep_lines=3)
    assert failures == []
    assert lines_three == [written[0]] + [line for line in written[1:]
                                          if int(line.split(",", 1)[0]) <= 3]
    assert sha_none == runs["write_a"][1]["sha256"]
    assert sha_none == sha_three
    assert digests_none == digests_three and sorted(digests_none) == list(range(1, N_POINTS + 1))
    # a digest covers a point's frame, not its id: the ten schema points (docs/vorbau.md,
    # stage A5) are still computed as the points they descend from and repeat their digests
    assert len(set(digests_none.values())) == N_POINTS - 10


def failed_lines(stderr: str) -> list[str]:
    return [line for line in stderr.splitlines() if line.startswith("FAILED ")]


def test_workers_give_the_same_hash_and_bytes(runs):
    code, output, stderr = runs["write_w4"]
    assert code == 0, stderr
    assert output["workers"] == "4"
    assert output["sha256"] == runs["write_a"][1]["sha256"]
    assert (runs["out"] / "w4" / "result_cf.csv").read_bytes() == (
        runs["out"] / "a" / "result_cf.csv").read_bytes()


def test_workers_give_the_same_failures_in_point_order(runs):
    code, output, stderr = runs["raises_w4"]
    assert code == 1
    assert failed_lines(stderr) == failed_lines(runs["raises"][2]) and failed_lines(stderr)
    assert output["sha256"] == runs["raises"][1]["sha256"]


@pytest.mark.parametrize("name, needle", [("workers_0", "--workers must be at least 1"),
                                          ("workers_mx", "--engine modelx"),
                                          ("workers_nc", "--no-cleanup")])
def test_bad_workers_give_usage_and_exit_2(runs, name, needle):
    code, output, stderr = runs[name]
    assert code == 2
    assert stderr.startswith("usage: run_baseline.py")
    assert needle in stderr
    assert output == {}


def test_failing_export_with_workers_is_the_same_one_failure(monkeypatch):
    runner = load_runner()

    def boom(*args, **kwargs):
        raise RuntimeError("cannot export this model")

    monkeypatch.setattr(runner.mx, "export_model", boom)
    count, _checks, sha, failures, lines, digests = runner.run_product(FOLDER, workers=4)
    assert (count, failures, lines, digests) == (
        N_POINTS, ["export raised RuntimeError: cannot export this model"], [], {})
    assert sha == runner.run_product(FOLDER)[2]


def test_a_worker_that_dies_is_one_failure_and_main_writes_nothing(tmp_path, monkeypatch, capsys):
    import os

    runner = load_runner()
    # The pool pickles its worker function by module name, so the module must be findable.
    monkeypatch.setitem(sys.modules, "run_baseline", runner)
    frame_bytes = runner.frame_bytes

    def dies_on_point_3(point_id, frame):
        if point_id == 3:
            os._exit(7)
        return frame_bytes(point_id, frame)

    monkeypatch.setattr(runner, "frame_bytes", dies_on_point_3)
    out = tmp_path / "out"
    assert runner.main([PRODUCT, "--workers", "4", "--write", "--out", str(out)]) == 1
    captured = capsys.readouterr()
    assert captured.out.splitlines()[:3] == ["engine: export", "cleanup: on", "workers: 4"]
    assert "checks: 1 failure(s)" in captured.out
    failed = failed_lines(captured.err)
    assert len(failed) == 1 and failed[0].startswith("FAILED worker crashed: BrokenProcessPool"), captured.err
    assert "nothing written" in captured.err
    assert not out.exists()
    assert not [k for k in sys.modules if k.startswith("_delib_export_")]
    assert not [p for p in sys.path if "delib-export-" in p]
