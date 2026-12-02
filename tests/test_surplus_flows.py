"""The surplus streams in the products' uses (``docs/core.md``, "The surplus streams").

The core holds the interest, the risk and the cost surplus of a period and their total
``surplus_total_pp``; the products' uses receive them. On every shipped point the risk and
the cost stream are 0 and the products compute as before (``tests/test_core_surplus.py``);
with a rate a rule sets the use receives the stream. The oracle runs a scratch copy of the
core and the product (the copy of the product folder follows the core's symlinks), run
against run, never against a stored number:

- *a fixture sets a rate:* the copy has the rate of the risk or the cost stream, and where
  the product has no base of its own the base, overridden in the product's ``Projection``;
  the copy runs, every check true, and its file is not the file of the run as shipped; read
  as a model, the use of every shipped point receives exactly the rate times the base;
- *a use the product does not compute:* RV computes ``ansammlung`` alone (its balance after the
  credit less the administration charge on a point with an *Ansammlungsguthaben* at the
  valuation date), and a copy whose point states another use of the class's list ends that
  point with the error that names the value; a model whose point states ``bonus`` raises it
  in the cell of the use;
- *without the fixture nothing:* on the product as shipped no stream reaches the use
  (``tests/test_core_surplus.py``).

The rates and bases of the cases are settings of this test; the copies change shipped
points only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy, read_points)
from test_core_surplus import rlv_rebate_at_issue_rate
from test_event_form import add_cells, projection_file

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
BASIS = "basisrente"
FRV = "fondsgebundene_rentenversicherung"
RLV = "risikolebensversicherung"

# The fixtures a case puts into the product's Projection: the rate of a stream, and a base
# where the product has no base of its own.
STREAM_CELL = '''

def surplus_{stream}_{cell}(k):
    """The {cell} of the {stream} surplus a test sets.

    Override reason: the test sets a {cell} of the {stream} surplus, tests/test_surplus_flows.py
    """
    return {value!r}
'''


def fixture(stream: str, rate: float, base: float | None = None) -> str:
    text = STREAM_CELL.format(stream=stream, cell="rate", value=rate)
    if base is not None:
        text += STREAM_CELL.format(stream=stream, cell="base_pp", value=base)
    return text


# The rates and bases of the cases.
RATE, BASE = 0.25, 40.0

# case -> (product, {point: changed columns}, the cells put into the Projection, what the
# run gives: ``"changed"``, every check true and another file; or the text of the failure
# line of the point that ends).
RUN_CASES = {
    # RV's point 1 states the Bonusrente, a use of the class's list RV does not compute.
    "rv-bonusrente": (RV, {1: {"surplus_use": "bonusrente"}}, "",
                      "surplus_use bonusrente is not computed by this product"),
    # Basis: a risk surplus of a rate and a base, credited to the account of every paying
    # point in every year of the accumulation.
    "basis-risk": (BASIS, {}, fixture("risk", RATE, BASE), "changed"),
    # FRV: a cost surplus at a rate on the month's charges for costs, the product's base,
    # credited to the fund of every point whose use is fonds.
    "frv-cost": (FRV, {}, fixture("cost", RATE), "changed"),
    # RLV: a risk surplus at a rate on the first-order risk premium of the policy year, the
    # product's base, set against the premium of every point of the Beitragsverrechnung.
    "rlv-risk": (RLV, {}, fixture("risk", RATE), "changed"),
}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case with
    its fixture, run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(RUN_CASES)) as pool:
            for case, (product, points, text, _what) in RUN_CASES.items():
                folder = product_copy(base, product, case)
                for point_id, changes in points.items():
                    edit_point(folder, point_id, **changes)
                if text:
                    add_cells(projection_file(folder, product), text)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, timeout=900), \
                    out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "surplus-flows", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_with_a_fixture_runs_as_its_case_says(runs, case_runs, case):
    product, points, _text, what = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[product]
    assert shipped_code == 0, shipped_stderr
    assert output["model points"] == shipped_output["model points"]
    if what == "changed":
        assert code == 0 and "FAILED" not in stderr, stderr
        assert output["checks"] == "all true"
        assert path.read_bytes() != shipped_path.read_bytes()
    else:
        assert code == 1
        failed = [line for line in stderr.splitlines() if line.startswith("FAILED")]
        assert failed and all(what in line for line in failed), stderr
        assert len(failed) == len(points)


# --------------------------------------------------------------------------- the use in a model

def _model_point_bonus():
    row = dict(data.model_point_table_dict()[point_id])               # noqa: F821
    row["surplus_use"] = "bonus"
    return row


def test_rv_refuses_a_use_it_does_not_compute_in_the_cell_of_the_use():
    model = mx.read_model(product_copy_path(RV), name="SurplusFlowsRvBonus")
    try:
        model.Projection.model_point.formula = _model_point_bonus
        item = model.Projection[1]
        with pytest.raises(Exception, match="surplus_use bonus is not computed"):
            item.bonus_credited_pp(item.k_start())
        with pytest.raises(Exception, match="surplus_use bonus is not computed"):
            item.surplus_use()
    finally:
        model.close()


def test_rv_computes_the_ansammlung_on_every_shipped_point(product_models):
    """The balance after the year's credit is the opening balance plus the credit; on a point
    with an *Ansammlungsguthaben* at the valuation date, in the *Aufschubzeit*, less the
    administration charge ``charge_admin_sur_av_ann`` on that balance (the rule of
    2026-11-30)."""
    projection = product_models(RV).Projection
    charged = 0
    for point_id in read_points(ROOT / "products" / RV)[1]:
        item = projection[point_id]
        assert item.surplus_use() == "ansammlung"
        k = item.k_start()
        balance = item.av_sur_pp(k) + item.bonus_credited_pp(k)
        if float(item.model_point()["av_sur_pp_init"]) > 0.0 and item.accounts_open(k):
            charge = item.param("charge_admin_sur_av_ann")
            assert charge > 0.0
            assert item.av_sur_pp_at(k, "AFT_INT") == balance - charge * balance, point_id
            charged += 1
        else:
            assert item.av_sur_pp_at(k, "AFT_INT") == balance, point_id
    assert charged > 0


def probe_model(product, name, *fixtures):
    """The product as shipped read as a model of the test alone, with the cells of the
    fixtures ``(stream, rate, base or None)`` set on its Projection."""
    model = mx.read_model(product_copy_path(product), name=name)
    for stream, rate, base in fixtures:
        model.Projection.cells[f"surplus_{stream}_rate"].formula = f"lambda k: {rate!r}"
        if base is not None:
            model.Projection.cells[f"surplus_{stream}_base_pp"].formula = f"lambda k: {base!r}"
    return model


def test_basis_credits_the_risk_surplus_to_the_account_as_rate_times_base():
    model = probe_model(BASIS, "SurplusFlowsBasis", ("risk", RATE, BASE))
    try:
        allocating = 0
        for point_id in read_points(ROOT / "products" / BASIS)[1]:
            item = model.Projection[point_id]
            gamma = item.param("charge_admin_av_ann")
            for k in range(item.k_start(), item.k_conv()):
                allocating += 1
                assert item.surplus_risk_pp(k) == RATE * BASE
                assert item.surplus_total_pp(k) == item.surplus_int_pp(k) + RATE * BASE
                assert item.av_pp_at(k, "AFT_INT") == (
                    item.av_pp_at(k, "AFT_PREM") * (1.0 + item.cred_rate(k) - gamma)
                    + RATE * BASE)
        assert allocating
    finally:
        model.close()


def test_frv_credits_the_cost_surplus_to_the_fund_as_rate_times_base():
    model = probe_model(FRV, "SurplusFlowsFrv", ("cost", RATE, None))
    try:
        credited = 0
        for point_id in read_points(ROOT / "products" / FRV)[1]:
            item = model.Projection[point_id]
            for t in range(item.t_start(), item.proj_len()):
                base = item.surplus_cost_base_pp(t)
                assert base == (item.charge_acq_pp(t) + item.charge_admin_prem_pp(t)
                                + item.charge_admin_fund_pp(t) + item.charge_policy_fee_pp(t))
                assert item.surplus_total_pp(t) == RATE * base
                closing = item.av_pp_at(t, "AFT_WD") - item.charge_risk_pp(t)
                if item.surplus_use() == "fonds" and base != 0.0:
                    credited += 1
                    assert item.surplus_credit_pp(t) == RATE * base
                    assert item.av_pp_at(t, "BEF_DECR") == closing + RATE * base
                    assert item.surplus_credit(t) == RATE * base * item.pols_if(t)
                else:
                    assert item.surplus_credit_pp(t) == 0.0
                    assert item.av_pp_at(t, "BEF_DECR") == closing
        assert credited
    finally:
        model.close()


@pytest.mark.parametrize("stream", ["risk", "cost"])
def test_rlv_sets_the_stream_against_the_premium_as_rate_times_base(stream):
    model = probe_model(RLV, f"SurplusFlowsRlv_{stream}", (stream, RATE, None))
    try:
        set_against = 0
        for point_id in read_points(ROOT / "products" / RLV)[1]:
            item = model.Projection[point_id]
            for y in range(item.duration(item.t_start()), item.proj_len_y()):
                t = 12 * y
                base = getattr(item, f"surplus_{stream}_base_pp")(y)
                assert item.surplus_total_pp(y) == RATE * base
                fixed = rlv_rebate_at_issue_rate(item, t)
                if (item.surplus_use() == "beitragsverrechnung"
                        and item.prem_due(item.prem_year_due_mth(t)) and base != 0.0):
                    set_against += 1
                    assert item.prem_rebate_pp(t) == fixed + RATE * base
                else:
                    assert item.prem_rebate_pp(t) == fixed
        assert set_against
    finally:
        model.close()


def product_copy_path(product):
    """The product's model folder as shipped, read by a model of the test alone."""
    return ROOT / "products" / product / MODELS[product]
