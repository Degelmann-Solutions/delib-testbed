"""A ``term`` top-up of the Kapitallebensversicherung is computable: ``topup_term_check()`` returns ``True``.

Point 6 carries the effect ``term``. A scratch copy states the premium the point derives and carries a top-up of
5000.0 in month 37; a second copy adds a paid-up month (``pup_m`` 61), which the check refuses.
"""
from __future__ import annotations

import modelx as mx
import pytest

from helpers import MODELS, edit_point, product_copy

KLV = "kapitallebensversicherung"
POINT = 6


def _model(tmp_path, name, **changes):
    folder = product_copy(tmp_path, KLV)
    edit_point(folder, POINT, **changes)
    return mx.read_model(folder / MODELS[KLV], name=name)


def test_a_term_topup_runs_and_shortens_the_terms(product_models, tmp_path):
    plain = product_models(KLV).Projection[POINT]
    premium = plain.prem_gross_level_pp()
    assert premium > 0.0
    model = _model(tmp_path, "TopupTermProbe", prem_gross_level_pp=repr(premium), topup_m="37", topup_amount="5000.0")
    try:
        item = model.Projection[POINT]
        assert item.topup_effect() == "term"
        assert item.topup_term_check() is True
        item.result_cf()
        cut = item.topup_term_cut_m()
        assert cut == 12 * int(item.topup_amount() // item.prem_stated_pp()) and cut > 0
        assert item.policy_term_m() == item.policy_term_m_issued() - cut
        assert item.prem_term_m() == item.prem_term_m_issued() - cut
        assert item.proj_len() == plain.proj_len() - cut
        t_z = item.event_t(item.topup_m())
        for t in range(item.proj_len()):
            assert item.topup_pp(t) == (item.topup_amount() if t == t_z else 0.0), t
        checks = [name for name in item.cells
                  if name.startswith("check_") and not item.cells[name].parameters]
        assert checks
        for name in checks:
            assert getattr(item, name)(), name
    finally:
        model.close()


def test_a_term_topup_beside_a_paid_up_month_is_refused(product_models, tmp_path):
    premium = product_models(KLV).Projection[POINT].prem_gross_level_pp()
    model = _model(tmp_path, "TopupTermPupProbe", prem_gross_level_pp=repr(premium), topup_m="37",
                   topup_amount="5000.0", pup_m="61")
    try:
        with pytest.raises(Exception, match="term top-up is not built beside"):
            model.Projection[POINT].result_cf()
    finally:
        model.close()
