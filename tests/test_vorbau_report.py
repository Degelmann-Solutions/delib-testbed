"""The closing build report ``docs/vorbau.md`` against the schema files and the written frames.

The report lists every column of the model points once: the common columns in the order of
``core/Core/Data/schema_columns.csv``, the columns of a class under their product in the order
of the product's ``schema_columns.csv``. Name, kind, type, range, value list and neutral value
of a row are data of the schema files; this file holds the rows to them, so that the report
and the data cannot drift apart:

- every common column has its row, in the schema's order, with the kind, the type and range
  and the neutral value the files give, the neutral values of the classes
  (``schema_neutral.csv``) included;
- every column of a class has its row under its product;
- the rows count 201 common columns, 176 of a class and 377 in all, as the report says;
- every row gives a reason and an entry for the conditions to other columns;
- the table of the value lists of a class gives the lists of the products' files;
- the rows of the result columns are, per product, the columns of the file the product
  writes (``conftest.runs``), in its order: the columns before the build, then the columns
  stage A4 added and the columns a rule of phase B added, the latter behind the former or
  where the block placed them, each naming its commit, or the block of the report whose
  heading stands there, where a block of the form added the column.

Reason and conditions of a row are prose of the report and are not checked beyond their
presence. No result value is read: of a written file only the header.
"""
from __future__ import annotations

import csv
import re

import pytest

from helpers import CORE_MODEL, MODELS, PRODUCTS_DIR, ROOT

REPORT = ROOT / "docs" / "vorbau.md"
PRODUCTS = sorted(MODELS)
# The report's names of the products, in the order of the schema.
SHORT = {
    "kapitallebensversicherung": "KLV", "basisrente": "Basis", "riester_rente": "Riester",
    "klassische_rentenversicherung": "RV", "fondsgebundene_rentenversicherung": "FRV",
    "indexpolice": "Index", "sofortrente": "Sofort", "risikolebensversicherung": "RLV",
    "berufsunfaehigkeit": "BU", "pflegerentenversicherung": "Pflege"}
KIND = {"key": "key", "contract": "contract datum", "state": "in-force value",
        "event": "agreed event", "status": "status"}
OWN_COLUMNS = {"KLV": 4, "Basis": 16, "Riester": 24, "RV": 9, "FRV": 13, "Index": 20,
               "Sofort": 7, "RLV": 20, "BU": 34, "Pflege": 29}


def read_csv(path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read_lists(path) -> dict[str, list[str]]:
    lists: dict[str, list[str]] = {}
    for row in read_csv(path):
        lists.setdefault(row["list"], []).append(row["value"])
    return lists


CORE_COLUMNS = read_csv(CORE_MODEL / "Data" / "schema_columns.csv")
CORE_LISTS = read_lists(CORE_MODEL / "Data" / "schema_values.csv")
CLASS_COLUMNS = {p: read_csv(PRODUCTS_DIR / p / "schema_columns.csv") for p in PRODUCTS}
CLASS_LISTS = {p: read_lists(PRODUCTS_DIR / p / "schema_values.csv") for p in PRODUCTS}
CLASS_NEUTRAL = {p: {row["column"]: row["neutral"]
                     for row in read_csv(PRODUCTS_DIR / p / "schema_neutral.csv")}
                 for p in PRODUCTS}


def minus(text: str) -> str:
    return text.replace("-", "−")


def code_list(values: list[str]) -> str:
    return ", ".join(f"`{value}`" for value in values)


def type_cell(row: dict[str, str], own_lists: dict[str, list[str]] | None) -> str:
    """The cell "Type and range" of a column: ``own_lists`` are the lists of the product for
    a column of a class, ``None`` for a common column, whose class lists stand in a table."""
    kind, low, above, high = row["type"], row["min"], row["above"], row["max"]
    if kind in ("int", "number"):
        word = "whole number" if kind == "int" else "number"
        if low and high:
            cell = "0 or 1" if (kind, low, high) == ("int", "0", "1") else (
                f"{word} {minus(low)} to {minus(high)}")
        elif above and high:
            cell = f"{word} above {minus(above)} to {minus(high)}"
        elif low:
            cell = f"{word} ≥ {minus(low)}"
        elif above:
            cell = f"{word} > {minus(above)}"
        elif high:
            cell = f"{word} ≤ {minus(high)}"
        else:
            cell = f"{word}, any"
    elif kind == "text":
        cell = "text"
    elif kind == "list":
        cell = f"list `{row['values']}`: " + code_list(CORE_LISTS[row["values"]])
    else:
        assert kind == "class_list", kind
        cell = (f"list `{row['values']}` of the class (table of the lists below)"
                if own_lists is None else
                f"list `{row['values']}` of the class: " + code_list(own_lists[row["values"]]))
    return cell + ("; or `-` for empty" if row["empty"] == "1" else "")


def neutral_cell(row: dict[str, str], common: bool) -> str:
    """The cell "Neutral value": the value of the core's file, then the classes that differ,
    classes of one value named together in the order of the schema."""
    core = row["neutral"]
    own = "none: every row states its own value"
    if not common:
        return f"`{core}`" if core else own
    by_value: dict[str, list[str]] = {}
    for product, short in SHORT.items():
        if row["column"] in CLASS_NEUTRAL[product]:
            by_value.setdefault(CLASS_NEUTRAL[product][row["column"]], []).append(short)
    classes = [", ".join(shorts) + f" `{value}`" for value, shorts in by_value.items()]
    if core:
        return "; ".join([f"`{core}`"] + classes)
    if not classes:
        return own
    every = sum(len(shorts) for shorts in by_value.values()) == len(SHORT)
    return "by class: " + "; ".join(classes) + (
        "" if every else "; else every row states its own value")


def section(start: str, end: str) -> list[str]:
    """The lines of the report from the line ``start`` up to the next line that begins with
    ``end``."""
    lines = REPORT.read_text(encoding="utf-8").split("\n")
    first = lines.index(start)
    last = next(i for i in range(first + 1, len(lines)) if lines[i].startswith(end))
    return lines[first + 1:last]


def table_rows(lines: list[str]) -> list[list[str]]:
    """The cells of the table rows among the lines that begin with a name in code type."""
    return [line[2:-2].split(" | ") for line in lines if line.startswith("| `")]


def common_rows() -> list[list[str]]:
    return table_rows(section("### The common columns", "### The columns of a class"))


def class_rows(product: str) -> list[list[str]]:
    lines = section("### The columns of a class", "### The value lists of a class")
    heads = [i for i, line in enumerate(lines) if line.startswith("**")]
    start = next(i for i in heads if lines[i].startswith(
        f"**{SHORT[product]}** (`products/{product}/schema_columns.csv`"))
    end = next((i for i in heads if i > start), len(lines))
    return table_rows(lines[start:end])


def test_every_common_column_has_its_row_in_the_order_of_the_schema():
    rows = common_rows()
    assert [row[0] for row in rows] == [f"`{column['column']}`" for column in CORE_COLUMNS]
    for row, column in zip(rows, CORE_COLUMNS):
        assert len(row) == 6, row[0]
        assert row[1:4] == [KIND[column["kind"]], type_cell(column, None),
                            neutral_cell(column, common=True)], row[0]


@pytest.mark.parametrize("product", PRODUCTS)
def test_every_column_of_a_class_has_its_row_under_its_product(product):
    rows = class_rows(product)
    columns = CLASS_COLUMNS[product]
    assert [row[0] for row in rows] == [f"`{column['column']}`" for column in columns]
    assert len(rows) == OWN_COLUMNS[SHORT[product]]
    for row, column in zip(rows, columns):
        assert len(row) == 6, row[0]
        assert row[1:4] == [KIND[column["kind"]], type_cell(column, CLASS_LISTS[product]),
                            neutral_cell(column, common=False)], row[0]


def test_the_rows_count_377_columns():
    common = len(common_rows())
    own = sum(len(class_rows(product)) for product in PRODUCTS)
    assert (common, own, common + own) == (201, 176, 377)
    assert own == sum(OWN_COLUMNS.values())
    report = REPORT.read_text(encoding="utf-8")
    assert ("the 201 common columns once, the 176 columns of a class under their product, "
            "**377 rows** in all") in report
    # no column table of the report holds a row beyond these
    lines = section("## The columns of the model points", "## The result columns")
    six = [line for line in lines if line.startswith("| `") and len(line[2:-2].split(" | ")) == 6]
    assert len(six) == 377


def test_every_row_gives_a_reason_and_its_conditions():
    for rows in [common_rows()] + [class_rows(product) for product in PRODUCTS]:
        for row in rows:
            reason, conditions = row[4], row[5]
            assert reason.strip() and reason.rstrip().endswith("."), row[0]
            entries = conditions.split("<br>")
            assert all(entry.strip() for entry in entries), row[0]
            assert entries == ["—"] or "—" not in entries, row[0]


def test_the_table_of_the_lists_gives_the_lists_of_every_class():
    lines = section("### The value lists of a class", "## The result columns")
    rows = table_rows(lines)
    names = []
    for column in CORE_COLUMNS:
        if column["type"] == "class_list" and column["values"] not in names:
            names.append(column["values"])
    assert [row[0] for row in rows] == [f"`{name}`" for name in names]
    header = next(line for line in lines if line.startswith("| List |"))
    assert header[2:-2].split(" | ")[2:] == list(SHORT.values())
    for row, name in zip(rows, names):
        users = [c["column"] for c in CORE_COLUMNS
                 if c["type"] == "class_list" and c["values"] == name]
        assert row[1] == code_list(users), name
        assert row[2:] == [code_list(CLASS_LISTS[product][name]) for product in SHORT], name


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_rows_of_the_result_columns_are_the_columns_a_product_writes(runs, product):
    _code, _output, _stderr, path = runs[product]
    with open(path, newline="", encoding="ascii") as file:
        header = next(csv.reader(file))
    assert header[:2] == ["point_id", "t"]
    lines = section("## The result columns", "## Departures from the schema")
    heads = [i for i, line in enumerate(lines) if line.startswith("**")]
    start = next(i for i in heads if lines[i].startswith(f"**{SHORT[product]}** ("))
    end = next((i for i in heads if i > start), len(lines))
    rows = table_rows(lines[start:end])
    assert [row[0] for row in rows] == [f"`{column}`" for column in header[2:]]
    assert all(len(row) == 3 and row[2].strip() for row in rows)
    new = [row for row in rows if row[1].startswith("new, zero")]
    old = [row for row in rows if row[1] == "before the build"]
    later = [row for row in rows
             if re.match(r"added in phase B \((`[0-9a-f]{7,}`|block \d+)\)", row[1])]
    assert rows[:len(old)] == old
    assert [row for row in rows[len(old):] if row in new] == new
    assert len(rows) == len(old) + len(new) + len(later)
    headings = [line for line in REPORT.read_text(encoding="utf-8").split("\n")
                if line.startswith("### Block ")]
    for row in later:
        block = re.match(r"added in phase B \(block (\d+)\)", row[1])
        assert not block or any(line.startswith(f"### Block {block[1]}: ")
                                for line in headings), row[0]
    counts = re.match(r"\*\*\w+\*\* \((\d+) columns before the build, (\d+) added, "
                      r"(?:(\d+) added in phase B, )?(\d+) now; "
                      r"with `point_id` and `t` the written file has (\d+)\)", lines[start])
    assert counts
    before, added, phase_b, now, written = counts.groups()
    assert [int(before), int(added), int(phase_b or 0), int(now), int(written)] == [
        len(old), len(new), len(later), len(rows), len(header)]
