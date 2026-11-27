"""The roles a product reads in cells of its own read the keyed table access.

The tables of a role that a product reads in a cell of its own (``docs/core.md``, "The keyed
table access", rule 3) are read at the keyed access of the role, ``table_access_of`` or
``table_access``, and fall back to the table of the role's item at age shift 0 and factor 1.
This file is the oracle of the block that connected them (``docs/vorbau.md``, "Block 16"):
per case a scratch copy of the core and the product (``helpers.product_copy`` follows the
core symlinks) changes one input, and the runner runs the copy beside the run of the product
as shipped (``conftest.runs``); the written files and the cells are compared, run against
run, never against a stored number:

- the copy runs, every check true, on the same points;
- the frame of every point the change does not reach is the one it has as shipped, and the
  frame of the point the case names differs from it;
- in the model of the copy the rates of the role (``CASES``, the cells that change) give on
  the point of the case what they do not give as shipped, and the rates of the other roles
  (the cells that stay) give what they give as shipped; on a point of another generation
  every one of them gives what it gives as shipped.

A case of a role writes one row into ``param_table_keys.csv`` for the generation of a
shipped point, an age shift or a factor on the table the role chooses, or for a sex; the
case of RLV's second life gives the couple of two men, point 10, a woman as its second life. The changes
are settings of this test. The copies project shipped points only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, PRODUCTS_DIR, ROOT, TOOLS_DIR, edit_point, load_tool, parse_output,
                     product_copy, read_points)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RLV = "risikolebensversicherung"
SOFORT = "sofortrente"
KEYS_HEADER = "item,tariff_generation,sex,smoker,value,age_shift,factor,basis,provenance\n"


def keys(*rows: str):
    """The edit of a scratch copy that writes ``rows`` into its ``param_table_keys.csv``."""
    def edit(folder):
        (folder / "param_table_keys.csv").write_text(
            KEYS_HEADER + "".join(f"{row},Setzung,[std] test fixture\n" for row in rows),
            encoding="utf-8")
    return edit


def point(point_id: int, **changes: str):
    """The edit of a scratch copy that changes columns of one shipped point."""
    def edit(folder):
        edit_point(folder, point_id, **changes)
    return edit


# name: (product, edit of the copy, what the edit reaches: the generation of its row, or the
# points it changes, the point of the case, a point the edit does not reach or None,
# {cell: [argument tuples]} that change on the point, {cell: [argument tuples]} that stay).
CASES = {
    "rlv-nr": (RLV, keys("mort_nr_table,2013,-,-,dav2008t_nr_proxy,0,1.1"), "2013", 8, 1,
               {"mort_rate_at_age": [("F", "N", 40), ("M", "N", 60)],
                "mort_rate_smoker_basis": [("F", "N", 40, "prem"), ("M", "N", 60, "res")],
                "mort_rate_tariff_smoker": [("N", 40, "prem")]},
               {"mort_rate_at_age": [("F", "R", 40), ("M", "R", 60)],
                "mort_rate_smoker_basis": [("F", "R", 40, "prem")],
                "mort_rate_tariff_smoker": [("R", 40, "prem")]}),
    "rlv-r": (RLV, keys("mort_r_table,2025,-,-,dav2008t_r_proxy,1,1.0"), "2025", 3, 8,
              {"mort_rate_at_age": [("M", "R", 40), ("F", "R", 60)],
               "mort_rate_smoker_basis": [("M", "R", 40, "prem"), ("F", "R", 60, "res")],
               "mort_rate_tariff_smoker": [("R", 40, "prem")]},
              {"mort_rate_at_age": [("M", "N", 40), ("F", "N", 60)],
               "mort_rate_smoker_basis": [("M", "N", 40, "prem")],
               "mort_rate_tariff_smoker": [("N", 40, "prem")]}),
    # the couple of two men, point 10, with a woman as its second life: the rates of the
    # second life change, and the first-death rate of the two built from them; the first
    # life's rates and the unisex tariff stay
    "rlv-sex2": (RLV, point(10, sex2="F"), (10,), 10, None,
                 {"mort_rate_at_age2": [(36,), (50,)], "mort_rate_base2": [(0,), (12,)],
                  "mort_rate2": [(0,), (12,)], "mort_rate_base": [(0,), (12,)],
                  "mort_rate": [(0,), (12,)]},
                 {"mort_rate_at_age": [("M", "N", 38), ("M", "N", 50)],
                  "mort_rate_tariff_smoker": [("N", 38, "prem")],
                  "mort_rate_tariff_smoker2": [(36, "prem"), (50, "res")],
                  "mort_rate_blend": [(0, "prem"), (12, "res")],
                  "mort_rate_tariff": [(0, "prem")], "prem_gross_level_pp": [()]}),
    # Sofort's one role, read for each of two lives: a factor for the generation 2012 of its
    # points in force moves their best estimate and their tariff surface, not the trend term
    "sofort-generation": (SOFORT, keys("mort_table,2012,-,-,dav2004r_proxy,0,1.1"), "2012",
                          10, 1,
                          {"mort_rate_gen": [(70, "M", 1), (80, "F", 1)],
                           "mort_rate_gen_basis": [(70, "U", 1, "prem"), (80, "M", 1, "res")],
                           "mort_rate": [(0, 1), (12, 1)]},
                          {"mort_be_trend": [(0, 1), (12, 1)]}),
    # a row for the women of the generation 2025: on the couple of point 4, a man with a
    # woman as his second life, the second life's rates move and the annuitant's best
    # estimate stays; his tariff surface, the unisex blend, moves with the women's rates in
    # it, as that of every point of the generation does
    "sofort-second-life": (SOFORT, keys("mort_table,2025,F,-,dav2004r_proxy,-1,1.0"),
                           "2025", 4, 10,
                           {"mort_rate_gen": [(70, "F", 2), (80, "F", 1)],
                            "mort_rate": [(0, 2), (12, 2)],
                            "mort_rate_tariff": [(0, "prem", 2), (0, "prem", 1)]},
                           {"mort_rate_gen": [(70, "M", 2), (80, "M", 1)],
                            "mort_rate": [(0, 1), (12, 1)]}),
}


@pytest.fixture(scope="module")
def role_runs(tmp_path_factory):
    """``{case: (folder, exit status, output, stderr, written file)}``: one scratch copy per
    case, run in parallel through the run cache, as ``conftest.runs`` runs the products."""
    base = tmp_path_factory.mktemp("roles")
    started = {}
    with ThreadPoolExecutor(max_workers=len(CASES)) as pool:
        for name, (product, edit, *_rest) in CASES.items():
            folder = product_copy(base, product, f"{product}-{name}")
            edit(folder)
            out = base / f"{name}-out"
            started[name] = (folder, pool.submit(run_cache.run, ROOT, str(folder), out,
                                                 timeout=900), out / "result_cf.csv")
        results = {}
        for name, (folder, future, path) in started.items():
            done = future.result()
            results[name] = (folder, done.returncode, parse_output(done.stdout), done.stderr,
                             path)
    return results


def reached(folder, reach) -> set[int]:
    """The points of a scratch copy the edit of a case reaches: those of the generation of its
    row, or the points it changes."""
    if not isinstance(reach, str):
        return set(reach)
    columns, rows = read_points(folder)
    at = columns.index("tariff_generation")
    return {point_id for point_id, fields in rows.items() if fields[at] == reach}


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_case_names_a_point_it_reaches_and_one_it_does_not(name):
    product, _edit, generation, point, other, changes, stays = CASES[name]
    found = reached(PRODUCTS_DIR / product, generation)
    assert point in found
    assert other is None or other not in found
    assert changes and set(changes) | set(stays)


def test_soforts_couple_of_point_4_is_a_man_with_a_woman(product_models):
    item = product_models(SOFORT).Projection[4]
    assert (item.sex(1), item.sex(2), item.survivor_share() > 0.0) == ("M", "F", True)
    assert item.tariff_generation() == "2025"


def test_the_couple_of_rlv_insures_two_men(product_models):
    item = product_models(RLV).Projection[10]
    assert (item.lives(), item.sex(), item.sex2(), item.smoker(), item.smoker2()) == (
        2, "M", "M", "N", "N")


@pytest.mark.parametrize("name", sorted(CASES))
def test_a_role_s_row_changes_the_frames_of_the_points_it_reaches_alone(runs, role_runs, name):
    product, _edit, generation, point, _other, _changes, _stays = CASES[name]
    folder, code, output, stderr, path = role_runs[name]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    moved = differing(frames(shipped_path.read_bytes()), frames(path.read_bytes()))
    assert set(moved) <= reached(folder, generation), moved
    assert point in moved, moved


@pytest.mark.parametrize("name", sorted(CASES))
def test_a_role_s_row_changes_the_rates_of_its_role_alone(role_runs, product_models, name):
    product, _edit, _generation, point, other, changes, stays = CASES[name]
    folder = role_runs[name][0]
    shipped = product_models(product)
    model = mx.read_model(folder / MODELS[product], name="TableRoleProbe")
    try:
        for cells, moves in ((changes, True), (stays, False)):
            for cell, calls in cells.items():
                for args in calls:
                    new = model.Projection[point].cells[cell](*args)
                    old = shipped.Projection[point].cells[cell](*args)
                    assert (new != old) is moves, (cell, args, new, old)
                    if other is not None:
                        assert (model.Projection[other].cells[cell](*args)
                                == shipped.Projection[other].cells[cell](*args)), (cell, args)
    finally:
        model.close()
