"""The state of the months in the year grid of the Riester-Rente (``docs/core.md``, "The status
and the phases", the share of a year's premium that flows, and "How a rule uses the form",
rule 4).

Riester credits the contribution of a year at the start of it and reads the state of the months
of the year through the core's ``prem_flow_share_y(k)``: its paid own contribution
``eigenbeitrag_pp(k)`` is the agreed one ``eigenbeitrag_sched_pp(k)`` times the share, plus the
back payment ``prem_back_paid_pp(k)``, 0.0 in the form, and its paid unsubsidised contribution
``contrib_extra_paid_pp(k)`` is ``contrib_extra_pp()`` times the share. The oracle runs a
scratch copy of the core and the product (the copy of the product folder follows the core's
symlinks) with shipped points put into a deferral or a pause, beside a copy without the
states, run against run, never against a stored number:

- *the cell cases:* the contribution of the first and the second projected year on the fixture
  point against the same point without the state: (1) monthly, ``deferred`` 3 months: nine
  twelfths, then equal; the same with ``paused`` 3 months; (2) monthly, 15 months: 0, then
  nine twelfths; (3) annual, 3 months: 0, then equal, as before the block; (4) quarterly,
  4 months: two of four instalments lost, then equal;
- *the Zulage:* in the cases of (1) the Zulage granted for the first year is smaller than
  without the state, the § 86 Kürzung of the paid contribution, and that of the second year
  equal;
- *without the fixture nothing:* on every shipped point the share is the state of the first
  month of each year, 1.0 or 0.0 as ``prem_flows(12 k)``, the paid contribution the agreed
  one where it flows, and the back payment is 0.0;
- *the run cases:* the copy with the fixtures runs in both engines of the runner, every check
  true (those that recompute the contribution, the account, the charges and the guarantee of
  a year among them), and only the fixture points' frames differ from the copy without the
  states.

The cases put each fixture on a shipped point of its frequency whose valuation date is an
anniversary with a contribution in its first two years: the monthly points 3, 16 (16 descends
from 3) and 6, the annual point 8, which pays an unsubsidised contribution beside its own, and
the quarterly point 4.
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

RIESTER = "riester_rente"

# case -> (point, the state's columns, the share of the first and of the second projected year).
CASES = {
    "monthly-deferred-3": (3, {"prem_status": "deferred", "deferral_m_left": "3"},
                           (0.75, 1.0)),
    "monthly-paused-3": (16, {"prem_status": "paused", "pause_m_left": "3"}, (0.75, 1.0)),
    "monthly-deferred-15": (6, {"prem_status": "deferred", "deferral_m_left": "15"},
                            (0.0, 0.75)),
    "annual-deferred-3": (8, {"prem_status": "deferred", "deferral_m_left": "3"},
                          (0.0, 1.0)),
    "quarterly-deferred-4": (4, {"prem_status": "deferred", "deferral_m_left": "4"},
                             (0.5, 1.0)),
}
# The cases of (1), whose Zulage of the first year the Kürzung cuts.
ZULAGE_CASES = ("monthly-deferred-3", "monthly-paused-3")


def make_copies(base):
    """The copy without the states (``plain``) and the copy with them (``fixture``)."""
    folders = {}
    for name in ("plain", "fixture"):
        folder = product_copy(base, RIESTER, name)
        if name == "fixture":
            for point_id, changes, _shares in CASES.values():
                edit_point(folder, point_id, **changes)
        folders[name] = folder
    return folders


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    folders = make_copies(tmp_path_factory.mktemp("riester-share-cells"))
    read = {name: mx.read_model(folder / MODELS[RIESTER], name=f"RiesterShare_{name}")
            for name, folder in folders.items()}
    yield read
    for model in read.values():
        model.close()


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_contribution_of_a_year_is_the_share_of_its_instalments_that_flow(models, case):
    point_id, _changes, shares = CASES[case]
    plain = models["plain"].Projection[point_id]
    fixture = models["fixture"].Projection[point_id]
    assert plain.t_start() == fixture.t_start() == 0
    for k, share in zip((0, 1), shares):
        assert plain.eigenbeitrag_pp(k) > 0.0
        assert plain.prem_flow_share_y(k) == 1.0
        assert fixture.prem_flow_share_y(k) == share, (case, k)
        assert fixture.eigenbeitrag_sched_pp(k) == plain.eigenbeitrag_sched_pp(k)
        assert fixture.eigenbeitrag_pp(k) == plain.eigenbeitrag_pp(k) * share, (case, k)
        assert (fixture.contrib_extra_paid_pp(k)
                == plain.contrib_extra_paid_pp(k) * share), (case, k)
        assert fixture.prem_back_paid_pp(k) == 0.0
        assert fixture.prem_inst_pp(12 * k) == (fixture.eigenbeitrag_paid_pp(k)
                                                + fixture.contrib_extra_paid_pp(k))
        # The guarantee counts the paid contributions of the year.
        assert fixture.guar_pp(k + 1) - fixture.guar_pp(k) == pytest.approx(
            fixture.eigenbeitrag_pp(k) + fixture.zulage_pp(k)
            + fixture.contrib_extra_paid_pp(k) - fixture.guar_carve_out_pp(k), abs=1e-9)
    # The agreed minimum and the Beitragssumme stay without the state.
    assert fixture.mindesteigenbeitrag_pp(0) == plain.mindesteigenbeitrag_pp(0)
    assert fixture.beitragssumme() == plain.beitragssumme()
    for check in ("check_av_roll_fwd", "check_guar_roll_fwd", "check_net_cf",
                  "check_zulage_lag"):
        assert fixture.cells[check](), (case, check)


@pytest.mark.parametrize("case", ZULAGE_CASES)
def test_the_zulage_follows_the_paid_contribution(models, case):
    point_id, _changes, _shares = CASES[case]
    plain = models["plain"].Projection[point_id]
    fixture = models["fixture"].Projection[point_id]
    assert fixture.zulage_granted_pp(0) < plain.zulage_granted_pp(0)
    assert fixture.zulage_granted_pp(1) == plain.zulage_granted_pp(1)


def test_without_the_fixture_the_share_is_the_state_of_the_first_month(product_models):
    model = product_models(RIESTER)
    for point_id in model.Data.model_point_table_dict():
        p = model.Projection[point_id]
        for k in range(p.proj_len_y()):
            flows = p.prem_flows(12 * k)
            assert p.prem_flow_share_y(k) == (1.0 if flows else 0.0), (point_id, k)
            assert p.prem_back_paid_pp(k) == 0.0
            assert p.eigenbeitrag_pp(k) == (p.eigenbeitrag_sched_pp(k) if flows else 0.0)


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

    return once_per_session(tmp_path_factory, "riester-share-runs", run)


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
