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
- Every product's figures are well defined: as many executed cells as it names, more than
  none, its core cells among them, and the quota their ratio, at most 1.
- Every product has switched and executes cells of the table factory: the cells behind ``q``
  and the law of a table it chooses (``makeham``, Pflege's ``gompertz_force``), the base year
  and the trend beside it for a generational table alone, each a cell of the factory, listed
  as ``tables.<cell>`` and counted as core. A cell of its ``Projection`` is counted as core
  exactly where the product derives it from the core (``_is_derived()``), an override and a
  product-only cell as the product's, so a rule that overrides a core cell moves the quota
  and no list here.
- A scratch copy of Index on a fixture table as its main role executes the same cells with
  the cells of the fixture's law in place of those of the shipped main role's table, beside
  the cells of the tables it keeps, its annuity role's and those of its file of keys; one with
  a ``mort_rate_at_age`` of its own, no choice and no file of keys executes neither the
  factory's cells nor the hooks nor the keyed access of a life, and its override counts as a
  product cell.
"""
from __future__ import annotations

import json
import subprocess
import sys

import modelx as mx
import pytest

from helpers import ROOT, TOOLS_DIR, keyed_table_choices, load_tool, param_usage
from test_tables import (FIXTURE_DEFINITIONS, INDEX_KEPT_TABLES, SHIPPED_TABLES, SWITCHED,
                         switched_copy, unswitched_copy)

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
    assert 0.0 < figures["quota"] <= 1.0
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


# What a product switched to the factory executes for any table: the cells of the factory
# behind ``q``, the law apart; and the core's hooks in ``Projection`` that read the main role's
# table, the keyed access of the main role among them and its age shift by year of birth, for
# a product that reads it through them.
FACTORY_CELLS = {"tables." + name for name in (
    "definitions", "definition", "parameter", "first_age", "end_age", "select_factors",
    "base_rate", "q")}
FACTORY_HOOKS = {"mort_table_name", "mort_rate_table", "mort_rate_table_of",
                 "mort_table_access", "table_access", "age_shift_at"}
# The cells a generational table reads beside its law: its base year and its trend.
TREND_CELLS = {"tables.base_year", "tables.trend"}


def law_cells(names) -> set[str]:
    """The cells of the factory the tables ``names`` execute beside ``FACTORY_CELLS``: the
    law of each, and for a generational table its trend, its base year and the trend's
    cell."""
    definitions = {**SHIPPED_TABLES, **FIXTURE_DEFINITIONS}
    cells = set()
    for name in names:
        law, trend, _names = definitions[name]
        cells.add(core_quota.TABLES_PREFIX + law)
        if trend not in (None, "None"):
            cells |= {core_quota.TABLES_PREFIX + trend} | TREND_CELLS
    return cells


# The tables the Indexpolice reads: the two roles of its tariff-type file, the main role's
# before Rentenbeginn and the annuity role's from it, and those its file of keys names for a
# generation.
INDEX_TABLES = (set(SWITCHED["indexpolice"].values())
                | keyed_table_choices(ROOT / "products" / "indexpolice"))


def model_of(product: str):
    folder = ROOT / "products" / product
    return mx.read_model(next(p for p in sorted(folder.iterdir())
                              if p.is_dir() and (p / "_system.json").is_file()))


@pytest.mark.parametrize("product", PRODUCTS)
def test_only_a_switched_product_executes_cells_of_the_table_factory(product, quotas):
    """Every product has switched: it executes the cells of the factory behind ``q`` and the
    law of a table it chooses, each a cell of the factory and counted as core; a cell of its
    ``Projection`` counts as core exactly where the product derives it from the core, an
    override and a product-only cell as the product's."""
    figures = quotas[product]
    executed, core = set(figures["executed_cells"]), set(figures["core_cells"])
    assert product in SWITCHED
    tables = {name for name in executed if name.startswith(core_quota.TABLES_PREFIX)}
    model = model_of(product)
    try:
        factory = {core_quota.TABLES_PREFIX + name for name in model.CoreTables.cells}
        laws = {core_quota.TABLES_PREFIX + cell for law, trend, _names in SHIPPED_TABLES.values()
                for cell in (law, trend) if cell is not None}
        assert FACTORY_CELLS <= tables <= factory
        assert tables <= core
        assert tables - FACTORY_CELLS <= laws | TREND_CELLS
        assert (tables - FACTORY_CELLS) & laws
        # a generational table brings its base year and its trend, a period table neither
        assert bool(tables & TREND_CELLS) == bool(tables & {
            core_quota.TABLES_PREFIX + trend for _law, trend, _names in SHIPPED_TABLES.values()
            if trend is not None})
        static = model.Projection.cells
        own = executed - tables
        assert own <= set(static)
        assert core - tables == {name for name in own if static[name]._is_derived()}
        # a hook that reads the factory and runs is the core's unless the product overrides it
        for hook in FACTORY_HOOKS & own:
            assert (hook in core) == static[hook]._is_derived(), hook
    finally:
        model.close()


def test_a_copy_on_a_fixture_table_executes_the_fixture_law(tmp_path, quotas):
    """Index on a period fixture table in place of its shipped choice of the main role: the
    same executed cells, the cells of the fixture's law for those of the tables Index reads,
    beside the cells of the tables the copy keeps, the annuity role's and those of the file
    of keys (``INDEX_KEPT_TABLES``)."""
    shipped = quotas["indexpolice"]
    figures = core_quota.measure(switched_copy(tmp_path, "period_fixture"))
    assert INDEX_KEPT_TABLES == INDEX_TABLES - {SWITCHED["indexpolice"]["mort_table"]}
    read = {"period_fixture"} | INDEX_KEPT_TABLES
    assert "tables.law_fixture" in law_cells(read)
    swap = lambda cells: (set(cells) - law_cells(INDEX_TABLES)) | law_cells(read)  # noqa: E731
    assert {name for name in figures["executed_cells"] if "." in name} == (
        FACTORY_CELLS | law_cells(read))
    assert set(figures["executed_cells"]) == swap(shipped["executed_cells"])
    assert set(figures["core_cells"]) == swap(shipped["core_cells"])
    assert (figures["executed"], figures["core"]) == (
        len(swap(shipped["executed_cells"])), len(swap(shipped["core_cells"])))
    assert figures["quota"] == figures["core"] / figures["executed"]


# The core cells of the annuity role that the Indexpolice's payout executes behind the end age,
# the rates and the accesses of the role, which the copy without a choice replaces by its own:
# the role's table and access, the access at a generation of the current Rentenfaktor and the
# unisex blend of its first-order rates.
PAYOUT_ROLE_CELLS = {"annuity_mort_table_name", "annuity_role_led", "annuity_mort_access",
                     "age_shift_of", "birth_year", "mort_tariff_unisex", "param_at", "smoker_key",
                     "table_access_at", "unisex_blend", "unisex_mix_male"}

# The core's keyed access of a life, which reads the rows of the file of keys: executed where
# the product has the file (the rule of 2026-12-03 that keys the main role of the generation
# 2007), not in the copy without it.
KEYED_ACCESS_CELLS = {"table_access_of"}

# The cells of PAYOUT_ROLE_CELLS the Indexpolice overrides, executed as its own and so not
# counted as core: ``mort_tariff_unisex``, read for the point since the rule of 2026-11-30 that
# prices the generations 2007 and 2012 on the insured's own sex.
INDEX_ROLE_OVERRIDES = {"mort_tariff_unisex"}


def test_the_executed_cells_of_the_table_factory_count_as_core(tmp_path, quotas):
    """Index against a copy with a ``mort_rate_at_age`` of its own, no choice and no file of
    keys: in the copy the override is an executed product cell; in Index the core's hooks,
    the keyed access of a life and the factory's cells of the tables it reads are executed in
    its place, all core but the cells of the annuity role Index overrides,
    ``INDEX_ROLE_OVERRIDES``, which count as its own."""
    shipped = quotas["indexpolice"]
    figures = core_quota.measure(unswitched_copy(tmp_path))
    # the copy's payout reads an end age and a rate of its own in place of the annuity role
    # and the reserve of the accumulation a first-order rate of its own in place of the core's
    # rate of the main role's table on the bases of a purpose
    own = {"mort_rate_at_age", "annuity_omega_age", "annuity_mort_rate_table",
           "annuity_mort_access_basis", "annuity_mort_access_gen", "annuity_mort_rate_of",
           "mort_rate_tariff_at_age"}
    assert keyed_table_choices(ROOT / "products" / "indexpolice")
    tables = (FACTORY_CELLS | law_cells(INDEX_TABLES) | PAYOUT_ROLE_CELLS
              | {"mort_rate_table_basis"} | KEYED_ACCESS_CELLS)
    # a cell of the role the Indexpolice overrides is executed in its place, but as its own
    model = model_of("indexpolice")
    try:
        static = model.Projection.cells
        assert {name for name in PAYOUT_ROLE_CELLS
                if not static[name]._is_derived()} == INDEX_ROLE_OVERRIDES
        assert all(static[name]._is_derived() for name in KEYED_ACCESS_CELLS)
    finally:
        model.close()
    core_tables = tables - INDEX_ROLE_OVERRIDES
    assert not [name for name in figures["executed_cells"] if "." in name]
    assert set(shipped["executed_cells"]) == set(figures["executed_cells"]) | tables | FACTORY_HOOKS
    assert set(shipped["core_cells"]) == (set(figures["core_cells"]) | core_tables | FACTORY_HOOKS
                                          | own)
    assert not INDEX_ROLE_OVERRIDES & set(shipped["core_cells"])
    assert own <= set(figures["executed_cells"])
    assert not own & set(figures["core_cells"])
    assert shipped["executed"] == figures["executed"] + len(tables) + len(FACTORY_HOOKS)
    assert shipped["core"] == (figures["core"] + len(core_tables) + len(FACTORY_HOOKS)
                               + len(own))
    assert shipped["quota"] == shipped["core"] / shipped["executed"]
