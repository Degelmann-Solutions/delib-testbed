"""The premium due date, the premium term, new business and the periods from the contract
date on the month clock (``docs/core.md``, "The policy year begun", rules 2, 4 and 5).

The products decide when a premium falls due, when it ends, what falls at conclusion and
when a period from the conclusion ends through the core's cells ``in_prem_term(t)``,
``is_main_due(t)``, ``is_instalment_due(t)``, ``main_due_offset_m()``,
``is_new_business()`` and ``contract_duration_mth(t)``. On every shipped point these give
what the products' own arithmetic on ``t`` gave; on a point that states a main due date
other than the month of issue, a duration in a policy year begun or a single premium in
force they act. The oracle runs a scratch copy of the core and the product (the copy of the
product folder follows the core's symlinks) with one shipped point changed, run against run,
never against a stored number:

- *the run cases:* the runner runs the copy beside the run of the product as shipped
  (``conftest.runs``); the copy runs, every check true, the frame of the changed point
  differs from the one it has as shipped, the frame of every other point is the one it has
  as shipped, and the months in which the changed point's premium falls are the months the
  case expects, where the run as shipped has them in the months it expects;
- *the cell cases:* a cell of the copy's model on the changed point gives another value
  than on the point as shipped in the month the case names: what falls at conclusion does
  not fall on a point in force, and a period from the contract date ends in its month.

The values of the cases are settings of this test; the copies change shipped points only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
FRV = "fondsgebundene_rentenversicherung"
RLV = "risikolebensversicherung"
BU = "berufsunfaehigkeit"
PFLEGE = "pflegerentenversicherung"


def yearly(first: int, count: int, step: int = 12) -> list[int]:
    return [first + step * k for k in range(count)]


# case -> (product, point, changes, the months of the premium as shipped, in the copy). The
# months are those of the frame, ``t``, in which the column ``premiums`` is not 0.
RUN_CASES = {
    # RV's point 1, annual, 17 premium years, issue in January: the year's premium on the
    # main due date in April, three months after each anniversary.
    "rv-main-due": (RV, 1, {"main_due_month": "4"}, yearly(0, 17), yearly(3, 17)),
    # FRV's point 3, quarterly to month 443, 13 months in force: the instalments in the
    # rhythm of the policy months, from month 15, not from the valuation month.
    # FRV's premiums carry in the first month of the payout (t = 444 on point 3, 204 on point
    # 2) the Fondsguthaben annuitised at Rentenbeginn, the single premium of the annuity.
    "frv-year-begun": (FRV, 3, {"duration_m_init": "13"}, yearly(0, 148, 3) + [444],
                       yearly(15, 143, 3) + [444]),
    # FRV's point 2, a single premium, 24 months in force: the Einmalbeitrag paid at
    # conclusion does not fall again in the valuation month (and the copy, which states no
    # units, has no Fondsguthaben to annuitise).
    "frv-single-in-force": (FRV, 2, {"duration_m_init": "24"}, [0, 204], []),
    # RLV's point 1, annual, 25 premium years, issue in January: the premium on the main due
    # date in April.
    "rlv-main-due": (RLV, 1, {"main_due_month": "4"}, yearly(0, 25), yearly(3, 25)),
    # RLV's point 5, quarterly, 30 premium years: the instalments counted from the main due
    # date in February, one month after each quarter of the policy year.
    "rlv-main-due-quarterly": (RLV, 5, {"main_due_month": "2"}, yearly(0, 120, 3),
                               yearly(1, 120, 3)),
    # BU's point 4, annual to the Endalter, 42 premium years: the premium on the main due
    # date in April.
    "bu-main-due": (BU, 4, {"main_due_month": "4"}, yearly(0, 42), yearly(3, 42)),
    # Pflege's point 3, quarterly to its premium end age, 220 instalments: counted from the
    # main due date in March, two months after each quarter of the policy year.
    "pflege-main-due-quarterly": (PFLEGE, 3, {"main_due_month": "3"}, yearly(0, 220, 3),
                                  yearly(2, 220, 3)),
    # Pflege's point 6, a single premium, 24 months in force: the Einmalbeitrag paid at
    # conclusion does not fall in the frame.
    "pflege-single-in-force": (PFLEGE, 6, {"duration_m_init": "24"}, [0], []),
}

# case -> (product, point, changes, cell, month, what the copy's value is): the cell, not 0
# on the point as shipped in the month, is 0 on the copy's point there (``"none"``) or below
# the shipped value (``"less"``, where the cell sums what falls at conclusion with other
# amounts). ``None`` as the month is the first projected month, ``t_start()``, of each.
CELL_CASES = {
    # A point five months in force pays no acquisition expense, initial commission or
    # acquisition charge in its first projected month, which new business pays in its own.
    "rv-in-force-expense": (RV, 1, {"duration_m_init": "5"}, "expenses_acq", None, "none"),
    "frv-in-force-expense": (FRV, 1, {"duration_m_init": "5"}, "expense_acq_pp", None,
                             "none"),
    "frv-in-force-commission": (FRV, 1, {"duration_m_init": "5"}, "comm_acq_pp", None,
                                "none"),
    "frv-single-in-force-charge": (FRV, 2, {"duration_m_init": "24"}, "charge_acq_pp", None,
                                   "none"),
    # BU's expenses hold the acquisition loading beside the administration, which a point in
    # force pays as new business does.
    "bu-in-force-expense": (BU, 1, {"duration_m_init": "5"}, "expenses", None, "less"),
    # Pflege's expenses hold the Zillmerung beside the administration.
    "pflege-in-force-expense": (PFLEGE, 1, {"duration_m_init": "5"}, "expenses", None, "less"),
    # Pflege's point 7, a Wartezeit of 36 months, with its contract date six months after the
    # technical start: no incidence in month 38, inside the Wartezeit from the contract date,
    # where the point as shipped has it.
    "pflege-wartezeit": (PFLEGE, 7, {"contract_date_offset_m": "6"}, "inc_force", 38, "none"),
}


def premium_months(data: bytes, point_id: int) -> list[int]:
    """The months ``t`` of a written frame in which the point's ``premiums`` is not 0."""
    header = data.decode("ascii").split("\n", 1)[0].split(",")[1:]
    at, column = header.index("t"), header.index("premiums")
    return [int(fields[at]) for fields in
            (line.split(",") for line in frames(data)[point_id])
            if float(fields[column]) != 0.0]


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (folder, exit status, output, stderr, written file)}``: one scratch copy per
    run case with its point changed, run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(RUN_CASES)) as pool:
            for case, (product, point_id, changes, _shipped, _copy) in RUN_CASES.items():
                folder = product_copy(base, product, case)
                edit_point(folder, point_id, **changes)
                out = base / f"{case}-out"
                started[case] = (folder, pool.submit(run_cache.run, ROOT, str(folder), out,
                                                     timeout=900), out / "result_cf.csv")
            results = {}
            for case, (folder, future, path) in started.items():
                done = future.result()
                results[case] = (folder, done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "due", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_the_copy_runs_and_changes_its_point_alone(runs, case_runs, case):
    product, point_id, _changes, _shipped, _copy = RUN_CASES[case]
    _folder, code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    assert differing(frames(shipped_path.read_bytes()), frames(path.read_bytes())) == [point_id]


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_the_premium_falls_in_the_months_the_case_expects(runs, case_runs, case):
    _product, point_id, _changes, shipped_months, copy_months = RUN_CASES[case]
    shipped_path = runs[RUN_CASES[case][0]][3]
    path = case_runs[case][4]
    assert premium_months(shipped_path.read_bytes(), point_id) == shipped_months
    assert premium_months(path.read_bytes(), point_id) == copy_months


@pytest.fixture(scope="module")
def case_models(tmp_path_factory):
    """``{case: model}``: one scratch copy per cell case with its point changed, read as a
    modelx model."""
    base = tmp_path_factory.mktemp("due-cells")
    models = {}
    for n, (case, (product, point_id, changes, _cell, _t, _what)) in enumerate(
            sorted(CELL_CASES.items())):
        folder = product_copy(base, product, case)
        edit_point(folder, point_id, **changes)
        models[case] = mx.read_model(folder / MODELS[product], name=f"DueProbe{n}")
    yield models
    for model in models.values():
        model.close()


@pytest.mark.parametrize("case", sorted(CELL_CASES))
def test_the_cell_acts_in_the_month_the_case_names(case_models, product_models, case):
    product, point_id, _changes, cell, t, what = CELL_CASES[case]
    copy = case_models[case].Projection[point_id]
    shipped = product_models(product).Projection[point_id]
    before = shipped.cells[cell](shipped.t_start() if t is None else t)
    got = copy.cells[cell](copy.t_start() if t is None else t)
    assert before != 0.0, (case, before)
    assert (got == 0.0 if what == "none" else 0.0 < got < before), (case, before, got)
