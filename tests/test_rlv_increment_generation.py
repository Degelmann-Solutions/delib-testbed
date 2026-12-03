"""The tariff generation of an increase on the basis at inception (``docs/core.md``, "The
contract and its slices", rule 4), tested on the Risikolebensversicherung, whose module is not
changed.

A scratch copy of the product, core included, gets rows behind the shipped table, slices of
the contract of point 1 (generation 2025, the *Stammscheibe*) that state another generation:

- a *Nachversicherung* of ``increment_basis`` = ``inception`` reads the generation of the
  *Stammscheibe*, and its premium is that of a row that states that generation itself; on
  ``current`` it reads its own, and a premium of its own;
- the *Stammscheibe* reads its own generation in every case, and a lone increase on ``current``
  raises nothing;
- ``contract_stamm_slice()`` raises ``ValueError`` where a contract has no *Stammscheibe* or
  two, and so does ``tariff_generation()`` of an increase on ``inception`` there.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, product_copy, raised_value_error, read_points, write_points

RLV = "risikolebensversicherung"
BASE, OTHER = "2025", "2000"          # generations of the list of the product


@pytest.fixture(scope="module")
def probe(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("RlvIncrementProbe"), RLV)
    columns, rows = read_points(folder)
    first = rows[1]
    last = max(rows)
    assert first[columns.index("tariff_generation")] == BASE
    new = {}

    def add(offset, contract, slice_no, kind, basis, generation):
        fields = list(first)
        fields[0] = str(last + offset)
        for column, value in (("contract_id", contract), ("slice_no", str(slice_no)),
                              ("slice_kind", kind), ("increment_basis", basis),
                              ("tariff_generation", generation)):
            fields[columns.index(column)] = value
        rows[last + offset] = fields
        new[offset] = last + offset

    add(1, "RLV-000001", 2, "nachversicherung", "inception", OTHER)
    add(2, "RLV-000001", 3, "nachversicherung", "current", OTHER)
    add(3, "RLV-000001", 4, "nachversicherung", "current", BASE)
    add(4, "RLV-000001", 5, "nachversicherung", "inception", BASE)
    add(5, "RLV-LONE", 1, "nachversicherung", "inception", OTHER)      # no Stammscheibe
    add(6, "RLV-LONE-CURRENT", 1, "nachversicherung", "current", OTHER)
    add(7, "RLV-TWO", 1, "stamm", "inception", OTHER)
    add(8, "RLV-TWO", 2, "stamm", "inception", BASE)
    write_points(folder, columns, rows)
    model = mx.read_model(folder / MODELS[RLV], name="RlvIncrementProbe")
    yield model, new
    model.close()


def test_an_increase_at_inception_reads_the_generation_of_the_stammscheibe(probe):
    model, new = probe
    inception, own = model.Projection[new[1]], model.Projection[new[3]]
    assert inception.tariff_generation() == BASE
    assert inception.model_point()["tariff_generation"] == int(OTHER)
    assert inception.prem_gross_level_pp() == own.prem_gross_level_pp()
    assert inception.rechnungszins() == own.rechnungszins()


def test_an_increase_on_current_reads_its_own_generation(probe):
    model, new = probe
    current = model.Projection[new[2]]
    assert current.tariff_generation() == OTHER
    assert current.prem_gross_level_pp() != model.Projection[new[1]].prem_gross_level_pp()
    assert current.prem_gross_level_pp() != model.Projection[1].prem_gross_level_pp()
    assert model.Projection[new[4]].tariff_generation() == BASE


def test_the_stammscheibe_is_unchanged(probe):
    model, new = probe
    first = model.Projection[1]
    assert first.is_stamm_slice() and first.tariff_generation() == BASE
    assert first.prem_gross_level_pp() == model.Projection[new[3]].prem_gross_level_pp()
    assert model.Projection[new[7]].tariff_generation() == OTHER   # a row of its own kind


def test_the_stammscheibe_is_read_where_it_is_unique(probe):
    model, new = probe
    assert model.Projection[1].contract_stamm_slice() == 1
    assert model.Projection[new[6]].tariff_generation() == OTHER   # no error on current
    for offset, message in ((5, "contract RLV-LONE has 0 slices of the kind stamm, not one"),
                            (8, "contract RLV-TWO has 2 slices of the kind stamm, not one")):
        with pytest.raises(Exception) as raised:
            model.Projection[new[offset]].contract_stamm_slice()
        assert raised_value_error(raised, message)
    with pytest.raises(Exception) as raised:
        model.Projection[new[5]].tariff_generation()
    assert raised_value_error(raised, "contract RLV-LONE has 0 slices of the kind stamm, not one")
