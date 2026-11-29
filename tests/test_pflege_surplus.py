"""The surplus streams of Pflege on its *Deckungskapital* (``docs/core.md``, "The surplus
streams"; ``products/pflegerentenversicherung/technical-notes.md``, "The surplus on the
reserve").

Pflege gives the core's three streams their bases by month: the interest surplus the
*Deckungskapital* ``res_tariff`` per policy, the risk surplus the first-order risk premium of
the active lives, the cost surplus the *Beitrag* instalment of the units that pay; the rates are
the core's, 0. Its use ``surplus_credit_pp`` receives the total. The oracle reads a working copy
of the core and the product, run against run, never against a stored number:

- *a fixture rate of the interest surplus:* the stream and the use are the rate times the
  reserve per policy in every month read;
- *a fixture rate of the risk and of the cost surplus:* the use receives the rate times its
  base;
- *the risk premium:* the first-order risk premium of an active life is the discounted sum at
  risk of the entry into care, the value of the state entered less the reserve, times its
  probability, less the reserve times the probability of death;
- *without a fixture nothing:* on shipped points of every kind every stream and the use are
  0.0, in the first and the last month.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, product_copy, read_points

PFLEGE = "pflegerentenversicherung"
RATE = 0.002
# Shipped points of every kind: new business, a Karenzzeit with a Wartezeit, a
# Leistungsdynamik, an Einmalbeitrag, in force, in grade 3.
SOME_POINTS = (1, 7, 8, 6, 11, 12)


@pytest.fixture(scope="module")
def copy_folder(tmp_path_factory):
    return product_copy(tmp_path_factory.mktemp("pflege-surplus"), PFLEGE)


@pytest.fixture(scope="module")
def shipped(copy_folder):
    model = mx.read_model(copy_folder / MODELS[PFLEGE], name="PflegeSurplusShipped")
    yield model.Projection
    model.close()


def months_read(item, stride=97):
    months = list(range(item.t_start(), item.proj_len()))
    return sorted(set(months[::stride]) | {months[-1]})


@pytest.mark.parametrize("stream", ["int", "risk", "cost"])
def test_the_use_receives_the_rate_times_the_base(copy_folder, stream):
    model = mx.read_model(copy_folder / MODELS[PFLEGE], name=f"PflegeSurplus_{stream}")
    model.Projection.cells[f"surplus_{stream}_rate"].formula = f"lambda k: {RATE!r}"
    try:
        received = 0
        for point_id in (1, 11, 12):
            item = model.Projection[point_id]
            for t in months_read(item):
                base = getattr(item, f"surplus_{stream}_base_pp")(t)
                assert item.surplus_total_pp(t) == RATE * base + 0.0 + 0.0, (point_id, t)
                assert item.surplus_credit_pp(t) == (RATE * base if base != 0.0 else 0.0)
                received += base != 0.0
                if stream == "int":
                    assert base == item.res_tariff(t) / item.pols_if(t), (point_id, t)
                elif stream == "risk":
                    assert base == item.res_risk_prem_pp(t) * item.pols_act(t) / item.pols_if(t)
                else:
                    assert base == (item.prem_charged_inst_pp(t) * item.pols_prem(t)
                                    / item.pols_if(t)), (point_id, t)
        assert received
    finally:
        model.close()


@pytest.mark.parametrize("point_id", [1, 7, 11])
def test_the_risk_premium_is_the_sum_at_risk_times_its_probability(shipped, point_id):
    item = shipped[point_id]
    v = (1.0 + item.int_rate("res")) ** (-1.0 / 12)
    n, k = item.data.pflegegrad_count(), item.karenz_m()
    for t in months_read(item, 89)[:-1]:
        _act, kar, pay, wgt = item.res_state_values(t + 1, False)
        later = item.res_state_values(t + 1, False)[0]
        _stay, death, care = item.tar_p_act(t)
        onset = sum(item.inc_share(g) * (kar[g - 1][0] if k else pay[g - 1] + wgt[g - 1])
                    for g in range(1, n + 1))
        expected = v * (care * (onset - later) - death * later)
        assert item.res_risk_prem_pp(t) == pytest.approx(expected, rel=1e-9, abs=1e-9), t


@pytest.mark.parametrize("point_id", SOME_POINTS)
def test_without_a_fixture_no_stream_reaches_the_use(shipped, point_id):
    assert point_id in read_points(PRODUCTS_DIR / PFLEGE)[1]
    item = shipped[point_id]
    for t in (item.t_start(), item.proj_len() - 1):
        for name in ("int", "risk", "cost"):
            assert getattr(item, f"surplus_{name}_rate")(t) == 0.0
            assert getattr(item, f"surplus_{name}_pp")(t) == 0.0, (t, name)
        assert item.surplus_total_pp(t) == 0.0 and item.surplus_credit_pp(t) == 0.0
