"""The table factory's choice is the only path from a table value to a result.

For each table of the factory's ``definitions()`` the probe scales one value of it by 1.01 in
a scratch copy of ``core/`` and ``products/``, runs all ten products on the copy with the
runner, concurrently as ``tests/test_baseline.py`` does, and compares each run's recipe hash
with the hash of a run of the same product as shipped, taken once per session: exactly the
products whose tariffs choose the table, read off the ``*_table`` items of their layer files,
leave the hash of the shipped run; every other product keeps it, with all checks true. A
product that chooses the table only in a file that keys the choice (``param_keyed.csv``,
``param_basis.csv``, ``param_table_keys.csv``) reads it on the points of its keys alone and
may keep the hash or leave it; a table needs a chooser of either kind. So may a product whose
layer file chooses the table for an item that a file of keys gives other tables too: its
layer's choice is then the table of the keys no row names, and a shipped point need not
carry one of them.

The value scaled is the table's ``m_b``, the scale of the age term of the male rates in both
laws, ``makeham`` (``a + b c^x``) and ``gompertz_force`` (``1 - exp(-b c^x)``): every table
has it, it acts at every age of the table, and every chooser reads male rates on its
shipped points, on a male point's own sex or in the unisex blend of a tariff rate.

The copy holds ``core/`` and ``products/`` side by side, so the products' relative core
symlinks (``../../../core/Core/...``) resolve into the copy and the real
``core/Core/Data/param_tables.csv`` is never touched.
"""
from __future__ import annotations

import csv
import shutil
import subprocess
import sys
from pathlib import Path

import modelx as mx
import pytest

from helpers import (CORE_DIR, KEYED_CHOICE_FILES, MODELS, PRODUCTS_DIR, ROOT, RUNNER,
                     keyed_table_choices, parse_output, table_choices)

TABLES_FILE = CORE_DIR / "Core" / "Data" / "param_tables.csv"
SCALED = "m_b"
FACTOR = 1.01


def table_names() -> list[str]:
    model = mx.read_model(CORE_DIR / "Core", name="TableProbeCore")
    try:
        return list(model.Tables.definitions())
    finally:
        model.close()


TABLES = table_names()


def choosers(table: str) -> set[str]:
    return {product for product in MODELS
            if table in table_choices(PRODUCTS_DIR / product).values()}


def keyed_items(folder: Path) -> set[str]:
    """The choice items a product folder gives a table for some points only, in a file that
    keys the choice."""
    found = set()
    for name in KEYED_CHOICE_FILES:
        if (folder / name).is_file():
            with (folder / name).open(encoding="utf-8", newline="") as handle:
                found |= {row["item"] for row in csv.DictReader(handle)
                          if row["item"].endswith("_table") and row["value"]}
    return found


def keyed_choosers(table: str) -> set[str]:
    """The products that read the table on the points of some keys alone: those that choose
    it in a file that keys the choice and not in their layer files, and those whose layer
    files choose it for an item that a file of keys gives other tables too."""
    keyed = {product for product in MODELS
             if table in keyed_table_choices(PRODUCTS_DIR / product)} - choosers(table)
    fallback = {product for product in choosers(table)
                if {item for item, value in table_choices(PRODUCTS_DIR / product).items()
                    if value == table} <= keyed_items(PRODUCTS_DIR / product)}
    return keyed | fallback


def probe_copy(tmp_path: Path, table: str) -> Path:
    """``core/`` and ``products/`` copied side by side, the table's ``m_b`` scaled in the copy."""
    ignore = shutil.ignore_patterns("__pycache__")
    shutil.copytree(CORE_DIR, tmp_path / "core", ignore=ignore)
    shutil.copytree(PRODUCTS_DIR, tmp_path / "products", symlinks=True, ignore=ignore)
    path = tmp_path / "core" / "Core" / "Data" / "param_tables.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    item = f"{table}_{SCALED}"
    hits = [row for row in rows if row[0] == item]
    assert len(hits) == 1, item
    hits[0][1] = repr(float(hits[0][1]) * FACTOR)
    with path.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, lineterminator="\n").writerows(rows)
    return tmp_path / "products"


def test_every_table_has_a_chooser_and_the_copy_resolves_into_itself(tmp_path):
    assert TABLES and all(choosers(table) | keyed_choosers(table) for table in TABLES)
    products = probe_copy(tmp_path, TABLES[0])
    for product in MODELS:
        for link in (products / product).glob("*/Core*"):
            assert link.is_symlink(), link
            assert link.resolve().is_relative_to(tmp_path / "core"), link
    assert TABLES_FILE.read_bytes() != (
        tmp_path / "core" / "Core" / "Data" / "param_tables.csv").read_bytes()


def run_all(products: Path, cwd: Path) -> tuple[dict, dict]:
    """The ten products under ``products`` run concurrently: ``{product: (hash, checks)}`` of
    the runs that exit 0 and ``{product: stderr tail}`` of the others."""
    processes = {
        product: subprocess.Popen(
            [sys.executable, str(RUNNER), str(products / product)],
            cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for product in MODELS}
    hashes, failed = {}, {}
    for product, process in processes.items():
        stdout, stderr = process.communicate(timeout=900)
        output = parse_output(stdout)
        if process.returncode != 0:
            failed[product] = stderr[-2000:]
            continue
        hashes[product] = (output["sha256"], output["checks"])
    return hashes, failed


@pytest.fixture(scope="session")
def shipped():
    """The hash of every product as shipped, with all checks true: the run the probes are
    compared with."""
    hashes, failed = run_all(PRODUCTS_DIR, ROOT)
    assert not failed, failed
    assert all(checks == "all true" for _hash, checks in hashes.values()), hashes
    return {product: sha256 for product, (sha256, _checks) in hashes.items()}


@pytest.mark.parametrize("table", TABLES)
def test_a_table_value_moves_exactly_the_results_of_its_choosers(tmp_path, table, shipped):
    before = TABLES_FILE.read_bytes()
    products = probe_copy(tmp_path, table)
    hashes, failed = run_all(products, tmp_path)
    assert TABLES_FILE.read_bytes() == before
    assert not failed, failed
    keyed = keyed_choosers(table)
    chosen = choosers(table) - keyed
    assert chosen | keyed
    unmoved = sorted(product for product in chosen if hashes[product][0] == shipped[product])
    moved = sorted(product for product in set(MODELS) - chosen - keyed
                   if hashes[product] != (shipped[product], "all true"))
    assert (unmoved, moved) == ([], []), table
