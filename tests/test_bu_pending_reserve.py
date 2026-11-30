"""The reserve of BU's pending claims and of its AU state (``docs/core.md``, "The reserve of a
product with claim cohorts"; ``products/berufsunfaehigkeit/technical-notes.md``, "The pending
claim and the AU benefit").

Both states enter the *Deckungskapital* of the lives in claim, ``res_claim``, with the value of
the state their lives go into, taken in the month of the transition: a pending claim at the
reserve of the claim it becomes at its quota, with the back pay and the refund owed, and of the
active life it returns to beside it, less the reserve premium of the months of the assessment;
a life in the AU state at its AU benefit and the reserve of the claim or of the active life it
goes into. The oracle reads the working copies of ``tests/test_bu_pending.py`` and
``tests/test_bu_au.py``, run against run, never against a stored number:

- *the reserve is continuous over the decision* (point 6, pending at the valuation date and
  decided at the end of month 1): the reserve of the pending claim in each of its months is the
  reserve premium of the month less, discounted for a month at the interest of the reserve and
  rolled on the first-order death rate of its duration, the reserve of the next month, and in
  the month of the decision the reserve of the next month is the reserve of the lives in claim,
  the back pay and the refund paid and the reserve of the active lives the declined return to;
- *the reserve of the AU state* (points 8 and 5) in each month is the AU benefit of the month
  and, discounted and rolled on the first-order death rate of the active lives, the reserve of
  the claims the lives that become disabled go into, of the active lives they return to and of
  the AU state in the next month;
- the reserve of the lives in claim holds both states.

The values of the fixtures are settings of those tests; no file of the repository is written.
"""
from __future__ import annotations

import pytest

from test_bu_au import KARENZ, LONGEST, au  # noqa: F401
from test_bu_pending import SEEDED, SHARE, pending  # noqa: F401


def prem_unit(item, s):
    return (item.dyn_factor_first(s) * item.prem_pattern(item.policy_year_first(s)) / 12.0)


def test_the_reserve_of_a_pending_claim_is_continuous_over_its_decision(pending):  # noqa: F811
    item = pending[SEEDED]
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    prem = item.res_prem_net_pp()
    z0 = item.pending_seed_slot()
    for t in (0, 1):
        s, z = item.duration_m_init() + t, z0 + t
        lives = item.pols_pending(t)
        ratio = (1.0 - item.mort_rate_dis_first_mth(s, z)) / (1.0 - item.mort_rate_dis_mth(t, z))
        if t == 0:
            after = item.res_pending_value(1)
        else:
            after = (item.res_claim(2) + item.pending_back_pay(2) + item.pending_refund(2)
                     + item.pols_actv(2) * item.res_tariff_pp(2))
            assert item.pols_pending(2) == 0.0
        expected = -lives * prem * prem_unit(item, s) + v * ratio * after
        assert item.res_pending_value(t) == pytest.approx(expected, rel=1e-9), t
    assert item.pols_dis(2) == pytest.approx(SHARE * item.pending_exits(1)[1].sum(), rel=1e-12)
    assert item.res_claim(0) == item.res_claim_value(0, False) + item.res_pending_value(0)
    assert item.res_pending_value(0) != 0.0


@pytest.mark.parametrize("point_id, months", [(LONGEST, 4), (KARENZ, 6)])
def test_the_reserve_of_the_au_state_is_the_value_of_its_transitions(au, point_id,  # noqa: F811
                                                                     months):
    item = au[point_id]
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    for t in range(months):
        s = item.duration_m_init() + t
        ratio = (1.0 - item.mort_rate_first_mth(s)) / (1.0 - item.mort_rate_mth(t))
        act, claim, claim_val, _run, _run_val = item.res_life_values(s + 1)
        _deaths, to_bu, to_bu_val, back, _stay, _stay_val = item.au_exits(t)
        to_claim = sum((to_bu[i] * claim[i + 1] + to_bu_val[i] * claim_val[i + 1])
                       for i in range(len(to_bu)))
        expected = item.claims_au(t) + v * ratio * (to_claim + back * act
                                                    + item.res_au_value(t + 1))
        assert item.res_au_value(t) == pytest.approx(expected, rel=1e-9), t
    assert item.res_au_value(0) > 0.0
    assert item.res_claim(0) == item.res_claim_value(0, False) + item.res_au_value(0)
