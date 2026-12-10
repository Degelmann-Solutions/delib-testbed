"""The Todesfallbonus of RLV (``products/risikolebensversicherung/technical-notes.md``,
"The Todesfallbonus").

With ``surplus_use = todesfallbonus`` the premium is the gross premium and a death pays the sum
insured raised by ``risk_bonus_pct`` (0.5 is 50 %). The oracle runs a working copy of point 1
with the use ``none``, run against run: ``claims_death`` is 1.5 times its column,
``surplus_death_bonus`` a third of that, ``premiums`` the same, every check true. The tests read
working copies; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

RLV = "risikolebensversicherung"
POINT = 1
CHECKS = ("check_net_cf", "check_pols_roll_fwd", "check_prem_split", "check_res_roll_fwd",
          "check_no_cash_value")


def _model(folder, name):
    return mx.read_model(folder / MODELS[RLV], name=name)


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    models, items = [], {}
    for use, pct in (("none", "0.0"), ("todesfallbonus", "0.5")):
        folder = product_copy(tmp_path_factory.mktemp("rlv-bonus-" + use), RLV)
        edit_point(folder, POINT, surplus_use=use, **({"risk_bonus_pct": pct} if pct != "0.0" else {}))
        model = _model(folder, "RlvBonus" + use.title())
        models.append(model)
        items[use] = model.Projection[POINT]
    yield items
    for model in models:
        model.close()


def test_the_bonus_raises_the_death_claims_and_leaves_the_premium(runs):
    base, bonus = runs["none"], runs["todesfallbonus"]
    assert bonus.death_bonus_share() == 0.5 and base.death_bonus_share() == 0.0
    months = range(base.t_start(), base.proj_len())
    assert any(base.claims(t, "DEATH") > 0 for t in months)
    for t in months:
        assert bonus.claims(t, "DEATH") == pytest.approx(1.5 * base.claims(t, "DEATH")), t
        assert bonus.surplus_death_bonus(t) == pytest.approx(bonus.claims(t, "DEATH") / 3), t
        assert base.surplus_death_bonus(t) == 0.0, t
        assert bonus.premiums(t) == pytest.approx(base.premiums(t)), t
        assert bonus.benefit_pp(t) == base.benefit_pp(t), t
    assert bonus.beitragsverrechnung_rate() == 0.0
    assert all(getattr(bonus, check)() for check in CHECKS)
    assert all(getattr(base, check)() for check in CHECKS)


def test_a_share_of_zero_computes_as_none(runs, tmp_path):
    folder = product_copy(tmp_path, RLV)
    edit_point(folder, POINT, surplus_use="todesfallbonus")
    model = _model(folder, "RlvBonusZero")
    try:
        item, base = model.Projection[POINT], runs["none"]
        for t in range(base.t_start(), base.proj_len()):
            assert item.claims(t, "DEATH") == base.claims(t, "DEATH"), t
            assert item.surplus_death_bonus(t) == 0.0, t
    finally:
        model.close()
