"""The schema of the model points and the check of every row against it (``docs/core.md``,
"The schema of the model points").

- The schema describes 201 common columns in nine groups, in the order of the groups.
- Every shipped model point table carries every column of the schema, and the schema
  refuses none of its points.
- ``schema_accepts`` judges the text of a field against the column's type, bounds and list;
  ``schema_allowed`` gives the range in words.
- A refused point raises in ``model_point()`` with a message that names the point, the
  column, the value and the allowed range; a field without a value is refused; the other
  points read the values of the shipped table, with their types.
- A table carries exactly the columns of the schema, the common ones and the product's own:
  one that lacks a column of the schema, carries a column the schema does not describe, a
  column twice or a ``point_id`` twice raises for every point.
- The columns of a product's own are described in its ``schema_columns.csv``; a column
  described there and in the core's file raises.
- A schema file with an unknown type, a list that does not exist or another header raises
  naming the file; so does a class whose value-list file lacks a list the schema names.
- A class list is the list of the product's class: a key of one class is refused in another.
  The neutral values, of the core's description and of a class, are values their columns
  accept.
- The list of the generations, one for every class, stands in ascending order from ``1942``.
- The runner prints a refused point as a failure of that point; the other points give the
  results of the shipped table.

The tests change scratch copies only and project shipped points only.
"""
from __future__ import annotations

import subprocess
import sys

import modelx as mx
import pandas as pd
import pytest

from helpers import (CORE_MODEL, MODELS, ROOT, RUNNER, edit_point, parse_output, product_copy,
                     raised_value_error)

RLV = "risikolebensversicherung"
# The common columns of the schema: nine groups, 200 columns and ``deferment_period_m``.
COMMON_COLUMNS = 201
# The columns of a product's own, described in its ``schema_columns.csv``; stage A3 of the
# schema build adds to them, and phase B FRV's ``fund_switch_scope``.
OWN_COLUMNS = {
    "basisrente": 16, "berufsunfaehigkeit": 34, "fondsgebundene_rentenversicherung": 13,
    "indexpolice": 20, "kapitallebensversicherung": 4, "klassische_rentenversicherung": 9,
    "pflegerentenversicherung": 29, "riester_rente": 24, "risikolebensversicherung": 20,
    "sofortrente": 7}
GROUPS = {"keys": 14, "contract": 6, "persons": 20, "benefit_premium": 27, "surplus": 12,
          "status_state": 37, "events": 31, "annuity_phase": 37, "fund_guarantee": 17}


def schema_file(folder, product: str, name: str):
    """A schema file of the core in a scratch copy, which holds the core's files itself."""
    return folder / MODELS[product] / "CoreData" / name


def read_copy(folder, product: str, name: str):
    return mx.read_model(folder / MODELS[product], name=name)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_every_shipped_table_carries_the_schema_and_no_point_is_refused(product, product_models):
    data = product_models(product).Data
    schema = data.schema_columns()
    assert len(schema) == COMMON_COLUMNS + OWN_COLUMNS[product]
    assert list(schema)[:COMMON_COLUMNS] == list(
        pd.read_csv(data.schema_paths()["columns"], dtype=str, keep_default_na=False)["column"])
    assert set(schema) == {"point_id", *data.model_point_table().columns}
    assert data.model_point_refused() == {}
    assert data.model_point_table_dict() == data.model_point_table().to_dict("index")


def test_the_schema_has_nine_groups_of_common_columns():
    table = pd.read_csv(CORE_MODEL / "Data" / "schema_columns.csv", dtype=str,
                        keep_default_na=False)
    assert table["group"].value_counts().to_dict() == GROUPS
    assert sum(GROUPS.values()) == COMMON_COLUMNS == len(table)
    assert list(dict.fromkeys(table["group"])) == list(GROUPS)
    assert set(table["kind"]) == {"key", "contract", "state", "event", "status"}
    assert set(table.loc[table["empty"] == "1", "neutral"]) == {"-"}


@pytest.mark.parametrize("column, text, accepted", [
    ("point_id", "7", True), ("point_id", "+7", True), ("point_id", "7.0", False),
    ("point_id", "seven", False), ("point_id", "", False),
    ("issue_age", "35", True), ("issue_age", "0", True), ("issue_age", "-1", False),
    ("issue_age", "35.0", False), ("issue_age", " 35", False), ("issue_age", "3_5", False),
    ("sex", "M", True), ("sex", "F", True), ("sex", "m", False), ("sex", "-", False),
    ("pols_if_init", "1.0", True), ("pols_if_init", "1e-3", True), ("pols_if_init", "2", True),
    ("pols_if_init", "0", False), ("pols_if_init", "-0.5", False), ("pols_if_init", "nan", False),
    ("pols_if_init", "inf", False), ("pols_if_init", "1_0", False), ("pols_if_init", "one", False),
    ("duration_m_init", "185", True), ("duration_m_init", "-12", False),
])
def test_schema_accepts_judges_the_text_of_a_field(column, text, accepted, product_models):
    data = product_models(RLV).Data
    assert data.schema_accepts(column, text) is accepted


@pytest.mark.parametrize("product, column, text, accepted", [
    (RLV, "tariff_id", "risiko_konstant", True), (RLV, "tariff_id", "gemischt", False),
    ("kapitallebensversicherung", "tariff_id", "gemischt", True),
    ("kapitallebensversicherung", "tariff_id", "verbunden", True),
    ("sofortrente", "tariff_id", "verbunden", True),
    ("berufsunfaehigkeit", "tariff_id", "staffel", True),
    ("berufsunfaehigkeit", "tariff_id", "verbunden", False),
    (RLV, "tariff_generation", "2025", True), (RLV, "tariff_generation", "2026", False),
    (RLV, "tariff_generation", "1942", True), (RLV, "tariff_generation", "1941", False),
    (RLV, "tariff_generation", "1967", True), (RLV, "tariff_generation", "1966", False),
    (RLV, "tariff_generation", "1968", False),
    (RLV, "net_tariff", "1", True), (RLV, "net_tariff", "2", False),
    (RLV, "policy_id", "RLV-000001", True), (RLV, "policy_id", "17", True),
    (RLV, "collective_id", "none", True), (RLV, "collective_id", "None", False),
    (RLV, "benefit_schedule_id", "linear_fallend", True),
    (RLV, "benefit_schedule_id", "unbekannt", False),
    (RLV, "prem_form", "combined", True), (RLV, "prem_form", "level", False),
    (RLV, "prem_freq", "monthly", True), (RLV, "prem_freq", "weekly", False),
    ("sofortrente", "death_benefit_form", "none", True),
    ("sofortrente", "death_benefit_form", "sum", False),
    (RLV, "death_benefit_form", "sum", True),
    (RLV, "rating_factor", "1.75", True), (RLV, "rating_factor", "-0.1", False),
    (RLV, "ci_share", "1", True), (RLV, "ci_share", "1.01", False),
    (RLV, "rating_age_shift", "-3", True), (RLV, "rating_age_shift", "1.5", False),
    (RLV, "surplus_use", "todesfallbonus", True), (RLV, "surplus_use", "fonds", False),
    (RLV, "surplus_use_next", "-", True), (RLV, "surplus_use_next", "bonus", True),
    (RLV, "surplus_use_next", "fonds", False), (RLV, "surplus_use", "-", False),
    ("sofortrente", "surplus_use_payout", "fallend", True),
    (RLV, "surplus_use_payout", "fallend", False),
    (RLV, "prem_status", "paid_up", True), (RLV, "prem_status", "dormant", False),
    ("berufsunfaehigkeit", "prem_status", "dormant", True),
    ("berufsunfaehigkeit", "claim_status", "claim_pending", True),
    ("berufsunfaehigkeit", "claim_status", "pg3", False),
    ("pflegerentenversicherung", "claim_status", "pg3", True),
    (RLV, "claim_status", "none", True), (RLV, "claim_status", "claim", False),
    (RLV, "res_tariff_pp_init", "-125.5", True), (RLV, "manual_adj_pp_init", "-1", True),
    (RLV, "res_claim_pp_init", "-1", False), (RLV, "deferral_interest", "2", False),
    (RLV, "pup_m", "121", True), (RLV, "pup_m", "-1", False), (RLV, "pup_m", "12.5", False),
    (RLV, "prem_freq_next", "-", True), (RLV, "prem_freq_next", "quarterly", True),
    (RLV, "prem_freq", "-", False), (RLV, "prem_adj_factor", "0", False),
    (RLV, "prem_adj_factor", "0.95", True), (RLV, "annuitize_share", "0.7", True),
    (RLV, "annuitize_share", "1.2", False), (RLV, "topup_effect", "prem_buyout", True),
    (RLV, "ret_shift_m", "-6", True), (RLV, "guarantee_m_left_init", "-1", True),
    (RLV, "guarantee_m_left_init", "-2", False), (RLV, "deferment_period_m", "60", True),
    (RLV, "deferment_period_m", "-12", False), (RLV, "ret_month", "0", False),
    (RLV, "annuity_freq_next", "-", True), (RLV, "annuity_freq", "-", False),
    (RLV, "annuity_death_form", "capital_less_annuity", True),
    (RLV, "annuity_timing", "midyear", False), (RLV, "survivor_share", "0.6", True),
    (RLV, "unit_price_init", "0", False), (RLV, "unit_price_init", "118.4", True),
    (RLV, "fund_alloc_next_id", "-", True), (RLV, "fund_alloc_id", "-", False),
    (RLV, "glide_rule_id", "standard", True), (RLV, "glide_rule_id", "steil", False),
    (RLV, "guar_level", "0.9", True), (RLV, "guar_level", "1.1", False),
    (RLV, "lockin_rule", "plan", True),
    (RLV, "nvg_schedule_id", "nosuch", True), (RLV, "issue_date", "2026-01-01", True),
    ("kapitallebensversicherung", "unterjaehrig_form", "echt", True),
    ("kapitallebensversicherung", "unterjaehrig_form", "halb", False),
    ("kapitallebensversicherung", "zillmer_on", "1", True),
    ("kapitallebensversicherung", "zillmer_on", "True", False),
    ("berufsunfaehigkeit", "au_klausel", "True", True),
    ("berufsunfaehigkeit", "au_klausel", "1", False),
    ("riester_rente", "teilkapital_share", "0.30", True),
    ("riester_rente", "teilkapital_share", "1.5", False),
])
def test_a_class_list_is_the_list_of_the_products_class(product, column, text, accepted,
                                                        product_models):
    assert product_models(product).Data.schema_accepts(column, text) is accepted


def test_the_generations_stand_in_ascending_order_from_1942(product_models):
    """``tariff_generation`` is one list for every class, its first value ``1942``."""
    generations = product_models(RLV).Data.schema_values()["values"]["tariff_generation"]
    assert generations[0] == "1942"
    assert list(generations) == sorted(generations, key=int)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_neutral_values_of_a_class_are_accepted(product, product_models):
    """``schema_neutral.csv`` names common columns only, each with a value its column accepts."""
    data = product_models(product).Data
    neutral = pd.read_csv(data.input_dir() / "schema_neutral.csv", dtype=str,
                          keep_default_na=False)
    assert list(neutral.columns) == ["column", "neutral", "provenance"]
    assert neutral["column"].is_unique
    for column, value in zip(neutral["column"], neutral["neutral"]):
        assert data.schema_accepts(column, value), (column, value)
    core = pd.read_csv(data.schema_paths()["columns"], dtype=str, keep_default_na=False)
    for column, value in zip(core["column"], core["neutral"]):
        if value and column not in set(neutral["column"]):
            assert data.schema_accepts(column, value), (column, value)


def test_schema_allowed_gives_the_range_in_words(product_models):
    data = product_models(RLV).Data
    assert data.schema_allowed("point_id") == "a whole number"
    assert data.schema_allowed("issue_age") == "a whole number >= 0"
    assert data.schema_allowed("pols_if_init") == "a finite number > 0.0"
    assert data.schema_allowed("sex") == "one of M, F"
    assert data.schema_allowed("surplus_use_payout") == "one of none"
    assert data.schema_allowed("surplus_use_next") == (
        "one of beitragsverrechnung, none, todesfallbonus, bonus, ansammlung, or - for empty")


def test_a_refused_point_raises_and_the_others_read_the_shipped_values(tmp_path, product_models):
    shipped = product_models(RLV).Data.model_point_table_dict()
    folder = product_copy(tmp_path, RLV)
    edit_point(folder, 2, issue_age="abc")
    edit_point(folder, 5, pols_if_init="0.0", sex="X")
    copy = read_copy(folder, RLV, "RefusedProbe")
    try:
        refused = copy.Data.model_point_refused()
        assert sorted(refused) == [2, 5]
        assert refused[2]["line"] == 2 and refused[5]["line"] == 5
        message = ("model point 2 is refused: column 'issue_age' has the value 'abc',"
                   " allowed is a whole number >= 0")
        with pytest.raises(Exception) as raised:
            copy.Projection[2].model_point()
        assert raised_value_error(raised, message) and message in str(raised.value)
        with pytest.raises(Exception) as raised:
            copy.Projection[5].result_cf()
        assert ("model point 5 is refused: column 'sex' has the value 'X', allowed is one of"
                " M, F; column 'pols_if_init' has the value '0.0', allowed is a finite number"
                " > 0.0") in str(raised.value)
        assert sorted(copy.Data.model_point_table().index) == sorted(shipped)
        rows = copy.Data.model_point_table_dict()
        assert sorted(rows) == sorted(set(shipped) - {2, 5})
        for point_id, row in rows.items():
            assert dict(copy.Projection[point_id].model_point()) == row == shipped[point_id]
            assert [type(v) for v in row.values()] == [type(v) for v in shipped[point_id].values()]
    finally:
        copy.close()


@pytest.mark.parametrize("text", ["", "NA", "null"])
def test_a_field_without_a_value_is_refused(tmp_path, text):
    folder = product_copy(tmp_path, RLV)
    edit_point(folder, 3, sex=text)
    copy = read_copy(folder, RLV, "NoValueProbe")
    try:
        with pytest.raises(Exception) as raised:
            copy.Projection[3].model_point()
        assert ("model point 3 is refused: column 'sex' has no value, allowed is one of M, F"
                in str(raised.value))
        assert 3 not in copy.Data.model_point_table_dict()
    finally:
        copy.close()


def rewrite(folder, change) -> None:
    """Rewrite a scratch model point table through ``change``, a function of its text frame."""
    path = folder / "model_point_table.csv"
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    change(table).to_csv(path, index=False)


@pytest.mark.parametrize("change, message", [
    (lambda table: table.drop(columns=["sex"]), "lacks the columns ['sex'] of the schema"),
    (lambda table: table.drop(columns=["nvg_schedule_id", "lockin_rule"]),
     "lacks the columns ['lockin_rule', 'nvg_schedule_id'] of the schema"),
    (lambda table: table.assign(extra="0", note="x"),
     "carries the columns ['extra', 'note'], which the schema does not describe"),
    (lambda table: table.assign(point_id=["1"] + list(table["point_id"][1:-1]) + ["1"]),
     "has a point_id that is no whole number or stands twice: '1'"),
])
def test_a_fault_of_the_table_raises_for_every_point(tmp_path, change, message):
    folder = product_copy(tmp_path, RLV)
    rewrite(folder, change)
    copy = read_copy(folder, RLV, "TableFaultProbe")
    try:
        for point_id in (1, 2):
            with pytest.raises(Exception) as raised:
                copy.Projection[point_id].model_point()
            assert message in str(raised.value)
            assert "model point table" in str(raised.value)
    finally:
        copy.close()


def test_a_column_standing_twice_raises_for_every_point(tmp_path):
    folder = product_copy(tmp_path, RLV)
    path = folder / "model_point_table.csv"
    lines = path.read_text(encoding="ascii").split("\n")
    path.write_text("\n".join(line + "," + line.split(",")[2] if line else line
                              for line in lines), encoding="ascii")
    assert lines[0].split(",")[2] == "issue_age"
    copy = read_copy(folder, RLV, "TwiceProbe")
    try:
        with pytest.raises(Exception, match=r"the columns \['issue_age'\] stand twice"):
            copy.Projection[1].model_point()
    finally:
        copy.close()


@pytest.mark.parametrize("name, old, new, message", [
    ("schema_columns.csv", ",int,0,", ",integer,0,", "has the unknown type 'integer'"),
    ("schema_columns.csv", ",list,,,,sex,", ",list,,,,gender,",
     "names the value list 'gender', which"),
    ("schema_columns.csv", "column,group,", "name,group,", "has the columns ['name', 'group',"),
    ("schema_columns.csv", ",int,0,,,,0,", ",int,zero,,,,0,", "has the bound min = 'zero'"),
    ("schema_values.csv", "sex,F,", "sex,M,", "value 'M' stands twice in the list 'sex'"),
])
def test_a_fault_of_a_schema_file_raises_naming_the_file(tmp_path, name, old, new, message):
    folder = product_copy(tmp_path, RLV)
    path = schema_file(folder, RLV, name)
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    copy = read_copy(folder, RLV, "SchemaFaultProbe")
    try:
        with pytest.raises(Exception) as raised:
            copy.Projection[1].model_point()
        assert message in str(raised.value) and name in str(raised.value)
    finally:
        copy.close()


def test_a_column_described_by_the_core_and_by_the_product_raises(tmp_path):
    folder = product_copy(tmp_path, RLV)
    path = folder / "schema_columns.csv"
    text = path.read_text(encoding="utf-8")
    assert text.count("\nissue_date,") == 1
    path.write_text(text.replace("\nissue_date,", "\nissue_year,"), encoding="utf-8")
    copy = read_copy(folder, RLV, "TwiceDescribedProbe")
    try:
        with pytest.raises(Exception) as raised:
            copy.Projection[1].model_point()
        assert f"column 'issue_year' is empty or stands twice in {path}" in str(raised.value)
    finally:
        copy.close()


def test_a_class_without_a_list_the_schema_names_raises(tmp_path):
    folder = product_copy(tmp_path, RLV)
    path = folder / "schema_values.csv"
    text = path.read_text(encoding="utf-8")
    assert "tariff_id," in text
    path.write_text(text.replace("tariff_id,", "tarif_id,"), encoding="utf-8")
    copy = read_copy(folder, RLV, "ClassListProbe")
    try:
        with pytest.raises(Exception) as raised:
            copy.Projection[1].model_point()
        assert "names the value list 'tariff_id', which" in str(raised.value)
        assert str(path) in str(raised.value)
    finally:
        copy.close()


def test_the_runner_fails_a_refused_point_and_runs_the_others(tmp_path):
    """The hash covers the points that ran: with point 2 refused it is the hash of the table
    without the line of point 2."""
    refused = product_copy(tmp_path, RLV, "refused")
    edit_point(refused, 2, issue_age="abc")
    without = product_copy(tmp_path, RLV, "without")
    path = without / "model_point_table.csv"
    lines = path.read_text(encoding="ascii").split("\n")
    assert lines[2].startswith("2,")
    path.write_text("\n".join(lines[:2] + lines[3:]), encoding="ascii")
    runs = {name: subprocess.Popen([sys.executable, str(RUNNER), str(folder)], cwd=ROOT,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for name, folder in (("refused", refused), ("without", without))}
    results = {name: (run.communicate(timeout=600), run.returncode) for name, run in runs.items()}
    (stdout, stderr), code = results["refused"]
    assert code == 1
    assert [line for line in stderr.splitlines() if line.startswith("FAILED ")] == [
        "FAILED point 2: result_cf raised ValueError: model point 2 is refused: column"
        " 'issue_age' has the value 'abc', allowed is a whole number >= 0"]
    (stdout_without, stderr_without), code = results["without"]
    assert code == 0, stderr_without
    assert int(parse_output(stdout)["model points"]) == len(lines) - 2
    assert parse_output(stdout)["sha256"] == parse_output(stdout_without)["sha256"]
