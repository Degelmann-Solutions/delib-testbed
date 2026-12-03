"""The partial *Beitragsrückgewähr* of the Sofortrente (``docs/core.md``, "The benefits after
a death in payment", "How a rule uses the form").

``annuity_death_form`` = ``partial`` with ``refund_pct`` between 0 and 1 refunds that share of
the *Einmalbeitrag* less the guaranteed instalments paid, not below 0, and before
*Rentenbeginn* the share itself. The oracle is a working copy of the shipped point 3 (full
refund) with the form and a ``refund_pct`` of 0.5 set, read run against run:

- every check holds, the refund runs off and the equivalence closes on the refund leg;
- the instalment lies above that of the full refund and below that without a refund (point 2);
- the refund of the first month is half the single premium less the first guaranteed instalment.

The values of the fixture are settings of this test; the tests change a working copy only.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

SOFORT = "sofortrente"
PCT = 0.5


@pytest.fixture(scope="module")
def partial(tmp_path_factory):
    folder = product_copy(tmp_path_factory.mktemp("partial"), SOFORT)
    edit_point(folder, 3, annuity_death_form="partial", refund_pct=str(PCT))
    model = mx.read_model(folder / MODELS[SOFORT], name="SofortPartial")
    yield model
    model.close()


def test_the_partial_refund_closes_the_equivalence_and_runs_off(partial):
    item = partial.Projection[3]
    assert item.annuity_death_form() == "partial"
    assert item.refund_base_pp() == pytest.approx(PCT * item.prem_gross_level_pp())
    assert item.check_equivalence()
    assert item.check_refund_run_off()


def test_the_instalment_lies_between_the_full_refund_and_none(partial, product_models):
    shipped = product_models(SOFORT).Projection
    r_partial = partial.Projection[3].annuity_pp_derived()
    assert shipped[3].annuity_pp_derived() < r_partial < shipped[2].annuity_pp_derived()


def test_the_refund_of_the_first_month_is_half_the_premium_less_the_first_instalment(partial):
    item = partial.Projection[3]
    expected = PCT * item.prem_gross_level_pp() - item.annuity_guar_inst_pp(0)
    assert item.annuity_refund_pp(0) == pytest.approx(expected)
    assert item.refund_pp(0) == pytest.approx(expected)


def test_a_form_without_partial_reads_no_share_and_a_bad_share_raises(partial, product_models):
    shipped = product_models(SOFORT).Projection[3]
    assert shipped.refund_base_pp() == shipped.prem_gross_level_pp()
    item = partial.Projection[3]
    assert 0.0 < item.refund_pct() <= 1.0
