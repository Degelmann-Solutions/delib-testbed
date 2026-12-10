"""The Rentenzuwachs of the Riester-Rente: ``surplus_use_payout`` ``rentenzuwachs`` on a
contract before *Rentenbeginn* raises the annuity from surplus each year on the anniversary
of *Rentenbeginn* by the guaranteed annuity times ``1.015 ** j - 1``; on ``none`` and on the
values that act on nothing the cell is the core's.  The tests change a scratch copy of
shipped point 6 only."""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

RIESTER = "riester_rente"
POINT = 6
USES = ("rentenzuwachs", "none", "konstant", "bonusrente", "bar")


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-growth"), RIESTER)
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterGrowthProbe")
    yield folder, model
    model.close()


@pytest.fixture(scope="module")
def zuwachs(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("riester-growth-on"), RIESTER)
    edit_point(folder, POINT, surplus_use_payout="rentenzuwachs")
    model = mx.read_model(folder / MODELS[RIESTER], name="RiesterGrowthOn")
    yield model
    model.close()


def test_the_annuity_rises_each_year_by_the_share_of_the_guaranteed_annuity(zuwachs):
    item = zuwachs.Projection[POINT]
    assert item.surplus_use_payout() == "rentenzuwachs" and not item.is_payout_init()
    guar = item.payout_guar_pp()
    assert guar > 0.0
    seen = set()
    for t in range(item.proj_len()):
        months = item.annuity_months(t)
        if months < 0:
            assert item.payout_sur_pp_mth(t) == 0.0, t
            continue
        j = months // 12
        seen.add(j)
        assert item.payout_sur_pp_mth(t) == pytest.approx(guar * (1.015 ** j - 1.0),
                                                          rel=1e-12), t
        if j == 0:
            assert item.claims_annuity_bonus(t) == 0.0, t
    assert len(seen) > 2
    assert any(item.claims_annuity_bonus(t) > 0.0 for t in range(item.proj_len()))


def test_none_leaves_every_cell_the_cores(probe, zuwachs):
    _, model = probe
    item, grown = model.Projection[POINT], zuwachs.Projection[POINT]
    assert item.surplus_use_payout() == "none"
    for t in range(item.proj_len()):
        assert item.payout_sur_pp_mth(t) == 0.0, t
        assert item.claims_annuity_bonus(t) == 0.0, t
        assert item.net_cf(t) is not None
        assert grown.payout_guar_inst_pp(t) == item.payout_guar_inst_pp(t), t
