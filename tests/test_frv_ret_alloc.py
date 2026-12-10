"""The final surplus allotment at *Rentenbeginn* of the FRV (``technical-notes.md`` of the
product, "The final surplus allotment at Rentenbeginn").

A point with ``term_bonus_pp_init`` above 0 gets ``ret_alloc_pp()`` = that amount at
*Rentenbeginn*: it raises the capital converted into the annuity, ``(av_maturity_pp() +
allotment)``, and the share not annuitised is paid as capital by the insurer, the cell
``ret_alloc_strain(t)``, in ``claims(t, "MATURITY")`` and as a cost in ``net_cf``.  On 0 every
cell keeps its old expression.

Point 18 ships with ``term_bonus_pp_init`` 120 and annuitises its whole account; the tests read
it and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

FRV = "fondsgebundene_rentenversicherung"
POINT = 18
ALLOC = 120.0


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """Point 18 as shipped (full annuitisation), with ``annuitize_share`` 0.5, and each of the
    two with ``term_bonus_pp_init`` 0, a model of a scratch copy each."""
    base = tmp_path_factory.mktemp("frv_ret_alloc")
    models, items = {}, {}
    for name, changes in (("full", {}), ("half", {"annuitize_share": "0.5"}),
                          ("full0", {"term_bonus_pp_init": "0.0"}),
                          ("half0", {"annuitize_share": "0.5", "term_bonus_pp_init": "0.0"})):
        folder = product_copy(base, FRV, name)
        if changes:
            edit_point(folder, POINT, **changes)
        models[name] = mx.read_model(folder / MODELS[FRV], name="FrvRetAlloc_" + name)
        items[name] = models[name].Projection[POINT]
    yield items
    for model in models.values():
        model.close()


def test_the_allotment_is_the_stated_entitlement_and_nil_on_0(runs):
    assert runs["full"].ret_alloc_pp() == ALLOC
    assert runs["half"].ret_alloc_pp() == ALLOC
    assert runs["full0"].ret_alloc_pp() == 0.0
    assert runs["half0"].ret_alloc_pp() == 0.0
    assert runs["full0"].ret_alloc_strain(runs["full0"].payout_t() - 1) == 0.0


@pytest.mark.parametrize("name", ["full", "half"])
def test_the_annuity_rises_in_the_ratio_of_the_capital_with_the_allotment(runs, name):
    item, base = runs[name], runs[name + "0"]
    av = item.av_maturity_pp()
    assert av == base.av_maturity_pp()
    ratio = (av + ALLOC) / av
    assert item.annuity_mth_pp() == pytest.approx(base.annuity_mth_pp() * ratio, rel=1e-12)
    assert item.payout_guar_pp() == pytest.approx(base.payout_guar_pp() * ratio, rel=1e-12)
    assert item.payout_capital_pp() == pytest.approx(
        (av + ALLOC) * item.annuitised_share(), rel=1e-12)
    start = item.payout_t()
    for t in (start, start + 1, start + 100):
        assert item.annuity_payments(t) == pytest.approx(
            base.annuity_payments(t) * ratio, rel=1e-9)


def test_the_capital_rises_by_the_unannuitised_part_of_the_allotment(runs):
    t = runs["half"].payout_t() - 1
    half, half0 = runs["half"], runs["half0"]
    n = half.pols_maturity(t)
    assert n > 0.0
    assert half.ret_alloc_strain(t) == pytest.approx(n * ALLOC * 0.5, rel=1e-12)
    assert half.claims(t, "MATURITY") - half0.claims(t, "MATURITY") == pytest.approx(
        n * ALLOC * 0.5, rel=1e-9)
    assert half.net_cf(t) - half0.net_cf(t) == pytest.approx(-n * ALLOC * 0.5, rel=1e-9)
    # nothing else of the month pays the allotment, and the full annuitisation pays no capital
    assert runs["full"].ret_alloc_strain(t) == 0.0
    assert runs["full"].claims(t, "MATURITY") == runs["full0"].claims(t, "MATURITY")


@pytest.mark.parametrize("name", ["full", "half"])
def test_all_checks_hold_with_the_allotment(runs, name):
    item = runs[name]
    for check in ("check_net_cf", "check_benefit_funding"):
        assert getattr(item, check)(), check
    s = item.payout_t()
    for t in (0, s - 2, s - 1, s, s + 1, s + 50):
        assert item.check_net_cf_resid(t) == pytest.approx(0.0, abs=1e-6)
        assert item.check_benefit_funding_resid(t) == pytest.approx(0.0, abs=1e-6)


def test_on_0_every_cell_keeps_the_old_expression(runs):
    for name in ("full0", "half0"):
        item = runs[name]
        share = item.annuitised_share()
        av = item.av_maturity_pp()
        factor, unit = item.rentenfaktor_applied(), item.param("rf_unit")
        assert item.annuity_mth_pp() == av * share * factor / unit
        assert item.payout_guar_pp() == av * factor / unit
        assert item.payout_capital_pp() == av * share
        t = item.payout_t() - 1
        assert item.claims(t, "MATURITY") == (
            item.pols_maturity(t) * item.av_release_pp(t) * (1.0 - share))
        for u in (0, t, t + 1):
            for value in (item.ret_alloc_strain(u), item.claims(u, "MATURITY"),
                          item.net_cf(u), item.check_net_cf_resid(u),
                          item.check_benefit_funding_resid(u)):
                assert value is not None
