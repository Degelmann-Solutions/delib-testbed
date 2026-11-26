"""The core quota ``tools/core_quota.py`` and its lower bound (``docs/core.md``).

The tool runs once per product in separate processes started together in a session fixture,
each writing its figures with ``--json``; the tests read those figures and call the tool's
``below`` and ``report`` on them, with no second run.

- Every product's quota is at or above its bound, ``bound_for(product)``: ``LOWER_BOUND``
  (20 %, Moritz, 2026-10-28), BU its own at its measured quota (epic-night-run, variant c).
- A bound just above the lowest measured quota leaves a product below it; at each product's
  own bound none is.
- A quota exactly at the bound passes (``>=``).
- RLV's executed set holds ``model_point`` and ``result_cf``, both from the core.
- A bound above a measured quota makes the report exit 1 and name the product on stderr.
- The static usage scan ``core/param_usage.py`` reaches every executed ``Projection`` cell of
  every product (``Data`` cells are not compared, the quota does not count them).
- Every product has switched and executes cells of the table factory: the cells behind ``q``
  with the law ``makeham``, Pflege's with the law ``gompertz_force``, listed as
  ``tables.<cell>`` and counted as core beside the hooks of their ``Projection``. RLV, whose
  table depends on the life, executes no hook of the core: its hook and the cell that maps
  the smoker status to a role are product cells. BU's hook for
  its second role, ``mort_rate_dis_at_age``, is a product cell, and its tariff rates execute
  the core's unisex blend. RV, on the generational table, executes the trend cells of the
  factory too, the core's tariff rate on the unisex blend, ``omega_age``, the end age of its
  table, and the core's ``birth_year``; its ``horizon_age`` is a product cell. KLV executes
  the core's tariff rate on the unisex blend, which its premium and its reserves read, and
  no mortality cell of its own but the factor. FRV executes the core's tariff rate on the unisex blend below its
  *Risikobeitrag* and, of its own mortality cells, the factor and the two linear monthly
  rates. Basis, the second reader of the generational table, executes its trend cells, the
  core's best estimate on the own sex, ``omega_age`` and ``birth_year``, and no tariff rate
  from the table; its ``horizon_age`` and ``mort_be_factor`` are product cells.
  Riester, whose main role is a period table and whose second role the generational one,
  executes the trend cells, the core's best estimate of the accumulation on the own sex, its
  ``mort_rate_table`` and ``birth_year`` and the unisex blend of its annuity factor; its
  ``omega_age``, the payout hook ``annuity_mort_rate``, ``mort_rate`` and
  ``mort_be_factor`` are product cells, its ``omega_age`` on the table of its second role.
  Sofort, with two lives on the generational table, executes its trend cells, the core's
  ``mort_table_name``, ``omega_age`` and unisex blend; its hook ``mort_rate_gen``, the
  trend term ``mort_be_trend``, ``mort_be_factor``, ``birth_year`` and the
  per-life rates are product cells, and the core's ``mort_rate_table`` and
  ``mort_rate_at_age`` do not run.
  Pflege, whose care grades select their tables, executes the core's best estimate of an
  active life on the own sex, ``omega_age`` and the unisex blend; the cell that maps a
  state to its table, ``mort_table_grade``, the rate and force of a grade, the blend of a
  state's table rates and the two tariff death rates are product cells.
- A scratch copy of Index on a fixture table executes the same cells with the fixture law in
  place of ``makeham``; one with a ``mort_rate_at_age`` of its own and no choice executes
  neither the factory's cells nor the hooks, and its override counts as a product cell.
"""
from __future__ import annotations

import json
import subprocess
import sys

import modelx as mx
import pytest

from helpers import ROOT, TOOLS_DIR, load_tool, param_usage
from test_tables import SWITCHED, switched_copy, unswitched_copy

TOOL = TOOLS_DIR / "core_quota.py"
PRODUCTS = sorted(p.name for p in (ROOT / "products").iterdir() if p.is_dir())


core_quota = load_tool("core_quota", TOOL)


@pytest.fixture(scope="session")
def quotas(tmp_path_factory):
    """Every product's figures, from one ``core_quota.py <product> --json`` run each."""
    tmp_path = tmp_path_factory.mktemp("core_quota")
    processes = {
        product: subprocess.Popen(
            [sys.executable, str(TOOL), product, "--json", str(tmp_path / f"{product}.json")],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for product in PRODUCTS}
    figures = {}
    for product, process in processes.items():
        stdout, stderr = process.communicate(timeout=900)
        assert process.returncode in (0, 1), f"{product}: exit {process.returncode}\n{stderr}"
        written = tmp_path / f"{product}.json"
        assert written.is_file(), f"{product}: no --json output, exit {process.returncode}\n{stderr}"
        figures.update(json.loads(written.read_text(encoding="utf-8")))
        assert stdout.startswith(f"{product}: executed "), stdout
    return figures


def test_the_lower_bound_is_twenty_percent():
    assert core_quota.LOWER_BOUND == 0.20


def test_only_bu_has_its_own_bound_at_its_measured_quota():
    assert core_quota.PRODUCT_BOUNDS == {"berufsunfaehigkeit": 28 / 148}
    assert core_quota.bound_for("berufsunfaehigkeit") == 28 / 148
    assert core_quota.bound_for("risikolebensversicherung") == core_quota.LOWER_BOUND


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_product_is_at_or_above_the_lower_bound(product, quotas):
    figures = quotas[product]
    assert figures["executed"] == len(figures["executed_cells"]) > 0
    assert figures["core"] == len(figures["core_cells"])
    assert set(figures["core_cells"]) <= set(figures["executed_cells"])
    assert figures["quota"] == figures["core"] / figures["executed"]
    assert figures["quota"] >= core_quota.bound_for(product), (
        f"{product}: {figures['core']} of {figures['executed']} = {figures['quota']:.4f}")


def test_a_bound_above_the_lowest_quota_leaves_a_product_below(quotas):
    lowest = min(figures["quota"] for figures in quotas.values())
    assert core_quota.below(quotas, lowest + 0.001)
    assert core_quota.below(quotas) == []


def test_a_quota_exactly_at_the_bound_passes():
    at_bound = {"product": {"executed": 140, "core": 28, "quota": 28 / 140}}
    assert at_bound["product"]["quota"] == core_quota.LOWER_BOUND
    assert core_quota.below(at_bound, core_quota.LOWER_BOUND) == []


def test_rlv_executes_model_point_and_result_cf_from_the_core(quotas):
    figures = quotas["risikolebensversicherung"]
    for name in ("model_point", "result_cf"):
        assert name in figures["executed_cells"]
        assert name in figures["core_cells"]


def test_a_bound_above_a_quota_exits_1_and_names_the_product(quotas, capsys):
    product = min(quotas, key=lambda name: quotas[name]["quota"])
    bound = quotas[product]["quota"] + 0.001
    assert core_quota.report(quotas, bound) == 1
    out, err = capsys.readouterr()
    assert len(out.splitlines()) == len(quotas)
    assert f"BELOW {bound:g}: {core_quota.line(product, quotas[product])}" in err.splitlines()
    assert core_quota.report(quotas) == 0
    _out, err = capsys.readouterr()
    assert err == ""


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_usage_scan_reaches_every_executed_cell(product, quotas):
    """Every ``Projection`` cell a run executes is reachable in the static usage scan; the
    ``Data`` cells are not compared, since the core quota does not record them."""
    folder = ROOT / "products" / product
    model_dir = next(p for p in sorted(folder.iterdir())
                     if p.is_dir() and (p / "_system.json").is_file())
    model = mx.read_model(model_dir)
    try:
        reachable = param_usage.scan(model).reachable
    finally:
        model.close()
    executed = {name for name in quotas[product]["executed_cells"]
                if not name.startswith(core_quota.TABLES_PREFIX)}
    assert executed
    assert sorted(executed - reachable) == []


# What a product switched to the factory executes for a period table without selection: the
# cells of the factory behind ``q`` (the law apart) and the core's hooks in ``Projection``, the
# read of the main role's table, the read of a table it hands the main role's name to, and the
# keyed access of the main role, which gives the table of the item ``mort_table`` where the
# product has no ``param_table_keys.csv``.
FACTORY_CELLS = {"tables." + name for name in (
    "definitions", "definition", "parameter", "first_age", "end_age", "select_factors",
    "base_rate", "q")}
FACTORY_HOOKS = {"mort_table_name", "mort_rate_table", "mort_rate_table_of",
                 "mort_table_access", "table_access"}
# The read of the model point's birth year, the core's cell: executed where the table of the
# main role is generational or the product hands it to a table of its own, and nowhere else.
BIRTH_YEAR = "birth_year"


@pytest.mark.parametrize("product", PRODUCTS)
def test_only_a_switched_product_executes_cells_of_the_table_factory(product, quotas):
    figures = quotas[product]
    executed = {name for name in figures["executed_cells"] if "." in name}
    assert product in SWITCHED
    trend = {"tables.base_year", "tables.trend", "tables.trend_linear"}
    if product == "pflegerentenversicherung":
        # its tables are on the law ``gompertz_force``; the best estimate of an active life is
        # the core's on the own sex, the grades read their tables through a cell of its own
        assert executed == FACTORY_CELLS | {"tables.gompertz_force"}
        assert executed <= set(figures["core_cells"])
        assert FACTORY_HOOKS | {"mort_rate_at_age", "mort_rate_base", "mort_rate",
                                "mort_be_factor", "mort_be_trend", "omega_age",
                                "unisex_blend", "unisex_mix_male", "sex"} <= set(
            figures["core_cells"])
        own = {"horizon_age", "mort_table_grade", "mort_rate_care",
               "mort_force_care", "tar_mort_rate_blend", "mort_rate_tariff",
               "tar_mort_rate_care"}
        assert own <= set(figures["executed_cells"])
        assert not own & set(figures["core_cells"])
        assert not {"mort_rate_tariff_at_age", "mort_rate_tariff_base",
                    "mort_load_tariff"} & set(figures["executed_cells"])
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if "mort" in name) == [
            "mort_actv_load_first", "mort_care_load_first", "mort_force", "mort_force_care",
            "mort_rate_care", "mort_rate_tariff", "mort_table_grade", "tar_mort_rate_blend",
            "tar_mort_rate_care"]
        assert BIRTH_YEAR not in figures["executed_cells"]
        assert (figures["executed"], figures["core"]) == (181, 87)
        return
    if product == "sofortrente":
        # two lives on the generational table through a hook of its own, the main role named
        # by the core's ``mort_table_name``, the end age the core's ``omega_age``, the
        # tariff rate the core's unisex blend; the trend term reads the factory's trend
        assert executed == FACTORY_CELLS | {"tables.makeham"} | trend
        assert executed <= set(figures["core_cells"])
        assert {"mort_table_name", "omega_age", "unisex_blend",
                "unisex_mix_male"} <= set(figures["core_cells"])
        own = {"birth_year", "horizon_mths", "mort_rate_gen", "mort_be_trend",
               "mort_be_factor", "mort_rate", "mort_rate_mth", "mort_rate_tariff",
               "mort_rate_tariff_mth"}
        assert own <= set(figures["executed_cells"])
        assert not own & set(figures["core_cells"])
        assert not {"mort_rate_table", "mort_rate_at_age", "mort_rate_base",
                    "mort_rate_tariff_at_age"} & set(figures["executed_cells"])
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if "mort" in name) == [
            "mort_be_factor", "mort_be_trend", "mort_rate", "mort_rate_gen", "mort_rate_mth",
            "mort_rate_tariff", "mort_rate_tariff_mth"]
        assert (figures["executed"], figures["core"]) == (139, 67)
        return
    if product == "riester_rente":
        # two roles on two kinds of table: the period table of the accumulation through the
        # core's hooks but its own read without a birth year, the generational table of the
        # payout through a hook of its own; the annuity factor on the core's unisex blend
        assert executed == FACTORY_CELLS | {"tables.makeham"} | trend
        assert executed <= set(figures["core_cells"])
        assert {"mort_table_name", "mort_rate_at_age", "mort_rate_base", "mort_rate_mth",
                "unisex_blend", "unisex_mix_male", "sex"} <= set(figures["core_cells"])
        assert {"mort_rate_table", BIRTH_YEAR} <= set(figures["core_cells"])
        own = {"annuity_mort_rate", "mort_rate",
               "mort_be_factor", "omega_age", "horizon_age", "ann_factor"}
        assert own <= set(figures["executed_cells"])
        assert not own & set(figures["core_cells"])
        assert not {"mort_rate_tariff", "mort_rate_tariff_at_age", "calendar_year",
                    "issue_year"} & set(figures["executed_cells"])
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if "mort" in name) == [
            "annuity_mort_rate", "mort_be_factor", "mort_rate"]
        assert (figures["executed"], figures["core"]) == (223, 116)
        return
    if product == "risikolebensversicherung":
        # its table depends on the life: the hook on the factory and the cell that maps the
        # smoker status to a role are its own, no hook of the core runs, and of the core's
        # mortality derivation it executes the unisex blend and the tariff rate; its hook of
        # the core's reserve reads the core's annual tariff
        assert executed == FACTORY_CELLS | {"tables.makeham"}
        assert executed <= set(figures["core_cells"])
        assert not (FACTORY_HOOKS | {BIRTH_YEAR}) & set(figures["executed_cells"])
        assert {"unisex_blend", "unisex_mix_male", "mort_rate_tariff", "mort_rate_mth",
                "pols_tariff"} <= set(figures["core_cells"])
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if "mort" in name) == [
            "mort_be_factor", "mort_load_tariff", "mort_rate", "mort_rate_at_age",
            "mort_rate_base", "mort_rate_blend", "mort_rate_tariff_base", "mort_table_smoker",
            "res_mort_mth"]
        assert (figures["executed"], figures["core"]) == (179, 118)
        return
    # the shipped tables are on the law ``makeham``, the select and the generational one too;
    # the generational one brings its base year and its trend
    generational = product in ("basisrente", "klassische_rentenversicherung")
    assert executed == FACTORY_CELLS | {"tables.makeham"} | (trend if generational else set())
    assert executed <= set(figures["core_cells"])
    assert FACTORY_HOOKS | {"mort_rate_at_age"} <= set(figures["executed_cells"])
    # the birth year is the core's read of the column, executed for a generational table alone
    assert FACTORY_HOOKS | {"mort_rate_at_age"} <= set(figures["core_cells"])
    assert (BIRTH_YEAR in figures["executed_cells"]) == generational
    assert (BIRTH_YEAR in figures["core_cells"]) == generational
    # the best-estimate factor is a product cell, in Index the one mortality cell of its own
    assert "mort_be_factor" in figures["executed_cells"]
    assert "mort_be_factor" not in figures["core_cells"]
    blend = {"mort_rate_tariff_at_age", "mort_tariff_unisex", "unisex_blend", "unisex_mix_male"}
    if product == "berufsunfaehigkeit":
        # the hook of the second role is BU's, the unisex blend of its tariff rates the core's
        assert "mort_rate_dis_at_age" in figures["executed_cells"]
        assert "mort_rate_dis_at_age" not in figures["core_cells"]
        assert blend <= set(figures["core_cells"])
        assert (figures["executed"], figures["core"]) == (205, 82)
    elif product == "basisrente":
        # no tariff rate from the table: the best estimate on the own sex is the core's, the
        # end age the table's; the horizon and the factor are its own cells, and nothing but
        # the tests reads the issue year since the birth year is the point's column
        assert {"omega_age", "mort_rate_at_age", "mort_rate_base", "mort_be_trend",
                "mort_rate", "mort_rate_mth", "sex"} <= set(figures["core_cells"])
        assert not blend & set(figures["executed_cells"])
        assert not {"mort_rate_tariff", "mort_rate_tariff_base",
                    "mort_load_tariff"} & set(figures["executed_cells"])
        assert "horizon_age" in figures["executed_cells"]
        assert "horizon_age" not in figures["core_cells"]
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if name.startswith("mort")) == ["mort_be_factor"]
        assert not {"calendar_year", "issue_year"} & set(figures["executed_cells"])
        assert (figures["executed"], figures["core"]) == (165, 96)
    elif generational:
        # the tariff rate is the core's, on the unisex blend, and the end age the table's
        tariff = {"mort_rate_tariff", "mort_rate_tariff_base", "mort_load_tariff"}
        assert blend | tariff | {"omega_age", "mort_rate_base"} <= set(
            figures["core_cells"])
        assert "horizon_age" in figures["executed_cells"]
        assert "horizon_age" not in figures["core_cells"]
        assert "improve_rate" not in figures["executed_cells"]
        assert (figures["executed"], figures["core"]) == (231, 126)
    elif product == "kapitallebensversicherung":
        # the tariff rate that prices and reserves is the core's, on the unisex blend; of
        # its own mortality cells only the factor is left, beside the hook of the core's
        # reserve that reads the core's annual tariff
        tariff = {"mort_rate_tariff", "mort_rate_tariff_base", "mort_load_tariff"}
        assert blend | tariff | {"mort_rate_base", "mort_rate", "pols_tariff",
                                 "res_mort_tariff_mth"} <= set(figures["core_cells"])
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if "mort" in name) == ["mort_be_factor", "res_mort_mth"]
        assert "cost_id" not in figures["executed_cells"]   # went with its cost table
        assert (figures["executed"], figures["core"]) == (245, 147)
    elif product == "fondsgebundene_rentenversicherung":
        # the tariff rate below the Risikobeitrag is the core's, on the unisex blend, and the
        # base of the best estimate the core's, on the own sex; its own mortality cells are
        # the factor and the linear monthly split of both rates
        tariff = {"mort_rate_tariff", "mort_rate_tariff_base", "mort_load_tariff"}
        assert blend | tariff | {"mort_rate_base", "mort_rate", "sex"} <= set(
            figures["core_cells"])
        assert sorted(name for name in set(figures["executed_cells"]) - set(figures["core_cells"])
                      if "mort" in name) == ["mort_be_factor", "mort_rate_mth",
                                             "mort_rate_tariff_mth"]
        assert (figures["executed"], figures["core"]) == (203, 94)
    else:
        assert not blend & set(figures["executed_cells"])


def test_a_copy_on_a_fixture_table_executes_the_fixture_law(tmp_path, quotas):
    """Index on a period fixture table in place of its shipped choice: the same executed
    cells, the fixture law for ``makeham``."""
    shipped = quotas["indexpolice"]
    figures = core_quota.measure(switched_copy(tmp_path, "period_fixture"))
    swap = lambda cells: (set(cells) - {"tables.makeham"}) | {"tables.law_fixture"}  # noqa: E731
    assert {name for name in figures["executed_cells"] if "." in name} == (
        FACTORY_CELLS | {"tables.law_fixture"})
    assert set(figures["executed_cells"]) == swap(shipped["executed_cells"])
    assert set(figures["core_cells"]) == swap(shipped["core_cells"])
    assert (figures["executed"], figures["core"]) == (shipped["executed"], shipped["core"])
    assert figures["quota"] == figures["core"] / figures["executed"] == shipped["quota"]


def test_the_executed_cells_of_the_table_factory_count_as_core(tmp_path, quotas):
    """Index against a copy with a ``mort_rate_at_age`` of its own and no choice: in the
    copy the override is an executed product cell; in Index the core's hooks and the
    factory's cells are executed in its place, all core."""
    shipped = quotas["indexpolice"]
    figures = core_quota.measure(unswitched_copy(tmp_path))
    tables = FACTORY_CELLS | {"tables.makeham"}
    assert not [name for name in figures["executed_cells"] if "." in name]
    assert set(shipped["executed_cells"]) == set(figures["executed_cells"]) | tables | FACTORY_HOOKS
    assert set(shipped["core_cells"]) == (set(figures["core_cells"]) | tables | FACTORY_HOOKS
                                          | {"mort_rate_at_age"})
    assert "mort_rate_at_age" in figures["executed_cells"]
    assert "mort_rate_at_age" not in figures["core_cells"]
    assert shipped["executed"] == figures["executed"] + len(tables) + len(FACTORY_HOOKS)
    assert shipped["core"] == figures["core"] + len(tables) + len(FACTORY_HOOKS) + 1
    assert shipped["quota"] == shipped["core"] / shipped["executed"]
