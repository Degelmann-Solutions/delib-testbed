"""The purpose ``annuity`` and the present value of an annuity (``docs/core.md``, "The
calculation bases per purpose" and "The present value of an annuity and the *Rentenfaktor*").

- ``annuity`` is the fifth purpose; without a set of its own it reads the bases of the
  contract on every shipped point: the point's *Rechnungszins* and the access of the annuity
  role.
- The present value of an annuity of 1 euro a year, ``annuity_pv_of`` and ``annuity_pv``, is
  the sum over the months of the discount times the probability of living, computed a second
  time in the test straight from the rates of the table factory, on RV's point 22, ahead of
  its annuity, quarterly in arrears for a *Zeitrente* that rises, and monthly in advance for
  life, each with and without the *Rentengarantiezeit*, in a scratch copy of RV whose purpose
  ``annuity`` has an interest of its own and in a copy whose points carry the values of
  ``helpers.RV_PAYOUT_POINTS``.
- A guarantee adds the certain instalments, a cycle that does not divide 12 and another
  timing raise.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, RV_PAYOUT_POINTS, product_copy, set_points

RV = "klassische_rentenversicherung"
RLV = "risikolebensversicherung"
POINT = 22
PURPOSES = ("prem", "res", "surr", "bonus", "annuity")
BASIS_HEADER = "purpose,item,value,basis,provenance\n"


def direct_pv(model, item, start_m, cycle, timing, guarantee_m, term_m, esc_rate, rate):
    """The present value straight from the rates of the table: month by month the
    probability of living on the unisex blend of the role's table at the point's year of
    birth, and in each month that ends a payment the instalment discounted and weighted."""
    table = item.annuity_mort_table_name()
    w = model.Data.param("unisex_mix_male")
    tables = model.CoreTables
    last = tables.end_age(table) - 1

    def q_year(x):
        q_m = tables.q(table, "M", x, item.birth_year())
        q_f = tables.q(table, "F", x, item.birth_year())
        return 1.0 if q_m >= 1.0 and q_f >= 1.0 else w * q_m + (1.0 - w) * q_f

    alive = [1.0]
    m = start_m
    while alive[-1] > 0.0:
        x = item.issue_age() + m // 12
        assert x <= last
        q = q_year(x)
        q_mth = (1.0 if m % 12 == 11 else 0.0) if q >= 1.0 else 1.0 - (1.0 - q) ** (1.0 / 12.0)
        alive.append(alive[-1] * (1.0 - q_mth))
        m += 1
    total = 0.0
    for n in range(0, max(len(alive), guarantee_m + cycle) + cycle):
        pay_m = n if timing == "advance" else n - 1
        if pay_m < 0 or n % cycle != 0:
            continue
        if term_m > 0 and pay_m >= term_m:
            continue
        p = 1.0 if pay_m < guarantee_m else (alive[n] if n < len(alive) else 0.0)
        steps = (pay_m - (pay_m % cycle)) // 12
        total += cycle / 12.0 * (1.0 + esc_rate) ** steps * (1.0 + rate) ** (-n / 12.0) * p
    return total


@pytest.mark.parametrize("product", sorted(MODELS))
def test_the_purpose_annuity_reads_the_bases_of_the_contract(product, product_models):
    model = product_models(product)
    assert model.Data.basis_purposes() == PURPOSES
    for point_id in model.Data.model_point_table().index.tolist():
        item = model.Projection[point_id]
        assert item.basis_set("annuity") == {}
        # a tariff that leads its Verrentungszins converts at it (Riester's
        # annuity_rechnungszins), every other at the contract's Rechnungszins
        if item.annuity_rate_led():
            assert item.int_rate("annuity") == model.Data.param("annuity_rechnungszins")
        else:
            assert item.int_rate("annuity") == item.rechnungszins()
        if product != RLV:
            for sex in ("M", "F"):
                assert item.annuity_mort_access_basis(sex, "annuity") == (
                    item.annuity_mort_access(sex))


CASES = {
    "zeitrente": ("quarterly", 3, "arrears", 240, 0.01),
    "lifelong": ("monthly", 1, "advance", 0, 0.0),
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_present_value_is_the_sum_of_discount_times_survival(case, tmp_path):
    _freq, cycle, timing, term_m, esc_rate = CASES[case]
    folder = product_copy(tmp_path, RV)
    (folder / "param_basis.csv").write_text(
        BASIS_HEADER + "annuity,rechnungszins,0.005,Setzung,[std] test fixture\n",
        encoding="utf-8")
    copy = mx.read_model(folder / MODELS[RV], name="AnnuityPv")
    try:
        item = copy.Projection[POINT]
        assert item.int_rate("annuity") == 0.005 != item.int_rate("prem")
        start = item.ret_start_mth()
        assert start > 0 and item.guarantee_period_m() == 120
        values = {}
        for guarantee_m in (0, 120):
            for purpose in ("annuity", "prem"):
                rate = item.int_rate(purpose)
                value = item.annuity_pv_of(start, cycle, timing, guarantee_m, term_m, esc_rate,
                                           rate, item.annuity_mort_access_basis("M", purpose),
                                           item.annuity_mort_access_basis("F", purpose))
                assert value == pytest.approx(
                    direct_pv(copy, item, start, cycle, timing, guarantee_m, term_m, esc_rate,
                              rate), rel=1e-12, abs=0.0)
                values[guarantee_m, purpose] = value
        assert values[120, "annuity"] > values[0, "annuity"]
        assert values[0, "annuity"] > values[0, "prem"]
    finally:
        copy.close()


@pytest.fixture(scope="module")
def rv_payout(tmp_path_factory):
    """A scratch copy of RV whose points carry the values of ``helpers.RV_PAYOUT_POINTS``,
    which RV's schema points take from their points of descent since RV reads them."""
    folder = product_copy(tmp_path_factory.mktemp("annuity-pv"), RV)
    set_points(folder, RV_PAYOUT_POINTS)
    model = mx.read_model(folder / MODELS[RV], name="AnnuityPvPoints")
    yield model
    model.close()


def test_the_point_s_present_value_reads_its_terms(rv_payout):
    model = rv_payout
    item = model.Projection[POINT]
    assert (item.annuity_cycle(), item.annuity_timing(), item.annuity_term_m(),
            item.annuity_esc_rate()) == (3, "arrears", 240, 0.01)
    start = item.ret_start_mth()
    value = item.annuity_pv(start, "annuity")
    assert value == pytest.approx(direct_pv(model, item, start, 3, "arrears", 120, 240, 0.01,
                                            item.rechnungszins()), rel=1e-12, abs=0.0)
    with pytest.raises(Exception, match="invalid annuity cycle 5"):
        item.annuity_pv_of(start, 5, "advance", 0, 0, 0.0, 0.01, ("dav2004r_proxy", 0, 1.0),
                           ("dav2004r_proxy", 0, 1.0))
    with pytest.raises(Exception, match="invalid annuity_timing middle"):
        item.annuity_pv_of(start, 1, "middle", 0, 0, 0.0, 0.01, ("dav2004r_proxy", 0, 1.0),
                           ("dav2004r_proxy", 0, 1.0))
