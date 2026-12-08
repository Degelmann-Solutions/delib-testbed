"""The annuity role and the age shift by year of birth (``docs/core.md``, "The table factory",
"The annuity role and the age shift by year of birth").

- Without a file ``param_age_shift.csv`` no life has an age shift by year of birth: on every
  shipped point of a product without the file ``age_shift_at`` gives 0 for every table
  choice, both sexes and both lives, and in a scratch copy it reads neither the year of
  birth nor the generation of the point. The products whose rules ship the file (RV,
  Riester, Sofort) give every shipped point and life the shift of the row of the file that
  holds for its generation, sex and year of birth, 0 where none holds.
- The annuity role: Riester, FRV and the Indexpolice lead the item ``annuity_mort_table``,
  whose table their access reads; every other product with a main role reads the table and
  the access of the main role there.
- In a scratch copy with one row for the year of birth of a shipped point, the rate the
  main role reads for that point is the rate of the base table at the shifted age, read in
  the product as shipped, and the rate of a point of another year is as shipped; the same
  for the annuity role of Riester, whose own payout cell ``annuity_mort_rate`` reads the
  role's keyed access and its shift since the annuitant table of its generations 2002 and
  2004. A row that names the point's generation acts on it, one of another generation does
  not.
- The loader refuses a file with other columns, an item that is no table choice or stands in
  no layer of the tariff type, a key outside its list, a year or a shift that is no whole
  number, an interval whose first year lies after its last and two rows that can hold for
  one life, each with a ``ValueError`` naming the file.
- The usage scan counts a literal ``age_shift_at("<item>", ...)`` as a read of the item of
  the file and reports an item no reachable cell reads so.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import csv

import modelx as mx
import pytest

from helpers import MODELS, edit_point, param_usage, product_copy

FRV = "fondsgebundene_rentenversicherung"
RIESTER = "riester_rente"
KLV = "kapitallebensversicherung"
RLV = "risikolebensversicherung"
SHIFT_HEADER = ("item,tariff_generation,sex,birth_year_from,birth_year_to,age_shift,basis,"
                "provenance\n")
# FRV's point 1, a man born 1990 of the generation 2025, and point 3, a man born 1997.
POINT, OTHER = 1, 3
AGES = range(30, 100)


# The products whose rules ship a file ``param_age_shift.csv``: the classic annuity for its
# generations 1987, 1994, 2000 and 2004, Riester for the annuitant table of its generations
# 2002 and 2004, Sofort for its generations 1987, 1994, 2000 and 2004.
SHIFTS_SHIPPED = ("klassische_rentenversicherung", RIESTER, "sofortrente")

# The products whose rules lead the item ``annuity_mort_table`` in their tariff-type file:
# Riester (its annuitant table), FRV and the Indexpolice (their annuitants in payment on
# ``dav2004r_proxy`` from Rentenbeginn).
ANNUITY_LED = (FRV, "indexpolice", RIESTER)


def shipped_shift(model, item, generation, sex_code, year) -> int:
    """The age shift by year of birth the product's shipped ``param_age_shift.csv`` gives the
    choice ``item`` for a life of ``generation`` and ``sex_code``: the shift of the row whose
    generation and sex are ``-`` or the life's and whose interval of birth years holds the
    year ``year()``, read only where such a row is; 0 where none holds or the product ships
    no file."""
    path = model.Data.param_age_shift_path()
    if not path.exists():
        return 0
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["item"] == item
                and row["tariff_generation"] in ("-", generation)
                and row["sex"] in ("-", sex_code)]
    if not rows:
        return 0
    born = year()
    held = [int(row["age_shift"]) for row in rows
            if int(row["birth_year_from"]) <= born <= int(row["birth_year_to"])]
    assert len(held) <= 1, (item, generation, sex_code, born)
    return held[0] if held else 0


def write_shifts(folder, *rows: str, header: str = SHIFT_HEADER) -> None:
    """Write ``param_age_shift.csv`` into a scratch copy of a product folder."""
    (folder / "param_age_shift.csv").write_text(
        header + "".join(f"{row},Setzung,[std] test fixture\n" for row in rows),
        encoding="utf-8")


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_the_file_no_life_has_an_age_shift(product, product_models):
    model = product_models(product)
    if product in SHIFTS_SHIPPED:
        assert model.Data.param_age_shift_path().exists()
        assert model.Data.param_age_shift()
    else:
        assert not model.Data.param_age_shift_path().exists()
        assert model.Data.param_age_shift_rows() == []
        assert model.Data.param_age_shift() == {}
    choices = [item for item in model.Data.param_dict() if item.endswith("_table")]
    for point_id in model.Data.model_point_table().index.tolist():
        item = model.Projection[point_id]
        generation = item.tariff_generation()
        for choice in choices:
            for sex in ("M", "F"):
                for life, born in ((1, item.birth_year), (2, item.birth_year2)):
                    assert item.age_shift_at(choice, sex, life) == shipped_shift(
                        model, choice, generation, sex, born), (point_id, choice, sex, life)
                assert item.age_shift_of(choice, "-", sex, 1990) == shipped_shift(
                    model, choice, "-", sex, lambda: 1990)


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_annuity_role_reads_its_item_or_the_main_role(product, product_models):
    model = product_models(product)
    held = "annuity_mort_table" in model.Data.param_dict()
    assert held == (product in ANNUITY_LED)
    item = model.Projection[1]
    assert item.annuity_role_led() == held
    if product == RLV:
        with pytest.raises(Exception, match="mort_table"):
            item.annuity_mort_table_name()
        return
    if held:
        assert item.annuity_mort_table_name() == model.Data.param("annuity_mort_table")
        assert item.annuity_mort_access("F") == (item.annuity_mort_table_name(), 0, 1.0)
    else:
        assert item.annuity_mort_table_name() == item.mort_table_name()
        assert item.annuity_mort_access("F") == item.mort_table_access("F")


def test_the_point_is_read_only_where_a_row_names_it(tmp_path):
    folder = product_copy(tmp_path, FRV)
    copy = mx.read_model(folder / MODELS[FRV], name="AgeShiftLazy")
    try:
        item = copy.Projection[POINT]
        assert item.age_shift_at("mort_table", "M", 1) == 0
        assert len(item.cells["birth_year"]) == 0
        assert len(item.cells["tariff_generation"]) == 0
    finally:
        copy.close()
    folder = product_copy(tmp_path, FRV, name="frv_years")
    write_shifts(folder, "mort_table,-,-,1990,1990,2")
    copy = mx.read_model(folder / MODELS[FRV], name="AgeShiftYears")
    try:
        item = copy.Projection[POINT]
        assert item.age_shift_at("mort_table", "M", 1) == 2
        assert len(item.cells["birth_year"]) == 1
        assert len(item.cells["tariff_generation"]) == 0
    finally:
        copy.close()


def test_a_row_for_the_year_of_a_point_shifts_the_base_table_for_it_alone(tmp_path,
                                                                           product_models):
    shipped = product_models(FRV)
    assert shipped.Projection[POINT].birth_year() == 1990
    assert shipped.Projection[OTHER].birth_year() == 1997
    folder = product_copy(tmp_path, FRV)
    write_shifts(folder, "mort_table,-,M,1988,1991,2", "mort_table,-,F,1990,1990,-3")
    copy = mx.read_model(folder / MODELS[FRV], name="AgeShiftMain")
    try:
        assert copy.Data.param_age_shift() == {
            "mort_table": (("-", "M", 1988, 1991, 2), ("-", "F", 1990, 1990, -3))}
        item, base = copy.Projection[POINT], shipped.Projection[POINT]
        table = base.mort_table_name()
        assert item.mort_table_access("M") == (table, 2, 1.0)
        assert item.mort_table_access("F") == (table, -3, 1.0)
        for x in AGES:
            assert item.mort_rate_table("M", x) == base.mort_rate_table("M", x + 2)
            assert item.mort_rate_table("F", x) == base.mort_rate_table("F", x - 3)
            assert item.mort_rate_at_age(x) == base.mort_rate_at_age(x + 2)
        other, other_base = copy.Projection[OTHER], shipped.Projection[OTHER]
        assert other.mort_table_access("M") == (table, 0, 1.0)
        for x in AGES:
            assert other.mort_rate_table("M", x) == other_base.mort_rate_table("M", x)
            assert other.mort_rate_table("F", x) == other_base.mort_rate_table("F", x)
    finally:
        copy.close()


def test_a_row_of_a_generation_acts_on_its_points_alone(tmp_path, product_models):
    shipped = product_models(FRV).Projection[POINT]
    assert shipped.tariff_generation() == "2025"
    folder = product_copy(tmp_path, FRV)
    write_shifts(folder, "mort_table,2025,-,1980,1995,1", "mort_table,2015,-,1980,1995,4")
    copy = mx.read_model(folder / MODELS[FRV], name="AgeShiftGeneration")
    try:
        item = copy.Projection[POINT]
        assert item.age_shift_at("mort_table", "M", 1) == 1
        assert item.age_shift_of("mort_table", "2015", "M", 1990) == 4
        assert item.age_shift_of("mort_table", "2017", "M", 1990) == 0
        for x in AGES:
            assert item.mort_rate_table("M", x) == shipped.mort_rate_table("M", x + 1)
    finally:
        copy.close()


def test_the_annuity_role_reads_its_shift_and_riester_s_own_cell_reads_it_too(tmp_path,
                                                                             product_models):
    shipped = product_models(RIESTER).Projection[1]
    assert (shipped.birth_year(), shipped.sex()) == (1977, "F")
    folder = product_copy(tmp_path, RIESTER)
    write_shifts(folder, "annuity_mort_table,-,F,1970,1979,-1")
    copy = mx.read_model(folder / MODELS[RIESTER], name="AgeShiftAnnuity")
    try:
        item = copy.Projection[1]
        table = shipped.annuity_mort_table_name()
        assert item.annuity_mort_access("F") == (table, -1, 1.0)
        assert item.annuity_mort_access("M") == (table, 0, 1.0)
        for x in AGES:
            assert item.annuity_mort_rate_table("F", x) == shipped.annuity_mort_rate_table(
                "F", x - 1)
            assert item.annuity_mort_rate_table("M", x) == shipped.annuity_mort_rate_table(
                "M", x)
            # Riester's own payout rate reads the access of the role and its shift: the
            # rate of its table at the shifted age, the rate of a man as shipped
            assert item.annuity_mort_rate("F", x) == item.annuity_mort_rate_table("F", x)
            assert item.annuity_mort_rate("F", x) == shipped.annuity_mort_rate("F", x - 1)
            assert item.annuity_mort_rate("M", x) == shipped.annuity_mort_rate("M", x)
        # The main role keeps its rate: the row names the item of the annuity role.
        assert item.mort_table_access("F") == shipped.mort_table_access("F")
        # Riester's own best estimate in payout reads the shift in its own cell
        # ``annuity_mort_rate`` (the annuitant table of the generations 2002 and 2004); its
        # Rentenfaktor reads the insured's through the core's access of the purpose annuity
        # (docs/core.md, "The Riester-Rente on the payout of the core"), and the core's
        # survivor that of the second life (docs/core.md, "The benefits after a death in
        # payment").
        assert item.ann_factor() != shipped.ann_factor()
        usage = param_usage.scan(copy)
        assert usage.shift_reads["annuity_mort_table"] == {"annuity_mort_access",
                                                            "annuity_mort_access2",
                                                            "annuity_mort_rate"}
    finally:
        copy.close()


REFUSED = {
    "columns": ((), "item,tariff_generation,sex,birth_year_from,birth_year_to,shift,basis,"
                    "provenance\n", "has the columns"),
    "no choice": (("unisex_mix_male,-,-,1980,1990,1",), None, "no table choice"),
    # BU's role of the lives in claim, a table choice FRV leads in no file
    "no layer": (("mort_dis_table,-,-,1980,1990,1",), None, "stands in no file"),
    "generation": (("mort_table,1999,-,1980,1990,1",), None, "the tariff_generation '1999'"),
    "sex": (("mort_table,-,U,1980,1990,1",), None, "the sex 'U'"),
    "year": (("mort_table,-,-,1980.5,1990,1",), None, "birth_year_from '1980.5'"),
    "shift": (("mort_table,-,-,1980,1990,x",), None, "age_shift 'x'"),
    "order": (("mort_table,-,-,1990,1980,1",), None, "the first after the last"),
    "overlap": (("mort_table,-,M,1980,1990,1", "mort_table,2025,-,1990,1995,2"), None,
                "can both hold for one life"),
}


def test_the_loader_refuses_what_the_file_may_not_hold(tmp_path):
    folder = product_copy(tmp_path, FRV)
    write_shifts(folder, "mort_table,-,M,1980,1989,1", "mort_table,-,M,1990,1995,2",
                 "mort_table,2015,F,1980,1995,3")
    copy = mx.read_model(folder / MODELS[FRV], name="AgeShiftRefused")
    try:
        assert len(copy.Data.param_age_shift()["mort_table"]) == 3
        for case, (rows, header, message) in REFUSED.items():
            write_shifts(folder, *rows, header=header or SHIFT_HEADER)
            copy.Data.param_age_shift_rows.clear()
            copy.Data.param_age_shift.clear()
            with pytest.raises(Exception) as raised:
                copy.Data.param_age_shift()
            text = str(raised.value) + "".join(
                str(arg) for arg in getattr(raised.value, "args", ()))
            assert "param_age_shift.csv" in text and message in text, (case, text)
    finally:
        copy.close()


def test_the_scan_counts_a_literal_read_and_reports_an_unread_item(tmp_path):
    folder = product_copy(tmp_path, FRV)
    write_shifts(folder, "mort_table,-,M,1980,1995,1")
    copy = mx.read_model(folder / MODELS[FRV], name="AgeShiftScan")
    try:
        usage = param_usage.scan(copy)
        assert usage.problems == []
        assert usage.age_shifts == {"mort_table": (("-", "M", 1980, 1995, 1),)}
        assert "mort_table_access" in usage.shift_reads["mort_table"]
    finally:
        copy.close()
    folder = product_copy(tmp_path, KLV)
    write_shifts(folder, "mort_table,-,M,1980,1995,1")
    copy = mx.read_model(folder / MODELS[KLV], name="AgeShiftScanKlv")
    try:
        usage = param_usage.scan(copy)
        assert ("item 'mort_table' of param_age_shift.csv is read by no reachable cell"
                " through age_shift_at or age_shift_of") in usage.problems
    finally:
        copy.close()


RV = "klassische_rentenversicherung"


def test_the_annuity_base_table_is_read_with_the_shift_of_the_year_of_birth_and_ends_at_120(
        tmp_path):
    """The classic annuity's generations 1994, 2000 and 2004 read ``dav1994r_proxy`` at the
    attained age plus the shift of the year of birth; beyond the table's last age a shifted
    read is a certainty."""
    # point 1: a man born 1977; the copy moves him to the generation 2000 and, for a positive
    # shift, to 1945 (shift 1); point 2: a woman born 1972, moved to 2004 (shift -2).
    folder = product_copy(tmp_path, RV)
    edit_point(folder, 1, tariff_generation="2000", birth_year="1945")
    edit_point(folder, 2, tariff_generation="2004")
    copy = mx.read_model(folder / MODELS[RV], name="RvBaseTable")
    try:
        base = copy.Projection[1]
        assert base.tariff_generation() == "2000"
        assert base.mort_table_access("M") == ("dav1994r_proxy", 1, 1.0)
        for x in range(30, 119):
            assert base.mort_rate_table("M", x) == base.mort_rate_table_of(
                "dav1994r_proxy", "M", x + 1, 0, 1.0)
        assert base.mort_rate_table("M", 65) != base.mort_rate_table_of(
            "dav1994r_proxy", "M", 65, 0, 1.0)
        assert base.mort_rate_table_of("dav1994r_proxy", "M", 65, 0, 1.0) == pytest.approx(
            0.00914, abs=5e-6)
        assert base.mort_rate_table_of("dav1994r_proxy", "F", 65, 0, 1.0) == pytest.approx(
            0.00501, abs=5e-6)
        # at 120 and beyond, with a shift
        assert base.mort_rate_table("M", 119) == 1.0   # shifted age 120
        assert base.mort_rate_table("M", 120) == 1.0
        assert base.mort_rate_table_of("dav1994r_proxy", "M", 120, 0, 1.0) == 1.0
        assert base.mort_rate_table_of2("dav1994r_proxy", "M", 119, 1, 1.0) == 1.0
        woman = copy.Projection[2]
        assert woman.tariff_generation() == "2004"
        assert woman.birth_year() == 1972
        assert woman.mort_table_access("F") == ("dav1994r_proxy", -2, 1.0)
        for x in range(30, 119):
            assert woman.mort_rate_table("F", x) == woman.mort_rate_table_of(
                "dav1994r_proxy", "F", x - 2, 0, 1.0)
        assert woman.mort_rate_table("F", 120) == 1.0      # the attained age is the last
        assert woman.mort_rate_table("F", 121) == 1.0
        assert woman.mort_rate_table("F", 122) == 1.0      # the shifted age 120
        assert woman.mort_rate_table_of("dav1994r_proxy", "F", 120, 0, 1.0) == 1.0
        # a generation of the other tariffs keeps its table and its trend
        other = copy.Projection[3]
        assert other.tariff_generation() == "2025"
        assert other.mort_table_access("M") == ("dav2004r_proxy", 0, 1.0)
    finally:
        copy.close()


def test_the_1987_base_table_is_read_with_the_shift_of_the_year_of_birth(tmp_path):
    """The generation 1987 of the classic annuity reads ``st1987r_proxy`` at the attained age
    plus the shift of the year of birth; the other generations keep their table."""
    # point 1: a man born 1977 (shift -2), moved to the generation 1987
    folder = product_copy(tmp_path, RV)
    edit_point(folder, 1, tariff_generation="1987")
    copy = mx.read_model(folder / MODELS[RV], name="RvBase1987")
    try:
        base = copy.Projection[1]
        assert base.tariff_generation() == "1987"
        assert base.mort_table_access("M") == ("st1987r_proxy", -2, 1.0)
        for x in range(30, 119):
            assert base.mort_rate_table("M", x) == base.mort_rate_table_of(
                "st1987r_proxy", "M", x - 2, 0, 1.0)
        assert base.mort_rate_table_of("st1987r_proxy", "M", 65, 0, 1.0) == pytest.approx(
            0.01097, abs=5e-6)
        assert base.mort_rate_table_of("st1987r_proxy", "F", 65, 0, 1.0) == pytest.approx(
            0.00601, abs=5e-6)
        assert base.mort_rate_table_of("st1987r_proxy", "M", 65, 0, 1.0) == pytest.approx(
            1.2 * base.mort_rate_table_of("dav1994r_proxy", "M", 65, 0, 1.0), rel=1e-6)
        assert base.mort_rate_table("M", 122) == 1.0
        other = copy.Projection[3]
        assert other.mort_table_access("M") == ("dav2004r_proxy", 0, 1.0)
    finally:
        copy.close()
