"""The pending claim of BU, reported and not yet decided (``docs/core.md``, "The status and the
phases", "The pending claim"; ``products/berufsunfaehigkeit/technical-notes.md``, "The pending
claim and the AU benefit").

A claim that begins stands in the pending ledger for the *Prüfdauer*, the core's hook
``claim_decision_m()`` that BU reads from its item ``claim_decision_m``, paying premium and paid
nothing; at the end of its last month the *Annahmequote* ``claim_accept_share()`` of the
survivors enters the disabled ledger at its next duration, paid the *BU-Renten* of the months
of the assessment back to the onset and refunded the premiums paid in them, and the rest
returns to the active lives. A point in the state ``claim_pending`` is seeded in the ledger at
``claim_pending_m_init() + 1``. The oracle reads a working copy of the core and the product with
a *Prüfdauer* of four months and a quota of 0.6, run against run, never against a stored
number:

- *a claim that begins* (point 1 without *Karenzzeit*, point 8 with three months): its lives
  survive the four months at the disabled lives' death rate of their duration, the quota of the
  survivors enters the disabled ledger at duration 5, the back pay is the *BU-Rente* of the
  months past the *Karenzzeit* and the refund the premiums paid in them, on the accepted
  survivors, and the declined survivors return to the active lives;
- *a seeded pending claim* (point 6, pending two months): it is decided at the end of month 1,
  the back pay counting the two months before the valuation date at their amounts;
- every check of the product is true on the points of the fixture;
- *without a fixture nothing:* on every shipped point no claim is pending.

The values of the fixture are settings of this test; no file of the repository is written.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

BU = "berufsunfaehigkeit"
POINTS = sorted(read_points(PRODUCTS_DIR / BU)[1])
DECISION = 4
SHARE = 0.6
SEEDED = 6
BEGIN = 10
CHECKS = ("check_net_cf", "check_states", "check_pols_roll_fwd", "check_dis_roll_fwd",
          "check_runoff_roll_fwd", "check_prem_split", "check_cover_end")


def set_items(folder, **items):
    """Set items of the working copy's ``param_tariff_type.csv``, as text."""
    path = folder / "param_tariff_type.csv"
    lines = path.read_text(encoding="utf-8").split("\n")
    for item, value in items.items():
        (index,) = [i for i, line in enumerate(lines) if line.startswith(item + ",")]
        fields = lines[index].split(",", 2)
        lines[index] = ",".join([fields[0], value, fields[2]])
    path.write_text("\n".join(lines), encoding="utf-8")


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection


@pytest.fixture(scope="module")
def pending(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-pending"), BU)
    set_items(folder, claim_decision_m=str(DECISION), claim_accept_share=str(SHARE))
    edit_point(folder, SEEDED, claim_status="claim_pending", claim_pending_m_init="2")
    model = mx.read_model(folder / MODELS[BU], name="BuPendingFixture")
    yield model.Projection
    model.close()


def close(a, b):
    return a == pytest.approx(b, rel=1e-12, abs=1e-15)


@pytest.mark.parametrize("point_id", [1, 8])
def test_a_claim_that_begins_is_decided_after_the_pruefdauer(pending, point_id):
    item = pending[point_id]
    assert item.claim_decision_m() == DECISION and item.claim_accept_share() == SHARE
    t0, karenz = BEGIN, item.karenz_m()
    lives = item.pols_inception(t0)
    assert lives > 0.0
    for j in range(1, DECISION + 1):
        assert close(item.pending_cohorts(t0 + j)[0][j - 1], lives), j
        lives *= 1.0 - item.mort_rate_dis_mth(t0 + j, j)
    decided = t0 + DECISION + 1
    assert close(item.dis_cohorts(decided)[0][DECISION], SHARE * lives)
    paid = [j for j in range(1, DECISION + 1) if j - 1 >= karenz]
    rente = item.rente_inception_pp(t0)
    assert close(item.pending_back_pay(decided), SHARE * lives * rente * len(paid))
    refund = sum(item.prem_inst_pp(t0 + j) for j in paid)
    assert close(item.pending_refund(decided), SHARE * lives * refund)
    assert item.pending_declined(decided - 1) == pytest.approx((1.0 - SHARE) * lives,
                                                               rel=1e-12)
    t = decided - 1
    expected = (item.pols_actv(t) - item.pols_death_actv(t) - item.pols_lapse(t)
                - item.pols_inception(t) + item.pols_reactivation(t)
                + (1.0 - SHARE) * lives)
    assert close(item.pols_actv(decided), expected)
    assert item.pols_dis(DECISION) == 0.0 < item.pols_dis(DECISION + 1)
    assert item.pols_pending(t0 + 1) > 0.0


def test_a_seeded_pending_claim_is_paid_back_to_its_onset(pending):
    item = pending[SEEDED]
    assert item.pending_seed_slot() == 3 and item.pols_pending(0) == item.pols_if_init()
    assert item.pols_actv(0) == 0.0 == item.pols_dis(0)
    lives = item.pols_if_init()
    for t, z in ((0, 3), (1, 4)):
        lives *= 1.0 - item.mort_rate_dis_mth(t, z)
    assert item.pols_pending(2) == 0.0
    assert close(item.pols_dis(2), SHARE * lives)
    assert close(item.pols_actv(2), (1.0 - SHARE) * lives)
    back = (item.rente_pay_pp(-2, 1) + item.rente_pay_pp(-1, 2)
            + 2 * item.rente_pay_pp(0, 3))
    assert close(item.pending_back_pay(2), SHARE * lives * back)
    refund = item.prem_inst_pp(0) + item.prem_inst_pp(1)
    assert close(item.pending_refund(2), SHARE * lives * refund)
    assert close(item.prem_refund(2), item.pending_refund(2))


@pytest.mark.parametrize("point_id", [1, SEEDED, 8])
def test_every_check_is_true_with_a_pending_claim(pending, point_id):
    item = pending[point_id]
    for check in CHECKS:
        assert getattr(item, check)(), check


@pytest.mark.parametrize("point_id", POINTS)
def test_without_a_fixture_no_claim_is_pending(shipped, point_id):
    item = shipped[point_id]
    assert item.claim_decision_m() == 0 and item.claim_accept_share() == 1.0
    assert item.pending_len() == 0
    assert item.pols_pending(0) == 0.0 and item.pending_back_pay(1) == 0.0
