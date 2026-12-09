"""The riders in the products' statements (``docs/core.md``, "The riders", "Who books the
riders").

A rider is a premium and a benefit stream of its own on the contract; the core gives both as
0, so on every shipped point no rider has a premium or a benefit and the products compute
as before (``tests/test_core_riders.py``). The products that book the riders take the
premiums into their statement and subtract the benefits, the result column
``claims_rider``, from ``net_cf``, and their checks count both. The oracle runs a scratch
copy of the core and the product (the copy of the product folder follows the core's
symlinks), run against run, never against a stored number:

- *a fixture rider:* the copy's ``Projection`` gives a rider a premium, and where the
  product leaves the hook of the benefit to the core a benefit too; the copy runs, every check
  true, and its file is not the file of the run as shipped; read as a model with the fixture,
  every month of every shipped point carries the premium in ``premiums`` and the premium less
  the benefit in ``net_cf``, beside the statement as shipped;
- *the state* ``waiver`` *at a shipped point:* in FRV the premium keeps falling into the fund
  and the disability rider ``di`` pays it, its benefit in ``claims_rider``; a copy whose
  point states the waiver and the rider runs, every check true, and one whose point states
  the waiver without the rider ends that point with the error that names the rider;
- *without the fixture nothing:* on the products as shipped no rider has a premium or a
  benefit (``tests/test_core_riders.py``), and the comparison with the parent commit shows
  the files unchanged.

The amounts of the fixtures are settings of this test; the copies change shipped points
only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy, read_points)
from test_event_form import add_cells, projection_file

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

FRV = "fondsgebundene_rentenversicherung"
PFLEGE = "pflegerentenversicherung"
RIESTER = "riester_rente"

# The amounts of the fixture riders, per policy in every month: the term rider's premium and
# the accident rider's benefit.
PREMIUM, BENEFIT = 2.5, 1.75

PREMIUM_CELL = f'''

def rider_prem_inst_pp(rider, t):
    """The premium of the fixture rider a test sets.

    Override reason: the test sets a premium of the term rider, tests/test_rider_flows.py
    """
    return {PREMIUM!r} if rider == "risk" else 0.0
'''

BENEFIT_CELL = f'''

def rider_benefit_pp(rider, t):
    """The benefit of the fixture rider a test sets.

    Override reason: the test sets a benefit of the accident rider, tests/test_rider_flows.py
    """
    return {BENEFIT!r} if rider == "accident" else 0.0
'''

# The disability rider of a point in the waiver: the column that agrees it.
WAIVER = {"prem_status": "waiver", "di_waiver": "1"}

# case -> (product, {point: changed columns}, the cells put into the Projection, what the
# run gives: ``"changed"``, every check true and another file; ``"same"``, every check true
# and the file of the run as shipped; or the text of the failure
# line of the point that ends).
RUN_CASES = {
    # FRV: a premium of the term rider, booked beside the charges; FRV's hook of the benefit
    # is its own, the waiver's.
    "frv-rider": (FRV, {}, PREMIUM_CELL, "changed"),
    # FRV's point 1 in the waiver with the disability rider, which pays the premium.
    "frv-waiver": (FRV, {1: WAIVER}, "", "changed"),
    # FRV's point 1 in the waiver without the rider: nobody pays the premium.
    "frv-waiver-without-rider": (FRV, {1: {"prem_status": "waiver"}}, "",
                                 "prem_status waiver needs the disability rider di"),
    # Pflege: a premium of the term rider and a benefit of the accident rider, booked in
    # premiums and net_cf.
    "pflege-rider": (PFLEGE, {}, PREMIUM_CELL + BENEFIT_CELL, "changed"),
    # Riester: the core's rider premium beside the contribution and a benefit, booked in
    # premiums and net_cf; the class's column rider_prem_pp stays the carve-out.
    "riester-rider": (RIESTER, {}, PREMIUM_CELL + BENEFIT_CELL, "changed"),
    # Riester's point 1 in the waiver: the insurer pays the contribution, which flows as on
    # the paying point, the Zulage running on, so the copy writes the file as shipped.
    "riester-waiver": (RIESTER, {1: {"prem_status": "waiver"}}, "", "same"),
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

    return once_per_session(tmp_path_factory, "rider-flows", run)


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
    elif what == "same":
        assert code == 0 and "FAILED" not in stderr, stderr
        assert output["checks"] == "all true"
        assert path.read_bytes() == shipped_path.read_bytes()
    else:
        assert code == 1
        failed = [line for line in stderr.splitlines() if line.startswith("FAILED")]
        assert failed and all(what in line for line in failed), stderr
        assert len(failed) == len(points)


# --------------------------------------------------------------------------- the statement in a model

_rider_prem_inst_pp = PREMIUM_CELL.strip()
_rider_benefit_pp = BENEFIT_CELL.strip()


def probe_model(product, name, benefit=True, points=None):
    """The product as shipped read as a model of the test alone, with the fixture rider's
    premium and, with ``benefit``, its benefit set on its Projection; with ``points``,
    ``{point: changed columns}``, the model points so changed."""
    model = mx.read_model(ROOT / "products" / product / MODELS[product], name=name)
    space = model.Projection
    space.rider_prem_inst_pp.formula = _rider_prem_inst_pp
    if benefit:
        space.rider_benefit_pp.formula = _rider_benefit_pp
    if points:
        space.model_point.formula = changed_model_point(points)
    return model


def changed_model_point(points):
    """A formula of ``model_point()`` that states the columns of ``points`` on its points."""
    source = (
        "def model_point():\n"
        "    row = dict(data.model_point_table_dict()[point_id])\n"
        f"    row.update({points!r}.get(point_id, {{}}))\n"
        "    return row\n")
    return source


def months(item):
    return range(item.t_start(), item.proj_len())


def plus(value, term):
    """``value + term`` where the term is not 0, as the products add a rider's amount."""
    return value + term if term != 0.0 else value


def minus(value, term):
    return value - term if term != 0.0 else value


def test_frv_books_a_rider_beside_the_charges(product_models):
    shipped = product_models(FRV).Projection
    model = probe_model(FRV, "RiderFlowsFrv")
    try:
        booked = 0
        for point_id in read_points(ROOT / "products" / FRV)[1]:
            item, as_shipped = model.Projection[point_id], shipped[point_id]
            for t in months(item):
                premium = item.rider_premiums(t)
                benefit = item.claims_rider(t)
                stands = item.rider_in_force("risk", t)
                assert premium == (PREMIUM * item.pols_if(t) if stands else 0.0)
                assert benefit == (BENEFIT * item.pols_if(t)
                                   if item.rider_in_force("accident", t) else 0.0)
                booked += premium != 0.0
                assert item.premiums(t) == plus(as_shipped.premiums(t), premium)
                assert item.net_cf(t) == minus(plus(as_shipped.net_cf(t), premium), benefit)
                assert item.av_pp_at(t, "BEF_DECR") == as_shipped.av_pp_at(t, "BEF_DECR")
            if any(item.rider_agreed(r) for r in ("risk", "accident")):
                assert item.check_net_cf() and item.check_prem_split()
        assert booked
    finally:
        model.close()


def test_frv_s_disability_rider_pays_the_premium_in_the_waiver(product_models):
    shipped = product_models(FRV).Projection
    model = mx.read_model(ROOT / "products" / FRV / MODELS[FRV], name="RiderFlowsFrvWaiver")
    try:
        model.Projection.model_point.formula = changed_model_point(
            {1: {"prem_status": "waiver", "di_waiver": 1}})
        item, as_shipped = model.Projection[1], shipped[1]
        paid = 0
        for t in months(item):
            assert item.is_prem_waived(t) and item.prem_flows(t)
            assert item.rider_in_force("di", t)
            assert item.prem_charged_inst_pp(t) == as_shipped.prem_charged_inst_pp(t)
            assert item.waiver_prem_pp(t) == item.prem_charged_inst_pp(t)
            benefit = item.claims_rider(t)
            assert benefit == item.prem_charged_inst_pp(t) * item.pols_if(t)
            paid += benefit != 0.0
            assert item.premiums(t) == as_shipped.premiums(t)
            assert item.av_pp_at(t, "BEF_DECR") == as_shipped.av_pp_at(t, "BEF_DECR")
            assert item.net_cf(t) == minus(as_shipped.net_cf(t), benefit)
        assert paid
        for check in ("check_net_cf", "check_prem_split", "check_units_roll_fwd",
                      "check_av_roll_fwd", "check_benefit_funding", "check_acq_charge"):
            assert item.cells[check](), check
    finally:
        model.close()


def test_frv_refuses_a_waiver_without_the_disability_rider():
    model = mx.read_model(ROOT / "products" / FRV / MODELS[FRV], name="RiderFlowsFrvNoRider")
    try:
        model.Projection.model_point.formula = changed_model_point(
            {1: {"prem_status": "waiver"}})
        item = model.Projection[1]
        with pytest.raises(Exception, match="needs the disability rider di"):
            item.prem_flows(item.t_start())
    finally:
        model.close()


# The riders of the schema point of the group benefit and premium, as a model point states them.
ALL_RIDERS = {"risk_rider_sum": 10000.0, "accident_rider_sum": 20000.0, "di_waiver": 1,
              "di_rider_annuity": 6000.0, "care_rider_annuity": 3000.0,
              "survivor_rider_annuity": 2400.0}


def test_pflege_books_a_rider_in_premiums_and_net_cf(product_models):
    shipped = product_models(PFLEGE).Projection
    model = probe_model(PFLEGE, "RiderFlowsPflege")
    try:
        booked = 0
        for point_id in read_points(ROOT / "products" / PFLEGE)[1]:
            item, as_shipped = model.Projection[point_id], shipped[point_id]
            for t in months(item):
                premium = item.rider_premiums(t)
                benefit = item.claims_rider(t)
                assert premium == (PREMIUM * item.pols_prem(t)
                                   if item.rider_in_force("risk", t) else 0.0)
                assert benefit == (BENEFIT * item.pols_if(t)
                                   if item.rider_in_force("accident", t) else 0.0)
                booked += premium != 0.0 and benefit != 0.0
                assert item.premiums(t) == plus(as_shipped.premiums(t), premium)
                assert item.expenses(t) == as_shipped.expenses(t)
                # The back payment of a deferral, prem_deferred_cf, is income of net_cf
                # beside the premiums, the rider's premium no part of it.
                assert item.prem_deferred_cf(t) == as_shipped.prem_deferred_cf(t)
                assert item.net_cf(t) == minus(item.premiums(t) + item.prem_deferred_cf(t)
                                               - item.claims(t) - item.expenses(t)
                                               - item.claim_expenses(t),
                                               benefit)
            if any(item.rider_agreed(r) for r in ("risk", "accident")):
                assert item.check_net_cf()
        assert booked
    finally:
        model.close()


def test_pflege_s_waiver_in_the_care_case_ends_the_riders(product_models):
    shipped = product_models(PFLEGE).Projection
    model = probe_model(PFLEGE, "RiderFlowsPflegeWaiver", points={12: ALL_RIDERS})
    try:
        item, as_shipped = model.Projection[12], shipped[12]
        assert item.prem_status() == "waiver" and item.claim_status() != "none"
        assert all(item.rider_agreed(r) for r in ("risk", "accident"))
        for t in months(item):
            assert item.is_prem_waived(t) and item.prem_flows(t)
            assert not item.rider_in_force("risk", t) and not item.rider_in_force("accident", t)
            assert item.rider_premiums(t) == 0.0 == item.claims_rider(t)
            assert item.premiums(t) == as_shipped.premiums(t)
            assert item.net_cf(t) == as_shipped.net_cf(t)
    finally:
        model.close()


def test_riester_books_the_core_s_rider_beside_the_contribution(product_models):
    shipped = product_models(RIESTER).Projection
    model = probe_model(RIESTER, "RiderFlowsRiester")
    try:
        booked = 0
        for point_id in read_points(ROOT / "products" / RIESTER)[1]:
            item, as_shipped = model.Projection[point_id], shipped[point_id]
            assert item.rider_prem_pp() == as_shipped.rider_prem_pp()
            for t in months(item):
                premium = item.rider_premiums(t)
                benefit = item.claims_rider(t)
                assert premium == (PREMIUM * item.pols_prem(t)
                                   if item.rider_in_force("risk", t) else 0.0)
                assert benefit == (BENEFIT * item.pols_if(t)
                                   if item.rider_in_force("accident", t) else 0.0)
                booked += premium != 0.0 and benefit != 0.0
                assert item.premiums(t) == plus(as_shipped.premiums(t), premium)
                assert item.zulagen(t) == as_shipped.zulagen(t)
                out = item.premiums(t) + item.income_other(t)
                for kind in item.claim_kinds():
                    out = out - item.claims(t, kind)
                out = out - item.annuity_outgo(t) - item.expenses(t) - item.commissions(t)
                out = minus(out, benefit)
                # Behind the rider's benefit the payments of the point's agreed movements,
                # each column but premiums, which carries its own (docs/core.md, "The
                # account movements and the further exits").
                for column in item.payment_columns():
                    if column != "premiums":
                        out = out + item.payment_cf(t, column)
                assert item.net_cf(t) == out
            for k in range(item.proj_len_y()):
                assert item.av_total_pp(k) == as_shipped.av_total_pp(k)
                assert item.guar_pp(k) == as_shipped.guar_pp(k)
            if any(item.rider_agreed(r) for r in ("risk", "accident")):
                assert item.check_net_cf() and item.check_guar_roll_fwd()
        assert booked
    finally:
        model.close()


def test_riester_s_contribution_flows_in_the_waiver(product_models):
    shipped = product_models(RIESTER).Projection
    model = mx.read_model(ROOT / "products" / RIESTER / MODELS[RIESTER],
                          name="RiderFlowsRiesterWaiver")
    try:
        model.Projection.model_point.formula = changed_model_point(
            {1: {"prem_status": "waiver"}})
        item, as_shipped = model.Projection[1], shipped[1]
        flowing = 0
        for k in range(item.proj_len_y()):
            assert item.is_prem_waived(12 * k) and item.prem_flows(12 * k)
            assert item.eigenbeitrag_pp(k) == as_shipped.eigenbeitrag_pp(k)
            assert item.zulage_pp(k) == as_shipped.zulage_pp(k)
            assert item.guar_pp(k) == as_shipped.guar_pp(k)
            flowing += item.eigenbeitrag_pp(k) > 0.0
        assert flowing
        for t in months(item):
            assert item.premiums(t) == as_shipped.premiums(t)
            assert item.net_cf(t) == as_shipped.net_cf(t)
    finally:
        model.close()
