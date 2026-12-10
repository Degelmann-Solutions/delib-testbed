"""The use ``bar`` of the BU surplus: the share the *Beitragsverrechnung* would net off is
paid out at every premium due date (``products/berufsunfaehigkeit/technical-notes.md``,
"The surplus paid out under ``bar``").

On a working copy whose point 1 states ``surplus_use`` = ``bar`` the oracle reads the shipped
point beside it, run against run:

- the premium of every month is the shipped premium divided by the ratio ``beitragsverrechnung``
  (the full *Bruttobeitrag*);
- ``surplus_payout`` is the difference of the two, and is not 0.0 in some month;
- ``check_net_cf`` and ``check_prem_split`` hold, and no cell returns ``None``.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

BU = "berufsunfaehigkeit"
POINT = 1
THETA = 0.7


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection[POINT]


@pytest.fixture(scope="module")
def barred(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-bar"), BU)
    edit_point(folder, POINT, surplus_use="bar")
    model = mx.read_model(folder / MODELS[BU], name="BuSurplusBar")
    try:
        yield model.Projection[POINT]
    finally:
        model.close()


def test_the_premium_is_the_full_gross_premium_and_the_difference_is_paid_out(shipped, barred):
    assert float(shipped.model_point()["beitragsverrechnung"]) == THETA
    assert barred.beitragsverrechnung() == 1.0
    paid = 0
    for t in range(barred.proj_len()):
        premiums = barred.premiums(t)
        assert premiums == pytest.approx(shipped.premiums(t) / THETA, rel=1e-12, abs=1e-12), t
        assert barred.surplus_payout(t) == pytest.approx(premiums - shipped.premiums(t),
                                                         rel=1e-9, abs=1e-9), t
        assert shipped.surplus_payout(t) == 0.0
        assert barred.surplus_share_inst_pp(t) is not None
        paid += barred.surplus_payout(t) != 0.0
    assert paid
    assert barred.check_net_cf()
    assert barred.check_prem_split()
    assert all(barred.check_prem_split_resid(t) == 0.0 for t in range(barred.proj_len()))


def test_the_neutral_use_is_untouched(shipped):
    assert shipped.beitragsverrechnung() == THETA
    assert all(shipped.surplus_share_inst_pp(t) == 0.0 for t in range(shipped.proj_len()))
