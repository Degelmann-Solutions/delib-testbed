"""The run cache ``tools/run_cache.py`` on a working copy of the core and a product.

The copy holds the runner, ``core/`` and the folder of one product side by side, as
``tests/test_table_probe.py`` and ``tests/test_compare_parent.py`` build theirs, so the
product's core symlinks resolve into the copy and a byte changed in the copy's core is a byte
the run reads. The runs are the runner's own; the stand-in ``run_cache._execute``
(``monkeypatch``) only counts them. Every test compares a run with a run, never with a stored
number: a second call on the same state does not run and gives what a run without the cache
gives; a byte changed in the product folder, in the core or in the runner runs again, and the
run it gives, which may end in a failure, is then taken from the cache as it ran; a damaged
entry runs again and is replaced; ``tools/compare_parent.py`` prints the same lines with and
without the cache.

Each test runs the product at least once, so the file stands in the ``--ignore`` list of the
slim set (``README.md``).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import CORE_DIR, PRODUCTS_DIR, ROOT, RUNNER, TOOLS_DIR, load_tool

rc = load_tool("run_cache", TOOLS_DIR / "run_cache.py")
PRODUCT = "risikolebensversicherung"


def working_copy(folder: Path) -> Path:
    """The runner, the core and one product side by side, the core symlinks kept."""
    ignore = shutil.ignore_patterns("__pycache__")
    (folder / "tools").mkdir(parents=True)
    shutil.copy(RUNNER, folder / "tools" / RUNNER.name)
    shutil.copytree(CORE_DIR, folder / "core", ignore=ignore)
    shutil.copytree(PRODUCTS_DIR / PRODUCT, folder / "products" / PRODUCT, symlinks=True,
                    ignore=ignore)
    return folder


@pytest.fixture
def counted(monkeypatch):
    """The runner's runs, counted: ``calls`` holds the arguments of each."""
    calls = []
    real = rc._execute

    def execute(argv, cwd, env, timeout):
        calls.append(argv)
        return real(argv, cwd, env, timeout)

    monkeypatch.setattr(rc, "_execute", execute)
    return calls


def without_wall_time(stdout: str) -> list[str]:
    return [line for line in stdout.splitlines() if not line.startswith("wall time: ")]


def same_run(first, first_out: Path, second, second_out: Path) -> None:
    """Two runs give the same exit status, stderr, output but for the wall time and the
    folder written to, and the same written bytes (or both no file)."""
    assert first.returncode == second.returncode, first.stderr + second.stderr
    assert first.stderr == second.stderr
    assert (without_wall_time(first.stdout.replace(str(first_out), "OUT"))
            == without_wall_time(second.stdout.replace(str(second_out), "OUT")))
    written = [out / "result_cf.csv" for out in (first_out, second_out)]
    assert [path.is_file() for path in written] in ([True, True], [False, False])
    if written[0].is_file():
        assert written[0].read_bytes() == written[1].read_bytes()


def test_a_second_call_on_the_same_state_does_not_run_and_gives_the_run_s_bytes(
        tmp_path, counted):
    tree = working_copy(tmp_path / "tree")
    cache = tmp_path / "cache"
    plain = rc.run(tree, PRODUCT, tmp_path / "plain", cache=None)
    assert plain.returncode == 0, plain.stderr
    first = rc.run(tree, PRODUCT, tmp_path / "first", cache=cache)
    second = rc.run(tree, PRODUCT, tmp_path / "second", cache=cache)
    assert len(counted) == 2 and (plain.cached, first.cached, second.cached) == (False, False, True)
    same_run(plain, tmp_path / "plain", second, tmp_path / "second")
    assert second.stdout == first.stdout.replace(str(tmp_path / "first"), str(tmp_path / "second"))


@pytest.mark.parametrize("change", [
    f"products/{PRODUCT}/model_point_table.csv", "core/Core/Data/param_core.csv",
    "tools/run_baseline.py"])
def test_a_byte_changed_in_the_product_the_core_or_the_runner_runs_again(
        tmp_path, counted, change):
    tree = working_copy(tmp_path / "tree")
    cache = tmp_path / "cache"
    assert not rc.run(tree, PRODUCT, tmp_path / "before", cache=cache).cached
    path = tree / change
    path.write_bytes(path.read_bytes() + b"\n")
    after = rc.run(tree, PRODUCT, tmp_path / "after", cache=cache)
    assert not after.cached and len(counted) == 2
    plain = rc.run(tree, PRODUCT, tmp_path / "plain", cache=None)
    same_run(plain, tmp_path / "plain", after, tmp_path / "after")
    again = rc.run(tree, PRODUCT, tmp_path / "again", cache=cache)
    assert again.cached and len(counted) == 3
    same_run(plain, tmp_path / "plain", again, tmp_path / "again")


def test_a_damaged_entry_runs_again_and_is_replaced(tmp_path, counted):
    tree = working_copy(tmp_path / "tree")
    cache = tmp_path / "cache"
    first = rc.run(tree, PRODUCT, tmp_path / "first", cache=cache)
    assert first.returncode == 0, first.stderr
    (path,) = cache.glob("*/*")
    whole = path.read_bytes()
    path.write_bytes(whole[: len(whole) // 2] + bytes([whole[len(whole) // 2] ^ 1])
                     + whole[len(whole) // 2 + 1:])
    again = rc.run(tree, PRODUCT, tmp_path / "again", cache=cache)
    assert not again.cached and len(counted) == 2
    assert rc.read_entry(cache, path.name) is not None
    third = rc.run(tree, PRODUCT, tmp_path / "third", cache=cache)
    assert third.cached and len(counted) == 2
    same_run(first, tmp_path / "first", third, tmp_path / "third")


# --------------------------------------------------------------------------- the comparison

cp = load_tool("compare_parent", TOOLS_DIR / "compare_parent.py")


@pytest.fixture
def counted_compare(monkeypatch):
    """The runs of the comparison tool's run cache, counted."""
    calls = []
    real = cp.run_cache._execute

    def execute(argv, cwd, env, timeout):
        calls.append(argv)
        return real(argv, cwd, env, timeout)

    monkeypatch.setattr(cp.run_cache, "_execute", execute)
    return calls


def test_the_comparison_of_two_trees_is_the_same_with_and_without_the_cache(
        tmp_path, counted_compare):
    shipped = working_copy(tmp_path / "shipped")
    moved = working_copy(tmp_path / "moved")
    core_file = moved / "core" / "Core" / "Data" / "param_core.csv"
    text = core_file.read_text(encoding="utf-8")
    assert text.count("\nexpense_infl,0.02,") == 1
    core_file.write_text(text.replace("\nexpense_infl,0.02,", "\nexpense_infl,0.03,"),
                         encoding="utf-8")
    cache = tmp_path / "cache"
    outcomes, runs = {}, {}
    for mode, folder in (("plain", None), ("empty", cache), ("filled", cache)):
        before = len(counted_compare)
        for name, tree in (("same", shipped), ("moved", moved)):
            outcomes[name, mode] = cp.compare_trees(shipped, tree, [PRODUCT],
                                                   tmp_path / "out" / name / mode, jobs=2,
                                                   cache=folder)
        runs[mode] = len(counted_compare) - before
    assert outcomes["same", "plain"][PRODUCT][0] == cp.HASH_EQUAL
    assert outcomes["moved", "plain"][PRODUCT][0] == cp.DIFFERENT
    for name in ("same", "moved"):
        assert outcomes[name, "empty"] == outcomes[name, "filled"] == outcomes[name, "plain"]
    # Without the cache every side runs; with an empty one the shipped tree runs once or, the
    # two sides of "same" missing together, twice, and the moved tree once; then nothing runs.
    assert (runs["plain"], runs["filled"]) == (4, 0) and runs["empty"] in (2, 3)


def in_a_git_repository() -> bool:
    try:
        done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "-q",
                               "HEAD^{commit}"], capture_output=True)
    except OSError:
        return False
    return done.returncode == 0


@pytest.mark.skipif(not in_a_git_repository(), reason="not a git repository with a commit")
def test_the_tool_prints_the_same_lines_with_and_without_the_cache(
        tmp_path, monkeypatch, capsys, counted_compare):
    monkeypatch.setenv("DELIB_RUN_CACHE", str(tmp_path / "cache"))
    printed, runs = {}, {}
    for mode, argv in (("plain", ["--no-cache"]), ("empty", []), ("filled", [])):
        before = len(counted_compare)
        code = cp.main([*argv, "--jobs", "2", PRODUCT])
        printed[mode] = (code, capsys.readouterr().out)
        runs[mode] = len(counted_compare) - before
        if mode == "plain":
            assert not (tmp_path / "cache").exists()
    assert printed["plain"] == printed["empty"] == printed["filled"]
    # With an empty cache a side whose key the other side shares may run or read it.
    assert (runs["plain"], runs["filled"]) == (2, 0) and runs["empty"] in (1, 2)
    assert list((tmp_path / "cache").glob("*/*"))


def test_the_tool_refuses_a_cache_inside_the_repository(monkeypatch, capsys):
    monkeypatch.setenv("DELIB_RUN_CACHE", str(ROOT / "runs"))
    assert cp.main([PRODUCT]) == 2
    assert "inside the repository" in capsys.readouterr().err
    assert not (ROOT / "runs").exists()
