"""The surplus in streams (``docs/core.md``, "The surplus streams").

- The read cells: on every shipped point of every product ``surplus_use()`` and
  ``surplus_group()`` give the point's columns as the file writes them.
- Three streams, each its rate times its base: the interest, the risk and the cost surplus
  of a period, ``surplus_int_pp``, ``surplus_risk_pp`` and ``surplus_cost_pp``, and their
  sum ``surplus_total_pp``, which the use receives.
- The risk and the cost surplus are neutral where a product takes the core's rate and base:
  on every shipped point of every product their rates and bases are 0 there, and so are the
  streams; a stream whose rate or base a product overrides (KLV's risk surplus) is its rate
  times its base; the total is the sum of the three streams in their order, bit for bit, the
  interest surplus where the other two are 0.
- The core allocates no interest surplus: on every shipped point of a product that does not
  read the streams the interest surplus is 0 too, also where the product gives the stream a
  base of its own (BU's *Deckungskapital*). Basis shows its interest surplus as a
  stream beside the credit, the declared rate above the *Rechnungszins* on the account after
  the premium, and its credit stays the declared rate whole.
- FRV's bases of the risk and the cost surplus are the month's *Risikobeitrag* and charges
  for costs; on the neutral rates its use ``fonds`` credits nothing to the fund.
- RLV's bases are the first-order risk premium and the costs of the tariff of the policy
  year; on the neutral rates its *Beitragsverrechnung* is the rate struck at issue.
- The use receives the total: in KLV, RV and Riester the interest surplus is the product's
  rate above the guarantee times its base, bit for bit as its own cells compute it, and
  the cell of the use (KLV's ``surplus_credit_pp``, RV's ``bonus_credited_pp``, Riester's
  ``int_surplus_pp``) reads ``surplus_total_pp``, beside the interest its surplus account
  earns in RV and Riester and beside KLV's own parts outside the streams, its
  *Grundüberschuss*, the surplus of its riders and its *Direktgutschrift*.
- A rule's rate and base act on their stream and flow into the use: on the shipped points
  of KLV, RV and Riester, each read into a model of its own whose risk and cost streams
  have a rate and a base, each stream is its rate times its base, the total the sum of the
  three in their order, and the use receives it; KLV's *verzinsliche Ansammlung* credits it.

The tests read shipped points only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, PRODUCTS_DIR, read_points

PRODUCTS = sorted(MODELS)


def table_text(product):
    """The shipped model point table of a product as text: ``{point_id: {column: field}}``."""
    columns, rows = read_points(PRODUCTS_DIR / product)
    return {point_id: dict(zip(columns, fields)) for point_id, fields in rows.items()}


def periods_of(item):
    """The periods a test reads on a point: the first and the last year of its frame."""
    start = item.k_start()
    return sorted({start, max(start, item.proj_len_y() - 1)})


def stream(item, name, k):
    """``(rate, base, stream)`` of one stream of a point in period k."""
    return (getattr(item, f"surplus_{name}_rate")(k),
            getattr(item, f"surplus_{name}_base_pp")(k),
            getattr(item, f"surplus_{name}_pp")(k))


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_read_cells_give_the_columns_of_the_point(product, product_models):
    model = product_models(product)
    for point_id, row in table_text(product).items():
        item = model.Projection[point_id]
        assert item.surplus_use() == row["surplus_use"]
        assert item.surplus_group() == row["surplus_group"]
        assert type(item.surplus_group()) is str


@pytest.mark.parametrize("product", PRODUCTS)
def test_the_risk_and_the_cost_surplus_are_neutral(product, product_models):
    model = product_models(product)
    space = model.Projection
    core = {name: (space.cells[f"surplus_{name}_rate"]._is_derived()
                   and space.cells[f"surplus_{name}_base_pp"]._is_derived())
            for name in ("risk", "cost")}
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        for k in periods_of(item):
            for name in ("risk", "cost"):
                rate, base, value = stream(item, name, k)
                assert all(type(v) is float for v in (rate, base, value))
                if core[name]:
                    assert (rate, base, value) == (0.0, 0.0, 0.0)
                else:
                    assert value == rate * base, (point_id, name, k)
            assert item.surplus_total_pp(k) == (item.surplus_int_pp(k) + item.surplus_risk_pp(k)
                                                + item.surplus_cost_pp(k))
            rate, base, value = stream(item, "int", k)
            assert value == rate * base


# The products whose use receives the total of the streams, with the periods they allocate
# in: KLV from the year the frame opens in, RV up to its *Rentenbeginn*, Riester in its
# projection years of the accumulation.
WIRED = ("kapitallebensversicherung", "klassische_rentenversicherung", "riester_rente")


def allocation_periods(product, item):
    """The first and the last period of a point in which its product allocates surplus."""
    if product == "kapitallebensversicherung":
        ks = range(item.k_start(), item.proj_len_y())
    elif product == "klassische_rentenversicherung":
        ks = range(item.k_start(), item.aufschub_y())
    else:
        ks = [k for k in range(0, item.k_conv() + 1) if item.is_accum_y(k)]
    return sorted({ks[0], ks[-1]}) if len(ks) else []


def interest_surplus(product, item, k):
    """The product's interest surplus of period k as its own cells compute it."""
    if product == "kapitallebensversicherung":
        return item.zins_ueberschuss_rate(k) * item.surplus_base_pp(k)
    if product == "klassische_rentenversicherung":
        return item.bonus_rate(k) * item.av_pp_at(k, "AFT_PREM")
    return ((item.decl_rate(k) - item.int_rate("bonus"))
            * (item.dk_pp(k) + item.prem_to_av_pp(k)))


def received(product, item, k):
    """What the product's use receives of the surplus of period k: KLV's credit less its own
    parts outside the streams (the *Grundüberschuss*, the surplus of the riders, and the
    *Direktgutschrift* paid out at once, product-spec.md footnote 112), and RV's and Riester's
    credit less the interest their surplus account earns."""
    if product == "kapitallebensversicherung":
        return (item.surplus_credit_pp(k) - item.base_surplus_pp(k) - item.rider_surplus_pp(k)
                + item.surplus_direct_pp(k))
    if product == "klassische_rentenversicherung":
        return item.bonus_credited_pp(k) - item.decl_rate(k) * item.av_sur_pp(k)
    return item.int_surplus_pp(k) - item.decl_rate(k) * item.surplus_acct_pp(k)


# The products whose interest surplus is a stream beside the credit, which credits the
# declared rate whole: Basis.
BESIDE = ("basisrente",)


@pytest.mark.parametrize("product", [p for p in PRODUCTS if p not in WIRED + BESIDE])
def test_the_core_allocates_no_interest_surplus(product, product_models):
    model = product_models(product)
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        own_base = not model.Projection.cells["surplus_int_base_pp"]._is_derived()
        for k in periods_of(item):
            rate, base, value = stream(item, "int", k)
            assert rate == 0.0 and value == 0.0 and type(base) is float
            assert own_base or base == 0.0
            assert item.surplus_total_pp(k) == 0.0


def accumulation_periods(item):
    """The first and the last projection year of Basis' accumulation on a point."""
    ks = range(item.k_start(), item.k_conv())
    return sorted({ks[0], ks[-1]}) if len(ks) else []


def test_basis_shows_its_interest_surplus_beside_the_credit(product_models):
    """Basis' interest surplus is the declared rate above the Rechnungszins on the account
    after the premium; the credit stays the declared rate whole and takes no stream of the
    shipped points."""
    model = product_models("basisrente")
    allocating = 0
    for point_id in read_points(PRODUCTS_DIR / "basisrente")[1]:
        item = model.Projection[point_id]
        gamma = item.param("charge_admin_av_ann")
        for k in accumulation_periods(item):
            allocating += 1
            rate = max(0.0, item.decl_rate(k) - item.int_rate("res"))
            assert type(item.surplus_int_rate(k)) is float
            assert stream(item, "int", k) == (rate, item.av_pp_at(k, "AFT_PREM"),
                                              rate * item.av_pp_at(k, "AFT_PREM"))
            assert item.cred_rate(k) == max(item.int_rate("res"), item.decl_rate(k))
            assert item.av_pp_at(k, "AFT_INT") == (
                item.av_pp_at(k, "AFT_PREM") * (1.0 + item.cred_rate(k) - gamma))
    assert allocating


def test_frv_credits_no_surplus_to_the_fund_on_the_shipped_points(product_models):
    """FRV's bases are the month's Risikobeitrag and charges for costs, its streams 0 on the
    neutral rates, and the use ``fonds`` credits nothing: the closing balance is the balance
    after the Teilentnahme less the Risikobeitrag."""
    model = product_models("fondsgebundene_rentenversicherung")
    months = 0
    for point_id in read_points(PRODUCTS_DIR / "fondsgebundene_rentenversicherung")[1]:
        item = model.Projection[point_id]
        for t in sorted({item.t_start(), item.t_start() + 1, item.proj_len() - 1}):
            months += 1
            assert item.surplus_risk_base_pp(t) == item.charge_risk_pp(t)
            assert item.surplus_cost_base_pp(t) == (
                item.charge_acq_pp(t) + item.charge_admin_prem_pp(t)
                + item.charge_admin_fund_pp(t) + item.charge_policy_fee_pp(t))
            assert item.surplus_total_pp(t) == 0.0
            assert item.surplus_credit_pp(t) == 0.0 and item.surplus_credit(t) == 0.0
            assert item.av_pp_at(t, "BEF_DECR") == (
                item.av_pp_at(t, "AFT_WD") - item.charge_risk_pp(t))
    assert months


def rlv_rebate_at_issue_rate(item, t):
    """RLV's Beitragsverrechnung of month t's policy year at the rate struck at issue."""
    if not item.prem_due(item.prem_year_due_mth(t)):
        return 0.0
    start = item.prem_year_start_mth(t)
    return (item.beitragsverrechnung_rate() * item.prem_gross_level_pp_mth(start)
            * item.prem_freq_load_mth(start))


def test_rlv_sets_no_stream_against_the_premium_on_the_shipped_points(product_models):
    """RLV's bases are the first-order risk premium and the costs of the tariff of the policy
    year, its streams 0 on the neutral rates, and its Beitragsverrechnung the rate struck at
    issue."""
    model = product_models("risikolebensversicherung")
    years = 0
    for point_id in read_points(PRODUCTS_DIR / "risikolebensversicherung")[1]:
        item = model.Projection[point_id]
        for y in periods_of(item):
            years += 1
            assert item.surplus_risk_base_pp(y) == (
                (item.benefit_pp(12 * y) - item.res_pp_at(y + 1, "BEF_PREM"))
                * item.mort_rate_tariff(12 * y, "res"))
            prem = item.prem_gross_level_pp_mth(12 * y) if y < item.prem_term() else 0.0
            assert item.surplus_cost_base_pp(y) == (
                item.param_basis("prem", "load_admin_prem_inst") * prem
                + item.param_basis("prem", "load_admin_sum_ann") * item.benefit_pp(12 * y))
            assert item.surplus_total_pp(y) == 0.0
            assert item.prem_rebate_pp(12 * y) == rlv_rebate_at_issue_rate(item, 12 * y)
    assert years


@pytest.mark.parametrize("product", WIRED)
def test_the_use_receives_the_interest_surplus_as_the_total(product, product_models):
    model = product_models(product)
    allocating = 0
    for point_id in read_points(PRODUCTS_DIR / product)[1]:
        item = model.Projection[point_id]
        for k in allocation_periods(product, item):
            allocating += 1
            assert item.surplus_int_pp(k) == interest_surplus(product, item, k)
            assert item.surplus_total_pp(k) == (item.surplus_int_pp(k) + item.surplus_risk_pp(k)
                                                + item.surplus_cost_pp(k))
            if product == "kapitallebensversicherung":
                assert received(product, item, k) == pytest.approx(
                    item.surplus_total_pp(k), rel=1e-12, abs=1e-9)
            elif product == "klassische_rentenversicherung":
                assert item.bonus_credited_pp(k) == (
                    item.surplus_total_pp(k) + item.decl_rate(k) * item.av_sur_pp(k))
            else:
                assert item.int_surplus_pp(k) == (
                    item.surplus_total_pp(k) + item.decl_rate(k) * item.surplus_acct_pp(k))
    assert allocating


# A rule's rates and bases of the risk and the cost surplus, set for the test alone.

def _surplus_risk_rate(k):
    return 0.25


def _surplus_risk_base_pp(k):
    return 40.0 + k


def _surplus_cost_rate(k):
    return 0.125


def _surplus_cost_base_pp(k):
    return 8.0 * (k + 1)


@pytest.mark.parametrize("product", WIRED)
def test_a_rate_and_a_base_act_on_their_stream_and_flow_into_the_use(product):
    model = mx.read_model(PRODUCTS_DIR / product / MODELS[product], name="SurplusProbe")
    try:
        space = model.Projection
        space.surplus_risk_rate.formula = _surplus_risk_rate
        space.surplus_risk_base_pp.formula = _surplus_risk_base_pp
        space.surplus_cost_rate.formula = _surplus_cost_rate
        space.surplus_cost_base_pp.formula = _surplus_cost_base_pp
        allocating = 0
        for point_id in read_points(PRODUCTS_DIR / product)[1]:
            item = space[point_id]
            for k in allocation_periods(product, item):
                allocating += 1
                assert stream(item, "risk", k) == (0.25, 40.0 + k, 0.25 * (40.0 + k))
                assert stream(item, "cost", k) == (0.125, 8.0 * (k + 1), 0.125 * 8.0 * (k + 1))
                assert item.surplus_int_pp(k) == interest_surplus(product, item, k)
                total = item.surplus_int_pp(k) + 0.25 * (40.0 + k) + 1.0 * (k + 1)
                assert item.surplus_total_pp(k) == total
                assert received(product, item, k) == pytest.approx(total, rel=1e-12, abs=1e-9)
            if product == "kapitallebensversicherung" and item.surplus_use() == "ansammlung":
                k = item.k_start()
                assert item.av_sur_pp_at(k, "AFT_CREDIT") == (
                    item.av_sur_pp_at(k, "AFT_INT") + item.surplus_credit_pp(k))
        assert allocating
    finally:
        model.close()
