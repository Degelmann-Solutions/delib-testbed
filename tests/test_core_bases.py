"""The calculation bases per purpose (``docs/core.md``, "The calculation bases per purpose").

- The purposes are ``prem``, ``res``, ``surr``, ``bonus`` and ``annuity``, in that order.
- Without a file ``param_basis.csv`` every purpose of every product has an empty set: on
  every shipped point ``int_rate`` gives every purpose the contract's ``rechnungszins()``,
  ``param_basis`` every item of the tariff-type file the value of ``param``, and
  ``mort_table_basis`` the table of ``mort_table_name()``; an unknown purpose raises.
- In a scratch copy of RLV a row of ``param_basis.csv`` gives its value to the purpose it
  names alone and leaves every other purpose at the value every purpose reads, the
  interest ``rechnungszins`` as a table choice and a cost loading; the copy is without RLV's
  rows per generation of the cost loading ``load_acq_bsum_once`` in ``param_keyed.csv``
  (the generations sold up to 2014), which a value of a purpose may not replace, and point 1
  is of a generation those rows do not name.
- In a scratch copy of KLV, without its rows per generation of the item in
  ``param_keyed.csv`` (which a value of a purpose may not replace, below), a table of the
  purpose ``res`` acts on the core's first-order rate of that purpose alone and a cost
  loading of it on the *Zillmer* charge of that purpose alone; point 1 is of a generation
  those rows do not name.
- The loader refuses a file with other columns, an unknown purpose, a padded item, an item
  of the core file, an item of no layer of the tariff type, an item with values per tariff
  or generation, a value that is no number, an interest below 0 and an item twice for one
  purpose, each with a ``ValueError`` naming the file; the copies of RLV that test the other
  faults on ``load_acq_bsum_once`` are without its rows per generation.

The tests read shipped points only and change scratch copies only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import CORE_MODEL, MODELS, product_copy, raised_value_error

RLV = "risikolebensversicherung"
BASIS_HEADER = "purpose,item,value,basis,provenance\n"
PURPOSES = ("prem", "res", "surr", "bonus", "annuity")
POINT = 1


def drop_keyed_rows(folder, item: str) -> None:
    """Drop the rows of ``item`` from ``param_keyed.csv`` of a scratch copy; at least one."""
    path = folder / "param_keyed.csv"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if line.split(",")[2:3] != [item]]
    assert len(kept) < len(lines)
    path.write_text("".join(kept), encoding="utf-8")


def write_basis(folder, *rows: str, header: str = BASIS_HEADER) -> None:
    """Write ``param_basis.csv`` into a scratch copy of a product folder, one line per row."""
    (folder / "param_basis.csv").write_text(
        header + "".join(f"{row},Setzung,[std] test fixture\n" for row in rows),
        encoding="utf-8")


def test_the_purposes():
    core = mx.read_model(CORE_MODEL)
    try:
        assert core.Data.basis_purposes() == PURPOSES
    finally:
        core.close()


@pytest.mark.parametrize("product", sorted(MODELS))
def test_without_the_file_every_purpose_reads_the_basis_of_today(product, product_models):
    model = product_models(product)
    assert not model.Data.param_basis_path().exists()
    assert model.Data.param_basis_sets() == {purpose: {} for purpose in PURPOSES}
    layers = model.Data.param_layers()
    points = model.Data.model_point_table().index.tolist()
    for point_id in points:
        item = model.Projection[point_id]
        rate = item.rechnungszins()
        for purpose in PURPOSES:
            assert item.basis_set(purpose) == {}
            value = item.int_rate(purpose)
            if purpose == "annuity" and item.annuity_rate_led():
                # the tariff's Verrentungszins, Riester's annuity_rechnungszins (docs/core.md,
                # "The calculation bases per purpose")
                rate_of = layers["tariff_type"]["annuity_rechnungszins"]
                assert value == rate_of and type(value) is float, (point_id, purpose)
                continue
            assert value == rate and type(value) is float, (point_id, purpose)
    item = model.Projection[points[0]]
    for purpose in PURPOSES:
        for layer in ("tariff_type",):
            for name, value in layers[layer].items():
                got = item.param_basis(purpose, name)
                assert got == value and type(got) is type(value), (purpose, name)
        if "mort_table" in layers["tariff_type"]:
            assert item.mort_table_basis(purpose) == item.mort_table_name()


@pytest.mark.parametrize("cell, args", [
    ("basis_set", ("cost",)), ("int_rate", ("cost",)),
    ("param_basis", ("reserve", "load_acq_bsum_once")), ("mort_table_basis", ("bonus_basis",)),
])
def test_an_unknown_purpose_raises(product_models, cell, args):
    item = product_models("kapitallebensversicherung").Projection[POINT]
    with pytest.raises(Exception) as raised:
        getattr(item, cell)(*args)
    assert raised_value_error(raised, "invalid purpose " + args[0])


def test_a_row_gives_its_value_to_its_purpose_alone(tmp_path, product_models):
    shipped = product_models(RLV).Projection[POINT]
    rate = shipped.rechnungszins()
    folder = product_copy(tmp_path, RLV)
    drop_keyed_rows(folder, "load_acq_bsum_once")
    write_basis(folder, "res,rechnungszins,0.0175", "surr,load_acq_bsum_once,0.04",
                "res,mort_nr_table,dav2008t_proxy", "bonus,rechnungszins,0")
    copy = mx.read_model(folder / MODELS[RLV], name="BasisProbe")
    try:
        item = copy.Projection[POINT]
        assert item.int_rate("res") == 0.0175
        assert item.int_rate("bonus") == 0.0 and type(item.int_rate("bonus")) is float
        assert item.int_rate("prem") == rate and item.int_rate("surr") == rate
        assert item.param_basis("surr", "load_acq_bsum_once") == 0.04
        for purpose in ("prem", "res", "bonus"):
            assert item.param_basis(purpose, "load_acq_bsum_once") == 0.025
        assert item.param_basis("res", "mort_nr_table") == "dav2008t_proxy"
        assert item.param_basis("prem", "mort_nr_table") == "dav2008t_nr_proxy"
        assert item.param("load_acq_bsum_once") == 0.025
        assert item.rechnungszins() == rate
        assert item.disc_factor(3, "res") == (1.0 + 0.0175) ** -3
        assert item.disc_factor(3, "prem") == (1.0 + rate) ** -3
        assert item.disc_factor_mth(36, "res") == item.disc_factor(3, "res")
        assert copy.Data.param_basis_sets() == {
            "prem": {}, "res": {"rechnungszins": 0.0175, "mort_nr_table": "dav2008t_proxy"},
            "surr": {"load_acq_bsum_once": 0.04}, "bonus": {"rechnungszins": 0},
            "annuity": {}}
    finally:
        copy.close()


@pytest.mark.parametrize("rows, header, words", [
    (["res,load_acq_bsum_once,0.04"], "zweck,item,value,basis,provenance\n",
     "has the columns"),
    (["reserve,load_acq_bsum_once,0.04"], BASIS_HEADER, "has the purpose 'reserve'"),
    (["res, load_acq_bsum_once,0.04"], BASIS_HEADER, "padded with whitespace"),
    (["res,check_tol,1e-6"], BASIS_HEADER, "is a core item"),
    (["res,probe_unknown,1.0"], BASIS_HEADER, "neither rechnungszins nor an item"),
    (["res,load_acq_bsum_once,abc"], BASIS_HEADER, "no number"),
    (["res,rechnungszins,-0.01"], BASIS_HEADER, "allowed is a number >= 0"),
    (["res,load_acq_bsum_once,0.04", "res,load_acq_bsum_once,0.03"], BASIS_HEADER,
     "stands twice for the purpose 'res'"),
], ids=["header", "purpose", "padded", "core_item", "no_layer", "no_number",
        "negative_interest", "twice"])
def test_the_loader_refuses_a_broken_file(tmp_path, rows, header, words):
    folder = product_copy(tmp_path, RLV)
    drop_keyed_rows(folder, "load_acq_bsum_once")
    write_basis(folder, *rows, header=header)
    copy = mx.read_model(folder / MODELS[RLV], name="BasisBroken")
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.param_basis_sets()
    finally:
        copy.close()
    assert words in str(raised.value) and "param_basis.csv" in str(raised.value)


def test_the_loader_refuses_an_item_with_values_per_tariff(tmp_path):
    folder = product_copy(tmp_path, RLV)
    (folder / "param_keyed.csv").write_text(
        "tariff_id,tariff_generation,item,value,basis,provenance\n"
        "risiko_linear,-,load_acq_bsum_once,0.03,Setzung,[std] test fixture\n",
        encoding="utf-8")
    write_basis(folder, "res,load_acq_bsum_once,0.04")
    copy = mx.read_model(folder / MODELS[RLV], name="BasisKeyed")
    try:
        with pytest.raises(Exception) as raised:
            copy.Data.param_basis_sets()
    finally:
        copy.close()
    assert "has values per tariff or generation" in str(raised.value)


def test_the_table_of_a_purpose_acts_on_the_core_s_first_order_rate(tmp_path, product_models):
    klv = "kapitallebensversicherung"
    shipped = product_models(klv).Projection[POINT]
    folder = product_copy(tmp_path, klv)
    drop_keyed_rows(folder, "mort_table")
    write_basis(folder, "res,mort_table,dav2004r_proxy")
    copy = mx.read_model(folder / MODELS[klv], name="BasisTableProbe")
    try:
        item = copy.Projection[POINT]
        assert item.mort_table_basis("res") == "dav2004r_proxy"
        assert item.mort_table_basis("prem") == item.mort_table_name() == "dav2008t_proxy"
        x = item.age(0)
        own = item.unisex_blend(
            copy.CoreTables.q("dav2004r_proxy", "M", x, item.birth_year()),
            copy.CoreTables.q("dav2004r_proxy", "F", x, item.birth_year()))
        assert item.mort_rate_tariff_at_age(x, "res") == own
        assert item.mort_rate_tariff_at_age(x, "prem") == shipped.mort_rate_tariff_at_age(x, "prem")
        assert item.mort_rate_tariff_at_age(x, "res") != item.mort_rate_tariff_at_age(x, "prem")
        assert item.mort_rate(0) == shipped.mort_rate(0)
    finally:
        copy.close()


def test_the_costs_of_a_purpose_act_on_the_zillmer_charge(tmp_path, product_models):
    klv = "kapitallebensversicherung"
    shipped = product_models(klv).Projection[POINT]
    folder = product_copy(tmp_path, klv)
    drop_keyed_rows(folder, "load_acq_bsum_once")
    write_basis(folder, "res,load_acq_bsum_once,0.04")
    copy = mx.read_model(folder / MODELS[klv], name="BasisCostProbe")
    try:
        item = copy.Projection[POINT]
        assert item.alpha_rate("res") == 0.04
        assert item.alpha_rate("prem") == shipped.alpha_rate("prem") == 0.025
        assert item.zillmer_amount("res") == item.zillmer_on() * 0.04 * item.beitragssumme()
        assert item.zillmer_amount("prem") == shipped.zillmer_amount("prem")
        assert item.prem_gross_level_pp() == shipped.prem_gross_level_pp()
    finally:
        copy.close()


def test_klv_reads_the_bases_of_the_purpose_of_each_formula(tmp_path, product_models):
    klv = "kapitallebensversicherung"
    shipped = product_models(klv).Projection[POINT]
    folder = product_copy(tmp_path, klv)
    write_basis(folder, "surr,rechnungszins,0.03", "bonus,rechnungszins,0")
    copy = mx.read_model(folder / MODELS[klv], name="BasisKlvProbe")
    try:
        item = copy.Projection[POINT]
        k = 5
        assert item.res_pp(k, "res") == shipped.res_pp(k, "res")
        assert item.res_pp_at(k, "AFT_INT") == shipped.res_pp_at(k, "AFT_INT")
        assert item.prem_gross_level_pp() == shipped.prem_gross_level_pp()
        assert item.res_zill_pp(k + 1, "surr") != shipped.res_zill_pp(k + 1, "surr")
        assert item.res_guar_pp(k) != shipped.res_guar_pp(k)
        assert item.zins_ueberschuss_rate(k) == max(0.0, item.decl_rate(k))
        assert shipped.zins_ueberschuss_rate(k) == max(
            0.0, shipped.decl_rate(k) - shipped.rechnungszins())
    finally:
        copy.close()
