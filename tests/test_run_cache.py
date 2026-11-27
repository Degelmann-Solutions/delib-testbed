"""The run cache ``tools/run_cache.py`` on a working copy of the core and a product.

The copy holds the runner, ``core/`` and the folder of one product side by side, as
``tests/test_table_probe.py`` and ``tests/test_compare_parent.py`` build theirs, so the
product's core symlinks resolve into the copy and a byte changed in the copy's core is a byte
the run reads. The runs are the runner's own; the stand-in ``run_cache._execute``
(``monkeypatch``) only counts them. Every test compares a run with a run, never with a stored
number: a second call on the same state does not run and gives what a run without the cache
gives; a byte changed in the product folder, in the core or in the runner runs again, and the
run it gives, which may end in a failure, is then taken from the cache as it ran; a damaged
entry runs again and is replaced.

Each test runs the product at least once, so the file stands in the ``--ignore`` list of the
slim set (``README.md``).
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from helpers import CORE_DIR, PRODUCTS_DIR, RUNNER, TOOLS_DIR, load_tool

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
