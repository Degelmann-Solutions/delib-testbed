"""The fully dynamic *Ueberschussrente* of the Sofortrente: the whole annuity rises.

On shipped points with ``surplus_use_payout`` of ``volldynamisch`` there is no additional
annuity in the first year of payment, and from each anniversary of *Rentenbeginn* the whole
annuity is the guaranteed one times ``(1 + psi)^n``, so ``annuity_surp_pp(t)`` is
``annuity_guar_inst_pp(t) * (1.02 ** n - 1)``.  A point with ``teildynamisch`` or
``konstant`` keeps the increase on the additional annuity alone.
"""
from __future__ import annotations

import pytest

from helpers import PRODUCTS_DIR, read_points

SOFORT = "sofortrente"
COLUMNS, POINTS = read_points(PRODUCTS_DIR / SOFORT)
USE = COLUMNS.index("surplus_use_payout")


def _ids(use):
    return [pid for pid, row in POINTS.items() if row[USE] == use]


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(SOFORT).Projection


@pytest.mark.parametrize("pid", [6, 12])
def test_the_whole_annuity_rises_at_each_anniversary(shipped, pid):
    assert pid in _ids("volldynamisch")
    item = shipped[pid]
    assert item.surplus_on_total() and item.surplus_init_pct() == 0.0
    seen = set()
    for t in range(item.t_start(), item.proj_len()):
        months = item.annuity_months(t)
        if months < 0:
            assert item.annuity_surp_pp(t) == 0.0
            continue
        n = months // 12
        seen.add(n)
        r = item.annuity_guar_inst_pp(t)
        expected = r * (1.02 ** n - 1.0)
        assert item.annuity_surp_pp(t) == pytest.approx(expected, rel=1e-12, abs=1e-12), t
        if n == 0:
            assert item.annuity_surp_pp(t) == 0.0
    assert len(seen) > 1
    assert item.check_annuity_roll_fwd()


@pytest.mark.parametrize("use", ["teildynamisch", "konstant"])
def test_the_other_forms_keep_the_increase_on_the_additional_annuity(shipped, use):
    ids = _ids(use)
    assert ids
    item = shipped[ids[0]]
    assert not item.surplus_on_total()
    for t in range(item.t_start(), item.proj_len()):
        months = item.annuity_months(t)
        if months < 0 or item.is_payout_init() and item.annuity_sur_pp_init() > 0.0:
            continue
        expected = (item.annuity_guar_inst_pp(t) * item.surplus_init_pct()
                    * (1.0 + item.surplus_growth()) ** (months // 12))
        assert item.annuity_surp_pp(t) == pytest.approx(expected, rel=1e-12, abs=1e-12), t
    assert item.check_annuity_roll_fwd()
