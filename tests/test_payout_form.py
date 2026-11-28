"""The payout phase of the core on a product that pays an annuity (``docs/core.md``, "The
payout phase").

The klassische RV publishes the core's streams ``claims_annuity_bonus`` and
``claims_guarantee``. The oracle runs a scratch copy of the core and RV (the copy of the
product folder follows the core's symlinks) whose hooks of the amounts carry fixed values and
whose points stand in the states of the payout, run against run, never against a stored
number:

- *a fixture per case:* the hooks ``payout_guar_pp`` and ``payout_sur_pp`` carry fixed
  amounts and the hooks of the counts ``pols_payout`` and ``pols_guar_runoff`` a fixed count
  in every month (RV counts its annuitants in a cell of its own, ``pols_annuity``) on three
  points: point 22 as shipped (quarterly in arrears, 1 % escalation, a
  *Zeitrente* of 240 months), point 20 set into the call phase at the valuation date (RV
  reads the phase, so its schema point takes the state from the point it descends from)
  and point 6 set into the run-off of the
  guarantee (``guarantee_runoff``, 24 months paid, 30 of the guarantee left). The copy runs,
  every check true; the frames of these three points alone differ from the copy with hooks of 0.0,
  in the two streams alone, also under the runner's ``--engine modelx``;
- *the streams follow the fixture exactly:* each written value is the amount times the
  months of the instalment, the escalation of the anniversaries passed and the count the
  hooks of the counts carry in a pay month, and 0 in every other month: the pay months, the
  escalation, the end of the *Zeitrente*, the end of the guarantee and the turn of the call phase into the
  annuity at *Rentenbeginn* are those of the columns;
- *without a fixture nothing:* a copy whose hooks carry 0.0 writes the file of the run as
  shipped but for the point set into the run-off, which RV, reading the phase of a month,
  no longer counts in its deferment; the copy with hooks differs from it in the streams
  alone.

The values of the fixtures are settings of this test; the copies change shipped points only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy)
from test_event_form import add_cells, column_of, projection_file
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
GUAR, SUR, COUNT = 100.0, 10.0, 2.0
# point -> (guaranteed, surplus) annuity a month the hooks give
AMOUNTS = {22: (GUAR, SUR), 20: (0.0, SUR), 6: (GUAR, 0.0)}
POINTS = {6: {"claim_status": "guarantee_runoff", "annuity_duration_m_init": "24",
              "guarantee_m_left_init": "30"},
          20: {"claim_status": "call_phase"}}
RUNOFF = (6,)
STREAMS = ("claims_annuity_bonus", "claims_guarantee")

HOOKS = '''

def payout_guar_pp():
    """The guaranteed annuity a month a test sets on some points.

    Override reason: the test sets the hook, tests/test_payout_form.py
    """
    return {guar}.get(point_id, 0.0)


def payout_sur_pp():
    """The annuity from surplus a month a test sets on some points.

    Override reason: the test sets the hook, tests/test_payout_form.py
    """
    return {sur}.get(point_id, 0.0)


def pols_payout(t):
    """The count in payment a test sets on some points, in every month.

    Override reason: the test sets the hook, tests/test_payout_form.py
    """
    return {count}.get(point_id, 0.0)


def pols_guar_runoff(t):
    """The count in the run-off of the guarantee a test sets on some points, in every month.

    Override reason: the test sets the hook, tests/test_payout_form.py
    """
    return {runoff}.get(point_id, 0.0)
'''


def hooks(amounts) -> str:
    return HOOKS.format(guar={p: g for p, (g, _s) in amounts.items()},
                        sur={p: s for p, (_g, s) in amounts.items()},
                        count={p: COUNT for p in amounts if p not in RUNOFF},
                        runoff={p: COUNT for p in amounts if p in RUNOFF})


# case -> (hook amounts, the runner's further arguments)
RUN_CASES = {
    "hooks": (AMOUNTS, []),
    "hooks-modelx": (AMOUNTS, ["--engine", "modelx"]),
    "zero": ({p: (0.0, 0.0) for p in AMOUNTS}, []),
}


def make_copy(base, case, amounts):
    folder = product_copy(base, RV, case)
    for point_id, columns in POINTS.items():
        edit_point(folder, point_id, **columns)
    add_cells(projection_file(folder, RV), hooks(amounts))
    return folder


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case, run
    in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=len(RUN_CASES)) as pool:
            for case, (amounts, args) in RUN_CASES.items():
                folder = make_copy(base, case, amounts)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "payout-form", run)


@pytest.fixture(scope="module")
def copy_model(tmp_path_factory):
    """The copy of the case ``hooks``, read as a modelx model."""
    folder = make_copy(tmp_path_factory.mktemp("payout-model"), "hooks", AMOUNTS)
    model = mx.read_model(folder / MODELS[RV], name="PayoutFormProbe")
    yield model
    model.close()


def test_a_copy_with_hooks_changes_its_points_in_the_streams_alone(runs, case_runs):
    """Against the copy whose hooks carry 0.0, which sets the same points into their states."""
    code, output, stderr, path = case_runs["hooks"]
    zero_code, zero_output, zero_stderr, zero_path = case_runs["zero"]
    assert zero_code == 0, zero_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == zero_output["model points"]
    shipped, copy = zero_path.read_bytes(), path.read_bytes()
    assert differing(frames(shipped), frames(copy)) == sorted(AMOUNTS)
    header = shipped.decode("ascii").split("\n", 1)[0].split(",")
    for point_id in AMOUNTS:
        for column in header[2:]:
            if column not in STREAMS:
                assert column_of(shipped, point_id, column) == column_of(copy, point_id,
                                                                         column), column


def test_the_exported_and_the_traced_model_write_one_file(case_runs):
    code, output, stderr, path = case_runs["hooks-modelx"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert path.read_bytes() == case_runs["hooks"][3].read_bytes()


def test_hooks_of_0_write_the_file_as_shipped_but_for_the_point_in_the_run_off(runs, case_runs):
    """RV reads the phase of a month, so the point set into ``guarantee_runoff`` is no longer
    in its deferment (no surrender, the expenses of the payout); the point set into the call
    phase is, and computes as shipped."""
    code, output, stderr, path = case_runs["zero"]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert differing(frames(runs[RV][3].read_bytes()), frames(path.read_bytes())) == [*RUNOFF]


def expected_stream(item, amount, start, end, cycle, arrears, rate, ref, last_m):
    """``{t: value}`` the stream of a point is to carry, from the columns, not the cells of
    the form: the amount times the months of the instalment and the escalation, times the
    count of the hook, in a pay month from ``start`` up to ``end`` and ``last_m``, else 0."""
    values = {}
    for t in range(item.t_start(), item.proj_len()):
        m = item.duration_mth(t)
        d = m - start
        pay = (d >= 0 and (end < 0 or m < end) and m < last_m
               and d % cycle == (cycle - 1 if arrears else 0))
        if pay and amount != 0.0:
            steps = max(0, d // 12 - ref // 12)
            values[t] = amount * 1.0 * (1.0 + rate) ** steps * cycle * COUNT
        else:
            values[t] = 0.0
    return values


def cases(projection):
    """point -> {stream: expected values}, each derived from the point's columns."""
    out = {}
    # Point 22: none, the hook of RV's deferment, ret_shift_m 0; quarterly in arrears,
    # 1 % at each anniversary of Rentenbeginn, a Zeitrente; no guarantee run-off.
    p = projection[22]
    start = p.payout_start_mth() + int(p.model_point()["ret_shift_m"])
    end = start + int(p.model_point()["annuity_term_m"])
    out[22] = {"claims_annuity_bonus": expected_stream(
        p, SUR, start, end, 3, True, float(p.model_point()["annuity_esc_rate"]), 0,
        10 ** 6),
        "claims_guarantee": {t: 0.0 for t in range(p.t_start(), p.proj_len())}}
    # Point 20: call_phase at the valuation date, monthly in advance, the annuity from the
    # hook of RV's deferment on.
    p = projection[20]
    out[20] = {"claims_annuity_bonus": expected_stream(
        p, SUR, p.payout_start_mth(), -1, 1, False, 0.0, 0, 10 ** 6),
        "claims_guarantee": {t: 0.0 for t in range(p.t_start(), p.proj_len())}}
    # Point 6: in the run-off of the guarantee, its start 24 months before the valuation
    # date, its guarantee ending 30 months after it; monthly in advance.
    p = projection[6]
    dur = int(p.model_point()["duration_m_init"])
    out[6] = {"claims_guarantee": expected_stream(
        p, GUAR, dur - 24, -1, 1, False, 0.0, 24, dur + 30),
        "claims_annuity_bonus": {t: 0.0 for t in range(p.t_start(), p.proj_len())}}
    return out


def test_the_streams_follow_the_fixture(case_runs, copy_model):
    written = case_runs["hooks"][3].read_bytes()
    for point_id, streams in cases(copy_model.Projection).items():
        for column, expected in streams.items():
            got = {t: float(v) for t, v in column_of(written, point_id, column).items()}
            assert got == expected, (point_id, column)
            assert any(v != 0.0 for v in expected.values()) == (
                column == "claims_guarantee" if point_id == 6 else
                column == "claims_annuity_bonus"), (point_id, column)


def test_the_phase_turns_from_the_call_phase_into_the_annuity(copy_model):
    item = copy_model.Projection[20]
    start = item.payout_start_mth()
    phases = {item.claim_status_mth(t) for t in range(item.t_start(), item.proj_len())
              if item.duration_mth(t) < start}
    assert phases == {"call_phase"}
    assert item.claim_status_mth(start - item.clock_offset_mth()) == "annuity"
    assert item.payout_sur_inst_pp(start - item.clock_offset_mth()) == SUR
    assert item.payout_sur_inst_pp(start - 1 - item.clock_offset_mth()) == 0.0
