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
  ``annuity``; the current factor RV's own, the factor of its table (RV overrides
  ``rf_curr``, its table staying the current factor);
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


def converted(item, stated):
    """The stated factor restated for the start that is: the point's shift (RV's point 22 is
    moved twelve months earlier) lowers it by the ratio of the two present values."""
    return (stated * item.annuity_pv(item.payout_start_mth(), "annuity")
            / item.annuity_pv(item.ret_start_mth(), "annuity"))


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
    guar = converted(item, 28.0)
    assert guar < 28.0
    assert (item.rf_guar_pp(), item.rf_int(), item.rf_form()) == (guar, 0.0125, "guar_only")
    year = item.rf_calendar_year()
    assert year == item.issue_year() + item.ret_start_mth() // 12 == 2058
    assert item.rf_generation() == "2025"
    assert item.rf_curr_rate() == item.generation_rate("2025") == 0.01
    assert item.rf_guar() == guar == item.rf_applied()
    assert item.rf_annuity_mth_pp(50000.0) == 50000.0 * item.annuitised_share() * guar / 10000.0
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
        current = item.annuity_rate_curr()
        assert item.rf_curr() == current
        assert 1.0 < current < 99.0
        guar = converted(item, float(stated))
        assert item.rf_guar() == guar
        expected = {"guar_max": max(guar, current), "guar_only": guar,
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
        assert item.rf_curr() == item.annuity_rate_curr()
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


def test_the_guaranteed_factor_follows_a_moved_rentenbeginn(tmp_path):
    """RV's points 1 and 2 of a scratch copy with ``ret_shift_m`` -12 and 12: the factor of the
    column is restated for the start that is, ``rf_guar() x annuity_pv(start) = column x
    annuity_pv(agreed)``, lower for the earlier start and higher for the later; a point
    without a shift reads exactly the column."""
    folder = product_copy(tmp_path, RV, name="RfMoved")
    edit_point(folder, 1, ret_shift_m="-12")
    edit_point(folder, 2, ret_shift_m="12")
    model = mx.read_model(folder / MODELS[RV], name="RfMoved")
    try:
        projection = model.Projection
        for point, sign in ((1, -1), (2, 1)):
            item = projection[point]
            stated = float(item.model_point()["rf_guar_pp"])
            agreed, actual = item.payout_start_mth(), item.ret_start_mth()
            assert actual == agreed + 12 * sign
            assert item.rf_guar() * item.annuity_pv(actual, "annuity") == pytest.approx(
                stated * item.annuity_pv(agreed, "annuity"), rel=1e-12)
            assert (item.rf_guar() < stated) if sign < 0 else (item.rf_guar() > stated)
            assert item.rf_guar_pp() == item.rf_guar() is not None
        for point in (3, 4):
            item = projection[point]
            assert item.ret_start_mth() == item.payout_start_mth()
            assert item.rf_guar() == float(item.model_point()["rf_guar_pp"])
    finally:
        model.close()
