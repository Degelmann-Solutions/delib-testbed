"""The *Rentenfaktor* of the core (``docs/core.md``, "The present value of an annuity and the
*Rentenfaktor*").

- On every shipped point of a product with a *Rentenbeginn*, the read cells ``rf_int`` and
  ``rf_form`` are the columns; the generation of the current factor is the one whose window
  of ``generation_table.csv`` holds the calendar year of *Rentenbeginn*, the last one behind
  the last window, and without the table (KLV) the point's.
- In scratch copies of RV whose point 22 carries the values of ``helpers.RV_PAYOUT_POINTS``
  (RV's schema points take the columns RV reads from their points of descent) and other
  values in the columns, the factors
  follow ``rf_form``: the guaranteed factor is the stated one, or on 0 the factor of the
  present value on the bases of the contract at ``rf_int`` or the interest of the purpose
  ``annuity``; the current factor that of the present value on the generation's bases;
  ``guar_max`` takes the greater, ``guar_only`` and ``current_only`` the one they name, and
  another value of the list raises with its name. The monthly annuity is the capital times
  the share times the factor over 10 000.
- A copy with other windows takes the generation whose window holds the year, the first
  before the first window.
- The usage scan counts a literal ``param_at("<item>", ...)`` as a read of the item and a
  literal ``table_access_at("<item>", ...)`` as a keyed read, and either by a computed name
  as a problem.

The tests read shipped points and change scratch copies only.
"""
from __future__ import annotations

import ast

import modelx as mx
import pytest

from helpers import MODELS, RV_PAYOUT_POINTS, edit_point, param_usage, product_copy, set_points

RV = "klassische_rentenversicherung"
KLV = "kapitallebensversicherung"
POINT = 22
GENERATIONS_HEADER = "tariff_generation,first_issue_year,last_issue_year,rechnungszins,provenance\n"


def factor(item, rate, access_m, access_f):
    """10 000 over twelve times the present value of the point's annuity at its start."""
    value = item.annuity_pv_of(item.annuity_start_mth(), item.annuity_cycle(),
                               item.annuity_timing(), item.guarantee_period_m(),
                               item.annuity_term_m(), item.annuity_esc_rate(), rate,
                               access_m, access_f)
    return 10000.0 / (12.0 * value)


def copy_with(tmp_path, name, **changes):
    """A scratch copy of RV whose points carry the values of ``helpers.RV_PAYOUT_POINTS`` and
    whose point 22 the ``changes`` besides."""
    folder = product_copy(tmp_path, RV, name=name)
    set_points(folder, RV_PAYOUT_POINTS)
    if changes:
        edit_point(folder, POINT, **changes)
    return mx.read_model(folder / MODELS[RV], name=name)


def test_the_point_reads_its_columns_and_its_generation(tmp_path, product_models):
    copy = copy_with(tmp_path, "rf_point")
    try:
        check_the_point(copy.Projection[POINT], product_models)
    finally:
        copy.close()


def check_the_point(item, product_models):
    assert (item.rf_guar_pp(), item.rf_int(), item.rf_form()) == (28.0, 0.0125, "guar_only")
    year = item.rf_calendar_year()
    assert year == item.issue_year() + item.ret_start_mth() // 12 == 2058
    assert item.rf_generation() == "2025"
    assert item.rf_curr_rate() == item.generation_rate("2025") == 0.01
    assert item.rf_guar() == 28.0 == item.rf_applied()
    assert item.rf_annuity_mth_pp(50000.0) == 50000.0 * item.annuitised_share() * 28.0 / 10000.0
    with pytest.raises(Exception, match="no row for the generation 1942"):
        item.generation_rate("1942")
    klv = product_models(KLV).Projection[1]
    assert klv.rf_generation() == klv.tariff_generation()
    with pytest.raises(Exception, match="no Rentenbeginn"):
        klv.rf_guar()


def test_the_guaranteed_factor_of_0_is_struck_on_the_bases_of_the_contract(tmp_path):
    copy = copy_with(tmp_path, "rf_guar_zero", rf_guar_pp="0.00")
    try:
        item = copy.Projection[POINT]
        basis = (item.annuity_mort_access_basis("M", "annuity"),
                 item.annuity_mort_access_basis("F", "annuity"))
        assert item.rf_guar() == factor(item, 0.0125, *basis)
        assert item.rf_applied() == item.rf_guar()
    finally:
        copy.close()
    copy = copy_with(tmp_path, "rf_int_zero", rf_guar_pp="0.00", rf_int="0.0")
    try:
        item = copy.Projection[POINT]
        basis = (item.annuity_mort_access_basis("M", "annuity"),
                 item.annuity_mort_access_basis("F", "annuity"))
        assert item.rf_guar() == factor(item, item.rechnungszins(), *basis)
        assert item.rf_guar() != factor(item, 0.0125, *basis)
    finally:
        copy.close()


@pytest.mark.parametrize("stated, form", [("99.00", "guar_max"), ("1.00", "guar_max"),
                                          ("1.00", "guar_only"), ("99.00", "current_only")])
def test_the_applied_factor_follows_rf_form(stated, form, tmp_path):
    changes = {"rf_guar_pp": stated}
    if form != "guar_only":
        changes["rf_form"] = form
    copy = copy_with(tmp_path, f"rf_{form}_{stated.split('.')[0]}", **changes)
    try:
        item = copy.Projection[POINT]
        generation = item.rf_generation()
        current = factor(item, item.generation_rate(generation),
                         item.annuity_mort_access_gen("M", generation),
                         item.annuity_mort_access_gen("F", generation))
        assert item.rf_curr() == current
        assert 1.0 < current < 99.0
        assert item.rf_guar() == float(stated)
        expected = {"guar_max": max(float(stated), current), "guar_only": float(stated),
                    "current_only": current}[form]
        assert item.rf_applied() == expected
        assert item.rf_annuity_mth_pp(20000.0) == 20000.0 * item.annuitised_share() * (
            expected) / 10000.0
    finally:
        copy.close()


def test_another_value_of_the_list_raises_with_its_name(tmp_path):
    copy = copy_with(tmp_path, "rf_share", rf_form="share_of_current")
    try:
        with pytest.raises(Exception, match="rf_form share_of_current is not modelled"):
            copy.Projection[POINT].rf_applied()
    finally:
        copy.close()


def test_the_generation_is_the_one_whose_window_holds_the_year(tmp_path):
    folder = product_copy(tmp_path, RV)
    (folder / "generation_table.csv").write_text(
        GENERATIONS_HEADER
        + "1987,2040,2057,0.0350,test fixture\n"
        + "2017,2058,2065,0.0090,test fixture\n"
        + "2025,2066,2070,0.0100,test fixture\n", encoding="utf-8")
    copy = mx.read_model(folder / MODELS[RV], name="RfWindows")
    try:
        item = copy.Projection[POINT]
        assert item.rf_generation() == "2017"
        assert item.rf_curr_rate() == 0.009
        assert item.rf_curr() == factor(item, 0.009, item.annuity_mort_access_gen("M", "2017"),
                                        item.annuity_mort_access_gen("F", "2017"))
    finally:
        copy.close()
    folder = product_copy(tmp_path, RV, name="rv_before")
    (folder / "generation_table.csv").write_text(
        GENERATIONS_HEADER
        + "2017,2075,2079,0.0090,test fixture\n"
        + "2025,2080,2085,0.0100,test fixture\n", encoding="utf-8")
    copy = mx.read_model(folder / MODELS[RV], name="RfBefore")
    try:
        assert copy.Projection[POINT].rf_generation() == "2017"
        assert copy.Projection[1].rf_generation() == "2017"
    finally:
        copy.close()


def test_the_scan_reads_the_item_of_a_read_at_a_generation():
    assert param_usage._param_reads(ast.parse('param_at("mort_table", g)')) == (
        [("mort_table", True)], False)
    assert param_usage._param_reads(ast.parse("param_at(item, g)")) == ([], True)
    assert param_usage._key_reads(ast.parse('table_access_at("mort_table", g, "M", "-")')) == (
        ["mort_table"], False)
    assert param_usage._key_reads(ast.parse('table_access_at(item, g, "M", "-")')) == (
        [], True)
