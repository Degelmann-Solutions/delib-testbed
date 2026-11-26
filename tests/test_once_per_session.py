"""``helpers.once_per_session``: a fixture's computation once per test session under
``pytest-xdist``, as before without it.

The fixtures ``runs`` (``tests/conftest.py``) and ``second_runs``
(``tests/test_schema_second_run.py``) compute through it. These tests give it a stand-in for
pytest's ``tmp_path_factory`` and a computation that counts its calls, so they run no product.
"""
from __future__ import annotations

import multiprocessing
import pickle
import time

import pytest

from helpers import once_per_session


class Factory:
    """The two methods of ``tmp_path_factory`` the helper uses, on a base folder of its own."""

    def __init__(self, base):
        self.base = base
        self.base.mkdir(parents=True, exist_ok=True)
        self.made = 0

    def getbasetemp(self):
        return self.base

    def mktemp(self, name):
        self.made += 1
        folder = self.base / f"{name}{self.made}"
        folder.mkdir()
        return folder


def counting(log):
    """A computation that notes each call in ``log`` and returns its folder and a path in it."""
    def compute(folder):
        with open(log, "a") as handle:
            handle.write(f"{folder}\n")
        (folder / "written").write_text("x")
        return {"folder": folder, "file": folder / "written", "pair": (1, "a")}
    return compute


def calls(log) -> list[str]:
    return log.read_text().splitlines() if log.exists() else []


def test_without_xdist_every_setup_computes_in_a_folder_of_its_own(tmp_path, monkeypatch):
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    factory, log = Factory(tmp_path / "base"), tmp_path / "log"
    first = once_per_session(factory, "runs", counting(log))
    second = once_per_session(factory, "runs", counting(log))
    assert calls(log) == [str(tmp_path / "base" / "runs1"), str(tmp_path / "base" / "runs2")]
    assert first["folder"] != second["folder"]
    assert not list((tmp_path / "base").glob("runs.*"))


def test_under_xdist_a_worker_computes_once_and_the_others_read(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw0")
    session, log = tmp_path / "session", tmp_path / "log"
    first = once_per_session(Factory(session / "popen-gw0"), "runs", counting(log))
    again = once_per_session(Factory(session / "popen-gw0"), "runs", counting(log))
    other = once_per_session(Factory(session / "popen-gw1"), "runs", counting(log))
    assert calls(log) == [str(session / "runs")]
    assert first == again == other
    assert other["pair"] == (1, "a") and other["file"].read_text() == "x"
    assert (session / "runs.pickle").exists() and not (session / "runs.pickle.partial").exists()


def test_under_xdist_two_names_are_two_computations(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw0")
    session, log = tmp_path / "session", tmp_path / "log"
    once_per_session(Factory(session / "popen-gw0"), "written", counting(log))
    once_per_session(Factory(session / "popen-gw1"), "second", counting(log))
    assert calls(log) == [str(session / "written"), str(session / "second")]


def test_under_xdist_a_computation_that_raises_leaves_no_result(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw0")
    session, log = tmp_path / "session", tmp_path / "log"

    def raises(folder):
        (folder / "half").write_text("x")
        raise RuntimeError("the computation failed")

    with pytest.raises(RuntimeError, match="the computation failed"):
        once_per_session(Factory(session / "popen-gw0"), "runs", raises)
    assert not (session / "runs.pickle").exists()
    result = once_per_session(Factory(session / "popen-gw1"), "runs", counting(log))
    assert calls(log) == [str(session / "runs")]
    assert sorted(p.name for p in (session / "runs").iterdir()) == ["written"]
    assert result["file"].read_text() == "x"


def worker(session, name, log, out):
    """A worker process: compute slowly through the helper and pickle what it got to ``out``."""
    import os

    os.environ["PYTEST_XDIST_WORKER"] = name

    def slow(folder):
        result = counting(log)(folder)
        time.sleep(0.5)
        return result

    out.write_bytes(pickle.dumps(once_per_session(Factory(session / f"popen-{name}"), "runs",
                                                  slow)))


def test_under_xdist_workers_at_the_same_time_wait_for_the_one_that_computes(tmp_path):
    session, log = tmp_path / "session", tmp_path / "log"
    session.mkdir()
    context = multiprocessing.get_context("fork")
    processes = [context.Process(target=worker,
                                 args=(session, f"gw{i}", log, tmp_path / f"out{i}"))
                 for i in range(4)]
    for process in processes:
        process.start()
    for process in processes:
        process.join(timeout=60)
        assert process.exitcode == 0
    assert calls(log) == [str(session / "runs")]
    results = [pickle.loads((tmp_path / f"out{i}").read_bytes()) for i in range(4)]
    assert all(result == results[0] for result in results)
