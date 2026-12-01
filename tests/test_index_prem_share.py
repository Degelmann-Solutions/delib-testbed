"""The state of the months in the year grid of the Indexpolice (``docs/core.md``, "The status
and the phases", the share of a year's premium that flows, and "How a rule uses the form",
rule 4).

The Indexpolice charges the premium of a policy year whole at the start of it, in advance for
the *Indexjahr*, and reads the state of the months of the year through the core's
``prem_flow_share_y(k)``: its paid premium ``prem_pp(k)`` is the agreed premium of the year,
``prem_gross_pp(k)`` with its *Ratenzahlungszuschlag*, times the share, plus the back payment
``prem_back_paid_pp(k)``, 0.0 in the form; ``prem_due(t)`` is true in the first month of a
year whose share is above 0, and the *Beitragsgarantie* counts the paid premium on the
annual-mode basis, ``prem_gross_paid_pp(k)``. The oracle runs a scratch copy of the core and
the product (the copy of the product folder follows the core's symlinks) with shipped points
put into a deferral or a pause, beside a copy without the states, run against run, never
against a stored number:

- *the cell cases:* the premium of the first and the second projected year on the fixture
  point against the same point without the state: (1) monthly, ``deferred`` 3 months: nine
  twelfths, then equal; the same with ``paused`` 3 months; (2) monthly, 15 months: 0, then
  nine twelfths; (3) annual, 3 months: 0, then equal, as before the block; (4) quarterly,
  4 months: two of four instalments lost, then equal; the account, the administration charge,
  the guarantee and the shadow account take the paid premium;
- *without the fixture nothing:* on every shipped point the share is the state of the first
  month of each year, 1.0 or 0.0 as ``prem_flows(12 k)``, the paid premium the agreed one
  where it falls due, the premium counted by the guarantee the annual-mode one, and the back
  payment is 0.0;
- *the run cases:* the copy with the fixtures runs in both engines of the runner, every check
  true (those that recompute the account and the cash flows of a year and the lock-in among
  them), and only the fixture points' frames differ from the copy without the states.

The cases put each fixture on a shipped point of its frequency, new business with a premium
in its first two years: the monthly points 4 and 17 (17 descends from 4), the annual point 1,
the quarterly point 5, and point 2, annual, set monthly in both copies for the deferral of
15 months.
"""
from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, RUNNER, edit_point, once_per_session, parse_output,
                     product_copy)
from test_schema_second_run import differing, frames

INDEX = "indexpolice"

# Changes made in both copies: the point that carries the deferral of 15 months pays monthly.
BOTH = {2: {"prem_freq": "monthly"}}

# case -> (point, the state's columns, the share of the first and of the second projected year).
CASES = {
    "monthly-deferred-3": (4, {"prem_status": "deferred", "deferral_m_left": "3"},
                           (0.75, 1.0)),
    "monthly-paused-3": (17, {"prem_status": "paused", "pause_m_left": "3"}, (0.75, 1.0)),
    "monthly-deferred-15": (2, {"prem_status": "deferred", "deferral_m_left": "15"},
                            (0.0, 0.75)),
    "annual-deferred-3": (1, {"prem_status": "deferred", "deferral_m_left": "3"},
                          (0.0, 1.0)),
    "quarterly-deferred-4": (5, {"prem_status": "deferred", "deferral_m_left": "4"},
                             (0.5, 1.0)),
}


def make_copies(base):
    """The copy without the states (``plain``) and the copy with them (``fixture``)."""
    folders = {}
    for name in ("plain", "fixture"):
        folder = product_copy(base, INDEX, name)
        for point_id, changes in BOTH.items():
            edit_point(folder, point_id, **changes)
        if name == "fixture":
            for point_id, changes, _shares in CASES.values():
                edit_point(folder, point_id, **changes)
        folders[name] = folder
    return folders


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    folders = make_copies(tmp_path_factory.mktemp("index-share-cells"))
    read = {name: mx.read_model(folder / MODELS[INDEX], name=f"IndexShare_{name}")
            for name, folder in folders.items()}
    yield read
    for model in read.values():
        model.close()


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_premium_of_a_year_is_the_share_of_its_instalments_that_flow(models, case):
    point_id, _changes, shares = CASES[case]
    plain = models["plain"].Projection[point_id]
    fixture = models["fixture"].Projection[point_id]
    assert plain.t_start() == fixture.t_start() == 0
    for k, share in zip((0, 1), shares):
        assert plain.prem_pp(k) > 0.0
        assert plain.prem_flow_share_y(k) == 1.0
        assert fixture.prem_flow_share_y(k) == share, (case, k)
        assert fixture.prem_due(12 * k) == (share > 0.0), (case, k)
        assert fixture.prem_gross_pp(k) == plain.prem_gross_pp(k)
        assert fixture.prem_back_paid_pp(k) == 0.0
        assert fixture.prem_pp(k) == plain.prem_pp(k) * share, (case, k)
        assert fixture.prem_inst_pp(12 * k) == fixture.prem_pp(k)
        assert fixture.premiums(12 * k) == fixture.prem_pp(k) * fixture.pols_prem(12 * k)
        # The administration charge and the account take the paid premium.
        assert fixture.prem_charge_adm_pp(k) == (fixture.charge_admin_prem_rate()
                                                 * fixture.prem_pp(k))
        assert fixture.prem_to_av_pp(k) == pytest.approx(
            fixture.prem_pp(k) - fixture.prem_charge_acq_pp(k)
            - fixture.prem_charge_adm_pp(k), abs=1e-9)
        assert fixture.av_min_pp_at(k, "AFT_PREM") == pytest.approx(
            fixture.av_min_pp(k) + fixture.prem_pp(k) - fixture.prem_charge_acq_min_pp(k)
            - fixture.prem_charge_adm_pp(k), abs=1e-9)
        # The acquisition charge is struck on the Beitragssumme: whole in a year with a share.
        assert fixture.prem_charge_acq_pp(k) == (plain.prem_charge_acq_pp(k) if share > 0.0
                                                 else 0.0), (case, k)
        # The guarantee counts the paid premium on the annual-mode basis.
        assert fixture.prem_gross_paid_pp(k) == plain.prem_gross_pp(k) * share, (case, k)
        assert fixture.prem_gross_cum_pp(k + 1) == (fixture.prem_gross_cum_pp(k)
                                                    + fixture.prem_gross_paid_pp(k))
    # The Beitragssumme stays without the state.
    assert fixture.beitragssumme() == plain.beitragssumme()
    for check in ("check_av_roll_fwd", "check_pols_roll_fwd", "check_surplus_alloc",
                  "check_lock_in", "check_index_credit", "check_net_cf"):
        assert fixture.cells[check](), (case, check)


def test_without_the_fixture_the_share_is_the_state_of_the_first_month(product_models):
    model = product_models(INDEX)
    for point_id in model.Data.model_point_table_dict():
        p = model.Projection[point_id]
        for k in range(p.k_start(), p.acc_len_y()):
            flows = p.prem_flows(12 * k)
            assert p.prem_flow_share_y(k) == (1.0 if flows else 0.0), (point_id, k)
            assert p.prem_back_paid_pp(k) == 0.0
            due = p.prem_due(12 * k)
            assert not due or flows, (point_id, k)
            agreed = p.prem_gross_pp(k) * p.prem_freq_load()
            assert p.prem_pp(k) == (agreed if due else 0.0), (point_id, k)
            assert p.prem_gross_paid_pp(k) == (p.prem_gross_pp(k) if due else 0.0)


@pytest.fixture(scope="module")
def share_runs(tmp_path_factory):
    """``{(copy, engine): (exit status, output, stderr, written file or None)}``."""
    def run(base):
        folders = make_copies(base)
        jobs = {("plain", "export"): (folders["plain"], ["--write", "--out",
                                                         str(base / "plain-out")]),
                ("fixture", "export"): (folders["fixture"], ["--write", "--out",
                                                             str(base / "fixture-out")]),
                ("fixture", "modelx"): (folders["fixture"], ["--engine", "modelx"])}

        def one(folder, args):
            return subprocess.run([sys.executable, str(RUNNER), str(folder), *args], cwd=ROOT,
                                  capture_output=True, text=True, timeout=3600)

        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            started = {key: pool.submit(one, *job) for key, job in jobs.items()}
            results = {}
            for (name, engine), future in started.items():
                done = future.result()
                path = base / f"{name}-out" / "result_cf.csv" if engine == "export" else None
                results[name, engine] = (done.returncode, parse_output(done.stdout),
                                         done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "index-share-runs", run)


@pytest.mark.parametrize("key", [("plain", "export"), ("fixture", "export"),
                                 ("fixture", "modelx")])
def test_the_copies_run_with_every_check_true(share_runs, key):
    code, output, stderr, _path = share_runs[key]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"


def test_only_the_fixture_points_differ(share_runs):
    plain = share_runs["plain", "export"][3]
    fixture = share_runs["fixture", "export"][3]
    assert differing(frames(plain.read_bytes()), frames(fixture.read_bytes())) == sorted(
        point_id for point_id, _changes, _shares in CASES.values())
