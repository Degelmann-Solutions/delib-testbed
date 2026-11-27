"""Compare the results of the working tree with those of a commit, product by product.

    uv run python tools/compare_parent.py                       # working tree against HEAD
    uv run python tools/compare_parent.py --against HEAD~1      # after a commit: against its parent
    uv run python tools/compare_parent.py sofortrente basisrente  # these products only
    uv run python tools/compare_parent.py --keep                # keep the temporary folder
    uv run python tools/compare_parent.py --no-cache            # run every product, cache or not

The repository holds no stored results (``docs/vorbau.md``). That a change leaves the results
as they are is shown by this comparison instead, before every commit against ``HEAD`` and
after it against ``HEAD~1``.

What it does
------------
The tool unpacks the commit named by ``--against`` (default ``HEAD``) with ``git archive``
into a temporary folder outside the repository, with no ``git worktree`` and so no entry
under ``.git/``. For every product it runs the runner of each side on that side's product
folder, ``tools/run_baseline.py <product> --write --out <temporary folder>``, the commit's
runner in the unpacked tree and the working tree's runner in the working tree, the runs side
by side in up to ``--jobs`` processes (default: the number of CPUs). The products are those
of ``products/`` on either side, or the ones named. Then it compares, per product, the
``sha256:`` lines and, where they differ, the two written ``result_cf.csv`` files value by
value.

Both sides run under this interpreter while their ``uv.lock`` files are the same bytes. If
they differ, the unpacked tree gets its own environment (``uv sync --frozen``) and its runs
go through ``uv run --frozen``.

Both sides start the runner through the run cache, ``tools/run_cache.py``: a run whose
inputs (the side's product folder, ``core/``, ``tools/``, ``uv.lock`` and the rest the cache's
key names, with the Python and modelx versions of the side's command) are the same bytes as
those of an earlier run is not run again, and its hash, exit status and written file come from
the cache. A product that a commit leaves untouched is so run once and then read on both
sides. The lines printed are the same with and without the cache (``tests/test_run_cache.py``).
``--no-cache`` runs every product on both sides and leaves the cache as it is; so does
``DELIB_RUN_CACHE=off``.

The three outcomes
------------------
One line per product, the product name and one of:

``hash equal``
    Both runs print the same SHA-256: the same points, columns, rows and values, bit for bit
    (the runner's hash recipe).

``values equal``
    The hashes differ, but every value the commit has is in the working tree unchanged:
    every point of the commit is there with the same rows ``t``, every result column of the
    commit is there, and each of these values is the same text in both files. The runner
    writes a value as ``repr(float(value))``, which reads back exactly, so equal text is the
    same float bit for bit; ``0.0`` and ``-0.0`` are different texts and count as a
    difference. The line says what the working tree has beyond the commit: new columns, new
    points, another column order.

``DIFFERENT``
    Anything else. The line gives the number of differing values and the points and columns
    they stand in, and for the largest relative deviation its point, column, ``t`` and both
    values; the relative deviation of two values is ``|new - old| / max(|old|, |new|)``,
    infinite where exactly one of them is not a number. It also names what the working tree
    lacks: a point or a column of the commit, or rows ``t`` of a point that differ.

A fourth line, ``FAILED``, stands for a comparison that could not be made: a side printed no
hash, a product folder is missing on one side, or the hashes differ and a side wrote no
file, which the runner does when a point raises or a check is false.

Exit status: 0 if every product is ``hash equal`` or ``values equal``; 1 if any is
``DIFFERENT`` or ``FAILED``; 2 on a usage error, a place of the run cache inside the
repository among them; 3 if ``git status`` of the repository
changed during the runs, which should never happen.

What it leaves behind
---------------------
Nothing in the repository. Hashes and values go to standard output; the temporary folder is
removed at the end, also after an error, unless ``--keep`` asks for it, which prints its
path. The children run with ``PYTHONDONTWRITEBYTECODE=1``. The tool refuses a temporary
folder inside the repository (``TMPDIR`` pointing there).

Outside the repository the run cache keeps an entry for every run that ended, on either side:
its exit status, its output and the file it wrote, under
``$XDG_CACHE_HOME/delib-testbed/runs`` (else ``$HOME/.cache/delib-testbed/runs``) or the folder
``DELIB_RUN_CACHE`` names. The entries stay there; nothing removes them. A place inside the
repository is refused, so no result is ever stored in it (``docs/vorbau.md``). With
``--no-cache`` or ``DELIB_RUN_CACHE=off`` the tool leaves nothing anywhere.
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import math
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = Path("tools") / "run_baseline.py"
CSV_NAME = "result_cf.csv"
SIDES = ("commit", "working tree")



def _load_run_cache():
    """``tools/run_cache.py`` beside this file, loaded by path, so the tool runs as a script
    and as a module loaded by path (the tests)."""
    spec = importlib.util.spec_from_file_location(
        "run_cache", Path(__file__).resolve().with_name("run_cache.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run_cache = _load_run_cache()

HASH_EQUAL = "hash equal"
VALUES_EQUAL = "values equal"
DIFFERENT = "DIFFERENT"
FAILED = "FAILED"


class UsageError(Exception):
    pass


# --------------------------------------------------------------------------- the files

def read_result(text: str) -> tuple[list[str], dict[int, dict[int, list[str]]]]:
    """A written ``result_cf.csv`` as its result columns and ``{point_id: {t: values}}``, the
    values as the texts the runner wrote, points and rows in the file's order."""
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    header = lines[0].split(",")
    if header[:2] != ["point_id", "t"]:
        raise ValueError(f"the header does not start with point_id,t: {lines[0][:60]!r}")
    points: dict[int, dict[int, list[str]]] = {}
    for number, line in enumerate(lines[1:], start=2):
        fields = line.split(",")
        if len(fields) != len(header):
            raise ValueError(f"line {number} has {len(fields)} fields, the header {len(header)}")
        points.setdefault(int(fields[0]), {})[int(fields[1])] = fields[2:]
    return header[2:], points


def relative_deviation(old: str, new: str) -> float:
    """``|new - old| / max(|old|, |new|)`` of two written values; 0.0 for two zeros or two
    values that are not numbers, infinite where one is a number and the other is not or the
    values are infinities that differ."""
    a, b = float(old), float(new)
    if math.isnan(a) or math.isnan(b):
        return 0.0 if math.isnan(a) and math.isnan(b) else math.inf
    if a == b:
        return 0.0
    if math.isinf(a) or math.isinf(b):
        return math.inf
    return abs(b - a) / max(abs(a), abs(b))


def listing(names: list, limit: int = 8) -> str:
    """The names joined by commas, cut after ``limit`` with the number left out."""
    shown = ", ".join(str(name) for name in names[:limit])
    return shown if len(names) <= limit else f"{shown} and {len(names) - limit} more"


def compare_results(old_text: str, new_text: str) -> tuple[str, str]:
    """Compare two written files, the commit's and the working tree's, whose hashes differ.

    Returns ``(VALUES_EQUAL, what the working tree has beyond the commit)`` or
    ``(DIFFERENT, what differs)`` (see module docstring).
    """
    old_columns, old_points = read_result(old_text)
    new_columns, new_points = read_result(new_text)
    problems: list[str] = []
    lost_columns = [c for c in old_columns if c not in new_columns]
    if lost_columns:
        problems.append(f"the working tree lacks the columns {listing(lost_columns)}")
    lost_points = [p for p in old_points if p not in new_points]
    if lost_points:
        problems.append(f"the working tree lacks the points {listing(lost_points)}")
    shared = [c for c in old_columns if c in new_columns]
    old_at = [old_columns.index(c) for c in shared]
    new_at = [new_columns.index(c) for c in shared]
    rows_differ: list[int] = []
    count, worst = 0, None
    in_points: dict[int, None] = {}
    in_columns: dict[str, None] = {}
    for point_id, old_rows in old_points.items():
        new_rows = new_points.get(point_id)
        if new_rows is None:
            continue
        if list(old_rows) != list(new_rows):
            rows_differ.append(point_id)
        for t, old_values in old_rows.items():
            new_values = new_rows.get(t)
            if new_values is None:
                continue
            for column, i, j in zip(shared, old_at, new_at):
                old, new = old_values[i], new_values[j]
                if old == new:
                    continue
                count += 1
                in_points[point_id] = None
                in_columns[column] = None
                deviation = relative_deviation(old, new)
                if worst is None or deviation > worst[0]:
                    worst = (deviation, point_id, column, t, old, new)
    if rows_differ:
        problems.append(f"the rows t differ in the points {listing(rows_differ)}")
    if count:
        deviation, point_id, column, t, old, new = worst
        problems.insert(0, (
            f"{count} values differ, in the points {listing(list(in_points))} and the columns "
            f"{listing(list(in_columns))}; largest relative deviation {deviation:.3g} at point "
            f"{point_id}, column {column}, t {t} (commit {old}, working tree {new})"))
    if problems:
        return DIFFERENT, "; ".join(problems)
    beyond: list[str] = []
    new_only = [c for c in new_columns if c not in old_columns]
    if new_only:
        beyond.append(f"{len(new_only)} new columns ({listing(new_only)})")
    if [c for c in new_columns if c in old_columns] != old_columns:
        beyond.append("another column order")
    more_points = [p for p in new_points if p not in old_points]
    if more_points:
        beyond.append(f"{len(more_points)} new points ({listing(more_points)})")
    if list(new_points) != sorted(new_points) or list(old_points) != sorted(old_points):
        beyond.append("another point order")
    return VALUES_EQUAL, "the working tree has " + (", ".join(beyond) or "the same content")


# --------------------------------------------------------------------------- the runs

def parse_sha256(stdout: str) -> str | None:
    for line in stdout.splitlines():
        if line.startswith("sha256: "):
            return line[len("sha256: "):].strip()
    return None


def last_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else "no output"


def run_side(tree: Path, product: str, out: Path, command: list[str] | None,
             cache: Path | None = None) -> dict:
    """Run the runner of ``tree`` on its product, writing to ``out``, through the run cache
    in ``cache`` (``None``: no cache). Returns the hash it printed (or ``None``), the written
    file (or ``None``), the exit status and the last line of its stderr."""
    if not (tree / "products" / product).is_dir():
        return {"sha256": None, "file": None, "code": None,
                "note": f"no folder products/{product}"}
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    done = run_cache.run(tree, product, out, command=command, cache=cache, env=env)
    target = out / CSV_NAME
    return {"sha256": parse_sha256(done.stdout), "file": target if target.is_file() else None,
            "code": done.returncode, "note": last_line(done.stderr)}


def compare_product(product: str, old: dict, new: dict) -> tuple[str, str]:
    """The outcome and its detail for one product from the two sides' runs."""
    for side, run in zip(SIDES, (old, new)):
        if run["sha256"] is None:
            return FAILED, f"the {side} printed no hash: {run['note']}"
    if old["sha256"] == new["sha256"]:
        codes = (old["code"], new["code"])
        return HASH_EQUAL, "" if codes == (0, 0) else f"the runner exits {codes[0]} and {codes[1]}"
    for side, run in zip(SIDES, (old, new)):
        if run["file"] is None:
            return FAILED, (f"the hashes differ and the {side} wrote no file "
                            f"(exit {run['code']}): {run['note']}")
    try:
        return compare_results(old["file"].read_text(encoding="ascii"),
                               new["file"].read_text(encoding="ascii"))
    except ValueError as exc:
        return FAILED, f"a written file cannot be read: {exc}"


def compare_trees(commit_tree: Path, work_tree: Path, products: list[str], out: Path,
                  jobs: int = 1, commit_command: list[str] | None = None,
                  work_command: list[str] | None = None,
                  cache: Path | None = None) -> dict[str, tuple[str, str]]:
    """Run every product on both trees and compare. ``out`` takes the written files, one
    folder per side and product; each side's runner is started by its command (default:
    this interpreter), through the run cache in ``cache`` (default ``None``: no cache)."""
    commands = {"commit": commit_command, "work": work_command}
    trees = {"commit": commit_tree, "work": work_tree}
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        futures = {(product, side): pool.submit(run_side, trees[side], product,
                                                out / side / product, commands[side], cache)
                   for product in products for side in ("commit", "work")}
        runs = {key: future.result() for key, future in futures.items()}
    return {product: compare_product(product, runs[product, "commit"], runs[product, "work"])
            for product in products}


# --------------------------------------------------------------------------- git

def git(*args: str, repo: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)


def unpack(commit: str, target: Path, repo: Path = ROOT) -> None:
    """The tree of ``commit`` unpacked into ``target`` with ``git archive``, symlinks kept."""
    done = git("archive", "--format=tar", commit, repo=repo)
    if done.returncode != 0:
        raise UsageError(f"git archive {commit} failed: {last_line(done.stderr.decode())}")
    target.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        archive.extractall(target, filter="tar")


def product_names(tree: Path) -> list[str]:
    folder = tree / "products"
    return sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="compare_parent.py",
        description="Compare the results of the working tree with those of a commit.")
    parser.add_argument("products", nargs="*", metavar="product",
                        help="product names under products/ (default: every product of either side)")
    parser.add_argument("--against", default="HEAD", metavar="COMMIT",
                        help="the commit to compare the working tree with (default HEAD)")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4, metavar="N",
                        help="runs side by side (default: the number of CPUs)")
    parser.add_argument("--keep", action="store_true",
                        help="keep the temporary folder and print its path")
    parser.add_argument("--no-cache", action="store_true",
                        help="run every product on both sides, without the run cache")
    args = parser.parse_args(argv)
    if args.jobs < 1:
        parser.error(f"--jobs must be at least 1: {args.jobs}")
    cache = None
    if not args.no_cache:
        try:
            cache = run_cache.cache_dir()
        except run_cache.CacheLocationError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    resolved = git("rev-parse", "--verify", "-q", f"{args.against}^{{commit}}")
    if resolved.returncode != 0:
        parser.print_usage(sys.stderr)
        print(f"error: unknown commit {args.against!r}", file=sys.stderr)
        return 2
    commit = resolved.stdout.decode().strip()
    status_before = git("status", "--porcelain").stdout

    tmp = Path(tempfile.mkdtemp(prefix="compare-parent-")).resolve()
    try:
        if tmp.is_relative_to(ROOT):
            print(f"error: the temporary folder {tmp} lies inside the repository; "
                  "set TMPDIR to a folder outside it", file=sys.stderr)
            return 2
        commit_tree = tmp / "commit"
        try:
            unpack(commit, commit_tree)
        except UsageError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if not (commit_tree / RUNNER).is_file():
            print(f"error: the commit {args.against} has no {RUNNER}", file=sys.stderr)
            return 2
        known = sorted(set(product_names(commit_tree)) | set(product_names(ROOT)))
        unknown = [p for p in args.products if p not in known]
        if unknown:
            parser.print_usage(sys.stderr)
            print(f"error: no product {listing(unknown)} on either side "
                  f"(products: {', '.join(known)})", file=sys.stderr)
            return 2
        products = sorted(set(args.products)) or known

        commit_command = None
        lock, commit_lock = ROOT / "uv.lock", commit_tree / "uv.lock"
        if not (lock.is_file() and commit_lock.is_file()
                and lock.read_bytes() == commit_lock.read_bytes()):
            synced = subprocess.run(["uv", "sync", "--frozen", "-q"], cwd=commit_tree,
                                    capture_output=True, text=True)
            if synced.returncode != 0:
                print(f"error: uv sync in the unpacked commit failed: {last_line(synced.stderr)}",
                      file=sys.stderr)
                return 2
            commit_command = ["uv", "run", "--frozen", "-q", "python"]

        outcomes = compare_trees(commit_tree, ROOT, products, tmp / "out", args.jobs,
                                 commit_command=commit_command, cache=cache)
        short = git("rev-parse", "--short", commit).stdout.decode().strip()
        print(f"working tree against {args.against} ({short})")
        width = max(len(product) for product in products)
        for product in products:
            outcome, detail = outcomes[product]
            print(f"{product:<{width}}  {outcome}" + (f": {detail}" if detail else ""))
        if git("status", "--porcelain").stdout != status_before:
            print("WARNING: git status changed during the runs", file=sys.stderr)
            return 3
        return 0 if all(outcome in (HASH_EQUAL, VALUES_EQUAL)
                        for outcome, _detail in outcomes.values()) else 1
    finally:
        if args.keep:
            print(f"temporary folder: {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
