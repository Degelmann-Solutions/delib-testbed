"""The opening states and the durations of BU (``docs/core.md``, "The status and the phases";
``products/berufsunfaehigkeit/technical-notes.md``, "The opening states and the durations").

BU seeds a point into the ledger of its state at the valuation date: ``none`` into the
*aktiv* ledger, ``claim`` and ``claim_limited`` into the disabled ledger at the duration of the
claim, ``runoff`` into the § 174 run-off at the slot after the months already paid; a limited
acknowledgement runs ``claim_ack_m_left`` months without reactivation, and a ``claim`` whose
*Karenzzeit* still runs ``karenz_m_left_init`` months is paid after them. Three durations
bound the benefit and the cover: a cohort is paid at most ``benefit_term_max_m`` months, and
the cover and the benefit end at the start of the calendar month ``cover_end_month`` and
``benefit_end_month`` on or after the anniversary of their ages. The oracle runs a
scratch copy of the core and BU (the copy of the product folder follows the core's
symlinks) with one shipped point changed, run against run, never against a stored number:

- *a fixture per state:* a copy with point 7, the point in claim, stated ``runoff`` with one
  month of the run-off paid, or ``claim_limited`` with three months of the acknowledgement
  left, or ``claim`` with two months of its *Karenzzeit* left, or with a longest benefit term
  of 24 months; point 1 with the cover and point 9 with the benefit ending in calendar month
  6; each copy runs, every check true, the frame of the changed point is another one and
  the frame of every other point the one it has as shipped (*without the fixture nothing*),
  also under the runner's ``--engine modelx``;
- *read as a model:* the counts and the payments of the changed point follow the fixture:
  the run-off pays the *BU-Rente* of the claim seeded on the point as shipped in its two
  remaining months and returns the survivors to the *aktiv* ledger with the
  *Wiedereingliederungshilfe*; the limited claim loses its deaths alone in its three months
  and reactivates from the fourth on the product's rates; the claim in its *Karenzzeit*
  keeps the counts of the point as shipped, is paid nothing of its cohort and pays premium
  in its two months, and from the third is paid as shipped and waived; the claim of a
  longest term keeps the counts as shipped and its payments to the 24th month of the claim,
  and from then on its seeded cohort is paid nothing and carries no value; the cover of point
  1 runs five months past its *Endalter*, premiums flowing and no benefit after the
  anniversary of the *Leistungsendalter*; the benefit of point 9 runs five months past its
  anniversary with the counts as shipped; every check is true;
- *the refused states:* ``au_claim`` on a point without an AU benefit raises, and so does a
  run-off whose months are all paid; ``claim_pending`` and ``au_claim`` are states of their
  own (``tests/test_bu_pending.py``, ``tests/test_bu_au.py``).

The values of the fixtures are settings of this test; the copies change shipped points only.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import modelx as mx
import pytest

from helpers import (MODELS, ROOT, TOOLS_DIR, edit_point, load_tool, once_per_session,
                     parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

BU = "berufsunfaehigkeit"
CLAIM_POINT = 7

# case -> ({point: changed columns}, the runner's further arguments)
FIXTURES = {
    "runoff": {CLAIM_POINT: {"claim_status": "runoff", "runoff_m_init": "1"}},
    "limited": {CLAIM_POINT: {"claim_status": "claim_limited", "claim_ack_m_left": "3"}},
    "karenz": {CLAIM_POINT: {"karenz_m_left_init": "2"}},
    "max-term": {CLAIM_POINT: {"benefit_term_max_m": "24"}},
    "cover-end": {1: {"cover_end_month": "6"}},
    "benefit-end": {9: {"benefit_end_month": "6"}},
}
RUN_CASES = {
    **{case: (changes, []) for case, changes in FIXTURES.items()},
    "runoff-modelx": (FIXTURES["runoff"], ["--engine", "modelx"]),
    "limited-modelx": (FIXTURES["limited"], ["--engine", "modelx"]),
    "karenz-modelx": (FIXTURES["karenz"], ["--engine", "modelx"]),
    "durations-modelx": ({**FIXTURES["max-term"], **FIXTURES["cover-end"],
                          **FIXTURES["benefit-end"]}, ["--engine", "modelx"]),
}


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case,
    run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for case, (changes, args) in RUN_CASES.items():
                folder = product_copy(base, BU, case)
                for point_id, columns in changes.items():
                    edit_point(folder, point_id, **columns)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "bu-states", run)


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_with_a_fixture_changes_its_point_alone(runs, case_runs, case):
    changes, _args = RUN_CASES[case]
    code, output, stderr, path = case_runs[case]
    shipped_code, shipped_output, shipped_stderr, shipped_path = runs[BU]
    assert shipped_code == 0, shipped_stderr
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == shipped_output["model points"]
    assert differing(frames(shipped_path.read_bytes()), frames(path.read_bytes())) == sorted(
        changes)


# --------------------------------------------------------------------------- read as a model

def close(a, b, scale=1.0):
    return abs(a - b) <= 1e-12 * max(1.0, abs(scale))


def check_cells(item):
    return [name for name in item.cells
            if name.startswith("check_") and not item.cells[name].parameters]


@pytest.fixture
def copy_of(tmp_path):
    """``copy_of(changes)``: the model of a scratch copy of BU with the changed columns of
    ``{point: columns}``; closed after the test."""
    opened = []

    def read(changes):
        folder = product_copy(tmp_path, BU, f"copy{len(opened)}")
        for point_id, columns in changes.items():
            edit_point(folder, point_id, **columns)
        model = mx.read_model(folder / MODELS[BU], name=f"BuStates{len(opened)}")
        opened.append(model)
        return model.Projection

    yield read
    for model in opened:
        model.close()


def test_a_runoff_pays_its_remaining_months_and_returns_to_the_active_ledger(product_models,
                                                                            copy_of):
    shipped = product_models(BU).Projection[CLAIM_POINT]
    item = copy_of(FIXTURES["runoff"])[CLAIM_POINT]
    n = item.data.param("runoff_months")
    assert item.seed_runoff_slot() == 2 and n == 3 and item.seed_claim_dur() == 0
    init = item.pols_if_init()
    assert item.pols_actv(0) == 0.0 and item.pols_dis(0) == 0.0
    assert item.pols_runoff_slot(0, 2) == init == item.pols_runoff(0) == item.pols_if(0)
    seeded = shipped.dis_cohorts(0)[1][shipped.seed_claim_dur() - 1]
    assert item.runoff_val(0, 2) == seeded
    assert item.claims(0, "BU_RENTE") == seeded
    assert item.claims(0, "REINTEGRATION") == 0.0
    assert item.pols_dis(1) == 0.0 and item.pols_actv(1) == 0.0
    assert item.runoff_val(1, 3) == seeded * (1.0 - item.mort_rate_mth(0))
    assert item.claims(1, "BU_RENTE") == item.runoff_val(1, 3)
    back = item.pols_runoff_slot(1, 3) * (1.0 - item.mort_rate_mth(1))
    assert item.pols_reactivation(1) == back
    assert item.claims(1, "REINTEGRATION") == (item.wiedereingliederung_m() * item.runoff_val(1, 3)
                                                * (1.0 - item.mort_rate_mth(1)))
    assert item.pols_actv(2) == back and item.pols_runoff(2) == 0.0
    assert item.claims(2, "BU_RENTE") == 0.0
    assert item.waiver_from_claim() and item.premiums(0) == 0.0
    assert item.premiums(2) == item.prem_inst_pp(2) * item.pols_actv(2) > 0.0
    for check in check_cells(item):
        assert item.cells[check](), check


def test_a_limited_claim_does_not_reactivate_before_its_end(product_models, copy_of):
    shipped = product_models(BU).Projection[CLAIM_POINT]
    item = copy_of(FIXTURES["limited"])[CLAIM_POINT]
    ack = item.seed_ack_m_left()
    assert ack == 3 and item.seed_claim_dur() == shipped.seed_claim_dur()
    z0 = item.seed_claim_dur()
    assert item.dis_cohorts(0)[0].tolist() == shipped.dis_cohorts(0)[0].tolist()
    assert item.dis_cohorts(0)[1].tolist() == shipped.dis_cohorts(0)[1].tolist()
    assert shipped.pols_recovery(0) > 0.0
    for t in range(ack):
        assert item.pols_recovery(t) == 0.0, t
        assert item.pols_inception(t) == 0.0, t
        assert close(item.pols_dis_dur(t + 1, z0 + t + 1),
                     item.pols_dis_dur(t, z0 + t) * (1.0 - item.mort_rate_dis_mth(t, z0 + t))), t
        assert close(item.pols_dis(t + 1), item.pols_dis(t) - item.pols_death_dis(t)), t
        assert item.claims(t, "BU_RENTE") == item.dis_cohorts(t)[1][z0 - 1 + t], t
    z = z0 + ack
    expected = (item.pols_dis_dur(ack, z) * (1.0 - item.mort_rate_dis_mth(ack, z))
                * item.recov_rate_mth(z))
    assert item.pols_recovery(ack) > 0.0 and close(item.pols_recovery(ack), expected)
    for check in check_cells(item):
        assert item.cells[check](), check


@pytest.mark.parametrize("columns", [{"claim_status": "au_claim"},
                                     {"claim_status": "runoff", "runoff_m_init": "3"}],
                         ids=["au_claim", "runoff-all-paid"])
def test_a_state_the_product_does_not_compute_is_refused(copy_of, columns):
    item = copy_of({CLAIM_POINT: columns})[CLAIM_POINT]
    with pytest.raises(Exception, match="invalid"):
        if columns["claim_status"] == "runoff":
            item.runoff_cohorts(0)
        else:
            item.au_seed_slot()


def test_a_claim_in_its_karenzzeit_is_paid_after_the_months_left(product_models, copy_of):
    shipped = product_models(BU).Projection[CLAIM_POINT]
    item = copy_of(FIXTURES["karenz"])[CLAIM_POINT]
    left = item.seed_karenz_m_left()
    assert left == 2 and item.karenz_m() == 0 == shipped.seed_karenz_m_left()
    z0 = item.seed_claim_dur()
    for t in range(0, 24):
        for cell in ("pols_if", "pols_actv", "pols_dis", "pols_runoff", "pols_recovery"):
            assert item.cells[cell](t) == shipped.cells[cell](t), (cell, t)
        seeded = item.dis_cohorts(t)[0][z0 - 1 + t]
        if t < left:
            assert not item.dis_in_payment(t)[z0 - 1 + t]
            assert item.claims(t, "BU_RENTE") == sum(item.runoff_cohorts(t)[1]), t
            assert item.pols_prem(t) == item.pols_actv(t) + seeded, t
        else:
            assert item.claims(t, "BU_RENTE") == shipped.claims(t, "BU_RENTE"), t
            assert item.claim_expenses(t) == shipped.claim_expenses(t), t
            assert item.pols_prem(t) == shipped.pols_prem(t), t
    assert shipped.claims(0, "BU_RENTE") > 0.0 == item.claims(0, "BU_RENTE")
    assert item.premiums(0) == item.prem_inst_pp(0) * item.pols_if(0) > 0.0
    for check in check_cells(item):
        assert item.cells[check](), check


def test_a_cohort_is_paid_its_longest_benefit_term_and_no_more(product_models, copy_of):
    shipped = product_models(BU).Projection[CLAIM_POINT]
    item = copy_of(FIXTURES["max-term"])[CLAIM_POINT]
    assert item.benefit_term_max_m() == 24 and item.karenz_m() == 0
    z0 = item.seed_claim_dur()
    last = 24 - z0                                   # the seeded cohort's last paid month
    for t in range(0, 48):
        for cell in ("pols_if", "pols_actv", "pols_dis", "pols_runoff", "pols_recovery"):
            assert item.cells[cell](t) == shipped.cells[cell](t), (cell, t)
        val = item.dis_cohorts(t)[1]
        assert val[:24].tolist() == shipped.dis_cohorts(t)[1][:24].tolist(), t
        assert not val[24:].any(), t
        if t <= last:
            assert item.claims(t, "BU_RENTE") == shipped.claims(t, "BU_RENTE"), t
        else:
            paid = (sum(shipped.dis_cohorts(t)[1][:24].tolist())
                    + sum(item.runoff_cohorts(t)[1]))
            assert close(item.claims(t, "BU_RENTE"), paid, paid), t
    assert item.claims(last + 1, "BU_RENTE") < shipped.claims(last + 1, "BU_RENTE")
    assert item.prem_gross_level_pp() < shipped.prem_gross_level_pp()
    for check in check_cells(item):
        assert item.cells[check](), check


def test_the_cover_ends_in_its_calendar_month(product_models, copy_of):
    shipped = product_models(BU).Projection[1]
    item = copy_of(FIXTURES["cover-end"])[1]
    assert item.issue_month() == 1 and item.duration_m_init() == 0
    end = shipped.proj_len()
    assert item.horizon_rest_mth() == 5 and item.proj_len() == end + 5
    assert item.first_len() == shipped.first_len() + 5
    assert item.calendar_month(item.proj_len()) == 6
    for t in range(end - 12, end + 1):
        assert item.pols_if(t) == shipped.pols_if(t), t
    assert item.claims(end - 1, "BU_RENTE") > 0.0
    for t in range(end, end + 5):
        assert item.premiums(t) > 0.0 and item.claims(t, "BU_RENTE") == 0.0, t
    for check in check_cells(item):
        assert item.cells[check](), check


def test_the_benefit_ends_in_its_calendar_month(product_models, copy_of):
    shipped = product_models(BU).Projection[9]
    item = copy_of(FIXTURES["benefit-end"])[9]
    end = 12 * (item.benefit_end_age() - item.issue_age())
    assert item.benefit_end_mth() == end + 5 and shipped.benefit_end_mth() == end
    assert item.proj_len() == shipped.proj_len() > end + 5
    for t in range(end - 12, end + 12):
        assert item.pols_if(t) == shipped.pols_if(t) and item.pols_dis(t) == shipped.pols_dis(t)
        if t >= end:
            assert shipped.claims(t, "BU_RENTE") == 0.0, t
        if t < end:
            assert item.claims(t, "BU_RENTE") == shipped.claims(t, "BU_RENTE"), t
        elif t < end + 5:
            assert item.claims(t, "BU_RENTE") > 0.0, t
        else:
            assert item.claims(t, "BU_RENTE") == 0.0, t
    assert item.prem_gross_level_pp() > shipped.prem_gross_level_pp()
    for check in check_cells(item):
        assert item.cells[check](), check
