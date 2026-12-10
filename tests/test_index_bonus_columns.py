"""The result columns ``claims_annuity_bonus`` and ``claims_survivor`` in the frame of the
Indexpolice (``docs/core.md``, "The payout phase", "The Indexpolice on the payout of the core").

The core's cells ``claims_annuity_bonus(t)``, the *Überschussrente* of the annuitants alive,
``payout_sur_inst_pp(t) * pols_payout(t)``, and ``claims_survivor(t)``, the
*Hinterbliebenenrente*, are 0.0 where the product pays no annuity from surplus and no
survivor's annuity; the Indexpolice's ``annuity_outgo(t)`` subtracts both from ``net_cf``, and
its frame ``result_cf()`` carries both behind ``claims_guarantee``, the core's cells as they
are. The oracle runs scratch copies of the core and the product (the copy of the product folder
follows the core's symlinks), run against run, never against a stored number:

- *without a fixture* ``claims_survivor`` is 0.0 in every month of every shipped point, and
  ``claims_annuity_bonus`` too except the annual rise of the use ``volldynamisch``, and a copy
  whose ``result_cf_columns()`` names neither pair, the frame before the columns, writes the
  file of the run as shipped without the two columns, every other column the same text;
- *an Überschussrente*: the copy's ``Projection`` overrides the core's hook ``payout_sur_pp()``
  with a fixed amount above 0; it runs under both engines of the runner, every check true, and
  its file is not the file of the run as shipped; read as a model, on every shipped point the
  column ``claims_annuity_bonus`` of the frame is ``payout_sur_inst_pp(t) * pols_payout(t)`` in
  every month, above 0 in every pay month of the payout with annuitants alive
  (``is_in_payout``, ``is_annuity_pay_month``, ``pols_payout(t)`` above 0), at least one shipped
  point annuitising, ``claims_survivor`` stays 0.0, and every check is true, ``check_net_cf``
  among them.

The amount of the fixture is a setting of this test; the copies change no shipped point.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from helpers import ROOT, TOOLS_DIR, load_tool, once_per_session, parse_output, product_copy, \
    read_points
from test_event_form import add_cells, projection_file
from test_transfer_columns import check_cells, drop_pairs, read_with, without

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

INDEX = "indexpolice"
COLUMNS = ("claims_annuity_bonus", "claims_survivor")

# The fixture amount: the monthly annuity from surplus per policy before escalation.
BONUS = 25.0

SURPLUS = f'''

def payout_sur_pp():
    """The annuity from surplus of the fixture, a fixed amount a month.

    Override reason: the test sets an Überschussrente, tests/test_index_bonus_columns.py
    """
    return {BONUS!r}
'''

# case -> (the cells put into the Projection or the columns the copy's frame drops, the
# runner's further arguments, what the run gives: "changed", every check true and another
# file; "without", every check true and the file of the run as shipped without the columns).
RUN_CASES = {
    "bonus": (SURPLUS, [], "changed"),
    "bonus-modelx": (SURPLUS, ["--engine", "modelx"], "changed"),
    "without": (COLUMNS, [], "without"),
}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case with
    its fixture, run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(RUN_CASES)) as pool:
            for case, (text, args, what) in RUN_CASES.items():
                folder = product_copy(base, INDEX, case)
                if what == "without":
                    drop_pairs(projection_file(folder, INDEX), text)
                else:
                    add_cells(projection_file(folder, INDEX), text)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "index-bonus-columns", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_runs_as_its_case_says(runs, case_runs, case):
    text, _args, what = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[INDEX]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["model points"] == shipped_output["model points"]
    assert output["checks"] == "all true"
    shipped = shipped_path.read_bytes()
    header = shipped.decode("ascii").split("\n", 1)[0].split(",")
    assert header[header.index("claims_guarantee") + 1:][:2] == list(COLUMNS)
    if what == "changed":
        assert path.read_bytes() != shipped
    else:
        assert path.read_bytes() == without(shipped, text)


def test_the_frame_carries_both_columns_and_the_bonus_is_the_rise_of_volldynamisch(
        product_models):
    """Without a fixture ``claims_survivor`` is 0.0 everywhere; ``claims_annuity_bonus`` is 0.0
    except where the use is ``volldynamisch`` and the point annuitises, where the annual rise
    of the annuity stands in it (tests/test_index_surplus_payout.py)."""
    space = product_models(INDEX).Projection
    for point_id in read_points(ROOT / "products" / INDEX)[1]:
        item = space[point_id]
        frame = item.result_cf_dict()
        for column in COLUMNS:
            assert list(frame[column]) == list(range(item.t_start(), item.proj_len()))
        assert set(frame["claims_survivor"].values()) == {0.0}, point_id
        if item.surplus_use_payout() != "volldynamisch" or item.payout_guar_pp() == 0.0:
            assert set(frame["claims_annuity_bonus"].values()) == {0.0}, point_id


def test_the_bonus_column_is_the_surplus_instalment_on_the_annuitants():
    model = read_with(INDEX, "IndexBonusColumns", SURPLUS)
    try:
        space = model.Projection
        annuitising = []
        for point_id in read_points(ROOT / "products" / INDEX)[1]:
            item = space[point_id]
            frame = item.result_cf_dict()
            paying = []
            for t, value in frame["claims_annuity_bonus"].items():
                assert value == item.payout_sur_inst_pp(t) * item.pols_payout(t), (point_id, t)
                if (item.is_in_payout(t) and item.is_annuity_pay_month(t)
                        and item.pols_payout(t) > 0.0):
                    assert value > 0.0, (point_id, t)
                    paying.append(t)
            if item.annuitised_share() > 0.0:
                assert paying, point_id
                annuitising.append(point_id)
            else:
                assert set(frame["claims_annuity_bonus"].values()) == {0.0}, point_id
            assert set(frame["claims_survivor"].values()) == {0.0}, point_id
            names = check_cells(item)
            assert "check_net_cf" in names
            for check in names:
                assert item.cells[check](), (point_id, check)
        assert annuitising
    finally:
        model.close()
