"""The surplus streams of BU on its *Deckungskapital* (``docs/core.md``, "The surplus
streams"; ``products/berufsunfaehigkeit/technical-notes.md``, "The surplus on the reserve").

BU gives the core's three streams their bases by month: the interest surplus the
*Deckungskapital* ``res_tariff`` per policy, the risk surplus the first-order risk premium of
the active lives, the cost surplus the *Bruttobeitrag* instalment of the lives that pay; the
rates are the core's, 0. Its use ``surplus_credit_pp`` receives the total under every use but
the *Beitragsverrechnung*, which stays the share of the premium the point states. The oracle
reads a working copy of the core and the product, run against run, never against a stored
number:

- *a fixture rate of the interest surplus:* on a copy whose two points state the use ``bar``,
  the use receives the rate times the reserve per policy in every month read, and the points of
  the *Beitragsverrechnung* receive nothing and keep their premium rebate, while the points
  under ``bar`` bill the full *Bruttobeitrag* and have no rebate;
- *a fixture rate of the risk and of the cost surplus:* the use receives the rate times its
  base;
- *the risk premium:* the first-order risk premium of an active life is the discounted sum at
  risk of the onset, the value of a claim that begins less the reserve, times its probability,
  less the reserve times the probability of death;
- *without a fixture nothing:* on shipped points of every kind every stream and the use are
  0.0, in the first and the last month.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, edit_point, product_copy, read_points

BU = "berufsunfaehigkeit"
# The points the copy gives the use ``bar``: the active point in force and the point in claim.
BAR_POINTS = (6, 7)
RATE = 0.002


@pytest.fixture(scope="module")
def shipped(product_models):
    return product_models(BU).Projection


@pytest.fixture(scope="module")
def copy_folder(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("bu-surplus"), BU)
    for point_id in BAR_POINTS:
        edit_point(folder, point_id, surplus_use="bar")
    return folder


def probe(folder, name, stream):
    model = mx.read_model(folder / MODELS[BU], name=name)
    model.Projection.cells[f"surplus_{stream}_rate"].formula = f"lambda k: {RATE!r}"
    return model


def months_read(item, stride=41):
    months = list(range(0, item.proj_len()))
    return sorted(set(months[::stride]) | {months[-1]})


@pytest.mark.parametrize("stream", ["int", "risk", "cost"])
def test_the_use_receives_the_rate_times_the_base(copy_folder, shipped, stream):
    model = probe(copy_folder, f"BuSurplus_{stream}", stream)
    try:
        received = 0
        for point_id in (1, 5, *BAR_POINTS):
            item = model.Projection[point_id]
            for t in months_read(item):
                base = getattr(item, f"surplus_{stream}_base_pp")(t)
                assert item.surplus_total_pp(t) == RATE * base + 0.0 + 0.0, (point_id, t)
                if point_id in BAR_POINTS and base != 0.0:
                    received += 1
                    assert item.surplus_credit_pp(t) == RATE * base, (point_id, t)
                else:
                    assert item.surplus_credit_pp(t) == 0.0, (point_id, t)
                    if point_id in BAR_POINTS:
                        # under bar the full Bruttobeitrag is billed: no rebate, the share is paid out
                        assert item.prem_rebate_inst_pp(t) == 0.0, (point_id, t)
                    else:
                        assert item.prem_rebate_inst_pp(t) == shipped[point_id].prem_rebate_inst_pp(t)
                if stream == "int":
                    assert base == item.res_tariff(t) / item.pols_if(t), (point_id, t)
                elif stream == "risk":
                    assert base == item.res_risk_prem_pp(t) * item.pols_actv(t) / item.pols_if(t)
                else:
                    assert base == (item.prem_charged_inst_pp(t) * item.pols_prem(t)
                                    / item.pols_if(t)), (point_id, t)
        assert received
    finally:
        model.close()


@pytest.mark.parametrize("point_id", [1, 5])
def test_the_risk_premium_is_the_sum_at_risk_times_its_probability(shipped, point_id):
    item = shipped[point_id]
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    for t in months_read(item, 29):
        s = item.duration_m_init() + t
        later = item.res_state_values(s + 1)
        qa, inc = item.mort_rate_first_mth(s), item.inc_rate_first_mth(s)
        onset = (1.0 - qa) * inc
        claim = later[1][0] + item.rente_inception_pp_first(s) * later[2][0]
        expected = v * (onset * (claim - later[0]) - qa * later[0])
        assert item.res_risk_prem_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-9), t


# The shipped points the test without a fixture reads, every kind within its time: new
# business, the Beitragsdynamik, a Karenzzeit, in force, in claim.
SOME_POINTS = (1, 4, 5, 6, 7)


def test_without_a_fixture_no_stream_reaches_the_use(shipped):
    assert set(SOME_POINTS) <= set(read_points(PRODUCTS_DIR / BU)[1])
    for point_id in SOME_POINTS:
        item = shipped[point_id]
        for t in (0, item.proj_len() - 1):
            for name in ("int", "risk", "cost"):
                assert getattr(item, f"surplus_{name}_rate")(t) == 0.0
                assert getattr(item, f"surplus_{name}_pp")(t) == 0.0, (point_id, t, name)
            assert item.surplus_total_pp(t) == 0.0 and item.surplus_credit_pp(t) == 0.0
