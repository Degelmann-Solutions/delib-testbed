# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.Basis_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 5            # or switch the default

.. rubric:: Two clocks, and the argument of a cells says which

The grid is **monthly** and the contract is almost entirely annual, so the model runs on
two clocks and a cells' argument names the one it is on.

``t`` counts **projection months from the valuation date**, 0-based: ``t = 0`` is the
first projected month and ``t = proj_len() - 1`` the last, with
``proj_len() = 12 x proj_len_y()`` and ``proj_len_y() = omega_age() - age(0)``. It is
the argument of the in force, the decrements, the claims, the expenses, the commission and
the *Rente* instalments — everything that happens **on a date**.

``k = proj_year(t) = t // 12`` counts **projection years** and is the argument of
everything the contract states per *Versicherungsjahr*: the *Beitrag*, the *Zuzahlung*, the
four account charges, the declared rate, the *Deckungskapital*, the *Rentenfaktor*
conversion and the *Überschussrente*. ``k`` is the annual-step model's own ``t``, and
``result_cf_annual().loc[k]`` is that model's row ``k``.

Policy duration at the start of projection year ``k`` is
``duration_y(k) = duration_init + k`` **completed** policy years, so a new-business point
opens at ``duration_y(0) = 0``; an in-force point opens at whatever duration it has already
run and **the frame still starts at ``t = 0``**. ``duration(t)`` is the same quantity read
from a month, ``duration_mth(t) // 12`` with ``duration_mth(t) = 12 duration_init + t``,
and ``policy_year(t) = duration(t) + 1`` is the contractual 1-based label the AVB and the
behaviour table use. The frame opens on a policy anniversary, so a projection year is a
*Versicherungsjahr* and ``is_anniv(t)`` — ``t % 12 == 11`` — is its last month.

The decrements carry the library's two speeds: ``mort_rate(t)`` is the **annual** rate of
the year the month falls in and ``mort_rate_mth(t) = 1 - (1 - mort_rate(t))^(1/12)`` is
what the recursion applies, so twelve months compound back to the annual rate exactly and
``pols_if(12k)`` is the annual-step model's ``pols_if(k)`` to the last bit. The whole
*Aufschubphase* is therefore unchanged: the premium, the *Zuzahlung*, the commission, the
four charges, both account blocks, the fund at *Rentenbeginn* and the annuity struck on it
are bit-identical on all fourteen model points.

**What the finer grid buys on this product is the *Rente* itself.** A *Rentenfaktor* is
quoted in euro a **month** and a *Leibrente* is paid monthly; the annual-step model booked
twelve instalments together at the start of each payout year on the opening in-force
count, named that as a pitfall and as a stated approximation, and was generous to the year
of death by up to a full year's annuity — 4 457,98 € of the anchor cell's payout phase,
2,0 % of it. Here the instalment is paid to whoever is alive at the start of each month.
The *Rentengarantiezeit* becomes ``12m`` guaranteed **instalments** beginning in the month
after the death that triggered them rather than in the following year, which moves
51,42 € onto model point 4 and 434,25 € onto model point 12; and a policy that dies in
the third month of a year now bears three twelfths of that year's maintenance expense
rather than the whole of it.

The annuity is lifelong, so the projection runs to the end age of the mortality table, 121 on
the table factory's ``dav2004r_proxy``; in the terminal year the table's rate is 1 and passes
through ``mort_rate`` as 1, the certainty falls in that year's **last month**, the last
survivor dies at ``t = proj_len() - 1`` at the latest and ``pols_if(proj_len())`` is zero.
The death rates are the table's at the insured's own sex and birth year, read through the
core's ``mort_rate_at_age``; this space reads no mortality file.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/basisrente/``, read at run time rather than stored inside the model. The model
folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no embedded
values. This follows ``annuallife.TradLife_A``; contrast ``basiclife.BasicTerm_S``, which
keeps its inputs *inside* the model.

Each table has a filename Reference and a reader Cells, both on
:mod:`~.Basis_DE_S.Data`, reached here through the ``data`` Reference:

=========================  ===================================  ==========================
Reference                  Cells                                File
=========================  ===================================  ==========================
model_point_file           data.model_point_table()             model_point_table.csv
surplus_file               data.surplus_table()                 surplus_table.csv
rentenfaktor_file          data.rentenfaktor_table()            rentenfaktor_table.csv
charge_file                data.charge_table()                  charge_table.csv
behaviour_file             data.behaviour_table()               behaviour_table.csv
option_file                data.option_table()                  option_table.csv
prem_freq_file             data.prem_freq_table()               prem_freq_table.csv
param_file                 data.param()                         param_tariff_type.csv
generation_file            data.generation_table()              generation_table.csv
=========================  ===================================  ==========================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, plural nouns for
cash flows, ``*_rate`` for rates, ``*_pp`` for per-policy amounts, ``claims(t, kind)``
with an uppercase ``kind`` string, ``av_pp_at(t, timing)`` and ``pols_if_at(t, timing)``
for the within-year reads. The technical notes use compact actuarial symbols instead.
The mapping is:

=========================  ==============================  ==============================
Notes symbol               Cells                           Meaning
=========================  ==============================  ==============================
(none)                     model_point()                   The selected model point row
n = omega - x(0)           proj_len_y()                    Number of projected years
12 n                       proj_len()                      Number of projected months
k = t // 12                proj_year(t)                    Projection year of month t
(none)                     is_anniv(t)                     Last month of a projection year
x(k)                       age_y(k)                        Attained age in year k
x(t)                       age(t)                          The same, read from a month
d(k)                       duration_y(k)                   Completed policy years in year k
d(t)                       duration(t)                     The same, read from a month
(none)                     duration_mth(t)                 Completed policy months
12 d(0)                    clock_offset_mth()              Policy months done at t = 0
(none)                     policy_year(t)                  Contractual 1-based label
d(k) + 1                   policy_year_y(k)                The same, in projection year k
y(k)                       calendar_year_y(k)              Calendar year in year k
y(t)                       calendar_year(t)                The same, read from a month
omega                      omega_age()                     Limiting age, the table's end age
T                          k_conv()                        Projection year of Rentenbeginn
12 T                       t_conv()                        Month of the first instalment
(none)                     gtd_end_t()                     Last month of the Rentengarantiezeit
S                          beitragssumme()                 Beitragssumme at inception
P0 (1 + delta)^n(d(k))     prem_gross_pp(k)                Contractual Beitrag before phi
phi                        prem_freq_load_mth(12 k)        Ratenzahlungszuschlag of year k
P(k)                       prem_pp(k)                      Beitrag charged per paying policy
(none)                     prem_due(t)                     True in the month it falls due
Z(k)                       zuz_pp(k)                       Zuzahlung per paying policy
(take-up)                  zuz_take_up(k)                  Zuzahlung utilisation rate
(none)                     prem_total_pp(k)                Total contribution incl. BUZ
charge_acq_bsum_once x S   zillmer_amount(purpose)         Zillmerised acquisition charge
alpha(k)                   alpha_amort_pp(k)               Its annual instalment
(open balance)             acq_open_amort_pp(k)            Open-cost repayment, year k
alpha_z(k)                 alpha_zuz_pp(k)                 Acquisition charge on a Zuzahlung
(direkt)                   acq_run_pp(k)                   Running acq. charge on the Beitrag
(none)                     expense_infl()                  Expense inflation, core, 2 %
k                          inflation_years(t)              proj_year(t), from valuation
u(k)                       unit_cost_pp(k)                 Stueckkosten, inflating
N(k)                       prem_to_av_pp(k)                Premium credited after charges
P(k) + Z(k)                prem_inst_pp(t)                 Beitrag and Zuzahlung due in t
L^p(t)                     pols_prem(t)                    Weight on it: pols_paying(t)
premiums(t)                premiums(t)                     Beitraege and Zuzahlungen
A^p(k, .)                  av_pp_at(k, timing)             Deckungskapital per paying policy
A^p(k)                     av_pp(k)                        Its start-of-year value
A^f(k, .)                  av_pu_at(k, timing)             Premium-free block, fund level
A(k, .)                    av_at(k, timing)                Whole Deckungskapital, fund level
A(k)                       av(k)                           Its start-of-year value
(declared)                 decl_rate(k)                    Declared laufende Verzinsung
i(k)                       cred_rate(k)                    max(rechnungszins, decl_rate(k))
(stream)                   surplus_int_rate(k)             max(0, decl_rate(k) - rechnungszins)
(generation)               generation_rechnungszins()      Rechnungszins of the generation
g                          birth_year()                    Year of birth the table is read at
q^t(x)                     mort_rate_at_age(x)             First-order table rate, own sex
(table)                    mort_rate_base(t)               Table rate of the year of month t
q(t)                       mort_rate(t)                    Best-estimate annual death rate
q_mth(t)                   mort_rate_mth(t)                Its geometric twelfth
f(t)                       bf_rate(t)                      Beitragsfreistellung rate, annual
l(t)                       pols_if(t)                      In force at the start of month t
l^p(t)                     pols_paying(t)                  Premium-paying subset
l^f(t)                     pols_paidup(t)                  Premium-free subset
l(t)(1-q_mth)              pols_if_at(t, timing)           BEF_DECR / AFT_DEATH / AFT_FREEZE
(none)                     pols_death(t)                   Expected deaths in month t
(none)                     pols_death_paying(t)            of which premium-paying
(none)                     pols_death_paidup(t)            of which premium-free
(none)                     pols_freeze(t)                  Beitragsfreistellung transfers
g(t)                       pols_gtd(t)                     Rentengarantiezeit continuations
(current)                  rentenfaktor_curr()             Aktueller Rentenfaktor at ret_age
(options)                  rf_option_factor()              Option reduction on the factor
R                          rentenfaktor_applied()          The factor actually applied
F                          fund_at_conv()                  Fund converted at Rentenbeginn
(none)                     bwr_at_conv()                   Valuation reserve share added to F
b(k)                       ann_bonus_rate(k)               Ueberschussrente uplift
a(k)                       ann_pp(k)                       Annual annuity per annuitant
a(k) / 12                  ann_mth_pp(t)                   The monthly Rente instalment
(none)                     db_pp(k)                        Reserve released per paying death
(none)                     db_pu_pp(k)                     Reserve released per paid-up death
(none)                     claim_kinds()                   DEATH / ANNUITY / SURVIVOR
claims_death, _annuity,    claims(t, kind)                 Benefit outgo by kind
claims_survivor
(none)                     expenses_acq(t)                 Acquisition, inception only
(none)                     expenses_maint(t)               Maintenance, annuity admin
E(t)                       expenses(t)                     Insurer expense outgo
(none)                     comm_init_rate()                Abschlussprovision rate
(none)                     comm_renew(t)                   Bestandsprovision
C(t)                       commissions(t)                  Commission outgo
net_cf(t)                  net_cf(t)                       Net cash flow, income positive
liability_cf(t)            liability_cf(t)                 The same stream, outgo positive
=========================  ==============================  ==============================

Four names needed care.

``av_pp_at`` is **per premium-paying policy** and ``av_pu_at`` is the premium-free block
**at fund level**. They are not two spellings of one quantity and they must not be
averaged into a single per-policy figure: a policy that froze at duration 5 and one that
froze at duration 15 hold different reserves, only the aggregate of the second kind is
meaningful, and collapsing the two is the third listed modeling pitfall.
:func:`av_at` is the fund-level total,
``av_pp_at(k, .) x pols_paying(12 k) + av_pu_at(k, .)``, and it is the only one of the
three that rolls forward on mortality alone. All three take a projection **year**: one
premium, one set of charges and one interest credit fall per *Versicherungsjahr*, so the
account has nothing to say about a month.

``bf_rate`` is the *Beitragsfreistellung* rate and is emphatically **not** ``lapse_rate``.
There is no lapse decrement on this product and no cells of that name anywhere in the
model. A freeze is a transfer between two ledgers, not an exit: it appears in
:func:`pols_paying` and :func:`pols_paidup` and **not** in :func:`pols_if`, which
decrements on mortality alone.

``prem_total_pp`` reconstructs the contribution the policyholder actually pays,
``(P(t) + Z(t)) / (1 - buz_prem_share)``, and is a **reporting cells that enters no cash
flow**. The BUZ premium buys a cover this model does not project — the disability
mechanics belong to ``BU_DE_S`` — so it appears in no :func:`result_cf` column and in
:func:`net_cf` at no ``t``. Modelling it as premium income with no benefit is the
seventeenth pitfall.

``claims(t, "DEATH")`` is not a lump sum to a beneficiary. § 10 EStG requires everything
paid to a survivor to be paid **as an annuity**, so what is booked at the moment of death
is the *Deckungskapital* leaving this contract as the **single premium of a survivor's
annuity** — itself a new liability, an immediate annuity, that this model does not
project. Reading it as a payable capital sum misreads the product, which is the tenth
pitfall.

.. rubric:: The product is defined by prohibitions

The entitlement under a *Basisrentenvertrag* is *nicht vererblich*, *nicht übertragbar*,
*nicht beleihbar*, *nicht veräußerbar* and *nicht kapitalisierbar*. Arithmetically that
means there is **no surrender value at any duration**, no *Kapitalwahlrecht*, no
*Teilkapitalauszahlung* and no lump sum of any kind at any date. The one commutation
Schicht 1 does allow — the *Kleinbetragsrenten-Abfindung* of § 10 Abs. 1 Nr. 2 Satz 3
EStG — is left out of this model by choice and not by prohibition; ``model.md`` gives the
reasons. § 169 VVG — the *Rückkaufswert*, the *Mindestrückkaufswert*, the *Stornoabzug* —
is inoperative on this contract.

So this model has **no ``lapse_rate``, no ``surr_rate``, no ``cv_pp``, no ``loan_pp``,
no ``withdrawals`` and no ``claims_lapse`` column**. Those are structural absences, not
switched-off options, and :func:`check_no_capital` asserts the consequence at every
``t``: the only payments the model can make are an annuity instalment, a
*Rentengarantiezeit* continuation and a survivor's single premium.

The mirror error is subtler than importing a surrender column, and it is worth naming:
computing a *Rückkaufswert* internally "for reference" and then flooring the
*Deckungskapital* at it. :func:`prem_to_av_pp` is negative in the first years of a
heavily zillmerised contract and the account is **not** floored, because there is no
*Rückkaufswert* for a floor to protect. That is why a German *Deckungskapital* starts
near zero.

.. rubric:: Two ledgers, one model point

A *Beitragsfreistellung* under § 165 VVG survives intact on this contract and is its only
behavioural exit. It stops the premium and moves the policy to the premium-free cohort,
where its *Deckungskapital* is still credited, still pays the *Stückkosten* and the
reserve charge, stops paying the premium charge and the *Zillmerung* instalment, and
still converts at *Rentenbeginn*. It does not end the contract, release any value, change
the *Rentenbeginn* or release any of the § 10 constraints.

The model therefore carries :func:`pols_paying` and :func:`pols_paidup` and their two
account blocks, and

    ``pols_if(t + 1) = pols_if(t) x (1 - mort_rate_mth(t))``

with ``bf_rate`` absent from the identity. :func:`check_pols_roll_fwd` asserts both that
the two ledgers sum to :func:`pols_if` and that :func:`pols_if` decrements on mortality
alone. A model point opens either **entirely** premium-paying or **entirely**
premium-free (``paidup_at_init``); a part-paid-up book is two model points, because
averaging the two cohorts' reserves is the third pitfall.  Model points 6 and 14 are one:
the paying and the premium-free cohort of a 2009 contract at the valuation date.

No *Wiederinkraftsetzung* is modelled: the premium-free block is absorbing, which is
conservative on premium income and is a standardization rather than a contract fact.

.. rubric:: The declared rate is the total credited rate

``cred_rate(k) = max(rechnungszins, decl_rate(k))``, a maximum and not a sum. A German
*laufende Verzinsung* is quoted as the **total** rate credited to the *Deckungskapital*,
already including the contract's *Rechnungszins*; adding the declared rate on top of the
guarantee is the sixth pitfall. The guarantee is a cohort fact fixed at conclusion and
carried on the model point as ``rechnungszins``, so a book spanning the 2,75 % vintage of 2006
and the 1,00 % vintage of 2025 has both branches of the ``max`` live at once — model
point 8 credits its guarantee in every year while the anchor credits the declared path in
every year.

The reserve charge γ is netted inside the same step,
``(1 + cred_rate(k) - charge_admin_av_ann)``, and the *Stückkosten* are taken before it. γ,
β, the *Stückkosten* and the *Zillmerung* instalment are **deductions from the
policyholder's account** — insurer income — and the insurer's own outgo is the acquisition
expense, the commission, the maintenance expense and the annuity administration. Booking a
charge as both is the fourth pitfall, and it is why :func:`expenses` is invariant to
``charge_admin_prem_inst``, ``charge_admin_av_ann`` and ``charge_acq_bsum_once``: those
three move :func:`net_cf` only through the smaller annuity the smaller fund buys at
*Rentenbeginn*.

.. rubric:: The conversion at Rentenbeginn

At the start of projection year ``T = k_conv()`` — equivalently at the end of month
``t_conv() - 1`` — the whole fund carried out of year ``T - 1``, grossed up by the
*Schlussüberschussanteil*, converts::

    fund_at_conv()  = av_at(T, "BEF_PREM") x (1 + terminal_bonus_rate)
                      where term_bonus_pp_init is 0; with a stated entitlement above
                      0, F + max(terminal_bonus_rate x F, term_bonus_pp_init x pols_if(t_conv()))
                      plus the participation in the valuation reserves, allotted by half at the
                      end of the accumulation phase: bwr_at_conv() = max(bwr_rate x av_at(T,
                      "BEF_PREM"), sockel_pp_init x pols_if(t_conv())), the second term only
                      where sockel_pp_init is above 0

    ann_pp(T)     = fund_at_conv() / pols_if(t_conv()) / rf_unit
                      x rentenfaktor_applied() x ann_freq

    ann_mth_pp(t)   = ann_pp(proj_year(t)) / ann_freq

There is no lump sum, no election and no notice period — this is the one date in the
contract's life at which anything happens, and nothing happens at it that the
policyholder chooses. ``av(k)`` is zero for every ``k > T``; at ``k = T`` itself the
published ``av`` is the pre-conversion fund, which is the number the annuity is struck on
and the one a reader of the worked example needs. :func:`check_conversion` inverts the
identity and is zero at every other ``k``; :func:`check_av_roll_fwd` asserts that the
account is emptied at ``T`` and stays empty.

``ann_pp`` is an **annual** amount and is nobody's payment: the *Rentenfaktor* is quoted in
euro a month, ``ann_freq = 12`` is the conversion from one to the other, and
:func:`ann_mth_pp` is the instalment that is actually paid — monthly in advance, from
``t = t_conv()``, to whoever is alive at the start of the month. The annual figure survives
as the cells the conversion and the *Überschussrente* are stated on, because both are
annual terms: the factor is applied once and the uplift compounds once a year, so the
twelve instalments of a payout year are equal and the thirteenth is ``(1 + b)`` times the
twelfth.

``rentenfaktor_applied() = max(rf_guar_pp, rentenfaktor_curr()) x
rf_option_factor()``. The ``max`` is the contract's own rule, and it means the projection
is sensitive to whichever of the two factors is higher and completely insensitive to the
other: the anchor converts at the current 31,50 € and model point 13 at its guaranteed
34,00 €. Taking the guaranteed factor when the current one is higher, or the reverse, is
the thirteenth pitfall.

**The conversion basis is not the projection basis, and that is deliberate.**
``rf_guar_pp`` was struck at inception on first-order DAV 2004 R with a prudential
margin and a conservative interest basis; the projection runs on the best estimate,
``mort_rate(t) = mort_be_factor x mort_rate_base(t)``, 1.15 times the rate of the table
factory's ``dav2004r_proxy`` on the insured's own sex; no cell forms a tariff rate from the best estimate. The first-order tariff rate of the reserve reads the table itself, on the unisex blend from the generation 2013 and on the own sex for the generations 2005, 2007 and 2012, through ``mort_tariff_unisex``.
The wedge between the two is the payout phase's *Risikoüberschuss*, and ``ann_bonus_rate``
— a *teildynamische Rente* — is the mechanism that gives it back to the annuitant.
:func:`ann_pp` at ``t_conv()`` is therefore invariant to ``mort_be_factor`` while
``claims_annuity`` is not. A model that
converted on its own best-estimate mortality would abolish the wedge and with it the
whole German payout-phase surplus mechanic, which is the eleventh pitfall.

.. rubric:: Death before Rentenbeginn pays nothing in the base design

With the survivor rider off — ``survivor_share = 0``, which is the base design and the
anchor's setting — a death in the *Aufschubphase* pays **nothing**: the reserve is
released as a mortality profit, because the entitlement is *nicht vererblich*. With the
rider on, the released reserve is payable **only where an eligible survivor exists**, and
:func:`claims` weights it by ``elig_surv_prob``.

Either way the reserve leaves the fund, which is why

    ``av_at(k + 1, "BEF_PREM") = av_at(k, "AFT_INT") x (1 - mort_rate(12 k))``

holds whether or not the rider is on — at the year's **annual** rate, which is exactly what
its twelve monthly rates compound to. That single identity is the arithmetic content of
*nicht vererblich*, and :func:`check_av_roll_fwd` asserts it. The survivor's annuity
fraction is paid for through :func:`rf_option_factor` — a reduction in the
*Rentenfaktor* — rather than by scaling the death benefit, which is how a German tariff
prices the cover.

.. rubric:: The Rentengarantiezeit is a stream, never a lump sum

A *Rentengarantiezeit* runs ``guarantee_period_y`` years **from *Rentenbeginn***, not from
each death, so every continuation ends on the same date and :func:`pols_gtd` is a
one-line recursion ending at :func:`gtd_end_t`. On this grid the window is what the
contract says it is — ``12m`` guaranteed monthly **instalments** — and a continuation
begins in the month after the death that triggered it rather than in the following year. The instalments continue **only to a
permitted survivor**, so each death contributes ``elig_surv_prob`` of a continuation and
where no eligible survivor exists the payments simply cease. They are **never
commutable**: no cash flow anywhere in this model discounts a continuation into a capital
sum. Getting either limb wrong is the fourteenth pitfall.

.. rubric:: Modules that are off in the base run

Three constructions are implemented and are inert on the anchor, so the base run
reproduces the worked example while the machinery stays visible and testable:

- **The survivor's annuity**, ``survivor_share = 0`` on the anchor, which makes
  ``claims_death`` structurally zero at every ``t``. Model points 3 and 12 switch it on.
  With it off, ``elig_surv_prob`` has no effect on any cash flow.  Where it is on, the
  reserve released per death is the **annual** ``db_pp(k)``, struck at the end of the
  *Versicherungsjahr*, so the month decides when it is released and not how much.
- **The *Rentengarantiezeit***, ``guarantee_period_y = 0`` on the anchor, which makes
  ``claims_survivor`` structurally zero and ``pols_gtd`` zero at every ``t``. Model points
  4 and 12 switch it on at 10 and 20 years.
- **The BUZ**, ``buz_prem_share = 0`` on the anchor. It is carried as a premium share and
  nothing else; model point 11 sets it to 0.49, the statutory boundary, and
  ``prem_total_pp`` is the only cells that reads it.

Both zero columns are **published rather than dropped**, because a column of zeros states
the product fact where a missing column would only hide it.

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — *laufende Beiträge* and *Zuzahlungen* in, death
benefits, annuity instalments, survivor continuations, expenses and commission out —
which is the library-wide sign. :func:`liability_cf` publishes the same stream
outgo-positive, ``liability_cf(t) = -net_cf(t)`` exactly, so a Solvency II best estimate
is ``sum v(t) x liability_cf(t)`` over whatever discount curve the valuation layer
supplies. Both are columns of :func:`result_cf`, so the identity is verifiable in the
frame rather than only in prose. Unlike ``TD_FR_S``, :func:`expenses` here does **not**
include the commission: the two are separate lines of the notes' own cash flow statement
and :func:`net_cf` subtracts each once.

The shape to expect on the monthly frame is a saw-tooth: the whole *Versicherungsjahr*'s
*Beitrag* and *Zuzahlung* fall in the first month of each projection year and nothing else
does, so that month is strongly positive and the other eleven carry a twelfth of the
maintenance expense and are slightly negative. Summed into years by
:func:`result_cf_annual` the familiar shape returns — a large new-business strain at
``k = 0``, since the *Zillmerung* instalment is an account deduction and costs the insurer
nothing but the initial commission at 2,5 % of the *Beitragssumme* and the acquisition
expense both fall at inception against a single year's contribution; then two decades of
positive accumulation-phase margin; a *Rentenbeginn* at which the fund converts and no
cash moves; and a long negative payout tail, now paid one instalment at a time.
"""

from modelx.serialize.jsonvalues import *

_formula = lambda point_id: None

_bases = [
    ".CoreProjection"
]

_allow_none = None

_spaces = []

# ---------------------------------------------------------------------------
# Cells
def horizon_age():
    """The attained age at which the projection ends: ``omega_age()``.

    The annuity is lifelong, so ``proj_len_y() = omega_age() - age(0)``, 76 on the anchor
    cell — twenty-two years of *Aufschubphase* at attained ages 45 to 66 and fifty-four
    years of *Rentenphase* at ages 67 to 120.  ``k = 0 ... proj_len_y() - 1`` indexes
    exactly the rows the annual-step model projected.

    Override reason: the annuity is lifelong, so the projection runs from the valuation
    date to the end of the mortality table, products/basisrente/technical-notes.md:80
    """
    return omega_age()


def horizon_rest_mth():
    """The months of a policy year begun at which the frame ends: 0.

    Override reason: the horizon is an age, reached on a policy anniversary, not the policy
    term, so no months of a year begun follow it, docs/core.md
    """
    return 0


def clock_offset_mth():
    """The policy months completed at ``t = 0``, ``12 x duration_init``.

    ``t`` counts months from the valuation date, so every clock cell of the core adds the
    elapsed policy months: ``duration_mth(t) = 12 x duration_init + t``, ``k_start() = 0``,
    ``duration_y(k) = duration_init + k``, ``age_y(k) = issue_age + duration_init + k`` and
    ``calendar_year_y(k) = issue_year + duration_init + k``.  The age and the calendar year
    **step on the anniversary**, so the twelve months of a year share one annual death rate
    on the generational DAV 2004 R surface.

    Override reason: ``t`` counts months from the valuation date, not from issue, so the
    completed policy months add ``duration_init()`` years, products/basisrente/model.md:54
    """
    return 12 * duration_init()


def k_conv():
    """T: the projection year in which *Rentenbeginn* falls, on the valuation clock.

    The core's *Rentenbeginn* :func:`annuity_start_mth`, in completed policy months, less
    the months completed at ``t = 0``, in years: ``(annuity_start_mth() -
    clock_offset_mth()) // 12``.  Ahead of the annuity that is the core's
    :func:`ret_start_mth`, the policy months ``12 x (ret_age - issue_age)`` of the hook
    :func:`payout_start_mth` moved by ``ret_shift_m`` within ``ret_age_earliest`` and
    ``ret_age_latest``, so ``12 x k_conv()`` is the month in which the phase
    :func:`claim_status_mth` turns ``annuity``; on the neutral values it is ``ret_age -
    age(0)``.  On a point in payment at the valuation date it is the start
    :func:`annuity_start_mth_init`, negative.  A start ahead that falls on no policy
    anniversary raises ``ValueError`` with its month: the account converts at the start of a
    *Versicherungsjahr*.

    Override reason: the annual account converts at the core's Rentenbeginn, counted on
    the valuation clock in projection years, products/basisrente/technical-notes.md:480
    """
    m = annuity_start_mth() - clock_offset_mth()                     # noqa: F821
    if m >= 0 and m % 12 != 0:
        raise ValueError("Rentenbeginn in month " + str(m)
                         + " of the frame falls on no policy anniversary")
    return m // 12


def annuity_duration_m_init():
    """The completed months since *Rentenbeginn* at the valuation date of a point in payment.

    The column ``annuity_duration_m_init`` where it is above 0; on its neutral 0 the months
    from the core's *Rentenbeginn* :func:`ret_start_mth`, the policy months at ``ret_age``,
    to the valuation date, ``duration_m_init() - ret_start_mth()``, not below 0: the months
    the point has been in payment, from which the core places its *Rentenbeginn*
    (:func:`annuity_start_mth_init`) and derives the rest of the *Rentengarantiezeit*
    (:func:`guarantee_m_left`, ``guarantee_m_left_init`` -1).  Point 8, in payment since
    age 65, states 0 and has been paid for 48 months.

    Override reason: a point in payment states its Rentenbeginn through ret_age, the months
    in payment derived from the duration where the column is 0,
    products/basisrente/technical-notes.md:448
    """
    stated = int(model_point()["annuity_duration_m_init"])
    if stated > 0:
        return stated
    if not has_ret_start():                                          # noqa: F821
        return 0
    return max(0, duration_m_init() - ret_start_mth())               # noqa: F821


def guarantee_period_y():
    """The *Rentengarantiezeit* in whole years from *Rentenbeginn*; 0 = none.

    ``guarantee_period_m() // 12``, the years of the core's :func:`guarantee_period_m`, the
    model point's period in months: the ledger :func:`pols_gtd`, its end
    :func:`gtd_end_t` and the key of *option_table.csv* count in years.  A period that is
    no whole number of years is rounded down, a period below twelve months to none.
    """
    return guarantee_period_m() // 12


def gtd_end_t():
    """The last projection **month** in which a *Rentengarantiezeit* continuation is payable.

    The core's end of the guarantee :func:`guarantee_end_mth`, the first policy month outside
    it, on the valuation clock, less one: ``guarantee_end_mth() - clock_offset_mth() - 1``.
    The guarantee runs from *Rentenbeginn*, **not** from each death, so every continuation
    ends on the same date and :func:`pols_gtd` is zero from ``gtd_end_t() + 1`` onwards
    however late the death that started it.  Ahead of the annuity that is ``t_conv() +
    guarantee_period_m() - 1``; on a point in payment at the valuation date the core counts
    the rest of the guarantee from its *Rentenbeginn*, ``guarantee_m_left()`` months from
    the valuation date (``guarantee_m_left_init``, on its neutral -1 the period less the
    months in payment).  Zero-length where the period is 0, in which case :func:`pols_gtd`
    is zero everywhere.

    On the monthly grid the window is what the contract says it is — ``12m`` guaranteed
    monthly **instalments** — where the annual grid could only offer ``m`` payments of a
    whole year's annuity each.
    """
    return guarantee_end_mth() - clock_offset_mth() - 1              # noqa: F821


def beitragssumme():
    """S: the contract's *Beitragssumme* at inception, per policy.

    The sum of the contractual *laufende Beiträge* over the whole premium term
    **including** the *Beitragsdynamik* and **excluding** *Zuzahlungen* and the
    *Ratenzahlungszuschlag*::

        S = sum_{u=0}^{m-1} prem_gross_level_pp x (1 + dyn_rate)^dyn_steps(u),   m = ret_age - issue_age

    and simply ``prem_gross_level_pp`` for a single premium.  Excluding *Zuzahlungen* is the
    conservative reading of a question no retrieved source settles, and it matters twice:
    S is the base of the 25 ‰ *Höchstzillmersatz* cap on the acquisition charge written
    into the account, and it is the base of the initial commission.  On a long-dated
    contract with a *Dynamik* the cap binds in euro terms far above what the same
    percentage would allow on a short one.

    Struck once, at inception, from the *contract's* own terms — not from the projection —
    so an in-force model point carries the same S it was written with.  The premium of
    policy year ``u + 1`` is the core's ``prem_gross_level_pp_mth`` at the start of that
    year, the month ``12 u - clock_offset_mth()`` of the frame, so a change of the premium
    agreed from an event month on (the core's hook ``prem_gross_level_pp_changes``) enters
    the sum from the policy year it acts in; the single premium is read at conclusion, the
    month ``-clock_offset_mth()``.  The column ``prem_gross_level_pp`` where none is agreed.

    Override reason: the premiums escalate with the *Beitragsdynamik*, so the sum runs over
    the schedule, not a level premium times the years, products/basisrente/technical-notes.md:686
    """
    dyn = float(model_point()["dyn_rate"])
    if prem_form() == "single":
        return prem_gross_level_pp_mth(-clock_offset_mth())          # noqa: F821
    m = ret_age() - issue_age()
    return sum(prem_gross_level_pp_mth(12 * u - clock_offset_mth())   # noqa: F821
               * (1.0 + dyn) ** dyn_steps(u) for u in range(max(m, 0)))


def prem_gross_pp(k):
    """The contractual *laufender Beitrag* in year k, before the *Ratenzahlungszuschlag*.

    ``prem_gross_level_pp x (1 + dyn_rate)^dyn_steps(duration_y(k))`` on the ``regular`` form:
    the *Beitragsdynamik* compounds on the base premium from **inception**, so it is keyed to
    the policy duration and not to the projection year, and it stops at the agreed end
    ``dyn_end_m`` through the cell :func:`dyn_steps`.  For ``prem_form = "single"`` it is
    the *Einmalbeitrag* itself, which carries no *Dynamik*.

    The premium is the core's ``prem_gross_level_pp_mth(12 k)``, the annual premium in the
    first month of year k, the anniversary on this clock: the column
    ``prem_gross_level_pp`` where no change is agreed, the value of a change agreed in the
    core's hook ``prem_gross_level_pp_changes`` from the year it acts in.

    This is the contractual amount and carries no end of the premium term: whether a
    premium falls due in year k is :func:`prem_due` alone.  What is actually charged is
    :func:`prem_pp`, which applies phi where one is due.
    """
    if prem_form() == "single":
        return prem_gross_level_pp_mth(12 * k)                       # noqa: F821
    return (prem_gross_level_pp_mth(12 * k)                          # noqa: F821
            * (1.0 + float(model_point()["dyn_rate"])) ** dyn_steps(duration_y(k)))


def dyn_steps(y):
    """The number of *Beitragsdynamik* increases the premium has had by policy year ``y``: 0 in
    the first year, ``y`` where the indexation never ends.

    ``y`` where ``dyn_end_m()`` is 0, else ``min(y, (dyn_end_m() - 1) // 12)``. The increase at
    the start of policy year j (j from 1) falls in policy month ``12 j + 1`` and takes effect
    where that month does not lie after the agreed end ``dyn_end_m()``, so the last increase is
    the one of policy year ``(dyn_end_m() - 1) // 12``; after it the premium keeps the level of
    that increase. The end is a policy month and not an event: no ``event_acts`` test and no
    valuation date is read, so an end before the valuation date holds in the same way. The
    exponent of :func:`prem_gross_pp` and of :func:`beitragssumme` takes this cell. On every
    point with ``dyn_end_m`` 0 the value is ``y``, and where ``dyn_rate`` is 0 the factor is 1
    whatever the count, so nothing changes and no error is raised. The *Zuzahlung*,
    :func:`zuz_pp`, carries no *Dynamik* and is not read through this cell.
    """
    end = dyn_end_m()                                                # noqa: F821
    if end == 0:
        return y
    return min(y, (end - 1) // 12)


def prem_freq_changes():
    """The agreed change of the premium payment frequency: ``((change_m(), prem_freq_next()),)``
    from the policy month ``change_m()`` on; ``()``, none, where ``prem_freq_next()`` is ``-``
    or ``change_m()`` is 0.

    From the model point's ``change_m`` and ``prem_freq_next`` columns. The pair is read by
    :func:`prem_freq_mth`, whose month cells :func:`prem_freq_load_mth` and
    :func:`instalments_mth` carry the new frequency; :func:`prem_pp` reads the loading of the
    first month of each projection year, so the year that begins in or after the change
    month takes the new *Ratenzahlungszuschlag*. The premium stays one payment a year
    (:func:`prem_due`), and the *Zuzahlung* carries no loading. Whether the change month lies
    before the valuation date is the core's :func:`event_value`, not this cell's.

    Override reason: the contract changes its payment frequency from an agreed policy month
    on, the pair of its event columns, docs/core.md, "The agreed events", rule 4;
    products/basisrente/technical-notes.md
    """
    if prem_freq_next() == "-" or change_m() == 0:                   # noqa: F821
        return ()
    return ((change_m(), prem_freq_next()),)                         # noqa: F821


def prem_gross_level_pp_changes():
    """The agreed change of the level annual gross premium: ``((prem_adj_m(),
    prem_adj_factor_agreed() x prem_gross_level_pp()),)`` from the policy month ``prem_adj_m()``
    on; ``()``, none, where ``prem_adj_m()`` is 0.

    From the model point's ``prem_adj_m`` and ``prem_adj_factor`` columns: the contract pays
    the agreed premium times the factor from that policy month on. The pair is read by the
    core's :func:`prem_gross_level_pp_mth`, which :func:`prem_gross_pp` reads at ``12 k``, so
    the year that begins in or after the adjustment month takes the adjusted premium; the
    *Beitragssumme* takes it from the policy year it acts in, and the *Abschlusskosten* and the
    commission on the *Beitragssumme* follow. The *Zuzahlung* is unchanged. No change is
    agreed on a single premium, whose premium is paid once at inception, nor on a paid-up
    contract, which pays no premium. Whether the adjustment month lies before the valuation
    date is the core's :func:`event_value`, not this cell's.

    Override reason: the contract adjusts its premium by an agreed factor from an event month
    on, the pair of its event columns, docs/core.md, "The agreed events", rule 4;
    products/basisrente/technical-notes.md
    """
    if prem_adj_m() == 0 or prem_form() == "single" or prem_status() == "paid_up":  # noqa: F821
        return ()
    return ((prem_adj_m(), prem_adj_factor_agreed() * prem_gross_level_pp()),)      # noqa: F821


def prem_pp(k):
    """P(k): the *laufender Beitrag* paid per premium-paying policy in year k.

    The agreed premium of the year, ``prem_gross_pp(k) x prem_freq_load_mth(12 k)``, the
    core's *Ratenzahlungszuschlag* of the frequency in force in the first month of the year,
    ``prem_freq_mth(12 k)``, times the core's ``prem_flow_share_y(k)``, the share of the
    year's instalments due in a month in which the premium flows, plus the back payment of
    the year, :func:`prem_back_paid_pp`; taken at the **start** of the year (annual in
    advance; a fractionated mode changes the amount through the *Ratenzahlungszuschlag*,
    not the grid).  The agreed premium is zero in a year whose first month :func:`prem_due`
    does not make a premium payable — premiums stop at *Rentenbeginn*, a single premium is
    paid once.  The share is 0 on a model point that opens *beitragsfrei*, whose whole
    cohort is in :func:`pols_paidup` anyway, and in another state that holds over the year,
    1 where the premium flows all year; a deferral or a pause takes the instalments of its
    months out of the year's premium (nine twelfths of a monthly payer's year for three
    months, the whole year of an annual payer where it holds in the first month).  The year
    begun at the valuation date keeps the state of its first month: its premium stands in
    the opening account.  Every cell that hangs on the paid premium (the account
    :func:`prem_to_av_pp`, the running acquisition charge :func:`acq_run_pp`,
    :func:`prem_inst_pp` and with it ``premiums`` and the renewal commission) reads this
    cell; the *Beitragssumme* and :func:`prem_gross_pp` are the agreed premium.  Letting
    premiums run past *Rentenbeginn* is the seventh pitfall.

    A dying policy has already paid the year's premium, because deaths fall at the end of
    the year: :func:`premiums` is weighted by the **opening** :func:`pols_paying` and is
    not further multiplied by ``(1 - mort_rate)``.
    """
    paid = 0.0
    if prem_due(12 * k):
        sched = prem_gross_pp(k) * prem_freq_load_mth(12 * k)        # noqa: F821
        paid = sched * prem_flow_share_y(k) if sched != 0.0 else 0.0  # noqa: F821
    return paid + prem_back_paid_pp(k)


def prem_back_paid_pp(k):
    """The amount per policy paid in year k as *Beitrag* beside the premium of the year: the
    deferred instalments paid back; 0.0.

    The place of a back payment of a *Stundung*: :func:`prem_pp` adds it to the paid premium
    of the year, so the account :func:`prem_to_av_pp`, the charges on the premium
    (``charge_admin_prem_inst``, :func:`acq_run_pp`), :func:`prem_inst_pp` and with it
    ``premiums`` and the renewal commission take it, at the first month of the projection
    year.  The form pays nothing back; what is paid back in which year, with which interest
    (``deferred_prem_pp_init``, ``deferral_interest``, ``deferral_instalments_left``) is a
    rule's, which overrides this cell.
    """
    return 0.0


def zuz_take_up(k):
    """The *Zuzahlung* utilisation rate in year k, from *behaviour_table.csv*.

    Looked up at ``dur = policy_year_y(k)``, the policy year: 0.70 at policy years 1–5,
    0.85 at 6–15, 0.90 at 16+ **[std]**, clamped to the last row beyond the table.

    A *utilisation rate*, not a contract term.  The contribution the *Höchstbetrag* makes
    possible is paid out of a profit not known until the year end, so whether it is paid
    at all is behavioural; a model that treats the *Zuzahlung* as contractual has quietly
    set this to 1.0.  Nothing in the delib corpus supports any level.
    """
    key = model_point()["beh_table_id"]
    d = min(policy_year_y(k), data.behaviour_table_durs()[key])      # noqa: F821
    table = data.behaviour_table_dict_of(                            # noqa: F821
        table_generation(data.behaviour_table_generations()))        # noqa: F821
    return float(table["zuz_take_up"][(key, max(d, 1))])


def prem_status():
    """The premium side of the contract's state at the valuation date: ``paid_up`` where the
    model point opens *beitragsfrei*, ``paidup_at_init = 1``, else its ``prem_status``.

    The class column ``paidup_at_init`` says what ``prem_status = paid_up`` says, and both
    stand on the points that open paid-up; the core's state of a month, ``prem_status_mth``,
    carries it over the frame, and :func:`pols_paying`, :func:`pols_paidup`, :func:`prem_pp`,
    :func:`zuz_pp`, :func:`alpha_amort_pp`, :func:`av_pp` and :func:`av_pu_at` ask it.

    Override reason: the class column ``paidup_at_init`` states the paid-up state at the
    valuation date beside the common column, products/basisrente/technical-notes.md:181
    """
    if int(model_point()["paidup_at_init"]) == 1:
        return "paid_up"
    return str(model_point()["prem_status"])


def zuzahlung_end_m():
    """The last policy month with a *Zuzahlung*, counted from 1; 0 = no *Zuzahlung* runs.

    From the model point's ``zuzahlung_end_m`` column.  The formulas count the end in
    elapsed policy years, :func:`zuzahlung_end_dur`.
    """
    return int(model_point()["zuzahlung_end_m"])


def zuzahlung_end_dur():
    """The policy duration in years at which the *Zuzahlung* stops.

    ``zuzahlung_end_m() // 12``: the *Zuzahlung* is paid while ``duration_y(k)`` is below
    it, through policy year ``zuzahlung_end_dur``, whose last month is ``12 x
    zuzahlung_end_dur``.  A last month that does not close a policy year is rounded down to
    the end of the year before.
    """
    return zuzahlung_end_m() // 12


def zuz_pp(k):
    """Z(k): the *Zuzahlung* paid per premium-paying policy in year k.

    ``zuzahlung_pp x zuz_take_up(k)``, taken at the start of the year alongside the
    *laufender Beitrag* and carrying **no** *Ratenzahlungszuschlag*.  Zero from
    *Rentenbeginn*, where the first month of the year is no month of the deferment
    (:func:`in_deferment`), zero once ``duration_y(k) >= zuzahlung_end_dur()``, and zero on a
    model point that opens *beitragsfrei*.  The *Zuzahlung* is not bounded by the premium
    term: its end is :func:`zuzahlung_end_dur` and *Rentenbeginn*, not :func:`prem_due`, so a
    single-premium contract may top up in any year of its *Aufschubphase*.

    The *Zuzahlung* is the product's signature premium form — a self-employed buyer tops
    the contract up out of a good year — and a distinct premium form on a distinct charge
    basis, carrying ``charge_acq_sp_once`` instead of a share of the *Zillmerung*.  It is
    collected with the *laufender Beitrag*, so :func:`prem_inst_pp` and with it the
    ``premiums`` column hold both; setting ``zuz_take_up`` to zero — which removes about
    two fifths of the anchor's contribution stream — is the variant that shows its size.

    The state of the months: the *Zuzahlung* is no instalment of the *laufender Beitrag*.
    It is one payment of the year, carries no *Ratenzahlungszuschlag* and is not split by
    the frequency, and it falls in the first month of the projection year, the month
    :func:`prem_inst_pp` collects it in.  So it asks the state of that month alone, the
    core's ``prem_flows(12 k)``, not ``prem_flow_share_y(k)``: it is paid whole where the
    premium flows in the first month of the year and not at all where a deferral, a pause
    or a paid-up state stops it there, whatever the other eleven months hold.
    """
    if k < 0 or k >= proj_len_y() or not in_deferment(12 * k):      # noqa: F821
        return 0.0
    if not prem_flows(12 * k):                                       # noqa: F821
        return 0.0
    if duration_y(k) >= zuzahlung_end_dur():
        return 0.0
    return float(model_point()["zuzahlung_pp"]) * zuz_take_up(k)


def prem_total_pp(k):
    """The **total** contribution the policyholder pays in year k, including the BUZ.

    ``(prem_pp(k) + zuz_pp(k)) / (1 - buz_prem_share)``.  A **reporting cells that enters
    no cash flow**: it appears in no :func:`result_cf` column and in :func:`net_cf` at no
    ``k``.  ``prem_gross_level_pp`` is the *old-age* contribution; the BUZ premium buys a cover
    this model does not project, and its disability mechanics belong to ``BU_DE_S``.

    ``buz_prem_share < 0.50`` is the statutory invariant — the supplementary covers
    together must stay strictly below half the total contribution or the whole
    contribution loses its *Sonderausgabenabzug* — and model point 11 sits at 0.49, the
    boundary.  Modelling the BUZ as premium income with no benefit is the seventeenth
    pitfall.
    """
    return (prem_pp(k) + zuz_pp(k)) / (1.0 - float(model_point()["buz_prem_share"]))


def alpha_rate(purpose):
    """The *Zillmersatz* ``charge_acq_bsum_once`` of the cost group, from *charge_table.csv*.

    :func:`zillmer_amount`, the zillmerised acquisition charge written into the account, is
    ``charge_acq_bsum_once x beitragssumme()``.  The *Höchstzillmersatz* caps it at **25 ‰
    of the *Beitragssumme*** for business written from 1 January 2015, reduced from 40 ‰ by
    the LVRG; the two cost groups of *charge_table.csv* carry the two rates, keyed by the
    model point's ``cost_group``, and the in-force pre-2015 model points take the older one.

    This is a **deduction from the policyholder's *Deckungskapital***, hence insurer
    income — not an expense.  The insurer's own acquisition outgo is ``expense_acq_pp_once``
    plus the initial commission, and the German design is precisely that what the insurer
    pays out is sized to what it may write into the reserve.

    The charge is a term of the account, the same for every purpose: ``purpose`` names the
    set the core's :func:`zillmer_amount` reads, and no set of a purpose replaces a charge
    (``docs/core.md``, "The calculation bases per purpose").

    Tariff feature (``docs/core.md``, "The tariff features"): on a *Nettotarif* the rate is
    0 on every sales channel: no one-off acquisition charge on the *Beitragssumme*, no
    *Zillmerung* and no instalment. On a ``makler`` point that is not a *Nettotarif*, the
    rate is the tariff's own ``charge_acq_makler_bsum_once``, 40 ‰ of the *Beitragssumme* in
    every cost group, read through ``param``; the ``standard`` point keeps the cost group's
    rate. On a ``direkt`` point that is not a *Nettotarif* there is no one-off acquisition
    charge on the *Beitragssumme* either: the rate is 0, and the running charge
    :func:`acq_run_pp` takes its place. The *Zuzahlung* charge :func:`alpha_zuz_pp` is no
    part of it.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if sales_channel() == "makler":                                  # noqa: F821
        return param("charge_acq_makler_bsum_once")                  # noqa: F821
    if sales_channel() == "direkt":                                  # noqa: F821
        return 0.0
    table = data.charge_table_dict_of(                               # noqa: F821
        table_generation(data.charge_table_generations()))           # noqa: F821
    return float(table["charge_acq_bsum_once"][
        model_point()["cost_group"]])


def acq_open_pp_init():
    """The open acquisition cost per policy at the valuation date, in euros: the column
    ``acq_open_pp_init`` of the model point.

    Zero on every shipped point. Above 0 it replaces the instalments the duration would derive
    in :func:`alpha_amort_pp`, the open balance repaid from the account from ``t_start()``.
    """
    return float(model_point()["acq_open_pp_init"])                  # noqa: F821


def acq_m_left_init():
    """The months over which :func:`acq_open_pp_init` is still repaid, counted from ``t_start()``,
    whole months from the column ``acq_m_left_init``.

    Zero where there is no open balance. A positive :func:`acq_open_pp_init` needs a positive
    number of months; :func:`alpha_amort_pp` raises a ``ValueError`` naming both columns
    otherwise.
    """
    return int(model_point()["acq_m_left_init"])                     # noqa: F821


def acq_open_amort_pp(k):
    """The open acquisition cost repaid in projection year k, per policy.

    The balance is repaid in equal monthly parts ``acq_open_pp_init() / acq_m_left_init()``, the
    first in month ``t_start()`` and the last in month ``t_start() + acq_m_left_init() - 1``. The
    rate of year ``k`` is the sum of the parts whose months fall into the year's twelve months
    ``12 k … 12 k + 11``, so a year carries the count of its months times the part. Nothing is
    carried forward: the rest of the balance at *Rentenbeginn* is dropped there, as
    :func:`alpha_amort_pp` stops at ``k_conv()``. Zero where there is no open balance.

    Raises ``ValueError`` where the balance is above 0 and ``acq_m_left_init`` is 0.
    """
    open_pp = acq_open_pp_init()                                     # noqa: F821
    if open_pp <= 0.0:
        return 0.0
    n = acq_m_left_init()                                            # noqa: F821
    if n <= 0:
        raise ValueError("acq_open_pp_init above 0 needs acq_m_left_init above 0")
    first = max(12 * k, t_start())                                   # noqa: F821
    last = min(12 * k + 11, t_start() + n - 1)                       # noqa: F821
    return open_pp / n * max(0, last - first + 1)


def alpha_amort_pp(k):
    """alpha(k): the acquisition instalment struck against the account in year k.

    ``zillmer_amount() / acq_spread_years`` in equal instalments over the contract's first
    ``acq_spread_years = 5`` years of *Aufschubphase* — **of the contract**, not of the
    projection — and zero thereafter.  An in-force model point past duration 5 therefore
    sees none of it at any ``k``: model point 6, at ``duration_init = 18``, sees zero
    throughout.  A single-premium contract runs the same five instalments, so the total
    written into its account is the same 25 ‰ of the *Beitragssumme* and the debit simply
    outlives the one premium that paid for it.

    Charging the whole *Zillmerung* in year one is the fifth pitfall.  On the anchor cell
    the instalment is equal at ``k = 0 ... 4``, zero from ``k = 5``, and the five sum to
    ``charge_acq_bsum_once x beitragssumme()`` exactly.

    Where the model point carries an open acquisition cost (:func:`acq_open_pp_init` above 0)
    the open balance replaces the derived instalments: the instalment is
    :func:`acq_open_amort_pp` in every year, the same account deduction, from ``t_start()`` to
    the end of the balance or to *Rentenbeginn*, whichever is earlier. It ends with the
    *Beitragsfreistellung*, since a paid-up point strikes none. A point with an open balance
    and :func:`acq_m_left_init` = 0 is rejected here with a ``ValueError`` naming both columns,
    whatever the year.  It asks the paid-up state of the valuation month, not whether the
    premium of a month flows: the instalment is struck on the *Beitragssumme* of the contract
    as written, not on the paid premium, so a deferral or a pause leaves it as it is.

    Whether the AltZertG's five-year spreading of acquisition and distribution costs
    reaches *Basisrentenverträge* at all was not established; the five years here are the
    LVRG-era German market shape and are **[std]**.
    """
    if acq_open_pp_init() > 0.0 and acq_m_left_init() <= 0:         # noqa: F821
        raise ValueError("acq_open_pp_init above 0 needs acq_m_left_init above 0")
    if k < 0 or k >= k_conv() or k >= proj_len_y():
        return 0.0
    if is_prem_paid_up(t_start()):                                   # noqa: F821
        return 0.0
    if acq_open_pp_init() > 0.0:                                     # noqa: F821
        return acq_open_amort_pp(k)
    if duration_y(k) >= param("acq_spread_years"):                     # noqa: F821
        return 0.0
    return zillmer_amount("res") / param("acq_spread_years")              # noqa: F821


def alpha_zuz_pp(k):
    """alpha_z(k): the acquisition charge on the year's *Zuzahlung*, per paying policy.

    ``charge_acq_sp_once x zuz_pp(k)``, charged in the year the *Zuzahlung* is paid **[std]**.
    A *Zuzahlung* is not part of the *Beitragssumme* and so carries no share of the
    *Zillmerung*; it carries its own single charge instead, which is the normal German
    treatment of a top-up.  Zero where no *Zuzahlung* is paid.

    Tariff feature (``docs/core.md``, "The tariff features"): zero on a *Nettotarif* on every
    sales channel, which charges no acquisition cost on a *Zuzahlung* either.
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    return param("charge_acq_sp_once") * zuz_pp(k)                   # noqa: F821


def acq_run_pp(k):
    """The running acquisition charge of a *direkt* contract, per paying policy, in year k.

    ``acq_run_prem_direkt x P(k)``: 2,5 % of each *laufender Beitrag* over the whole premium
    term, ``acq_run_prem_direkt`` of *param_tariff_type.csv* **[std]**. It is struck on the
    *Beitrag* alone, not on the *Zuzahlung*, which keeps its own charge :func:`alpha_zuz_pp`,
    and it is taken from the account in the same way as the premium charge β of
    :func:`prem_to_av_pp`: a deduction from the policyholder's *Deckungskapital*, insurer
    income, not an expense. Zero where no premium is paid, so it ends with the premium term
    and with a *Beitragsfreistellung*.

    Tariff feature (``docs/core.md``, "The tariff features"): only on a ``direkt`` point that
    is not a *Nettotarif*; on every other point the function is zero, and no error is raised.
    The one-off rate of the *Beitragssumme* is zero on the same point (:func:`alpha_rate`),
    and the insurer's own acquisition expense :func:`expenses_acq` is unchanged.
    """
    if sales_channel() != "direkt" or is_net_tariff():               # noqa: F821
        return 0.0
    return param("acq_run_prem_direkt") * prem_pp(k)                 # noqa: F821


def inflation_years(t):
    """The years of expense inflation in month t, ``proj_year(t)``: from the valuation date.

    The core's :func:`inflation_factor` is then ``(1 + expense_infl)^k`` in projection year
    ``k``, stepping on the anniversary; ``inflation_factor(12 k)`` is the factor of year ``k``.

    Override reason: the expense inflation compounds over the projection years ``k``,
    products/basisrente/technical-notes.md:864
    """
    return proj_year(t)                                              # noqa: F821


def unit_cost_pp(k):
    """u(k): the *Stückkosten* charged to the account in year k, per policy.

    ``charge_admin_pp_ann x (1 + expense_infl)^k`` **[std]** — 36,00 € inflating at 2,0 %
    a year.  Charged to **both** blocks: a premium-free policy keeps paying the
    *Stückkosten* and the reserve charge and stops paying beta and the *Zillmerung*
    instalment, which is the whole economic content of a *Beitragsfreistellung*.

    An account deduction, not an expense.  The insurer's own maintenance outgo is
    ``expense_admin_pp_ann`` and is a separate line of :func:`expenses`.
    """
    return param("charge_admin_pp_ann") * inflation_factor(12 * k)       # noqa: F821


def prem_to_av_pp(k):
    """N(k): the premium credited to the account in year k, after all four charges.

    ``(P(k) + Z(k)) x (1 - charge_admin_prem_inst) - alpha_amort_pp(k) - alpha_zuz_pp(k) -
    unit_cost_pp(k) - acq_run_pp(k)``, the last term the running acquisition charge of a
    *direkt* point, zero on every other point (:func:`acq_run_pp`).

    **N(k) may be negative** in the first years of a heavily zillmerised contract, and it
    is **not floored**: there is no *Rückkaufswert* on this product for a floor to protect,
    and flooring the account at an internally computed surrender value would change the
    early years even though nothing is ever paid.  That a German *Deckungskapital* starts
    near zero is a consequence of this line and not a modelling artefact.

    Zero from ``k = k_conv()``: there is no account in the *Rentenphase*.
    """
    if k < 0 or k >= k_conv() or k >= proj_len_y():
        return 0.0
    beta = param("charge_admin_prem_inst")                           # noqa: F821
    return ((prem_pp(k) + zuz_pp(k)) * (1.0 - beta)
            - alpha_amort_pp(k) - alpha_zuz_pp(k) - unit_cost_pp(k) - acq_run_pp(k))


def prem_due(t):
    """True in the month the year's *Beitrag* falls due.

    ``t % 12 == 0``, the first month of a projection year, in a projected year of the
    deferment, the core's phase of the month no state of the payout (:func:`in_deferment`,
    the call phase included); on the ``single`` form in the first
    year alone, and only on new business, ``is_new_business()``: the *Einmalbeitrag* is paid
    once, at inception.  This cell is the only source of a zero for the end of the premium term:
    :func:`prem_pp` reads it at ``12 k``, the first month of its year, and tests neither
    *Rentenbeginn* nor the single payment itself.  The *Zuzahlung* is not bounded by the
    premium term and does not read this cell: :func:`zuz_pp` ends with
    ``zuzahlung_end_dur`` and *Rentenbeginn*, and its month is the first of a projection
    year, which :func:`prem_inst_pp` tests itself.

    The whole *Versicherungsjahr*'s contribution is taken in the **first month** of the
    projection year, with the *Zuzahlung* beside it.  The *Ratenzahlungszuschlag* is the
    reason a fractionated mode needs no finer grid than this: a German tariff prices
    half-yearly, quarterly and monthly payment by **loading the amount**, not by moving the
    *Versicherungsperiode*, so :func:`prem_freq_load` changes what is paid and this cells
    changes nothing.  The account is a *Deckungskapital* struck per *Versicherungsjahr* and
    is credited the same annual contribution whatever the mode.
    """
    if t % 12 != 0:
        return False
    k = proj_year(t)
    if k < 0 or k >= proj_len_y() or not in_deferment(t):            # noqa: F821
        return False
    if prem_form() == "single":
        return k == 0 and is_new_business()
    return True


def prem_inst_pp(t):
    """P(k) + Z(k): the money collected per paying policy in month t, or zero.

    ``prem_pp(k) + zuz_pp(k)`` at ``k = proj_year(t)`` in the first month of a projection
    year, ``t % 12 == 0``, and zero in the other eleven: the *laufender Beitrag*, zero
    where :func:`prem_due` makes none payable, and, beside it, the *Zuzahlung*, whose month
    is the first of the year and not :func:`prem_due` (a single-premium contract tops up
    after its one premium).  The *Zuzahlung* is a single payment that carries no
    *Ratenzahlungszuschlag* precisely because it is not fractionated.  The core's :func:`premiums` weights it by :func:`pols_prem`,
    the premium-paying ledger, so the ``premiums`` column is the money collected, as in
    every product (docs/core.md, "Contract data and charges").  Because the count at the
    start of a projection year is the annual-step model's own ``pols_paying(k)``, the
    column sums over a year to that model's premium and *Zuzahlung* income.

    Override reason: the year's premium ``prem_pp(proj_year(t))`` and *Zuzahlung* fall due
    whole in the first month of the projection year, products/basisrente/model.md:230
    """
    if t % 12 != 0:
        return 0.0
    k = proj_year(t)
    return prem_pp(k) + zuz_pp(k)


def pols_prem(t):
    """The weight on the premium: the **premium-paying** ledger ``pols_paying(t)``.

    The **opening** count: the premium falls at the start of the year and the year's deaths
    after it, so a policy that dies during the year has already paid for it.  Multiplying by
    ``(1 - mort_rate(t))`` here applies the death rule twice.

    Override reason: the premium is paid by the premium-paying cohort only, the paid-up
    cohort pays none, products/basisrente/technical-notes.md:907
    """
    return pols_paying(t)


def mort_be_factor():
    """The step from the first-order table to the best estimate, 1.15, from *param_tariff_type.csv*.

    Override reason: the best estimate is 1.15 of the first-order annuitant table, as
    RV's, a tariff parameter in *param_tariff_type.csv*, products/basisrente/technical-notes.md:575
    """
    return param("mort_be_factor")                                   # noqa: F821


def bf_rate(t):
    """f(t): the *Beitragsfreistellung* rate of the year month t falls in, **annual**.

    Read from *behaviour_table.csv* at ``dur = policy_year(t)``: 4,0 % at policy years
    1–5, 3,0 % at 6–10, 2,0 % at 11+ **[std]**, clamped to the last row beyond the table.

    **An annual rate applied once a year, not a monthly one.**  § 165 VVG lets the
    policyholder demand a *Beitragsfreistellung* "für den Schluss der laufenden
    Versicherungsperiode", and § 12 Abs. 1 VVG makes that period the *Versicherungsjahr*
    here, so the election takes effect at the anniversary and :func:`pols_freeze` is
    non-zero only in the last month of a projection year.  That is also what keeps the
    premium-paying ledger bit-identical to the annual-step model's at every anniversary.

    **This is not a lapse rate and there is no lapse decrement on this product.** § 165 VVG
    survives and is the contract's only behavioural exit, but it removes the premium, not
    the policy: the rate moves policies from :func:`pols_paying` to :func:`pols_paidup` and
    appears nowhere in :func:`pols_if`.  Treating it as a lapse is the second pitfall.

    Zero from *Rentenbeginn*, the core's phase of the month a state of the payout
    (:func:`in_deferment`) — there is no premium left to stop — zero on a single-premium
    contract for the same reason, and zero in every month the contract is not
    *beitragspflichtig*, the core's :func:`is_prem_paying`: a contract paid-up, complete or
    waived has no premium to stop.  Applied to the **survivors** of the year's death
    decrement.
    """
    if t < 0 or t >= proj_len() or not in_deferment(t):              # noqa: F821
        return 0.0
    if prem_form() == "single":
        return 0.0
    if not is_prem_paying(t):                                        # noqa: F821
        return 0.0
    key = model_point()["beh_table_id"]
    d = min(policy_year(t), data.behaviour_table_durs()[key])        # noqa: F821
    table = data.behaviour_table_dict_of(                            # noqa: F821
        table_generation(data.behaviour_table_generations()))        # noqa: F821
    return float(table["bf_rate"][(key, max(d, 1))])


def pols_paying(t):
    """l^p(t): premium-paying policies at the **start** of projection month t.

    ``pols_if_init()`` at ``t = 0`` unless the model point opens *beitragsfrei*, then

        ``l^p(t + 1) = l^p(t) x (1 - q_mth(t)) - pols_freeze(t)``

    — the month's death decrement, and, in the last month of a projection year only, the
    *Beitragsfreistellung* on its survivors.  Where the core's ``exit_other_columns()`` names
    a further exit, the ledger's exits :func:`pols_exit_paying` leave after the deaths and
    before the freeze.  The weight on :func:`premiums`, which is
    due in the first month of a year, so the count it sees is the count the annual-step
    model saw.

    A model point opens **entirely** paying or **entirely** premium-free.  A part-paid-up
    book is two model points; averaging the two cohorts is the third pitfall.
    """
    if t < 0 or t > proj_len():
        return 0.0
    if t == 0:
        return 0.0 if is_prem_paid_up(t_start()) else pols_if_init()  # noqa: F821
    left = pols_paying(t - 1) * (1.0 - mort_rate_mth(t - 1))
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_paying(t - 1)
    return left - pols_freeze(t - 1)


def pols_paidup(t):
    """l^f(t): premium-free (*beitragsfreie*) policies at the start of projection month t.

    ``l^f(t + 1) = l^f(t) x (1 - q_mth(t)) + pols_freeze(t)``, less the ledger's further exits
    :func:`pols_exit_paidup` where the core's ``exit_other_columns()`` names one.  The block is
    **absorbing**:
    no *Wiederinkraftsetzung* is modelled, because none was established, which is
    conservative on premium income and is a standardization rather than a contract fact.

    A premium-free policy is still in force, still certified, still protected and still
    converts at *Rentenbeginn*.  It keeps paying the *Stückkosten* and the reserve charge
    out of its own *Deckungskapital* and stops paying beta and the *Zillmerung* instalment.
    Both charges are annual, so the block is carried at fund level by projection **year**
    in :func:`av_pu_at` while its head count is carried here by month.
    """
    if t < 0 or t > proj_len():
        return 0.0
    if t == 0:
        return pols_if_init() if is_prem_paid_up(t_start()) else 0.0  # noqa: F821
    left = pols_paidup(t - 1) * (1.0 - mort_rate_mth(t - 1))
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_paidup(t - 1)
    return left + pols_freeze(t - 1)


def pols_if(t):
    """l(t): policies in force at the **start** of projection month t, both cohorts.

    ``pols_paying(t) + pols_paidup(t)``, and the weight on every cash flow of the same
    :func:`result_cf` row.  It obeys

        ``pols_if(t + 1) = pols_if(t) x (1 - mort_rate_mth(t))``

    with ``bf_rate`` **absent from the identity**, because a *Beitragsfreistellung* is a
    transfer between the two ledgers and not an exit.  That is the whole of what
    distinguishes this product's decrement structure from a Schicht-3 annuity's, and
    :func:`check_pols_roll_fwd` asserts it.

    ``pols_if(proj_len())`` is defined and is **zero**, because :func:`mort_rate` is 1 in
    the terminal year and :func:`mort_rate_mth` places that certainty in its last month.
    It is read by :func:`check_pols_roll_fwd` and by nothing else; :func:`result_cf` stops
    at ``t = proj_len() - 1``.

    Override reason: the count is the sum of the paying and the paid-up ledger, between
    which the *Beitragsfreistellung* moves policies,
    products/basisrente/technical-notes.md:481
    """
    return pols_paying(t) + pols_paidup(t)


def pols_if_at(t, timing):
    """The number of policies in force at a point inside projection month t.

    ``"BEF_DECR"``
        l(t), the start of the month, before any decrement; the same number as
        :func:`pols_if` and the weight on that month's cash flows.

    ``"AFT_DEATH"``
        ``l(t) x (1 - q_mth(t))``, after the month's death decrement, which falls at the
        end of the month.  In the last month of a projection year this is the population
        the *Beitragsfreistellung* is taken from.

    ``"AFT_FREEZE"``
        l(t + 1).  **Numerically identical to** ``"AFT_DEATH"``, and deliberately so: the
        freeze moves policies between :func:`pols_paying` and :func:`pols_paidup` without
        removing any, so the total is unchanged.  The two timings exist so that the
        processing order is readable in the code and so that the equality is a statement
        the model makes rather than one a reader has to reconstruct.  Where the core's
        ``exit_other_columns()`` names a further exit, its exits ``pols_exit_other(t)`` are
        subtracted: they leave after the deaths and before the freeze.

    Override reason: the timing ``"AFT_FREEZE"``, after the *Beitragsfreistellung* has moved
    policies between the paying and the paid-up cohort, stands where the core has
    ``"AFT_DECR"``, products/basisrente/technical-notes.md:484
    """
    if timing == "BEF_DECR":
        return pols_if(t)
    if timing == "AFT_DEATH":
        return pols_if(t) * (1.0 - mort_rate_mth(t))
    if timing == "AFT_FREEZE":
        if exit_other_columns():                                     # noqa: F821
            return pols_if_at(t, "AFT_DEATH") - pols_exit_other(t)   # noqa: F821
        return pols_if_at(t, "AFT_DEATH")
    raise ValueError("invalid timing")


def pols_death_paying(t):
    """Expected deaths among premium-paying policies in month t: ``l^p(t) x q_mth(t)``.

    Split from :func:`pols_death_paidup` because the two cohorts release **different**
    reserves — :func:`db_pp` per policy against :func:`db_pu_pp` — and only the split
    figure can be multiplied by the right one.  Both reserves are annual amounts, struck at
    the end of the projection year, so the twelve months of a year release the same
    per-policy sum and the year's total is the annual-step model's.
    """
    return pols_paying(t) * mort_rate_mth(t)


def pols_death_paidup(t):
    """Expected deaths among premium-free policies in month t: ``l^f(t) x q_mth(t)``."""
    return pols_paidup(t) * mort_rate_mth(t)


def pols_death(t):
    """Expected deaths in projection month t, both cohorts.

    ``pols_death_paying(t) + pols_death_paidup(t)``, equivalently ``l(t) x q_mth(t)``.  In
    the *Aufschubphase* a death pays **nothing** in the base design — the reserve is
    released as a mortality profit, because the entitlement is *nicht vererblich* — and
    with the survivor rider on it pays only where an eligible survivor exists.  In the
    *Rentenphase* the annuity simply stops with that month's instalment, and each death
    contributes ``elig_surv_prob`` of a *Rentengarantiezeit* continuation where one is
    running.

    Override reason: the deaths are summed over the two cohorts, paying and paid-up, whose
    deaths release different reserves, products/basisrente/technical-notes.md:762
    """
    return pols_death_paying(t) + pols_death_paidup(t)


def pols_freeze(t):
    """Policies going *beitragsfrei* at the end of projection month t.

    ``l^p(t) x (1 - q_mth(t)) x f(t)`` in the **last month of a projection year** and zero
    in the other eleven: the *Beitragsfreistellung* takes effect for the end of the current
    *Versicherungsperiode* (§ 165 with § 12 Abs. 1 VVG), and it is taken on the
    **survivors** of that month's death decrement, which is the processing order the notes
    set out **[std]**, and of the further exits :func:`pols_exit_paying` where the core's
    ``exit_other_columns()`` names one.  Zero in the *Rentenphase* and zero on a single-premium contract.

    Each frozen policy carries ``av_pp_at(k, "AFT_INT")`` of *Deckungskapital* with it from
    the paying block into the premium-free block, which is the term
    ``pols_freeze(12 k - 1) x av_pp_at(k - 1, "AFT_INT")`` in :func:`av_pu_at`: the freeze
    and the year's interest credit fall at the same instant, the end of the
    *Versicherungsjahr*.  Nothing leaves the fund, which is why :func:`check_av_roll_fwd`
    closes across a freeze.
    """
    if t < 0 or t >= proj_len() or not in_deferment(t):              # noqa: F821
        return 0.0
    if not is_anniv(t):
        return 0.0
    left = pols_paying(t) * (1.0 - mort_rate_mth(t))
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_paying(t)
    return left * bf_rate(t)


def pols_lapse(t):
    """The lapses of month t: none, 0.0.

    The product has no lapse decrement and no lapse table; the core's ``pols_exit_other``
    takes the further exits from the survivors of the deaths and the lapses, so it reads this
    cell, and only where ``exit_other_columns()`` names an exit.

    Override reason: there is no surrender and no lapse decrement on this product, a
    *Beitragsfreistellung* being its only behavioural exit,
    products/basisrente/technical-notes.md:481
    """
    return 0.0


def pols_exit_paying(t):
    """The further exits of month t among the premium-paying policies: ``l^p(t) x (1 -
    q_mth(t))`` times the core's ``exit_other_rate_mth(t)``.

    Taken from the ledger's survivors of the month's deaths and before the
    *Beitragsfreistellung*, read only where ``exit_other_columns()`` names an exit.  With
    :func:`pols_exit_paidup` it is the core's ``pols_exit_other(t)``, the survivors of both
    ledgers times the rate, which :func:`check_pols_roll_fwd` holds them to.
    """
    return pols_paying(t) * (1.0 - mort_rate_mth(t)) * exit_other_rate_mth(t)   # noqa: F821


def pols_exit_paidup(t):
    """The further exits of month t among the premium-free policies: ``l^f(t) x (1 -
    q_mth(t))`` times the core's ``exit_other_rate_mth(t)``; read only where
    ``exit_other_columns()`` names an exit."""
    return pols_paidup(t) * (1.0 - mort_rate_mth(t)) * exit_other_rate_mth(t)   # noqa: F821


def exit_other_surv_y(k):
    """The share of the policies of projection year k that the further exits leave in force:
    the product over its twelve months of ``1 - exit_other_rate_mth(t)``.

    The premium-free block at fund level, :func:`av_pu_at`, and the fund's roll-forward,
    :func:`check_av_roll_fwd_resid`, survive by it beside the year's mortality, the exits
    taking their *Deckungskapital* with them; read only where ``exit_other_columns()``
    names an exit.
    """
    surv = 1.0
    for t in range(12 * k, 12 * k + 12):
        surv = surv * (1.0 - exit_other_rate_mth(t))                 # noqa: F821
    return surv


def exit_other_columns():
    """The further exits of the contract: the transfer out to another certified Basisrente of
    the same person, or none.

    The entry ``("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out")`` is added
    where :func:`transfer_allowed` is 1 and :func:`event_acts` of :func:`transfer_out_m` holds.
    On the neutral values, and where the transfer is not allowed, the list is the core's, empty,
    and no cell adds a term. The exit takes the survivors of both ledgers at the end of the
    month the event names, :func:`pols_exit_paying` and :func:`pols_exit_paidup`, and its
    payment goes to the column ``transfer_out``.

    Override reason: the contract is transferred out to another certified Basisrente as the
    only exit beside death, products/basisrente/technical-notes.md, "An agreed transfer out of
    the contract"
    """
    if transfer_allowed() == 1 and event_acts(transfer_out_m()):     # noqa: F821
        return (("transfer_out", transfer_out_rate, transfer_out_pp, "transfer_out"),)  # noqa: F821
    return ()


def transfer_out_rate(t):
    """The monthly rate of the transfer out in month t: 1.0 in the month the agreed transfer
    falls, 0.0 otherwise.

    1.0 where :func:`transfer_allowed` is 1, :func:`event_falls` names month t for
    :func:`transfer_out_m` and :func:`in_deferment` holds: the whole cohort of the month leaves
    at its end, and nothing leaves from *Rentenbeginn* on. Zero on the neutral values, where
    the transfer is not allowed, where the event is past, and where it lies in the payout phase.
    """
    if transfer_allowed() == 1 and event_falls(transfer_out_m(), t) and in_deferment(t):  # noqa: F821
        return 1.0
    return 0.0


def transfer_out_pp(t):
    """The capital paid per exit in month t: the year's closing *Deckungskapital* per policy in
    force at the start of the year, ``av_at(k, "AFT_INT") / pols_if(12 k)`` at ``k =
    proj_year(t)``, in the month :func:`transfer_out_rate` names.

    The whole *Deckungskapital* of the year leaves without a deduction, both blocks at their
    closing balance; the count :func:`exit_other_payment` multiplies it by is the survivors of
    the month. Zero where :func:`transfer_out_rate` is 0.0, and where no policy is in force at
    the start of the year.
    """
    if transfer_out_rate(t) == 0.0:                                  # noqa: F821
        return 0.0
    k = proj_year(t)                                                 # noqa: F821
    in_force = pols_if(12 * k)                                       # noqa: F821
    if in_force == 0.0:
        return 0.0
    return av_at(k, "AFT_INT") / in_force                            # noqa: F821


def accounts():
    """The account the movements of the core's ``account_move_columns()`` move: ``av``, the
    *Deckungskapital*.

    Both stocks take a movement of it: the premium-paying one per policy in
    :func:`av_pp_at` and the premium-free block at fund level in :func:`av_pu_at`, the amount
    per policy times ``pols_paidup(12 k)``; at ``"AFT_PREM"`` for the timing ``start``, on
    which the year's credited rate is paid, and at ``"AFT_INT"`` for ``end``.

    Override reason: the contract keeps one account, the Deckungskapital, in two stocks,
    products/basisrente/technical-notes.md:481
    """
    return ("av",)


def accounts_open(k):
    """Whether the account takes movements in projection year k: before *Rentenbeginn*,
    ``0 <= k < k_conv()``, and inside the frame.

    From ``k_conv()`` the fund has converted into the annuity, so no movement and no payment
    of one falls there.

    Override reason: the account runs in the Aufschubphase only, the fund converting at
    Rentenbeginn, products/basisrente/technical-notes.md:494
    """
    return 0 <= k < k_conv() and k < proj_len_y()


def account_move_origin_mth():
    """The month of the frame in which period 0 of the account starts: 0.

    The account counts projection years ``k = t // 12`` from ``t = 0``, the anniversary on
    this clock, so a movement of year k falls in month ``12 k`` (``start``) or ``12 k + 11``
    (``end``).

    Override reason: ``t`` counts months from the valuation date and the account's years
    from ``t = 0``, products/basisrente/model.md:54
    """
    return 0


def account_move_pols(k, timing):
    """The count the movements of projection year k are paid on: the in-force at the start of
    the year, ``pols_if(12 k)``, at either timing.

    The account is annual and weighted at the count of the year's start (:func:`av_at`), a
    policy leaving inside the year carrying the balance struck at its end, the ``end``
    movements included.

    Override reason: the population of the annual account is pols_if(12k), the paying and
    the paid-up cohort, products/basisrente/technical-notes.md:494
    """
    return pols_if(12 * k)


def account_move_columns():
    """The movements of the contract's accounts: the core's entries of the pots and of a state
    subsidy, behind them the transfer in of capital from another provider.

    The transfer in is an entry of ``av``, the *Deckungskapital*, at the timing ``start``, in
    the column ``transfer_in`` of the frame, with no guarantee moved beside it; its amount per
    policy is :func:`transfer_in_pp`. The entry is added only where :func:`transfer_in_m` acts,
    :func:`event_acts`, and :func:`transfer_in_amount` is above 0.0. Behind it, where
    :func:`topup_m` acts and :func:`topup_amount` is above 0.0, come the agreed *Zuzahlung*,
    an entry of ``av`` in the column ``premiums`` at the timing ``start`` with its amount
    :func:`topup_pp`, and its acquisition charge, an entry without column with
    :func:`topup_cost_pp`. On the neutral values, and where the event is past, the list is
    the core's and no cell adds a term.

    Override reason: the Basisrente takes capital from another certified contract of the same
    person as a single payment into the account, products/basisrente/technical-notes.md,
    "An agreed transfer in of capital"; and an agreed *Zuzahlung* is a single payment into the
    *Deckungskapital* beside the annual one, products/basisrente/technical-notes.md,
    "An agreed Zuzahlung (`topup_m`, `topup_amount`)"
    """
    out = pot_move_columns() + subsidy_move_columns()                # noqa: F821
    if event_acts(transfer_in_m()) and transfer_in_amount() > 0.0:   # noqa: F821
        out = out + (("transfer_in", transfer_in_pp, "av", "start", "transfer_in", False),)  # noqa: F821
    if event_acts(topup_m()) and topup_amount() > 0.0:               # noqa: F821
        out = out + (("topup", topup_pp, "av", "start", "premiums", False),              # noqa: F821
                     ("topup_cost", topup_cost_pp, "av", "start", "", False))            # noqa: F821
    return out


def transfer_in_year():
    """The projection year of the account in which the transfer in is booked: the year that
    begins in the month of the event, else the next year to begin; -1 for none.

    ``(event_t(transfer_in_m()) - account_move_origin_mth() + 11) // 12`` where
    :func:`event_acts` is true; -1 where ``transfer_in_m()`` is 0 for never or the event is past.
    On the core's grid the origin is 0, so a movement in month ``12 k`` belongs to year k and
    one in any later month of year k belongs to year k + 1.
    """
    if not event_acts(transfer_in_m()):                              # noqa: F821
        return -1
    return (event_t(transfer_in_m()) - account_move_origin_mth() + 11) // 12   # noqa: F821


def transfer_in_pp(k):
    """The transfer in per policy in period k: :func:`transfer_in_amount` in the year
    :func:`transfer_in_year` names, 0.0 in every other year.

    The amount the ``start`` movement of that year carries into the account, :func:`account_move_columns`,
    which the core pays into the column ``transfer_in`` in the first month of the year on
    ``pols_if(12 k)``.

    Override reason: the amount per policy of the entry of the transfer in, the amount in its
    year and nothing in the others, products/basisrente/technical-notes.md,
    "An agreed transfer in of capital"
    """
    if k == transfer_in_year():                                      # noqa: F821
        return transfer_in_amount()                                  # noqa: F821
    return 0.0


def topup_year():
    """The projection year of the account in which the agreed *Zuzahlung* is booked: the year
    that begins in the month of the event, else the next year to begin; -1 for none.

    ``(event_t(topup_m()) - account_move_origin_mth() + 11) // 12`` where :func:`event_acts`
    is true; -1 where ``topup_m()`` is 0 for never or the event is past. On the core's grid the
    origin is 0, so a movement in month ``12 k`` belongs to year k and one in any later month
    of year k belongs to year k + 1.

    Override reason: the year of the entry of the agreed *Zuzahlung* in the annual account,
    products/basisrente/technical-notes.md, "An agreed Zuzahlung (`topup_m`, `topup_amount`)"
    """
    if not event_acts(topup_m()):                                    # noqa: F821
        return -1
    return (event_t(topup_m()) - account_move_origin_mth() + 11) // 12   # noqa: F821


def topup_pp(k):
    """The agreed *Zuzahlung* per policy in period k: :func:`topup_amount` in the year
    :func:`topup_year` names, 0.0 in every other year.

    The amount the ``start`` movement of that year carries into the *Deckungskapital*,
    :func:`account_move_columns`, which the core pays into the column ``premiums`` in the first
    month of the year on ``pols_if(12 k)``; it is no *laufender Beitrag* and carries no
    *Ratenzahlungszuschlag*.

    Override reason: the amount per policy of the entry of the agreed *Zuzahlung*, the amount in
    its year and nothing in the others, products/basisrente/technical-notes.md,
    "An agreed Zuzahlung (`topup_m`, `topup_amount`)"
    """
    if k == topup_year():                                            # noqa: F821
        return topup_amount()                                        # noqa: F821
    return 0.0


def topup_cost_pp(k):
    """The acquisition charge on the agreed *Zuzahlung* per policy in period k: the
    *Zuzahlungskosten* ``charge_acq_sp_once`` times :func:`topup_pp`, a deduction from the
    account, 0.0 on a *Nettotarif* and in every year without the *Zuzahlung*.

    The charge is taken from the account at the ``start`` movement of the year, beside the
    amount, and is no payment: its entry names no column.

    Override reason: the agreed *Zuzahlung* carries the single acquisition charge of a
    *Zuzahlung* like every other one, products/basisrente/technical-notes.md,
    "An agreed Zuzahlung (`topup_m`, `topup_amount`)"
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    return -param("charge_acq_sp_once") * topup_pp(k)                # noqa: F821


def pols_gtd_init():
    """g at the valuation date: the *Rentengarantiezeit* continuations running at the
    valuation date of a point in payment, the class column ``pols_gtd_init``, policies.

    Read by :func:`pols_gtd` at ``t = 0`` on a point in payment whose guarantee runs then,
    and nowhere else: a point ahead of its annuity has no continuation yet.
    """
    return float(model_point()["pols_gtd_init"])


def pols_gtd(t):
    """g(t): *Rentengarantiezeit* continuations running at the start of month t.

    The guarantee runs from *Rentenbeginn* to the core's end of the guarantee,
    :func:`is_guarantee_running`, so every continuation ends on the same date::

        g(t) = 0                                   outside the guarantee
        g(t) = 0                                   in the first month of the payout
        g(0) = pols_gtd_init()                     on a point in payment at the valuation date
        g(t) = g(t - 1) + pols_death(t - 1) x elig_surv_prob    inside the window

    On the monthly grid the window is ``12m`` **instalments** and a continuation starts in
    the month after the death that triggered it, rather than in the following year.  On a
    point in payment at the valuation date the window is the rest of the guarantee counted
    from its *Rentenbeginn* (:func:`gtd_end_t`), and the continuations it opens with are
    the column ``pols_gtd_init``.

    ``elig_surv_prob`` is what makes this a Schicht-1 guarantee rather than a Schicht-3
    one: the instalments continue **only to a permitted survivor** — a spouse, a registered
    partner, or a child while *Kindergeld* runs — and where none exists the payments simply
    cease.  They are also **never commutable**: :func:`claims` pays the instalment times
    g(t) as a stream and nothing anywhere discounts a continuation into a capital sum.

    Monotone non-decreasing inside the window, and exactly zero outside it.  Zero at every
    ``t`` where the period is 0, which is the base design and the anchor's setting.
    """
    if t < 0 or t > proj_len():
        return 0.0
    if not is_guarantee_running(t):                                  # noqa: F821
        return 0.0
    if t == 0 and is_payout_init():                                  # noqa: F821
        return pols_gtd_init()
    if annuity_months(t) == 0:                                       # noqa: F821
        return 0.0
    return pols_gtd(t - 1) + pols_death(t - 1) * param("elig_surv_prob")       # noqa: F821


def pols_guar_runoff(t):
    """The policies in the run-off of the guarantee in month t: the continuations
    :func:`pols_gtd`, which the core's ``claims_guarantee`` pays the guaranteed instalment.

    Override reason: a continuation runs only where a permitted survivor exists, the deaths
    in payment weighted by elig_surv_prob, products/basisrente/technical-notes.md:762
    """
    return pols_gtd(t)


def decl_rate(k):
    """The declared *laufende Verzinsung* in projection year k, from *surplus_table.csv*.

    2,60 % for ``k = 0 ... 9``, 2,40 % for ``k = 10 ... 19``, 2,20 % thereafter in the
    ``base`` scenario **[std]**, clamped to the last row beyond the table.

    **It is the total credited rate, not a spread over the *Rechnungszins*.**  German
    declared rates are quoted that way, which is why :func:`cred_rate` is a maximum and not
    a sum.  A scenario rather than a forecast: no declared rate specific to a Basisrente
    was established anywhere in the delib corpus, and the path is set above the 1,00 %
    *Höchstrechnungszins* by a plausible surplus margin and graded down.
    """
    key = scenario_id()
    tt = min(max(k, 0), data.surplus_table_years()[key])             # noqa: F821
    return float(data.surplus_table_dict()["decl_rate"][(key, tt)])  # noqa: F821


def cred_rate(k):
    """i(k): the rate credited to the *Deckungskapital* in projection year k.

    ``max(rechnungszins, decl_rate(k))`` — a **maximum**, not a sum.  ``rechnungszins`` is the
    contract's *Rechnungszins*, capped at the *Höchstrechnungszins* in force at conclusion
    and fixed for the whole term, so a book carries a stack of guarantee vintages and the
    ``max`` picks a different branch on each.  On the anchor (1,00 %) the declared path
    binds at every ``k``; on model point 8 (2,75 %, above the whole declared path) the
    guarantee binds at every ``k``.

    Stacking the declared rate on top of the guarantee is the sixth pitfall and is worth a
    great deal over a twenty-two-year deferment.  The reserve charge gamma is netted
    inside the same crediting step, in :func:`av_pp_at` and :func:`av_pu_at`.
    """
    return max(int_rate("res"), decl_rate(k))


def surplus_int_rate(k):
    """The rate of the interest surplus (*Zinsüberschuss*) of projection year k,
    ``max(0, decl_rate(k) - rechnungszins)``: the declared rate above the guarantee.

    A stream **beside** the credit, not in it: :func:`cred_rate` credits the declared rate
    whole, ``max(rechnungszins, decl_rate(k))``, which is the guarantee plus this rate, so the
    account takes the interest surplus through the credited rate and the stream shows its
    part of it.

    Override reason: the interest surplus is the declared rate above the Rechnungszins,
    products/basisrente/technical-notes.md:564
    """
    return max(0.0, decl_rate(k) - int_rate("res"))


def surplus_int_base_pp(k):
    """The base of the interest surplus of projection year k, the *Deckungskapital* per
    premium-paying policy after the year's premium, ``av_pp_at(k, "AFT_PREM")``, the
    balance the credited rate applies to.

    Override reason: the declared rate is credited on the post-premium Deckungskapital,
    products/basisrente/technical-notes.md:494
    """
    return av_pp_at(k, "AFT_PREM")


def generation_rechnungszins():
    """The *Rechnungszins* of the point's tariff generation, from *generation_table.csv*.

    The column ``rechnungszins`` of ``data.generation_table_dict()`` at the core's
    ``tariff_generation()``: 2,75 % for ``2005`` down to 0,25 % for ``2022`` and 1,00 % for
    the neutral ``2025`` (decision of the owner, 2026-11-27; technical-notes.md, "The tariff
    generations").  The rate a point of the generation is given and the ceiling of the
    point's own ``rechnungszins``, kept as a cell for the later rules of the generations;
    the diagnostic :func:`annuity_pv_first` alone reads it, so the results do not depend on
    it.  The contract's own
    rate stays the column ``rechnungszins``, read by :func:`cred_rate` through ``int_rate``.
    A generation outside the table raises ``KeyError``.
    """
    return float(data.generation_table_dict()["rechnungszins"][tariff_generation()])   # noqa: F821


def arrears_pp_init():
    """The premium arrears per policy at the valuation date, in euros: the column
    ``arrears_pp_init`` of the model point (*Beitragsrückstand*).

    Zero on every shipped point but point 20, which carries 100 EUR. Above 0 it is set off
    against the opening account once, see :func:`av_open_pp`, in whatever premium state the
    contract is.
    """
    return float(model_point()["arrears_pp_init"])


def av_open_pp():
    """The *Deckungskapital* per policy the account opens with at the valuation date:
    ``max(0.0, av_pp_init - arrears_pp_init() + manual_adj_pp_init())``, the column
    ``av_pp_init`` less the arrears plus the manual correction.

    The arrears reduce the amount from which the paid-up benefit is formed, and they are
    settled against due benefits (§ 165 Abs. 3 VVG and the policy terms). The manual
    correction (*Altlast der Bestandsführung*, a hand-booked correction of the contract
    value, positive or negative) is credited to the account at the valuation date, as the
    Kapitallebensversicherung credits its Deckungskapital. The model carries one account per
    contract from which every benefit is formed, so both are taken into its opening balance
    once, at ``t_start()``, and the balance is not taken below 0.

    On a point without arrears and without a correction this is the column ``av_pp_init``
    itself.
    """
    return max(0.0, float(model_point()["av_pp_init"]) - arrears_pp_init()
               + manual_adj_pp_init())                                # noqa: F821


def av_pp(k):
    """A^p(k): the *Deckungskapital* **per premium-paying policy** at the start of year k.

    :func:`av_open_pp` at ``k = 0`` for a point that opens premium-paying, zero for one that
    opens *beitragsfrei* (whose whole reserve is in :func:`av_pu_at`), then
    ``av_pp_at(k - 1, "AFT_INT")``.

    Per **policy**, against :func:`av_pu_at`, which is the premium-free block at **fund**
    level.  The two diverge from the first freeze and must not be averaged into one
    per-policy figure: that is the third pitfall.  Zero from ``k = k_conv() + 1``, the fund
    having become an annuity obligation.
    """
    if k < 0 or k > k_conv() or k > proj_len_y():
        return 0.0
    if k == 0:
        if is_prem_paid_up(t_start()):                               # noqa: F821
            return 0.0
        return av_open_pp()
    return av_pp_at(k - 1, "AFT_INT")


def av_pp_at(k, timing):
    """A^p(k, .): the *Deckungskapital* per premium-paying policy inside year k.

    ``"BEF_PREM"``
        :func:`av_pp`, the start of the year before the premium is taken.

    ``"AFT_PREM"``
        after the year's premium, *Zuzahlung* and all four charges:
        ``av_pp_at(k, "BEF_PREM") + prem_to_av_pp(k)``.

    ``"AFT_INT"``
        after interest, credited at the **end** of the year net of the reserve charge:
        ``av_pp_at(k, "AFT_PREM") x (1 + cred_rate(k) - charge_admin_av_ann)``.  A policy
        that dies during the year has been credited a full year's interest, because deaths
        fall after crediting.  The core's risk and cost surplus of the year,
        :func:`surplus_risk_pp` and :func:`surplus_cost_pp`, are added to it, each only
        where it is not 0: the interest surplus is in ``cred_rate`` already.

    Where the core's ``account_move_columns()`` names a movement of ``av``, its amount per
    policy ``account_move_pp(k, "av", "start")`` is added at ``"AFT_PREM"``, so the credited
    rate is paid on it, and ``account_move_pp(k, "av", "end")`` at ``"AFT_INT"``.

    All three are zero from ``k = k_conv()`` except ``"BEF_PREM"`` at ``k = k_conv()``
    itself, which is the fund the annuity is struck on.
    """
    if k < 0 or k >= proj_len_y():
        return 0.0
    if timing == "BEF_PREM":
        return av_pp(k)
    if k >= k_conv():
        if timing in ("AFT_PREM", "AFT_INT"):
            return 0.0
        raise ValueError("invalid timing")
    if timing == "AFT_PREM":
        left = av_pp_at(k, "BEF_PREM") + prem_to_av_pp(k)
        if account_move_columns():                                   # noqa: F821
            return left + account_move_pp(k, "av", "start")          # noqa: F821
        return left
    if timing == "AFT_INT":
        gamma = param("charge_admin_av_ann")                         # noqa: F821
        credited = av_pp_at(k, "AFT_PREM") * (1.0 + cred_rate(k) - gamma)
        risk = surplus_risk_pp(k)                                    # noqa: F821
        if risk != 0.0:
            credited = credited + risk
        cost = surplus_cost_pp(k)                                    # noqa: F821
        if cost != 0.0:
            credited = credited + cost
        if account_move_columns():                                   # noqa: F821
            return credited + account_move_pp(k, "av", "end")        # noqa: F821
        return credited
    raise ValueError("invalid timing")


def av_pu_at(k, timing):
    """A^f(k, .): the premium-free block's *Deckungskapital*, at **fund** level.

    Carried at fund level rather than per policy because a policy that froze at duration 5
    and one that froze at duration 15 hold different reserves and only the aggregate is
    meaningful.

    ``"BEF_PREM"``
        ``av_open_pp() x pols_if_init()`` at ``k = 0`` for a model point that opens
        *beitragsfrei*, zero otherwise; then
        ``av_pu_at(k - 1, "AFT_INT") x (1 - q(k - 1)) + pols_freeze(12 k - 1) x
        av_pp_at(k - 1, "AFT_INT")`` — the survivors of the block, plus the reserves the
        year's freezes carried across from the paying block.

    ``"AFT_PREM"``
        ``av_pu_at(k, "BEF_PREM") - unit_cost_pp(k) x pols_paidup(12 k)``.  The block pays the
        *Stückkosten* and nothing else: no premium, so no beta and no *Zillmerung*
        instalment.  That asymmetry is the whole economic content of a
        *Beitragsfreistellung*.

    ``"AFT_INT"``
        as for the paying block, ``x (1 + cred_rate(k) - charge_admin_av_ann)``.

    Where the core's ``account_move_columns()`` names a movement of ``av``, the block takes
    its amount per policy times ``pols_paidup(12 k)``, at ``"AFT_PREM"`` for ``start`` and at
    ``"AFT_INT"`` for ``end``; where ``exit_other_columns()`` names an exit, the block's
    survivors at ``"BEF_PREM"`` are also those the exits leave, :func:`exit_other_surv_y`.
    """
    if k < 0 or k >= proj_len_y():
        return 0.0
    if timing == "BEF_PREM":
        if k > k_conv():
            return 0.0
        if k == 0:
            if is_prem_paid_up(t_start()):                           # noqa: F821
                return av_open_pp() * pols_if_init()
            return 0.0
        survived = av_pu_at(k - 1, "AFT_INT") * (1.0 - mort_rate(12 * (k - 1)))
        if exit_other_columns():                                     # noqa: F821
            survived = survived * exit_other_surv_y(k - 1)
        return survived + pols_freeze(12 * k - 1) * av_pp_at(k - 1, "AFT_INT")
    if k >= k_conv():
        if timing in ("AFT_PREM", "AFT_INT"):
            return 0.0
        raise ValueError("invalid timing")
    if timing == "AFT_PREM":
        left = av_pu_at(k, "BEF_PREM") - unit_cost_pp(k) * pols_paidup(12 * k)
        if account_move_columns():                                   # noqa: F821
            return left + account_move_pp(k, "av", "start") * pols_paidup(12 * k)  # noqa: F821
        return left
    if timing == "AFT_INT":
        gamma = param("charge_admin_av_ann")                         # noqa: F821
        credited = av_pu_at(k, "AFT_PREM") * (1.0 + cred_rate(k) - gamma)
        if account_move_columns():                                   # noqa: F821
            return credited + account_move_pp(k, "av", "end") * pols_paidup(12 * k)  # noqa: F821
        return credited
    raise ValueError("invalid timing")


def av_at(k, timing):
    """A(k, .): the whole *Deckungskapital* at fund level inside year k.

    ``av_pp_at(k, timing) x pols_paying(12 k) + av_pu_at(k, timing)``, with the **opening**
    paying count as the weight at every timing, because deaths fall after interest.

    This is the only one of the three account cells that rolls forward on mortality alone::

        av_at(k + 1, "BEF_PREM") = av_at(k, "AFT_INT") x (1 - mort_rate(12 k))

    and that identity — :func:`check_av_roll_fwd` — holds **whether or not** the survivor
    rider is on, because the reserve of a policy terminated by death leaves the fund either
    way: as a claim where an eligible survivor exists, as a mortality profit where none
    does.  It is the arithmetic content of *nicht vererblich*.  It also holds across a
    *Beitragsfreistellung*, because a freeze moves reserve between the two blocks without
    removing any.
    """
    return av_pp_at(k, timing) * pols_paying(12 * k) + av_pu_at(k, timing)


def av(k):
    """A(k): the *Deckungskapital* at the start of year k, fund level.

    ``av_at(k, "BEF_PREM")``.  A **state variable, reported and not summed** — the third
    column of :func:`result_cf` is a balance, not a cash flow, and adding it to anything
    is a category error.

    Zero for every ``k > k_conv()``.  At ``k = k_conv()`` itself it is the **pre-conversion
    fund**, which is the number the annuity is struck on and the one a reader following the
    worked example needs; :func:`fund_at_conv` grosses it up by the *Schlussüberschussanteil*
    and the account is empty from the next year onwards.
    """
    return av_at(k, "BEF_PREM")


def payout_start_mth():
    """The completed policy months at *Rentenbeginn*, where the payout phase starts, lengthened
    by an agreed extension of the deferment; -1, none.

    ``12 x (ret_age() - issue_age())``, the months from issue to the attained age the model
    point states as *Rentenbeginn*, plus the core's :func:`deferment_extension_m` of it: the
    months of an extension agreed from ``extend_m`` by ``extend_term_m``, where the extension
    acts and lies before that start.  -1 where ``ret_age()`` is 0, as the core has it.  The
    premium, the *Zuzahlung* and the account run to the extended start, because
    :func:`prem_due` and :func:`in_deferment` read the phase, and :func:`k_conv` and the
    *Rentenfaktor* read :func:`annuity_start_mth`.  The *Beitragssumme* still counts the years
    to ``ret_age``.

    Override reason: an agreed extension moves the start of the annuity later by its months,
    products/basisrente/technical-notes.md, "An agreed extension of the deferment"
    """
    if ret_age() <= 0:                                               # noqa: F821
        return -1
    months = 12 * (ret_age() - issue_age())                          # noqa: F821
    return months + deferment_extension_m(months)                    # noqa: F821


def payout_call_mth():
    """The completed policy months at which the annuity is called in the call phase; -1, none.

    The hook of the core's :func:`ret_start_mth`. In the call phase, stated at the valuation
    date (``claim_status`` ``call_phase``) or agreed from :func:`call_from_m` (an event that
    acts), the policyholder calls the annuity at the first policy anniversary that lies in the
    phase and after the valuation date. That anniversary is not taken before the one at which
    the insured reaches ``call_min_age`` (62 years, *param_tariff_type.csv*), nor, where
    :func:`ret_age_earliest` is above 0, before the one at that age. Where the anniversary does
    not lie before the agreed *Rentenbeginn*, the core keeps the agreed start. The cell reads
    neither :func:`ret_start_mth` nor :func:`payout_start_mth`.

    On a point with no call phase, ``call_from_m`` 0 and ``claim_status`` not ``call_phase``,
    the cell is -1 and nothing changes.

    Override reason: in the call phase the annuity is called before the agreed *Rentenbeginn*
    at the first policy anniversary after the valuation date, not before the minimum age of the
    call, products/basisrente/technical-notes.md, "The call of the annuity in the call phase"
    """
    if claim_status() == "call_phase":                               # noqa: F821
        first = duration_m_init() + 1                                # noqa: F821
    else:
        m = call_from_m()                                            # noqa: F821
        if not event_acts(m):                                        # noqa: F821
            return -1
        first = max(m - 1, duration_m_init() + 1)                    # noqa: F821
    call = 12 * ((first + 11) // 12)
    call = max(call, 12 * (int(param("call_min_age")) - issue_age()))  # noqa: F821
    if ret_age_earliest() > 0:                                       # noqa: F821
        call = max(call, 12 * (ret_age_earliest() - issue_age()))    # noqa: F821
    return call


def rentenfaktor_curr():
    """The insurer's *aktueller Rentenfaktor* at the conversion age.

    Read from *rentenfaktor_table.csv* at ``(rf_scenario_id, x)``, ``x`` the attained age at
    the core's *Rentenbeginn*, ``issue_age + annuity_start_mth() // 12`` (``ret_age`` where
    no shift moves the start): euro of monthly annuity per 10 000 € of capital.  31,50 € at age 67 in the ``base`` scenario **[std]**;
    the ``low`` scenario runs about 12 % below it.

    Entirely **[std]**: no *Rentenfaktor* level, range or time series exists anywhere in
    the delib corpus, for this or any product.  It is the single largest lever in the
    model, because it converts the entire accumulated fund into the entire payout-phase
    liability.  Zero where the model point opens in the *Rentenphase* and no conversion
    occurs.
    """
    if t_conv() < 0:
        return 0.0
    table = data.rentenfaktor_table_dict_of(                         # noqa: F821
        table_generation(data.rentenfaktor_table_generations()))     # noqa: F821
    return float(table["rf_curr"][
        (model_point()["rf_scenario_id"], issue_age() + annuity_start_mth() // 12)])  # noqa: F821


def rf_option_factor():
    """The multiplicative reduction in the *Rentenfaktor* bought by the two options.

    ``factor("guarantee_period", guarantee_period_y) x factor("survivor",
    survivor_share)`` from *option_table.csv*: 1,000 for no *Rentengarantiezeit*, 0,995
    for ten years and 0,974 for twenty; 1,000 for no survivor's annuity and 0,930 for one
    at 60 % of the main annuity.  All **[std]**.

    A German tariff pays for both covers **out of the annuity** rather than by scaling the
    death benefit, which is why they appear here and not in :func:`claims`.  1,000 on the
    anchor cell, where both options are off.
    """
    factor = data.option_table_dict()["factor"]                      # noqa: F821
    g = "%d" % guarantee_period_y()
    s = "%.2f" % float(model_point()["survivor_share"])
    return (float(factor[("guarantee_period", g)])
            * float(factor[("survivor", s)]))


def rf_curr():
    """The current *Rentenfaktor* of the core's form: the insurer's table,
    :func:`rentenfaktor_curr`, at the age at *Rentenbeginn*.

    The core's :func:`rf_applied` compares it with the guaranteed factor :func:`rf_guar`,
    the column ``rf_guar_pp``, by ``rf_form``.

    Override reason: the current factor is the insurer's table at the age at Rentenbeginn,
    not a factor struck on the bases of a generation, products/basisrente/technical-notes.md:567
    """
    return rentenfaktor_curr()


def rf_guar_pp():
    """The guaranteed *Rentenfaktor*, euros of monthly annuity per 10 000 EUR of capital,
    converted to the *Rentenbeginn* the core uses.

    The column ``rf_guar_pp`` is promised for the agreed *Rentenbeginn*,
    :func:`payout_start_mth`. Where the core's :func:`ret_start_mth` differs from it, by a
    shift ``ret_shift_m`` or by a call in the *Abrufphase*, on a contract before its
    *Rentenbeginn*, the factor is ``rf_guar_pp x annuity_pv(agreed) / annuity_pv(actual)``
    with the *Rentenbarwert* ``annuity_pv(., "annuity")`` on the bases of the contract: an
    earlier start lowers it, a later one raises it. Where the column is 0 or less, the
    contract is in payment at the valuation date, has no *Rentenbeginn* on the grid, or the
    start is the agreed one or lies before the frame, it is the column's value.

    Override reason: the guaranteed factor is promised for the agreed *Rentenbeginn* and is
    converted to a shifted one on the contract's annuity bases,
    products/basisrente/technical-notes.md, "The guaranteed factor at a shifted Rentenbeginn"
    """
    stated = float(model_point()["rf_guar_pp"])                      # noqa: F821
    if stated <= 0.0 or is_payout_init() or not has_ret_start():     # noqa: F821
        return stated
    agreed = payout_start_mth()                                      # noqa: F821
    actual = ret_start_mth()                                         # noqa: F821
    if actual == agreed or actual < 0:
        return stated
    return stated * annuity_pv(agreed, "annuity") / annuity_pv(actual, "annuity")  # noqa: F821


def rentenfaktor_applied():
    """R: the *Rentenfaktor* actually applied at *Rentenbeginn*.

    ``rf_applied() x rf_option_factor()``: the core's applied factor by ``rf_form``, on the
    neutral ``guar_max`` the greater of the guaranteed factor :func:`rf_guar`, the column
    ``rf_guar_pp``, and the current factor :func:`rf_curr`, the insurer's table, times the
    reduction the two options buy.

    The ``max`` is the contract's own rule and it is a genuine discontinuity: the
    projection is sensitive to whichever factor is higher and completely insensitive to the
    other.  The anchor cell converts at the current 31,50 € against a guaranteed 28,00 €;
    model point 13 converts at its guaranteed 34,00 € against a ``low``-scenario current
    27,72 €, which is why that point exists.  Taking one when the other is higher is the
    thirteenth pitfall.  Monotone non-decreasing in both inputs.

    ``rf_guar_pp`` was struck at inception on **first-order** DAV 2004 R with a
    prudential margin and a conservative interest basis; it is not, and must not be, the
    projection's own best-estimate basis.
    """
    return rf_applied() * rf_option_factor()                         # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order rate reads the unisex blend of the two sexes (1) or the table
    of the insured's own sex (0): the item ``mort_tariff_unisex``, read for the point, 1 in
    the tariff type and 0 for the generations 2005, 2007 and 2012 in ``param_keyed.csv``.

    The blend is the male share ``unisex_mix_male``, 0.45, which the core's
    :func:`unisex_blend` applies. The first-order rates that read it are the reserve's
    tariff rate, ``mort_rate_tariff_at_age``, and the annuity role's rate in the diagnostic
    :func:`annuity_pv_first`, through ``annuity_mort_rate_of``; the best estimate
    :func:`mort_rate` stays on the own sex.

    Override reason: the generations from 2013 price the first order on the unisex blend
    with a male share of 0.45, the generations 2005, 2007 and 2012 keep the own sex, as the
    owner decided on 2026-11-30, products/basisrente/technical-notes.md
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def annuity_pv_first():
    """ä: the present value of first order of an annuity of 1 euro a year at *Rentenbeginn*.

    The core's :func:`annuity_pv_of` at the core's *Rentenbeginn* :func:`annuity_start_mth`,
    at the point's rhythm, *Rentengarantiezeit*, term and escalation, at the *Rechnungszins*
    of the point's tariff generation :func:`generation_rechnungszins`, on the annuity role's
    table of the purpose ``annuity``, ``annuity_mort_access_basis``.  A diagnostic: no cash
    flow and no check reads it; the conversion stays the *Rentenfaktor*.
    """
    return annuity_pv_of(annuity_start_mth(), annuity_cycle(),       # noqa: F821
                         annuity_timing(), guarantee_period_m(),     # noqa: F821
                         annuity_term_m(), annuity_esc_rate(),       # noqa: F821
                         generation_rechnungszins(),
                         annuity_mort_access_basis("M", "annuity"),  # noqa: F821
                         annuity_mort_access_basis("F", "annuity"))  # noqa: F821


def fund_at_conv():
    """F: the fund converted at *Rentenbeginn*, including the *Schlussüberschussanteil*.

    ``av_at(k_conv(), "BEF_PREM") x (1 + terminal_bonus_rate)``, at fund level: the balance
    carried out of the last accumulation year, struck at the start of projection year
    ``k_conv()`` — equivalently at the end of month ``t_conv() - 1`` — before any annuity is
    paid.

    The *Schlussüberschussanteil* is allocated at this **single date** and at no other,
    which is a contract fact rather than a standardization: the contract has no earlier
    exit — no surrender, no capital option — so there is no earlier trigger for a terminal
    bonus to attach to.  The 4,0 % level is **[std]** with nothing behind it.

    Where the model point states a terminal bonus entitlement, ``term_bonus_pp_init`` above
    0 on a contract before *Rentenbeginn*, the entitlement reached at the valuation date is a
    stock of the contract and the terminal bonus at *Rentenbeginn* is at least that
    entitlement, even where the rate on the fund gives less::

        fund_at_conv() = F + max(sigma x F, term_bonus_pp_init x pols_if(t_conv()))

    with ``F = av_at(k_conv(), "BEF_PREM")`` and ``sigma = terminal_bonus_rate``. The stated
    entitlement is per policy and is multiplied by the in-force count at *Rentenbeginn*, the
    same count :func:`ann_pp` divides the fund by. No line is added to the account and no
    other cell changes; the annuity and :func:`check_conversion_resid` read this cell. On the
    neutral value 0 the result is ``F x (1 + sigma)`` as before, and a point in payment does
    not read the column.

    The participation in the valuation reserves is added to the fund converted on every branch
    above, on a contract before *Rentenbeginn*: the share :func:`bwr_at_conv`, the rate
    ``bwr_rate`` of the fund, or the stated base amount ``sockel_pp_init`` times the in-force
    count where that is larger, so that it converts with the fund and is annuitised with it::

        fund_at_conv() = (F x (1 + sigma)  or  F + max(sigma x F, term_bonus_pp_init x pols_if(t_conv())))
                         + bwr_at_conv()

    The allotment is not carried forward and not credited with interest: it is allotted once, at
    the end of the accumulation phase, and the annuity is struck on the fund with it in. The
    conversion residual :func:`check_conversion_resid` reads this cell, so it stays exact. Every
    contract before *Rentenbeginn* receives the allotment; a point in payment does not read it.

    Zero for a model point that opens in the *Rentenphase*, where no conversion occurs
    inside the projection.
    """
    if k_conv() < 0:
        return 0.0
    bwr = bwr_at_conv()
    sigma = param("terminal_bonus_rate")                             # noqa: F821
    stated = float(model_point()["term_bonus_pp_init"])              # noqa: F821
    if stated <= 0.0:
        base = av_at(k_conv(), "BEF_PREM") * (1.0 + sigma)
        if bwr == 0.0:
            return base
        return base + bwr
    fund = av_at(k_conv(), "BEF_PREM")
    base = fund + max(sigma * fund, stated * pols_if(max(0, t_conv())))  # noqa: F821
    if bwr == 0.0:
        return base
    return base + bwr


def bwr_at_conv():
    """The participation in the valuation reserves allotted at *Rentenbeginn*, on the fund level.

    At the end of the accumulation phase the contract takes part in the valuation reserves
    (*Bewertungsreserven*) by half, the statutory half-share of section 153 VVG. The share is
    the stated rate ``bwr_rate`` of the fund carried out of the last accumulation year, the
    same fund the conversion grosses up, and it is allotted at *Rentenbeginn* and converted
    into the annuity with the fund (:func:`fund_at_conv`). Zero before the conversion is inside
    the projection (``k_conv() < 0``)::

        share          = bwr_rate x av_at(k_conv(), "BEF_PREM")
        bwr_at_conv()  = share                                          where sockel_pp_init = 0
        bwr_at_conv()  = max(share, sockel_pp_init x pols_if(t_conv())) where sockel_pp_init > 0

    ``sockel_pp_init`` of the model point is a **minimum** the contract states, in euro per
    policy: where it is above 0 on a contract before *Rentenbeginn*, the allotment is at least
    the base amount, and the base amount is struck on the in-force count at the first payout
    month, the same count the fund is divided by in :func:`ann_pp`. On a point in payment
    (``k_conv() < 0``) the cell is zero, and a contract with no stated base amount receives the
    rate share alone. The amount is a stock of the contract and is not fed forward through the
    account, so it is neither increased nor credited with interest after *Rentenbeginn*.
    """
    if k_conv() < 0:
        return 0.0
    share = param("bwr_rate") * av_at(k_conv(), "BEF_PREM")           # noqa: F821
    sockel = float(model_point()["sockel_pp_init"])                  # noqa: F821
    if sockel <= 0.0:
        return share
    return max(share, sockel * pols_if(max(0, t_conv())))            # noqa: F821


def ann_bonus_rate(k):
    """b(k): the *Überschussrente* uplift applied at the end of payout year k.

    1,0 % p.a. compounding in the ``base`` scenario **[std]**, read from
    *surplus_table.csv*.  A *teildynamische Rente*: a *volldynamische* one would consume
    the whole first-order margin released in the payout phase and a *konstante* one none,
    and 1,0 % is deliberately in between.

    It is the mechanism that gives the conversion-basis wedge back to the annuitant — the
    fund is converted on first-order mortality and run off on the best estimate — so this
    lever and ``mort_be_factor`` between them decide the payout phase's whole economics.
    The bonus rate is **[std]**, the factor a Setzung.
    """
    key = scenario_id()
    tt = min(max(k, 0), data.surplus_table_years()[key])             # noqa: F821
    return float(data.surplus_table_dict()["ann_bonus_rate"][(key, tt)])   # noqa: F821


def ann_pp(k):
    """a(k): the **annual** annuity per surviving annuitant in projection year k.

    Zero before *Rentenbeginn*; at ``k = k_conv()`` the conversion::

        ann_pp(T) = fund_at_conv() / pols_if(t_conv()) / rf_unit
                    x rentenfaktor_applied() x ann_freq + bonus_annuity_pp_init

    which is the **cohort-average** annual annuity per annuitant — exact at fund level even
    though the paying and premium-free cohorts arrive with different per-policy reserves —
    the allotted *Bonusrente* of the model point, a euro amount a year, is added to it from
    the allotment on (:func:`ann_conv_pp`), and thereafter ``ann_pp(k) = ann_pp(k - 1) x (1 + ann_bonus_rate(k - 1))``.
    On ``teildynamisch`` the conversion year is the mixed form's start, ``ann_conv_pp()`` times
    ``1 + sur_ann_theta x sur_ann_rate``, and the formula above is multiplied by that factor there.

    That is the rule of ``teildynamisch``, the neutral *Überschussverwendung*
    (``surplus_use_payout()``), a *mixed* form. In the year of the conversion the annuity is
    ``ann_conv_pp() x (1 + sur_ann_theta x sur_ann_rate)``: the share ``sur_ann_theta`` of the
    expected future surpluses (``sur_ann_rate`` of the guaranteed annuity) is paid at once as a
    non-guaranteed extra annuity from *Rentenbeginn*, so the surplus part of the annuity is
    ``sur_ann_theta x sur_ann_rate x ann_guar_pp()``, 6 % of the guaranteed annuity on the
    Setzungen. The rest of the expected surplus finances the rise of the whole annuity, from the
    year after the conversion on ``ann_pp(k) = ann_pp(k - 1) x (1 + ann_bonus_rate(k - 1))``, which
    lifts the surplus part too. On every other use the annuity is the sum of its two parts:
    in the year of the conversion ``ann_conv_pp() + ann_sur_pp(k)`` and after it
    ``ann_guar_pp() + ann_sur_pp(k)``, so that for ``volldynamisch`` the whole annuity rises by
    ``sur_ann_growth`` a year; ``konstant`` pays a constant surplus annuity and ``fallend``
    raises through :func:`ann_sur_pp`; ``fallend`` lets the surplus annuity fall by
    ``sur_ann_fall_decay`` a year from ``sur_ann_fall_rate`` of the guaranteed annuity.

    ``pols_if(t_conv())`` is the count at the **first payout month**, which is the count at
    the start of payout year ``T``: the conversion is struck on the cohort that reaches
    *Rentenbeginn*.

    For a model point that opens in the *Rentenphase* (``k_conv() < 0``) the conversion
    never occurs inside the projection and ``ann_pp(0)`` is the annuity of the valuation
    date, the guaranteed ``annuity_pp_init`` and the *Überschussrente* ``annuity_sur_pp_init``.

    The total of the year; :func:`ann_guar_pp` is its guaranteed part and the core's
    instalments pay the two parts (:func:`payout_guar_pp`, :func:`payout_sur_pp_mth`).

    This is an **annual** amount and is not what anybody is paid: ``ann_freq = 12`` because
    the *Rentenfaktor* is quoted in euro a **month**, and :func:`ann_mth_pp` is the
    instalment.  The annual figure is kept as the cells the conversion identity and the
    *Überschussrente* are stated on, because both are annual terms — the *Rentenfaktor* is
    applied once and the surplus uplift compounds once a year.
    """
    if k < 0 or k >= proj_len_y():
        return 0.0
    start = max(0, k_conv())
    if k < start:
        return 0.0
    use = surplus_use_payout()                                       # noqa: F821
    if use != "teildynamisch":
        if k == start:
            if k_conv() < 0:
                return annuity_pp_init() + annuity_sur_pp_init()      # noqa: F821
            if pols_if(max(0, t_conv())) <= 0.0:
                return 0.0
            return ann_conv_pp() + ann_sur_pp(k)
        return ann_guar_pp() + ann_sur_pp(k)
    if k == start:
        if k_conv() < 0:
            return annuity_pp_init() + annuity_sur_pp_init()          # noqa: F821
        if pols_if(max(0, t_conv())) <= 0.0:
            return 0.0
        return ann_conv_pp() * (1.0 + param("sur_ann_theta") * param("sur_ann_rate"))  # noqa: F821
    return ann_pp(k - 1) * (1.0 + ann_bonus_rate(k - 1))


def ann_conv_pp():
    """The annual annuity the conversion strikes at *Rentenbeginn*, per annuitant.

    ``fund_at_conv() / pols_if(t_conv()) / rf_unit x rentenfaktor_applied() x ann_freq``,
    the cohort-average annuity of :func:`ann_pp` in the year of the conversion, plus the
    *Bonusrente* already allotted from surplus, ``bonus_annuity_pp_init`` of the model point
    in euros a year. The allotted bonus annuity is guaranteed from its allotment on and is
    itself entitled to surplus, so it is part of the guaranteed annuity :func:`ann_guar_pp`
    and grows with it in the dynamic forms. 0.0 where the conversion is not inside the
    projection (``k_conv() < 0`` or ``k_conv() >= proj_len_y()``) and where nobody is left
    to convert. On the neutral value 0 of the bonus column the result is the conversion alone.
    """
    if k_conv() < 0 or k_conv() >= proj_len_y():
        return 0.0
    if pols_if(max(0, t_conv())) <= 0.0:
        return 0.0
    bonus = float(model_point()["bonus_annuity_pp_init"])            # noqa: F821
    conv = (fund_at_conv() / pols_if(max(0, t_conv())) / param("rf_unit")       # noqa: F821
            * rentenfaktor_applied() * param("ann_freq"))            # noqa: F821
    if bonus <= 0.0:
        return conv
    return conv + bonus


def ann_sur_pp(k):
    """The *Überschussrente* of projection year k as an annual amount, by the
    *Überschussverwendung* of the payout, the core's :func:`surplus_use_payout`.

    0.0 before *Rentenbeginn* and outside the frame.  ``teildynamisch``:
    ``ann_pp(k) - ann_guar_pp()``, which from the first payout year on is the mixed form's
    extra annuity ``sur_ann_theta x sur_ann_rate x ann_guar_pp()`` and then grows with the
    annuity at ``ann_bonus_rate``.  ``volldynamisch``: there is no extra annuity at
    *Rentenbeginn* and the whole annuity rises by ``sur_ann_growth`` a year,
    ``(ann_guar_pp() + u0) x (1 + sur_ann_growth) ** j - ann_guar_pp()`` with j the years
    since *Rentenbeginn* and ``u0`` the stated *Überschussrente* of a point in payment, else 0.

    ``konstant`` (constant surplus annuity): the expected future surpluses are converted
    into a non-guaranteed extra annuity that is raised at once and paid in the same amount
    from *Rentenbeginn* on. For a contract before *Rentenbeginn* the value is
    ``sur_ann_rate x ann_guar_pp()`` in every year from the start, with ``sur_ann_rate`` the
    item of param_tariff_type.csv. For a point in payment it is the stated ``u0`` in every
    year, so a pensioner at the valuation date keeps the surplus annuity already set. Nothing
    in this rule grows from year to year.

    ``fallend`` (falling surplus annuity): the surplus paid out each year on the declining
    *Deckungskapital* starts high and falls from year to year. With ``j`` the years since
    *Rentenbeginn* it is ``first x (1 - sur_ann_fall_decay) ** j``, where ``first`` is
    ``sur_ann_fall_rate x ann_guar_pp()`` for a contract before *Rentenbeginn* and the stated
    ``u0`` for a point in payment, which keeps its surplus annuity at the valuation date as
    its starting value. The guaranteed annuity stays level, so the whole annuity can fall.
    Both items are read from param_tariff_type.csv.

    Any other use raises ``ValueError`` naming it.
    """
    start = max(0, k_conv())
    if k < start or k >= proj_len_y():
        return 0.0
    use = surplus_use_payout()                                       # noqa: F821
    if use == "teildynamisch":
        return ann_pp(k) - ann_guar_pp()
    guar = ann_guar_pp()
    u0 = annuity_sur_pp_init() if is_payout_init() else 0.0          # noqa: F821
    j = k - start
    if use == "volldynamisch":
        return (guar + u0) * (1.0 + param("sur_ann_growth")) ** j - guar          # noqa: F821
    if use == "konstant":
        if is_payout_init():                                         # noqa: F821
            return u0
        return param("sur_ann_rate") * guar                          # noqa: F821
    if use == "fallend":
        first = u0 if is_payout_init() else param("sur_ann_fall_rate") * guar       # noqa: F821
        return first * (1.0 - param("sur_ann_fall_decay")) ** j                     # noqa: F821
    raise ValueError("surplus_use_payout " + use + " is not built in the Basisrente")


def ann_mth_pp(t):
    """The monthly *Rente* instalment per surviving annuitant in projection month t.

    ``ann_pp(proj_year(t)) / ann_freq``, paid **monthly in advance** from ``t = t_conv()``
    and zero before it.  This is the amount the contract actually promises: a *Rentenfaktor*
    is quoted as euro of monthly annuity per 10 000 € of capital, and a *Leibrente* is paid
    monthly.

    **This is what the monthly grid buys on this product.**  The annual-step model booked
    twelve instalments together at the start of the payout year on the opening in-force
    count, so a life that died in the first month of a payout year was paid the whole year;
    it named that as the twelfth pitfall and as a stated approximation of a monthly grid on
    an annual one, generous to the year of death by up to a full year's annuity and
    concentrated in the high-mortality tail.  Here the instalment is paid to whoever is
    alive at the start of **each month** and the approximation is gone.

    The uplift still steps once a year, on the payout anniversary, because the
    *Überschussrente* is declared annually: the twelve instalments of a payout year are
    equal and the thirteenth is ``(1 + ann_bonus_rate)`` times the twelfth.
    """
    if t < 0 or t >= proj_len():
        return 0.0
    if t < max(0, t_conv()):
        return 0.0
    return ann_pp(proj_year(t)) / param("ann_freq")                  # noqa: F821


def ann_guar_pp():
    """G: the **guaranteed** annual annuity per annuitant, level over the payout.

    Ahead of the annuity the annuity the conversion strikes at *Rentenbeginn*,
    :func:`ann_conv_pp`, the fund times the applied *Rentenfaktor* plus the allotted
    *Bonusrente* ``bonus_annuity_pp_init``: once struck it is guaranteed, and the bonus
    annuity is guaranteed from its allotment on.  On a point in payment at the valuation date the guaranteed annuity it
    states, the core's ``annuity_pp_init()``.  The *Überschussrente* is the rest of
    :func:`ann_pp`, :func:`payout_sur_pp_mth`.
    """
    if is_payout_init():                                             # noqa: F821
        return annuity_pp_init()                                     # noqa: F821
    if k_conv() < 0 or k_conv() >= proj_len_y():
        return 0.0
    return ann_conv_pp()


def payout_guar_pp():
    """The guaranteed annuity a month of the core's payout, ``ann_guar_pp() / ann_freq``.

    The core's instalments :func:`payout_guar_inst_pp` pay it in the pay months of the
    point's rhythm, times the share annuitised (1), the escalation ``annuity_esc_rate`` and
    the months of the instalment.

    Override reason: the guaranteed annuity is the one the conversion strikes at the core's
    Rentenbeginn, or the one a point in payment states, products/basisrente/technical-notes.md:291
    """
    return ann_guar_pp() / param("ann_freq")                         # noqa: F821


def payout_sur_pp():
    """The *Überschussrente* a month at *Rentenbeginn*: on a point in payment the one it
    states, ``annuity_sur_pp_init() / ann_freq``; 0.0 ahead, where the conversion strikes
    the guaranteed annuity alone.

    Override reason: a point in payment states its Überschussrente of the valuation date,
    products/basisrente/technical-notes.md:448
    """
    if is_payout_init():                                             # noqa: F821
        return annuity_sur_pp_init() / param("ann_freq")             # noqa: F821
    return 0.0


def payout_sur_pp_mth(t):
    """U(t): the *Überschussrente* a month in month t, by the *Überschussverwendung* of the
    payout, the core's :func:`surplus_use_payout`.

    ``volldynamisch``: :func:`ann_sur_pp` per month, ``ann_sur_pp(proj_year(t)) / ann_freq``,
    the whole annuity rising by ``sur_ann_growth`` a year over the guaranteed one.
    ``teildynamisch``, the neutral value: the surplus part of the annuity over the guaranteed
    one, ``(ann_pp(proj_year(t)) - ann_guar_pp()) / ann_freq``, which is the mixed form's extra
    annuity ``sur_ann_theta x sur_ann_rate x ann_guar_pp()`` from the first payout year on and
    grows with the rise of the annuity by :func:`ann_bonus_rate`, compounding once a year on the
    payout anniversary; the stated *Überschussrente* rising with the rest on a point in payment.  ``konstant`` pays the constant surplus annuity of
    :func:`ann_sur_pp`, and ``fallend`` the falling surplus annuity of the same function.
    0.0 before *Rentenbeginn* and outside the frame.

    Override reason: the Überschussrente of the year is the rise of the annual annuity by
    the declared bonus rate, products/basisrente/technical-notes.md:291
    """
    if t < max(0, t_conv()) or t >= proj_len():
        return 0.0
    if surplus_use_payout() == "teildynamisch":                      # noqa: F821
        return (ann_pp(proj_year(t)) - ann_guar_pp()) / param("ann_freq")       # noqa: F821
    return ann_sur_pp(proj_year(t)) / param("ann_freq")              # noqa: F821


def db_pp(k):
    """The *Deckungskapital* released per dying **premium-paying** policy in year k.

    ``av_pp_at(k, "AFT_INT")``: deaths fall after interest is credited, so the reserve
    released is the end-of-year one.  What is *paid* is this amount only where the survivor
    rider is on **and** an eligible survivor exists; otherwise the whole of it is a
    mortality profit and nothing is paid.  See :func:`claims`.
    """
    return av_pp_at(k, "AFT_INT")


def db_pu_pp(k):
    """The *Deckungskapital* released per dying **premium-free** policy in year k.

    ``av_pu_at(k, "AFT_INT") / pols_paidup(12 k)``: the premium-free block is carried at fund
    level, so the per-policy figure is an average over policies that froze at different
    durations.  That average is exact for this purpose — the deaths are a uniform share of
    the block — and it is the only per-policy figure the block admits.  Zero where the
    block is empty.
    """
    if pols_paidup(12 * k) <= 0.0:
        return 0.0
    return av_pu_at(k, "AFT_INT") / pols_paidup(12 * k)


def claim_kinds():
    """The three benefit kinds of :func:`claims`: death, annuity and survivor.

    Override reason: the claim kinds are death, annuity and the *Rentengarantiezeit*
    survivor stream, products/basisrente/technical-notes.md:869
    """
    return ("DEATH", "ANNUITY", "SURVIVOR")


def claims(t, kind=None):
    """Benefit outgo in projection month t, by kind; the total when kind is omitted.

    ``"DEATH"``
        the *Deckungskapital* released by the month's deaths in the *Aufschubphase*,
        weighted by ``elig_surv_prob``.  The amount released per policy is the **annual**
        ``db_pp(k)`` — the reserve at the end of the *Versicherungsjahr*, which is where the
        account is struck — so the twelve months of a year release the same per-policy sum
        and the year's total is the annual-step model's to the last bit.  What the month
        decides is **when** it is released, not how much.

        **Structurally zero where ``survivor_share = 0``**, which is the base design and
        the anchor's setting: the entitlement is *nicht vererblich*, so a death before
        *Rentenbeginn* pays nothing and the reserve is released as a mortality profit.  Zero
        from ``t = t_conv()`` in every case.

        Where the rider is on this is **not a lump sum to a beneficiary**.  Everything paid
        to a survivor must be paid as an annuity, so what is booked is the reserve leaving
        this contract as the **single premium of a survivor's annuity** — a new liability,
        an immediate annuity, that this model does not project.

    ``"ANNUITY"``
        the core's ``claims_annuity(t) + claims_annuity_bonus(t)``: the guaranteed instalment
        and the *Überschussrente* of the payout, ``payout_guar_inst_pp(t)`` and
        ``payout_sur_inst_pp(t)``, times the count in payment ``pols_payout(t)``, the lives in
        force at the start of the month in the phase ``annuity``; monthly in advance on the
        rhythm of every shipped point.

    ``"SURVIVOR"``
        the *Rentengarantiezeit* stream, the core's ``claims_guarantee(t)`` plus the
        *Überschussrente* on the same count: the whole instalment times the continuations
        ``pols_guar_runoff(t)`` = :func:`pols_gtd`, payable only to a permitted survivor and
        **never commutable**, structurally zero where the guarantee period is 0; and the
        core's survivor's annuity ``claims_survivor(t)`` in payment, where the point states
        ``survivor_share``, a second life and that life alive (``has_survivor()``), 0
        elsewhere.

    There is no fourth kind, and there can be none: no surrender value, no capital option,
    no partial capital payment and no commutation exist on this product.
    :func:`check_no_capital` asserts that the total is exactly the sum of these three.

    Override reason: the death benefit releases the reserve of two cohorts, the paying and
    the paid-up, weighted by the survivor's eligibility, and the annuity kinds are no
    per-policy amount times a decrement, products/basisrente/technical-notes.md:860
    """
    if kind is None:
        return sum(claims(t, k) for k in claim_kinds())
    if kind == "DEATH":
        if float(model_point()["survivor_share"]) <= 0.0:
            return 0.0
        if t < 0 or t >= proj_len() or not in_deferment(t):          # noqa: F821
            return 0.0
        k = proj_year(t)
        return param("elig_surv_prob") * (                           # noqa: F821
            db_pp(k) * pols_death_paying(t) + db_pu_pp(k) * pols_death_paidup(t))
    if kind == "ANNUITY":
        if t < 0 or t >= proj_len() or in_deferment(t):              # noqa: F821
            return 0.0
        return claims_annuity(t) + claims_annuity_bonus(t)           # noqa: F821
    if kind == "SURVIVOR":
        if t < 0 or t >= proj_len():
            return 0.0
        return (claims_guarantee(t) + payout_sur_inst_pp(t) * pols_guar_runoff(t)  # noqa: F821
                + claims_survivor(t))                                # noqa: F821
    raise ValueError("invalid kind")


def stamm_factor():
    """The share of a cost that falls once per contract and so falls on this slice: 1.0 on the
    *Stammscheibe*, where :func:`is_stamm_slice` holds, 0.0 on every other slice.

    The per-policy fixed costs of the insurer, the acquisition expense and the two maintenance
    expenses (the administration and the annuity administration), fall once per contract and
    not once per slice, so each non-*Stammscheibe* slice (a *Dynamik* increase, a *Zuzahlung*,
    a *Nachversicherung*) multiplies them by 0.0 and carries none of them. On a point of the
    kind ``stamm`` the factor is 1.0 and nothing changes. The *Stückkosten* :func:`unit_cost_pp`
    are charged to the account and are not multiplied by this cell; they stay per slice.

    Rule 2 of ``docs/core.md``, "How a rule uses the form": a rule that falls once per contract
    tests :func:`is_stamm_slice` in the slice's own formula. No error is raised on any slice.
    """
    return 1.0 if is_stamm_slice() else 0.0                          # noqa: F821


def expenses_acq(t):
    """The acquisition expense, at inception (``t = 0`` on new business) only.

    ``expense_acq_pp_once x pols_if_init() x stamm_factor()``, zero outside the frame, and
    zero on every slice that is not the *Stammscheibe*: the acquisition expense falls once per
    contract.  **The commission is not
    in the expenses.**  It is a separate line of the notes' cash flow statement and a
    separate column of :func:`result_cf`, and :func:`net_cf` subtracts each once.  Nor are
    the *charges*: beta, gamma, the *Stückkosten* and the *Zillmerung* amortisation are
    deductions from the policyholder's account and hence insurer **income**.  The expenses
    are therefore invariant to ``charge_admin_prem_inst``, ``charge_admin_av_ann`` and
    ``charge_acq_bsum_once``, and those three move :func:`net_cf` only through the smaller
    annuity that a smaller fund buys at *Rentenbeginn*.  Booking a charge as an expense as
    well is the fourth pitfall.

    Override reason: the acquisition expense falls at inception on new business only,
    products/basisrente/technical-notes.md:863
    """
    if t < 0 or t >= proj_len():
        return 0.0
    if t == 0 and is_new_business():
        return param("expense_acq_pp_once") * pols_if_init() * stamm_factor()  # noqa: F821
    return 0.0


def expenses_maint(t):
    """The maintenance expense of projection month t, fund level, inflating.

    A **twelfth** of the annual maintenance expense per in-force policy in the
    *Aufschubphase* and a twelfth of the annual annuity administration per annuitant **and
    per *Rentengarantiezeit* continuation** in the *Rentenphase*, both inflating at
    ``expense_infl`` from the valuation date.  The payout phase is administratively cheaper
    than the accumulation phase, which is why the two rates differ.

    The inflation factor steps on the **anniversary**, ``(1 + expense_infl)^proj_year(t)``,
    because an expense assumption is quoted per policy per year; the twelve months of a
    projection year therefore carry the same monthly amount.  A policy that dies in the
    third month of a year now bears three twelfths of that year's maintenance rather than
    the whole of it, which is the second thing the finer grid changes on this product.

    Both per-policy amounts fall once per contract: each is multiplied by :func:`stamm_factor`,
    1.0 on the *Stammscheibe* and 0.0 on every other slice, so a further slice of the contract
    carries no maintenance expense of its own.

    Override reason: the maintenance falls per in-force policy before *Rentenbeginn*,
    products/basisrente/technical-notes.md:864, and per annuitant and guarantee
    continuation after it, products/basisrente/technical-notes.md:865
    """
    if t < 0 or t >= proj_len():
        return 0.0
    infl = inflation_factor(t)
    if in_deferment(t):                                              # noqa: F821
        return (param("expense_admin_pp_ann") * stamm_factor()       # noqa: F821
                / 12.0 * infl * pols_if(t))
    return (param("expense_annuity_pp_ann") * stamm_factor()         # noqa: F821
            / 12.0 * infl * (pols_if(t) + pols_gtd(t)))


def comm_init_rate():
    """The *Abschlussprovision* rate on the *Beitragssumme*, ``comm_acq_bsum_once`` **[std]**.

    Sized to the *Zillmerung* cap, which is the German design in which what the insurer pays
    out is what it may write into the reserve; the corpus's only datum is a 1 575 €
    *Abschlussprovision* on one specimen quotation, and it is [unverified].  Paid **only**
    where the model point is new business (``is_new_business()``): an in-force point's
    acquisition commission was paid before the valuation date and is not a projected cash
    flow.

    Tariff feature (``docs/core.md``, "The tariff features"): on a *Nettotarif* no initial
    commission is paid on any sales channel: the rate is 0. On a ``makler`` point that is not
    a *Nettotarif*, the rate is the tariff's own ``comm_acq_bsum_makler``, 40 ‰ of the
    *Beitragssumme*, in place of ``comm_acq_bsum_once``; the ``standard`` point keeps the
    latter. On a ``direkt`` point that is not a *Nettotarif* no initial commission is paid
    either: the rate is 0.

    Override reason: the initial commission is the tariff's ``comm_acq_bsum_once`` of the
    *Beitragssumme*, products/basisrente/technical-notes.md:866, and on a makler point its own
    ``comm_acq_bsum_makler``, and on a direkt point, and on a *Nettotarif*, none
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if sales_channel() == "makler":                                  # noqa: F821
        return param("comm_acq_bsum_makler")                         # noqa: F821
    if sales_channel() == "direkt":                                  # noqa: F821
        return 0.0
    return param("comm_acq_bsum_once")                               # noqa: F821


def comm_renew(t):
    """The *Bestandsprovision*, ``comm_renew_prem_inst x premiums(t)``, *Zuzahlung* included.

    The renewal commission is a percentage of a contribution, so it falls in the month the
    contribution does and in no other.  It is paid from **policy year 2**: the condition
    ``duration(t) >= 1`` excludes the premium of the first policy year, on which the
    initial commission is paid, and admits every later one.  On a new-business point that is
    the premium at ``t = 0`` alone, ``t = 12, 24, ...`` paying it, the annual-step model's
    rule; an in-force point is past its first policy year and pays it on its premium at
    ``t = 0`` as well.  **[std]**.

    Tariff feature (``docs/core.md``, "The tariff features"): on a *Nettotarif* no renewal
    commission is paid on any sales channel: the rate is 0. On a ``makler`` point that is
    not a *Nettotarif*, the rate is the tariff's own ``comm_renew_makler``, 1,0 % instead of
    1,5 %, from policy year 2 on the same premiums and *Zuzahlungen*. On a ``direkt`` point
    that is not a *Nettotarif* no renewal commission is paid either: the rate is 0.

    Override reason: the renewal commission is a rate on the premiums and *Zuzahlungen*
    from policy year 2, products/basisrente/technical-notes.md:867
    """
    if duration(t) < 1 or t >= proj_len():
        return 0.0
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if sales_channel() == "direkt":                                  # noqa: F821
        return 0.0
    if sales_channel() == "makler":                                  # noqa: F821
        rate = param("comm_renew_makler")                            # noqa: F821
    else:
        rate = param("comm_renew_prem_inst")                         # noqa: F821
    return rate * premiums(t)


def check_net_cf_resid(t):
    """The cash flow statement's residual in projection month t; zero everywhere.

    Reconstructs ``net_cf(t)`` from :func:`result_cf`'s **own published columns**, read
    through the core's ``result_cf_dict()`` —

        ``premiums - claims_death - claims_annuity - claims_survivor
        - expenses - commissions - net_cf``

    — rather than from the cells that produced them, so a column added to the frame but not
    to :func:`net_cf`, a mis-signed column, or a column whose cells and frame entry have
    drifted apart all leave a residual here.  ``pols_if`` and ``pols_paying`` are counts and
    are excluded from the identity by construction; the *Deckungskapital* is a balance on an
    annual clock and is not a column of this frame at all.

    The net cash flow itself is the core's: ``premiums`` less the three claim kinds, the
    expenses and the commissions.  ``expenses`` does **not** include the commission — the
    two are separate lines and each is subtracted once — and the *Deckungskapital* is a
    balance rather than a cash flow and enters nothing.  ``prem_total_pp`` enters nothing
    either: the BUZ premium buys a cover this model does not project.

    Behind the fixed columns, each column of the core's ``payment_columns()`` but
    ``premiums``, which carries its payments already, the columns the account movements and
    the further exits pay into: added where it is a column of ``payment_income_columns()``,
    subtracted where not, so an entry closes the identity without a change here; with no
    entry, no term.  The column is read from the frame, so it must be one of
    :func:`result_cf_columns`.

    Override reason: the identity is taken as the rebuilt flow less ``net_cf``, the reverse
    of the core's sign, products/basisrente/technical-notes.md:958
    """
    cf = result_cf_dict()
    rebuilt = (cf["premiums"][t]
               - cf["claims_death"][t] - cf["claims_annuity"][t] - cf["claims_survivor"][t]
               - cf["expenses"][t] - cf["commissions"][t])
    for column in payment_columns():                                 # noqa: F821
        if column == "premiums":
            continue
        if column in payment_income_columns():                       # noqa: F821
            rebuilt = rebuilt + cf[column][t]
        else:
            rebuilt = rebuilt - cf[column][t]
    return float(rebuilt - cf["net_cf"][t])


def check_net_cf():
    """True when the published cash flow statement reconciles in every projected month.

    **delib's first ruling**, required of every model in this library: the identity that
    reconstructs ``net_cf(t)`` from the statement's own parts, in code rather than in prose.
    :func:`check_net_cf_resid` gives the signed residual of the month that failed.

    The tolerance is ``roll_fwd_tol`` relative to the largest ``|net_cf|`` in the run, so
    it means the same thing on a 300 € contribution and on a 30 826 € one.

    Override reason: one tolerance over the run, roll_fwd_tol() times the largest
    abs(net_cf) of the run, products/basisrente/model.md:426
    """
    scale = max([1.0] + [abs(net_cf(t)) for t in range(proj_len())])
    return all(abs(check_net_cf_resid(t)) <= roll_fwd_tol() * scale   # noqa: F821
               for t in range(proj_len()))


def check_pols_roll_fwd_resid(t):
    """The policy-ledger residual in projection month t; zero everywhere.

    A **non-negative** residual, because it closes two identities at once and a signed sum
    could let them cancel.  The first term says the two ledgers exhaust the in-force
    count; the second and third say the in-force count decrements on **mortality alone**,
    the last of them saying in code that the *Beitragsfreistellung* leaves the total
    untouched::

        |pols_paying(t) + pols_paidup(t) - pols_if(t)|
        |pols_if(t + 1) - pols_if_at(t, "AFT_FREEZE")|
        |pols_if_at(t, "AFT_FREEZE") - pols_if(t) x (1 - mort_rate_mth(t))|

    The second is the one to stare at: ``bf_rate`` does not appear in it.  A
    *Beitragsfreistellung* is a transfer between the ledgers and not an exit, so a model
    that subtracts it from :func:`pols_if` — the second pitfall — fails here, and so does a
    misindexed recursion that rolls forward with ``mort_rate_mth(t + 1)``.  It is the
    **monthly** rate throughout: a roll-forward that used the annual ``mort_rate(t)`` here
    would fail in the first month of the projection.

    Where the core's ``exit_other_columns()`` names a further exit, the third term subtracts
    the exits of both ledgers, :func:`pols_exit_paying` and :func:`pols_exit_paidup`, from the
    survivors of the deaths, so they must sum to the core's ``pols_exit_other(t)`` that
    ``"AFT_FREEZE"`` subtracts; with none, no term.
    """
    left = pols_if(t) * (1.0 - mort_rate_mth(t))
    if exit_other_columns():                                         # noqa: F821
        left = left - pols_exit_paying(t) - pols_exit_paidup(t)
    return (abs(pols_paying(t) + pols_paidup(t) - pols_if(t))
            + abs(pols_if(t + 1) - pols_if_at(t, "AFT_FREEZE"))
            + abs(pols_if_at(t, "AFT_FREEZE") - left))


def check_pols_roll_fwd():
    """True when both policy-ledger identities close in every projected month."""
    scale = max(pols_if_init(), 1.0)
    return all(check_pols_roll_fwd_resid(t) <= roll_fwd_tol() * scale  # noqa: F821
               for t in range(proj_len()))


def check_av_roll_fwd_resid(k):
    """The *Deckungskapital* residual in projection **year** k; zero everywhere.

    The account is an annual construction — one premium, one set of charges and one
    interest credit per *Versicherungsjahr* — so its roll-forward is stated per year and
    this residual takes ``k``, not ``t``.  Before *Rentenbeginn*::

        av_at(k + 1, "BEF_PREM") - av_at(k, "AFT_INT") x (1 - mort_rate(12 k))

    the fund-level roll-forward on **mortality alone**, at the year's annual rate — which is
    exactly what the twelve monthly rates compound to, so the identity closes on the
    monthly grid with the annual arithmetic unchanged.  It holds across a
    *Beitragsfreistellung*, because a freeze moves reserve between the two blocks without
    removing any, and it holds whether or not the survivor rider is on, because the reserve
    of a policy terminated by death leaves the fund either way — as a claim where an
    eligible survivor exists, as a mortality profit where none does.  That is the
    arithmetic content of *nicht vererblich*.

    At ``k = k_conv()`` the residual is ``av_at(k, "AFT_INT")``: the conversion empties the
    account, so nothing is credited into it in the conversion year.  After it the residual
    adds ``av(k)`` as well, so a *Deckungskapital* surviving into the *Rentenphase* fails
    here.  A model that collapsed the paying and premium-free blocks into one average
    per-policy reserve fails at the first freeze.

    The movements of the core's ``account_move_columns()`` stand inside ``av_at(k,
    "AFT_INT")`` already, both stocks having taken them, so the identity reads them through
    the account; where ``exit_other_columns()`` names a further exit, the fund survives the
    year by :func:`exit_other_surv_y` beside the mortality, each exit taking its
    *Deckungskapital* with it.
    """
    if k < k_conv():
        survived = av_at(k, "AFT_INT") * (1.0 - mort_rate(12 * k))
        if exit_other_columns():                                     # noqa: F821
            survived = survived * exit_other_surv_y(k)
        return av_at(k + 1, "BEF_PREM") - survived
    if k == k_conv():
        return av_at(k, "AFT_INT")
    return av_at(k, "AFT_INT") + av(k)


def check_av_roll_fwd():
    """True when the *Deckungskapital* rolls forward and is emptied at *Rentenbeginn*."""
    return all(abs(check_av_roll_fwd_resid(k))
               <= roll_fwd_tol() * max(1.0, abs(av_at(k, "AFT_INT")), # noqa: F821
                                     abs(av(k)))
               for k in range(proj_len_y()))


def check_conversion_resid(k):
    """The conversion residual; zero at every k, and non-trivial only at ``k_conv()``.

    Inverts the conversion identity at ``T = k_conv()``::

        payout_guar_pp_mth(t_conv()) x pols_payout(t_conv()) x rf_unit
        / rentenfaktor_applied() - fund_at_conv()

    on the stream of the payout: the guaranteed annuity a month of the core's instalments
    times the count in payment at *Rentenbeginn*, less the *Bonusrente* a month allotted
    from surplus, ``bonus_mth``, which the conversion does not strike: the bonus is added
    to the guaranteed annuity and not to the fund

    so it catches a factor applied per policy instead of per fund, an ``ann_freq`` of 1
    where the annuity is monthly, and a ``rf_unit`` of 1 000 instead of 10 000.  Zero at
    every other ``k``, which is the second thing it asserts: the fund converts **exactly
    once**, at *Rentenbeginn*, and there is no second conversion, no partial commutation and
    no re-quotation.

    An **annual** residual, because the conversion is struck once on a balance the contract
    defines per *Versicherungsjahr*; the instalments it buys are monthly and are checked by
    :func:`check_annuity_roll_fwd`.

    Vacuously zero for a model point that opens in the *Rentenphase*, where the conversion
    happened before the valuation date, and on the neutral bonus column the bonus term is zero.
    """
    if k_conv() < 0 or k != k_conv():
        return 0.0
    if rentenfaktor_applied() <= 0.0:
        return 0.0
    t = t_conv()
    bonus_mth = 0.0
    if not is_payout_init():                                         # noqa: F821
        bonus_mth = max(0.0, float(model_point()["bonus_annuity_pp_init"])) / param("ann_freq")  # noqa: F821
    return ((payout_guar_pp_mth(t) - bonus_mth) * pols_payout(t) * param("rf_unit")   # noqa: F821
            / rentenfaktor_applied() - fund_at_conv())


def check_conversion():
    """True when the whole fund converts exactly once, at *Rentenbeginn*."""
    scale = max(1.0, abs(fund_at_conv()))
    return all(abs(check_conversion_resid(k)) <= roll_fwd_tol() * scale  # noqa: F821
               for k in range(proj_len_y()))


def check_no_capital_resid(t):
    """The *nicht kapitalisierbar* residual in projection month t; zero everywhere.

    A **non-negative** residual with two limbs:

    * ``|claims(t, "DEATH")|`` wherever the survivor rider is off (``survivor_share =
      0``) or ``t >= t_conv()``.  A death before *Rentenbeginn* pays **nothing** in the base
      design, and after *Rentenbeginn* the annuity simply stops; paying anything there is
      the ninth pitfall.
    * ``|claims(t) - claims(t, "DEATH") - claims(t, "ANNUITY") - claims(t, "SURVIVOR")|``,
      which asserts that there is **no fourth kind of payment**.  No surrender value, no
      *Rückkaufswert*, no *Kapitalwahlrecht*, no *Teilkapitalauszahlung* and no commutation
      of a *Rentengarantiezeit* exist on this product, so the only things this model can
      pay are a monthly annuity instalment, a guarantee continuation and a survivor's single
      premium.  The *Kleinbetragsrenten-Abfindung* is absent too, but by standardization
      rather than by prohibition — Schicht 1 does permit it — so this residual records a
      property of **this implementation** and not of the statute.

    * in the deferment, the core's streams of the payout, ``|claims_annuity(t)|``,
      ``|claims_annuity_bonus(t)|``, ``|claims_guarantee(t)|`` and ``|claims_survivor(t)|``:
      nothing of the annuity is paid before *Rentenbeginn*.

    Stated per month, because it is a statement about payments and payments are monthly.

    The payments of the core's account movements and further exits are allowed: they are
    no claim kind, and each stands in the result column its entry names
    (``payment_columns()``), where a third limb, read only where an entry names a column,
    holds the column of the frame to the entries' payment ``column_payment(t, column)``,
    so that nothing but the entries pays there.

    The absence of a ``claims_lapse`` column, a ``cv_pp`` cells and a ``lapse_rate`` cells
    is asserted in the product's own test module, because it is an absence and cannot be
    computed here.
    """
    resid = abs(claims(t) - claims(t, "DEATH") - claims(t, "ANNUITY")
                - claims(t, "SURVIVOR"))
    if float(model_point()["survivor_share"]) <= 0.0 or not in_deferment(t):  # noqa: F821
        resid += abs(claims(t, "DEATH"))
    if in_deferment(t):                                              # noqa: F821
        resid += (abs(claims_annuity(t)) + abs(claims_annuity_bonus(t))           # noqa: F821
                  + abs(claims_guarantee(t)) + abs(claims_survivor(t)))           # noqa: F821
    if payment_columns():                                            # noqa: F821
        cf = result_cf_dict()                                        # noqa: F821
        for column in payment_columns():                             # noqa: F821
            if column != "premiums":
                resid += abs(cf[column][t] - column_payment(t, column))  # noqa: F821
    return resid


def check_no_capital():
    """True when no payment other than a permitted annuity or survivor benefit is made."""
    scale = max([1.0] + [abs(claims(t)) for t in range(proj_len())])
    return all(check_no_capital_resid(t) <= roll_fwd_tol() * scale    # noqa: F821
               for t in range(proj_len()))


def check_annuity_roll_fwd_resid(k):
    """The annuity and *Rentengarantiezeit* residual in projection year k; zero everywhere.

    A **non-negative** residual with four limbs, stated per year because the annuity is
    struck once and uplifted once a year while its instalments are monthly:

    * inside the payout phase, ``|ann_pp(k) - ann_pp(k - 1) x (1 + ann_bonus_rate(k - 1))|``
      — the *Überschussrente* compounds and nothing else touches the annuity once it is
      struck; on a use other than ``teildynamisch`` instead, from ``k >= start``,
      ``|ann_pp(k) - ann_guar_pp() - ann_sur_pp(k)|``, except in the year ``k = start`` of a
      point in payment at the valuation date;
    * before it, ``|ann_pp(k)|`` and the year's ``|pols_gtd(t)|`` — nothing is in payment
      before *Rentenbeginn*;
    * ``|12 x ann_mth_pp(t) - ann_pp(k)|`` over the year's months — the twelve instalments
      of a payout year are equal and are exactly the annual amount, so the uplift steps on
      the anniversary and nowhere else;
    * after ``gtd_end_t()``, ``|pols_gtd(t)|`` — the *Rentengarantiezeit* runs from
      *Rentenbeginn*, not from each death, so every continuation ends on the same date, and
      on this grid that date is the end of the ``12m``-th instalment;
    * the core's instalments: in a pay month of the payout the guaranteed and the surplus
      instalment ``payout_guar_inst_pp(t) + payout_sur_inst_pp(t)`` are the monthly amount
      times the share annuitised, the escalation and the months of the instalment, and the
      guaranteed one alone is the level guaranteed annuity ``payout_guar_pp()`` so; in every
      other month, and before *Rentenbeginn*, no instalment falls.
    """
    start = max(0, k_conv())
    resid = 0.0
    if k < start:
        resid += abs(ann_pp(k))
    elif surplus_use_payout() == "teildynamisch":                    # noqa: F821
        if k > start:
            resid += abs(ann_pp(k) - ann_pp(k - 1) * (1.0 + ann_bonus_rate(k - 1)))
    elif k > start or not is_payout_init():                          # noqa: F821
        resid += abs(ann_pp(k) - ann_guar_pp() - ann_sur_pp(k))
    for t in range(12 * k, 12 * k + 12):
        if k < start or t > gtd_end_t():
            resid += abs(pols_gtd(t))
        paid = payout_guar_inst_pp(t) + payout_sur_inst_pp(t)        # noqa: F821
        if k >= start:
            resid += abs(param("ann_freq") * ann_mth_pp(t) - ann_pp(k))       # noqa: F821
            if is_annuity_pay_month(t):                              # noqa: F821
                rhythm = annuity_esc_factor(t) * annuity_cycle()     # noqa: F821
                resid += abs(paid - ann_mth_pp(t) * annuitised_share() * rhythm)  # noqa: F821
                resid += abs(payout_guar_inst_pp(t) - payout_guar_pp()  # noqa: F821
                             * annuitised_share() * rhythm)          # noqa: F821
                continue
        resid += abs(paid)
    return resid


def check_annuity_roll_fwd():
    """True when the annuity compounds and the guarantee window closes on time."""
    scale = max(1.0, abs(ann_pp(max(0, k_conv()))))
    return all(check_annuity_roll_fwd_resid(k) <= roll_fwd_tol() * scale  # noqa: F821
               for k in range(proj_len_y()))


# ----------------------------------------
# The reserve and the Zinszusatzreserve


def res_by_account(t):
    """Whether the reserve of month t is the account: the *Aufschubphase*, the core's
    ``in_deferment(t)``.

    Override reason: in the Aufschubphase the *Deckungskapital* of the Basisrente is its
    account :func:`av` (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    return in_deferment(t)                                           # noqa: F821


def res_account_pp(t):
    """The account per policy at the start of month t: the whole *Deckungskapital*
    :func:`av` of the projection year month t lies in, the premium-paying and the
    premium-free block, per policy in force at the start of that year, ``pols_if(12 k)``;
    0.0 where none is in force.

    The clock is the valuation date's: ``k = proj_year(t)``, the account's years counting
    from ``t = 0``.  On a point that opens premium-paying it is :func:`av_pp` until the first
    *Beitragsfreistellung*, on one that opens *beitragsfrei* the block's balance per policy.

    Override reason: the account of the Basisrente is an annual construction in two blocks,
    struck at the anniversary of the valuation clock (docs/core.md, "The reserve and the
    Zinszusatzreserve", rule 2)
    """
    k = proj_year(t)                                                 # noqa: F821
    count = pols_if(12 * k)
    if count <= 0.0:
        return 0.0
    return av(k) / count


def res_prem_pp(t):
    """The net inflow to the account per policy in the first month of a projection year of
    the *Aufschubphase*, :func:`prem_to_av_pp`: the premium and the *Zuzahlung* after the
    charges, on a point that opens *beitragsfrei* the *Stückkosten* alone, negative; 0.0 in
    every other month and in payment.

    The block the point opens in: the *Beitragsfreistellung* by :func:`bf_rate` is a
    behaviour of the best estimate and no flow the account guarantees; an agreed one, a
    deferral or a pause enters through :func:`prem_pp`, the agreed premium times the core's
    ``prem_flow_share_y``.

    Override reason: the guaranteed flows the account finances start from the year's net
    inflow to the account (docs/core.md, "The reserve and the Zinszusatzreserve", rule 2)
    """
    if not in_deferment(t) or t % 12 != 0:                           # noqa: F821
        return 0.0
    return prem_to_av_pp(proj_year(t))                               # noqa: F821


def res_guar_pp_mth(t):
    """The guaranteed annuity the reserve stands on: the core's
    ``res_capital_annuity_pp_mth(t)``, the guaranteed capital at *Rentenbeginn* at the
    guaranteed *Rentenfaktor*, times the reduction :func:`rf_option_factor` the options buy;
    on a point in payment the stated annuity alone.

    Override reason: the reserve values the annuity the account guarantees, not the one
    struck on the fund with its surplus and the current factor, and the options of the
    Basisrente are paid out of the factor (docs/core.md, "The reserve and the
    Zinszusatzreserve", rule 2)
    """
    if is_payout_init():                                             # noqa: F821
        return res_capital_annuity_pp_mth(t)                         # noqa: F821
    return res_capital_annuity_pp_mth(t) * rf_option_factor()        # noqa: F821


def res_payment_pp(t):
    """The guaranteed instalment in advance, the core's ``res_payout_payment_pp(t)``.

    Override reason: in payment the reserve stands on the guaranteed annuity (docs/core.md,
    "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_payment_pp(t)                                  # noqa: F821


def res_survival_pp(t):
    """The guaranteed instalment in arrears, the core's ``res_payout_survival_pp(t)``.

    Override reason: an instalment in arrears is paid at the end of its month to those alive
    (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    return res_payout_survival_pp(t)                                 # noqa: F821


def res_death_pp(t):
    """The value at the end of month t of a death in it.

    In the *Aufschubphase*, where the survivor rider is on (``survivor_share`` above 0), the
    guaranteed capital at the end of the projection year, the core's
    ``res_guar_capital_pp(12 (k + 1))``, weighted by ``elig_surv_prob``, as :func:`claims`
    releases the account of a death; 0.0 without the rider, the entitlement being *nicht
    vererblich*.  In payment the rest of the guarantee :func:`res_guarantee_rest_pp`,
    weighted by ``elig_surv_prob``, as :func:`pols_gtd` continues it to a permitted survivor
    alone, and the core's survivor's annuity ``res_survivor_pp(t)``; no refund, Basis paying
    none on any form.

    Override reason: the death benefit the account finances and the states after a death in
    payment (docs/core.md, "The reserve and the Zinszusatzreserve", rules 1 and 2)
    """
    if in_deferment(t):                                              # noqa: F821
        if float(model_point()["survivor_share"]) <= 0.0:            # noqa: F821
            return 0.0
        k = proj_year(t)                                             # noqa: F821
        return param("elig_surv_prob") * res_guar_capital_pp(12 * (k + 1))  # noqa: F821
    rest = res_guarantee_rest_pp(t)
    if rest != 0.0:
        rest = param("elig_surv_prob") * rest                        # noqa: F821
    return rest + res_survivor_pp(t)                                 # noqa: F821


def res_guarantee_rest_pp(t):
    """The value at the end of month t of the guarantee left after a death of the annuitant
    in it, per death: in a month in payment whose annuitant lives at its start and whose
    guarantee runs (the core's ``is_guarantee_running(t)``), the core's
    ``res_guarantee_rest_values()`` at month t + 1, 0.0 behind the frame, and in arrears the
    instalment of month t itself; 0.0 in every other month.

    Override reason: the guarantee of the Basisrente runs on after every death in payment,
    whatever ``annuity_death_form`` states, which Basis does not read (docs/core.md, "The
    Basisrente on the payout of the core")
    """
    if claim_status_mth(t) != "annuity" or not is_in_payout(t):      # noqa: F821
        return 0.0
    if not is_guarantee_running(t):                                  # noqa: F821
        return 0.0
    rest = 0.0
    if t + 1 < proj_len():                                           # noqa: F821
        rest = res_guarantee_rest_values()[t + 1 - t_start()]        # noqa: F821
    if annuity_timing() == "arrears":                                # noqa: F821
        return res_guar_inst_pp(t) + rest                            # noqa: F821
    return rest


def res_mort_mth(t):
    """The first-order death probability of the reserve: in the *Aufschubphase* the annual
    tariff's ``res_mort_tariff_mth(t)``, the year's deaths at its end, as the account is
    struck per *Versicherungsjahr*; in payment the core's ``res_annuitant_mort_mth(t)``; 0.0
    in the run-off of the guarantee.

    Override reason: the Aufschubphase is an annual account, the payout a monthly annuity on
    the annuity role (docs/core.md, "The reserve and the Zinszusatzreserve", rule 1)
    """
    if in_deferment(t):                                              # noqa: F821
        return res_mort_tariff_mth(t)                                # noqa: F821
    if claim_status_mth(t) != "annuity":                             # noqa: F821
        return 0.0
    return res_annuitant_mort_mth(t)                                 # noqa: F821


def premiums_topup(t):
    """The *Zuzahlungen* collected in month t, apart from the *laufende Beiträge*; 0.

    A result column of the schema of the result tables, of this product class alone, which
    no formula computes yet: zero in every month.
    """
    return 0.0


def result_cf_columns():
    """The columns of :func:`result_cf`, ``(label, cell)`` pairs in their order.

    The frame is the table of cash flows, indexed by projection **month** t.

    ``pols_if`` is the start-of-month count and the weight applied to every cash flow on the
    same row; ``pols_paying`` is the premium-paying subset and the weight on the premium
    column, which is non-zero only in the first month of a projection year and holds the
    *laufender Beitrag* and the *Zuzahlung*.  Column 3 enters ``net_cf`` positively and
    columns 4 to 8 negatively.  ``liability_cf`` is ``net_cf`` outgo-positive.

    The *Deckungskapital* is **not** a column here.  It is a balance on the annual clock —
    one premium, one set of charges and one interest credit per *Versicherungsjahr* — and it
    lives in :func:`result_pols` beside the rates and per-policy amounts that move with it.
    A balance in a monthly cash flow statement would invite exactly the summation that is a
    category error.

    ``claims_death`` is structurally zero wherever ``survivor_share = 0`` and
    ``claims_survivor`` wherever ``guarantee_period_y = 0``; both are published rather than
    dropped, because a column of zeros states the product fact where a missing column
    would only hide it.  There is **no ``claims_lapse`` column and no surrender column of
    any name**: the entitlement is *nicht kapitalisierbar*.

    The frame runs ``t = 0 ... proj_len() - 1`` and stops, so ``len(result_cf())`` is
    ``proj_len()``.  At ``t = proj_len() - 1`` the last survivor dies, and there is no tail
    state, no maturity payment and nothing left to pay.  :func:`result_cf_annual` is the
    same stream summed into projection years, which is the view the technical notes print.

    Behind the statement stand the result columns of the schema build: the core's reserve
    ``res_tariff`` and *Zinszusatzreserve* ``zzr``, on the hooks of the reserve (the account
    in the *Aufschubphase*, the guaranteed annuity in payment), and ``claims_rider``,
    ``claims_commutation``, ``transfer_in``, ``transfer_out``, ``fees_event`` and
    ``premiums_topup``, each zero in every month, since no formula computes it yet; none
    enters ``net_cf`` or a check.

    Override reason: the statement carries the premium-paying count and the three claim
    kinds of a *Basisrente*, products/basisrente/technical-notes.md:906-915
    """
    return (
        ("pols_if", pols_if),                                        # noqa: F821
        ("pols_paying", pols_paying),                                # noqa: F821
        ("premiums", premiums),                                      # noqa: F821
        ("claims_death", lambda t: claims(t, "DEATH")),              # noqa: F821
        ("claims_annuity", lambda t: claims(t, "ANNUITY")),          # noqa: F821
        ("claims_survivor", lambda t: claims(t, "SURVIVOR")),        # noqa: F821
        ("expenses", expenses),                                      # noqa: F821
        ("commissions", commissions),                                # noqa: F821
        ("net_cf", net_cf),                                          # noqa: F821
        ("liability_cf", liability_cf),                              # noqa: F821
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("claims_commutation", claims_commutation),                  # noqa: F821
        ("transfer_in", transfer_in),                                # noqa: F821
        ("transfer_out", transfer_out),                              # noqa: F821
        ("fees_event", fees_event),                                  # noqa: F821
        ("premiums_topup", premiums_topup),                          # noqa: F821
    )


def result_cf_annual():
    """:func:`result_cf` summed into projection years, indexed by k.

    The six cash flow columns are **summed** over the twelve months of each projection
    year and the two counts are taken at the year's **start**, which is what they are
    everywhere else in the model.  It is a regrouping of the monthly frame and not a second
    projection: no cells is evaluated on a different basis to produce it.

    Indexed by the projection year ``k`` rather than by the policy year, because everything
    annual in this model is keyed to the projection — the declared rate, the expense
    inflation and the *Überschussrente* all count from the valuation date — and because ``k``
    is the annual-step model's own ``t``, so ``result_cf_annual().loc[k]`` is that model's
    row ``k`` and the two can be read side by side.  ``policy_year`` is published as a
    column of :func:`result_pols` for a reader who needs the contractual label.

    The *Aufschubphase* rows reproduce the annual-step model's on the premium, which
    holds the *Zuzahlung*, and the commission, which fall on the anniversary and are
    weighted by a count the finer grid does not change.  The annuity rows do not and are not
    meant to: the instalments are monthly now, and a life that dies during a payout year is
    no longer paid the whole of it.

    Override reason: indexed by the projection year k of the valuation clock, the
    annual-step model's own t, and summed over each year's twelve-month slice,
    products/basisrente/technical-notes.md:941
    """
    ks = list(range(proj_len_y()))
    flows = ["premiums", "claims_death", "claims_annuity",
             "claims_survivor", "expenses", "commissions", "net_cf", "liability_cf"]
    df = result_cf()
    out = {"pols_if": [pols_if(12 * k) for k in ks],
           "pols_paying": [pols_paying(12 * k) for k in ks]}
    for col in flows:
        out[col] = [float(df[col].iloc[12 * k:12 * k + 12].sum()) for k in ks]
    return pd.DataFrame(out, index=pd.Index(ks, name="k"))           # noqa: F821


def result_pols():
    """Result table of the annual state, indexed by projection year k.

    The companion to :func:`result_cf`, and the model's **annual** view: the two policy
    ledgers at the start of the year and the transfers between them, the decrement and
    crediting rates the year is run on, the per-policy premium and *Zuzahlung*, the
    *Deckungskapital* of the premium-paying cohort and of the fund, and the annual annuity
    with the monthly instalment it is paid in.

    Every rate here is the **annual** one: ``mort_rate`` is the year's death rate and
    ``mort_rate_mth`` the twelfth the recursion applies, and the two are printed together
    because confusing them is the easiest way to break a monthly model of an annual product.
    ``pols_death`` and ``pols_freeze`` are the year's **totals** — the deaths summed over its
    twelve months, the freezes falling in its last — so the columns reconcile with the
    ledgers beside them.

    ``policy_year`` is the contractual 1-based label, which is ``k + 1`` only for a model
    point projected from issue.

    Override reason: the frame is the annual state, indexed by the projection year k, with the
    year's deaths and freezes summed over its months, products/basisrente/technical-notes.md:944
    """
    ks = list(range(proj_len_y()))
    return pd.DataFrame(                                             # noqa: F821
        {
            "policy_year": [policy_year_y(k) for k in ks],
            "age": [age_y(k) for k in ks],
            "pols_if": [pols_if(12 * k) for k in ks],
            "pols_paidup": [pols_paidup(12 * k) for k in ks],
            "pols_death": [sum(pols_death(t) for t in range(12 * k, 12 * k + 12))
                           for k in ks],
            "pols_freeze": [sum(pols_freeze(t) for t in range(12 * k, 12 * k + 12))
                            for k in ks],
            "pols_gtd": [pols_gtd(12 * k) for k in ks],
            "mort_rate": [mort_rate(12 * k) for k in ks],
            "mort_rate_mth": [mort_rate_mth(12 * k) for k in ks],
            "bf_rate": [bf_rate(12 * k) for k in ks],
            "cred_rate": [cred_rate(k) for k in ks],
            "prem_pp": [prem_pp(k) for k in ks],
            "zuz_pp": [zuz_pp(k) for k in ks],
            "prem_to_av_pp": [prem_to_av_pp(k) for k in ks],
            "av_pp": [av_pp(k) for k in ks],
            "av": [av(k) for k in ks],
            "ann_pp": [ann_pp(k) for k in ks],
            "ann_mth_pp": [ann_mth_pp(12 * k) for k in ks],
        },
        index=pd.Index(ks, name="k"),                                # noqa: F821
    )


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1


pd = ("Module", "pandas")
