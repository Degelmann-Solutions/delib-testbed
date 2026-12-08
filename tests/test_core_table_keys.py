"""The keyed table access (``docs/core.md``, "The table factory", "The keyed table access").

- Without a file ``param_table_keys.csv`` no product has a keyed access: on every shipped
  point of a product without the file ``table_access`` and ``table_access_of`` give ``()``
  for every table choice and both sexes, and read neither the generation nor the smoker
  status of the point; ``smoker_key()`` is the point's ``smoker`` as text. The products
  whose rules ship the file (BU, RV, FRV, Index, Pflege, Riester, RLV, Sofort) give every
  shipped point the access of the row of the file that holds for its generation, sex and
  smoker status and names the most keys, ``()`` where none holds.
- In a scratch copy of FRV the rows of the file give a life the access of the row that holds
  for its generation, sex and smoker status and names the most keys; the generation and the
  smoker status of the point are read only where a row names one.
- The loader refuses a file with other columns, an item that is no table choice, an item of
  no layer of the tariff type, an item with values per tariff or generation or a value of a
  purpose, a key outside its list, a row of every key, a table name, an age shift or a
  factor it would refuse, a key twice and two rows that can hold for one life without the
  row of both, each with a ``ValueError`` naming the file.
- The main mortality role reads its keyed access: without the file the core's
  ``mort_table_access`` gives every shipped point of every product with a role
  ``mort_table`` the table of the item at age shift 0 and factor 1, a product's own access
  (KLV's) states its reason, and ``mort_rate_table`` is the rate of the access's table at its
  shifted age; where the product ships the file, a point of a generation of its rows (Pflege's
  1994 and 2007) reads the table of the row, with the age shift the shipped
  ``param_age_shift.csv`` gives; in a scratch copy of FRV a row for women gives the best estimate and the first-order rate of a woman
  the rate of its table at the shifted age times its factor, capped at 1, a rate of 1
  passing through, and leaves the rates of a man as shipped.
- The tariff's choice of the unisex blend: ``mort_tariff_unisex()`` is 1 in every product
  whose first-order rate is the core's, which reads the unisex blend on every shipped point
  but the points of a generation before 2013 whose files give the item
  ``mort_tariff_unisex`` 0 (KLV's, BU's 2008 and 2012, RV's 2005), which read the rate of
  their own sex;
  a scratch copy of FRV that overrides it with 0 reads the rate of the own sex, at the keyed
  access of the life where it has one.
- The usage scan counts a literal ``table_access("<item>", ...)`` as a keyed read, the
  items of a table a row names as read by it and the table as chosen, and reports an item of
  the file no cell reads so, a table the factory does not hold and a read by a computed
  name.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, param_usage, product_copy
from test_core_annuity_table import shipped_shift
from test_event_form import add_cells, projection_file

KLV = "kapitallebensversicherung"
RLV = "risikolebensversicherung"
RIESTER = "riester_rente"
# The product whose scratch copies take the rows of a file of keys: its main role is read
# through the core's keyed access and its first-order rate is the core's, and it keys no
# choice in another file. KLV keys its main role per generation in ``param_keyed.csv`` and
# reads its smoker roles in an access of its own, so the loader refuses it rows of the item.
# FRV ships a file of keys of its own (its death table of 2000, 2005 and 2007); a scratch
# copy's ``write_keys`` replaces it.
KEYED = "fondsgebundene_rentenversicherung"
KEYS_HEADER = "item,tariff_generation,sex,smoker,value,age_shift,factor,basis,provenance\n"
POINT = 1


def write_keys(folder, *rows: str, header: str = KEYS_HEADER) -> None:
    """Write ``param_table_keys.csv`` into a scratch copy of a product folder, one line per row."""
    (folder / "param_table_keys.csv").write_text(
        header + "".join(f"{row},Setzung,[std] test fixture\n" for row in rows),
        encoding="utf-8")


# The products whose rules ship a file ``param_table_keys.csv``: BU (its lives in claim of
# the generations 1994, 2022 and 2025 and its active lives of 1994 to 2007), the classic
# annuity and Sofort (their base tables of 1987 to 2004), FRV (its death table
# ``dav1994t_proxy`` before Rentenbeginn of 2000, 2005 and 2007), the Indexpolice (its
# death table ``dav1994t_proxy`` before Rentenbeginn of 2007), Pflege (its tables of the
# 1992 basis for 1994, 2004 and 2007), Riester (its annuitant table of 2002 and 2004) and
# RLV (its pooled tables of 1987 to 2007).
KEYS_SHIPPED = ("berufsunfaehigkeit", "fondsgebundene_rentenversicherung", "indexpolice",
                "klassische_rentenversicherung", "pflegerentenversicherung", RIESTER, RLV,
                "sofortrente")


def shipped_access(model, item, generation, sex_code, smoker_code) -> tuple:
    """The access the product's shipped ``param_table_keys.csv`` gives the choice ``item`` for
    a life of ``generation``, ``sex_code`` and ``smoker_code``: ``(table, age_shift,
    factor)`` of the row whose keys are ``-`` or the life's and that names the most of them,
    ``()`` where none holds or the product ships no file."""
    path = model.Data.param_table_keys_path()
    if not path.exists():
        return ()
    found, named = (), -1
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["item"] != item:
                continue
            keys = (row["tariff_generation"], row["sex"], row["smoker"])
            if all(key in ("-", value)
                   for key, value in zip(keys, (generation, sex_code, smoker_code))):
                count = sum(key != "-" for key in keys)
                assert count != named, (item, keys)
                if count > named:
                    found = (row["value"], int(row["age_shift"]), float(row["factor"]))
                    named = count
    return found


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_the_file_no_life_has_a_keyed_access(product, product_models):
    model = product_models(product)
    if product in KEYS_SHIPPED:
        assert model.Data.param_table_keys_path().exists()
        assert model.Data.param_table_keys()
    else:
        assert not model.Data.param_table_keys_path().exists()
        assert model.Data.param_table_keys_rows() == []
        assert model.Data.param_table_keys() == {}
    choices = [item for item in model.Data.param_dict() if item.endswith("_table")]
    assert choices
    table = model.Data.model_point_table()
    for point_id in table.index.tolist():
        item = model.Projection[point_id]
        generation, smoker = item.tariff_generation(), str(table.at[point_id, "smoker"])
        for choice in choices:
            for sex in ("M", "F"):
                assert item.table_access(choice, sex) == shipped_access(
                    model, choice, generation, sex, smoker), (point_id, choice, sex)
                assert item.table_access_of(choice, sex, "-") == shipped_access(
                    model, choice, generation, sex, "-"), (point_id, choice, sex)
        assert item.smoker_key() == smoker


def test_a_life_reads_the_row_that_names_the_most_of_its_keys(tmp_path, product_models):
    shipped = product_models(KEYED).Projection[POINT]
    generation = shipped.tariff_generation()
    smoker = shipped.smoker_key()
    assert (generation, smoker) == ("2025", "-")
    folder = product_copy(tmp_path, KEYED)
    write_keys(folder,
               "mort_table,-,F,-,dav2004r_proxy,-2,1.0",
               f"mort_table,{generation},-,-,dav2008t_nr_proxy,0,0.9",
               f"mort_table,{generation},F,-,dav2008t_r_proxy,1,1.1",
               "mort_table,-,-,R,dav2008t_r_proxy,0,1",
               f"mort_table,{generation},-,R,dav2008t_r_proxy,0,1.3",
               "mort_table,-,F,R,dav2008t_r_proxy,0,1.4",
               f"mort_table,{generation},F,R,dav2008t_r_proxy,3,1.2")
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysProbe")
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
    folder = product_copy(tmp_path, KEYED)
    write_keys(folder, "mort_table,-,F,-,dav2004r_proxy,-2,1.0")
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysLazy")
    try:
        item = copy.Projection[POINT]
        assert item.table_access("mort_table", "M") == ()
        assert item.table_access("mort_table", "F") == ("dav2004r_proxy", -2, 1.0)
        assert len(item.cells["tariff_generation"]) == 0
        assert len(item.cells["smoker_key"]) == 0
    finally:
        copy.close()
    folder = product_copy(tmp_path, KEYED, name="keyed_smoker")
    write_keys(folder, "mort_table,2025,-,R,dav2008t_r_proxy,0,1.0")
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysRead")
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
    # BU's role of the lives in claim, a table choice FRV leads in no file
    (["mort_dis_table,-,F,-,dav2004r_proxy,0,1.0"], KEYS_HEADER,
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
    folder = product_copy(tmp_path, KEYED)
    write_keys(folder, *rows, header=header)
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysBroken")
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
    folder = product_copy(tmp_path, KEYED)
    (folder / file).write_text(text, encoding="utf-8")
    write_keys(folder, "mort_table,-,F,-,dav2004r_proxy,0,1.0")
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysOther")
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
    """RLV reads the keyed access of its smoker roles in its own access of a life."""
    folder = product_copy(tmp_path, RLV)
    write_keys(folder, "mort_nr_table,-,F,-,dav2004r_proxy,0,1.0")
    usage, items = _scan(folder, "TableKeysScan")
    assert usage.problems == []
    assert usage.table_keys == {"mort_nr_table": {("-", "F", "-"): ("dav2004r_proxy", 0, 1.0)}}
    assert usage.key_reads == {item: {"mort_table_access_smoker"}
                               for item in ("mort_nr_table", "mort_r_table")}
    assert usage.reads["mort_nr_table"] == {"mort_table_smoker", "mort_table_access_smoker_basis"}
    assert all(usage.reads[item] == {"mort_table_access_smoker"}
               for item in items["dav2004r_proxy"])
    assert "dav2004r_proxy" not in param_usage.unchosen_tables([usage])


def test_the_usage_scan_reports_an_item_of_the_file_no_cell_reads_so(tmp_path):
    """Riester reads the keyed access of its annuitant table in its hook of its own,
    ``annuity_mort_rate``, since the annuitant table of its generations 2002 and 2004; the
    row is read too by the core's access of the insured, which its *Rentenfaktor* reaches
    (docs/core.md, "The Riester-Rente on the payout of the core"), and of the second life,
    which its column ``claims_survivor`` and its reserve's ``res_survivor_pp`` reach (docs/core.md,
    "The benefits after a death in payment"). In a copy whose ``claims_survivor`` and
    ``res_survivor_pp`` are cells of their own and whose access of the insured and own hook
    read the item alone no cell reads the row: a problem."""
    folder = product_copy(tmp_path, RIESTER)
    write_keys(folder, "annuity_mort_table,-,F,-,dav2008t_nr_proxy,0,1.0")
    usage, _items = _scan(folder, "TableKeysRead")
    assert usage.problems == []
    assert usage.key_reads["annuity_mort_table"] == {"annuity_mort_access",
                                                      "annuity_mort_access2",
                                                      "annuity_mort_rate"}
    assert "dav2008t_nr_proxy" not in param_usage.unchosen_tables([usage])
    folder = product_copy(tmp_path / "unread", RIESTER)
    write_keys(folder, "annuity_mort_table,-,F,-,dav2008t_nr_proxy,0,1.0")
    path = projection_file(folder, RIESTER)
    text = path.read_text(encoding="utf-8")
    assert text.count(HOOK_KEYED) == 1
    path.write_text(text.replace(HOOK_KEYED, HOOK_UNKEYED), encoding="utf-8")
    add_cells(path, SURVIVOR_ZERO + ACCESS_UNKEYED)
    usage, _items = _scan(folder, "TableKeysUnread")
    assert len(usage.problems) == 1, usage.problems
    assert "'annuity_mort_table'" in usage.problems[0]
    assert "param_table_keys.csv" in usage.problems[0]
    assert "read by no reachable cell" in usage.problems[0]
    assert "dav2008t_nr_proxy" in param_usage.unchosen_tables([usage])


SURVIVOR_ZERO = '''

def claims_survivor(t):
    """No survivor's annuity in this copy.

    Override reason: the test reaches no survivor, tests/test_core_table_keys.py
    """
    return 0.0


def res_survivor_pp(t):
    """No survivor's annuity in the reserve of this copy.

    Override reason: the test reaches no survivor, tests/test_core_table_keys.py
    """
    return 0.0
'''

# The read of the keyed access in Riester's own hook ``annuity_mort_rate``, and the read of
# the item alone that replaces it in the copy that reads no row.
HOOK_KEYED = 'access = table_access("annuity_mort_table", sex_code)'
HOOK_UNKEYED = 'access = ()'

ACCESS_UNKEYED = '''

def annuity_mort_access(sex_code):
    """The table of the annuity role at age shift 0 and factor 1, no keyed access.

    Override reason: the test reads no row of the keys, tests/test_core_table_keys.py
    """
    return (param("annuity_mort_table"), 0, 1.0)
'''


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


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_the_file_the_main_role_reads_its_table_unshifted(product, product_models):
    model = product_models(product)
    if "mort_table" not in model.Data.param_dict():
        assert product == RLV
        return
    tables = model.CoreTables
    access = model.Projection.cells["mort_table_access"]
    if not access._is_derived():
        # a product's own access (KLV's smoker roles and age shift) states its reason; the
        # core's read of the table follows whatever access it gives
        assert "Override reason:" in access.formula.source
    for point_id in model.Data.model_point_table().index.tolist():
        item = model.Projection[point_id]
        generation = item.tariff_generation()
        for sex in ("M", "F"):
            if access._is_derived():
                keyed = shipped_access(model, "mort_table", generation, sex, item.smoker_key())
                shift = shipped_shift(model, "mort_table", generation, sex, item.birth_year)
                if keyed:
                    # a point of a generation the shipped file names reads the table of its
                    # row, the shift of the year of birth added
                    table, age_shift, factor = keyed
                    assert item.mort_table_access(sex) == (table, age_shift + shift, factor)
                else:
                    assert item.mort_table_access(sex) == (
                        model.Data.param("mort_table"), shift, 1.0)
                    assert item.mort_table_access(sex) == (item.mort_table_name(), shift, 1.0)
        x = item.issue_age()
        for sex in ("M", "F"):
            table, shift, factor = item.mort_table_access(sex)
            assert table in tables.definitions() and factor == 1.0
            generational = tables.definition(table)[1] is not None
            cohort = (item.birth_year(),) if generational else ()
            assert item.mort_rate_table(sex, x) == tables.q(table, sex, x + shift, *cohort)


def test_a_keyed_access_acts_on_the_rates_of_the_lives_it_names(tmp_path, product_models):
    shipped = product_models(KEYED)
    folder = product_copy(tmp_path, KEYED)
    write_keys(folder, "mort_table,-,F,-,dav2004r_proxy,-2,1.1")
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysRates")
    try:
        tables = copy.CoreTables
        man, woman = copy.Projection[POINT], copy.Projection[7]
        assert (man.sex(), woman.sex()) == ("M", "F")
        assert woman.mort_table_access("F") == ("dav2004r_proxy", -2, 1.1)
        assert woman.mort_table_access("M") == ("dav2008t_proxy", 0, 1.0)
        for item, point in ((man, POINT), (woman, 7)):
            x = item.issue_age()
            keyed = min(1.0, 1.1 * tables.q("dav2004r_proxy", "F", x - 2, item.birth_year()))
            assert item.mort_rate_table("F", x) == keyed
            assert item.mort_rate_table("M", x) == shipped.Projection[point].mort_rate_table("M", x)
            for purpose in ("prem", "res"):
                assert item.mort_rate_tariff_at_age(x, purpose) == item.unisex_blend(
                    item.mort_rate_table("M", x), keyed)
        assert woman.mort_rate_at_age(37) == woman.mort_rate_table("F", 37)
        assert woman.mort_rate_at_age(37) != shipped.Projection[7].mort_rate_at_age(37)
        assert man.mort_rate_at_age(37) == shipped.Projection[POINT].mort_rate_at_age(37)
        # a rate of 1 passes through any factor, and the product of a factor is capped at 1
        assert woman.mort_rate_table_of("dav2008t_proxy", "F", 120, 0, 0.5) == 1.0
        assert woman.mort_rate_table_of("dav2008t_proxy", "F", 60, 0, 1e6) == 1.0
        assert woman.mort_rate_table_of("dav2008t_proxy", "F", 60, 3, 1.0) == tables.q(
            "dav2008t_proxy", "F", 63)
    finally:
        copy.close()


def test_the_usage_scan_counts_the_rows_of_the_main_role(tmp_path):
    # The row names a table FRV chooses nowhere else: its main role reads
    # ``dav2008t_proxy`` and its annuity role ``dav2004r_proxy``.
    folder = product_copy(tmp_path, KEYED)
    write_keys(folder, "mort_table,-,F,-,dav2008t_nr_proxy,-2,1.1")
    usage, items = _scan(folder, "TableKeysMainScan")
    assert usage.problems == []
    # FRV leads the item ``annuity_mort_table`` of its annuitants in payment: the core's
    # access of the annuity role and the access of the role at the generation of the
    # current Rentenfaktor read that item keyed, and the latter reads the main role keyed
    # too, as for a tariff that leads no annuity role
    assert usage.key_reads == {
        "mort_table": {"mort_table_access", "annuity_mort_access_gen"},
        "annuity_mort_table": {"annuity_mort_access", "annuity_mort_access_gen"}}
    assert usage.reads["mort_table"] == {"mort_table_name", "mort_table_basis",
                                         "annuity_mort_access_basis",
                                         "annuity_mort_access_gen"}
    assert all(usage.reads[item] == {"mort_table_access", "annuity_mort_access_gen"}
               for item in items["dav2008t_nr_proxy"])
    unchosen = param_usage.unchosen_tables([usage])
    assert "dav2008t_nr_proxy" not in unchosen
    assert usage.reads["annuity_mort_table"] >= {"annuity_mort_access",
                                                 "annuity_mort_access_gen"}
    assert "dav2004r_proxy" not in unchosen


def test_the_usage_scan_counts_the_rows_of_soforts_two_lives(tmp_path):
    """Sofort reads its main role for two lives through the core's accesses of the first and
    the second life."""
    folder = product_copy(tmp_path, "sofortrente")
    write_keys(folder, "mort_table,-,F,-,dav2008t_proxy,-2,1.1")
    usage, items = _scan(folder, "TableKeysSofortScan")
    assert usage.problems == []
    assert usage.key_reads == {"mort_table": {"mort_table_access", "mort_table_access2"}}
    assert all(usage.reads[item] == {"mort_table_access", "mort_table_access2"}
               for item in items["dav2008t_proxy"])
    assert "dav2008t_proxy" not in param_usage.unchosen_tables([usage])


TARIFF_PRODUCTS = ("berufsunfaehigkeit", "fondsgebundene_rentenversicherung",
                   "kapitallebensversicherung", "klassische_rentenversicherung")
MARKER = "# " + "-" * 75 + "\n# References"


@pytest.mark.parametrize("product", TARIFF_PRODUCTS)
def test_the_tariff_reads_the_unisex_blend_on_every_shipped_point(product, product_models):
    model = product_models(product)
    # each of these products leads the item in its tariff-type file, 1, and gives the
    # generations its rules price on the own sex 0 in its param_keyed.csv (KLV's 1942 to
    # 2012, BU's 1994 to 2012, RV's 1987 to 2012, FRV's 2000 to 2012)
    assert "mort_tariff_unisex" in model.Data.param_dict()
    for point_id in model.Data.model_point_table().index.tolist():
        item = model.Projection[point_id]
        unisex = int(item.param("mort_tariff_unisex"))
        assert item.mort_tariff_unisex() == unisex, point_id
        x = item.issue_age()
        if unisex == 0:
            # a point of a generation before 2013 priced on the rate of its own sex
            assert int(item.tariff_generation()) < 2013, point_id
            for purpose in ("prem", "res"):
                assert item.mort_rate_tariff_at_age(x, purpose) == (
                    item.mort_rate_table_basis(item.sex(), x, purpose))
            continue
        for purpose in ("prem", "res"):
            assert item.mort_rate_tariff_at_age(x, purpose) == item.unisex_blend(
                item.mort_rate_table_basis("M", x, purpose),
                item.mort_rate_table_basis("F", x, purpose))


def test_a_tariff_of_the_own_sex_reads_the_table_of_the_insured(tmp_path, product_models):
    shipped = product_models(KEYED)
    folder = product_copy(tmp_path, KEYED)
    write_keys(folder, "mort_table,-,F,-,dav2004r_proxy,-2,1.1")
    path = folder / MODELS[KEYED] / "Projection" / "__init__.py"
    text = path.read_text(encoding="utf-8")
    assert text.count(MARKER) == 1
    path.write_text(text.replace(MARKER, (
        'def mort_tariff_unisex():\n'
        '    """The own sex.\n\n'
        '    Override reason: test fixture, tests/test_core_table_keys.py\n    """\n'
        '    return 0\n\n\n') + MARKER), encoding="utf-8")
    copy = mx.read_model(folder / MODELS[KEYED], name="TableKeysOwnSex")
    try:
        tables = copy.CoreTables
        man, woman = copy.Projection[POINT], copy.Projection[7]
        x = 40
        for purpose in ("prem", "res"):
            assert man.mort_rate_tariff_at_age(x, purpose) == tables.q("dav2008t_proxy", "M", x)
            assert man.mort_rate_tariff_at_age(x, purpose) != (
                shipped.Projection[POINT].mort_rate_tariff_at_age(x, purpose))
            assert woman.mort_rate_tariff_at_age(x, purpose) == min(
                1.0, 1.1 * tables.q("dav2004r_proxy", "F", x - 2, woman.birth_year()))
        assert man.mort_rate_at_age(x) == shipped.Projection[POINT].mort_rate_at_age(x)
    finally:
        copy.close()
