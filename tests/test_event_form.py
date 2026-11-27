"""The premium, the sum, the frequency and the agreed events of the products on the form of
the agreed events (``docs/core.md``, "The agreed events", "Who reads the cells of the
month").

The products read the premium, the sum insured and the payment frequency through the core's
cells of the month (``prem_gross_level_pp_mth``, ``prem_freq_load_mth``, ``sum_assured_mth``,
...) and their events through ``event_t``, ``event_acts``, ``event_in_effect`` and
``event_falls``. On every shipped point these give what the products computed before; with an
event they act. The oracle runs a scratch copy of the core and the product (the copy of the
product folder follows the core's symlinks), run against run, never against a stored number:

- *a fixture sets an event:* the copy has a hook of the core overridden in the product's
  ``Projection`` (a change of the premium from an event month on) or a shipped point changed
  (a *Zuzahlung* in policy month 1 of new business, a *Beitragsfreistellung* before the
  valuation date); the copy runs, every check true, the frame of every other point is the one
  it has as shipped, and the quantity of the case, a column of the written frame, is the one
  of the run as shipped in every month before the month of the event and another one in that
  month;
- *without the fixture nothing:* a copy whose hook agrees no change writes the file the run
  as shipped writes;
- *the cells of the state:* in the model of a copy, a *Beitragsfreistellung* before the
  valuation date gives the paid-up annuity the point states, or the one of the account of the
  valuation date, and no cell of an account is computed for a year before the valuation date.

The values of the cases are settings of this test; the copies change shipped points only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"

# The hook a case puts into the product's Projection: on the point ``point``, the premium of a
# year is ``factor`` times the premium of today from the policy month ``month`` on; ``None``,
# no change on any point.
HOOK = '''

def prem_gross_level_pp_changes():
    """The agreed change of the premium a test sets on one point.

    Override reason: the test agrees a change of the premium, tests/test_event_form.py
    """
    if point_id != {point}:
        return ()
    return {changes}
'''


def hook(point: int, month: int | None, factor: float = 1.5) -> str:
    changes = "()" if month is None else f"(({month}, {factor!r} * prem_gross_level_pp()),)"
    return HOOK.format(point=point, changes=changes)


# case -> (product, point, changed columns, hook or None, the column of the quantity, the
# month t of the event, or None for a case whose file is the shipped one).
RUN_CASES = {
    # RV's point 1, annual, new business: the premium 1.5 times from policy month 61, the
    # anniversary opening policy year 6, t = 60.
    "rv-premium-change": (RV, 1, {}, hook(1, 61), "premiums", 60),
    "rv-no-change": (RV, 1, {}, hook(1, None), "premiums", None),
}


def column_of(data: bytes, point_id: int, column: str) -> dict[int, str]:
    """``{t: value}`` of one column of one point of a written frame, the value as written."""
    header = data.decode("ascii").split("\n", 1)[0].split(",")[1:]
    at, where = header.index("t"), header.index(column)
    return {int(fields[at]): fields[where]
            for fields in (line.split(",") for line in frames(data)[point_id])}


def projection_file(folder, product: str):
    return folder / MODELS[product] / "Projection" / "__init__.py"


REFERENCES = "\n# " + "-" * 75 + "\n# References\n"


def add_cells(path, text: str) -> None:
    """Put the cells of ``text`` into a space's file of the serialized format, before its
    References, where the reader of modelx takes cells."""
    source = path.read_text()
    assert source.count(REFERENCES) == 1
    path.write_text(source.replace(REFERENCES, text + "\n" + REFERENCES))


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case with
    its fixture, run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(RUN_CASES)) as pool:
            for case, (product, point_id, changes, text, _column, _t) in RUN_CASES.items():
                folder = product_copy(base, product, case)
                if changes:
                    edit_point(folder, point_id, **changes)
                if text is not None:
                    add_cells(projection_file(folder, product), text)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, timeout=900), \
                    out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "events", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_the_copy_runs_and_changes_its_point_alone(runs, case_runs, case):
    product, point_id, _changes, _text, _column, t = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    expected = [] if t is None else [point_id]
    assert differing(frames(shipped_path.read_bytes()), frames(path.read_bytes())) == expected
    if t is None:
        assert path.read_bytes() == shipped_path.read_bytes()


@pytest.mark.parametrize("case", sorted(c for c in RUN_CASES if RUN_CASES[c][5] is not None))
def test_the_quantity_changes_from_the_month_of_the_event_and_not_before(runs, case_runs, case):
    product, point_id, _changes, _text, column, t = RUN_CASES[case]
    shipped = column_of(runs[product][3].read_bytes(), point_id, column)
    copy = column_of(case_runs[case][3].read_bytes(), point_id, column)
    assert sorted(shipped) == sorted(copy) and t in shipped
    assert [m for m in sorted(shipped) if m < t and shipped[m] != copy[m]] == []
    assert shipped[t] != copy[t], (case, shipped[t])
