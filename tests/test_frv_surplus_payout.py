"""The surplus of the annuity in payment of the FRV (``technical-notes.md`` of the product,
"The surplus of the annuity in payment").

Under ``surplus_use_payout`` ``rentenzuwachs`` on a contract that annuitises, the annuity rises
each year on the anniversary of *Rentenbeginn*: the product's ``payout_sur_pp_mth(t)`` is the
guaranteed annuity times ``(1.015 ** j - 1)``, ``j`` the completed years of payment, so nothing in
the first year.  The extra annuity stands in ``claims_annuity``; on ``none``, on a full capital
choice and on the uses that pay no surplus annuity nothing changes.

Point 18 ships with ``rentenzuwachs`` and annuitises its whole account; the tests read it and
change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

FRV = "fondsgebundene_rentenversicherung"
POINT = 18
GROWTH = 1.015


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """The point under ``rentenzuwachs`` as shipped, under ``none``, under ``bonusrente``, and
    point 13 (full capital choice) under ``rentenzuwachs``, each a model of a scratch copy."""
    base = tmp_path_factory.mktemp("frv_surplus_payout")
    models, points = {}, {}
    for name, point, use in (("rentenzuwachs", POINT, None), ("none", POINT, "none"),
                             ("bonusrente", POINT, "bonusrente"),
                             ("kapital", 13, "rentenzuwachs")):
        folder = product_copy(base, FRV, name)
        if use is not None:
            edit_point(folder, point, surplus_use_payout=use)
        points[name] = point
        models[name] = mx.read_model(folder / MODELS[FRV], name="FrvSurplus_" + name)
    yield {name: (model, model.Projection[points[name]])
           for name, model in models.items()}
    for model in models.values():
        model.close()


def months(item):
    s = item.payout_t()
    return [s, s + 11, s + 12, s + 13, s + 24, s + 25, s + 300, item.proj_len() - 1]


def test_the_rise_is_the_guaranteed_annuity_times_the_growth_and_nil_in_the_first_year(runs):
    item = runs["rentenzuwachs"][1]
    guar = item.payout_guar_pp()
    assert guar > 0.0
    start = item.payout_t()
    for t in months(item):
        j = (t - start) // 12
        assert item.payout_sur_pp_mth(t) == pytest.approx(guar * (GROWTH ** j - 1.0), rel=1e-12)
    assert item.payout_sur_pp_mth(start + 11) == 0.0
    assert item.payout_sur_pp_mth(start + 12) > 0.0
    assert item.payout_sur_pp_mth(start - 1) == 0.0
    assert item.param("sur_ann_growth") == 0.015


def test_the_first_year_equals_none_and_the_extra_annuity_stands_in_claims_annuity(runs):
    item, none = runs["rentenzuwachs"][1], runs["none"][1]
    start = item.payout_t()
    for t in range(start - 2, start + 12):
        assert item.annuity_payments(t) == none.annuity_payments(t)
    for t in months(item):
        extra = item.claims_annuity_bonus(t)
        assert item.annuity_payments(t) == pytest.approx(
            none.annuity_payments(t) + extra, rel=1e-12)
    later = start + 300
    assert item.claims_annuity_bonus(later) > 0.0
    assert item.annuity_payments(later) > none.annuity_payments(later)
    assert item.payout_outgo(later) - none.payout_outgo(later) == pytest.approx(
        item.claims_annuity_bonus(later), rel=1e-9)


def test_all_checks_hold_under_rentenzuwachs(runs):
    item = runs["rentenzuwachs"][1]
    for name in ("check_net_cf", "check_benefit_funding"):
        assert getattr(item, name)(), name
    for t in months(item):
        assert item.check_net_cf_resid(t) == pytest.approx(0.0, abs=1e-6)
        assert item.check_benefit_funding_resid(t) == pytest.approx(0.0, abs=1e-6)


def test_none_pays_no_surplus_annuity_and_every_column_is_the_core_s(runs):
    item, none = runs["rentenzuwachs"][1], runs["none"][1]
    for t in months(none):
        assert none.payout_sur_pp_mth(t) == 0.0
        assert none.claims_annuity_bonus(t) == 0.0
        assert none.annuity_payments(t) == none.claims_annuity(t) + none.claims_guarantee(t)
    # the use leaves every other column of the statement as it is
    for t in months(none):
        for label, cell in none.result_cf_columns():
            if label in ("claims_annuity", "net_cf", "liability_cf"):
                continue
            assert cell(t) == dict(item.result_cf_columns())[label](t), (label, t)


def test_the_other_uses_and_a_full_capital_choice_pay_no_surplus_annuity(runs):
    for name in ("bonusrente", "kapital"):
        item = runs[name][1]
        for t in months(item):
            assert item.payout_sur_pp_mth(t) == 0.0
            assert item.annuity_payments(t) is not None
            assert item.annuity_payments(t) == item.claims_annuity(t) + item.claims_guarantee(t)
