"""What two or more test files share: paths, the products, loaders of the tools and of the
usage scan, pinned data, scratch copies, the parameter layer files as text, helpers on
modelx errors and formula sources, the schema points of the model point tables, what the
files of the runner's tests ``tests/test_runner_*.py`` share, a fixture's computation once
per test session under ``pytest-xdist``, and the commit of a block's report in
``docs/vorbau.md``.

No test file imports from another test file what stands here; a helper used by one test
file alone stays in that file.
"""
from __future__ import annotations

import ast
import csv
import fcntl
import hashlib
import importlib.util
import io
import os
import pickle
import shutil
import subprocess
from pathlib import Path

import modelx as mx
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = ROOT / "core"
CORE_MODEL = CORE_DIR / "Core"
PRODUCTS_DIR = ROOT / "products"
TOOLS_DIR = ROOT / "tools"
RUNNER = TOOLS_DIR / "run_baseline.py"

# Product folder -> model folder; the same ten products as tests/test_provenance.py.
MODELS = {
    "basisrente": "Basis_DE_S",
    "berufsunfaehigkeit": "BU_DE_S",
    "fondsgebundene_rentenversicherung": "FRV_DE_S",
    "indexpolice": "Index_DE_S",
    "kapitallebensversicherung": "KLV_DE_S",
    "klassische_rentenversicherung": "RV_DE_S",
    "pflegerentenversicherung": "Pflege_DE_S",
    "riester_rente": "Riester_DE_S",
    "risikolebensversicherung": "RLV_DE_S",
    "sofortrente": "Sofort_DE_S",
}


# --------------------------------------------------------------------------- loaders

def load_tool(name: str, path: Path):
    """A plain Python file loaded by path as a module of its own, not entered in
    ``sys.modules``: a tool of ``tools/`` or the usage scan beside the core model."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_runner():
    """The runner ``tools/run_baseline.py``, a fresh module on every call."""
    return load_tool("run_baseline", RUNNER)


# The static usage scan ``core/param_usage.py``, a plain module beside the core model, loaded
# once for every test file.
param_usage = load_tool("param_usage", CORE_DIR / "param_usage.py")


# --------------------------------------------------------------------------- pinned data

# The items of the core file ``core/Core/Data/param_core.csv``, as their former Python literals;
# ``tests/test_core.py`` checks every product's core layer against them.
CORE_ITEMS = {
    "rate_cap_eps": 1e-12,
    "check_tol": 1e-08,
    "suicide_years": 3,
    "surr_spread_years": 5,
    "runoff_months": 3,
    "tax_step_min_year": 13,
    "tax_step_age": 62,
    "mmkt_return_ann": 0.015,
    "expense_infl": 0.02,
    "zillmer_cap_bsum": 0.025,
    "valuation_year": 2027,
    "grundzulage": 175.0,
    "kinderzulage_pre2008": 185.0,
    "kinderzulage_post2008": 300.0,
    "berufseinsteiger_bonus": 200.0,
    "mindesteigenbeitrag_rate": 0.04,
    "foerder_ceiling": 2100.0,
    "sockelbeitrag": 60.0,
    "zulage_lag_m": 12,
    "guar_carve_out_cap": 0.2,
    "teilkapital_cap": 0.3,
    "kleinbetrag_threshold_mth": 59.33,
    "zzr_ref_rate": 0.0157,
    "zzr_years": 15,
}

# The items that moved from a cost table to the tariff-type file (docs/core.md, "Contract data
# and charges"), with the value the table held.
MOVED_COST_ITEMS = {
    "kapitallebensversicherung": {
        "load_acq_bsum_once": 0.025, "load_admin_prem_inst": 0.03, "load_admin_sum_ann": 0.0015,
        "expense_acq_pp_once": 300.0, "expense_admin_pp_ann": 45.0,
        "expense_claim_pp_once": 120.0, "comm_acq_bsum_once": 0.025,
        "comm_renew_prem_inst": 0.015},
    "basisrente": {
        "charge_acq_sp_once": 0.025, "charge_admin_prem_inst": 0.075,
        "charge_admin_av_ann": 0.0035, "charge_admin_pp_ann": 36.0,
        "terminal_bonus_rate": 0.04, "expense_acq_pp_once": 250.0,
        "comm_acq_bsum_once": 0.025, "comm_renew_prem_inst": 0.015,
        "expense_admin_pp_ann": 60.0, "expense_annuity_pp_ann": 36.0},
    "klassische_rentenversicherung": {
        "charge_admin_prem_inst": 0.04, "charge_admin_av_ann": 0.002,
        "charge_admin_pup_av_ann": 0.003, "min_annuity_mth": 30.0},
    "fondsgebundene_rentenversicherung": {"acq_spread_years": 5},
}


# --------------------------------------------------------------------------- folders and runs

def product_copy(tmp_path, product: str, name: str | None = None) -> Path:
    """A scratch copy of a product folder in ``tmp_path``, under the product's name or
    ``name``; ``copytree`` follows the core symlinks, so the copy holds real files."""
    folder = tmp_path / (name or product)
    shutil.copytree(PRODUCTS_DIR / product, folder)
    return folder


def folder_hashes(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def edit_point(folder: Path, point_id: int, **changes: str) -> None:
    """Change columns of one model point in a scratch copy, as text."""
    path = folder / "model_point_table.csv"
    lines = path.read_bytes().decode("ascii").split("\n")
    columns = lines[0].split(",")
    values = lines[point_id].split(",")
    assert values[0] == str(point_id)
    for column, value in changes.items():
        assert values[columns.index(column)] != value
        values[columns.index(column)] = value
    lines[point_id] = ",".join(values)
    path.write_bytes("\n".join(lines).encode("ascii"))


def parse_output(stdout: str) -> dict[str, str]:
    """The ``key: value`` lines a tool prints, as a dict."""
    return dict(line.split(": ", 1) for line in stdout.splitlines() if ": " in line)


# --------------------------------------------------------------------------- once per session

def once_per_session(tmp_path_factory, name: str, compute):
    """``compute(folder)`` once per test session, its result shared by every process.

    Without ``pytest-xdist`` (no ``PYTEST_XDIST_WORKER`` in the environment) this is
    ``compute(tmp_path_factory.mktemp(name))``, the fixture's computation in its process as
    before. Under ``pytest-xdist`` the workers share the folder that holds their own base
    folders, the session's: the first worker to take the lock ``<name>.lock`` there computes
    in the folder ``<name>`` beside it and pickles the result to ``<name>.pickle``; every other
    worker waits on the lock and reads the pickle, also a worker that sets the fixture up a
    second time. A computation that raises leaves no pickle, so the next worker computes anew.
    The lock is ``fcntl.flock`` of the standard library, which the system releases when the
    process holding it ends. The result must pickle; paths in it point into the shared folder,
    which stays until pytest removes the session's folder.
    """
    if not os.environ.get("PYTEST_XDIST_WORKER"):
        return compute(tmp_path_factory.mktemp(name))
    shared = tmp_path_factory.getbasetemp().parent
    done = shared / f"{name}.pickle"
    with open(shared / f"{name}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            if not done.exists():
                folder = shared / name
                if folder.exists():
                    shutil.rmtree(folder)
                folder.mkdir()
                result = compute(folder)
                partial = shared / f"{name}.pickle.partial"
                partial.write_bytes(pickle.dumps(result))
                os.replace(partial, done)
                return result
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
    return pickle.loads(done.read_bytes())


# --------------------------------------------------------------------------- commits

def block_report_commit(heading: str) -> str | None:
    """The commit that brought ``heading``, the heading of a block in ``docs/vorbau.md``, into
    that file: the report that closes the block, whose tree holds the products as the block
    left them; ``None`` while that report is not yet made."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%H", "--reverse", "-S",
                           heading, "--", "docs/vorbau.md"],
                          capture_output=True, text=True, check=True)
    found = done.stdout.split()
    return found[0] if found else None


# --------------------------------------------------------------------------- layer files

# The parameter layer files of a product folder, in the loader's order; the tariff file is
# optional.
LAYER_FILES = ("param_tariff_type.csv", "param_tariff.csv")


def read_layer(path: Path) -> pd.DataFrame:
    """A parameter layer file as the loader reads it, as text (``dtype=str``,
    ``keep_default_na=False``), under its header's columns.

    No value is typed here: the typing is the loader's, and a typed value comes from a
    model's ``Data.param_layers()``.
    """
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def drop_layer_rows(path: Path, *items: str) -> None:
    """Drop the rows of ``items`` from a parameter layer file; each must stand in it once.

    The file is rewritten from its own lines, so every other row keeps its text byte for
    byte (an integer stays ``3``, not ``3.0``).
    """
    lines = list(io.StringIO(path.read_bytes().decode("utf-8"), newline=""))
    reader = csv.reader(lines)
    kept, dropped, start = [], [], 0
    for number, row in enumerate(reader):
        if number and row and row[0] in items:
            dropped.append(row[0])
        else:
            kept += lines[start:reader.line_num]
        start = reader.line_num
    assert sorted(dropped) == sorted(items), (path, items, dropped)
    path.write_bytes("".join(kept).encode("utf-8"))


def add_layer_rows(path: Path, values: dict[str, str], basis: str = "") -> None:
    """Append one row per item to a parameter layer file, its value as text, in the file's
    columns, with ``basis`` and the provenance of a test fixture.

    A file that does not exist is created with the columns of the layer files.
    """
    text = (path.read_text(encoding="utf-8") if path.exists()
            else "item,value,basis,provenance\n")
    columns = text.splitlines()[0].split(",")
    for item, value in values.items():
        row = {"item": item, "value": value, "basis": basis,
               "provenance": "[std] test fixture"}
        text += ",".join(row.get(column, "") for column in columns) + "\n"
    path.write_text(text, encoding="utf-8")


def table_choices(folder: Path) -> dict[str, str]:
    """The table choices of a product folder's layer files: ``{item: table}`` for each
    ``*_table`` item, read as text."""
    found = {}
    for name in LAYER_FILES:
        if (folder / name).is_file():
            table = read_layer(folder / name)
            found.update({item: value for item, value in zip(table["item"], table["value"])
                          if item.endswith("_table") and value})
    return found


# The files that choose a table for some points only, each in its columns ``item`` and
# ``value``: the values per tariff and generation, the sets of calculation bases per purpose
# and the keyed table accesses (docs/core.md, "The table factory", "The keyed table access").
KEYED_CHOICE_FILES = ("param_keyed.csv", "param_basis.csv", "param_table_keys.csv")


def keyed_table_choices(folder: Path) -> set[str]:
    """The tables a product folder chooses in a file that keys the choice, for a tariff, a
    generation, a purpose, a sex or a smoker status, read as text; empty in every shipped
    product, which has none of the files."""
    found = set()
    for name in KEYED_CHOICE_FILES:
        if (folder / name).is_file():
            with (folder / name).open(encoding="utf-8", newline="") as handle:
                found |= {row["value"] for row in csv.DictReader(handle)
                          if row["item"].endswith("_table") and row["value"]}
    return found


# --------------------------------------------------------------------------- modelx errors

def raised_value_error(raised, message: str) -> bool:
    """Whether a modelx error carries a ``ValueError`` with ``message``.

    modelx re-raises a formula's error as a FormulaError without chaining it, and names the
    original type in its message.
    """
    chain, error = [], raised.value
    while error is not None and error not in chain:
        chain.append(error)
        error = error.__cause__ or error.__context__
    return (any(isinstance(e, ValueError) for e in chain)
            or f"ValueError: {message}" in str(raised.value))


def loader_error(model_dir: Path, name: str, item: str = "check_tol") -> str:
    """The error line of the loader's error on ``param(item)`` in a scratch copy, which must be
    a ``ValueError``.

    modelx wraps it in a ``FormulaError`` whose text also holds the formula source; only the
    line before ``Formula traceback:`` is the raised error.
    """
    copy = mx.read_model(model_dir, name=name)
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.param(item)
    finally:
        copy.close()
    if isinstance(raised.value, ValueError):
        return f"ValueError: {raised.value}"
    head = str(raised.value).split("Formula traceback:", 1)[0]
    line = [text for text in head.splitlines() if text.strip()][-1]
    assert line.startswith("ValueError: "), str(raised.value)
    return line


# --------------------------------------------------------------------------- sources and values

def formula_cells(path: Path):
    """The formula cells of a ``Projection``, as docs/roadmap.md, "The new M", counts them:
    module-level ``def``s and non-underscore ``name = lambda``, each with its name."""
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.FunctionDef):
            yield node.name, node
        elif (isinstance(node, ast.Assign) and isinstance(node.value, ast.Lambda)
              and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
              and not node.targets[0].id.startswith("_")):
            yield node.targets[0].id, node.value


def same_value(a, b) -> bool:
    return a == b or (pd.isna(a) and pd.isna(b))


# --------------------------------------------------------------------------- schema points

# The points of the schema build (docs/vorbau.md, stage A5). A model point table holds the
# points it had before the build first, ``OLD_POINTS`` of them under the ids 1 to n, and ten
# schema points behind them, each descending from one of the first ten: ``SCHEMA_POINTS`` is
# ``{product: {schema point: the point it descends from}}``.
OLD_POINTS = {
    "basisrente": 14, "berufsunfaehigkeit": 13, "fondsgebundene_rentenversicherung": 13,
    "indexpolice": 13, "kapitallebensversicherung": 14, "klassische_rentenversicherung": 14,
    "pflegerentenversicherung": 14, "riester_rente": 13, "risikolebensversicherung": 14,
    "sofortrente": 14}
SCHEMA_POINTS = {product: {n + i: i for i in range(1, 11)} for product, n in OLD_POINTS.items()}

# The columns a schema point takes from the point it descends from: the columns the product's
# table carried before the schema build, which its formulas read, and behind them the columns
# of the build that a core cell reads for the product or a test holds to another column
# (``prem_form``, ``issue_year``, Sofort's ``prem_freq``; docs/vorbau.md, stage A5) and the
# columns a later commit joined with the cell of their name (``birth_year`` in the three
# products that read a generational table through the core's hooks, ``prem_gross_level_pp``
# in the three whose premium follows from the benefit unless the point states one). Every
# other column but the two keys of the point, ``point_id`` and ``policy_id``, is a new column:
# no formula of the product reads it. The commit that first computes a new column moves it
# here.
CARRIED_COLUMNS = {
    "basisrente": (
        "sex", "issue_age", "issue_year", "duration_m_init", "ret_age", "pols_if_init", "prem_form",
        "prem_gross_level_pp", "prem_freq", "dyn_rate", "zuzahlung_pp", "zuzahlung_end_m",
        "paidup_at_init", "av_pp_init", "annuity_pp_init", "rechnungszins", "rf_guar_pp",
        "guarantee_period_m", "survivor_share", "buz_prem_share", "cost_group", "beh_table_id",
        "scenario_id", "rf_scenario_id", "birth_year", "prem_status", "tariff_generation",
        "ret_shift_m", "ret_age_earliest", "ret_age_latest", "annuity_duration_m_init",
        "rf_form", "surplus_use_payout", "guarantee_m_left_init", "annuity_sur_pp_init",
        "annuity_freq", "annuity_timing", "annuity_term_m", "annuity_esc_rate", "pols_gtd_init"),
    "berufsunfaehigkeit": (
        "claim_status", "issue_age", "sex", "occupation_class", "bu_rente_mth", "cover_end_age",
        "benefit_end_age", "karenz_m", "annuity_esc_rate", "premium_form", "dyn_rate", "prem_freq",
        "prem_current_pp", "beitragsverrechnung", "rating_factor", "au_klausel", "au_uplift",
        "wiedereingliederung_m", "duration_m_init", "claim_duration_m_init", "rechnungszins",
        "pols_if_init", "prem_form", "issue_year", "prem_gross_level_pp", "prem_status",
        "tariff_generation", "issue_month", "main_due_month", "karenz_m_left_init",
        "benefit_term_max_m", "cover_end_month", "benefit_end_month", "pup_m"),
    "fondsgebundene_rentenversicherung": (
        "sex", "issue_age", "duration_m_init", "pols_if_init", "ret_age", "prem_form",
        "prem_charged_inst_level_pp", "prem_freq", "prem_term_m", "dyn_rate", "pup_m",
        "death_benefit_form", "db_pct", "sum_assured", "cost_group", "scenario_id",
        "rentenfaktor_id", "unit_price_init", "fund_units_init", "prem_cum_pp_init", "topup_m",
        "topup_amount", "wd_m", "wd_amount", "glide_rule_id", "kapitalwahl", "issue_year",
        "prem_status", "tariff_generation", "annuitize_share", "ret_shift_m", "ret_age_earliest",
        "ret_age_latest", "rf_guar_pp", "rf_int", "rf_form", "annuity_freq", "annuity_timing",
        "guarantee_period_m", "annuity_term_m", "annuity_esc_rate", "annuity_death_form",
        "birth_year", "smoker", "rechnungszins", "fund_id", "fund_alloc_id", "fund_alloc_next_id",
        "fund_switch_m", "fund_switch_scope", "units_guard_init",
        "unit_price_guard_init"),
    "indexpolice": (
        "sex", "issue_age", "duration_m_init", "pols_if_init", "ret_age", "prem_form",
        "prem_gross_level_pp", "prem_freq", "prem_term_m", "av_pp_init", "lockin_pp_init",
        "prem_cum_pp_init", "guar_level", "rechnungszins", "payoff_form", "index_id", "elect_id",
        "death_min_rate", "ann_option", "surr_charge_on", "issue_year", "prem_status",
        "tariff_generation", "pup_m", "ret_shift_m", "ret_age_earliest", "ret_age_latest",
        "rf_form", "annuity_freq", "annuity_timing", "guarantee_period_m", "annuity_term_m",
        "annuity_esc_rate", "annuity_death_form", "survivor_share", "birth_year", "smoker",
        "issue_month", "main_due_month", "index_month", "index_m_elapsed_init",
        "index_ytd_return_init", "av_prem_ytd_pp_init", "guar_capital_pp", "av_min_pp_init",
        "elect_w_init", "elect_step", "index_id2", "index_share2", "index_id_next",
        "index_switch_m"),
    "kapitallebensversicherung": (
        "sex", "smoker", "issue_year", "issue_age", "duration_m_init", "pols_if_init",
        "policy_term_m", "prem_term_m", "sum_assured", "death_ratio", "prem_freq",
        "unterjaehrig_form", "rechnungszins", "zillmer_on", "surplus_use", "scenario_id",
        "rating_factor", "av_sur_pp_init", "bonus_si_init", "term_bonus_pp_init", "pup_m",
        "prem_form", "prem_gross_level_pp", "prem_status", "tariff_generation", "tariff_id",
        "tariff_tier", "layer", "net_tariff", "sales_channel", "special_terms_id", "contract_id",
        "slice_no", "slice_kind", "increment_basis", "coinsurance_share", "birth_year", "lives",
        "issue_age2", "sex2", "smoker2", "joint_form", "life2_alive_init", "prem_current_pp",
        "premium_pattern_id", "int_step_id", "payout_plan_id", "risk_rider_sum",
        "rating_add_permille", "rating_age_shift", "rating_end_m", "accident_rider_sum",
        "di_waiver", "di_rider_annuity", "ci_share", "care_rider_annuity",
        "survivor_rider_annuity", "surplus_use_next", "surplus_switch_m", "bonus_res_pp_init",
        "risk_bonus_pct", "sockel_pp_init", "prem_cum_pp_init", "paid_up_si_init",
        "arrears_pp_init", "deferred_prem_pp_init", "deferral_m_left", "deferral_interest",
        "deferral_instalments_left", "pause_m_left", "pause_m_used_init", "pause_effect",
        "loan_pp_init", "loan_rate", "prem_deposit_pp_init", "admin_res_pp_init",
        "acq_open_pp_init", "acq_m_left_init", "nv_sum_used_init", "manual_adj_pp_init",
        "bfz_share", "reinstate_m", "topup_m", "topup_amount", "topup_effect", "nv_sum",
        "call_from_m", "annuitize_share", "change_m", "prem_freq_next", "unit_price_init",
        "surplus_units_init"),
    "klassische_rentenversicherung": (
        "sex", "issue_age", "issue_year", "duration_m_init", "pols_if_init", "prem_form",
        "prem_gross_level_pp", "prem_freq", "prem_term_m", "deferment_period_m", "rechnungszins",
        "cost_group", "rf_guar_pp", "rf_scenario_id", "scenario_id", "guar_capital_pp",
        "death_benefit_form", "db_incl_surplus", "guarantee_period_m", "kapitalwahl_rate", "pup_m",
        "dyn_rate", "surplus_use_payout", "av_pp_init", "av_sur_pp_init", "prem_cum_pp_init",
        "alpha_amort_pp_init", "birth_year", "prem_status", "tariff_generation", "issue_month",
        "main_due_month", "paid_up_annuity_pp_init", "surplus_use", "claim_status",
        "call_from_m", "ret_shift_m", "ret_age_earliest", "ret_age_latest", "extend_m",
        "extend_term_m", "annuity_freq", "annuity_timing", "annuity_term_m", "annuity_esc_rate",
        "annuity_death_form", "survivor_share", "rf_form"),
    "pflegerentenversicherung": (
        "sex", "issue_age", "duration_m_init", "claim_status", "rente_mth", "benefit_scale_id",
        "prem_end_age", "prem_form", "prem_freq", "premium_mth", "rating_factor", "wartezeit_m",
        "karenz_m", "annuity_esc_rate", "beitragsrueckgewaehr", "stornoabzug_rate", "pols_if_init",
        "rechnungszins", "issue_year", "prem_status", "tariff_generation", "issue_month",
        "main_due_month", "contract_date_offset_m", "karenz_m_left_init", "pup_m"),
    "riester_rente": (
        "sex", "issue_age", "issue_year", "duration_m_init", "pols_if_init", "ret_age",
        "rechnungszins", "beitragssumme", "contrib_form", "contrib_fixed_pp", "contrib_ratio",
        "contrib_extra_pp", "rider_prem_pp", "income_id", "income_init", "zulage_id",
        "zulage_init_pp", "prem_freq", "pup_m", "av_pp_init", "av_sur_pp_init", "guar_pp_init",
        "teilkapital_share", "rf_guar_pp", "guarantee_period_m", "scenario_id", "prem_form",
        "birth_year", "prem_status", "tariff_generation", "ret_shift_m", "ret_age_earliest",
        "ret_age_latest", "rf_form", "annuity_freq", "annuity_timing", "annuity_term_m",
        "annuity_esc_rate", "annuity_death_form", "survivor_share"),
    "risikolebensversicherung": (
        "issue_age", "sex", "smoker", "sum_assured", "policy_term_m", "prem_term_m", "prem_form",
        "prem_freq", "benefit_schedule_id", "nvg_schedule_id", "surplus_use", "lives", "issue_age2",
        "sex2", "smoker2", "rating_factor", "duration_m_init", "issue_date", "rechnungszins",
        "pols_if_init", "issue_year", "prem_gross_level_pp", "prem_status", "tariff_generation",
        "issue_month", "main_due_month", "sum_current_init", "schedule_change_m",
        "pup_m", "contract_date_offset_m", "suicide_clock_start_m", "smoker_next",
        "smoker_change_m"),
    "sofortrente": (
        "prem_form", "prem_gross_level_pp", "issue_age", "issue_year", "birth_year", "sex",
        "deferment_period_m", "guarantee_period_m", "annuity_death_form", "survivor_share",
        "issue_age2", "birth_year2", "sex2", "annuity_freq", "annuity_timing", "rechnungszins",
        "surplus_use_payout", "annuity_pp_init", "duration_m_init", "pols_if_init", "prem_freq",
        "tariff_generation", "claim_status", "ret_shift_m", "ret_age_earliest", "ret_age_latest",
        "annuity_duration_m_init", "guarantee_m_left_init", "annuity_sur_pp_init",
        "annuity_paid_cum_pp_init", "annuity_term_m", "annuity_esc_rate", "life2_alive_init",
        "int_step_id"),
}


# The values RV's schema points stated in columns of the payout before a formula of RV read
# them (docs/core.md, "The klassische RV on the payout of the core"): the schema point now
# takes those carried columns from the point it descends from, and a test of the payout form
# sets these values on the points of a scratch copy (``set_points``).
RV_PAYOUT_POINTS = {
    20: {"claim_status": "call_phase"},
    21: {"call_from_m": "241", "extend_m": "229", "extend_term_m": "60"},
    22: {"ret_shift_m": "-12", "ret_age_earliest": "62", "ret_age_latest": "72",
         "rf_form": "guar_only", "rf_int": "0.0125", "annuity_death_form": "capital_less_annuity",
         "annuity_term_m": "240", "annuity_freq": "quarterly", "annuity_timing": "arrears",
         "annuity_esc_rate": "0.01", "survivor_share": "0.6"},
}


# The values Sofort's schema points stated in columns of the payout, of its second life and
# of its interest stair before a formula of Sofort read them (docs/core.md, "The Sofortrente
# on the payout of the core"): the schema point now takes those carried columns from the point
# it descends from, and a test of the payout form may set these values on the points of a
# scratch copy (``set_points``).
SOFORT_PAYOUT_POINTS = {
    17: {"life2_alive_init": "0"},
    18: {"int_step_id": "treppe_a"},
    20: {"claim_status": "annuity"},
    22: {"ret_shift_m": "-12", "ret_age_earliest": "62", "ret_age_latest": "72",
         "annuity_duration_m_init": "24", "guarantee_m_left_init": "36",
         "annuity_sur_pp_init": "120.0", "annuity_paid_cum_pp_init": "4800.0",
         "annuity_term_m": "240", "annuity_esc_rate": "0.01"},
}


# The values Basis' schema points stated in columns of the payout before a formula of Basis
# read them (docs/core.md, "The Basisrente on the payout of the core"): the schema point now
# takes those carried columns from the point it descends from, and a test of the payout form
# sets these values on the points of a scratch copy (``set_points``).
BASIS_PAYOUT_POINTS = {
    19: {"surplus_use_payout": "volldynamisch"},
    22: {"ret_shift_m": "-12", "ret_age_earliest": "62", "ret_age_latest": "72",
         "annuity_duration_m_init": "24", "rf_form": "guar_only",
         "guarantee_m_left_init": "36", "annuity_sur_pp_init": "120.0",
         "annuity_freq": "quarterly", "annuity_timing": "arrears", "annuity_term_m": "240",
         "annuity_esc_rate": "0.01"},
    24: {"pols_gtd_init": "0.9"},
}


# The values Riester's schema points stated in columns of the payout before a formula of
# Riester read them (docs/core.md, "The Riester-Rente on the payout of the core"): the schema
# point now takes those carried columns from the point it descends from, and a test of the
# payout form sets these values on the points of a scratch copy (``set_points``).
RIESTER_PAYOUT_POINTS = {
    21: {"ret_shift_m": "-12", "ret_age_earliest": "62", "ret_age_latest": "72",
         "rf_form": "guar_only", "annuity_freq": "quarterly", "annuity_timing": "arrears",
         "annuity_term_m": "240", "annuity_esc_rate": "0.01",
         "annuity_death_form": "capital_less_annuity", "survivor_share": "0.6"},
}


# The values FRV's schema points stated in columns of the payout before a formula of FRV read
# them (docs/core.md, "The FRV on the payout of the core"): the schema point now takes those
# carried columns from the point it descends from, and a test of the payout form sets these
# values on the points of a scratch copy (``set_points``).
FRV_PAYOUT_POINTS = {
    16: {"birth_year": "1996", "smoker": "N"},
    17: {"rechnungszins": "0.0100"},
    20: {"annuitize_share": "0.5"},
    21: {"ret_shift_m": "-12", "ret_age_earliest": "62", "ret_age_latest": "72",
         "rf_guar_pp": "27.5", "rf_int": "0.0125", "rf_form": "guar_only",
         "annuity_freq": "quarterly", "annuity_timing": "arrears", "guarantee_period_m": "60",
         "annuity_term_m": "240", "annuity_esc_rate": "0.01",
         "annuity_death_form": "capital_less_annuity"},
}


# The values the Indexpolice's schema points stated in columns of the payout before a formula
# of the Indexpolice read them (docs/core.md, "The Indexpolice on the payout of the core"): the
# schema point now takes those carried columns from the point it descends from, and a test of
# the payout form sets these values on the points of a scratch copy (``set_points``).
INDEX_PAYOUT_POINTS = {
    16: {"birth_year": "1986", "smoker": "N"},
    21: {"ret_shift_m": "-12", "ret_age_earliest": "62", "ret_age_latest": "72",
         "rf_form": "guar_only", "annuity_freq": "quarterly", "annuity_timing": "arrears",
         "guarantee_period_m": "60", "annuity_term_m": "240", "annuity_esc_rate": "0.01",
         "annuity_death_form": "capital_less_annuity", "survivor_share": "0.6"},
}


# The values the Indexpolice's schema points stated in the columns of the Indexjahr and of its
# dates before a formula of the Indexpolice read them (docs/core.md, "The Indexjahr and the
# year begun of the Indexpolice"): point 16 issued in July with its main due date there, point
# 23 in the sixth month of an Indexjahr that begins in July; the schema points now take those
# carried columns from the points they descend from.
INDEX_YEAR_POINTS = {
    16: {"issue_month": "7", "main_due_month": "7"},
    23: {"index_month": "7", "index_m_elapsed_init": "5", "index_ytd_return_init": "0.03",
         "av_prem_ytd_pp_init": "600.0"},
}


# The values the Indexpolice's schema points stated in the guaranteed capital and the shadow
# account before a formula of the Indexpolice read them (docs/core.md, "The Indexjahr and the
# year begun of the Indexpolice", "The guaranteed capital at the valuation date"): the schema
# points now take those carried columns from the points they descend from.
INDEX_GUARANTEE_POINTS = {
    22: {"guar_capital_pp": "30000.0"},
    23: {"av_min_pp_init": "4500.0"},
}


# The values FRV's schema point 22 stated in the keys of the fund and of the allocation before
# a formula of FRV read them (docs/core.md, "The assets of an account: funds and indices"): the
# schema point now takes those carried columns from point 9, the point it descends from.
FRV_FUND_POINTS = {
    22: {"fund_id": "fonds_a", "fund_alloc_id": "mix_a"},
}


# The values the Indexpolice's schema point 23 stated in the columns of the election, of the
# second index and of the switch of the index before a formula of the Indexpolice read them
# (docs/core.md, "The assets of an account: funds and indices"): the schema point now takes
# those carried columns from point 10, the point it descends from.
INDEX_ASSET_POINTS = {
    23: {"elect_w_init": "0.5", "elect_step": "0.25", "index_id2": "houseidx_vol5",
         "index_share2": "0.4", "index_id_next": "eqidx_vol17", "index_switch_m": "49"},
}


def set_points(folder: Path, points: dict[int, dict[str, str]]) -> None:
    """Set columns of points in a scratch copy, as text, where they differ from the table."""
    for point_id, changes in points.items():
        columns, rows = read_points(folder)
        differ = {column: value for column, value in changes.items()
                  if rows[point_id][columns.index(column)] != value}
        if differ:
            edit_point(folder, point_id, **differ)


def read_points(folder: Path) -> tuple[list[str], dict[int, list[str]]]:
    """A model point table as text: its columns and ``{point_id: fields}``, in the file's
    order. No shipped table quotes a field."""
    lines = (folder / "model_point_table.csv").read_bytes().decode("ascii").split("\n")
    assert lines[-1] == "" and '"' not in "".join(lines)
    columns = lines[0].split(",")
    assert columns[0] == "point_id"
    return columns, {int(line.split(",", 1)[0]): line.split(",") for line in lines[1:-1]}


def write_points(folder: Path, columns: list[str], rows: dict[int, list[str]]) -> None:
    """Write a model point table of a scratch copy from its columns and fields."""
    lines = [",".join(columns)] + [",".join(fields) for fields in rows.values()]
    (folder / "model_point_table.csv").write_bytes(("\n".join(lines) + "\n").encode("ascii"))


def new_columns(product: str, columns: list[str]) -> list[str]:
    """The new columns of a product's table: every column but the two keys of the point and
    the columns of ``CARRIED_COLUMNS``."""
    return [column for column in columns
            if column not in ("point_id", "policy_id", *CARRIED_COLUMNS[product])]


def neutral_value(product: str, columns: list[str], rows: dict[int, list[str]], point_id: int,
                  column: str) -> str:
    """The neutral value of a new column on a schema point: the value of the point it
    descends from, which is the neutral value of the schema or the value derived for that
    point; for ``contract_id`` the point's own ``policy_id``, as on every other point."""
    if column == "contract_id":
        return rows[point_id][columns.index("policy_id")]
    return rows[SCHEMA_POINTS[product][point_id]][columns.index(column)]


def values_set(product: str, columns: list[str], rows: dict[int, list[str]],
               point_id: int) -> dict[str, str]:
    """The new columns in which a schema point carries a value that is not neutral, with it."""
    return {column: rows[point_id][columns.index(column)]
            for column in new_columns(product, columns)
            if rows[point_id][columns.index(column)]
            != neutral_value(product, columns, rows, point_id, column)}


# --------------------------------------------------------------------------- the runner's tests

# The product the files ``tests/test_runner_*.py`` run the runner on, and its number of points.
RUNNER_PRODUCT = "risikolebensversicherung"
RUNNER_FOLDER = ROOT / "products" / RUNNER_PRODUCT
RUNNER_POINTS = 24


def run_without_garbage_collection(folder: Path, monkeypatch):
    """Run ``folder`` with the collector off. Return the run's count and failures, the keys
    deleted from ``Projection`` in order, and the keys of the deleted items still alive."""
    import gc
    import importlib

    deleted, keys = {}, []

    def spy_on(cls):
        original = cls.__delitem__

        def spy(self, key):
            item = self._mx_itemspaces[key]
            deleted[id(item)] = (key, type(item))
            keys.append(key)
            del item
            original(self, key)

        monkeypatch.setattr(cls, "__delitem__", spy)

    import_module = importlib.import_module

    def spying_import(name, *args, **kwargs):
        module = import_module(name, *args, **kwargs)
        if name.startswith("_delib_export_"):
            spy_on(type(module.mx_model.Projection))
        return module

    monkeypatch.setattr(importlib, "import_module", spying_import)
    runner = load_runner()
    gc.collect()
    gc.disable()
    try:
        count, _checks, _sha, failures, _lines, _digests = runner.run_product(folder)
        survivors = [deleted[id(o)][0] for o in gc.get_objects()
                     if id(o) in deleted and type(o) is deleted[id(o)][1]]
    finally:
        gc.enable()
    return count, failures, keys, survivors


def exported_sources(path: Path) -> dict[str, bytes]:
    return {str(p.relative_to(path)): p.read_bytes() for p in sorted(path.rglob("*.py"))}


def counting_export(runner, monkeypatch) -> list:
    """Count the calls of ``mx.export_model``: one for a parallel export that succeeded,
    two when it fell back to the serial export."""
    calls = []
    export = runner.mx.export_model

    def counted(*args, **kwargs):
        calls.append(args)
        return export(*args, **kwargs)

    monkeypatch.setattr(runner.mx, "export_model", counted)
    return calls
