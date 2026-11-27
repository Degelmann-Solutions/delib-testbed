"""A new column changes no result: a second run on a scratch copy equals the run as shipped.

Phase A of the schema build computes nothing behind the new columns (``docs/vorbau.md``):
with the neutral value and with every other value a column accepts, a point computes as it
did. Per product two scratch copies of the product folder are run by the runner, beside the
run of the product as shipped (``conftest.runs``), and the written files are compared, run
against run, never against a stored number:

- ``neutral``: every schema point has its new columns set to the neutral value, the value of
  the point it descends from. The schema points give the results they give as shipped.
- ``set``: every point the table had before the build has the new columns of one schema
  point set to that point's values, the j-th point those of the j-th schema point (and from
  the eleventh on those of the first again). The points give the results they give as
  shipped.
- Within the run as shipped a schema point gives the frame of the point it descends from:
  its computation is still that point's.

The copies project shipped points only: a copy changes columns no formula reads. The
commit that first computes a new column moves it to ``helpers.CARRIED_COLUMNS`` and sets
the schema points right, and these tests then hold for the columns that are left.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from helpers import (MODELS, OLD_POINTS, PRODUCTS_DIR, ROOT, SCHEMA_POINTS, TOOLS_DIR, load_tool,
                     neutral_value, new_columns, once_per_session, parse_output, product_copy,
                     read_points, values_set, write_points)

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

PRODUCTS = sorted(MODELS)


def neutral_copy(folder, product: str) -> int:
    """Set the new columns of every schema point to neutral; the number of fields changed."""
    columns, rows = read_points(folder)
    changed = 0
    for point_id in SCHEMA_POINTS[product]:
        for column in values_set(product, columns, rows, point_id):
            rows[point_id][columns.index(column)] = neutral_value(product, columns, rows,
                                                                  point_id, column)
            changed += 1
        assert values_set(product, columns, rows, point_id) == {}
    write_points(folder, columns, rows)
    return changed


def set_copy(folder, product: str) -> int:
    """Set, on every point the table had, the new columns of one schema point to its values;
    the number of fields changed."""
    columns, rows = read_points(folder)
    schema_points = list(SCHEMA_POINTS[product])
    values = {source: values_set(product, columns, rows, source) for source in schema_points}
    changed = 0
    for point_id in range(1, OLD_POINTS[product] + 1):
        source = schema_points[(point_id - 1) % len(schema_points)]
        for column, value in values[source].items():
            if rows[point_id][columns.index(column)] != value:
                rows[point_id][columns.index(column)] = value
                changed += 1
    write_points(folder, columns, rows)
    return changed


COPIES = {"neutral": neutral_copy, "set": set_copy}


@pytest.fixture(scope="module")
def second_runs(tmp_path_factory):
    """``{(product, copy): (exit status, output, stderr, written file, fields changed)}``:
    the twenty scratch copies, run in parallel processes. Under ``pytest-xdist`` they are run
    once per session, not once per worker: one worker runs them, the others read its results
    (``helpers.once_per_session``). The runner is started through the run cache, as in
    ``conftest.runs``: a copy whose bytes, with the core, the runner and the rest of the
    cache's key, are those of an earlier run is read from the cache's entry."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(PRODUCTS) * len(COPIES)) as pool:
            for product in PRODUCTS:
                for name, change in COPIES.items():
                    folder = product_copy(base, product, f"{product}-{name}")
                    changed = change(folder, product)
                    out = base / f"{product}-{name}-out"
                    started[product, name] = (pool.submit(run_cache.run, ROOT, str(folder), out,
                                                          timeout=900),
                                              out / "result_cf.csv", changed)
            results = {}
            for key, (future, path, changed) in started.items():
                done = future.result()
                results[key] = (done.returncode, parse_output(done.stdout), done.stderr, path,
                                changed)
        return results

    return once_per_session(tmp_path_factory, "second", run)


def frames(data: bytes) -> dict[int, list[str]]:
    """The lines of a written ``result_cf.csv`` per point, each without its ``point_id``."""
    lines = data.decode("ascii").split("\n")
    assert lines[-1] == "" and lines[0].startswith("point_id,t,")
    found: dict[int, list[str]] = {}
    for line in lines[1:-1]:
        point_id, rest = line.split(",", 1)
        found.setdefault(int(point_id), []).append(rest)
    return found


def differing(first: dict[int, list[str]], second: dict[int, list[str]]) -> list[int]:
    return sorted(point_id for point_id in set(first) | set(second)
                  if first.get(point_id) != second.get(point_id))


@pytest.mark.parametrize("product", PRODUCTS)
@pytest.mark.parametrize("copy", sorted(COPIES))
def test_a_second_run_with_other_values_in_the_new_columns_gives_the_same_results(
        runs, second_runs, product, copy):
    code, output, stderr, path, changed = second_runs[product, copy]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert changed > 0
    assert output["model points"] == shipped_output["model points"]
    shipped, second = shipped_path.read_bytes(), path.read_bytes()
    assert differing(frames(shipped), frames(second)) == []
    assert second == shipped
    assert output["sha256"] == shipped_output["sha256"]


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_copies_change_new_columns_only(tmp_path, product):
    """What a copy changes: new columns alone, on the schema points in the one copy and on
    the points before them in the other; the carried columns and the keys stand."""
    columns, shipped = read_points(PRODUCTS_DIR / product)
    new = set(new_columns(product, columns))
    for name, change in COPIES.items():
        folder = tmp_path / name
        folder.mkdir()
        (folder / "model_point_table.csv").write_bytes(
            (PRODUCTS_DIR / product / "model_point_table.csv").read_bytes())
        change(folder, product)
        copy_columns, rows = read_points(folder)
        assert copy_columns == columns and list(rows) == list(shipped)
        touched = {point_id for point_id in rows if rows[point_id] != shipped[point_id]}
        assert touched == (set(SCHEMA_POINTS[product]) if name == "neutral"
                           else set(range(1, OLD_POINTS[product] + 1)))
        for point_id in touched:
            assert {column for column, a, b in zip(columns, rows[point_id], shipped[point_id])
                    if a != b} <= new


@pytest.mark.parametrize("product", PRODUCTS)
def test_a_schema_point_gives_the_frame_of_the_point_it_descends_from(runs, product):
    code, _output, stderr, path = runs[product]
    assert code == 0, stderr
    found = frames(path.read_bytes())
    for point_id, parent in SCHEMA_POINTS[product].items():
        assert found[point_id] and found[point_id] == found[parent], (point_id, parent)
