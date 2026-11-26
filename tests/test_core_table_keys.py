"""The keyed table access (``docs/core.md``, "The table factory", "The keyed table access").

- Without a file ``param_table_keys.csv`` no product has a keyed access: on every shipped
  point ``table_access`` and ``table_access_of`` give ``()`` for every table choice and both
  sexes, and read neither the generation nor the smoker status of the point;
  ``smoker_key()`` is the point's ``smoker`` as text.
- In a scratch copy of KLV the rows of the file give a life the access of the row that holds
  for its generation, sex and smoker status and names the most keys; the generation and the
  smoker status of the point are read only where a row names one.
- The loader refuses a file with other columns, an item that is no table choice, an item of
  no layer of the tariff type, an item with values per tariff or generation or a value of a
  purpose, a key outside its list, a row of every key, a table name, an age shift or a
  factor it would refuse, a key twice and two rows that can hold for one life without the
  row of both, each with a ``ValueError`` naming the file.
- The usage scan counts a literal ``table_access("<item>", ...)`` as a keyed read, the
  items of a table a row names as read by it and the table as chosen, and reports an item of
  the file no cell reads so, a table the factory does not hold and a read by a computed
  name.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, param_usage, product_copy

KLV = "kapitallebensversicherung"
RLV = "risikolebensversicherung"
KEYS_HEADER = "item,tariff_generation,sex,smoker,value,age_shift,factor,basis,provenance\n"
POINT = 1


def write_keys(folder, *rows: str, header: str = KEYS_HEADER) -> None:
    """Write ``param_table_keys.csv`` into a scratch copy of a product folder, one line per row."""
    (folder / "param_table_keys.csv").write_text(
        header + "".join(f"{row},Setzung,[std] test fixture\n" for row in rows),
        encoding="utf-8")


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_the_file_no_life_has_a_keyed_access(product, product_models):
    model = product_models(product)
    assert not model.Data.param_table_keys_path().exists()
    assert model.Data.param_table_keys_rows() == []
    assert model.Data.param_table_keys() == {}
    choices = [item for item in model.Data.param_dict() if item.endswith("_table")]
    assert choices
    table = model.Data.model_point_table()
    for point_id in table.index.tolist():
        item = model.Projection[point_id]
        for choice in choices:
            for sex in ("M", "F"):
                assert item.table_access(choice, sex) == ()
                assert item.table_access_of(choice, sex, "-") == ()
        assert item.smoker_key() == str(table.at[point_id, "smoker"])


def test_a_life_reads_the_row_that_names_the_most_of_its_keys(tmp_path, product_models):
    shipped = product_models(KLV).Projection[POINT]
    generation = shipped.tariff_generation()
    smoker = shipped.smoker_key()
    assert (generation, smoker) == ("2025", "N")
    folder = product_copy(tmp_path, KLV)
    write_keys(folder,
               "mort_table,-,F,-,dav2004r_proxy,-2,1.0",
               f"mort_table,{generation},-,-,dav2008t_nr_proxy,0,0.9",
               f"mort_table,{generation},F,-,dav2008t_r_proxy,1,1.1",
               "mort_table,-,-,R,dav2008t_r_proxy,0,1",
               f"mort_table,{generation},-,R,dav2008t_r_proxy,0,1.3",
               "mort_table,-,F,R,dav2008t_r_proxy,0,1.4",
               f"mort_table,{generation},F,R,dav2008t_r_proxy,3,1.2")
    copy = mx.read_model(folder / "KLV_DE_S", name="TableKeysProbe")
    try:
        keys = copy.Data.param_table_keys()
        assert keys["mort_table"][("-", "F", "-")] == ("dav2004r_proxy", -2, 1.0)
        assert type(keys["mort_table"][("-", "-", "R")][2]) is float
        item = copy.Projection[POINT]
        assert item.table_access("mort_table", "M") == ("dav2008t_nr_proxy", 0, 0.9)
        assert item.table_access("mort_table", "F") == ("dav2008t_r_proxy", 1, 1.1)
        assert item.table_access_of("mort_table", "F", "R") == ("dav2008t_r_proxy", 3, 1.2)
        assert item.table_access_of("mort_table", "M", "R") == ("dav2008t_r_proxy", 0, 1.3)
        assert item.table_access_of("mort_table", "M", "-") == ("dav2008t_nr_proxy", 0, 0.9)
        assert item.table_access("mort_nr_table", "M") == ()
    finally:
        copy.close()


def test_the_keys_of_the_point_are_read_only_where_a_row_names_one(tmp_path):
    folder = product_copy(tmp_path, KLV)
    write_keys(folder, "mort_table,-,F,-,dav2004r_proxy,-2,1.0")
    copy = mx.read_model(folder / "KLV_DE_S", name="TableKeysLazy")
    try:
        item = copy.Projection[POINT]
        assert item.table_access("mort_table", "M") == ()
        assert item.table_access("mort_table", "F") == ("dav2004r_proxy", -2, 1.0)
        assert len(item.cells["tariff_generation"]) == 0
        assert len(item.cells["smoker_key"]) == 0
    finally:
        copy.close()
    folder = product_copy(tmp_path, KLV, name="keyed_smoker")
    write_keys(folder, "mort_table,2025,-,R,dav2008t_r_proxy,0,1.0")
    copy = mx.read_model(folder / "KLV_DE_S", name="TableKeysRead")
    try:
        item = copy.Projection[POINT]
        assert item.table_access("mort_table", "M") == ()
        assert len(item.cells["tariff_generation"]) == 1
        assert len(item.cells["smoker_key"]) == 1
    finally:
        copy.close()


@pytest.mark.parametrize("rows, header, words", [
    (["mort_table,-,F,-,dav2004r_proxy,0,1.0"],
     "item,generation,sex,smoker,value,age_shift,factor,basis,provenance\n", "has the columns"),
    ([" mort_table,-,F,-,dav2004r_proxy,0,1.0"], KEYS_HEADER, "padded with whitespace"),
    (["mort_be_factor,-,F,-,dav2004r_proxy,0,1.0"], KEYS_HEADER, "no table choice"),
    (["annuity_mort_table,-,F,-,dav2004r_proxy,0,1.0"], KEYS_HEADER,
     "stands in no file of the tariff type"),
    (["mort_table,1900,-,-,dav2004r_proxy,0,1.0"], KEYS_HEADER, "has the tariff_generation"),
    (["mort_table,-,U,-,dav2004r_proxy,0,1.0"], KEYS_HEADER, "has the sex 'U'"),
    (["mort_table,-,-,S,dav2004r_proxy,0,1.0"], KEYS_HEADER, "has the smoker 'S'"),
    (["mort_table,-,-,-,dav2004r_proxy,0,1.0"], KEYS_HEADER, "- for every generation"),
    (["mort_table,-,F,-,Dav2004r,0,1.0"], KEYS_HEADER, "no table name"),
    (["mort_table,-,F,-,dav2004r_proxy,1.5,1.0"], KEYS_HEADER, "the age_shift '1.5'"),
    (["mort_table,-,F,-,dav2004r_proxy,0,-0.1"], KEYS_HEADER, "the factor '-0.1'"),
    (["mort_table,-,F,-,dav2004r_proxy,0,nan"], KEYS_HEADER, "the factor 'nan'"),
    (["mort_table,-,F,-,dav2004r_proxy,0,abc"], KEYS_HEADER, "the factor 'abc'"),
    (["mort_table,-,F,-,dav2004r_proxy,0,1.0", "mort_table,-,F,-,dav2008t_proxy,0,1.0"],
     KEYS_HEADER, "stands twice"),
    (["mort_table,2025,-,-,dav2004r_proxy,0,1.0", "mort_table,-,F,-,dav2008t_proxy,0,1.0"],
     KEYS_HEADER, "but none for ('2025', 'F', '-')"),
], ids=["header", "padded", "no_choice", "no_layer", "generation", "sex", "smoker",
        "every_key", "table_name", "age_shift", "factor_negative", "factor_nan",
        "factor_no_number", "twice", "no_join"])
def test_the_loader_refuses_a_broken_file(tmp_path, rows, header, words):
    folder = product_copy(tmp_path, KLV)
    write_keys(folder, *rows, header=header)
    copy = mx.read_model(folder / "KLV_DE_S", name="TableKeysBroken")
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.param_table_keys()
    finally:
        copy.close()
    assert words in str(raised.value) and "param_table_keys.csv" in str(raised.value)


@pytest.mark.parametrize("file, text", [
    ("param_keyed.csv", "tariff_id,tariff_generation,item,value,basis,provenance\n"
                        "-,2025,mort_table,dav2004r_proxy,Setzung,[std] test fixture\n"),
    ("param_basis.csv", "purpose,item,value,basis,provenance\n"
                        "res,mort_table,dav2004r_proxy,Setzung,[std] test fixture\n"),
], ids=["keyed", "basis"])
def test_the_loader_refuses_a_choice_keyed_in_another_file(tmp_path, file, text):
    folder = product_copy(tmp_path, KLV)
    (folder / file).write_text(text, encoding="utf-8")
    write_keys(folder, "mort_table,-,F,-,dav2004r_proxy,0,1.0")
    copy = mx.read_model(folder / "KLV_DE_S", name="TableKeysOther")
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.param_table_keys()
    finally:
        copy.close()
    assert "has values per tariff or generation" in str(raised.value)
    assert "a value of a purpose" in str(raised.value)


def _scan(folder, name: str, source: str | None = None):
    """The scan of a scratch copy, a cell ``source`` added to its ``Projection`` first."""
    model = mx.read_model(folder / MODELS[folder.name], name=name)
    try:
        if source is not None:
            cell = source.split("(", 1)[0].removeprefix("def ")
            model.Projection.new_cells(name=cell, formula=source)
        return param_usage.scan(model), dict(model.CoreTables.items())
    finally:
        model.close()


def test_the_usage_scan_counts_a_keyed_read_and_the_tables_its_rows_name(tmp_path):
    folder = product_copy(tmp_path, RLV)
    write_keys(folder, "mort_nr_table,-,F,-,dav2004r_proxy,0,1.0")
    usage, items = _scan(folder, "TableKeysScan",
                         'def probe_access():\n    return table_access("mort_nr_table", "F")\n')
    assert usage.problems == []
    assert usage.table_keys == {"mort_nr_table": {("-", "F", "-"): ("dav2004r_proxy", 0, 1.0)}}
    assert usage.key_reads == {"mort_nr_table": {"probe_access"}}
    assert usage.reads["mort_nr_table"] == {"mort_table_smoker"}
    assert all(usage.reads[item] == {"probe_access"} for item in items["dav2004r_proxy"])
    assert "dav2004r_proxy" not in param_usage.unchosen_tables([usage])


def test_the_usage_scan_reports_an_item_of_the_file_no_cell_reads_so(tmp_path):
    folder = product_copy(tmp_path, RLV)
    write_keys(folder, "mort_nr_table,-,F,-,dav2004r_proxy,0,1.0")
    usage, _items = _scan(folder, "TableKeysUnread")
    assert len(usage.problems) == 1, usage.problems
    assert "'mort_nr_table'" in usage.problems[0]
    assert "param_table_keys.csv" in usage.problems[0]
    assert "read by no reachable cell" in usage.problems[0]
    assert "dav2004r_proxy" in param_usage.unchosen_tables([usage])


def test_the_usage_scan_reports_a_row_of_an_unknown_table(tmp_path):
    folder = product_copy(tmp_path, RLV)
    write_keys(folder, "mort_r_table,1967,-,-,dav_unknown_proxy,0,1.0")
    usage, _items = _scan(folder, "TableKeysUnknown",
                          'def probe_access():\n    return table_access("mort_r_table", "M")\n')
    assert len(usage.problems) == 1, usage.problems
    assert "'mort_r_table'" in usage.problems[0] and "'dav_unknown_proxy'" in usage.problems[0]
    assert "param_table_keys.csv" in usage.problems[0]


def test_the_usage_scan_reports_a_keyed_read_by_a_computed_name(tmp_path):
    folder = product_copy(tmp_path, RLV)
    usage, _items = _scan(folder, "TableKeysComputed",
                          'def probe_access(name):\n    return table_access_of(name, "M", "N")\n')
    assert len(usage.problems) == 1, usage.problems
    assert "cell probe_access" in usage.problems[0] and "computed name" in usage.problems[0]
