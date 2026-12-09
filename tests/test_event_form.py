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
  ``Projection`` (a change of the premium from an event month on, behind the changes the
  product's own hook agrees, which every other point keeps) or a shipped point changed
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

import modelx as mx
import pytest

from helpers import (MODELS, PRODUCTS_DIR, ROOT, TOOLS_DIR, edit_point, load_tool,
                     once_per_session, parse_output, product_copy)
from test_schema_second_run import differing, frames

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

RV = "klassische_rentenversicherung"
BASIS = "basisrente"
FRV = "fondsgebundene_rentenversicherung"
RLV = "risikolebensversicherung"
INDEX = "indexpolice"

# The hook a case puts into the product's Projection: on the point ``point``, the premium of a
# year is ``factor`` times the premium of today from the policy month ``month`` on, behind the
# changes the product's own hook agrees; ``None``, no change beyond those. The product's own
# hook (the premium adjustment of ``prem_adj_m`` on the points that agree one) stays under the
# name ``SHIPPED_HOOK``, so every other point keeps the changes it agrees as shipped.
SHIPPED_HOOK = "prem_gross_level_pp_changes_shipped"
HOOK = '''

def prem_gross_level_pp_changes():
    """The agreed change of the premium a test sets on one point.

    Override reason: the test agrees a change of the premium, tests/test_event_form.py
    """
    shipped = {shipped}
    if point_id != {point}:
        return shipped
    return shipped + {changes}
'''


def hook(point: int, month: int | None, factor: float = 1.5) -> str:
    """The text of the hook; ``{shipped}`` stays for :func:`put_hook` to fill."""
    changes = "()" if month is None else f"(({month}, {factor!r} * prem_gross_level_pp()),)"
    return HOOK.replace("{point}", str(point)).replace("{changes}", changes)


def put_hook(path, text: str) -> None:
    """Put the hook ``text`` into the space file ``path`` of a scratch copy: the product's own
    hook, where the file defines one, renamed to ``SHIPPED_HOOK`` and read by the test's."""
    source = path.read_text()
    own = "\ndef prem_gross_level_pp_changes():"
    shipped = "()"
    if own in source:
        assert source.count(own) == 1
        path.write_text(source.replace(own, f"\ndef {SHIPPED_HOOK}():"))
        shipped = f"{SHIPPED_HOOK}()"
    add_cells(path, text.replace("{shipped}", shipped))


# case -> (product, point, changed columns, hook or None, the column of the quantity, the
# month t of the event, or None for a case whose file is the shipped one).
RUN_CASES = {
    # RV's point 1, annual, new business: the premium 1.5 times from policy month 61, the
    # anniversary opening policy year 6, t = 60.
    "rv-premium-change": (RV, 1, {}, hook(1, 61), "premiums", 60),
    "rv-no-change": (RV, 1, {}, hook(1, None), "premiums", None),
    # Basis' point 1, annual, new business: the premium 1.5 times from policy month 61, the
    # start of projection year 5, t = 60; its Beitragssumme takes the change.
    "basis-premium-change": (BASIS, 1, {}, hook(1, 61), "premiums", 60),
    # FRV's point 1, monthly, new business: the premium of a year 1.5 times from policy
    # month 61, its instalment 1.5 times from t = 60.
    "frv-premium-change": (FRV, 1, {}, hook(1, 61), "premiums", 60),
    # FRV's point 1: a Zuzahlung in policy month 1 of new business falls at t = 0, the first
    # month of the frame, an event month like any other.
    "frv-topup-month-1": (FRV, 1, {"topup_m": "1", "topup_amount": "1000.0"}, None, "premiums",
                          0),
    # RLV's point 1, annual, new business: the premium 1.5 times from policy month 61, the
    # start of policy year 6, t = 60, where the annual tariff reads it.
    "rlv-premium-change": (RLV, 1, {}, hook(1, 61), "premiums", 60),
    # RV's point 14, annual, 120 months in force: a Beitragsfreistellung from policy month
    # 61, before the valuation date, with and without a paid-up annuity the point states.
    # The premium stops in the first projected month, t = 120.
    "rv-paid-up-before": (RV, 14, {"pup_m": "61"}, None, "premiums", 120),
    "rv-paid-up-before-stated": (RV, 14, {"pup_m": "61", "paid_up_annuity_pp_init": "480.0"},
                                 None, "premiums", 120),
    # The Indexpolice's point 1, annual, new business: a Beitragsfreistellung from policy
    # month 61, the anniversary opening policy year 6, t = 60, and one from policy month 67,
    # inside policy year 6, whose premium was paid at t = 60; from the month on no premium
    # flows.
    "index-paid-up": (INDEX, 1, {"pup_m": "61"}, None, "premiums", 60),
    "index-paid-up-inside-year": (INDEX, 1, {"pup_m": "67"}, None, "premiums", 72),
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
                    put_hook(projection_file(folder, product), text)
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


@pytest.mark.parametrize("case", ["index-paid-up", "index-paid-up-inside-year"])
def test_the_index_pays_no_premium_from_the_month_of_the_election_on(runs, case_runs, case):
    product, point_id, changes, _text, column, _t = RUN_CASES[case]
    paid_up = int(changes["pup_m"]) - 1
    shipped = column_of(runs[product][3].read_bytes(), point_id, column)
    copy = column_of(case_runs[case][3].read_bytes(), point_id, column)
    assert [m for m in sorted(shipped) if m < paid_up and shipped[m] != copy[m]] == []
    assert [m for m in sorted(copy) if m >= paid_up and float(copy[m]) != 0.0] == []
    assert any(float(shipped[m]) != 0.0 for m in shipped if m >= paid_up)


# --------------------------------------------------------------------------- the cells of the state

# case -> (product, point, changed columns, the paid-up annuity a month the copy gives:
# ``"stated"``, the column over 12; ``"account"``, the account of the valuation date bought at
# the guaranteed Rentenfaktor).
STATE_CASES = {
    "rv-paid-up-before": (RV, 14, {"pup_m": "61"}, "account"),
    "rv-paid-up-before-stated": (RV, 14, {"pup_m": "61", "paid_up_annuity_pp_init": "480.0"},
                                 "stated"),
    "rv-paid-up-status": (RV, 6, {"prem_status": "paid_up"}, "account"),
    # A Beitragsfreistellung in the first projected month, policy month 121 of a point 120
    # months in force, is the same state.
    "rv-paid-up-first-month": (RV, 14, {"pup_m": "121"}, "account"),
}

# The cells of RV's accounts and premiums by policy year, none of which a state of the
# valuation date computes for a year before it.
ACCOUNT_CELLS = ("av_pp", "av_pp_at", "av_sur_pp", "av_sur_pp_at", "spread_diff_pp",
                 "spread_diff_pp_at", "prem_pp", "charge_acq_pp", "charge_due_pp",
                 "int_credited_pp", "bonus_credited_pp")


@pytest.fixture(scope="module")
def state_models(tmp_path_factory):
    """``{case: model}``: one scratch copy per state case with its point changed, read as a
    modelx model."""
    base = tmp_path_factory.mktemp("event-cells")
    models = {}
    for n, (case, (product, point_id, changes, _what)) in enumerate(sorted(STATE_CASES.items())):
        folder = product_copy(base, product, case)
        edit_point(folder, point_id, **changes)
        models[case] = mx.read_model(folder / MODELS[product], name=f"EventProbe{n}")
    yield models
    for model in models.values():
        model.close()


def computed_years(cells) -> list[int]:
    """The first arguments, the policy years, a cell holds a computed value for."""
    frame = cells.to_frame()
    if frame.empty:
        return []
    return [key[0] if isinstance(key, tuple) else key for key in frame.index]


@pytest.mark.parametrize("case", sorted(STATE_CASES))
def test_a_paid_up_state_at_the_valuation_date_reads_no_account_before_it(state_models, case):
    _product, point_id, _changes, what = STATE_CASES[case]
    item = state_models[case].Projection[point_id]
    item.result_cf()
    assert item.pup_at_valuation() and not item.pup_converts() and not item.pup_cashout()
    assert all(item.prem_inst_pp(t) == 0.0 for t in range(item.t_start(), item.proj_len()))
    assert item.pup_value_pp() == item.av_pp_init() > 0.0
    if what == "stated":
        expected = item.paid_up_annuity_pp_init() / 12.0
    else:
        expected = item.av_pp_init() / item.param("rf_unit") * item.rf_guar_pp()
    assert item.pup_annuity_mth_pp() == expected > 0.0
    for name in ACCOUNT_CELLS:
        before = [k for k in computed_years(item.cells[name]) if k < item.k_start()]
        assert before == [], (case, name, before)


def test_without_a_state_the_point_pays_and_has_no_paid_up_annuity(product_models):
    item = product_models(RV).Projection[14]
    assert not item.pup_at_valuation() and item.pup_annuity_mth_pp() == 0.0
    assert item.prem_inst_pp(item.t_start()) > 0.0


def test_basis_strikes_its_beitragssumme_on_the_premium_of_each_policy_year(product_models):
    """On the shipped points the Beitragssumme sums the premium of the month at the start of
    each policy year, the column where no change is agreed."""
    for point_id in (1, 6, 8):
        item = product_models(BASIS).Projection[point_id]
        starts = [12 * u - item.clock_offset_mth() for u in range(item.ret_age() - item.issue_age())]
        assert {item.prem_gross_level_pp_mth(t) for t in starts} == {item.prem_gross_level_pp()}
        assert item.prem_pp(0) in (0.0, item.prem_gross_pp(0) * item.prem_freq_load_mth(0))


def test_frv_s_instalment_of_the_month_is_the_stated_one_without_a_change(product_models):
    """On the shipped points FRV's instalment of the month is the instalment the point states,
    and its premium of a year the instalment times the instalments, the single premium
    itself."""
    projection = product_models(FRV).Projection
    for point_id in (1, 2, 3, 6, 9):
        item = projection[point_id]
        level = item.prem_charged_inst_level_pp()
        assert item.prem_gross_level_pp() == (
            level if item.prem_form() == "single" else level * item.instalments())
        assert {item.prem_charged_inst_level_pp_mth(t)
                for t in range(item.t_start(), item.proj_len())} == {level}


# --------------------------------------------------------------------------- RLV's sum and frequency

def _sum_assured_changes():
    return ((61, 2.0 * sum_assured()),)                                     # noqa: F821


def _prem_freq_changes():
    return ((61, "monthly"),)


@pytest.fixture(scope="module")
def rlv_changed(tmp_path_factory):
    """RLV read as a model of its own whose hooks agree a doubled sum and a monthly frequency
    from policy month 61, and RLV as shipped."""
    shipped = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="EventRlvShipped")
    changed = mx.read_model(PRODUCTS_DIR / RLV / MODELS[RLV], name="EventRlvChanged")
    changed.Projection.sum_assured_changes.formula = _sum_assured_changes
    changed.Projection.prem_freq_changes.formula = _prem_freq_changes
    yield shipped, changed
    changed.close()
    shipped.close()


def test_rlv_s_sum_and_frequency_change_from_their_month(rlv_changed):
    shipped, changed = (model.Projection[1] for model in rlv_changed)
    assert shipped.prem_freq() == "annual"
    for t in range(0, 60):
        assert changed.benefit_pp(t) == shipped.benefit_pp(t), t
        assert changed.prem_due(t) == shipped.prem_due(t), t
    assert changed.benefit_pp(60) == 2.0 * shipped.benefit_pp(60)
    assert changed.benefit_paid_pp(60) == 2.0 * shipped.benefit_paid_pp(60)
    # The monthly rhythm from t = 60, the loading of the new frequency on the year's premium
    # read at its start, and one twelfth of it in each month.
    assert [changed.prem_due(t) for t in range(60, 72)] == [True] * 12
    assert [shipped.prem_due(t) for t in range(60, 72)] == [True] + [False] * 11
    assert changed.prem_freq_load_mth(60) > shipped.prem_freq_load_mth(60) == 1.0
    assert changed.prem_pp(60) == changed.prem_gross_level_pp() * changed.prem_freq_load_mth(60)
    assert changed.prem_charged_inst_pp(61) == changed.prem_pp(61) / 12


def test_rlv_reads_its_event_columns_in_cells_of_their_name(product_models):
    projection = product_models(RLV).Projection
    item = projection[24]
    # schedule_change_m is carried since the sum follows a change of plan (docs/core.md, "The
    # sum on a plan and the paid-up term assurance"), smoker_change_m since the table follows
    # a change of the smoker status (docs/core.md, "The change of the smoker status and the
    # occupation class"): the schema point states 0 in both, as point 10.
    assert (item.schedule_change_m(), item.smoker_change_m(), item.convert_m()) == (0, 0, 97)
    assert item.event_acts(97) and item.event_t(97) == 96
    assert not item.event_acts(item.smoker_change_m())
    assert not item.event_acts(item.schedule_change_m())
    assert (projection[1].schedule_change_m(), projection[1].smoker_change_m(),
            projection[1].convert_m()) == (0, 0, 0)
