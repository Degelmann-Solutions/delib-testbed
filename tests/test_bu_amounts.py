"""The amounts, the rates and the premium of BU as cells with neutral members (``docs/core.md``,
"The amounts, the rates and the premium of a claim"; ``products/berufsunfaehigkeit/
technical-notes.md``, "The amounts, the rates and the premium as cells").

Each member of the form is a hook with a neutral value: the share of the benefit a claim is
paid, ``benefit_share()`` of the core, 1.0; the changes of the agreed *BU-Rente* from an event
month, ``bu_rente_changes()`` of BU, none; the premium and the frequency of the month, BU's
hooks ``prem_gross_level_pp_changes()`` and ``prem_freq_changes()``, which override the core's
with the pairs of the event columns (``prem_adj_m`` and ``prem_adj_factor``, ``change_m`` and
``prem_freq_next``), none that acts on a shipped point. A copy replaces BU's hook. The oracle
runs a scratch copy of the core and BU (the copy of the product folder follows the core's
symlinks) whose hook gives a value that is not neutral, run against run, never against a
stored number:

- *share 0.5:* every claim is paid half, the *BU-Rente* and the *Wiedereingliederungshilfe*
  of every point exactly half of the run as shipped in every month; the counts and the
  claims-handling cost stay; the premium of the equivalence is struck on the half benefit,
  so the premium and the expenses move where the point states no premium;
- *an annuity changed from policy month 25:* the claims that begin from that month on come
  into payment on the doubled *BU-Rente*: the frame of a point is the one as shipped up to
  the month of the event, and after it only the benefits and the net cash flow move; a
  point whose event lies before the valuation date keeps its frame;
- *a premium changed from policy month 25:* the premium is doubled from the month of the
  event on, exactly, and only the premium, the expenses and the net cash flow move;
- *a frequency changed from policy month 25:* the instalments follow the annual rhythm from
  the month of the event on; only the premium, the expenses and the net cash flow move;
- *a factor of the contract 1.2* on the inception or the reactivation, in the best estimate
  or in the first order: in the best estimate the rate is 1.2 times the rate as shipped in
  every month, the rate of the other order and the premium per policy stay, and the counts,
  the benefits and the costs move; in the first order the rate of the pricing run is 1.2
  times as shipped, the best estimate stays, and only the premium, the expenses and the net
  cash flow move, on the points whose premium the equivalence strikes;
- *a premium pattern* that doubles the premium of policy year 3: the level premium of the
  equivalence is struck on the pattern, the *Beitragssumme* counts the year twice, and only
  the premium, the expenses and the net cash flow move; a point that states its premium pays
  it doubled in policy year 3 and as shipped in every other year;
- *a one-off payment* of the core's hooks at the onset of a claim into ``claims_lump_sum``, at
  the end of the benefit into ``claims_assist`` and at the reactivation into
  ``prem_refund``: the column is the amount times the count of the event, exactly, and only
  that column and the net cash flow move;
- *a change in month 0:* a hook that names month 0 agrees no change, and the copy writes
  the file as shipped (*without the fixture nothing*);
- every copy runs with every check true, two of them also under ``--engine modelx``.

The columns of the reserve, ``res_tariff``, ``zzr`` and ``res_claim``, stand on the benefit, the
rates of the first order and the counts (``tests/test_bu_reserve.py``): they are left out of
the columns a member may move.

The values of the fixtures are settings of this test; the copies change formulas of hooks
only, never a shipped point.
"""
from __future__ import annotations

import csv
import io
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import modelx as mx
import pytest

from helpers import MODELS, ROOT, TOOLS_DIR, load_tool, once_per_session, parse_output, product_copy

run_cache = load_tool("run_cache", TOOLS_DIR / "run_cache.py")

BU = "berufsunfaehigkeit"
EVENT_M = 25
COUNTS = ("pols_if", "pols_actv", "pols_dis", "pols_runoff", "pols_prem")
# The columns of the reserve, which stand on the benefit and the first-order bases
# (tests/test_bu_reserve.py) and move with a member that moves either.
RESERVE = {"res_tariff", "zzr", "res_claim"}

# case -> {space file: {cell: new source}}
HOOKS = {
    "share": {"CoreProjection": {"benefit_share": "def benefit_share():\n    return 0.5\n"}},
    "rente-change": {"Projection": {"bu_rente_changes": (
        "def bu_rente_changes():\n"
        f"    return (({EVENT_M}, 2.0 * bu_rente_mth()),)\n")}},
    "premium-change": {"Projection": {"prem_gross_level_pp_changes": (
        "def prem_gross_level_pp_changes():\n"
        f"    return (({EVENT_M}, 2.0 * prem_gross_level_pp()),)\n")}},
    "freq-change": {"Projection": {"prem_freq_changes": (
        "def prem_freq_changes():\n"
        f"    return (({EVENT_M}, \"annual\"),)\n")}},
    "month-0": {"Projection": {"bu_rente_changes": (
        "def bu_rente_changes():\n"
        "    return ((0, 2.0 * bu_rente_mth()),)\n")}},
    "pattern": {"CoreProjection": {"prem_pattern": (
        "def prem_pattern(y):\n"
        "    return 2.0 if y == 3 else 1.0\n")}},
    **{case: {"CoreProjection": {cell: (
        f"def {cell}(t, column):\n"
        f"    return 1000.0 if column == \"{column}\" else 0.0\n")}}
       for case, cell, column in (("lump-inception", "inception_lump_pp", "claims_lump_sum"),
                                  ("lump-end", "benefit_end_lump_pp", "claims_assist"),
                                  ("lump-reactivation", "reactivation_lump_pp", "prem_refund"))},
    # The product overrides three of the core's hooks (the medical factor and the terms of the
    # contract), so a copy replaces those three in the product; the fourth stays the core's.
    **{case: {space: {cell: f"def {cell}():\n    return 1.2\n"}}
       for case, space, cell in (("inc-be", "Projection", "inc_contract_factor"),
                                 ("inc-first", "Projection", "inc_contract_factor_first"),
                                 ("recov-be", "Projection", "recov_contract_factor"),
                                 ("recov-first", "CoreProjection",
                                  "recov_contract_factor_first"))},
}
RUN_CASES = {
    **{case: (hooks, []) for case, hooks in HOOKS.items()},
    "share-modelx": (HOOKS["share"], ["--engine", "modelx"]),
    "rente-change-modelx": (HOOKS["rente-change"], ["--engine", "modelx"]),
    "inc-be-modelx": (HOOKS["inc-be"], ["--engine", "modelx"]),
    "lump-end-modelx": (HOOKS["lump-end"], ["--engine", "modelx"]),
}


def override(folder: Path, space: str, cell: str, source: str) -> None:
    """Replace the formula of ``cell`` in the space file of a scratch copy by ``source``."""
    path = folder / MODELS[BU] / space / "__init__.py"
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(rf"^def {cell}\(.*?(?=^def |^# -{{10}})", re.MULTILINE | re.DOTALL)
    assert len(pattern.findall(text)) == 1, (space, cell)
    path.write_text(pattern.sub(lambda _m: source + "\n\n", text), encoding="utf-8")


@pytest.fixture(scope="module")
def case_runs(tmp_path_factory):
    """``{case: (exit status, output, stderr, written file)}``: one scratch copy per case,
    run in parallel processes through the run cache."""
    def run(base):
        started = {}
        with ThreadPoolExecutor(max_workers=6) as pool:
            for case, (hooks, args) in RUN_CASES.items():
                folder = product_copy(base, BU, case)
                for space, cells in hooks.items():
                    for cell, source in cells.items():
                        override(folder, space, cell, source)
                out = base / f"{case}-out"
                started[case] = pool.submit(run_cache.run, ROOT, str(folder), out, args=args,
                                            timeout=1800), out / "result_cf.csv"
            results = {}
            for case, (future, path) in started.items():
                done = future.result()
                results[case] = (done.returncode, parse_output(done.stdout), done.stderr, path)
        return results

    return once_per_session(tmp_path_factory, "bu-amounts", run)


def table(path: Path) -> dict[int, list[dict[str, str]]]:
    """The rows of a written ``result_cf.csv`` per point, each a dict of its columns."""
    found: dict[int, list[dict[str, str]]] = {}
    for row in csv.DictReader(io.StringIO(path.read_text(encoding="ascii"))):
        found.setdefault(int(row["point_id"]), []).append(row)
    return found


def points() -> dict[int, dict[str, str]]:
    path = ROOT / "products" / BU / "model_point_table.csv"
    with path.open(encoding="ascii", newline="") as handle:
        return {int(row["point_id"]): row for row in csv.DictReader(handle)}


def changed_columns(first: list[dict[str, str]], second: list[dict[str, str]]) -> set[str]:
    assert len(first) == len(second)
    return {column for a, b in zip(first, second) for column in a if a[column] != b[column]}


def event_t(point: dict[str, str]) -> int:
    """The month of the frame of policy month ``EVENT_M`` on BU's clock of the valuation month."""
    return EVENT_M - 1 - int(point["duration_m_init"])


def states_premium(point: dict[str, str]) -> bool:
    return float(point["prem_current_pp"]) > 0.0 or float(point["prem_gross_level_pp"]) > 0.0


@pytest.fixture(scope="module")
def tables(runs, case_runs):
    shipped_code, _output, shipped_stderr, shipped_path = runs[BU]
    assert shipped_code == 0, shipped_stderr
    return table(shipped_path), {case: table(path) for case, (_c, _o, _e, path)
                                 in case_runs.items()}


@pytest.mark.parametrize("case", sorted(RUN_CASES))
def test_a_copy_with_a_hook_runs_with_every_check_true(runs, case_runs, case):
    code, output, stderr, _path = case_runs[case]
    assert code == 0 and "FAILED" not in stderr, stderr
    assert output["checks"] == "all true"
    assert output["model points"] == runs[BU][1]["model points"]


def test_a_hook_that_names_month_0_writes_the_file_as_shipped(runs, case_runs):
    assert case_runs["month-0"][3].read_bytes() == runs[BU][3].read_bytes()
    assert case_runs["month-0"][1]["sha256"] == runs[BU][1]["sha256"]


@pytest.mark.parametrize("case", ["share", "share-modelx"])
def test_a_share_of_the_benefit_pays_every_claim_that_share(tables, case):
    shipped, copies = tables
    copy = copies[case]
    assert sorted(copy) == sorted(shipped)
    moved = set()
    for point_id, point in points().items():
        allowed = {"claims_bu_rente", "claims_reintegration", "net_cf", "liability_cf"} | RESERVE
        if not states_premium(point):
            allowed |= {"premiums", "expenses"}
        columns = changed_columns(shipped[point_id], copy[point_id])
        assert columns <= allowed, (point_id, columns - allowed)
        moved |= columns
        for a, b in zip(shipped[point_id], copy[point_id]):
            for column in ("claims_bu_rente", "claims_reintegration"):
                assert float(b[column]) == 0.5 * float(a[column]), (point_id, a["t"], column)
    assert {"claims_bu_rente", "claims_reintegration", "premiums"} <= moved


@pytest.mark.parametrize("case, allowed", [
    ("rente-change", {"claims_bu_rente", "claims_reintegration", "net_cf", "liability_cf"}),
    ("rente-change-modelx", {"claims_bu_rente", "claims_reintegration", "net_cf",
                             "liability_cf"}),
    ("premium-change", {"premiums", "expenses", "net_cf", "liability_cf"}),
    ("freq-change", {"premiums", "expenses", "net_cf", "liability_cf"}),
])
def test_a_change_from_an_event_month_acts_from_that_month_on(tables, case, allowed):
    shipped, copies = tables
    copy = copies[case]
    moved, kept = set(), set()
    for point_id, point in points().items():
        start = event_t(point)
        # a claim that begins in the month of the event is paid from the month after it
        first = start + 1 if case.startswith("rente") else start
        before = [row for row in shipped[point_id] if int(row["t"]) < first]
        assert copy[point_id][:len(before)] == before, point_id
        columns = changed_columns(shipped[point_id], copy[point_id]) - RESERVE
        assert columns <= allowed, (point_id, columns - allowed)
        (moved if columns else kept).add(point_id)
        if start < 0:
            assert not columns, point_id
        if case == "premium-change" and start >= 0:
            for a, b in zip(shipped[point_id], copy[point_id]):
                if int(a["t"]) >= start:
                    assert float(b["premiums"]) == 2.0 * float(a["premiums"]), (point_id, a["t"])
    assert moved and kept
    assert any(event_t(point) < 0 for point in points().values())


@pytest.fixture
def copy_of(tmp_path):
    """``copy_of(case)``: the model of a scratch copy of BU with the hooks of ``case``; closed
    after the test."""
    opened = []

    def read(case):
        folder = product_copy(tmp_path, BU, f"copy{len(opened)}")
        for space, cells in HOOKS[case].items():
            for cell, source in cells.items():
                override(folder, space, cell, source)
        model = mx.read_model(folder / MODELS[BU], name=f"BuAmounts{len(opened)}")
        opened.append(model)
        return model.Projection

    yield read
    for model in opened:
        model.close()


FACTOR_POINTS = (1, 5, 7)


@pytest.mark.parametrize("case", ["inc-be", "inc-first", "recov-be", "recov-first"])
def test_a_factor_of_the_contract_moves_the_rate_of_its_order_alone(product_models, copy_of,
                                                                    case):
    space = copy_of(case)
    for point_id in FACTOR_POINTS:
        shipped, item = product_models(BU).Projection[point_id], space[point_id]
        rates = {"inc-be": ("inc_rate", range(0, item.proj_len())),
                 "inc-first": ("inc_rate_first", range(0, item.first_len())),
                 "recov-be": ("recov_rate", range(1, 200)),
                 "recov-first": ("recov_rate_first", range(1, 200))}
        for name, months in rates.values():
            for x in months:
                expected = shipped.cells[name](x)
                if name == rates[case][0]:
                    expected = expected * 1.2
                assert item.cells[name](x) == expected, (point_id, name, x)
        same = item.prem_gross_level_pp() == shipped.prem_gross_level_pp()
        assert same == case.endswith("-be"), point_id


@pytest.mark.parametrize("case", ["inc-be", "inc-be-modelx", "recov-be"])
def test_a_factor_of_the_best_estimate_moves_the_flows_and_not_the_premium_rate(tables, case):
    shipped, copies = tables
    copy = copies[case]
    moved = set()
    for point_id in points():
        moved |= changed_columns(shipped[point_id], copy[point_id])
        first = changed_columns(shipped[point_id][:1], copy[point_id][:1])
        allowed = ({"claim_expenses", "net_cf", "liability_cf"} if case.startswith("inc")
                   else set())
        assert first <= allowed, (point_id, first)
    assert {"pols_actv", "pols_dis", "claims_bu_rente", "premiums"} <= moved


@pytest.mark.parametrize("case", ["inc-first", "recov-first"])
def test_a_factor_of_the_first_order_moves_the_premium_alone(tables, case):
    shipped, copies = tables
    copy = copies[case]
    moved = set()
    for point_id, point in points().items():
        columns = changed_columns(shipped[point_id], copy[point_id]) - RESERVE
        if states_premium(point):
            assert not columns, point_id
        assert columns <= {"premiums", "expenses", "net_cf", "liability_cf"}, (point_id, columns)
        moved |= columns
    assert "premiums" in moved


def test_a_premium_pattern_strikes_the_level_premium_on_the_pattern(tables):
    shipped, copies = tables
    copy = copies["pattern"]
    moved = set()
    for point_id, point in points().items():
        columns = changed_columns(shipped[point_id], copy[point_id]) - RESERVE
        assert columns <= {"premiums", "expenses", "net_cf", "liability_cf"}, (point_id, columns)
        moved |= columns
        if states_premium(point):
            for a, b in zip(shipped[point_id], copy[point_id]):
                year = (int(point["duration_m_init"]) + int(a["t"])) // 12 + 1
                factor = 2.0 if year == 3 else 1.0
                assert float(b["premiums"]) == factor * float(a["premiums"]), (point_id, a["t"])
    assert "premiums" in moved


def test_a_premium_pattern_enters_the_equivalence_and_the_premium_of_each_year(product_models,
                                                                               copy_of):
    space = copy_of("pattern")
    for point_id in FACTOR_POINTS:
        shipped, item = product_models(BU).Projection[point_id], space[point_id]
        assert item.beitragssumme_unit() == shipped.beitragssumme_unit() + 1.0
        assert item.pv_prem_unit_first() > shipped.pv_prem_unit_first()
        assert item.pv_rente_first() == shipped.pv_rente_first()
        level = item.prem_gross_level_pp()
        assert level < shipped.prem_gross_level_pp()
        for t in range(0, item.proj_len()):
            factor = 2.0 if item.policy_year(t) == 3 else 1.0
            assert item.prem_gross_pp(t) == level * item.dyn_factor(t) * factor, (point_id, t)


LUMPS = {"lump-inception": ("claims_lump_sum", "pols_inception"),
         "lump-end": ("claims_assist", "pols_benefit_end"),
         "lump-end-modelx": ("claims_assist", "pols_benefit_end"),
         "lump-reactivation": ("prem_refund", "pols_reactivation")}


@pytest.mark.parametrize("case", sorted(LUMPS))
def test_a_one_off_payment_moves_its_column_and_the_net_cash_flow_alone(tables, case):
    shipped, copies = tables
    copy = copies[case]
    column = LUMPS[case][0]
    moved = set()
    for point_id in points():
        columns = changed_columns(shipped[point_id], copy[point_id]) - RESERVE
        assert columns <= {column, "net_cf", "liability_cf"}, (point_id, columns)
        moved |= columns
        assert all(float(row[column]) == 0.0 for row in shipped[point_id])
    assert column in moved


@pytest.mark.parametrize("case", ["lump-inception", "lump-end", "lump-reactivation"])
def test_a_one_off_payment_is_the_amount_times_the_count_of_its_event(product_models, copy_of,
                                                                      case):
    space = copy_of(case)
    column, count = LUMPS[case]
    counted = 0
    for point_id in (1, 7, 9):
        shipped, item = product_models(BU).Projection[point_id], space[point_id]
        for t in range(0, item.proj_len()):
            assert item.cells[column](t) == 1000.0 * item.cells[count](t), (point_id, t)
            counted += item.cells[count](t) > 0.0
            assert item.net_cf(t) == shipped.net_cf(t) - item.cells[column](t) or close(
                item.net_cf(t), shipped.net_cf(t) - item.cells[column](t)), (point_id, t)
        assert item.check_net_cf()
    assert counted


def close(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))


def test_the_benefit_ends_for_the_lives_paid_before_the_benefit_s_end(product_models):
    item = product_models(BU).Projection[9]
    end = item.benefit_end_mth() - item.duration_m_init()
    assert 0 < end < item.proj_len() and item.karenz_m() == 0
    for t in range(0, item.proj_len()):
        expected = (item.pols_dis(t + 1) - item.pols_dis_dur(t + 1, 1)) if t == end - 1 else 0.0
        assert close(item.pols_benefit_end(t), expected), t
