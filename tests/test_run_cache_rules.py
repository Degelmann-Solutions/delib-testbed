"""The rules of the run cache ``tools/run_cache.py`` that need no product run.

Its place, its switch and the refusal of a place inside the repository; the parts of its key;
the entry read back as written, and an entry cut short, damaged or of another shape read as a
miss; a run that ended stored with any exit status, a run ended by a signal or by the time-out
not stored. The runs here are stand-ins for the runner (``run_cache._execute`` replaced by
``monkeypatch``) on a tree of a few files, so no product runs; the oracle on a working copy of
the core and a product is ``tests/test_run_cache.py``.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from helpers import ROOT, TOOLS_DIR, load_tool

rc = load_tool("run_cache", TOOLS_DIR / "run_cache.py")


# --------------------------------------------------------------------------- the place

def test_the_place_follows_the_variable_then_xdg_then_home(tmp_path):
    assert rc.cache_dir({"HOME": str(tmp_path / "home")}) == (
        tmp_path / "home" / ".cache" / "delib-testbed" / "runs")
    assert rc.cache_dir({"HOME": str(tmp_path / "home"), "XDG_CACHE_HOME": str(tmp_path / "x")}) == (
        tmp_path / "x" / "delib-testbed" / "runs")
    assert rc.cache_dir({"XDG_CACHE_HOME": str(tmp_path / "x"),
                         "DELIB_RUN_CACHE": str(tmp_path / "mine")}) == tmp_path / "mine"


def test_off_switches_the_cache_off():
    assert rc.cache_dir({"DELIB_RUN_CACHE": "off"}) is None


@pytest.mark.parametrize("inside", ["", "products/.cache", "tools/runs"])
def test_a_place_inside_the_repository_is_refused(inside):
    with pytest.raises(rc.CacheLocationError, match="inside the repository"):
        rc.cache_dir({"DELIB_RUN_CACHE": str(ROOT / inside)})
    with pytest.raises(rc.CacheLocationError):
        rc.cache_dir({"XDG_CACHE_HOME": str(ROOT / inside)})


# --------------------------------------------------------------------------- a stand-in tree

def tree_of(folder: Path) -> Path:
    """A tree with a runner, a core, a lock file and one product folder holding a symlink into
    the core, as a product's model folder does."""
    (folder / "tools").mkdir(parents=True)
    (folder / "tools" / "run_baseline.py").write_text("# runner\n")
    (folder / "core" / "Core").mkdir(parents=True)
    (folder / "core" / "Core" / "core.csv").write_text("item,value\n")
    (folder / "uv.lock").write_text("lock\n")
    model = folder / "products" / "p" / "M"
    model.mkdir(parents=True)
    (folder / "products" / "p" / "model_point_table.csv").write_text("point_id\n1\n")
    (model / "CoreData").symlink_to("../../../core/Core")
    return folder


KEY_ARGS = ["--write", "--out"]


def key(tree: Path, product: str = "p", out: str = "/o", **kwargs) -> str:
    return rc.run_key(tree, product, [*KEY_ARGS, out], Path(out), **kwargs)


@pytest.mark.parametrize("change", [
    "products/p/model_point_table.csv", "products/p/new.md", "core/Core/core.csv",
    "tools/run_baseline.py", "tools/other.py", "uv.lock", "pyproject.toml"])
def test_a_byte_anywhere_that_decides_a_run_changes_the_key(tmp_path, change):
    tree = tree_of(tmp_path / "t")
    before = key(tree)
    path = tree / change
    path.write_bytes((path.read_bytes() if path.exists() else b"") + b"x")
    assert key(tree) != before


def test_the_key_holds_the_arguments_the_naming_and_the_environment(tmp_path):
    tree = tree_of(tmp_path / "t")
    plain = key(tree)
    assert key(tree, out="/elsewhere") == plain
    assert rc.run_key(tree, "p", ["--engine", "modelx", *KEY_ARGS, "/o"], Path("/o")) != plain
    assert rc.run_key(tree, "p", ["--workers", "2", *KEY_ARGS, "/o"], Path("/o")) != plain
    assert rc.run_key(tree, "p", [], None) != plain
    assert key(tree, product=str(tree / "products" / "p")) != plain
    assert key(tree, env={"OMP_NUM_THREADS": "4"}) != key(tree, env={})


def test_pycache_is_left_out_of_the_key(tmp_path):
    tree = tree_of(tmp_path / "t")
    before = key(tree)
    for folder in (tree / "products" / "p" / "__pycache__", tree / "core" / "__pycache__",
                   tree / "tools" / "__pycache__"):
        folder.mkdir()
        (folder / "x.pyc").write_bytes(b"\0")
    assert key(tree) == before


def test_a_copy_with_the_same_bytes_elsewhere_has_the_same_key(tmp_path):
    first, second = tree_of(tmp_path / "a"), tree_of(tmp_path / "b")
    assert key(first) == key(second)
    copy_a, copy_b = tmp_path / "a" / "x" / "p-copy", tmp_path / "b" / "y" / "p-copy"
    for copy in (copy_a, copy_b):
        copy.mkdir(parents=True)
        (copy / "model_point_table.csv").write_text("point_id\n1\n")
    assert key(first, product=str(copy_a)) == key(second, product=str(copy_b))


# --------------------------------------------------------------------------- the entries

ENTRY = {"returncode": 1, "stdout": "sha256: abc\n", "stderr": "FAILED point 1\n",
         "files": {"result_cf.csv": b"point_id,t\n"}, "out_exists": True}


def test_an_entry_reads_back_as_written(tmp_path):
    rc.write_entry(tmp_path, "ab" * 32, ENTRY)
    assert rc.read_entry(tmp_path, "ab" * 32) == dict(ENTRY, key="ab" * 32)
    assert [p.name for p in (tmp_path / "ab").iterdir()] == ["ab" * 32]


@pytest.mark.parametrize("damage", ["cut", "flip", "empty", "header", "other key"])
def test_a_damaged_entry_is_a_miss(tmp_path, damage):
    rc.write_entry(tmp_path, "ab" * 32, ENTRY)
    path = rc.entry_path(tmp_path, "ab" * 32)
    data = path.read_bytes()
    if damage == "cut":
        path.write_bytes(data[:-5])
    elif damage == "flip":
        path.write_bytes(data[:-3] + bytes([data[-3] ^ 1]) + data[-2:])
    elif damage == "empty":
        path.write_bytes(b"")
    elif damage == "header":
        path.write_bytes(b"other" + data[5:])
    else:
        path.rename(rc.entry_path(tmp_path, "ab" + "cd" * 31))
        assert rc.read_entry(tmp_path, "ab" + "cd" * 31) is None
    assert rc.read_entry(tmp_path, "ab" * 32) is None


# --------------------------------------------------------------------------- stand-in runs

class StandIn:
    """``_execute`` replaced: counts its calls, writes the file and returns ``result``."""

    def __init__(self, result):
        self.calls = 0
        self.result = result

    def __call__(self, argv, cwd, env, timeout):
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        out = Path(argv[argv.index("--out") + 1])
        out.mkdir(parents=True, exist_ok=True)
        (out / "result_cf.csv").write_text("point_id,t\n")
        code, stdout = self.result
        return subprocess.CompletedProcess(argv, code, stdout + f"written: {out}/result_cf.csv\n",
                                           f"from {cwd}\n")


@pytest.mark.parametrize("code", [0, 1, 2])
def test_a_run_that_ended_is_stored_with_its_status_and_paths_put_back(tmp_path, monkeypatch, code):
    tree = tree_of(tmp_path / "t")
    stand_in = StandIn((code, "sha256: abc\n"))
    monkeypatch.setattr(rc, "_execute", stand_in)
    cache = tmp_path / "cache"
    first = rc.run(tree, "p", tmp_path / "o1", cache=cache)
    second = rc.run(tree, "p", tmp_path / "o2", cache=cache)
    assert stand_in.calls == 1 and (first.cached, second.cached) == (False, True)
    assert second.returncode == first.returncode == code
    assert second.stdout == first.stdout.replace(str(tmp_path / "o1"), str(tmp_path / "o2"))
    assert second.stderr == first.stderr
    assert (tmp_path / "o2" / "result_cf.csv").read_bytes() == b"point_id,t\n"
    stored = rc.read_entry(cache, next(p.name for p in cache.glob("*/*")))
    assert str(tmp_path) not in stored["stdout"] + stored["stderr"]


@pytest.mark.parametrize("result", [(-9, "killed\n"), subprocess.TimeoutExpired("runner", 1)])
def test_a_run_ended_by_a_signal_or_the_time_out_is_not_stored(tmp_path, monkeypatch, result):
    tree = tree_of(tmp_path / "t")
    stand_in = StandIn(result)
    monkeypatch.setattr(rc, "_execute", stand_in)
    cache = tmp_path / "cache"
    for _ in range(2):
        if isinstance(result, Exception):
            with pytest.raises(subprocess.TimeoutExpired):
                rc.run(tree, "p", tmp_path / "o", cache=cache, timeout=1)
        else:
            assert rc.run(tree, "p", tmp_path / "o", cache=cache).returncode == -9
    assert stand_in.calls == 2
    assert not cache.exists() or not list(cache.glob("*/*"))


def test_without_a_cache_every_call_runs_and_nothing_is_stored(tmp_path, monkeypatch):
    tree = tree_of(tmp_path / "t")
    stand_in = StandIn((0, "sha256: abc\n"))
    monkeypatch.setattr(rc, "_execute", stand_in)
    for _ in range(2):
        assert not rc.run(tree, "p", tmp_path / "o", cache=None).cached
    assert stand_in.calls == 2


def test_a_damaged_entry_runs_again_and_is_replaced(tmp_path, monkeypatch):
    tree = tree_of(tmp_path / "t")
    stand_in = StandIn((0, "sha256: abc\n"))
    monkeypatch.setattr(rc, "_execute", stand_in)
    cache = tmp_path / "cache"
    rc.run(tree, "p", tmp_path / "o", cache=cache)
    (path,) = cache.glob("*/*")
    path.write_bytes(path.read_bytes()[:-1])
    assert not rc.run(tree, "p", tmp_path / "o", cache=cache).cached
    assert rc.read_entry(cache, path.name) is not None
    assert rc.run(tree, "p", tmp_path / "o", cache=cache).cached
    assert stand_in.calls == 2
    assert [p.name for p in path.parent.iterdir()] == [path.name]
