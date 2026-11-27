# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""Input data shared by every by-policy projection.

The six input CSVs are read here, **once per model**, and referenced from
:mod:`~.KLV_DE_S.Projection` as ``data``. The schema files of the model points beside
them, ``schema_columns.csv`` and ``schema_values.csv``, are read here as well, by cells
inherited from the core, by their fixed names and without a filename Reference;
``schema_neutral.csv`` is read by no cell. :mod:`~.KLV_DE_S.Projection` is parameterized by
``point_id``, so each ``Projection[N]`` is a separate ItemSpace with its own cells cache;
if the readers lived there, every model point would re-read every file. Holding them in an
unparameterized Space reads each file once no matter how many policies are projected.

Inputs are **external files**: plain CSVs in the model folder's parent directory,
``products/kapitallebensversicherung/``, rather than data stored inside the model. The
model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values — so a diff of the model shows logic changes only. This follows
``annuallife.TradLife_A``; contrast ``basiclife.BasicTerm_S``, which keeps its inputs
*inside* the model through modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``KLV_DE_S`` folder without its parent's CSVs produces a model that reads and then fails
on first evaluation.

:func:`input_dir` resolves the directory from ``_model.path.parent`` at run time, so the
model works wherever the repository is checked out. Each table has a filename Reference
and a reader Cells:

========================  ============================  ==========================
Reference                 Cells                         File
========================  ============================  ==========================
model_point_file          model_point_table()           model_point_table.csv
lapse_file                lapse_table()                 lapse_table.csv
surplus_rate_file         surplus_rate_table()          surplus_rate_table.csv
prem_freq_file            prem_freq_table()             prem_freq_table.csv
deckrv_file               deckrv_table()                deckrv_table.csv
benefit_exclusion_file    benefit_exclusion_table()     benefit_exclusion_table.csv
param_file                param()                       param_tariff_type.csv
========================  ============================  ==========================

Beside each reader stands a dict cell ``<reader>_dict()``, the same table as plain Python
dicts by column, built once per model, which the projection's lookups read instead of
``DataFrame.loc``: the core's for ``model_point_table``, ``lapse_table`` and
``prem_freq_table``, this space's
``surplus_rate_table_dict`` with ``surplus_rate_years``, the policy-year range of each
scenario, and ``deckrv_table_dict``.

Every file but ``model_point_table.csv`` carries a final **``provenance``** column, one tag
per row — this library's second ruling, and machine-checked. The model point table is the
single exemption, because a model point is a configuration rather than an assumption.

.. rubric:: The mortality table is a [std] proxy of the table factory

**No mortality table is read here.** The death rates come from the core's table factory:
the tariff chooses the table ``dav2008t_proxy`` in the row ``mort_table`` of
``param_tariff_type.csv``, generation 1942 the table ``adst1924_proxy``, generation 1967 the table
``adst1960_proxy``, generation 1987 the table ``st1986_proxy`` and generations 1994, 2000, 2004
and 2007 the table ``dav1994t_proxy`` in the row ``mort_table`` of ``param_keyed.csv`` (decision of
2026-11-26). From generation 2008 on the smoker status of the life chooses the factory's table
``dav2008t_r_proxy`` for a smoker (``R``) and ``dav2008t_nr_proxy`` for a non-smoker (``N``), in
``Projection.mort_table_access``; a life of ``-`` keeps the table of the tariff. It is
**not** a fitted or an industry table. It is a Makeham-form
proxy, sex-specific over ages 0 to 120::

    q(M, x) = 0.00022 + b_M * 1.10 ** x
    q(F, x) = 0.00016 + b_F * 1.10 ** x        b_F = b_M * 1.10 ** -3

a three-year setback for women on the same curve, with the free constant ``b_M`` fixed by
one **anchor**:

    **q(M, 37) = 0.0012**

which is the first-order death rate at the worked example's entry age; ``b_M`` stands to
eleven significant digits, so the anchor holds to 1e-14. The table's parameters are rows of
``core/Core/Data/param_tables.csv``, each with its provenance, and the table is shared with
the other tariffs that choose it: a tariff changes its mortality by its choice or its
factor, not by the table's rows. Rates are capped at 1.0 at the top of the age range and
are 1 at the closing age 120, which no shipped model point reaches.

The table this proxy stands in for is **DAV 2008 T**, the market-standard first-order
basis for German death-benefit business, derived over 2006–2008 from German insurers' own
policy data, the cleansed insured data covering 60 % of the German market in the
*Kapitallebensversicherung* segment. **It is the property of the Deutsche
Aktuarvereinigung, is not public and is not redistributed here**; it is cited by name.
A table in its place must have four things: an **insured-lives** level,
materially lighter than the national population table at the working ages; **sex-specific**
base tables, which are the raw material even though a German tariff written since
21 December 2012 may not price on sex; **no projected improvement**, because for a death
cover improvement favours the insurer; and an explicit *Sicherheitszuschlag* directed
*upward* on the death leg. The proxy carries **no selection factors**, which DAV 2008 T is
understood to have, so a book of newly underwritten lives shows more early deaths here than
a real one — stated rather than corrected by a second unsourced factor.

The best-estimate basis is this same table scaled: ``mort_rate(t) = mort_rate_base(t) *
mort_be_factor`` with ``mort_be_factor = 0.75``, so the first-order table carries a 33 %
safety loading. That wedge is the *Sicherheitszuschlag*, and its systematic release **is**
the *Risikoüberschuss*. The model credits that release as a share of the *Risikoergebnis*: the wedge of the
first-order rate over the best-estimate rate on the net sum at risk (``Projection.risk_result_pp``), 75 % of it for the
generations up to 2013 and 90 % for the later ones (the items ``risk_surplus_share_early``, ``risk_surplus_share_late``
and ``risk_surplus_share_to_gen`` in ``param_tariff_type.csv``, decision of 2026-11-27, read by
``Projection.risk_surplus_share``), from the third policy year on (``risk_surplus_from_year`` in ``param_tariff_type.csv``).
The shares are a product decision; the wedge is the model's computed result, not a release it was given. Generations 1942, 1967 and 1987 also credit a
*Grundüberschuss* of 1 ‰ of the *Versicherungssumme* per year from the third policy year while a premium is
paid (the items ``base_surplus_ssum_rate`` in ``param_keyed.csv`` and ``base_surplus_from_year`` in
``param_tariff_type.csv``, read by ``Projection.base_surplus_pp``), a product decision as well. The two bases must not be crossed: ``mort_rate_tariff_at_age``, the unisex blend of the table (for the
generations from 2013 on; the own sex's rate for the generations before 2013, the item
``mort_tariff_unisex`` in ``param_keyed.csv``, decision of 2026-11-26), prices and reserves,
``mort_rate`` projects. A woman of generation 1942 is taken at 70 % of the men's rate in both
(the item ``mort_female_discount`` in ``param_keyed.csv``, decision of 2026-11-26). A woman of
generation 1967 takes the men's rate in both with no discount: the women's entries of
``adst1960_proxy`` are the men's numbers, so ``mort_female_discount`` stays 0 there. The
generation 1967 premium of a woman is then reduced by a flat 1.5 % (the item
``prem_female_reduction`` in ``param_keyed.csv``, decision of 2026-11-26), a price concession
on the derived premium that is not a mortality basis. The surrender gate of generations 1942, 1967
and 1987, the item ``surr_gate_prem_years`` = 3 in ``param_keyed.csv`` (decision of 2026-11-26), is read
by ``Projection.surr_gate_open`` and is no mortality basis either. The surrender floor of generations up to 2007, the items ``surr_half_net_to_gen`` = 2007 and ``surr_half_net_share`` = 0,5 of ``param_tariff_type.csv`` (decision of 2026-11-27, product-spec.md footnote 99), is read by ``Projection.surr_half_net_floor_pp`` and is no mortality basis either.The death floor of generations 1942, 1967 and 1987, the item ``death_floor_ratio`` = 1.2 in ``param_keyed.csv`` (decision of 2026-11-26), is read by ``Projection.death_floor_active`` and is a benefit rule, not a mortality basis either. The makler's acquisition cost (decision of 2026-11-26) is no mortality basis: the items ``acq_total_bsum_makler`` 0.040, ``zillmer_bsum_makler`` 0.025 and ``acq_surcharge_years`` 5 of ``param_tariff_type.csv`` are read by ``Projection.alpha_rate``, ``zillmer_rate`` and ``surcharge_years`` for a ``makler`` point only. The direkt contract's running acquisition cost (decision of 2026-11-26) is no mortality basis either: the item ``acq_run_prem_direkt`` 0.025 of ``param_tariff_type.csv`` is read by ``Projection.acq_run_prem_rate`` for a ``direkt`` point only, as a loading of the premium, and the direkt contract carries no one-off acquisition cost and no initial commission. The makler's commission (decision of 2026-11-26) is no mortality basis either: the items ``comm_acq_bsum_makler`` 0.040 and ``comm_renew_makler`` 0.010 of ``param_tariff_type.csv`` are read by ``Projection.comm_init_rate`` and ``comm_renew`` for a ``makler`` point only. From generation 2008 on the smoker status chooses the table in both
bases: a smoker is on ``dav2008t_r_proxy`` and a non-smoker on ``dav2008t_nr_proxy`` of the factory
(the constant and the factor of the NR proxy stand at 0,8 and those of the R proxy at 1,76 times the
constant and the factor of ``dav2008t_proxy``, the R proxy 2,2 times the NR one, the slope 1,10 in all
three), all of them **[std]** Setzungen of the proxies, not the table's values.

.. rubric:: The other five tables

``lapse_table.csv`` carries two duration-keyed rates that are easily confused.
``lapse_rate`` is the **surrender decrement** — the only voluntary exit modelled — and
``stornoabzug_rate`` is the **Stornoabzug**, the percentage deduction from the guaranteed value
on a surrender. For generations 1994 to 2007 that deduction is 10 ‰ of the *riskierte Kapital* instead
(the item ``stornoabzug_risk_rate`` of ``param_keyed.csv``, read by ``Projection.stornoabzug_risk_pp``, decision
of 2026-11-26), and the column is not read for them. For generations 1942, 1967 and 1987 the deduction
is 2 % of the *noch ausstehende Beiträge*, the premium instalments still to fall due (the item
``stornoabzug_prem_rate`` of ``param_keyed.csv``, read by ``Projection.stornoabzug_prem_pp``, decision
of 2026-11-26), and the column is not read for them either. For the tariff ``sterbegeld`` the deduction is a fixed 50 euro per
policy (the item ``stornoabzug_fix_pp`` of ``param_keyed.csv``, read by ``Projection.stornoabzug_fix_pp``, decision
of 2026-11-26), which is taken in every generation of that tariff and before the two euro rules above, so the
column is not read for it. Both are **[std]**: the only German lapse data are market aggregates that
are neither endowment-specific nor by duration, and the headline one counts conversions to
*beitragsfrei* alongside surrenders, so calibrating a surrender decrement to it
double-counts. The shape — suppressed approaching policy year 12 and spiking at it — is
what the twelve-year income-tax threshold supports; the levels are not sourced. Its key
column ``policy_year`` is the **contractual, 1-based** label and is left that way: the
projection's own index ``t`` is 0-based, and ``Projection.policy_year(t) = t + 1`` maps
between them.

``surplus_rate_table.csv`` carries three declared-rate paths keyed by ``scenario_id`` and
the same 1-based ``policy_year``. ``base`` is one carrier's 2026 *laufende Verzinsung* for its classic endowment
book, held level for the whole projection — a modelling choice, not a forecast; ``low`` and
``nil`` exist so that the sensitivity is exercisable rather than argued, ``nil`` resting on
the sourced statement that the surplus may be zero euros.

``param_tariff_type.csv`` deliberately carries the **first-order tariff loadings and the
second-order expense assumptions on the same level**, one row per item, because the
difference between them *is* the *Kostenüberschuss*; the tariff has one cost row, so there
is no cost table to choose a row from. ``deckrv_table.csv`` carries both DeckRV ceilings —
§ 2's *Höchstrechnungszins* and § 4's *Höchstzillmersatz* — keyed by ``generation``, the tariff
generation of the contract, both being fixed at conclusion for the whole term. ``prem_freq_table.csv``
carries the *Ratenzahlungszuschlag*, which applies only where the sub-annual premium is an
instalment of an annual *Versicherungsperiode* (``unecht``) and not where the period is
genuinely sub-annual (``echt``).
"""

from modelx.serialize.jsonvalues import *

_formula = None

_bases = [
    ".CoreData"
]

_allow_none = None

_spaces = []

# ---------------------------------------------------------------------------
# Cells

def surplus_rate_table():
    """The declared surplus rates by scenario and policy year, from *surplus_rate_table.csv*.

    ``decl_rate`` is the *laufende Verzinsung* — the **total** declared rate, from which
    the interest surplus is *derived* by subtracting the guarantee, never added on top of
    it.  ``term_rate`` is the *Schlussüberschussanteilsatz*.  The column ``ans_rate`` is no longer
    read: the *Ansammlungszinssatz* is a rule of the *Gesamtverzinsung* less 0,2 points and at least
    the *Rechnungszins* (``Projection.ans_rate``, product-spec.md footnote 110).  For generations 1942, 1967 and 1987 the *Schlussüberschussanteil*
    does not accrue at ``term_rate`` but at 3 ‰ of the *Versicherungssumme* per completed policy
    year, the item ``term_bonus_ssum_rate`` in ``param_keyed.csv`` (decision of 2026-11-26), read by
    ``Projection.term_bonus_pp``.  Three scenarios ship: ``base``, ``low`` and ``nil``.  The
    ``policy_year`` key is the **contractual, 1-based** label, read through
    ``Projection.policy_year(t) = t + 1``.

    The rows of every generation (``table_rows``; docs/core.md, "Values per
    tariff and generation").
    """
    return table_rows(surplus_rate_file, ("scenario_id", "policy_year"), "-")   # noqa: F821


def deckrv_table():
    """The two DeckRV ceilings by tariff generation, from *deckrv_table.csv*.

    ``hoechstrechnungszins`` is § 2's maximum technical interest rate for new business and
    ``hoechstzillmersatz`` is § 4's maximum *Zillmersatz* as a fraction of the
    *Beitragssumme*, or of the *Versicherungssumme* where ``zillmer_base_sum`` is 1 (the
    generations 1942, 1967 and 1987, decision of 2026-11-26).  Both are fixed at conclusion and **stay with the contract for its
    whole term**, which is why they are keyed by the generation of the contract
    (``tariff_generation``), one row per generation of the list, and not by the year of
    issue or by projection year.  The file has no column ``tariff_generation`` (a column of
    that name would select rows), so ``table_rows`` returns every row.
    """
    return table_rows(deckrv_file, "generation", "-")               # noqa: F821


def benefit_exclusion_table():
    """The shares of the deaths paid the *Rückkaufswert* per agreed exclusion of benefits, from
    *benefit_exclusion_table.csv*, keyed by ``benefit_exclusion_id`` (the model point's key, footnote 118).

    One row per key of the list ``benefit_exclusion_id``, ``none`` included (share 0). Keyed by the key
    alone, so ``table_rows`` returns every row (the file has no column ``tariff_generation``).
    """
    return table_rows(benefit_exclusion_file, "benefit_exclusion_id", "-")   # noqa: F821


def benefit_exclusion_table_dict():
    """The exclusion shares as a dict by column: ``{column: {benefit_exclusion_id: value}}``.

    Built from ``benefit_exclusion_table()``; ``Projection.benefit_exclusion_share`` reads the column
    ``death_surr_share`` at the model point's key.
    """
    return benefit_exclusion_table().to_dict()


def surplus_rate_table_dict():
    """The surplus rates as a dict by column: ``{column: {(scenario_id, policy_year): rate}}``.

    Built once per model from ``surplus_rate_table()``, keyed by the tuple of its two index
    columns; ``Projection.decl_rate`` and ``term_rate`` read the columns of their names
    (``ans_rate`` is no longer read, footnote 110).
    """
    return surplus_rate_table().to_dict()


def surplus_rate_table_generations():
    """The generations with rows of their own in ``surplus_rate_file``, ``table_generations``."""
    return table_generations(surplus_rate_file, ("scenario_id", "policy_year"))   # noqa: F821


def surplus_rate_table_dict_of(generation):
    """``surplus_rate_table_dict()`` of ``generation``, ``table_dict_of``: the rows of
    every generation for ``-``, each replaced by the generation's own row of its key else."""
    return table_dict_of(surplus_rate_file, ("scenario_id", "policy_year"), generation)   # noqa: F821


def surplus_rate_years():
    """The policy-year range of each scenario: ``{scenario_id: (first_year, last_year)}``.

    Built once per model from the index of ``surplus_rate_table()``; ``Projection.decl_rate``,
    ``term_rate`` clamps the policy year to the last.
    """
    years = surplus_rate_table().index.to_frame(index=False).groupby(
        "scenario_id")["policy_year"]
    return {scen: (int(lo), int(hi))
            for scen, lo, hi in zip(years.min().index, years.min(), years.max())}


def deckrv_table_dict():
    """The DeckRV ceilings as a dict by column: ``{column: {generation: value}}``.

    Built once per model from ``deckrv_table()``, the keys in the file's order;
    ``Projection.hoechstrechnungszins`` and ``zillmer_max`` read the column they use at the
    point's tariff generation.
    """
    return deckrv_table().to_dict()


# ---------------------------------------------------------------------------
# References

model_point_file = "model_point_table.csv"

lapse_file = "lapse_table.csv"

surplus_rate_file = "surplus_rate_table.csv"

prem_freq_file = "prem_freq_table.csv"

deckrv_file = "deckrv_table.csv"

benefit_exclusion_file = "benefit_exclusion_table.csv"

param_file = "param_tariff_type.csv"

pd = ("Module", "pandas")
