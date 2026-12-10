"""The common core of phase 3 (``docs/core.md``): grep test, override reasons, trace.

- No file under ``core/`` names a product: no product folder name, model name or model
  prefix as a case-sensitive whole word.
- A product cell that redefines a cell of a core base carries an ``Override reason:`` line
  in its docstring.
- RLV takes ``model_point`` from the core, and the traced modelx model shows it.
- Every product has the core spaces as bases, and every cell unified into the core
  (``CORE_CELLS``) is defined in the core and, in every product, either derived from the
  core, with the core's formula, or overridden with the reason the override test requires;
  which of the two a product does is its own, so a rule that overrides a core cell needs its
  reason and no entry here.
- Every product's core layer holds the items of ``CORE_ITEMS`` (``tests/helpers.py``) with
  their types, among them ``rate_cap_eps``, 1e-12 as a ``float``.
- Every model point opens at the valuation date, the core item ``valuation_year``, but
  RLV's, which are dated by their ``issue_date``, and the core file has no unused item but
  the ones a test reads
  (``CORE_ITEMS_READ_BY_TESTS``).

The other themes of the core stand in the files ``tests/test_core_*.py``: the cells of the
``Projection`` (``test_core_projection.py``), the parameter files and their loader
(``test_core_param_files.py``), the moved References and formula literals
(``test_core_literals.py``), the usage scan (``test_core_param_usage.py``), the tables and
their lookups (``test_core_lookups.py``), the payment frequencies
(``test_core_frequencies.py``), Pflege (``test_core_pflege.py``) and BU's cohorts
(``test_core_bu.py``). What they share stands in ``tests/helpers.py``, the fixture
``product_models`` in ``tests/conftest.py``; the files sort before
``tests/test_core_quota.py``, so the models are read once and closed before it.
"""
from __future__ import annotations

import re
from pathlib import Path

import modelx as mx
import pytest

from helpers import CORE_DIR, CORE_ITEMS, CORE_MODEL, MODELS, PRODUCTS_DIR, ROOT, param_usage


MODEL_PREFIXES = ("Basis", "BU", "FRV", "Index", "KLV", "RV", "Pflege", "Riester", "RLV", "Sofort")
FORBIDDEN = sorted(set(MODELS) | set(MODELS.values()) | set(MODEL_PREFIXES))
FORBIDDEN_RE = re.compile(r"\b(" + "|".join(map(re.escape, FORBIDDEN)) + r")\b")
OVERRIDE_REASON_RE = re.compile(r"^\s*Override reason:\s*\S", re.MULTILINE)
CORE_PREFIX = "Core"


def core_files() -> list[Path]:
    return sorted(p for p in CORE_DIR.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts)


def test_the_core_is_a_model_with_data_projection_and_tables():
    assert (CORE_MODEL / "_system.json").is_file()
    model = mx.read_model(CORE_MODEL)
    try:
        assert sorted(model.spaces) == ["Data", "Projection", "Tables"]
        assert model.Projection.formula.parameters == ("point_id",)
    finally:
        model.close()


def test_no_core_file_names_a_product():
    files = core_files()
    assert files, "core/ holds no file"
    found = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        for match in FORBIDDEN_RE.finditer(text):
            found.append(f"{path.relative_to(ROOT)}: {match.group(1)}")
    assert not found, "core files name a product:\n" + "\n".join(found)


def test_the_grep_finds_every_forbidden_word():
    for word in FORBIDDEN:
        assert FORBIDDEN_RE.search(f"see {word}.") is not None, word
    assert FORBIDDEN_RE.search("Indexed BUT rv basis_x") is None


def core_bases(space) -> list:
    """The bases of a product space that are core spaces in the product's model."""
    return [base for base in space.bases if base.name.startswith(CORE_PREFIX)]


def override_violations(model) -> list[str]:
    """``space.cell`` for every override of a core cell without an ``Override reason:`` line."""
    violations = []
    for space in model.spaces.values():
        if space.name.startswith(CORE_PREFIX):
            continue
        bases = core_bases(space)
        if not bases:
            continue
        for name, cell in space.cells.items():
            if not cell._is_defined():
                continue
            if not any(name in base.cells for base in bases):
                continue
            if not OVERRIDE_REASON_RE.search(cell.doc or ""):
                violations.append(f"{space.name}.{name}")
    return violations


def products_with_core() -> list[str]:
    """Products whose model folder holds a core space (``Core…``)."""
    return sorted(product for product, model in MODELS.items()
                  if any(p.name.startswith(CORE_PREFIX)
                         for p in (PRODUCTS_DIR / product / model).iterdir()))


def test_every_product_has_a_core_base():
    assert products_with_core() == sorted(MODELS)


@pytest.mark.parametrize("product", products_with_core())
def test_every_override_of_a_core_cell_has_a_reason(product, product_models):
    model = product_models(product)
    assert any(core_bases(space) for space in model.spaces.values()), product
    violations = override_violations(model)
    assert not violations, f"{product}: overrides without 'Override reason:': {violations}"


@pytest.mark.parametrize("product", sorted(MODELS))
def test_data_and_projection_have_the_core_spaces_as_bases(product, product_models):
    model = product_models(product)
    assert model.Data.bases == [model.CoreData]
    assert model.Projection.bases == [model.CoreProjection]


# Cells unified into the core: space -> cell -> {product: "derived" or "override"}, how each
# product took the cell when phase 3 unified it; a product not named did not have the cell
# then. The core defines each cell once; the test holds every product to the convention, not
# to these kinds: a product derives the cell with the core's formula or overrides it with its
# reason (test_every_override_of_a_core_cell_has_a_reason), and a later rule may do either.
CORE_CELLS = {
    "Data": {
        "input_dir": dict.fromkeys(MODELS, "derived"),
        "model_point_table": dict.fromkeys(MODELS, "derived"),
        "schema_paths": dict.fromkeys(MODELS, "derived"),
        "schema_rows": dict.fromkeys(MODELS, "derived"),
        "schema_values": dict.fromkeys(MODELS, "derived"),
        "schema_columns": dict.fromkeys(MODELS, "derived"),
        "schema_allowed": dict.fromkeys(MODELS, "derived"),
        "schema_accepts": dict.fromkeys(MODELS, "derived"),
        "model_point_refused": dict.fromkeys(MODELS, "derived"),
        "lapse_table_index": {"berufsunfaehigkeit": "derived",
                              "fondsgebundene_rentenversicherung": "derived",
                              "indexpolice": "override",
                              "kapitallebensversicherung": "derived",
                              "klassische_rentenversicherung": "derived",
                              "pflegerentenversicherung": "derived",
                              "riester_rente": "derived",
                              "risikolebensversicherung": "derived"},
        # The rows per generation of a table keyed by the year of issue or the policy year
        # (docs/core.md, "Values per tariff and generation").
        "table_rows": dict.fromkeys(MODELS, "derived"),
        "table_generations": dict.fromkeys(MODELS, "derived"),
        "table_dict_of": dict.fromkeys(MODELS, "derived"),
        "lapse_table": {"berufsunfaehigkeit": "derived",
                        "fondsgebundene_rentenversicherung": "derived",
                        "indexpolice": "derived",
                        "kapitallebensversicherung": "derived",
                        "klassische_rentenversicherung": "derived",
                        "pflegerentenversicherung": "derived",
                        "riester_rente": "derived",
                        "risikolebensversicherung": "derived"},
        "lapse_table_generations": {"berufsunfaehigkeit": "derived",
                                    "fondsgebundene_rentenversicherung": "derived",
                                    "indexpolice": "derived",
                                    "kapitallebensversicherung": "derived",
                                    "klassische_rentenversicherung": "derived",
                                    "pflegerentenversicherung": "derived",
                                    "riester_rente": "derived",
                                    "risikolebensversicherung": "derived"},
        "lapse_table_dict_of": {"berufsunfaehigkeit": "derived",
                                "fondsgebundene_rentenversicherung": "derived",
                                "indexpolice": "derived",
                                "kapitallebensversicherung": "derived",
                                "klassische_rentenversicherung": "derived",
                                "pflegerentenversicherung": "derived",
                                "riester_rente": "derived",
                                "risikolebensversicherung": "derived"},
        "rentenfaktor_table_index": {"basisrente": "derived",
                                     "fondsgebundene_rentenversicherung": "override",
                                     "klassische_rentenversicherung": "derived"},
        "rentenfaktor_table": {"basisrente": "derived",
                               "fondsgebundene_rentenversicherung": "derived",
                               "klassische_rentenversicherung": "derived"},
        "prem_freq_table": {"basisrente": "derived",
                            "berufsunfaehigkeit": "derived",
                            "fondsgebundene_rentenversicherung": "derived",
                            "indexpolice": "derived",
                            "kapitallebensversicherung": "derived",
                            "klassische_rentenversicherung": "derived",
                            "pflegerentenversicherung": "derived",
                            "riester_rente": "derived",
                            "risikolebensversicherung": "derived"},
        "surplus_table_index": {"basisrente": "derived",
                                "riester_rente": "derived"},
        "surplus_table": {"basisrente": "derived",
                          "riester_rente": "derived"},
        "charge_table_index": {"basisrente": "derived",
                               "fondsgebundene_rentenversicherung": "derived",
                               "klassische_rentenversicherung": "derived"},
        "charge_table": {"basisrente": "derived",
                         "fondsgebundene_rentenversicherung": "derived",
                         "klassische_rentenversicherung": "derived"},
        "charge_table_items": dict.fromkeys(MODELS, "derived"),
        # The rows of a table per generation of the core's tables (docs/core.md, "Values per
        # tariff and generation", "Rows of a table per generation").
        "charge_table_generations": dict.fromkeys(MODELS, "derived"),
        "charge_table_dict_of": dict.fromkeys(MODELS, "derived"),
        "rentenfaktor_table_generations": dict.fromkeys(MODELS, "derived"),
        "rentenfaktor_table_dict_of": dict.fromkeys(MODELS, "derived"),
        "hoechstrechnungszins_table": {"sofortrente": "derived"},
        "hoechstrechnungszins_table_generations": {"sofortrente": "derived"},
        "model_point_table_dict": dict.fromkeys(MODELS, "derived"),
        # The lines of each contract (docs/core.md, "The contract and its slices").
        "contract_points": dict.fromkeys(MODELS, "derived"),
        "param_core_path": dict.fromkeys(MODELS, "derived"),
        "param_tables_path": dict.fromkeys(MODELS, "derived"),
        "param_tariff_path": dict.fromkeys(MODELS, "derived"),
        "param_paths": dict.fromkeys(MODELS, "derived"),
        "param_rows": dict.fromkeys(MODELS, "derived"),
        "param_layers": dict.fromkeys(MODELS, "derived"),
        "param_dict": dict.fromkeys(MODELS, "derived"),
        "param": dict.fromkeys(MODELS, "derived"),
        "param_indirect": dict.fromkeys(MODELS, "derived"),
        "param_value": dict.fromkeys(MODELS, "derived"),
        "param_keyed_path": dict.fromkeys(MODELS, "derived"),
        "param_keyed_rows": dict.fromkeys(MODELS, "derived"),
        "param_keyed": dict.fromkeys(MODELS, "derived"),
        # The sets of calculation bases per purpose (docs/core.md, "The calculation bases
        # per purpose").
        "basis_purposes": dict.fromkeys(MODELS, "derived"),
        "param_basis_path": dict.fromkeys(MODELS, "derived"),
        "param_basis_rows": dict.fromkeys(MODELS, "derived"),
        "param_basis_sets": dict.fromkeys(MODELS, "derived"),
        # The keyed table access (docs/core.md, "The table factory", "The keyed table access").
        "param_table_keys_path": dict.fromkeys(MODELS, "derived"),
        "param_table_keys_rows": dict.fromkeys(MODELS, "derived"),
        "param_table_keys": dict.fromkeys(MODELS, "derived"),
        # The optional items and the age shifts by year of birth (docs/core.md, "The table
        # factory", "The annuity role and the age shift by year of birth").
        "param_has": dict.fromkeys(MODELS, "derived"),
        "param_age_shift_path": dict.fromkeys(MODELS, "derived"),
        "param_age_shift_rows": dict.fromkeys(MODELS, "derived"),
        "param_age_shift": dict.fromkeys(MODELS, "derived"),
        "generation_windows": dict.fromkeys(MODELS, "derived"),
        "lapse_table_dict": dict.fromkeys(MODELS, "derived"),
        "rentenfaktor_table_dict": dict.fromkeys(MODELS, "derived"),
        "prem_freq_table_dict": dict.fromkeys(MODELS, "derived"),
        "surplus_table_dict": dict.fromkeys(MODELS, "derived"),
        "charge_table_dict": dict.fromkeys(MODELS, "derived"),
        "hoechstrechnungszins_table_dict": dict.fromkeys(MODELS, "derived"),
        "hoechstrechnungszins_table_dict_of": dict.fromkeys(MODELS, "derived"),
    },
    "Projection": {
        "model_point": dict.fromkeys(MODELS, "derived"),
        "policy_id": {"fondsgebundene_rentenversicherung": "derived",
                      "indexpolice": "derived",
                      "kapitallebensversicherung": "derived",
                      "pflegerentenversicherung": "derived",
                      "risikolebensversicherung": "derived",
                      "sofortrente": "derived"},
        # The read cells of the slice and the cells of its contract (docs/core.md, "The
        # contract and its slices").
        "contract_id": dict.fromkeys(MODELS, "derived"),
        "slice_no": dict.fromkeys(MODELS, "derived"),
        "slice_kind": dict.fromkeys(MODELS, "derived"),
        "is_stamm_slice": dict.fromkeys(MODELS, "derived"),
        "contract_slices": dict.fromkeys(MODELS, "derived"),
        "contract_slice_value": dict.fromkeys(MODELS, "derived"),
        "contract_slice_count": dict.fromkeys(MODELS, "derived"),
        "contract_stamm_slice": dict.fromkeys(MODELS, "derived"),
        "contract_sum": dict.fromkeys(MODELS, "derived"),
        "contract_sum_assured": dict.fromkeys(MODELS, "derived"),
        "contract_prem_gross_level_pp": dict.fromkeys(MODELS, "derived"),
        # The read cells of the two keys a value or a row is given by (docs/core.md, "The
        # parameter files", "Values per tariff and generation").
        "tariff_id": dict.fromkeys(MODELS, "derived"),
        "tariff_generation": dict.fromkeys(MODELS, "derived"),
        "table_generation": dict.fromkeys(MODELS, "derived"),
        # The read cells of the tariff features (docs/core.md, "The tariff features").
        "sales_channel": dict.fromkeys(MODELS, "derived"),
        "is_net_tariff": dict.fromkeys(MODELS, "derived"),
        "is_kollektiv": dict.fromkeys(MODELS, "derived"),
        "rating_age_shift": dict.fromkeys(MODELS, "derived"),
        "manual_adj_pp_init": {**dict.fromkeys(MODELS, "derived"),
                               "kapitallebensversicherung": "override"},
        "special_terms_key": dict.fromkeys(MODELS, "derived"),
        "coinsurance_share": dict.fromkeys(MODELS, "derived"),
        "param": dict.fromkeys(MODELS, "derived"),
        "basis_set": dict.fromkeys(MODELS, "derived"),
        "param_basis": dict.fromkeys(MODELS, "derived"),
        "int_rate": dict.fromkeys(MODELS, "derived"),
        "annuity_rate_led": dict.fromkeys(MODELS, "derived"),
        "mort_table_basis": dict.fromkeys(MODELS, "derived"),
        "table_access_of": dict.fromkeys(MODELS, "derived"),
        "table_access": dict.fromkeys(MODELS, "derived"),
        "age_shift_of": dict.fromkeys(MODELS, "derived"),
        "age_shift_at": dict.fromkeys(MODELS, "derived"),
        "annuity_role_led": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_table_name": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_access": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_rate_table": dict.fromkeys(MODELS, "derived"),
        # The present value of an annuity (docs/core.md, "The present value of an annuity
        # and the Rentenfaktor").
        "annuity_mort_access_basis": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_rate_of": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_rate_mth_of": dict.fromkeys(MODELS, "derived"),
        "annuity_pv_of": dict.fromkeys(MODELS, "derived"),
        "annuity_pv": dict.fromkeys(MODELS, "derived"),
        "rf_int": dict.fromkeys(MODELS, "derived"),
        "rf_form": dict.fromkeys(MODELS, "derived"),
        "param_at": dict.fromkeys(MODELS, "derived"),
        "table_access_at": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_access_gen": dict.fromkeys(MODELS, "derived"),
        "rf_start_mth": dict.fromkeys(MODELS, "derived"),
        "rf_calendar_year": dict.fromkeys(MODELS, "derived"),
        "rf_generation": dict.fromkeys(MODELS, "derived"),
        "generation_rate": dict.fromkeys(MODELS, "derived"),
        "rf_curr_rate": dict.fromkeys(MODELS, "derived"),
        "rf_guar": dict.fromkeys(MODELS, "derived"),
        "rf_curr": dict.fromkeys(MODELS, "derived"),
        "rf_applied": dict.fromkeys(MODELS, "derived"),
        "rf_annuity_mth_pp": dict.fromkeys(MODELS, "derived"),
        "smoker_key": dict.fromkeys(MODELS, "derived"),
        # A change of the smoker status and of the occupation class (docs/core.md, "The
        # change of the smoker status and the occupation class").
        "smoker_changes": {**dict.fromkeys(MODELS, "derived"),
                           "risikolebensversicherung": "override"},
        "smoker_mth": dict.fromkeys(MODELS, "derived"),
        "occupation_class_changes": {**dict.fromkeys(MODELS, "derived"),
                                     "risikolebensversicherung": "override"},
        "occupation_class_mth": dict.fromkeys(MODELS, "derived"),
        "sum_assured": {"fondsgebundene_rentenversicherung": "derived",
                        "kapitallebensversicherung": "derived",
                        "risikolebensversicherung": "derived"},
        # A quantity of the contract from an event month on (docs/core.md, "The agreed events").
        "sum_assured_changes": dict.fromkeys(MODELS, "derived"),
        "sum_assured_mth": dict.fromkeys(MODELS, "derived"),
        # The increases, each a tranche with a waiting period of its own (docs/core.md, "The
        # increases and the waiting period").
        "sum_increases": {**dict.fromkeys(MODELS, "derived"),
                          "risikolebensversicherung": "override"},
        "increase_held": dict.fromkeys(MODELS, "derived"),
        "sum_increase_factor": dict.fromkeys(MODELS, "derived"),
        "increase_tranches": dict.fromkeys(MODELS, "derived"),
        "suicide_clock_mth": dict.fromkeys(MODELS, "derived"),
        "suicide_window_m": dict.fromkeys(MODELS, "derived"),
        "in_suicide_window": dict.fromkeys(MODELS, "derived"),
        "rating_factor": {"berufsunfaehigkeit": "derived",
                          "kapitallebensversicherung": "derived",
                          "pflegerentenversicherung": "derived",
                          "risikolebensversicherung": "derived"},
        "scenario_id": {"basisrente": "derived",
                        "fondsgebundene_rentenversicherung": "derived",
                        "kapitallebensversicherung": "derived",
                        "klassische_rentenversicherung": "derived",
                        "riester_rente": "derived"},
        "karenz_m": {"berufsunfaehigkeit": "derived",
                     "pflegerentenversicherung": "derived"},
        "prem_freq": {"basisrente": "derived",
                      "berufsunfaehigkeit": "derived",
                      "fondsgebundene_rentenversicherung": "derived",
                      "indexpolice": "derived",
                      "kapitallebensversicherung": "derived",
                      "klassische_rentenversicherung": "derived",
                      "pflegerentenversicherung": "derived",
                      "riester_rente": "derived",
                      "risikolebensversicherung": "derived"},
        "prem_freq_load": {"basisrente": "derived",
                           "berufsunfaehigkeit": "derived",
                           "indexpolice": "derived",
                           "kapitallebensversicherung": "override",
                           "klassische_rentenversicherung": "derived",
                           "riester_rente": "derived",
                           "risikolebensversicherung": "derived"},
        "instalments": {"berufsunfaehigkeit": "derived",
                        "fondsgebundene_rentenversicherung": "derived",
                        "kapitallebensversicherung": "derived",
                        "pflegerentenversicherung": "derived",
                        "risikolebensversicherung": "derived"},
        # A quantity of the contract from an event month on (docs/core.md, "The agreed events").
        "prem_freq_changes": dict.fromkeys(MODELS, "derived"),
        "prem_freq_mth": dict.fromkeys(MODELS, "derived"),
        "instalments_mth": dict.fromkeys(MODELS, "derived"),
        "prem_cycle_mth": dict.fromkeys(MODELS, "derived"),
        "prem_freq_load_mth": {**dict.fromkeys(MODELS, "derived"),
                               "kapitallebensversicherung": "override"},
        "prem_form": {"basisrente": "derived",
                      "fondsgebundene_rentenversicherung": "derived",
                      "indexpolice": "derived",
                      "klassische_rentenversicherung": "derived",
                      "pflegerentenversicherung": "derived",
                      "risikolebensversicherung": "override"},
        "prem_cycle": {"berufsunfaehigkeit": "derived",
                       "fondsgebundene_rentenversicherung": "derived",
                       "kapitallebensversicherung": "derived",
                       "pflegerentenversicherung": "derived",
                       "risikolebensversicherung": "derived"},
        "issue_age": {**dict.fromkeys(MODELS, "derived"), "sofortrente": "override"},
        "sex": {"berufsunfaehigkeit": "derived",
                "fondsgebundene_rentenversicherung": "derived",
                "indexpolice": "derived",
                "kapitallebensversicherung": "derived",
                "klassische_rentenversicherung": "derived",
                "pflegerentenversicherung": "derived",
                "riester_rente": "derived",
                "risikolebensversicherung": "derived",
                "sofortrente": "override"},
        "smoker_codes": {"kapitallebensversicherung": "derived",
                         "risikolebensversicherung": "derived"},
        "smoker": {"kapitallebensversicherung": "derived",
                   "risikolebensversicherung": "derived"},
        "policy_term_m": {"kapitallebensversicherung": "derived",
                          "risikolebensversicherung": "derived"},
        "policy_term": {"kapitallebensversicherung": "derived",
                        "risikolebensversicherung": "derived"},
        # A quantity of the contract from an event month on (docs/core.md, "The agreed events").
        "policy_term_m_changes": dict.fromkeys(MODELS, "derived"),
        "policy_term_m_mth": dict.fromkeys(MODELS, "derived"),
        "prem_term_m": {"fondsgebundene_rentenversicherung": "derived",
                        "indexpolice": "derived",
                        "kapitallebensversicherung": "derived",
                        "klassische_rentenversicherung": "derived",
                        "risikolebensversicherung": "derived"},
        "prem_term": {"kapitallebensversicherung": "derived",
                      "risikolebensversicherung": "derived"},
        "pup_m": {"fondsgebundene_rentenversicherung": "derived",
                  "kapitallebensversicherung": "derived",
                  "klassische_rentenversicherung": "derived",
                  "riester_rente": "derived"},
        "prem_status": {**dict.fromkeys(MODELS, "derived"), "basisrente": "override"},
        "claim_status": {**dict.fromkeys(MODELS, "derived"),
                         "berufsunfaehigkeit": "override",
                         "pflegerentenversicherung": "override"},
        "deferral_m_left": dict.fromkeys(MODELS, "derived"),
        "pause_m_left": dict.fromkeys(MODELS, "derived"),
        "pup_start_mth": {**dict.fromkeys(MODELS, "derived"),
                          "berufsunfaehigkeit": "override",
                          "indexpolice": "override",
                          "kapitallebensversicherung": "override",
                          "klassische_rentenversicherung": "override",
                          "fondsgebundene_rentenversicherung": "override",
                          "pflegerentenversicherung": "override",
                          "riester_rente": "override",
                          "risikolebensversicherung": "override"},
        "prem_status_mth": dict.fromkeys(MODELS, "derived"),
        "is_prem_paying": dict.fromkeys(MODELS, "derived"),
        "is_prem_paid_up": dict.fromkeys(MODELS, "derived"),
        "is_prem_deferred": dict.fromkeys(MODELS, "derived"),
        "is_prem_paused": dict.fromkeys(MODELS, "derived"),
        "is_prem_arrears": dict.fromkeys(MODELS, "derived"),
        "is_prem_waived": dict.fromkeys(MODELS, "derived"),
        "is_prem_dormant": dict.fromkeys(MODELS, "derived"),
        "is_prem_free": dict.fromkeys(MODELS, "derived"),
        "prem_free_start_mth": dict.fromkeys(MODELS, "derived"),
        "prem_flows": {**dict.fromkeys(MODELS, "derived"),
                       "berufsunfaehigkeit": "override",
                       "fondsgebundene_rentenversicherung": "override",
                       "pflegerentenversicherung": "override",
                       "riester_rente": "override"},
        "prem_flow_share_y": dict.fromkeys(MODELS, "derived"),
        "payout_start_mth": {**dict.fromkeys(MODELS, "derived"),
                             "kapitallebensversicherung": "override",
                             "klassische_rentenversicherung": "override",
                             "sofortrente": "override"},
        "claim_status_mth": dict.fromkeys(MODELS, "derived"),
        # The Ablaufmanagement as a phase (docs/core.md, "The pots of an account, the
        # Garantiestand and the Ablaufmanagement").
        "glide_start_mth": {**dict.fromkeys(MODELS, "derived"),
                            "fondsgebundene_rentenversicherung": "override"},
        "is_glide_mth": dict.fromkeys(MODELS, "derived"),
        # The pots of an account and the Garantiestand (docs/core.md, "The pots of an
        # account, the Garantiestand and the Ablaufmanagement").
        # The funds of an account (docs/core.md, "The assets of an account: funds and
        # indices").
        "fund_id": dict.fromkeys(MODELS, "derived"),
        "fund_alloc_id": dict.fromkeys(MODELS, "derived"),
        "fund_alloc_shares": dict.fromkeys(MODELS, "derived"),
        "conv_alloc_share": dict.fromkeys(MODELS, "derived"),
        "conv_alloc_accounts": {**dict.fromkeys(MODELS, "derived"),
                                "fondsgebundene_rentenversicherung": "override"},
        "pot_alloc_base_pp": {**dict.fromkeys(MODELS, "derived"),
                              "fondsgebundene_rentenversicherung": "override"},
        "conv_alloc_pp": dict.fromkeys(MODELS, "derived"),
        "conv_alloc_out_pp": dict.fromkeys(MODELS, "derived"),
        "pot_shift_columns": dict.fromkeys(MODELS, "derived"),
        "glide_shift_columns": dict.fromkeys(MODELS, "derived"),
        "pot_move_columns": dict.fromkeys(MODELS, "derived"),
        "guar_value_init_pp": dict.fromkeys(MODELS, "derived"),
        "guar_add_pp": {**dict.fromkeys(MODELS, "derived"),
                        "fondsgebundene_rentenversicherung": "override"},
        "guar_growth": {**dict.fromkeys(MODELS, "derived"),
                        "fondsgebundene_rentenversicherung": "override"},
        "guar_first_period": {**dict.fromkeys(MODELS, "derived"),
                              "fondsgebundene_rentenversicherung": "override"},
        "guar_value_pp": dict.fromkeys(MODELS, "derived"),
        # The first projected month of a period of the accounts, the valuation month in the
        # year begun (docs/core.md, "The Indexjahr and the year begun of the Indexpolice").
        "period_open_mth": dict.fromkeys(MODELS, "derived"),
        # The guaranteed capital as an amount at the valuation date and the read cells of the
        # guarantee (docs/core.md, "The guaranteed capital at the valuation date").
        "guar_capital_pp": dict.fromkeys(MODELS, "derived"),
        "guarantee_base": dict.fromkeys(MODELS, "derived"),
        "guarantee_scope": dict.fromkeys(MODELS, "derived"),
        "lockin_rule": dict.fromkeys(MODELS, "derived"),
        # The payout phase: Rentenbeginn as a date, the call phase up to it, the state in
        # payment at the valuation date and the questions of a month (docs/core.md, "The
        # payout phase").
        "call_from_m": dict.fromkeys(MODELS, "derived"),
        "ret_month": dict.fromkeys(MODELS, "derived"),
        "ret_shift_m": dict.fromkeys(MODELS, "derived"),
        "ret_age_earliest": dict.fromkeys(MODELS, "derived"),
        "ret_age_latest": dict.fromkeys(MODELS, "derived"),
        # The klassische RV on the payout of the core: the extension of the deferment and the
        # hook of a call (docs/core.md, "The klassische RV on the payout of the core").
        "extend_m": dict.fromkeys(MODELS, "derived"),
        "extend_term_m": dict.fromkeys(MODELS, "derived"),
        # The read cells of the common event columns (docs/core.md, "The agreed events"); KLV's
        # and FRV's read cells of their own of the same names override them.
        "change_m": {**dict.fromkeys(MODELS, "derived"),
                     "kapitallebensversicherung": "override"},
        "prem_freq_next": dict.fromkeys(MODELS, "derived"),
        "prem_adj_m": {**dict.fromkeys(MODELS, "derived"),
                       "kapitallebensversicherung": "override"},
        "prem_adj_factor_agreed": dict.fromkeys(MODELS, "derived"),
        "nv_m": dict.fromkeys(MODELS, "derived"),
        "nv_sum": dict.fromkeys(MODELS, "derived"),
        "reinstate_m": {**dict.fromkeys(MODELS, "derived"),
                        "kapitallebensversicherung": "override"},
        "topup_amount": {**dict.fromkeys(MODELS, "derived"),
                         "fondsgebundene_rentenversicherung": "override",
                         "kapitallebensversicherung": "override"},
        "wd_amount": {**dict.fromkeys(MODELS, "derived"),
                      "fondsgebundene_rentenversicherung": "override",
                      "kapitallebensversicherung": "override"},
        "transfer_in_m": dict.fromkeys(MODELS, "derived"),
        "transfer_in_amount": dict.fromkeys(MODELS, "derived"),
        "transfer_out_m": dict.fromkeys(MODELS, "derived"),
        "transfer_allowed": dict.fromkeys(MODELS, "derived"),
        "dyn_end_m": {**dict.fromkeys(MODELS, "derived"),
                      "kapitallebensversicherung": "override"},
        "increment_basis": {**dict.fromkeys(MODELS, "derived"),
                            "kapitallebensversicherung": "override"},
        "deferment_extension_m": dict.fromkeys(MODELS, "derived"),
        "payout_call_mth": dict.fromkeys(MODELS, "derived"),
        "has_ret_start": dict.fromkeys(MODELS, "derived"),
        "ret_start_mth": dict.fromkeys(MODELS, "derived"),
        "annuity_sur_pp_init": dict.fromkeys(MODELS, "derived"),
        "annuity_duration_m_init": dict.fromkeys(MODELS, "derived"),
        "guarantee_m_left_init": dict.fromkeys(MODELS, "derived"),
        "annuity_paid_cum_pp_init": dict.fromkeys(MODELS, "derived"),
        "capital_conv_pp_init": dict.fromkeys(MODELS, "derived"),
        "annuity_term_m": dict.fromkeys(MODELS, "derived"),
        "annuity_freq": {**dict.fromkeys(MODELS, "derived"), "sofortrente": "override"},
        "annuity_timing": {**dict.fromkeys(MODELS, "derived"), "sofortrente": "override"},
        "annuity_cycle": dict.fromkeys(MODELS, "derived"),
        "is_payout_init": dict.fromkeys(MODELS, "derived"),
        "annuity_start_mth_init": dict.fromkeys(MODELS, "derived"),
        "guarantee_m_left": dict.fromkeys(MODELS, "derived"),
        "has_annuity_start": dict.fromkeys(MODELS, "derived"),
        "annuity_start_mth": dict.fromkeys(MODELS, "derived"),
        "guarantee_end_mth": dict.fromkeys(MODELS, "derived"),
        "annuity_end_mth": dict.fromkeys(MODELS, "derived"),
        "annuity_months": dict.fromkeys(MODELS, "derived"),
        "is_guarantee_running": dict.fromkeys(MODELS, "derived"),
        "is_in_payout": dict.fromkeys(MODELS, "derived"),
        "in_deferment": dict.fromkeys(MODELS, "derived"),
        "is_annuity_pay_month": dict.fromkeys(MODELS, "derived"),
        "annuitised_share": {**dict.fromkeys(MODELS, "derived"),
                             "fondsgebundene_rentenversicherung": "override",
                             "riester_rente": "override"},
        "payout_guar_pp": dict.fromkeys(MODELS, "derived"),
        "payout_guar_pp_changes": dict.fromkeys(MODELS, "derived"),
        "payout_sur_pp": dict.fromkeys(MODELS, "derived"),
        "payout_sur_pp_changes": dict.fromkeys(MODELS, "derived"),
        "payout_guar_pp_mth": dict.fromkeys(MODELS, "derived"),
        "payout_sur_pp_mth": {**dict.fromkeys(MODELS, "derived"),
                              "fondsgebundene_rentenversicherung": "override",
                              "riester_rente": "override", "indexpolice": "override"},
        "annuity_esc_steps": dict.fromkeys(MODELS, "derived"),
        "annuity_esc_factor": dict.fromkeys(MODELS, "derived"),
        "payout_guar_inst_pp": dict.fromkeys(MODELS, "derived"),
        "payout_sur_inst_pp": dict.fromkeys(MODELS, "derived"),
        "pols_payout": dict.fromkeys(MODELS, "derived"),
        "pols_guar_runoff": dict.fromkeys(MODELS, "derived"),
        "annuity_death_form": {**dict.fromkeys(MODELS, "derived"),
                               "sofortrente": "override"},
        "annuity_death_form_built": dict.fromkeys(MODELS, "derived"),
        "guarantee_runs_on_death": dict.fromkeys(MODELS, "derived"),
        "guarantee_runs_on": dict.fromkeys(MODELS, "derived"),
        "pols_payout_death": dict.fromkeys(MODELS, "derived"),
        "pols_payout_died": dict.fromkeys(MODELS, "derived"),
        "payout_capital_pp": dict.fromkeys(MODELS, "derived"),
        "payout_prem_cum_pp": dict.fromkeys(MODELS, "derived"),
        "payout_annuity_cum_pp": dict.fromkeys(MODELS, "derived"),
        "annuity_refund_pp": dict.fromkeys(MODELS, "derived"),
        "payout_refund": dict.fromkeys(MODELS, "derived"),
        "has_survivor": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_access2": dict.fromkeys(MODELS, "derived"),
        "survivor_mort_rate_mth2": dict.fromkeys(MODELS, "derived"),
        "survivor_be_factor": dict.fromkeys(MODELS, "derived"),
        "prob_alive2_annuity": dict.fromkeys(MODELS, "derived"),
        "is_survivor_pay_month": dict.fromkeys(MODELS, "derived"),
        "survivor_guar_inst_pp": dict.fromkeys(MODELS, "derived"),
        "survivor_sur_inst_pp": dict.fromkeys(MODELS, "derived"),
        "pols_survivor": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_access_basis2": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_rate_of2": dict.fromkeys(MODELS, "derived"),
        "annuity_mort_rate_mth_of2": dict.fromkeys(MODELS, "derived"),
        "prob_alive2_basis": dict.fromkeys(MODELS, "derived"),
        "res_guar_pp_mth": dict.fromkeys(MODELS, "derived"),
        "res_guar_inst_pp": dict.fromkeys(MODELS, "derived"),
        "res_survivor_inst_pp": dict.fromkeys(MODELS, "derived"),
        "res_payout_payment_pp": dict.fromkeys(MODELS, "derived"),
        "res_payout_survival_pp": dict.fromkeys(MODELS, "derived"),
        "res_annuitant_mort_mth": dict.fromkeys(MODELS, "derived"),
        "res_guarantee_rest_values": dict.fromkeys(MODELS, "derived"),
        "res_guarantee_rest_pp": {**dict.fromkeys(MODELS, "derived"),
                                  "basisrente": "override"},
        "res_survivor_values": dict.fromkeys(MODELS, "derived"),
        "res_survivor_pp": dict.fromkeys(MODELS, "derived"),
        "res_payout_death_pp": dict.fromkeys(MODELS, "derived"),
        "deferment_period_m": {"klassische_rentenversicherung": "derived",
                               "sofortrente": "derived"},
        "dyn_rate": {"berufsunfaehigkeit": "derived",
                     "fondsgebundene_rentenversicherung": "derived"},
        "fund_units_init": {"fondsgebundene_rentenversicherung": "derived"},
        "guarantee_period_m": {"basisrente": "derived",
                               "klassische_rentenversicherung": "derived",
                               "riester_rente": "derived",
                               "sofortrente": "derived"},
        "lockin_pp_init": {"indexpolice": "derived"},
        "prem_cum_pp_init": {"fondsgebundene_rentenversicherung": "derived",
                             "indexpolice": "derived"},
        "av_pp_init": {"indexpolice": "derived",
                       "riester_rente": "derived"},
        "av_sur_pp_init": {"kapitallebensversicherung": "derived",
                           "riester_rente": "derived"},
        # The surplus in streams (docs/core.md, "The surplus streams").
        "surplus_use": {**dict.fromkeys(MODELS, "derived"),
                        "kapitallebensversicherung": "override",
                        "klassische_rentenversicherung": "override",
                        "risikolebensversicherung": "override"},
        "surplus_group": dict.fromkeys(MODELS, "derived"),
        "surplus_use_payout": {**dict.fromkeys(MODELS, "derived"),
                               "sofortrente": "override"},
        "surplus_int_base_pp": {**dict.fromkeys(MODELS, "derived"),
                                "berufsunfaehigkeit": "override",
                                "pflegerentenversicherung": "override",
                                "basisrente": "override",
                                "kapitallebensversicherung": "override",
                                "klassische_rentenversicherung": "override",
                                "riester_rente": "override"},
        "surplus_int_rate": {**dict.fromkeys(MODELS, "derived"),
                             "basisrente": "override",
                             "kapitallebensversicherung": "override",
                             "klassische_rentenversicherung": "override",
                             "riester_rente": "override"},
        "surplus_int_pp": dict.fromkeys(MODELS, "derived"),
        "surplus_risk_base_pp": {**dict.fromkeys(MODELS, "derived"),
                                 "berufsunfaehigkeit": "override",
                                 "pflegerentenversicherung": "override",
                                 "fondsgebundene_rentenversicherung": "override",
                                 "risikolebensversicherung": "override"},
        "surplus_risk_rate": dict.fromkeys(MODELS, "derived"),
        "surplus_risk_pp": dict.fromkeys(MODELS, "derived"),
        "surplus_cost_base_pp": {**dict.fromkeys(MODELS, "derived"),
                                 "berufsunfaehigkeit": "override",
                                 "pflegerentenversicherung": "override",
                                 "fondsgebundene_rentenversicherung": "override",
                                 "risikolebensversicherung": "override"},
        "surplus_cost_rate": dict.fromkeys(MODELS, "derived"),
        "surplus_cost_pp": dict.fromkeys(MODELS, "derived"),
        "surplus_total_pp": dict.fromkeys(MODELS, "derived"),
        # The second life (docs/core.md, "The second life").
        "lives": {**dict.fromkeys(MODELS, "derived"), "risikolebensversicherung": "override"},
        "joint_form": dict.fromkeys(MODELS, "derived"),
        "issue_age2": dict.fromkeys(MODELS, "derived"),
        "birth_year2": dict.fromkeys(MODELS, "derived"),
        "sex2": dict.fromkeys(MODELS, "derived"),
        "smoker_key2": dict.fromkeys(MODELS, "derived"),
        "life2_alive_init": dict.fromkeys(MODELS, "derived"),
        "age2": dict.fromkeys(MODELS, "derived"),
        "mort_table_access2": {**dict.fromkeys(MODELS, "derived"),
                               "risikolebensversicherung": "override"},
        "mort_rate_table_of2": dict.fromkeys(MODELS, "derived"),
        "mort_rate_table2": dict.fromkeys(MODELS, "derived"),
        "mort_rate_at_age2": dict.fromkeys(MODELS, "derived"),
        "mort_rate_base2": dict.fromkeys(MODELS, "derived"),
        "mort_be_trend2": dict.fromkeys(MODELS, "derived"),
        "mort_rate2": {**dict.fromkeys(MODELS, "derived"), "risikolebensversicherung": "override",
                       "sofortrente": "override"},
        "mort_rate_mth2": {**dict.fromkeys(MODELS, "derived"), "sofortrente": "override"},
        "prob_alive1": dict.fromkeys(MODELS, "derived"),
        "prob_alive2": dict.fromkeys(MODELS, "derived"),
        "prob_both_alive": dict.fromkeys(MODELS, "derived"),
        "prob_only1_alive": dict.fromkeys(MODELS, "derived"),
        "prob_only2_alive": dict.fromkeys(MODELS, "derived"),
        "prob_any_alive": dict.fromkeys(MODELS, "derived"),
        "prob_first_death": dict.fromkeys(MODELS, "derived"),
        "prob_second_death": dict.fromkeys(MODELS, "derived"),
        "risk_rider_sum": dict.fromkeys(MODELS, "derived"),
        "accident_rider_sum": dict.fromkeys(MODELS, "derived"),
        "di_waiver": dict.fromkeys(MODELS, "derived"),
        "di_rider_annuity": dict.fromkeys(MODELS, "derived"),
        "care_rider_annuity": dict.fromkeys(MODELS, "derived"),
        "survivor_rider_annuity": dict.fromkeys(MODELS, "derived"),
        "riders": dict.fromkeys(MODELS, "derived"),
        "rider_agreed": dict.fromkeys(MODELS, "derived"),
        "rider_agreed_other": dict.fromkeys(MODELS, "derived"),
        "rider_prem_states": {**dict.fromkeys(MODELS, "derived"),
                              "fondsgebundene_rentenversicherung": "override"},
        "rider_end_mth": dict.fromkeys(MODELS, "derived"),
        "rider_in_force": dict.fromkeys(MODELS, "derived"),
        "rider_prem_inst_pp": dict.fromkeys(MODELS, "derived"),
        "rider_benefit_pp": {**dict.fromkeys(MODELS, "derived"),
                             "fondsgebundene_rentenversicherung": "override"},
        "rider_premiums": dict.fromkeys(MODELS, "derived"),
        "rider_claims": dict.fromkeys(MODELS, "derived"),
        "account_move_columns": dict.fromkeys(MODELS, "derived"),
        "subsidy_move_columns": {**dict.fromkeys(MODELS, "derived"),
                                 "riester_rente": "override"},
        "accounts": {**dict.fromkeys(MODELS, "derived"),
                     "basisrente": "override",
                     "fondsgebundene_rentenversicherung": "override",
                     "indexpolice": "override",
                     "klassische_rentenversicherung": "override",
                     "riester_rente": "override"},
        "accounts_open": {**dict.fromkeys(MODELS, "derived"),
                          "basisrente": "override",
                          "klassische_rentenversicherung": "override",
                          "riester_rente": "override"},
        "account_move_pp": dict.fromkeys(MODELS, "derived"),
        "account_move_guar_pp": dict.fromkeys(MODELS, "derived"),
        "account_move_origin_mth": {**dict.fromkeys(MODELS, "derived"),
                                    "basisrente": "override",
                                    "riester_rente": "override"},
        "account_move_month": {**dict.fromkeys(MODELS, "derived"),
                               "fondsgebundene_rentenversicherung": "override"},
        "account_move_period": {**dict.fromkeys(MODELS, "derived"),
                                "fondsgebundene_rentenversicherung": "override"},
        "account_move_pols": {**dict.fromkeys(MODELS, "derived"),
                              "basisrente": "override",
                              "indexpolice": "override",
                              "klassische_rentenversicherung": "override",
                              "riester_rente": "override"},
        "account_move_cf": dict.fromkeys(MODELS, "derived"),
        "exit_other_columns": {**dict.fromkeys(MODELS, "derived"),
                               "risikolebensversicherung": "override"},
        "exit_other_rate_mth": dict.fromkeys(MODELS, "derived"),
        "pols_exit_other": dict.fromkeys(MODELS, "derived"),
        "exit_other_payment": dict.fromkeys(MODELS, "derived"),
        "payment_columns": dict.fromkeys(MODELS, "derived"),
        "payment_income_columns": dict.fromkeys(MODELS, "derived"),
        "payment_cf": dict.fromkeys(MODELS, "derived"),
        "column_payment": dict.fromkeys(MODELS, "derived"),
        "rf_guar_pp": {"basisrente": "override",
                       "klassische_rentenversicherung": "override",
                       "riester_rente": "derived"},
        "topup_m": {"fondsgebundene_rentenversicherung": "derived"},
        "survivor_share": {"sofortrente": "derived"},
        "annuity_pp_init": {"sofortrente": "derived"},
        "annuity_esc_rate": {"berufsunfaehigkeit": "derived",
                             "pflegerentenversicherung": "derived"},
        "claim_duration_m_init": {"berufsunfaehigkeit": "derived"},
        "karenz_m_left_init": dict.fromkeys(MODELS, "derived"),
        "claim_pending_m_init": dict.fromkeys(MODELS, "derived"),
        "claim_decision_m": {**dict.fromkeys(MODELS, "derived"),
                             "berufsunfaehigkeit": "override"},
        "claim_accept_share": {**dict.fromkeys(MODELS, "derived"),
                               "berufsunfaehigkeit": "override"},
        "waiver_from_claim": dict.fromkeys(MODELS, "derived"),
        "benefit_share": dict.fromkeys(MODELS, "derived"),
        "inc_contract_factor": dict.fromkeys(MODELS, "derived"),
        "inc_contract_factor_first": dict.fromkeys(MODELS, "derived"),
        "recov_contract_factor": dict.fromkeys(MODELS, "derived"),
        "recov_contract_factor_first": dict.fromkeys(MODELS, "derived"),
        "prem_pattern": dict.fromkeys(MODELS, "derived"),
        "inception_lump_pp": dict.fromkeys(MODELS, "derived"),
        "benefit_end_lump_pp": dict.fromkeys(MODELS, "derived"),
        "reactivation_lump_pp": dict.fromkeys(MODELS, "derived"),
        "occupation_class": {"berufsunfaehigkeit": "derived"},
        "benefit_scale_id": {"pflegerentenversicherung": "derived"},
        "prem_term_y": {"fondsgebundene_rentenversicherung": "derived",
                        "indexpolice": "derived",
                        "klassische_rentenversicherung": "derived"},
        "in_prem_term": dict.fromkeys(MODELS, "derived"),
        "wd_m": {"fondsgebundene_rentenversicherung": "derived"},
        "issue_year": {"basisrente": "derived",
                       "kapitallebensversicherung": "derived",
                       "klassische_rentenversicherung": "derived",
                       "riester_rente": "derived",
                       "sofortrente": "derived"},
        "issue_month": dict.fromkeys(MODELS, "derived"),
        "calendar_month": dict.fromkeys(MODELS, "derived"),
        "main_due_month": dict.fromkeys(MODELS, "derived"),
        "is_main_due": dict.fromkeys(MODELS, "derived"),
        "main_due_offset_m": dict.fromkeys(MODELS, "derived"),
        "is_instalment_due": dict.fromkeys(MODELS, "derived"),
        "duration_m_init": dict.fromkeys(MODELS, "derived"),
        "is_new_business": dict.fromkeys(MODELS, "derived"),
        "contract_date_offset_m": dict.fromkeys(MODELS, "derived"),
        "contract_duration_mth": dict.fromkeys(MODELS, "derived"),
        # The agreed events on the month grid (docs/core.md, "The agreed events").
        "event_is_set": dict.fromkeys(MODELS, "derived"),
        "event_t": dict.fromkeys(MODELS, "derived"),
        "event_is_past": dict.fromkeys(MODELS, "derived"),
        "event_acts": dict.fromkeys(MODELS, "derived"),
        "event_in_effect": dict.fromkeys(MODELS, "derived"),
        "event_falls": dict.fromkeys(MODELS, "derived"),
        "event_value": dict.fromkeys(MODELS, "derived"),
        "duration_init": {"basisrente": "derived",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "klassische_rentenversicherung": "derived",
                          "riester_rente": "derived",
                          "risikolebensversicherung": "derived"},
        "clock_offset_mth": {"basisrente": "override",
                             "berufsunfaehigkeit": "override",
                             "indexpolice": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "derived",
                             "pflegerentenversicherung": "derived",
                             "riester_rente": "override",
                             "risikolebensversicherung": "derived",
                             "sofortrente": "derived"},
        "k_start": {"basisrente": "derived",
                    "indexpolice": "derived",
                    "kapitallebensversicherung": "derived",
                    "klassische_rentenversicherung": "derived",
                    "riester_rente": "derived"},
        "t_start": {"fondsgebundene_rentenversicherung": "derived",
                    "indexpolice": "derived",
                    "kapitallebensversicherung": "derived",
                    "klassische_rentenversicherung": "derived",
                    "pflegerentenversicherung": "derived",
                    "risikolebensversicherung": "derived",
                    "sofortrente": "derived"},
        "proj_year": {"basisrente": "derived",
                      "riester_rente": "derived"},
        "duration_mth": {"basisrente": "derived",
                         "berufsunfaehigkeit": "derived",
                         "indexpolice": "derived",
                         "kapitallebensversicherung": "derived",
                         "klassische_rentenversicherung": "derived",
                         "pflegerentenversicherung": "derived",
                         "riester_rente": "derived",
                         "risikolebensversicherung": "derived",
                         "sofortrente": "derived"},
        "duration": {"basisrente": "derived",
                     "berufsunfaehigkeit": "override",
                     "indexpolice": "derived",
                     "kapitallebensversicherung": "derived",
                     "klassische_rentenversicherung": "derived",
                     "riester_rente": "derived",
                     "risikolebensversicherung": "derived",
                     "sofortrente": "derived"},
        "duration_y": {"basisrente": "derived",
                       "riester_rente": "derived"},
        "policy_year": {"basisrente": "derived",
                        "berufsunfaehigkeit": "derived",
                        "fondsgebundene_rentenversicherung": "derived",
                        "indexpolice": "derived",
                        "kapitallebensversicherung": "derived",
                        "klassische_rentenversicherung": "derived",
                        "pflegerentenversicherung": "derived",
                        "riester_rente": "derived",
                        "risikolebensversicherung": "derived",
                        "sofortrente": "derived"},
        "policy_year_y": {"basisrente": "derived",
                          "kapitallebensversicherung": "derived",
                          "riester_rente": "derived"},
        "age_y": {"basisrente": "derived",
                  "indexpolice": "derived",
                  "kapitallebensversicherung": "derived",
                  "klassische_rentenversicherung": "derived",
                  "riester_rente": "derived"},
        "age": {"basisrente": "derived",
                "berufsunfaehigkeit": "derived",
                "fondsgebundene_rentenversicherung": "derived",
                "indexpolice": "derived",
                "kapitallebensversicherung": "derived",
                "klassische_rentenversicherung": "derived",
                "pflegerentenversicherung": "derived",
                "riester_rente": "derived",
                "risikolebensversicherung": "derived",
                "sofortrente": "override"},
        "omega_age": {"basisrente": "derived",
                      "klassische_rentenversicherung": "derived",
                      "pflegerentenversicherung": "derived",
                      "riester_rente": "override",
                      "sofortrente": "derived"},
        "ret_age": {"basisrente": "derived",
                    "fondsgebundene_rentenversicherung": "derived",
                    "indexpolice": "derived",
                    "riester_rente": "derived"},
        "k_conv": {"basisrente": "derived",
                   "riester_rente": "derived"},
        "t_conv": {"basisrente": "derived",
                   "riester_rente": "derived"},
        "horizon_age": {"basisrente": "override",
                        "berufsunfaehigkeit": "override",
                        "fondsgebundene_rentenversicherung": "override",
                        "indexpolice": "override",
                        "kapitallebensversicherung": "derived",
                        "klassische_rentenversicherung": "override",
                        "pflegerentenversicherung": "override",
                        "riester_rente": "override",
                        "risikolebensversicherung": "derived"},
        "horizon_rest_mth": {"basisrente": "override",
                             "berufsunfaehigkeit": "override",
                             "fondsgebundene_rentenversicherung": "override",
                             "indexpolice": "override",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "override",
                             "pflegerentenversicherung": "override",
                             "riester_rente": "override",
                             "risikolebensversicherung": "derived"},
        "proj_len_y": {"basisrente": "derived",
                       "indexpolice": "derived",
                       "kapitallebensversicherung": "derived",
                       "klassische_rentenversicherung": "derived",
                       "riester_rente": "derived",
                       "risikolebensversicherung": "derived"},
        "proj_len": {"basisrente": "derived",
                     "berufsunfaehigkeit": "derived",
                     "fondsgebundene_rentenversicherung": "derived",
                     "indexpolice": "derived",
                     "kapitallebensversicherung": "derived",
                     "klassische_rentenversicherung": "derived",
                     "pflegerentenversicherung": "derived",
                     "riester_rente": "derived",
                     "risikolebensversicherung": "derived",
                     "sofortrente": "override"},
        "calendar_year_y": {"basisrente": "derived",
                            "klassische_rentenversicherung": "derived",
                            "riester_rente": "derived"},
        "calendar_year": {"basisrente": "derived",
                          "klassische_rentenversicherung": "derived",
                          "riester_rente": "derived",
                          "sofortrente": "derived"},
        "rechnungszins": {"basisrente": "derived",
                          "berufsunfaehigkeit": "derived",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "klassische_rentenversicherung": "derived",
                          "pflegerentenversicherung": "derived",
                          "riester_rente": "derived",
                          "risikolebensversicherung": "derived",
                          "sofortrente": "derived"},
        "hoechstrechnungszins": {"kapitallebensversicherung": "override",
                                 "sofortrente": "derived"},
        "prem_gross_level_pp": {"berufsunfaehigkeit": "override",
                                "fondsgebundene_rentenversicherung": "override",
                                "indexpolice": "derived",
                                "kapitallebensversicherung": "override",
                                "pflegerentenversicherung": "override",
                                "risikolebensversicherung": "override",
                                "sofortrente": "derived"},
        # A quantity of the contract from an event month on (docs/core.md, "The agreed events").
        "prem_gross_level_pp_changes": dict.fromkeys(MODELS, "derived"),
        "prem_gross_level_pp_mth": dict.fromkeys(MODELS, "derived"),
        "beitragssumme_prem": {"fondsgebundene_rentenversicherung": "override",
                               "indexpolice": "derived",
                               "kapitallebensversicherung": "derived",
                               "pflegerentenversicherung": "override"},
        "beitragssumme_years": {"fondsgebundene_rentenversicherung": "override",
                                "indexpolice": "override",
                                "kapitallebensversicherung": "derived",
                                "pflegerentenversicherung": "override"},
        "beitragssumme": {"basisrente": "override",
                          "fondsgebundene_rentenversicherung": "derived",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "klassische_rentenversicherung": "override",
                          "pflegerentenversicherung": "derived",
                          "riester_rente": "override"},
        "zillmer_on": {"basisrente": "derived",
                       "fondsgebundene_rentenversicherung": "derived",
                       "kapitallebensversicherung": "override",
                       "klassische_rentenversicherung": "derived",
                       "pflegerentenversicherung": "derived",
                       "riester_rente": "derived"},
        "zillmer_amount": {"basisrente": "derived",
                           "fondsgebundene_rentenversicherung": "derived",
                           "kapitallebensversicherung": "derived",
                           "klassische_rentenversicherung": "derived",
                           "pflegerentenversicherung": "derived",
                           "riester_rente": "derived"},
        "disc_factor_mth": {"berufsunfaehigkeit": "derived",
                            "pflegerentenversicherung": "derived"},
        "disc_factor": {"kapitallebensversicherung": "derived",
                        "risikolebensversicherung": "derived"},
        "unisex_mix_male": {"berufsunfaehigkeit": "derived",
                            "kapitallebensversicherung": "derived",
                            "klassische_rentenversicherung": "derived",
                            "pflegerentenversicherung": "derived",
                            "riester_rente": "derived",
                            "risikolebensversicherung": "derived",
                            "sofortrente": "derived"},
        "unisex_blend": {"berufsunfaehigkeit": "derived",
                         "kapitallebensversicherung": "derived",
                         "klassische_rentenversicherung": "derived",
                         "pflegerentenversicherung": "derived",
                         "riester_rente": "derived",
                         "risikolebensversicherung": "derived"},
        "mort_load_tariff": {"fondsgebundene_rentenversicherung": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "derived",
                             "risikolebensversicherung": "override"},
        "mort_rate_tariff_base": {"fondsgebundene_rentenversicherung": "derived",
                                  "kapitallebensversicherung": "derived",
                                  "klassische_rentenversicherung": "derived",
                                  "risikolebensversicherung": "override"},
        "mort_rate_tariff": {"fondsgebundene_rentenversicherung": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "derived",
                             "pflegerentenversicherung": "override",
                             "risikolebensversicherung": "derived",
                             "sofortrente": "override"},
        "pols_tariff": {"kapitallebensversicherung": "derived",
                        "risikolebensversicherung": "derived"},
        "tariff_annuity": {"kapitallebensversicherung": "derived",
                           "pflegerentenversicherung": "override",
                           "risikolebensversicherung": "derived"},
        "tariff_death_sum": {"kapitallebensversicherung": "override",
                             "risikolebensversicherung": "derived"},
        "tariff_death_load": {"kapitallebensversicherung": "override",
                              "risikolebensversicherung": "derived"},
        "tariff_schedule": {"kapitallebensversicherung": "derived",
                            "risikolebensversicherung": "override"},
        "tariff_maturity_sum": {"kapitallebensversicherung": "override",
                                "risikolebensversicherung": "derived"},
        "tariff_death_pv": {"kapitallebensversicherung": "derived",
                            "risikolebensversicherung": "derived"},
        "tariff_maturity_pv": {"kapitallebensversicherung": "derived",
                               "risikolebensversicherung": "derived"},
        "tariff_benefit_pv": {"kapitallebensversicherung": "derived",
                              "pflegerentenversicherung": "override",
                              "risikolebensversicherung": "derived"},
        "tariff_term_annuity": {"kapitallebensversicherung": "derived",
                                "risikolebensversicherung": "derived"},
        "prem_net_level_pp": {"kapitallebensversicherung": "derived",
                              "pflegerentenversicherung": "derived",
                              "risikolebensversicherung": "derived"},
        "is_anniv": {"basisrente": "derived",
                     "indexpolice": "derived",
                     "kapitallebensversicherung": "derived",
                     "klassische_rentenversicherung": "derived",
                     "riester_rente": "derived"},
        # The derivation hooks of the table factory (docs/core.md, "The table factory"): a
        # product that defines the name reads its own mortality file until its switch.
        "birth_year": {"basisrente": "derived",
                       "klassische_rentenversicherung": "derived",
                       "riester_rente": "derived",
                       "sofortrente": "override"},
        "mort_table_name": {},
        "mort_rate_table": {},
        "mort_rate_table_of": {},
        "mort_table_access": {},
        "mort_rate_table_basis": {},
        "mort_rate_at_age": {"basisrente": "derived",
                             "berufsunfaehigkeit": "derived",
                             "indexpolice": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "derived",
                             "pflegerentenversicherung": "derived",
                             "riester_rente": "derived",
                             "risikolebensversicherung": "override",
                             "sofortrente": "derived"},
        "mort_tariff_unisex": {"berufsunfaehigkeit": "derived",
                               "fondsgebundene_rentenversicherung": "derived",
                               "kapitallebensversicherung": "derived",
                               "klassische_rentenversicherung": "derived",
                               "pflegerentenversicherung": "derived",
                               "risikolebensversicherung": "derived",
                               "sofortrente": "derived"},
        "mort_rate_tariff_at_age": {"berufsunfaehigkeit": "derived",
                                    "fondsgebundene_rentenversicherung": "derived",
                                    "kapitallebensversicherung": "derived",
                                    "klassische_rentenversicherung": "derived"},
        "mort_be_trend": {"basisrente": "derived",
                          "berufsunfaehigkeit": "derived",
                          "fondsgebundene_rentenversicherung": "derived",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "klassische_rentenversicherung": "derived",
                          "pflegerentenversicherung": "derived",
                          "sofortrente": "override"},
        "mort_be_factor": {"basisrente": "override",
                           "berufsunfaehigkeit": "override",
                           "fondsgebundene_rentenversicherung": "override",
                           "indexpolice": "override",
                           "kapitallebensversicherung": "override",
                           "klassische_rentenversicherung": "override",
                           "riester_rente": "override",
                           "risikolebensversicherung": "override",
                           "sofortrente": "override"},
        "mort_rate_base": {"basisrente": "derived",
                           "berufsunfaehigkeit": "derived",
                           "fondsgebundene_rentenversicherung": "derived",
                           "indexpolice": "derived",
                           "kapitallebensversicherung": "derived",
                           "klassische_rentenversicherung": "derived",
                           "pflegerentenversicherung": "derived",
                           "riester_rente": "derived",
                           "risikolebensversicherung": "override"},
        "mort_rate": {"basisrente": "derived",
                      "berufsunfaehigkeit": "derived",
                      "fondsgebundene_rentenversicherung": "derived",
                      "indexpolice": "derived",
                      "kapitallebensversicherung": "derived",
                      "klassische_rentenversicherung": "derived",
                      "pflegerentenversicherung": "derived",
                      "riester_rente": "override",
                      "risikolebensversicherung": "override",
                      "sofortrente": "override"},
        "mort_rate_mth": {"basisrente": "derived",
                          "berufsunfaehigkeit": "derived",
                          "fondsgebundene_rentenversicherung": "override",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "klassische_rentenversicherung": "derived",
                          "pflegerentenversicherung": "override",
                          "riester_rente": "derived",
                          "risikolebensversicherung": "derived",
                          "sofortrente": "override"},
        "lapse_rate_base": {"berufsunfaehigkeit": "derived",
                            "fondsgebundene_rentenversicherung": "derived",
                            "indexpolice": "override",
                            "kapitallebensversicherung": "derived",
                            "klassische_rentenversicherung": "derived",
                            "pflegerentenversicherung": "derived",
                            "riester_rente": "derived",
                            "risikolebensversicherung": "derived"},
        "lapse_factor": {"indexpolice": "override",
                         "pflegerentenversicherung": "override",
                         "riester_rente": "override",
                         "risikolebensversicherung": "override"},
        "lapse_rate": {"berufsunfaehigkeit": "derived",
                       "fondsgebundene_rentenversicherung": "override",
                       "indexpolice": "derived",
                       "kapitallebensversicherung": "override",
                       "klassische_rentenversicherung": "override",
                       "pflegerentenversicherung": "derived",
                       "riester_rente": "derived",
                       "risikolebensversicherung": "derived"},
        "lapse_rate_mth": {"berufsunfaehigkeit": "derived",
                           "fondsgebundene_rentenversicherung": "override",
                           "indexpolice": "derived",
                           "kapitallebensversicherung": "derived",
                           "klassische_rentenversicherung": "derived",
                           "pflegerentenversicherung": "derived",
                           "riester_rente": "derived",
                           "risikolebensversicherung": "derived"},
        "pols_if_init": dict.fromkeys(MODELS, "derived"),
        "pols_death": {"basisrente": "override",
                       "berufsunfaehigkeit": "override",
                       "fondsgebundene_rentenversicherung": "derived",
                       "indexpolice": "derived",
                       "kapitallebensversicherung": "derived",
                       "klassische_rentenversicherung": "derived",
                       "pflegerentenversicherung": "override",
                       "riester_rente": "override",
                       "risikolebensversicherung": "derived"},
        "pols_if_at": {"basisrente": "override",
                       "berufsunfaehigkeit": "derived",
                       "fondsgebundene_rentenversicherung": "override",
                       "indexpolice": "override",
                       "kapitallebensversicherung": "derived",
                       "klassische_rentenversicherung": "override",
                       "pflegerentenversicherung": "derived",
                       "riester_rente": "derived",
                       "risikolebensversicherung": "derived"},
        "pols_lapse": {"basisrente": "override",
                       "berufsunfaehigkeit": "override",
                       "fondsgebundene_rentenversicherung": "derived",
                       "indexpolice": "derived",
                       "kapitallebensversicherung": "derived",
                       "klassische_rentenversicherung": "derived",
                       "pflegerentenversicherung": "override",
                       "riester_rente": "derived",
                       "risikolebensversicherung": "derived"},
        "pols_maturity": {"fondsgebundene_rentenversicherung": "derived",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "risikolebensversicherung": "derived"},
        "pols_if": {"basisrente": "override",
                    "berufsunfaehigkeit": "override",
                    "fondsgebundene_rentenversicherung": "override",
                    "indexpolice": "derived",
                    "kapitallebensversicherung": "override",
                    "klassische_rentenversicherung": "override",
                    "pflegerentenversicherung": "override",
                    "riester_rente": "override",
                    "risikolebensversicherung": "derived",
                    "sofortrente": "override"},
        "prem_inst_pp": dict.fromkeys(MODELS, "override"),
        "pols_prem": {"basisrente": "override",
                      "berufsunfaehigkeit": "override",
                      "fondsgebundene_rentenversicherung": "derived",
                      "indexpolice": "derived",
                      "kapitallebensversicherung": "derived",
                      "klassische_rentenversicherung": "derived",
                      "pflegerentenversicherung": "override",
                      "riester_rente": "derived",
                      "risikolebensversicherung": "derived",
                      "sofortrente": "override"},
        "premiums": {**dict.fromkeys(MODELS, "derived"),
                     "fondsgebundene_rentenversicherung": "override",
                     "pflegerentenversicherung": "override",
                     "riester_rente": "override"},
        "claim_kinds": {"basisrente": "override",
                        "berufsunfaehigkeit": "override",
                        "indexpolice": "derived",
                        "kapitallebensversicherung": "override",
                        "klassische_rentenversicherung": "override",
                        "riester_rente": "override",
                        "risikolebensversicherung": "derived",
                        "sofortrente": "override"},
        "benefit_death_pp": {"indexpolice": "override",
                             "kapitallebensversicherung": "override",
                             "klassische_rentenversicherung": "override",
                             "riester_rente": "override",
                             "risikolebensversicherung": "override"},
        "benefit_lapse_pp": {"berufsunfaehigkeit": "derived",
                             "indexpolice": "override",
                             "kapitallebensversicherung": "override",
                             "klassische_rentenversicherung": "override",
                             "riester_rente": "override",
                             "risikolebensversicherung": "derived"},
        "benefit_maturity_pp": {"indexpolice": "override",
                                "kapitallebensversicherung": "override",
                                "risikolebensversicherung": "derived"},
        "claims_other": {"berufsunfaehigkeit": "override",
                         "klassische_rentenversicherung": "override",
                         "riester_rente": "override",
                         "sofortrente": "override"},
        "claims": {"basisrente": "override",
                   "berufsunfaehigkeit": "derived",
                   "fondsgebundene_rentenversicherung": "override",
                   "indexpolice": "derived",
                   "kapitallebensversicherung": "derived",
                   "klassische_rentenversicherung": "derived",
                   "pflegerentenversicherung": "override",
                   "riester_rente": "derived",
                   "risikolebensversicherung": "derived",
                   "sofortrente": "derived"},
        "expense_infl": {"basisrente": "derived",
                         "fondsgebundene_rentenversicherung": "derived",
                         "indexpolice": "derived",
                         "kapitallebensversicherung": "derived",
                         "klassische_rentenversicherung": "derived",
                         "pflegerentenversicherung": "derived",
                         "riester_rente": "derived",
                         "risikolebensversicherung": "derived",
                         "sofortrente": "derived"},
        "inflation_years": {"basisrente": "override",
                            "fondsgebundene_rentenversicherung": "override",
                            "indexpolice": "derived",
                            "kapitallebensversicherung": "derived",
                            "klassische_rentenversicherung": "derived",
                            "pflegerentenversicherung": "override",
                            "riester_rente": "derived",
                            "risikolebensversicherung": "derived",
                            "sofortrente": "derived"},
        "inflation_factor": {"basisrente": "derived",
                             "fondsgebundene_rentenversicherung": "derived",
                             "indexpolice": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "derived",
                             "pflegerentenversicherung": "derived",
                             "riester_rente": "derived",
                             "risikolebensversicherung": "derived",
                             "sofortrente": "derived"},
        "expenses_acq": {"basisrente": "override",
                         "indexpolice": "derived",
                         "kapitallebensversicherung": "derived",
                         "klassische_rentenversicherung": "override",
                         "riester_rente": "override",
                         "risikolebensversicherung": "override",
                         "sofortrente": "override"},
        "expenses_maint": {"basisrente": "override",
                           "indexpolice": "override",
                           "kapitallebensversicherung": "override",
                           "klassische_rentenversicherung": "override",
                           "riester_rente": "override",
                           "risikolebensversicherung": "override",
                           "sofortrente": "override"},
        "expenses_claim": {"basisrente": "derived",
                           "indexpolice": "derived",
                           "kapitallebensversicherung": "override",
                           "klassische_rentenversicherung": "override",
                           "riester_rente": "override",
                           "risikolebensversicherung": "override",
                           "sofortrente": "override"},
        "expenses": {"basisrente": "derived",
                     "berufsunfaehigkeit": "override",
                     "fondsgebundene_rentenversicherung": "override",
                     "indexpolice": "derived",
                     "kapitallebensversicherung": "derived",
                     "klassische_rentenversicherung": "derived",
                     "pflegerentenversicherung": "override",
                     "riester_rente": "derived",
                     "risikolebensversicherung": "derived",
                     "sofortrente": "derived"},
        "comm_init_rate": {"basisrente": "override",
                           "berufsunfaehigkeit": "derived",
                           "indexpolice": "derived",
                           "kapitallebensversicherung": "override",
                           "klassische_rentenversicherung": "derived",
                           "pflegerentenversicherung": "derived",
                           "riester_rente": "override",
                           "sofortrente": "derived"},
        "comm_init": {"basisrente": "derived",
                      "berufsunfaehigkeit": "derived",
                      "fondsgebundene_rentenversicherung": "override",
                      "indexpolice": "derived",
                      "kapitallebensversicherung": "derived",
                      "klassische_rentenversicherung": "derived",
                      "pflegerentenversicherung": "derived",
                      "riester_rente": "derived",
                      "risikolebensversicherung": "override",
                      "sofortrente": "derived"},
        "comm_renew": {"basisrente": "override",
                       "berufsunfaehigkeit": "derived",
                       "fondsgebundene_rentenversicherung": "override",
                       "indexpolice": "derived",
                       "kapitallebensversicherung": "override",
                       "klassische_rentenversicherung": "derived",
                       "pflegerentenversicherung": "derived",
                       "riester_rente": "override",
                       "risikolebensversicherung": "override",
                       "sofortrente": "derived"},
        "commissions": dict.fromkeys(MODELS, "derived"),
        "income_other": {"basisrente": "derived",
                         "indexpolice": "derived",
                         "kapitallebensversicherung": "derived",
                         "klassische_rentenversicherung": "derived",
                         "riester_rente": "override",
                         "risikolebensversicherung": "derived"},
        "annuity_outgo": {"basisrente": "derived",
                          "indexpolice": "derived",
                          "kapitallebensversicherung": "derived",
                          "klassische_rentenversicherung": "override",
                          "riester_rente": "derived",
                          "risikolebensversicherung": "derived"},
        "net_cf": {"basisrente": "derived",
                   "berufsunfaehigkeit": "override",
                   "fondsgebundene_rentenversicherung": "override",
                   "indexpolice": "derived",
                   "kapitallebensversicherung": "derived",
                   "klassische_rentenversicherung": "derived",
                   "pflegerentenversicherung": "override",
                   "riester_rente": "override",
                   "risikolebensversicherung": "derived",
                   "sofortrente": "override"},
        "liability_cf": {**dict.fromkeys(MODELS, "derived"), "sofortrente": "override"},
        "roll_fwd_tol": dict.fromkeys(MODELS, "derived"),
        "res_prem_pp": {**dict.fromkeys(MODELS, "derived"),
                       "kapitallebensversicherung": "override",
                       "risikolebensversicherung": "override"},
        "res_payment_pp": {**dict.fromkeys(MODELS, "derived"),
                           "fondsgebundene_rentenversicherung": "override",
                           "indexpolice": "override", "sofortrente": "override"},
        "res_death_pp": {**dict.fromkeys(MODELS, "derived"),
                        "fondsgebundene_rentenversicherung": "override",
                        "indexpolice": "override", "sofortrente": "override",
                        "kapitallebensversicherung": "override",
                        "risikolebensversicherung": "override"},
        "res_survival_pp": {**dict.fromkeys(MODELS, "derived"),
                           "fondsgebundene_rentenversicherung": "override",
                           "indexpolice": "override", "sofortrente": "override",
                           "kapitallebensversicherung": "override",
                           "risikolebensversicherung": "override"},
        "res_mort_mth": {**dict.fromkeys(MODELS, "derived"),
                        "fondsgebundene_rentenversicherung": "override",
                        "indexpolice": "override", "sofortrente": "override",
                        "kapitallebensversicherung": "override",
                        "risikolebensversicherung": "override"},
        "res_mort_tariff_mth": dict.fromkeys(MODELS, "derived"),
        "res_lapse_mth": {**dict.fromkeys(MODELS, "derived"),
                         "kapitallebensversicherung": "override",
                         "risikolebensversicherung": "override"},
        "res_surr_pp": {**dict.fromkeys(MODELS, "derived"),
                       "kapitallebensversicherung": "override"},
        "res_capital_mth": dict.fromkeys(MODELS, "derived"),
        "res_capital_pp": dict.fromkeys(MODELS, "derived"),
        "res_flow_terms": dict.fromkeys(MODELS, "derived"),
        "res_has_flows": dict.fromkeys(MODELS, "derived"),
        "res_values": dict.fromkeys(MODELS, "derived"),
        "res_by_account": {**dict.fromkeys(MODELS, "derived"),
                           "basisrente": "override",
                           "indexpolice": "override",
                           "klassische_rentenversicherung": "override",
                           "riester_rente": "override"},
        "res_account_pp": {**dict.fromkeys(MODELS, "derived"),
                           "basisrente": "override",
                           "indexpolice": "override",
                           "klassische_rentenversicherung": "override",
                           "riester_rente": "override"},
        "res_guar_capital_pp": dict.fromkeys(MODELS, "derived"),
        "res_capital_annuity_pp_mth": dict.fromkeys(MODELS, "derived"),
        "res_endowment_values": dict.fromkeys(MODELS, "derived"),
        "res_tariff_pp": {**dict.fromkeys(MODELS, "derived"), "berufsunfaehigkeit": "override",
                          "pflegerentenversicherung": "override"},
        "res_pols": {**dict.fromkeys(MODELS, "derived"), "berufsunfaehigkeit": "override",
                     "pflegerentenversicherung": "override", "sofortrente": "override"},
        "res_tariff": dict.fromkeys(MODELS, "derived"),
        "zzr_ref_rate": dict.fromkeys(MODELS, "derived"),
        "zzr_years": dict.fromkeys(MODELS, "derived"),
        "zzr_window_mth": dict.fromkeys(MODELS, "derived"),
        "zzr_int_rate": dict.fromkeys(MODELS, "derived"),
        "zzr_values": dict.fromkeys(MODELS, "derived"),
        "zzr_pp": {**dict.fromkeys(MODELS, "derived"), "berufsunfaehigkeit": "override",
                  "pflegerentenversicherung": "override"},
        "zzr": dict.fromkeys(MODELS, "derived"),
        "zzr_claim": {**dict.fromkeys(MODELS, "derived"), "berufsunfaehigkeit": "override",
                     "pflegerentenversicherung": "override"},
        "claims_partial": {"indexpolice": "derived",
                           "kapitallebensversicherung": "derived",
                           "klassische_rentenversicherung": "derived",
                           "pflegerentenversicherung": "derived",
                           "riester_rente": "derived",
                           "sofortrente": "derived"},
        "claims_rider": {"basisrente": "derived",
                         "fondsgebundene_rentenversicherung": "derived",
                         "indexpolice": "derived",
                         "kapitallebensversicherung": "derived",
                         "klassische_rentenversicherung": "derived",
                         "pflegerentenversicherung": "derived",
                         "riester_rente": "derived",
                         "risikolebensversicherung": "derived",
                         "sofortrente": "derived"},
        "loan_cf": {"indexpolice": "derived",
                    "kapitallebensversicherung": "derived",
                    "klassische_rentenversicherung": "derived"},
        "claims_commutation": {"basisrente": "derived",
                               "sofortrente": "derived"},
        "claims_annuity": {"fondsgebundene_rentenversicherung": "derived",
                           "indexpolice": "derived"},
        "claims_annuity_bonus": {"berufsunfaehigkeit": "derived",
                                 "indexpolice": "derived",
                                 "klassische_rentenversicherung": "derived",
                                 "pflegerentenversicherung": "derived",
                                 "riester_rente": "derived"},
        "claims_guarantee": {"indexpolice": "derived",
                             "klassische_rentenversicherung": "derived"},
        "claims_survivor": {"indexpolice": "derived",
                            "klassische_rentenversicherung": "derived",
                            "riester_rente": "derived",
                            "sofortrente": "derived"},
        "transfer_in": {"basisrente": "derived",
                        "riester_rente": "derived"},
        "transfer_out": {"basisrente": "derived"},
        "fees_event": {"basisrente": "derived",
                       "fondsgebundene_rentenversicherung": "derived"},
        "bwr_alloc": {"indexpolice": "derived",
                      "klassische_rentenversicherung": "derived"},
        "prem_deferred_cf": {"berufsunfaehigkeit": "derived",
                             "risikolebensversicherung": "derived"},
        "claims_lump_sum": {"berufsunfaehigkeit": "derived",
                            "pflegerentenversicherung": "derived"},
        "res_claim": {"berufsunfaehigkeit": "override",
                      "pflegerentenversicherung": "override"},
        "pols_paid_up": {"berufsunfaehigkeit": "derived",
                         "pflegerentenversicherung": "derived"},
        "result_cf_columns": {**dict.fromkeys(MODELS, "override"),
                              "kapitallebensversicherung": "derived",
                              "risikolebensversicherung": "derived"},
        "result_cf_added_columns": {"kapitallebensversicherung": "override",
                                    "risikolebensversicherung": "override"},
        "result_cf": {**dict.fromkeys(MODELS, "derived"), "berufsunfaehigkeit": "override"},
        "result_cf_dict": dict.fromkeys(MODELS, "derived"),
        "result_cf_counts": {"indexpolice": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "override",
                             "risikolebensversicherung": "derived"},
        "result_cf_annual": {"basisrente": "override",
                             "indexpolice": "derived",
                             "kapitallebensversicherung": "derived",
                             "klassische_rentenversicherung": "derived",
                             "riester_rente": "override",
                             "risikolebensversicherung": "derived"},
        "result_pols_columns": {"risikolebensversicherung": "override",
                                "sofortrente": "override"},
        "result_pols": {"basisrente": "override",
                        "klassische_rentenversicherung": "override",
                        "risikolebensversicherung": "derived",
                        "sofortrente": "derived"},
        "result_states_columns": {"berufsunfaehigkeit": "override",
                                  "pflegerentenversicherung": "override"},
        "result_states": {"berufsunfaehigkeit": "override",
                          "pflegerentenversicherung": "derived"},
        "net_cf_income_columns": {"kapitallebensversicherung": "derived",
                                  "klassische_rentenversicherung": "derived",
                                  "riester_rente": "override",
                                  "risikolebensversicherung": "derived"},
        "net_cf_outgo_columns": {"kapitallebensversicherung": "derived",
                                 "klassische_rentenversicherung": "override",
                                 "riester_rente": "override",
                                 "risikolebensversicherung": "override"},
        # The advance benefits (docs/core.md, "The advance benefits").
        "adv_benefit_rate_mth": dict.fromkeys(MODELS, "derived"),
        "adv_benefit_pp": {**dict.fromkeys(MODELS, "derived"),
                           "risikolebensversicherung": "override"},
        "adv_benefit_effect": dict.fromkeys(MODELS, "derived"),
        "adv_benefit_count_init": {**dict.fromkeys(MODELS, "derived"),
                                   "risikolebensversicherung": "override"},
        "adv_benefit_cases": dict.fromkeys(MODELS, "derived"),
        "adv_benefit_paid": dict.fromkeys(MODELS, "derived"),
        "adv_benefit_count": dict.fromkeys(MODELS, "derived"),
        "adv_benefit_cum_pp": dict.fromkeys(MODELS, "derived"),
        "adv_benefit_reduction_pp": dict.fromkeys(MODELS, "derived"),
        "check_net_cf_resid": {"basisrente": "override",
                               "berufsunfaehigkeit": "override",
                               "fondsgebundene_rentenversicherung": "override",
                               "indexpolice": "override",
                               "kapitallebensversicherung": "derived",
                               "klassische_rentenversicherung": "derived",
                               "pflegerentenversicherung": "override",
                               "riester_rente": "derived",
                               "risikolebensversicherung": "derived",
                               "sofortrente": "override"},
        "check_net_cf_scale": {"basisrente": "derived",
                               "berufsunfaehigkeit": "override",
                               "fondsgebundene_rentenversicherung": "derived",
                               "indexpolice": "override",
                               "kapitallebensversicherung": "override",
                               "klassische_rentenversicherung": "derived",
                               "pflegerentenversicherung": "override",
                               "riester_rente": "override",
                               "risikolebensversicherung": "derived",
                               "sofortrente": "override"},
        "check_net_cf_tol": {**dict.fromkeys(MODELS, "derived"),
                             "fondsgebundene_rentenversicherung": "override",
                             "risikolebensversicherung": "override"},
        "check_net_cf": {**dict.fromkeys(MODELS, "derived"),
                         "basisrente": "override",
                         "berufsunfaehigkeit": "override",
                         "klassische_rentenversicherung": "override"},
    },
}


def core_cell_cases():
    return [(space, cell, product)
            for space, cells in CORE_CELLS.items()
            for cell in cells
            for product in sorted(MODELS)]


def test_every_unified_cell_is_defined_in_the_core():
    model = mx.read_model(CORE_MODEL)
    try:
        for space, cells in CORE_CELLS.items():
            for cell in cells:
                assert model.spaces[space].cells[cell]._is_defined(), f"{space}.{cell}"
    finally:
        model.close()


@pytest.mark.parametrize("space, cell, product", core_cell_cases())
def test_a_unified_cell_is_derived_or_overridden(space, cell, product, product_models):
    model = product_models(product)
    product_cell = model.spaces[space].cells[cell]
    core_cell = model.spaces["Core" + space].cells[cell]
    if product_cell._is_derived():
        assert product_cell.formula is core_cell.formula, f"{product}: {space}.{cell}"
    else:
        assert product_cell._is_defined(), f"{product}: {space}.{cell} is neither derived nor defined"
        assert OVERRIDE_REASON_RE.search(product_cell.doc or ""), (
            f"{product}: {space}.{cell} overrides the core without 'Override reason:'")


def _core_cell():
    """The core's version."""
    return 1


def _override_without_reason():
    """A product's version."""
    return 2


def _override_with_reason():
    """A product's version.

    Override reason: the product differs, docs/core.md
    """
    return 2


def _override_with_empty_reason():
    """A product's version.

    Override reason:
    """
    return 2


def test_override_test_catches_a_missing_reason():
    model = mx.new_model("OverrideProbe")
    try:
        core = model.new_space("CoreProjection")
        core.new_cells("cell", formula=_core_cell)
        core.new_cells("other", formula=_core_cell)
        projection = model.new_space("Projection", bases=core)
        projection.new_cells("own", formula=_override_without_reason)
        assert override_violations(model) == []
        projection.cells["cell"].formula = _override_without_reason
        assert override_violations(model) == ["Projection.cell"]
        projection.cells["cell"].formula = _override_with_empty_reason
        assert override_violations(model) == ["Projection.cell"]
        projection.cells["cell"].formula = _override_with_reason
        assert override_violations(model) == []
    finally:
        model.close()


def _probe_omega_age():
    """The core's version."""
    return 121


def _probe_use():
    """Reads omega_age by its bare name, as a product cell does."""
    return omega_age()                                               # noqa: F821


def test_a_module_reference_cannot_shadow_a_core_cell(tmp_path):
    """A product module's ``omega_age = 110`` beside a core cell ``omega_age`` is no Reference.

    modelx reads the assignment as an input value of the derived cell in the static space;
    an item space computes the core formula, so the value is silently ignored there.  Hence
    a parameter that was a Reference becomes a ``param_tariff_type.csv`` row, not a Reference of
    the core cell's name.
    """
    model = mx.new_model("ShadowProbe")
    core = model.new_space("CoreProjection", formula=lambda point_id: None)
    core.new_cells("omega_age", formula=_probe_omega_age)
    core.new_cells("use", formula=_probe_use)
    model.new_space("Projection", bases=core, formula=lambda point_id: None)
    path = tmp_path / "ShadowProbe"
    mx.write_model(model, path)
    model.close()
    source = path / "Projection" / "__init__.py"
    source.write_text(source.read_text(encoding="utf-8")
                      + "\n# " + "-" * 75 + "\n# References\n\nomega_age = 110\n",
                      encoding="utf-8")
    model = mx.read_model(path)
    try:
        projection = model.Projection
        assert "omega_age" not in projection.refs
        assert projection.omega_age._is_derived()
        assert projection[1].use() == 121
        assert projection[1].omega_age() == 121
    finally:
        model.close()


def test_rlv_takes_model_point_from_the_core(product_models):
    model = product_models("risikolebensversicherung")
    assert model.Projection.bases == [model.CoreProjection]
    assert model.Data.bases == [model.CoreData]
    cell = model.Projection.model_point
    assert cell._is_derived()
    assert cell.formula is model.CoreProjection.model_point.formula
    assert model.Projection[1].model_point()["policy_id"] == "RLV-000001"


@pytest.mark.parametrize("product", sorted(MODELS))
def test_every_product_reads_the_core_items(product, product_models):
    core = product_models(product).Data.param_layers()["core"]
    assert core == CORE_ITEMS
    assert all(type(core[item]) is type(literal) for item, literal in CORE_ITEMS.items())


# Every model point table carries ``issue_year`` since the schema build. The points of a
# product open at the valuation date 1 January 2027, the core item ``valuation_year``, its
# year of issue plus its completed policy years being the valuation year (entry 23 of
# epic-parameter-files). The five products whose formulas read a calendar year open on a
# policy anniversary as well. RLV is left out: its points are dated by their ``issue_date``,
# 1 January 2026 for new business, and their ``issue_year`` is the year of that date.
VALUATION_DATE_PRODUCTS = tuple(sorted(
    product for product in MODELS
    if "issue_year" in (PRODUCTS_DIR / product / "model_point_table.csv")
    .read_text().splitlines()[0].split(",") and product != "risikolebensversicherung"))
ANNIVERSARY_PRODUCTS = (
    "basisrente", "kapitallebensversicherung", "klassische_rentenversicherung",
    "riester_rente", "sofortrente")


def test_every_table_carries_the_year_of_issue():
    assert VALUATION_DATE_PRODUCTS == tuple(sorted(set(MODELS) - {"risikolebensversicherung"}))
    assert set(ANNIVERSARY_PRODUCTS) <= set(VALUATION_DATE_PRODUCTS)


def test_rlv_carries_the_year_of_its_issue_date(product_models):
    points = product_models("risikolebensversicherung").Data.model_point_table()
    assert list(points["issue_year"]) == [int(date[:4]) for date in points["issue_date"]]


# The core items no cell reads, each with the test that reads it: the valuation date is the
# date the model points are built against, not a parameter of a formula.
CORE_ITEMS_READ_BY_TESTS = {
    "valuation_year": "test_every_model_point_opens_at_the_valuation_date",
}


@pytest.mark.parametrize("product", VALUATION_DATE_PRODUCTS)
def test_every_model_point_opens_at_the_valuation_date(product, product_models):
    model = product_models(product)
    year = model.Data.param("valuation_year")
    points = model.Data.model_point_table()
    for point_id, row in points.iterrows():
        if product in ANNIVERSARY_PRODUCTS:
            assert int(row["duration_m_init"]) % 12 == 0, point_id
        elapsed = int(row["duration_m_init"]) // 12
        assert int(row["issue_year"]) + elapsed == year, point_id


def test_no_core_item_is_unused(product_models):
    usages = [param_usage.scan(product_models(product)) for product in sorted(MODELS)]
    assert param_usage.unused_core_items(usages) == sorted(CORE_ITEMS_READ_BY_TESTS)
    for test in CORE_ITEMS_READ_BY_TESTS.values():
        assert callable(globals().get(test)), test
