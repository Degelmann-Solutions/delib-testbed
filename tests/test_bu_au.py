"""The benefit of BU on an *Arbeitsunfähigkeit* (``docs/core.md``, "The status and the phases",
"The AU benefit"; ``products/berufsunfaehigkeit/technical-notes.md``, "The pending claim and the
AU benefit").

A life in the AU state is paid the AU benefit, the insured *BU-Rente* at the onset of the
*Arbeitsunfähigkeit*, in advance in every month of it, at most ``au_m_max`` months; it pays no
premium, dies at the active lives' rate, goes into the disabled ledger at the rate of the item
``au_bu_rate`` or recovers at ``au_recov_rate``, and returns to the active lives when every month
is used. A life that becomes disabled enters the disabled ledger at the duration of its months
in the AU state, so that they count on its *Karenzzeit*. A point in the state ``au_claim`` is
seeded at ``au_m_used_init() + 1``. The oracle reads a working copy of the core and the product
with a rate into the disabled ledger of 0.3 a year, run against run, never against a stored
number:

- *the longest payment* (point 8, 24 months of which 20 are used): the AU benefit is paid in
  the four months left, the lives in the state times the benefit at the onset, and nothing
  after; then the lives that stay return to the active lives;
- *the Karenzzeit credited* (point 5, a *Karenzzeit* of six months, two months used): the
  lives that become disabled at the end of month 0 enter the disabled ledger at duration 4,
  and the first *BU-Rente* in claim is paid in month 4, six months after the onset of the
  *Arbeitsunfähigkeit*, not six months after the entry (the § 174 run-off of a recovery
  inside the *Karenzzeit* is paid as before);
- every check of the product is true on the points of the fixture;
- *without a fixture nothing:* on every shipped point no life is in the AU state.

The values of the fixture are settings of this test; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points
from test_bu_pending import CHECKS, set_items

BU = "berufsunfaehigkeit"
POINTS = sorted(read_points(PRODUCTS_DIR / BU)[1])
LONGEST = 8
KARENZ = 5
BU_RATE = 0.3


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection


@pytest.fixture(scope="module")
def au(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-au"), BU)
    set_items(folder, au_bu_rate=str(BU_RATE))
    edit_point(folder, LONGEST, claim_status="au_claim", au_m_max="24", au_m_used_init="20")
    edit_point(folder, KARENZ, claim_status="au_claim", au_m_max="24", au_m_used_init="2")
    model = mx.read_model(folder / MODELS[BU], name="BuAuFixture")
    yield model.Projection
    model.close()


def close(a, b):
    return a == pytest.approx(b, rel=1e-12, abs=1e-15)


def test_the_au_benefit_is_paid_at_most_its_longest_term(au):
    item = au[LONGEST]
    assert item.au_seed_slot() == 21 and item.au_len() == 24
    rente = item.rente_inception_pp(-21)
    assert rente > 0.0
    lives = item.pols_if_init()
    for t in range(4):
        assert close(item.pols_au(t), lives), t
        assert close(item.claims_au(t), lives * rente), t
        assert close(item.claims(t, "AU"), item.claims_au(t)), t
        lives *= (1.0 - item.mort_rate_mth(t)) * (1.0 - BU_RATE) ** (1.0 / 12.0)
    for t in range(4, 30):
        assert item.claims_au(t) == 0.0 and item.pols_au(t) == 0.0, t
    assert close(item.pols_actv(4), lives)
    assert item.pols_prem(0) == 0.0


def test_the_months_of_the_au_benefit_count_on_the_karenzzeit(au):
    item = au[KARENZ]
    karenz = item.karenz_m()
    assert karenz == 6 and item.au_seed_slot() == 3
    to_bu = item.au_exits(0)[1]
    assert to_bu[2] > 0.0
    assert close(item.dis_cohorts(1)[0][3], to_bu[2])
    first_paid = karenz - item.au_m_used_init()
    for t in range(1, first_paid + 1):
        in_claim = item.bu_rente_paid(t) - sum(item.runoff_cohorts(t)[1])
        assert sum(item.dis_cohorts(t)[1][karenz:].tolist()) == in_claim, t
        assert (in_claim > 0.0) == (t == first_paid), t
    assert item.dis_cohorts(first_paid)[1][karenz] > 0.0


@pytest.mark.parametrize("point_id", [1, KARENZ, LONGEST])
def test_every_check_is_true_with_an_au_benefit(au, point_id):
    item = au[point_id]
    for check in CHECKS:
        assert getattr(item, check)(), check


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_no_life_is_in_the_au_state(shipped, point_id):
    item = shipped[point_id]
    assert item.au_inc_rate() == 0.0 == item.au_bu_rate() == item.au_recov_rate()
    assert item.au_len() == 0 and item.au_seed_slot() == 0
    assert item.pols_au(0) == 0.0 and item.claims_au(0) == 0.0
    assert "AU" not in item.claim_kinds()
