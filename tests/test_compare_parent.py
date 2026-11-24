"""The comparison tool ``tools/compare_parent.py``.

Pure tests cover the comparison of two written files and the outcome per product. One
session fixture builds scratch trees of one product, each with ``tools/run_baseline.py``,
``core/`` and the product folder side by side, and lets the tool compare them: the tree as
shipped with itself (``hash equal``), with a tree that holds one point more, a shipped point
repeated under a new id (``values equal``), and with a tree whose core file holds another
expense inflation (``DIFFERENT``). No test asserts an outcome for the repository against one
of its commits: what a change does to the results is not stated in the repository
(``docs/vorbau.md``).
"""
from __future__ import annotations

import math
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import CORE_DIR, MODELS, PRODUCTS_DIR, ROOT, RUNNER, TOOLS_DIR, load_tool

TOOL = TOOLS_DIR / "compare_parent.py"
PRODUCT = "risikolebensversicherung"

cp = load_tool("compare_parent", TOOL)

OLD = "point_id,t,a,b\n1,0,1.0,2.0\n1,1,3.0,0.0\n2,0,5.0,6.0\n"


# --------------------------------------------------------------------------- pure tests

def test_a_file_is_read_as_columns_and_points_by_row():
    columns, points = cp.read_result(OLD)
    assert columns == ["a", "b"]
    assert points == {1: {0: ["1.0", "2.0"], 1: ["3.0", "0.0"]}, 2: {0: ["5.0", "6.0"]}}
    with pytest.raises(ValueError, match="header"):
        cp.read_result("t,a\n0,1.0\n")
    with pytest.raises(ValueError, match="line 3 has 3 fields"):
        cp.read_result("point_id,t,a,b\n1,0,1.0,2.0\n1,1,3.0\n")


def test_new_columns_and_new_points_leave_the_values_equal():
    new = ("point_id,t,a,b,c\n1,0,1.0,2.0,0.0\n1,1,3.0,0.0,0.0\n2,0,5.0,6.0,0.0\n"
           "3,0,7.0,8.0,0.0\n")
    assert cp.compare_results(OLD, new) == (
        cp.VALUES_EQUAL, "the working tree has 1 new columns (c), 1 new points (3)")


def test_another_column_order_leaves_the_values_equal():
    new = "point_id,t,b,a\n1,0,2.0,1.0\n1,1,0.0,3.0\n2,0,6.0,5.0\n"
    assert cp.compare_results(OLD, new) == (
        cp.VALUES_EQUAL, "the working tree has another column order")


def test_a_changed_value_is_named_with_point_column_t_and_deviation():
    new = "point_id,t,a,b\n1,0,1.0,2.0\n1,1,3.0,0.0\n2,0,5.0,6.6\n"
    outcome, detail = cp.compare_results(OLD, new)
    assert outcome == cp.DIFFERENT
    assert detail == ("1 values differ, in the points 2 and the columns b; largest relative "
                      "deviation 0.0909 at point 2, column b, t 0 (commit 6.0, working tree 6.6)")


def test_the_largest_relative_deviation_is_the_one_named():
    new = "point_id,t,a,b\n1,0,1.001,2.0\n1,1,3.0,0.5\n2,0,5.0,6.06\n"
    outcome, detail = cp.compare_results(OLD, new)
    assert outcome == cp.DIFFERENT
    assert detail.startswith("3 values differ, in the points 1, 2 and the columns a, b; ")
    assert "largest relative deviation 1 at point 1, column b, t 1 (commit 0.0, working tree 0.5)" in detail


def test_a_changed_value_beside_new_columns_and_points_is_different():
    new = "point_id,t,a,c,b\n1,0,1.0,9.0,2.0\n1,1,3.5,9.0,0.0\n2,0,5.0,9.0,6.0\n3,0,1.0,9.0,1.0\n"
    outcome, detail = cp.compare_results(OLD, new)
    assert outcome == cp.DIFFERENT
    assert "at point 1, column a, t 1 (commit 3.0, working tree 3.5)" in detail


def test_a_negative_zero_is_a_difference_of_relative_deviation_zero():
    new = OLD.replace("3.0,0.0", "3.0,-0.0")
    outcome, detail = cp.compare_results(OLD, new)
    assert outcome == cp.DIFFERENT
    assert "largest relative deviation 0 at point 1, column b, t 1 (commit 0.0, working tree -0.0)" in detail


def test_relative_deviation():
    assert cp.relative_deviation("2.0", "1.0") == 0.5
    assert cp.relative_deviation("-1.0", "1.0") == 2.0
    assert cp.relative_deviation("0.0", "-0.0") == 0.0
    assert cp.relative_deviation("nan", "nan") == 0.0
    assert cp.relative_deviation("nan", "1.0") == math.inf
    assert cp.relative_deviation("inf", "1.0") == math.inf
    assert cp.relative_deviation("inf", "inf") == 0.0


@pytest.mark.parametrize("new, needle", [
    ("point_id,t,a\n1,0,1.0\n1,1,3.0\n2,0,5.0\n", "the working tree lacks the columns b"),
    ("point_id,t,a,b\n1,0,1.0,2.0\n1,1,3.0,0.0\n", "the working tree lacks the points 2"),
    ("point_id,t,a,b\n1,0,1.0,2.0\n2,0,5.0,6.0\n", "the rows t differ in the points 1"),
    ("point_id,t,a,b\n1,0,1.0,2.0\n1,1,3.0,0.0\n1,2,0.0,0.0\n2,0,5.0,6.0\n",
     "the rows t differ in the points 1"),
])
def test_what_the_working_tree_lacks_is_different(new, needle):
    assert cp.compare_results(OLD, new) == (cp.DIFFERENT, needle)


def test_a_long_list_is_cut():
    assert cp.listing(list(range(1, 11))) == "1, 2, 3, 4, 5, 6, 7, 8 and 2 more"
    assert cp.listing(["a", "b"]) == "a, b"


def _run(sha256, file=None, code=0, note="no output"):
    return {"sha256": sha256, "file": file, "code": code, "note": note}


def test_the_outcome_of_a_product_from_its_two_runs(tmp_path):
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text(OLD, encoding="ascii")
    new.write_text(OLD.replace("5.0,6.0", "5.0,6.6"), encoding="ascii")
    assert cp.compare_product("p", _run("a" * 64, old), _run("a" * 64, new)) == (cp.HASH_EQUAL, "")
    assert cp.compare_product("p", _run("a" * 64, code=1), _run("a" * 64, code=1)) == (
        cp.HASH_EQUAL, "the runner exits 1 and 1")
    assert cp.compare_product("p", _run(None, note="no folder products/p"), _run("a" * 64)) == (
        cp.FAILED, "the commit printed no hash: no folder products/p")
    assert cp.compare_product("p", _run("a" * 64, old), _run(None, note="boom")) == (
        cp.FAILED, "the working tree printed no hash: boom")
    assert cp.compare_product("p", _run("a" * 64, old), _run("b" * 64, code=1, note="x")) == (
        cp.FAILED, "the hashes differ and the working tree wrote no file (exit 1): x")
    outcome, detail = cp.compare_product("p", _run("a" * 64, old), _run("b" * 64, new))
    assert outcome == cp.DIFFERENT and "at point 2, column b, t 0" in detail
    new.write_text("no header\n", encoding="ascii")
    outcome, detail = cp.compare_product("p", _run("a" * 64, old), _run("b" * 64, new))
    assert outcome == cp.FAILED and detail.startswith("a written file cannot be read: ")


# --------------------------------------------------------------------------- scratch trees

def scratch_tree(folder: Path) -> Path:
    """The runner, the core and one product side by side, the product's core symlinks kept,
    so that they resolve into the tree."""
    ignore = shutil.ignore_patterns("__pycache__")
    (folder / "tools").mkdir(parents=True)
    shutil.copy(RUNNER, folder / "tools" / RUNNER.name)
    shutil.copytree(CORE_DIR, folder / "core", ignore=ignore)
    shutil.copytree(PRODUCTS_DIR / PRODUCT, folder / "products" / PRODUCT, symlinks=True,
                    ignore=ignore)
    return folder


@pytest.fixture(scope="session")
def trees(tmp_path_factory):
    """The outcomes of the tree as shipped against itself, against one with a repeated point
    and against one with another expense inflation in the core file."""
    tmp_path = tmp_path_factory.mktemp("compare_parent")
    shipped = scratch_tree(tmp_path / "shipped")
    same = scratch_tree(tmp_path / "same")
    more = scratch_tree(tmp_path / "more")
    table = more / "products" / PRODUCT / "model_point_table.csv"
    lines = table.read_text(encoding="ascii").splitlines()
    new_id = len(lines)
    table.write_text("\n".join(lines + [f"{new_id}," + lines[1].split(",", 1)[1]]) + "\n",
                     encoding="ascii")
    moved = scratch_tree(tmp_path / "moved")
    core_file = moved / "core" / "Core" / "Data" / "param_core.csv"
    text = core_file.read_text(encoding="utf-8")
    assert text.count("\nexpense_infl,0.02,") == 1
    core_file.write_text(text.replace("\nexpense_infl,0.02,", "\nexpense_infl,0.03,"),
                         encoding="utf-8")
    link = shipped / "products" / PRODUCT / MODELS[PRODUCT] / "CoreData"
    assert link.is_symlink() and link.resolve().is_relative_to(shipped / "core")
    outcomes = {name: cp.compare_trees(shipped, tree, [PRODUCT], tmp_path / "out" / name,
                                       jobs=2)[PRODUCT]
                for name, tree in (("same", same), ("more", more), ("moved", moved))}
    outcomes["missing"] = cp.compare_trees(shipped, same, ["nosuch"], tmp_path / "out" / "missing")[
        "nosuch"]
    return {"outcomes": outcomes, "new_id": new_id, "out": tmp_path / "out"}


def test_equal_trees_have_an_equal_hash(trees):
    assert trees["outcomes"]["same"] == (cp.HASH_EQUAL, "")


def test_a_tree_with_one_point_more_has_equal_values(trees):
    assert trees["outcomes"]["more"] == (
        cp.VALUES_EQUAL, f"the working tree has 1 new points ({trees['new_id']})")


def test_a_tree_with_another_parameter_is_different_at_a_named_place(trees):
    outcome, detail = trees["outcomes"]["moved"]
    assert outcome == cp.DIFFERENT
    assert re.fullmatch(
        r"\d+ values differ, in the points [\d, ]+( and \d+ more)? and the columns "
        r"[\w, ]+( and \d+ more)?; largest relative deviation [\d.e+-]+ at point \d+, "
        r"column \w+, t \d+ \(commit \S+, working tree \S+\)", detail), detail


def test_a_product_missing_on_both_sides_fails(trees):
    assert trees["outcomes"]["missing"] == (
        cp.FAILED, "the commit printed no hash: no folder products/nosuch")


def test_each_side_writes_into_the_folder_it_is_given(trees):
    for side in ("commit", "work"):
        assert (trees["out"] / "moved" / side / PRODUCT / "result_cf.csv").is_file()


# --------------------------------------------------------------------------- git and the command

def in_a_git_repository() -> bool:
    try:
        done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "-q",
                               "HEAD^{commit}"], capture_output=True)
    except OSError:
        return False
    return done.returncode == 0


needs_git = pytest.mark.skipif(not in_a_git_repository(),
                               reason="not a git repository with a commit")


@needs_git
def test_a_commit_is_unpacked_with_its_symlinks(tmp_path):
    target = tmp_path / "commit"
    cp.unpack("HEAD", target)
    assert (target / "tools" / "run_baseline.py").is_file()
    assert cp.product_names(target)
    for product in cp.product_names(target):
        links = list((target / "products" / product).glob("*/Core*"))
        assert links, product
        for link in links:
            assert link.is_symlink() and link.resolve().is_relative_to(target / "core"), link
    assert not (target / ".git").exists()


@needs_git
def test_an_unknown_commit_is_a_usage_error(capsys):
    assert cp.main(["--against", "no-such-commit"]) == 2
    assert "error: unknown commit 'no-such-commit'" in capsys.readouterr().err


@needs_git
def test_an_unknown_product_is_a_usage_error_and_leaves_no_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cp.tempfile, "tempdir", str(tmp_path))
    assert cp.main(["nosuch"]) == 2
    assert "error: no product nosuch on either side" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


def test_bad_jobs_is_a_usage_error(capsys):
    with pytest.raises(SystemExit) as raised:
        cp.main(["--jobs", "0"])
    assert raised.value.code == 2
    assert "--jobs must be at least 1" in capsys.readouterr().err


@needs_git
def test_a_temporary_folder_inside_the_repository_is_refused(tmp_path, monkeypatch, capsys):
    """The tool's root is set to a scratch folder that holds the temporary folder, so the
    test writes nothing into the repository; the git calls still read the repository."""
    inside = tmp_path / "inside"
    inside.mkdir()
    monkeypatch.setattr(cp, "ROOT", tmp_path)
    monkeypatch.setattr(cp.tempfile, "tempdir", str(inside))
    assert cp.main([]) == 2
    assert "lies inside the repository" in capsys.readouterr().err
    assert list(inside.iterdir()) == []
