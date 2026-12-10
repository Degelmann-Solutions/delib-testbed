# modelx: pseudo-python
# This file is part of a modelx model.
# It can be imported as a Python module, but functions defined herein
# are model formulas and may not be executable as standard Python.

"""The by-policy projection of the :mod:`~.KLV_DE_S` model.

The Space is parameterized by ``point_id``, so ``Projection[1]`` is an ItemSpace
projecting model point 1::

    >>> Projection[1].result_cf()          # the worked example's anchor cell
    >>> Projection.point_id = 8            # or switch the default

``t`` counts **policy months, 0-based and measured from issue**: month ``t`` runs from time
``t`` to time ``t + 1``, so ``t = 0`` is the first policy month and the frame runs
``t = t_start() ... proj_len() - 1`` contiguously, with ``t_start() = 12 * duration_init()``
and ``proj_len() = 12 * policy_term()`` — 300 on the anchor cell — the frame's **exclusive**
end. The *Ablauf* falls at the end of the last month. **There is no ``t = proj_len()`` row.**

.. rubric:: Two clocks, and which cells carries which

**A monthly grid is not a monthly product, and on this one almost nothing is monthly.** The
whole *Überschussbeteiligung* is an annual statement — the *laufende Verzinsung* is declared
for a *Versicherungsjahr*, the *Schlussüberschussanteilsatz* accrues on that year's closing
*Deckungskapital*, the *Ansammlungszins* is an annual rate — and so is everything the tariff
defines: an annual *Rechnungszins*, an annual first-order table, a Fackler roll-forward from
one anniversary to the next, the § 169 Abs. 3 five-year spreading, the *Beitragsfreistellung*
election at the end of a *Versicherungsperiode*. None of that becomes monthly. What the finer
grid resolves is everything that is **not** contractually annual: the *Beitrag* the contract
bills in instalments, the insurer's running expense, and the decrements, which now fall in
the month they happen and are paid the balances standing at the last anniversary.

So the argument of a cells says which clock it is on:

* cells that state an **annual account** take ``k``, the 0-based policy year — the whole
  pricing block, :func:`res_net_pp`, :func:`res_zill_pp`, :func:`res_min_pp`, :func:`res_pp`,
  :func:`res_pp_at`, :func:`res_guar_pp`, :func:`pu_single_prem`, :func:`is_paid_up`,
  :func:`bfz_uplift_pp`, :func:`decl_rate`, :func:`term_rate`, :func:`ans_rate`,
  :func:`surplus_base_pp`, :func:`surplus_credit_pp`, :func:`base_surplus_pp`, :func:`av_sur_pp`, :func:`term_bonus_pp`,
  :func:`bonus_si_pp`, :func:`prem_rebate_pp`, :func:`prem_pp`, :func:`prem_paid_pp`
  and :func:`stornoabzug_rate`;
* cells that state a **month** take ``t`` — the in force, the claims, the instalments, every
  ``result_cf()`` column, the expense inflation of the *Stückkosten* :func:`stueck_infl_factor`, and the ``*_close_pp`` cells that say what a mid-month exit is paid;
* the **decrement rates take ``t`` and return the year's annual rate**, which is the
  library-wide convention and is not the same thing as an annual statement.

``duration(t) = t // 12`` is the bridge: it is the completed policy years at the start of
month ``t``, and it is what a month resolves to when it reaches an annual cells.
``policy_year(t) = duration(t) + 1`` is the contractual 1-based label the input tables are
keyed on, ``age(t) = age_y(duration(t))`` steps on the anniversary, and
``is_anniv(t) = (t % 12 == 11)`` marks the month the annual machinery acts in. The frame is
indexed by ``t``; the policy year is derived and never indexed by.

The two-speed structure that follows is the library's convention: :func:`mort_rate` and
:func:`lapse_rate` are the **annual** rates of the policy year containing month ``t`` — the
vectors the technical notes tabulate — and :func:`mort_rate_mth` and :func:`lapse_rate_mth`
are the monthly rates actually applied, each ``1 - (1 - r)^(1/12)``, so that twelve of them
compound back to exactly the year's rate. That is what leaves the annual layer untouched:
``pols_if(12k)`` here is the annual-step model's own ``pols_if(k)``, so every reserve, every
declared credit and every ledger balance is the same number on the two grids.

.. rubric:: Input data

Inputs are **external files**: plain CSVs living in the model folder's parent directory,
``products/kapitallebensversicherung/``, read at run time rather than stored inside the
model. The model folder therefore holds nothing but formulas — no ``_data/``, no IOSpec, no
embedded values — so a diff of the model shows logic changes only, and an input can be
edited or swapped without rewriting the model. This follows ``annuallife.TradLife_A``;
contrast ``basiclife.BasicTerm_S``, which keeps its inputs *inside* the model through
modelx's IOSpec machinery.

The consequence worth knowing: **the model is not portable on its own.** Copying the
``KLV_DE_S`` folder without its parent's CSVs produces a model that reads and then fails on
first evaluation.

Each table has a filename Reference and a reader Cells, both on :mod:`~.KLV_DE_S.Data`,
reached here through the ``data`` Reference:

========================  =================================  ==========================
Reference                 Cells                              File
========================  =================================  ==========================
model_point_file          data.model_point_table()           model_point_table.csv
lapse_file                data.lapse_table()                 lapse_table.csv
surplus_rate_file         data.surplus_rate_table()          surplus_rate_table.csv
prem_freq_file            data.prem_freq_table()             prem_freq_table.csv
deckrv_file               data.deckrv_table()                deckrv_table.csv
benefit_exclusion_file    data.benefit_exclusion_table()     benefit_exclusion_table.csv
param_file                data.param()                       param_tariff_type.csv
========================  =================================  ==========================

.. rubric:: Naming

Cells names follow lifelib's ``basiclife.BasicTerm_S`` and ``savings.CashValue_SE``
wherever those models have an analogue — ``pols_*`` for policy counts, plural nouns for
cash flows, ``*_rate`` for rates, ``*_pp`` for per-policy amounts, ``claims(t, kind)`` with
an uppercase ``kind`` string, ``*_at(t, timing)`` for the within-year reads. The technical
notes use compact actuarial symbols instead. The mapping is:

==================  =====================================  ====================================
Notes symbol        Cells                                  Meaning
==================  =====================================  ====================================
(none)              model_point()                          The selected model point row
n                   proj_len_y()                           Policy years = policy_term
12 n                proj_len()                             Projected months; frame end
(none)              t_start()                              First projected month index
(none)              k_start()                              First projected policy year
m                   prem_term()                            Beitragszahlungsdauer
(none)              duration_mth(t)                        Completed policy months, = t
k                   duration(t)                            Completed policy years, t // 12
(none)              is_anniv(t)                            Last month of a policy year
x(t), x(k)          age(t), age_y(k)                       Attained age, on each clock
y(t) = k + 1        policy_year(t)                         Contractual 1-based policy year
SE                  sum_assured()                          Guaranteed Erlebensfallleistung
SD                  sum_death()                            Guaranteed Todesfallleistung
i1                  int_rate(purpose)                      First-order interest rate
v1^k                disc_factor(k, purpose)                First-order discount factor
kpx                 pols_tariff(k, purpose)                First-order survival from issue
q1(x)               mort_rate_tariff_at_age(x, purpose)    First-order tariff rate at age
                                                           x - the unisex blend of the
                                                           tariff's table, or the own sex's
                                                           rate before 2013, which prices
                                                           and reserves; the core's cell
(table)             mort_rate_at_age(x)                    Sex-specific rate of the
                                                           tariff's table at age x,
                                                           tables.q; the core's cell
(table)             mort_rate_base(t)                      Sex-specific annual table rate
q(t)                mort_rate(t)                           Best-estimate annual mortality
qm(t)               mort_rate_mth(t)                       The same, applied in month t
f                   rating_factor()                        Risikozuschlag on the death leg
(none)              rating_age_shift()                     Age shift of a substandard risk, years
alpha, beta, gamma  alpha_rate(purpose),                   Zillmersatz; premium loading;
                    load_admin_prem_inst(purpose),         sum-insured loading, of the
                    load_admin_sum_ann(purpose)            costs of a purpose
phi                 prem_freq_load()                       Ratenzahlungszuschlag of the model point's frequency
(phi, month t)      prem_freq_load_mth(t)                  The same for the frequency in force in month t (footnote 64)
(frequency)         prem_freq_changes()                    The agreed change: (12 k + 1, prem_freq_next) from change_m
(makler)            surcharge_pp(), surcharge_years()      Makler surcharge per year, years k < s
(direkt)            acq_run_prem_rate()                    Running Abschlusskosten, share of each premium
(net)               is_net_tariff()                        Nettotarif: no acquisition cost, no commission
(kollektiv)         is_kollektiv(), tier_cost_share()      Group tariff: one half of Abschlusskosten, Abschlussprovision, Stückkosten (footnote 85)
(single)            is_single()                            Einmalbeitrag: prem_term_m 12
(single)            acq_single_pp()                        One-off 3 % of the Einmalbeitrag, at issue
(none)              instalments()                          Payments a year of the model point's frequency
(none)              instalments_mth(t)                     Payments a year in force in month t
(pricing)           tariff_death_pv(purpose),              The equivalence's parts, on
                    tariff_maturity_pv(purpose),           the bases of a purpose
                    tariff_benefit_pv(purpose),
                    tariff_annuity(purpose),
                    tariff_term_annuity(purpose)
B                   prem_gross_level_pp()                  Annual Bruttobeitrag before phi
BS                  beitragssumme()                        Beitragssumme = B x m
A                   zillmer_amount(purpose)                Zillmered acquisition cost; its base
                                                           is BS, or SA for 1942, 1967, 1987
P^n                 prem_net_level_pp(purpose)             Net level premium
P^Z                 prem_zill_pp()                         Zillmer premium
(prospective)       pv_benefit_fut(k, purpose),            The reserve's parts, on the
                    ann_due_prem_fut(k, purpose)           bases of a purpose
V^n, V^Z, V^min     res_net_pp(k, purpose),                The three constructions
                    res_zill_pp(k, purpose),
                    res_min_pp(k, purpose)
V(k)                res_pp(k, purpose)                     Deckungskapital at start of year k
(within year)       res_pp_at(k, timing)                   BEF_PREM / AFT_PREM / AFT_INT
(none)              manual_adj_pp_init()                   Manual correction of the opening value, added to the reserve at t_start()
(none)              manual_adj_res_pp(k)                   The same carried in the reserve (purpose res) at the start of year k
G(k)                res_guar_pp(k)                         Section 169 value at end of year k
(closing)           res_guar_close_pp(t)                   The same, standing at end of month t
(surr closing)      surr_guar_close_pp(t)                  The same for a surrender: interpolated between the anniversaries for a monthly payer (footnote 116)
RK(t)               surr_value_pp(t)                       Rueckkaufswert payable in month t
(open cost)         acq_open_bal_pp(t)                     Open acquisition cost standing at end of t, deducted from RK(t)
(unit paid-up)      pu_single_prem(k, p)                   Single premium for one unit
(none)              bfz_si_pp()                            Beitragsfreie Versicherungssumme
(none)              bfz_uplift_pp(k)                       Section 169 uplift on election
(none)              bfz_res_month_pp(t)                    Reserve jump of the election, a flow of the month before
(none)              is_paid_up(k)                          Whether the contract is beitragsfrei
(none)              bfz_fails()                            Whether the election became a surrender
(none)              bfz_share()                            Share made paid-up by the election, 1 whole, below 1 partial
(none)              pu_share(k)                            Paid-up share of the contract at the start of year k, 0 to 1
(none)              sum_insured_pp(k)                      Guaranteed sum insured, the two parts blended
(none)              res_paid_up_pp(k)                      Paid-up part of the reserve, for the administration cost
d(k)                decl_rate(k)                           Declared laufende Verzinsung
z(k)                zins_ueberschuss_rate(k)               Interest surplus rate
s(k)                term_rate(k)                           Schlussueberschussanteilsatz
a(k)                ans_rate(k)                            Ansammlungszinssatz: Gesamtverzinsung less 0,2 pp, at least rechnungszins
(base)              surplus_base_pp(k)                     Deckungskapital at allocation
C(k)                surplus_credit_pp(k)                   Surplus allocated for year k, the declared surplus less D(k)
D(k)                surplus_direct_pp(k)                   Direktgutschrift of year k: a quarter of the interest surplus, paid out at once
(closing)           direct_paid_pp(t)                      The same, paid at the anniversary that closes the year
(none)              base_surplus_pp(k)                     Grundüberschuss in C(k), 1 ‰ of SA
S(k)                term_bonus_pp(k)                       Accrued Schlussueberschussanteil
(closing)           term_bonus_close_pp(t)                 The same, standing at end of month t
U(k)                av_sur_pp(k)                           Ueberschussguthaben per policy
(within year)       av_sur_pp_at(k, timing)                BEF_INT / AFT_INT / AFT_CREDIT
(closing)           av_sur_close_pp(t)                     The same, standing at end of month t
(aggregate)         av_sur(k), av_sur_at(k, timing)        The same, times pols_if(12k)
Z(k)                bonus_si_pp(k)                         Bonus sum insured
(closing)           bonus_si_close_pp(t)                   The same, standing at end of month t
BR(k)               bonus_res_pp(k)                        Own reserve of the bonus sum (generation 2025 basis)
(offset)            prem_rebate_pp(k)                      Beitragsverrechnung offset
B phi               prem_pp(k)                             Annual Zahlbeitrag before the offset
(none)              prem_paid_pp(k)                        Annual Zahlbeitrag after it
(none)              prem_cycle_mth(t), prem_due(t)         The instalment cycle in force in month t
(none)              prem_charged_inst_pp(t)                Instalment charged in month t
(none)              prem_inst_pp(t)                        Instalment collected in month t
(none)              prem_owed_inst_pp(t)                   Instalment owed, not collected, in arrears
(none)              arrears_accrued_pp(t)                  Arrears accrued to month t, per policy
(none)              premiums(t)                            Premium income in month t
(none)              prem_settled_pp(t)                     Premium settled in month t, per policy, for the cumulative sum
(none)              prem_cum_pp(t)                         Aufgelaufene Beitragssumme per policy at end of t, from prem_cum_pp_init
w(t)                lapse_rate(t)                          Annual surrender rate of the year
wm(t)               lapse_rate_mth(t)                      The same, applied in month t
sigma(k)            stornoabzug_rate(k)                    Stornoabzug rate
(none)              stornoabzug_prem_pp(t)                 Stornoabzug on outstanding premiums, per policy (1942, 1967, 1987)
(none)              stornoabzug_fix_pp()                   Fixed Stornoabzug, per policy, euros (tariff sterbegeld)
l(t)                pols_if(t)                             In force at the start of month t
(within month)      pols_if_at(t, timing)                  BEF_DECR / AFT_DEATH / AFT_DECR
(exits)             pols_death(t), pols_lapse(t),          Expected exits in month t
                    pols_maturity(t)
(none)              benefit_full_pp(t)                     Full death benefit before 161
(none)              benefit_death_pp(t)                    What a death claim pays
(none)              death_leg_pp(t)                        Death claim off the 161 share; premiums paid in the Wartezeit (sterbegeld) and on every death (erleben_brg); larger of benefit and premiums under premium_refund (every tariff)
(none)              tariff_vl(), vl_prem_floor_pp(t),      Tariff vl: Rückkaufswert at least vl_prem_floor_share of the premiums paid to date (surr_value_pp); beitragsfreie Summe at least that share (bfz_si_pp, bfz_uplift_pp); footnote 83
                    vl_paid_up_floor_pp()
(none)              benefit_maturity_pp(t)                 What the Ablauf pays
(none)              kulanz_rate(), kulanz_pp(t)            Kulanzgutschrift at the Ablauf under sonder_b: 1 % of the sum insured, in the Ablauf before the set-off
(none)              arrears_bal_pp(t)                      Premium arrears set off at an exit in month t
(none)              setoff_pp(t)                           Premium owed and policy loan set off at an exit in month t: arrears, deferred stock, loan
(none)              loan_pp_init(), loan_rate()            Policy loan per policy at the valuation date; its rate a year
(none)              loan_int_pp(t)                         Loan interest due in month t, per policy, paid in advance at each policy year
(none)              loan_bal_pp(t)                         Policy loan standing at end of t, a stock: the loan itself, not repaid in the frame
(none)              loan_cf(t)                             Interest collected in month t, income positive; enters net_cf through income_other
(none)              prem_deposit_pp_init()                 Premium deposit per policy at the valuation date
(none)              deposit_rate()                         Its interest rate a year, 1,0 %
(none)              deposit_bal_pp(t)                      Premium deposit standing at end of t, a stock: drawn for the premiums, paid out at an exit
(none)              deposit_draw_pp(t)                     Instalment paid out of the deposit in month t, per policy; premiums(t) collects the rest
(none)              deferred_prem_bal_pp(t)                Deferred premiums (Stundung) standing at end of t, a stock
(none)              deferral_inst_pp(t)                    Instalment deferred in month t, per policy
(none)              deferral_repay_pp(t)                   Repayment of the deferred premiums collected in month t, per policy
(none)              deferral_rate_mth()                    Monthly accrual factor of the deferred stock
(none)              fees_pp(t)                             Fees per policy in month t of the three events (footnote 106)
(none)              fees_cf(t)                             Fee income of month t, fees_pp(t) x pols_if(t), a statement column
RK(t)               benefit_lapse_pp(t)                    surr_value_pp(t), per lapse
(none)              claim_kinds()                          DEATH / MATURITY / LAPSE
claims_*            claims(t, kind)                        DEATH / MATURITY / LAPSE
(none)              expense_infl()                         Its rate, the core item, 2 %
(none)              inflation_factor(t)                    Expense inflation factor, the core's; not read by this product's costs
(none)              stueck_infl_cap()                      Cap of the Stückkosten inflation, 3 % a year (footnote 102)
(none)              sum_rebate_rate()                      Summenrabatt on the administration loadings of the premium, 5 % from 100 000 EUR (footnote 103)
(none)              stueck_infl_last_year()                Last policy year in which the Stückkosten rise, 20 (footnote 102)
(none)              stueck_infl_factor(t)                  Stückkosten inflation factor: the core rate capped, flat from policy year 20
(none)              claim_expenses(t)                      Claim handling expense
(none)              expenses_pp(t)                         Per-policy expense in month t; zero on every slice but slice_no 1 (Stückkosten once per contract)
(none)              expenses_maint(t)                      (expenses_pp(t) + expenses_paid_up_pp(t) - expenses_paid_up_draw_pp(t) + expenses_bonus_pp(t) + expenses_av_pp(t)) x pols_if(t)
(none)              expenses_paid_up_pp(t)                 Verwaltungskosten of a paid-up contract, per policy
(none)              admin_res_pp_init()                    Reserve for administration expenses at t_start(), per policy
(none)              admin_res_left_pp(t)                   The same reserve unspent at the start of month t, per policy
(none)              expenses_paid_up_draw_pp(t)            The part of expenses_paid_up_pp(t) met from that reserve
(none)              expenses_bonus_pp(t)                   Verwaltungskosten on the bonus sum insured, per policy
(none)              expenses_av_pp(t)                      Verwaltungskosten on the Ueberschussguthaben, per policy
(none)              expenses_claim(t)                      claim_expenses(t)
E(t)                expenses(t)                            Expense outgo, no commission
(none)              comm_init_rate()                       Initial rate on the Beitragssumme
(none)              comm_renew(t)                          Bestandsprovision
(none)              commissions(t)                         Commission outgo
net_cf(t)           net_cf(t)                              Net cash flow, income positive
liability_cf(t)     liability_cf(t)                        The same stream, outgo positive
(the notes' table)  result_cf_annual()                     result_cf() summed by policy year
==================  =====================================  ====================================

.. rubric:: The declared rate is a total, not an add-on

The single most common way to get this product wrong. The *laufende Verzinsung* **is** the
*Garantieverzinsung* plus the *laufende Zinsüberschussbeteiligung*, so

    zins_ueberschuss_rate(k) = max(0, decl_rate(k) - int_rate_yr(k, "bonus"))

is 1,70 pp on the anchor cell's 2,70 % declaration against a 1,00 % guarantee, and never
2,70 pp on top of 1,00 pp. The interest-surplus rate is **derived and never an input**. The
outer ``max`` is what keeps the ``nil`` scenario honest: the declared rate is then below the
guarantee, which the reserve roll-forward still meets in full, so the surplus is zero rather
than negative.

The base it multiplies is the ***Deckungskapital* at the allocation date** —
``max(res_pp_at(k, "AFT_INT"), 0)`` — not the sum insured and not the premium. That inner
``max`` is equally load-bearing: a *gezillmerte Deckungskapital* is **negative** for the
first several years, and a positive rate on a negative base credits a negative surplus. It
follows that a *gezillmert* contract earns **no** interest surplus in its early years even
though the § 153 VVG entitlement runs from inception — economically right, because there is
no fund to earn on, and worth saying because it looks like a bug.

.. rubric:: Three reserves, and the one the customer gets

:func:`res_zill_pp` is the *gezillmerte Deckungskapital*: it is exactly ``-zillmer_amount()`` at
issue and stays negative for several years. :func:`res_min_pp` is the § 169 Abs. 3 VVG floor,
the same net reserve with the acquisition cost amortised **straight-line over the first five
contract years** rather than over the whole premium term. Because
``ann_due_prem_fut(k) / tariff_annuity()`` falls roughly linearly over ``m`` years while
``max(0, 1 - k/5)`` reaches zero after five, the floor **normally binds** on a long
*gezillmert* contract, with equality only at durations 0 and ``m``. :func:`res_guar_pp` is
their maximum, floored at zero, struck at the **end** of policy year ``k`` because that is
what "zum Schluss der laufenden Versicherungsperiode" requires — so it reads the reserves at
``k + 1``. What a surrender in a *non*-anniversary month is paid is
:func:`res_guar_close_pp`, the value struck at the **last** anniversary.

With ``zillmer_on = 0`` (model point 13) ``zillmer_amount()`` is zero, all three coincide and the
floor is slack — a useful invariance test. With ``prem_term = 1`` (model point 2) the 25 ‰
*Zillmersatz* buys almost nothing and the floor is slack from the first anniversary. Both are
the correct answer rather than a degenerate case.

Note that the acquisition cost is in the **premium** whether or not the contract is
zillmered: ``zillmer_on`` enters :func:`zillmer_amount`, which is a *reserving* quantity, and not
the pricing equation, which always charges ``alpha_rate() * beitragssumme()``. That is why one
insurer can publish a *gezillmerte* and a non-*gezillmerte* edition of the same tariff at the
same price.

.. rubric:: Paid-up is not lapse, and it can fail

§ 165 VVG lets the policyholder demand conversion to a *prämienfreie Versicherung* at the end
of the current *Versicherungsperiode*, **provided the agreed *Mindestversicherungsleistung* is
reached**. The paid-up sum is bought with the § 169 value, so, writing ``e = bfz_year() - 1``
for the 0-based index of the election year, ``bfz_si_pp() = res_guar_pp(e) /
pu_single_prem(e + 1)``, and the contract
stays in ``pols_if`` with that reduced sum in place of ``sum_assured()``. Where the sum falls
short of ``bfz_min_sum``, the statute obliges the insurer to pay the § 169 value instead and
**the election becomes a surrender**: :func:`lapse_rate` returns 1.0 for that year and
:func:`lapse_rate_mth` places the whole of it in the year's **last month**, where the election
falls. The cohort leaves there as ``claims(t, "LAPSE")`` and every later row is zero. Model
point 11 takes the first branch and model point 12 the second.

Placing that 1.0 is the one decrement decision the monthly grid forced. Spreading an annual
rate of 1.0 geometrically would put the whole cohort out in the election year's **first**
month, eleven months before the election it models; the election is an act at the end of a
*Versicherungsperiode*, so it is a month-specific event and :func:`lapse_rate_mth` says so.

Because the § 169 floor generally exceeds the Zillmer reserve, the paid-up sum bought is worth
more than the Zillmer reserve released. :func:`bfz_uplift_pp` is that difference, discounted
to the start of the election year, and it enters :func:`res_pp_at` so that
:func:`check_res_roll_fwd` still closes in the election year rather than being switched off
there.

.. rubric:: What surrender pays, and what it does not

A surrender at the end of month ``t``, in the policy year ``k = duration(t)``, pays::

    surr_value_pp(t) = max(0, res_guar_leg_pp(t)
                              + av_sur_close_pp(t)
                              + term_surr_share x term_bonus_paid_pp(t)
                              - acq_open_bal_pp(t))

where ``res_guar_leg_pp(t)`` is the guaranteed value less the *Stornoabzug*: for most generations
``res_guar_close_pp(t) x (1 - stornoabzug_rate(k))``, for generations 1994 to 2007 the same
value less 10 per mille of the riskierte Kapital, :func:`stornoabzug_risk_pp`, and for generations
1942, 1967 and 1987 the same value less 2 % of the sum of the premiums still outstanding,
:func:`stornoabzug_prem_pp`, and for the tariff ``sterbegeld`` the same value less a fixed 50 euro per
policy, :func:`stornoabzug_fix_pp` (decisions of 2026-11-26). Where the special terms of the contract
are ``sonder_a`` (:func:`stornoabzug_waived`, footnote 55) the leg is ``res_guar_close_pp(t)`` with no
deduction at all.

The last leg is the open acquisition cost of an in-force point (:func:`acq_open_bal_pp`), which
is repaid out of the premium in equal monthly parts over :func:`acq_m_left_init` months and is
deducted from the *Rückkaufswert* while it is still open (decision of 2026-11-26). The floor at
zero keeps the payable value non-negative where the deduction exceeds the balances standing, as
it does in the first months of a *gezillmert* contract whose guaranteed leg is still zero.

where the ``*_close_pp`` cells return the balance **standing at the end of that month**: the
year's own closing figure in an anniversary month, and the one struck at the **last**
anniversary in the other eleven. On a *gezillmert* contract that makes the guaranteed leg
exactly **zero through the whole first policy year** — the consumer fact this product is best
known for, and one the annual grid could not express, having paid a month-0 surrender the
value the coming anniversary would close at.

For the generations 1942, 1967 and 1987 the line is multiplied by the gate of :func:`surr_gate_open`:
until three annual premiums have been paid the value is zero, whatever the balances (decision of
2026-11-26; ``surr_gate_prem_years = 3`` in *param_keyed.csv*).

Four rules ride on that line. The ***Stornoabzug* bites on the guaranteed value only** — the
published deduction is a percentage of the *Deckungskapital*, for generations 1994 to 2007 a
euro amount of 10 per mille of the *riskierte Kapital* (sum insured less *Deckungskapital*), for
generations 1942, 1967 and 1987 a euro amount of 2 % of the *noch ausstehende Beiträge*
(:func:`stornoabzug_prem_pp`), and for the tariff ``sterbegeld`` a flat euro amount of 50 per policy
(:func:`stornoabzug_fix_pp`), taken from the same leg — so the accumulated *Überschussguthaben* passes through undeducted. ``term_surr_share = 1`` (footnote 111): the
accrued *Schlussüberschussanteil* is paid on surrender and on death alike, but only from a third of the term
on (at most ten years) and then pro rata to the term (:func:`term_bonus_pay_share`); the *Ablauf* pays it whole.
The parameter is exposed as a switch. And the surrender value is what a
suicide inside three years is paid: § 161 VVG makes the insurer *leistungsfrei* **and**
obliges it to pay the *Rückkaufswert* including *Überschussanteile*, so the German rule is a
benefit **substitution** and not a forfeiture. And the *Stornoabzug* band is a **policy-year**
band: it steps on the anniversary, not monthly.

.. rubric:: The two mortality bases must not be crossed

:func:`mort_rate_tariff_at_age` is the first-order **tariff** rate: it prices and it reserves, and
for the generations from 2013 on it is a fixed unisex blend of the table's rates for a man and a
woman, because German new business has been unisex since 21 December 2012. For the generations
before 2013 (1942 to 2012) the item ``mort_tariff_unisex`` is 0 and the tariff rate is the table's
rate of the policy's own sex, so the premium and the reserve of such a contract depend on ``sex``
(decision of 2026-11-26); :func:`mort_rate_base` is this policy's own
**sex-specific** table rate, and :func:`mort_rate` is ``mort_rate_base(t) * mort_be_factor`` with
``mort_be_factor = 0.75``: it projects. The 33 % wedge is the *Sicherheitszuschlag*, whose systematic release **is** the
*Risikoüberschuss*: the risk surplus credits 75 % (generations up to 2013) or 90 % (later) of the *Risikoergebnis*, the wedge between the tariff rate and this best-estimate rate on the net sum at risk (:func:`risk_result_pp`, :func:`surplus_risk_rate`), so the release reaches the policyholders as a share of the surplus while the margin itself stays in the tariff. ``rating_factor`` is a third thing again: it is the
*Risikozuschlag*, and it multiplies the first-order rate **in the death leg of the pricing and
the prospective reserve only** — never the survivorship factors, never the benefit, and never
a best-estimate rate. ``sex`` reaches :func:`mort_rate_base`, and therefore the
**decrement**, and on a generation from 2013 on it reaches nothing else: ``prem_gross_level_pp()``
is identical for two model points differing only in it, which is what model points 1 and 7 exist
to make visible. On a generation before 2013 ``sex`` also enters the tariff rate, through
:func:`mort_tariff_unisex`, so the premium differs by sex there (decision of 2026-11-26). For
generation 1942 a woman's rate is further taken at ``1 - mort_female_discount()`` of the men's
(0.30 discount, :func:`mort_female_rate`), in the tariff rate and in the best estimate alike. For
generation 1967 a woman's rate is the men's, the women's entries of ``adst1960_proxy`` being the
men's numbers, and her derived *Bruttobeitrag* is reduced by a flat 1,5 % (:func:`prem_reduction_factor`,
:func:`prem_female_reduction`), which is a price concession and does not reach the reserve. The
unisex blend behind the tariff is **[std]** - no German insurer publishes the portfolio mix
behind its own. Both rates are the core's cells on the core's table factory: the tariff
chooses the table ``dav2008t_proxy`` in the row ``mort_table`` of *param_tariff_type.csv*, a
**[std]** Makeham-form proxy of DAV 2008 T anchored at ``q(M, 37) = 0.0012``, and generation 1942
chooses ``adst1924_proxy`` in the row ``mort_table`` of *param_keyed.csv* (decision of 2026-11-26), the
proxy of the Allgemeine Deutsche Sterbetafel 1924/26 for men, and generation 1967 chooses
``adst1960_proxy``, the proxy of the Allgemeine Deutsche Sterbetafel 1960/62 for men, and generation 1987
chooses ``st1986_proxy``, the proxy of the Sterbetafel 1986 for men and women, a **[std]** Makeham law with
the women's values at 0.7 of the men's, and generations 1994, 2000, 2004 and 2007 choose ``dav1994t_proxy``,
the proxy of DAV 1994 T, a **[std]** Makeham law with the women's values at 0.7 of the men's (decision of
2026-11-26); from generation 2008 on the smoker status chooses the table of the factory's DAV 2008 T R
proxy ``dav2008t_r_proxy`` for a smoker and its NR proxy ``dav2008t_nr_proxy`` for a non-smoker, in
:func:`mort_table_access`, for the tariff rate and the best estimate alike (decision of 2026-11-26); and this space
holds no mortality formula but the factor :func:`mort_be_factor`; see the ``Data`` docstring.

.. rubric:: The three Überschussverwendung systems

``ansammlung`` accumulates the credit at ``ans_rate`` in :func:`av_sur_pp` and raises the maturity
benefit; ``bonus`` buys paid-up sum insured at first-order rates in :func:`bonus_si_pp`,
raising the **death** benefit immediately by the full bonus sum but accumulating only at
``rechnungszins``; ``beitragsverrechnung`` carries last year's credit forward as this year's
premium offset in :func:`prem_rebate_pp` and neither balance grows. Because
``ans_rate > rechnungszins`` the first gives a higher maturity benefit and the second a higher
death benefit — exactly the asymmetry the sources record, and the test that distinguishes
them. A model that sets the two rates equal destroys it.

Under ``beitragsverrechnung`` the **renewal commission is charged on
:func:`prem_pp`, not on :func:`prem_paid_pp`**: the intermediary is paid on the tariff
premium, the surplus offset being a policyholder rebate.

.. rubric:: Modules that are off in the base run

Two dynamic lapse constructions are specified and not built, so the base run reproduces the
worked example; their unread switches are removed. **Premium-shock lapse**, ``beta_shock = 0``:
``1 + beta_shock * max(0, prem_paid_pp(k)/prem_paid_pp(k-1) - 1 - 0.05)`` on the **annual**
*Zahlbeitrag* of consecutive policy years, inert on a level *Bruttobeitrag* but live under
*Beitragsverrechnung*, where a fall in the declared rate raises the *Zahlbeitrag*.
**Rate-gap lapse**, ``lapse_gap_a = 0``:
``lapse_gap_a * max(0, ref_rate - decl_rate(k) - 0.005)``, keyed on the gap between the
declared rate and what is available elsewhere. Both compare **annual** declarations, which is
what they are about; neither becomes a monthly comparison. **No German calibration of any of these numbers
exists**, which is why neither is built. ``bwr_rate = 0``, a row of *param_tariff_type.csv*,
switches off the *Beteiligung an den Bewertungsreserven*, on the reasoning that the
*Sicherungsbedarf* has routinely exhausted the half share; a contract with a *Rechnungszins* above
``bwr_rechnungszins_cap`` = 2,0 % takes none whatever ``bwr_rate`` says (:func:`bwr_rate_eff`, footnote 72).

.. rubric:: Sign convention

:func:`net_cf` is **income positive** — *Beiträge* in, claims, expenses and commission out —
which is the notes' own orientation and the library-wide sign. :func:`liability_cf` publishes
the same stream outgo-positive, ``liability_cf(t) = -net_cf(t)`` exactly. Both are columns of
:func:`result_cf`, so the identity is verifiable in the frame rather than only in prose.
:func:`expenses` **excludes** commission — the deliberate difference from the frlib chassis,
where commission sits inside the expense column — so the flow columns of
:func:`result_cf` sum to :func:`net_cf` without a double count. The policy loan's interest is an income
column too (``loan_cf``, through :func:`income_other`), and the fees of the events (``fees_cf``, footnote 106), beside ``premiums``; the three claims, the expenses
and the commission are the outgo. That sum is what :func:`check_net_cf` asserts, and it is this library's
first ruling.

The shape to expect on the anchor cell, read on :func:`result_cf_annual`, is a first year that
very nearly washes - the *Beitrag* of 2 004,04 € almost exactly meeting the initial commission
of 2,5 % of the *Beitragssumme* plus the 300 € acquisition expense - then annual margins of
the order of a thousand euros that decay as the cohort lapses, and a single very large
negative year at the *Ablauf* when the *Erlebensfallleistung* and the whole accumulated
*Überschussguthaben* fall due together. The new-business strain of a *gezillmert* German
endowment sits in the **reserve**, which opens at ``-zillmer_amount()``, and not in the cash flow.

.. rubric:: What the monthly grid changes, and what it does not

**Nothing annual moved, and that is checkable rather than asserted.** Because the monthly
decrement rates compound back to their policy year's annual values,
``[(1 - qm)(1 - wm)]^12 = (1 - q)(1 - w)``, the in force at every anniversary is the
annual-step recursion term for term. So ``prem_gross_level_pp()`` is **bit-identical**, and so is
every one of the three reserves at every duration, the § 169 value, the *Beitragssumme*, the
Zillmer cost, the declared credit, the *Ansammlung* balance, the bonus sum, the accrued
terminal share and the paid-up sum the § 169 value buys. The equivalence, the Fackler
roll-forward and the surplus ledgers are all **policy-year identities** and are checked as
such.

What the finer grid changes is the **cash flows**, and each change is a decision:

- a *Beitrag* is collected in instalments on the *Zahlweise*'s own cycle
  (:func:`prem_cycle`, :func:`prem_due`, :func:`prem_inst_pp`), so the four fractionated model
  points collect less than the annual grid charged them — and the ``echt`` / ``unecht``
  distinction of :func:`unterjaehrig_form`, which on an annual grid lived entirely in a
  multiplier, is now a difference in the frame;
- a death, surrender or *Ablauf* falls at the end of the **month** of exit and is paid the
  balances standing **then** (:func:`av_sur_close_pp` and the three cells beside it), so on a
  *gezillmert* contract a surrender in the first policy year is paid the *Überschussguthaben*
  and nothing guaranteed. The annual grid had to pay it the value the coming anniversary would
  close at, which is a forward-looking payment at a date it is not yet due;
- a twelfth of the maintenance expense accrues each month on that month's in-force rather than
  on the anniversary's, so a decrementing block costs less;
- the renewal commission follows the instalment it is charged on.

On the anchor cell that is death claims 2 506,85 → 2 446,09 €, surrender claims
10 104,99 → 9 112,99 €, expenses 1 348,20 → 1 334,17 € and ``net_cf`` −11 068,63 →
−10 001,84 €, with ``premiums`` and the *Ablauf* payment unchanged.
:func:`result_cf_annual` sums the frame into policy years so the two can be laid side by side,
and :func:`result_surplus` stays annual because what it publishes moves once a year.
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

# --- the model point -------------------------------------------------------

def issue_age():
    """The age at issue of the selected model point, the *Eintrittsalter*.

    From generation 1994 on (the item ``issue_age_exact_from_gen`` of *param_tariff_type.csv*) it is the model point's ``issue_age`` column, the age last birthday
    at issue. Before 1994 it is the difference of the calendar years, ``issue_year() -
    birth_year()`` (the *Beginnjahr* less the *Geburtsjahr*), which is the age the older
    generations' tariffs count and which need not be the column's age last birthday. Every
    cell that reads ``issue_age()`` (the attained age, the terms and the Ablauf ages of the
    sterbegeld) takes the value of the generation.

    Override reason: generations 1942, 1967 and 1987 count the age at issue in calendar years,
    products/kapitallebensversicherung/technical-notes.md, "The age at issue before 1994"
    """
    if int(tariff_generation()) < param("issue_age_exact_from_gen"):  # noqa: F821
        return issue_year() - birth_year()                           # noqa: F821
    return int(model_point()["issue_age"])                           # noqa: F821


def death_ratio():
    """The *Todesfallleistung* as a multiple of the *Erlebensfallleistung*.

    1.00 is the *gemischte Versicherung auf den Todes- und Erlebensfall* proper, where the two
    guaranteed sums are equal.  Below 1 the contract is the same chassis with an unequal death
    sum, subject to the *Mindesttodesfallschutz*: for a contract concluded from 1 April 2009
    the death sum must be at least 50 % of the *Beitragssumme*, which is a **model point
    design constraint** checked when the table is built and not a model formula.
    """
    return float(model_point()["death_ratio"])


def unterjaehrig_form():
    """Whether a sub-annual premium is ``echt`` or ``unecht``.

    ``unecht`` means the *Versicherungsperiode* remains the year and the sub-annual payment is
    an **instalment** of an annual premium, which is what the *Ratenzahlungszuschlag*
    compensates.  ``echt`` means the period is genuinely sub-annual, and then **no loading
    applies**.  Model points 4 and 5 are the same monthly contract under the two readings, and
    the distinction is entirely lost on a model that treats frequency as a single multiplier.
    """
    v = model_point()["unterjaehrig_form"]
    if v not in ("echt", "unecht"):
        raise ValueError("invalid unterjaehrig_form")
    return v


def zillmer_on():
    """1 where the *Deckungskapital* is *gezillmert*, 0 where it is not.

    A **per-tariff design choice a German insurer makes and publishes** - one carrier
    maintains a *gezillmerte* and a non-*gezillmerte* edition of the same tariff - and not an
    invariant of German practice.  It enters :func:`zillmer_amount` and therefore the *reserve*;
    it does **not** enter the pricing equation, so the two editions cost the same.

    Override reason: the *Zillmerung* is a per-tariff choice read from the model point,
    products/kapitallebensversicherung/technical-notes.md:144
    """
    return int(model_point()["zillmer_on"])


def surplus_use():
    """The *Überschussverwendung*: ``ansammlung``, ``bonus``, ``beitragsverrechnung``, ``bar``,
    ``todesfallbonus``, ``dauerabkuerzung``, ``fonds`` or ``erlebensbonus``.

    The *Erlebensfallbonus* (``erlebensbonus``, footnote 69) accumulates the declared surplus as the
    *verzinsliche Ansammlung* does, but the balance raises the *Ablaufleistung* only: the death benefit
    carries none of the surplus balances (:func:`death_surplus_pp`).  Surrender is as under ``ansammlung``.

    The *Anlage in Fondsanteilen* (``fonds``, footnote 68) buys fund units with the declared surplus
    at the unit price of the year and lets the balance grow at :func:`fund_growth_rate`; it is an
    accumulating system like the *Ansammlung*, with the growth rate of the fund in place of ``ans_rate``.

    *Verzinsliche Ansammlung* accumulates the credit in :func:`av_sur_pp` at ``ans_rate``; the
    *Dauerabkürzung* accumulates it in the same way and in addition falls due early once the
    *Deckungskapital* and the accumulated surplus together reach the sum insured
    (:func:`dauerabk_due`, footnote 67); the
    *Bonussystem* buys paid-up sum insured in :func:`bonus_si_pp` at first-order rates; the
    *Beitragsverrechnung* carries the credit forward as next year's premium offset; the
    *Barauszahlung* pays the credit out in cash at the anniversary that closes its year
    (:func:`surplus_paid_pp`) and builds no balance at all; the *Todesfallbonus* builds no balance
    either, and grants a death benefit of ``risk_bonus_pct`` per cent of the sum insured instead
    (:func:`death_bonus_grant_pp`).  Because
    ``ans_rate > rechnungszins``, the first pays more at maturity and the second more on an
    early death - the asymmetry the corpus records and pitfall 15 asserts.

    Override reason: the product computes seven uses of the class's list and refuses
    another, products/kapitallebensversicherung/technical-notes.md:145
    """
    v = model_point()["surplus_use"]
    if v not in ("ansammlung", "bonus", "beitragsverrechnung", "bar", "todesfallbonus",
                 "dauerabkuerzung", "fonds", "erlebensbonus"):
        raise ValueError("invalid surplus_use")
    return v


# --- Wechsel der Überschussverwendung ---------------------------------------

def surplus_switch_m():
    """The policy month from which the *Überschussverwendung* changes to :func:`surplus_use_next`:
    the model point's column ``surplus_switch_m``, 0 for never; 0 on every shipped point.

    An agreed event (docs/core.md, "The agreed events"): a switch at or below ``duration_m_init``
    lies in the past, has no effect, and the model point states the use in force.

    Override reason: the switch of the surplus use is a rule of this product's surplus streams,
    products/kapitallebensversicherung/product-spec.md, footnote 71
    """
    return int(model_point()["surplus_switch_m"])                    # noqa: F821


def surplus_use_next():
    """The *Überschussverwendung* from the switch month on: the model point's column
    ``surplus_use_next``, one of the eight uses of :func:`surplus_use`.

    Read only where :func:`surplus_switch_acts` holds; a switch that acts with ``-`` or another
    value raises ``ValueError``. Where no switch acts the column is not read at all.

    Override reason: the use the surplus takes after the agreed switch,
    products/kapitallebensversicherung/product-spec.md, footnote 71
    """
    v = model_point()["surplus_use_next"]                            # noqa: F821
    if v not in ("ansammlung", "bonus", "beitragsverrechnung", "bar", "todesfallbonus",
                 "dauerabkuerzung", "fonds", "erlebensbonus"):
        raise ValueError("invalid surplus_use_next")
    return v


def surplus_switch_acts():
    """Whether the switch of the *Überschussverwendung* acts: ``surplus_switch_m`` is set and lies
    after the valuation date (:func:`event_acts`). Without it the model is the one of the model
    point's own :func:`surplus_use` in every year, and no balance is held in a second pool.
    """
    return event_acts(surplus_switch_m())                            # noqa: F821


def surplus_switched(k):
    """Whether the surplus declared for policy year k is under :func:`surplus_use_next`.

    The declaration of year k is made at the anniversary that closes it, the month ``12 k + 11``
    as in :func:`av_sur_close_pp`; the switch holds there when that month is at or after the
    switch month (:func:`event_in_effect`). So the policy year that contains the switch month, and
    every later one, declares under the new use; the years before it under the old. The switch is
    annual, as the declaration is: a switch inside a year takes that whole year.
    """
    return event_in_effect(surplus_switch_m(), 12 * k + 11)          # noqa: F821


def surplus_use_of(k):
    """The *Überschussverwendung* that declares the surplus of policy year k: :func:`surplus_use_next`
    where :func:`surplus_switched`, :func:`surplus_use` before it.

    Every gate of a use reads this at the year that declares the surplus it gates, so that the
    years before the switch keep the old use and the years from it the new one.
    """
    return surplus_use_next() if surplus_switched(k) else surplus_use()


# sales_channel() is the core's read cell of the column (docs/core.md, "The tariff
# features"): ``makler`` and ``direkt`` change the acquisition cost and the commission here
# through is_makler() and is_direkt(); ``standard`` keeps the tariff's own in every generation
# (decision of 2026-11-26), products/kapitallebensversicherung/product-spec.md, "Charges".


def is_makler():
    """Whether the model point is sold through the *Vertriebsweg* Makler, ``sales_channel`` ``makler``.

    The one switch of the acquisition-cost split of :func:`alpha_rate`, :func:`zillmer_rate`,
    :func:`zillmer_base`, :func:`surcharge_frac` and the premium equivalence, and of the
    commission of :func:`comm_init_rate` and :func:`comm_renew`.
    """
    return sales_channel() == "makler"


def is_direkt():
    """Whether the model point is sold through the *Vertriebsweg* direkt, ``sales_channel`` ``direkt``.

    Its switch for the running acquisition cost of :func:`acq_run_prem_rate` in place of the
    one-off *Abschlusskosten*: no :func:`alpha_rate`, no :func:`zillmer_rate` (so no
    :func:`zillmer_amount`), no ``expense_acq_pp_once`` in :func:`expenses_pp` and no initial
    commission in :func:`comm_init_rate`.
    """
    return sales_channel() == "direkt"


def is_single():
    """Whether the model point is an *Einmalbeitrag*: ``prem_term_m`` 12, the premium paid once at issue.

    This model has no ``prem_form`` switch that reads ``single``: every point carries ``regular``
    in that column, so the single premium is identified by its premium term, as
    :func:`int_step_active` identifies it (decision of 2026-11-26).  A single premium carries
    the one-off *Abschlusskosten* :func:`acq_single_pp` at issue, the same rate as its pricing
    loading :func:`alpha_rate`, and it carries no collection loading (:func:`load_admin_prem_inst`),
    no Zillmerung (:func:`zillmer_rate`), no makler surcharge (:func:`surcharge_frac`) and no
    running acquisition cost (:func:`acq_run_prem_rate`).  A net tariff keeps none of it.

    Override reason: the single premium is the model point's premium term of 12 months,
    products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    return prem_term_m() == 12                                       # noqa: F821


def acq_single_pp():
    """The one-off *Abschlusskosten* of an *Einmalbeitrag* per policy, in euros, paid at issue.

    ``acq_single_prem_rate`` of *param_tariff_type.csv*, 3,0 % of the *Einmalbeitrag* (decision of
    2026-11-26), times the *Beitragssumme*, which for a single premium is the premium itself.  It
    is booked in :func:`expenses_pp` in the month ``t_start()`` and replaces the 300 € one-off
    expense there; it is the cash side of the same rate that :func:`alpha_rate` loads into the
    premium, so the pricing funds it.  0 where the point is not a single premium or is a net tariff.

    Override reason: the one-off acquisition cost of a single premium is 3 % of the premium, paid
    at once, products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    if is_single() and not is_net_tariff():                          # noqa: F821
        return tier_cost_share() * param("acq_single_prem_rate") * beitragssumme()   # noqa: F821
    return 0.0


# is_net_tariff() is the core's question cell of the column ``net_tariff`` (docs/core.md, "The
# tariff features"): a net tariff carries no acquisition cost and no commission here, no
# alpha_rate, zillmer_rate, surcharge_frac, acq_run_prem_rate, expense_acq_pp_once in
# expenses_pp, comm_init_rate or comm_renew, its administration loadings and expenses
# unchanged, and it takes precedence over the sales channel (decision of 2026-11-26).


# is_kollektiv() is the core's question cell of the column ``tariff_tier`` (docs/core.md, "The
# tariff features"): a group tariff carries the reduced acquisition cost, commission and
# Stueckkosten of tier_cost_share() here, products/kapitallebensversicherung/product-spec.md,
# "Charges" (footnote 85).


def tier_cost_share():
    """The share of the *Abschlusskosten*, the *Abschlussprovision* and the *Stückkosten* the point
    carries: ``kollektiv_cost_share`` of *param_tariff_type.csv*, one half, for a group tariff
    (:func:`is_kollektiv`); 1.0 for every individual tariff.

    It multiplies :func:`alpha_rate`, :func:`zillmer_rate` (the makler and the Versicherungssumme
    rates), :func:`acq_single_pp`, :func:`acq_run_prem_rate`, :func:`comm_init_rate` and the two
    per-policy expenses of :func:`expenses_pp`, the 300 EUR at issue and the 45 EUR maintenance.
    The surcharge of a makler contract is ``alpha_rate - zillmer_rate``, so it follows.  The
    renewal commission :func:`comm_renew` and the claim expense are not Abschlusskosten and are not
    scaled.  Because the pricing equation reads :func:`alpha_rate`, the premium of a group tariff
    is the lower premium of the lower loading, and the Zillmer reserve stays consistent with it.

    Override reason: the group tariff's acquisition cost, commission and Stückkosten are one half of
    the individual tariff's, products/kapitallebensversicherung/product-spec.md, "Charges" (footnote 85)
    """
    if is_kollektiv():                                               # noqa: F821
        return param("kollektiv_cost_share")                         # noqa: F821
    return 1.0


def bonus_si_init():
    """The bonus sum insured already bought at ``t_start()``, in euros.

    Zero on every shipped model point: the *Bonussystem* point starts at issue with nothing
    bought.  The column exists so that an in-force contract on that system can be projected
    without a formula change.
    """
    return float(model_point()["bonus_si_init"])


def term_bonus_pp_init():
    """The accrued *Schlussüberschussanteil* per policy carried at ``t_start()``, in euros.

    Zero on every point that opens at issue.  An in-force point carries what its past policy
    years accrued, so that :func:`term_bonus_pp` goes on from it rather than from zero and
    the death and maturity benefits keep the terminal bonus of the years before the frame.
    """
    return float(model_point()["term_bonus_pp_init"])


def acq_open_pp_init():
    """The acquisition cost per policy not yet amortised at ``t_start()``, in euros.

    The column ``acq_open_pp_init`` of the model point. Zero on every point but those that carry
    an open balance (points 20 and 24, 400 EUR). A positive balance is repaid out of the premium
    in equal monthly parts over :func:`acq_m_left_init` months, and a surrender in a month where
    it is still open is paid less by the balance standing then (:func:`acq_open_bal_pp`; decision
    of 2026-11-26).
    """
    return float(model_point()["acq_open_pp_init"])


def acq_m_left_init():
    """Months over which the open acquisition cost of :func:`acq_open_pp_init` is still amortised,
    counted from ``t_start()``, whole months from the column ``acq_m_left_init``.

    A positive :func:`acq_open_pp_init` needs a positive number of months; the cell raises a
    ``ValueError`` for a balance that could not be repaid. Zero where there is no open balance.
    """
    return int(model_point()["acq_m_left_init"])


def paid_up_si_init():
    """The paid-up sum insured per policy at the valuation date, in euros, from the column
    ``paid_up_si_init`` of the model point.

    Zero on every shipped point. Where the contract is *beitragsfrei* at the valuation date
    and this sum is above zero, it is the *beitragsfreie Versicherungssumme* the contract holds
    (:func:`bfz_si_pp`), and it is not re-derived from the election (decision of 2026-11-26).
    """
    return float(model_point()["paid_up_si_init"])


def paid_up_at_valuation():
    """Whether the contract is *beitragsfrei* at the valuation date with a paid-up sum on its
    books: the state of month ``duration_m_init()`` is ``paid_up`` and :func:`paid_up_si_init`
    is above zero (decision of 2026-11-26).

    The state is read before any reinstatement (:func:`prem_status_raw`), so it holds both where the
    contract was made paid-up before the valuation date and where the model point opens
    *beitragsfrei* without an election in the frame, and a reinstatement does not remove the sum
    the contract bought when it was paid up.
    """
    return prem_status_raw(duration_m_init()) == "paid_up" and paid_up_si_init() > 0.0  # noqa: F821


def arrears_pp_init():
    """The premium arrears per policy at the valuation date, in euros, from the column
    ``arrears_pp_init`` of the model point (*Beitragsrückstand*).

    Zero on the neutral points. It is the part of the arrears that is owed before the frame
    opens; the instalments that fall due in the arrears months of the frame are added to it by
    :func:`arrears_accrued_pp`, and the total is :func:`arrears_bal_pp`, which is set off against
    each benefit the contract pays afterwards: the *Rückkaufswert* in :func:`surr_value_pp`, the
    death benefit in :func:`benefit_death_pp` and the *Ablauf* in :func:`benefit_maturity_pp`.
    A *Freistellung* sets it off against the *beitragsfreie Leistung*, which is paid out of the same
    benefits, so the paid-up contract carries it into those payments; no cash flow falls at the
    election itself, and the paid-up sum :func:`bfz_si_pp` is left unchanged (the § 169 identity of
    :func:`check_res_roll_fwd` is struck on it).
    """
    return float(model_point()["arrears_pp_init"])


def arrears_m_to_paid_up():
    """The months from the valuation date a contract in arrears (``prem_status`` ``arrears``)
    stays in arrears before it is *beitragsfrei*, from the item ``arrears_m_to_paid_up`` of
    *param_tariff_type.csv*: 2 (decision of 2026-11-26), or from the item
    ``arrears_m_to_paid_up_direct`` for a contract of layer ``direct`` (the model point's ``layer``): 3
    (decision of 2026-11-27).

    No premium flows in those months (:func:`prem_flows`, :func:`prem_inst_pp`), the instalments
    that fall due in them are owed and accrue as arrears (:func:`prem_owed_inst_pp`), and from
    month ``duration_m_init() + arrears_m_to_paid_up()`` the state is ``paid_up``
    (:func:`prem_status_mth`). It must be at least 1: a contract that is paid up in the very month
    of the valuation with no sum on its books has no paid-up sum to be read from it, and
    :func:`arrears_paid_up_year` would have no election year.

    Override reason: a contract in arrears stops paying for two months (three for layer ``direct``) and is then made
    *beitragsfrei*, products/kapitallebensversicherung/product-spec.md, footnote 45
    """
    if model_point()["layer"] == "direct":                           # noqa: F821
        n = int(param("arrears_m_to_paid_up_direct"))                # noqa: F821
    else:
        n = int(param("arrears_m_to_paid_up"))                       # noqa: F821
    if n < 1:
        raise ValueError("arrears_m_to_paid_up must be at least 1")
    return n


def arrears_paid_up_year():
    """The policy year label from which a contract in arrears is *beitragsfrei* in the annual
    layer: ``ceil((duration_m_init() + arrears_m_to_paid_up()) / 12)``, or 0 where the contract is
    not in arrears.

    The arrears state changes in a month of the year, but the annual cells read the state of
    the first month of each policy year (:func:`is_paid_up`), and the paid-up sum is bought at
    the end of the policy year before that one, as a *Beitragsfreistellung* elected there. The
    value is therefore the election label :func:`bfz_year` takes where ``pup_m`` is 0: a
    contract in arrears has no election column of its own, and this is the election the arrears
    stand for (decision of 2026-11-26; a **[std]** approximation of a monthly event by the
    annual cells).
    """
    if prem_status() != "arrears":                                   # noqa: F821
        return 0
    p = duration_m_init() + arrears_m_to_paid_up()                   # noqa: F821
    return (p + 11) // 12


def prem_status_mth(t):
    """The premium side of the contract's state in month t, one of the values of
    :func:`prem_status`: the state without a reinstatement (:func:`prem_status_raw`), except that
    a contract reinstated by :func:`reinstate_year` is ``paying`` from that anniversary on, not
    from the month itself, which is the clock the annual cells read the state on (decision of
    2026-11-26, product-spec.md footnote 46).

    Override reason: a reinstatement makes a paid-up contract premium-paying again from its
    anniversary, products/kapitallebensversicherung/product-spec.md, footnote 46
    """
    if reinstated(duration(t)):                                      # noqa: F821
        return "paying"
    return prem_status_raw(t)


def prem_status_raw(t):
    """The premium side of the contract's state in month t, before any reinstatement.

    The core's :func:`prem_status_mth` with one change: a contract in arrears is ``arrears`` in the
    months from the valuation date up to :func:`arrears_m_to_paid_up` months after it, and
    ``paid_up`` from then on (decision of 2026-11-26). Before the valuation month the contract is
    as concluded, ``paying``, as in the core. The other states, the deferral, the pause and the
    agreed election of :func:`pup_start_mth` are as the core reads them, except that a pause ends at :func:`pause_m_run`,
    the cap of :func:`pause_m_cap` applied, and goes to ``paid_up`` where a :func:`pause_m_excess` runs (decision of 2026-11-26).

    A contract with the status ``waiver`` (the disability rider's waiver of premium, footnote 90) runs as ``paying``:
    the rider pays its premium from the valuation date, and the contract's own premium count is nil (:func:`pols_prem`).

    Override reason: the arrears of a contract run out after two months (three for layer ``direct``) and make it
    *beitragsfrei*, which the core's state does not, products/kapitallebensversicherung/product-spec.md,
    footnote 45; the waiver runs as premium-paying, products/kapitallebensversicherung/product-spec.md, footnote 90
    """
    s = prem_status()                                                # noqa: F821
    m = duration_mth(t)                                              # noqa: F821
    if m < duration_m_init():                                        # noqa: F821
        s = "paying"
    elif s == "deferred":
        if m >= duration_m_init() + deferral_m_left():               # noqa: F821
            s = "paying"
    elif s == "paused":
        if m >= duration_m_init() + pause_m_run():                   # noqa: F821
            if pause_m_excess() > 0:                                 # noqa: F821
                return "paid_up"
            s = "paying"
    elif s == "arrears":
        if m >= duration_m_init() + arrears_m_to_paid_up():          # noqa: F821
            return "paid_up"
        return "arrears"
    elif s == "waiver":
        s = "paying"
    if s == "paying":
        start = pup_start_mth()                                      # noqa: F821
        if start >= 0 and m >= start:
            return "paid_up"
    return s


def arrears_accrued_pp(t):
    """The premium owed and not collected in the arrears months up to and including month t, per
    policy, in euros: a running total of :func:`prem_owed_inst_pp` from ``t_start()``, zero before.

    Zero for every contract that is not in arrears, so every shipped point carries 0 here.
    """
    if t < t_start():                                                # noqa: F821
        return 0.0
    return arrears_accrued_pp(t - 1) + prem_owed_inst_pp(t)          # noqa: F821


def arrears_bal_pp(t):
    """The premium arrears per policy **standing at the end of month t**, in euros: the arrears
    at the valuation date, :func:`arrears_pp_init`, plus those accrued in the arrears months to
    t, :func:`arrears_accrued_pp`.

    This is what each exit sets off in month t: :func:`surr_value_pp`, :func:`benefit_death_pp` and
    :func:`benefit_maturity_pp` read it in place of :func:`arrears_pp_init`, so an exit in an arrears
    month pays only what had accrued by then, and the *Ablauf* pays the whole.
    """
    return arrears_pp_init() + arrears_accrued_pp(t)                 # noqa: F821


def deferred_prem_pp_init():
    """The deferred premiums per policy still owed at the valuation date, in euros, from the column
    ``deferred_prem_pp_init`` of the model point (*gestundete Beiträge*).

    Zero on the neutral points. It is the stock the deferral carried into the frame; it bears
    interest in every month of the frame where :func:`deferral_interest` is 1, whether or not the
    contract is still in its deferral (decision of 2026-11-26).
    """
    return float(model_point()["deferred_prem_pp_init"])             # noqa: F821


def deferral_interest():
    """Whether the deferred premiums bear interest (1) or not (0), from the model point's column
    ``deferral_interest``; any other value raises a ``ValueError`` (decision of 2026-11-26).
    """
    v = int(model_point()["deferral_interest"])                      # noqa: F821
    if v not in (0, 1):
        raise ValueError("invalid deferral_interest")
    return v


def deferral_instalments_left():
    """The months of repayment of the deferred premiums still to come, from the model point's column
    ``deferral_instalments_left``; 0 means the stock is repaid in one amount (decision of 2026-11-26).

    Any value below 0 raises a ``ValueError``.
    """
    v = int(model_point()["deferral_instalments_left"])              # noqa: F821
    if v < 0:
        raise ValueError("invalid deferral_instalments_left")
    return v


def deferral_rate_mth():
    """The monthly accrual factor of the deferred premiums: ``(1 + i) ** (1/12)``, where ``i`` is the
    *Rechnungszins* of the reserve basis, ``int_rate("res")``, and :func:`deferral_interest` is 1;
    1.0 otherwise.

    The monthly factor compounds to exactly the annual *Rechnungszins* over twelve months, the same
    convention as the monthly decrement rates (decision of 2026-11-26).
    """
    if deferral_interest() == 0:                                     # noqa: F821
        return 1.0
    return (1.0 + int_rate("res")) ** (1.0 / 12.0)                   # noqa: F821


def deferral_inst_pp(t):
    """The premium instalment **deferred** in month t, per policy, in euros; zero otherwise.

    Where :func:`prem_due` makes an instalment due in month t and the contract is in the state
    ``deferred`` in that month (:func:`is_prem_deferred`), the instalment
    ``prem_annual_charge_pp(duration(t)) / instalments_mth(t)`` is not collected and is carried to the
    deferred stock :func:`deferred_prem_bal_pp`. It is the same amount an instalment would be charged
    in the frame, before the *Beitragsverrechnung* offset (decision of 2026-11-26).
    """
    if not prem_due(t) or not is_prem_deferred(t):                   # noqa: F821
        return 0.0
    return prem_annual_charge_pp(duration(t)) / instalments_mth(t)   # noqa: F821


def deferral_repay_start_mth():
    """The policy month from which the deferred premiums are repaid, counted from issue as
    :func:`duration_mth`: the valuation month :func:`duration_m_init` plus, where the contract is
    ``deferred`` at the valuation date, the months :func:`deferral_m_left` the deferral still runs. The
    repayment starts in the first month the premium is paying again. Where the contract is not deferred
    the deferral is over and the repayment starts at the valuation month (decision of 2026-11-26, **[std]**).
    """
    left = deferral_m_left() if prem_status() == "deferred" else 0  # noqa: F821
    return duration_m_init() + left                                  # noqa: F821


def deferral_repay_end_mth():
    """The first policy month after the repayment of the deferred premiums: :func:`deferral_repay_start_mth`
    plus :func:`deferral_instalments_left` months, or one month where that count is 0, the lump sum
    (decision of 2026-11-26, **[std]**).
    """
    return deferral_repay_start_mth() + max(deferral_instalments_left(), 1)  # noqa: F821


def deferral_any():
    """Whether a deferred stock can stand in the frame: an opening stock, :func:`deferred_prem_pp_init`,
    or a deferral that still runs, :func:`deferral_m_left`. Where neither holds the stock is zero in every
    month, and the recursion of :func:`deferred_prem_bal_pp` is not run.
    """
    return deferred_prem_pp_init() > 0.0 or deferral_m_left() > 0   # noqa: F821


def deferred_prem_pre_pp(t):
    """The deferred premiums per policy **before the repayment of month t**, in euros: the stock standing at
    the end of month t - 1, accrued at :func:`deferral_rate_mth`, plus the instalment deferred in month t,
    :func:`deferral_inst_pp`.
    """
    return (deferred_prem_bal_pp(t - 1) * deferral_rate_mth()        # noqa: F821
            + deferral_inst_pp(t))                                   # noqa: F821


def deferral_repay_from_pp(t, stock):
    """The repayment of the deferred premiums collected in month t, per policy, in euros, out of ``stock``,
    the deferred stock before the repayment of month t (:func:`deferred_prem_pre_pp`).

    Collected in every month of the repayment window, :func:`deferral_repay_start_mth` up to
    :func:`deferral_repay_end_mth` exclusive, in which the premium flows (:func:`prem_flows`) and the
    *Beitragszahlungsdauer* has not run out (``duration(t) < prem_term()``): an equal share of what still
    stands, ``stock / (end - duration_mth(t))``, so that the last instalment clears the stock. The repayment
    is *zusätzlich zum Beitrag*: it is paid where the premium is paid and is not an instalment of the premium
    itself. A month without a premium pays nothing; what it would have repaid stays on the stock, which an
    exit sets off (**[std]**).
    """
    m = duration_mth(t)                                              # noqa: F821
    start = deferral_repay_start_mth()                               # noqa: F821
    end = deferral_repay_end_mth()                                   # noqa: F821
    if m < start or m >= end or duration(t) >= prem_term() or not prem_flows(t):  # noqa: F821
        return 0.0
    return stock / float(end - m)


def deferral_repay_pp(t):
    """The repayment of the deferred premiums collected in month t, per policy, in euros; zero outside the
    frame and where no stock is owed (:func:`deferral_repay_from_pp`). It is read by :func:`premiums`.
    """
    if t < t_start() or not deferral_any():                          # noqa: F821
        return 0.0
    return deferral_repay_from_pp(t, deferred_prem_pre_pp(t))        # noqa: F821


def deferred_prem_bal_pp(t):
    """The deferred premiums per policy **standing at the end of month t**, in euros: the stock at the
    valuation date, :func:`deferred_prem_pp_init`, accrued at :func:`deferral_rate_mth` each month, plus
    the instalments deferred in the frame, :func:`deferral_inst_pp`, less the repayments,
    :func:`deferral_repay_from_pp`.

    ``deferred_prem_bal_pp(t) = deferred_prem_pre_pp(t) - deferral_repay_from_pp(t, ...)``, from ``t_start()``,
    and :func:`deferred_prem_pp_init` before it. The stock is not a cash flow of its own: its repayment is
    collected as premium (:func:`premiums`), and the stock still standing is set off against an exit
    (:func:`setoff_pp`). The stock is zero in every month where :func:`deferral_any` does not hold
    (decision of 2026-11-26; **[std]**).
    """
    if t < t_start():                                                # noqa: F821
        return deferred_prem_pp_init()
    if not deferral_any():                                           # noqa: F821
        return 0.0
    # The accrual of deferred_prem_pre_pp(t) is written out here, not called: one frame per month
    # keeps the recursion down to the length of the frame from t_start().
    pre = (deferred_prem_bal_pp(t - 1) * deferral_rate_mth()         # noqa: F821
           + deferral_inst_pp(t))                                    # noqa: F821
    return pre - deferral_repay_from_pp(t, pre)                      # noqa: F821


def loan_pp_init():
    """The policy loan per policy outstanding at the valuation date, in euros, from the column
    ``loan_pp_init`` of the model point (*Policendarlehen*).

    Zero on the neutral points. The loan is not repaid in the frame: it stands at this amount until an
    exit, which sets it off against the benefit (:func:`loan_bal_pp`, :func:`setoff_pp`). A negative
    value raises a ``ValueError`` (decision of 2026-11-26, product-spec.md footnote 51).
    """
    v = float(model_point()["loan_pp_init"])                         # noqa: F821
    if v < 0.0:
        raise ValueError("invalid loan_pp_init")
    return v


def loan_rate():
    """The interest rate of the policy loan, per year, from the column ``loan_rate`` of the model point.

    Zero on the neutral points, and of meaning only where :func:`loan_pp_init` is above 0. A negative
    value raises a ``ValueError`` (decision of 2026-11-26, product-spec.md footnote 51).
    """
    v = float(model_point()["loan_rate"])                            # noqa: F821
    if v < 0.0:
        raise ValueError("invalid loan_rate")
    return v


def loan_int_pp(t):
    """The interest on the policy loan due in month t, per policy, in euros; zero otherwise.

    Paid **in advance**, at the start of each policy year: where month ``t`` opens a policy year
    (``t % 12 == 0``) and lies in the frame from the valuation date (``t >= duration_m_init()``), the
    amount is ``loan_pp_init() * loan_rate()``. The interest falls due on the loan, not on the premium,
    so it is charged in every premium state of the contract (decision of 2026-11-26, **[std]**: no
    source states the due date of a *Policendarlehen*'s interest).
    """
    if t < duration_m_init() or t % 12 != 0:                         # noqa: F821
        return 0.0
    return loan_pp_init() * loan_rate()                              # noqa: F821


def loan_cf(t):
    """The cash flow of the policy loan (*Policendarlehen*) in month t, income positive: the interest
    collected, :func:`loan_int_pp` times the contracts in force at the start of the month, :func:`pols_if`.

    The repayment is no cash flow of this column: the loan standing at an exit is set off against the
    benefit (:func:`setoff_pp`), so the benefit the claims read is the smaller amount, and this column
    holds the interest only. The interest is income of the insurer and enters :func:`net_cf` through
    :func:`income_other`, so :func:`check_net_cf` reconciles it (decision of 2026-11-26).

    Override reason: the policy loan earns interest that the premium does not carry,
    products/kapitallebensversicherung/technical-notes.md, "The policy loan"
    """
    return loan_int_pp(t) * pols_if(t)                               # noqa: F821


def loan_bal_pp(t):
    """The policy loan per policy **standing at the end of month t**, in euros: :func:`loan_pp_init`.

    The loan is not repaid in the frame, and its interest is paid as it falls due, so the balance does
    not move until an exit sets it off (:func:`setoff_pp`). Decision of 2026-11-26, **[std]**.
    """
    return loan_pp_init()                                            # noqa: F821


def prem_deposit_pp_init():
    """The premium deposit (*Beitragsdepot*) per policy at the valuation date, in euros, from the column
    ``prem_deposit_pp_init`` of the model point.

    Zero on the neutral points. While it reaches, the premium instalments are drawn from it
    (:func:`deposit_draw_pp`) instead of being collected, and the rest stands at the exit, which pays it with
    the benefit (:func:`deposit_bal_pp`). A negative value raises a ``ValueError`` (decision of 2026-11-26,
    product-spec.md footnote 52).
    """
    v = float(model_point()["prem_deposit_pp_init"])                 # noqa: F821
    if v < 0.0:
        raise ValueError("invalid prem_deposit_pp_init")
    return v


def deposit_rate():
    """The interest rate of the premium deposit, per year, from the item ``deposit_rate`` of
    *param_tariff_type.csv*: 1,0 % (decision of 2026-11-26, product-spec.md footnote 52).
    """
    v = float(param("deposit_rate"))                                 # noqa: F821
    if v < 0.0:
        raise ValueError("invalid deposit_rate")
    return v


def deposit_rate_mth():
    """The monthly accrual factor of the premium deposit: ``(1 + deposit_rate()) ** (1/12)``, the same
    convention as the monthly decrement rates and :func:`deferral_rate_mth` (decision of 2026-11-26, **[std]**).
    """
    return (1.0 + deposit_rate()) ** (1.0 / 12.0)                    # noqa: F821


def deposit_bal_pp(t):
    """The premium deposit per policy **standing at the end of month t**, in euros: the deposit at the valuation
    date, :func:`prem_deposit_pp_init`, before ``t_start()``; from ``t_start()`` on, the balance of the month
    before accrued at :func:`deposit_rate_mth`, less the instalment drawn from it in month t,
    :func:`deposit_draw_pp`.

    The deposit earns interest as a balance and is not a cash flow of its own: the interest is paid out with the
    remainder at an exit (:func:`benefit_death_pp`, :func:`benefit_maturity_pp`, :func:`surr_value_pp`), so
    :func:`net_cf` carries it through the claims. Zero where no deposit is opened (decision of 2026-11-26, **[std]**).
    """
    if prem_deposit_pp_init() <= 0.0:                                # noqa: F821
        return 0.0
    if t < t_start():                                                # noqa: F821
        return prem_deposit_pp_init()                                # noqa: F821
    # The accrual and the draw are written out here, not called: one frame per month keeps the recursion
    # down to the length of the frame from t_start(), as deferred_prem_bal_pp does.
    pre = deposit_bal_pp(t - 1) * deposit_rate_mth()                 # noqa: F821
    return pre - min(pre, prem_inst_pp(t))                           # noqa: F821


def deposit_draw_pp(t):
    """The premium instalment paid out of the deposit in month t, per policy, in euros: the instalment collected,
    :func:`prem_inst_pp`, up to what the deposit still stands at after the accrual of month t. Where the deposit
    is exhausted the instalment is collected in cash; where no deposit is opened, or before ``t_start()``, zero.

    It is not an income of its own: :func:`premiums` collects the instalment less this draw, so the premium
    income falls by the amount the deposit pays (decision of 2026-11-26, **[std]**).
    """
    if prem_deposit_pp_init() <= 0.0 or t < t_start():               # noqa: F821
        return 0.0
    pre = deposit_bal_pp(t - 1) * deposit_rate_mth()                 # noqa: F821
    return min(pre, prem_inst_pp(t))                                 # noqa: F821


def setoff_pp(t):
    """The amount **standing at the end of month t** that an exit in month t sets off against its benefit,
    in euros: the premium arrears, :func:`arrears_bal_pp`, the deferred premiums still unpaid,
    :func:`deferred_prem_bal_pp`, and the policy loan, :func:`loan_bal_pp`. An exit pays the benefit less
    this, floored at zero, which the three benefit cells apply (decision of 2026-11-26, **[std]**; the loan
    is product-spec.md footnote 51).
    """
    return arrears_bal_pp(t) + deferred_prem_bal_pp(t) + loan_bal_pp(t)  # noqa: F821


def acq_open_bal_pp(t):
    """The open acquisition cost per policy **standing at the end of month t**, in euros.

    The balance runs off in equal monthly parts ``acq_open_pp_init() / acq_m_left_init()``, the
    first of them in month ``t_start()``, so at the end of month ``t`` it is
    ``acq_open_pp_init() * (1 - (t - t_start() + 1) / acq_m_left_init())``, floored at zero, and it
    is zero from the month the months are run off. The cost was paid before the frame opens, so
    the repayment out of the premium is an allocation of premium already collected and moves **no**
    cash flow: :func:`net_cf` is unchanged by it, and only the surrender leg of :func:`surr_value_pp`
    reads the balance. Death and maturity pay no deduction.

    The schedule runs on the months and not on the premium instalments, so a contract that becomes
    *beitragsfrei* keeps repaying on the same months (**[std]**: the product spec states no rule for
    the open cost of a paid-up contract).
    """
    if t < t_start() or acq_open_pp_init() <= 0.0:                   # noqa: F821
        return 0.0
    n = acq_m_left_init()                                            # noqa: F821
    if n <= 0:
        raise ValueError("acq_open_pp_init above 0 needs acq_m_left_init above 0")
    run_off = (t - t_start() + 1) / n                                # noqa: F821
    return acq_open_pp_init() * max(0.0, 1.0 - run_off)              # noqa: F821


def bfz_year():
    """The **contractual, 1-based policy year** at whose end *Beitragsfreistellung* is
    elected; 0 means never.

    It is a policy-year *label* and not a frame index, which is why the column is left
    1-based: 0 has to stay free to mean "never".  The election falls at the end of policy
    year ``bfz_year()``, which is the end of period ``bfz_year() - 1`` and the start of
    period ``bfz_year()``, so :func:`is_paid_up` tests ``t >= bfz_year()`` while
    :func:`lapse_rate`, :func:`bfz_uplift_pp` and :func:`bfz_si_pp` read the election year
    itself as ``bfz_year() - 1``.  A value at or below :func:`duration_init` means the
    contract was already *beitragsfrei* when the frame opened.

    The model point carries the election as its first paid-up policy month, the core's
    :func:`pup_m`, counted from 1 with 0 for never: an election at the end of policy year
    ``y`` makes month ``12 y + 1`` the first paid-up one, so the year is
    ``(pup_m() - 1) // 12``.  A month inside a policy year is rounded down to the election
    at the end of the year before, and a month of the first policy year, 1 to 12, to 0:
    this convention holds no election before the end of policy year 1. An election that would
    fall after the end of the term, a year beyond :func:`policy_term`, never falls: the contract
    has run off at its *Ablauf* before, and there is no remaining cover for the § 169 value to
    buy, so the label is 0.

    Where ``pup_m`` is 0 and the contract is in arrears (:func:`arrears_paid_up_year`), the label
    is the one the arrears stand for: the contract becomes *beitragsfrei* two months after the
    valuation date and is read as electing at the end of the year that month falls in
    (decision of 2026-11-26).

    A **deterministic model point column, not a decrement**.  The corpus establishes the § 165
    VVG right in full and gives **no take-up rate at all**, and the one market aggregate that
    would bear on it mixes the paid-up route in with surrenders and cannot be split - so
    modelling the election as a schedule keeps an unsourced number out of the base run.  What
    that costs is stated rather than hidden: a real German book converts a material,
    duration-dependent share to *beitragsfrei*, and this model shows that path only where a
    model point elects it.
    """
    m = pup_m()
    if m > 0:
        year = (m - 1) // 12
        return year if year <= policy_term() else 0                  # noqa: F821
    return arrears_paid_up_year() or pause_paid_up_year()            # noqa: F821


def pup_start_mth():
    """The first paid-up month of the agreed *Beitragsfreistellung*: ``12 x bfz_year()``.

    The election falls at the end of policy year ``bfz_year()``, so the contract is paid-up
    from the first month of the next, the completed policy months ``12 x bfz_year()``; -1
    where ``bfz_year()`` is 0, no election, and -1 for a partial election (``bfz_share()`` below 1):
    a partial election does not make the contract paid-up as a whole, its paid-up share is
    :func:`pu_share`, and the contract stays ``paying`` for the rest.  The core's state of a month,
    ``prem_status_mth``, reads it, and :func:`is_paid_up` and :func:`prem_pp` ask it.

    Override reason: the election falls at the end of a policy year, from policy year 1 on,
    products/kapitallebensversicherung/technical-notes.md:151
    """
    if bfz_year() > 0 and bfz_share() >= 1.0:
        return 12 * bfz_year()
    return -1


def bfz_share():
    """The share of the contract made *beitragsfrei* by the election, from the model point's
    column ``bfz_share``, 0 to 1.

    1 is the whole contract, the election of the base case (:func:`is_paid_up`). Below 1 the
    election is a *teilweise Beitragsfreistellung*: from the election on the share
    ``bfz_share()`` of the contract is paid up, and the rest runs on with its premium and its
    sum insured in proportion (:func:`pu_share`, :func:`sum_insured_pp`; decision of
    2026-11-26). The column is neutral at 1 on every point, and a point that carries a share
    below 1 without an election (``pup_m`` 0) is not affected by it.

    Override reason: the share of a partial Beitragsfreistellung is a column of the model point,
    products/kapitallebensversicherung/product-spec.md, "Benefit provisions" (footnote 42)
    """
    v = float(model_point()["bfz_share"])                            # noqa: F821
    if not 0.0 <= v <= 1.0:
        raise ValueError("invalid bfz_share")
    return v


def pu_share(k):
    """s(k): the share of the contract that is *beitragsfrei* at the start of policy year k, from
    0 to 1.

    1 where :func:`is_paid_up` holds, the whole contract. Under a partial election
    (:func:`bfz_share` below 1) it is ``bfz_share()`` from policy year ``bfz_year()`` on, the
    election year itself still at 0, since the election falls at its end. 0 otherwise, and 0
    where a partial election fails: the paid-up sum actually bought, ``bfz_share() x bfz_si_pp()``,
    must reach ``bfz_min_sum``, and where it does not the whole election fails and
    :func:`bfz_fails` turns it into a surrender (decision of 2026-11-26).

    The shares are read by the cells that carry a share of the contract: the premium
    :func:`prem_pp` takes ``1 - pu_share``; the sum insured :func:`sum_insured_pp` and the reserve
    :func:`res_pp` mix the two parts; the *beitragsfreie* administration :func:`expenses_paid_up_pp`
    is struck on the paid-up part alone. The paid-up part is the paid-up sum of the whole contract,
    :func:`bfz_si_pp`, times the share, and the premium-paying part is the same contract with its
    premium and its sum in proportion, so its reserve is ``1 - pu_share`` times the premium-paying
    reserve of the whole. Both are linear in the share, so :func:`check_res_roll_fwd` closes on the
    blend.
    """
    if reinstated(k):                                                # noqa: F821
        return 0.0
    if is_paid_up(k):                                                # noqa: F821
        return 1.0
    if bfz_year() <= 0 or k < bfz_year() or bfz_share() <= 0.0:     # noqa: F821
        return 0.0
    if bfz_share() * bfz_si_pp() < param("bfz_min_sum"):            # noqa: F821
        return 0.0
    return bfz_share()


def sum_insured_pp(k):
    """SI(k): the guaranteed sum insured per policy at the start of policy year k, in euros, after any
    *Entnahme* (product-spec.md footnote 123): :func:`sum_insured_base_pp` times :func:`wd_factor`, which is 1
    in every year where no withdrawal is paid. The sum the death, maturity and surrender cells read.
    """
    return wd_factor(k) * sum_insured_base_pp(k)                     # noqa: F821


def sum_insured_base_pp(k):
    """The guaranteed sum insured per policy at the start of policy year k before any withdrawal, in euros:
    ``(1 - pu_share(k)) x sum_assured() + pu_share(k) x bfz_si_pp()``.

    The sum the death, maturity and surrender-leg cells read in place of :func:`sum_assured`.
    Where the contract is not paid-up at all it is :func:`sum_assured`; where it is paid-up as a
    whole, :func:`bfz_si_pp`; under a partial election the premium-paying part keeps its share of
    the contractual sum and the paid-up part its share of the paid-up sum (decision of 2026-11-26). Where the
    premium dynamic acts the additional sums bought so far, :func:`dyn_sum_pp`, are part of the sum of a
    premium-paying contract (product-spec.md footnote 119). A ``benefit`` top-up's additional sum,
    :func:`topup_sum_pp`, is part of it from its anniversary on (product-spec.md footnote 121). The granted
    guaranteed increase, :func:`nv_sum_pp`, is part of it from its anniversary on (footnote 124).
    """
    s = pu_share(k)
    if s <= 0.0:
        return sum_assured_pause() + dyn_sum_pp(k) + topup_sum_pp(k) + nv_sum_pp(k)   # noqa: F821
    if s >= 1.0:
        return bfz_si_pp()                                           # noqa: F821
    return (1.0 - s) * sum_assured_pause() + s * bfz_si_pp()         # noqa: F821


def res_paid_up_pp(k):
    """The paid-up part of the reserve per policy at the start of policy year k, in euros:
    ``pu_share(k) x bfz_si_pp() x pu_single_prem(k, "res")``, zero where nothing is paid up.

    The *Deckungskapital* the paid-up administration of :func:`expenses_paid_up_pp` is charged on:
    the reserve of the paid-up part only, so under a partial election the premium-paying part,
    which pays its premium, does not carry that charge (decision of 2026-11-26).
    """
    s = pu_share(k)
    if s <= 0.0:
        return 0.0
    return s * bfz_si_pp() * pu_single_prem(k, "res")                # noqa: F821


# --- the tariff verbunden: the second life and the joint first death ------

def joint_life():
    """Whether the model point is of the tariff ``verbunden`` (*verbundene Leben*): a contract on two
    lives that pays the sum insured on the first death of them (``joint_form`` ``first``) or on the last
    death of them (``joint_form`` ``last``), and at the *Ablauf* if the contract is then still in force
    (product-spec.md footnotes 77 and 78). The first-order and the best-estimate survivorship then stand on
    both lives, which die independently: under ``first`` the joint death rate of a year is ``q1 + q2 - q1 q2``
    of the two lives' rates, under ``last`` the rate of the second death on the survivors of either life.

    False for every other tariff, which keeps every other point on its single life. Raises ``ValueError``
    where the tariff is ``verbunden`` but the point is not two lives with ``joint_form`` ``first`` or ``last``
    and the second life alive at the valuation date: ``survivor`` is not implemented, and a contract on two
    lives that has already lost one of them has no in-force to project.
    """
    if model_point()["tariff_id"] != "verbunden":                    # noqa: F821
        return False
    if lives() != 2 or joint_form() not in ("first", "last") or life2_alive_init() != 1:  # noqa: F821
        raise ValueError("tariff verbunden needs two lives, joint_form first or last and the second life alive")
    return True


def joint_last():
    """Whether the tariff verbunden is joined by ``joint_form`` ``last``: the contract ends with the second
    death, and its death rate is the rate of that death, on the survivors of either life
    (product-spec.md footnote 78)."""
    return joint_life() and joint_form() == "last"                   # noqa: F821


def tariff_life_survival(y, purpose, life):
    """The first-order survivorship of one of the two lives to the start of policy year y on the bases of
    ``purpose``: the product of ``1 - mort_rate_tariff_life(12 j, purpose)`` over ``j < y`` for the first life,
    and of ``1 - mort_rate_tariff_life2(12 j, purpose)`` for the second (``life`` = 1 or 2). Read under
    ``last`` alone, where the joint survivorship is built from the two lives (footnote 78).
    """
    rate = mort_rate_tariff_life if life == 1 else mort_rate_tariff_life2   # noqa: F821
    p = 1.0
    for j in range(y):
        p *= 1.0 - rate(12 * j, purpose)                             # noqa: F821
    return p


def joint_last_survival(y, purpose):
    """The first-order survivorship of the contract on the last death to the start of policy year y, ``p1 + p2 -
    p1 p2`` of the two lives' survivorships: the probability that at least one of the two lives is alive, the lives
    dying independently (product-spec.md footnote 78).
    """
    p1 = tariff_life_survival(y, purpose, 1)
    p2 = tariff_life_survival(y, purpose, 2)
    return p1 + p2 - p1 * p2


def mort_table_access2(sex_code):
    """The access of the main mortality role for the second life of ``sex_code``:
    ``(table, age_shift, factor)``.

    The second life takes the table of its smoker status ``smoker2`` from generation 2008 on (``mort_smoker_from_gen``), as the
    first life does in :func:`mort_table_access`: the table of the item ``mort_r_table``
    (``dav2008t_r_proxy``) for a smoker, of ``mort_nr_table`` (``dav2008t_nr_proxy``) for a non-smoker, both
    rows of *param_tariff_type.csv*, at age shift 0 and factor 1. Every other generation and status takes the table of
    the item ``mort_table``, which is also what the core gives where ``param_table_keys.csv`` names no row,
    and this product holds no such file.

    Override reason: from generation 2008 on the second life's smoker status chooses its death table,
    products/kapitallebensversicherung/technical-notes.md, "The tariff verbunden"
    """
    if int(tariff_generation()) >= param("mort_smoker_from_gen"):    # noqa: F821
        status = smoker_key2()                                       # noqa: F821
        if status == "R":
            return (param("mort_r_table"), 0, 1.0)                   # noqa: F821
        if status == "N":
            return (param("mort_nr_table"), 0, 1.0)                  # noqa: F821
    return (mort_table_name(), 0, 1.0)                               # noqa: F821


def mort_rate_at_age2(x):
    """The table death rate of the second life at attained age x on its own sex, the base of its best
    estimate :func:`mort_rate2`: the core's table rate of the second life, or for a woman of a generation
    with a discount the men's table rate less it (:func:`mort_female_rate`), as :func:`mort_rate_at_age`
    does for the first life.

    Override reason: the second life of a woman of generation 1942 stands on the same discount as the
    first life, products/kapitallebensversicherung/technical-notes.md, "The tariff verbunden"
    """
    if sex2() == "F" and mort_female_discount() > 0.0:               # noqa: F821
        return mort_female_rate(mort_rate_table2("M", x))            # noqa: F821
    return mort_rate_table2(sex2(), x)                               # noqa: F821


def mort_rate_table_basis2(sex_code, x, purpose):
    """The rate of the main role's table for the second life of ``sex_code`` in the set of calculation
    bases of ``purpose``: the table a basis set of the purpose chooses, else :func:`mort_table_access2`.
    The second life's counterpart of the core's ``mort_rate_table_basis``, and the base of its first-order
    rate :func:`mort_rate_sex_tariff2`.
    """
    if "mort_table" in basis_set(purpose):                           # noqa: F821
        return mort_rate_table_of2(mort_table_basis(purpose), sex_code, x, 0, 1.0)  # noqa: F821
    table, age_shift, factor = mort_table_access2(sex_code)          # noqa: F821
    return mort_rate_table_of2(table, sex_code, x, age_shift, factor)  # noqa: F821


def mort_rate_sex_tariff2(sex_code, x, purpose):
    """The first-order rate of ``purpose`` of the second life's ``sex_code`` at attained age x, before the
    unisex blend: the table rate of the sex, or for a woman of a generation with a discount the men's rate
    less it. As :func:`mort_rate_sex_tariff`, for the second life.
    """
    if sex_code == "F" and mort_female_discount() > 0.0:             # noqa: F821
        return mort_female_rate(mort_rate_table_basis2("M", x, purpose))  # noqa: F821
    return mort_rate_table_basis2(sex_code, x, purpose)              # noqa: F821


def mort_rate_tariff_at_age2(x, purpose):
    """The first-order base rate of ``purpose`` of the second life at attained age x: the unisex blend
    of the two sexes where :func:`mort_tariff_unisex` is 1, else the rate of the second life's own sex.
    As :func:`mort_rate_tariff_at_age` for the first life, with ``sex2()``.
    """
    if not mort_tariff_unisex():                                     # noqa: F821
        return mort_rate_sex_tariff2(sex2(), x, purpose)             # noqa: F821
    return unisex_blend(mort_rate_sex_tariff2("M", x, purpose),      # noqa: F821
                        mort_rate_sex_tariff2("F", x, purpose))      # noqa: F821


def mort_rate_tariff_life(t, purpose):
    """The first-order annual death rate of the first life in month t, ``mort_rate_tariff_base(t)``
    with the loading of :func:`mort_load_tariff`, 1 where the base is 1: the rate :func:`mort_rate_tariff`
    reads on every single-life tariff.
    """
    q = mort_rate_tariff_base(t, purpose)                            # noqa: F821
    if q >= 1.0:
        return 1.0
    return mort_load_tariff(t, purpose) * q                          # noqa: F821


def mort_rate_tariff_life2(t, purpose):
    """The first-order annual death rate of the second life in month t, the second life's base at its
    attained age :func:`age2` with the same loading of :func:`mort_load_tariff` as the first life's.
    """
    q = mort_rate_tariff_at_age2(age2(t), purpose)                   # noqa: F821
    if q >= 1.0:
        return 1.0
    return mort_load_tariff(t, purpose) * q                          # noqa: F821


def mort_rate_tariff(t, purpose):
    """The first-order (tariff) annual death rate of ``purpose`` in month t of the contract's death leg.

    On every tariff but ``verbunden`` the first life's rate :func:`mort_rate_tariff_life`. On the tariff
    verbunden under ``first`` the joint rate of the two lives, ``q1 + q2 - q1 q2`` of :func:`mort_rate_tariff_life`
    and :func:`mort_rate_tariff_life2`, capped at 1: the first death of the two ends the contract, so the core's
    survivorship :func:`pols_tariff` is the survivorship of both lives and the death leg of
    :func:`tariff_death_pv` is the first death (product-spec.md footnote 77). Under ``last`` the annual rate of
    policy year ``t // 12`` is the rate of the second death, ``1 - p(y+1) / p(y)`` on :func:`joint_last_survival`,
    so the survivorship of the contract is the survivors of either life and the death leg is the last death
    (footnote 78).

    Override reason: the death rate of a contract on two lives is the rate of the death that ends it,
    products/kapitallebensversicherung/product-spec.md, footnotes 77 and 78
    """
    q1 = mort_rate_tariff_life(t, purpose)                           # noqa: F821
    if not joint_life():                                             # noqa: F821
        return q1
    if joint_form() == "last":                                       # noqa: F821
        y = int(t) // 12
        s0 = joint_last_survival(y, purpose)
        if s0 <= 0.0:
            return 1.0
        s1 = joint_last_survival(y + 1, purpose)
        return min(1.0, max(0.0, 1.0 - s1 / s0))
    q2 = mort_rate_tariff_life2(t, purpose)                          # noqa: F821
    return min(1.0, q1 + q2 - q1 * q2)


def tariff_q_year(k, purpose):
    """The annual first-order death rate of policy year k on the bases of ``purpose``, the rate the
    survival and the Fackler terms of the premium and the reserve read: the first life's rate at
    ``age_y(k)`` on every single-life tariff, as before, and on the tariff verbunden the joint rate of the
    two lives at month ``12 k`` (:func:`mort_rate_tariff`). Where the single life read ``age_y(k) + j`` in a
    loop over j, the loop reads ``tariff_q_year(k + j)``, the same rate.
    """
    if joint_life():                                                 # noqa: F821
        return mort_rate_tariff(12 * k, purpose)                     # noqa: F821
    return mort_rate_tariff_at_age(age_y(k) + rating_shift_at(12 * k, purpose), purpose)   # noqa: F821


def mort_rate_tariff_base(t, purpose):
    """The first-order base rate of ``purpose`` in month t: the rate at the attained age ``age(t)``, plus the
    age shift :func:`rating_shift_at` read at the opening month of the policy year of t, so a tariff rate is
    rated or not as a whole year (the rate of the premium always carries it, see :func:`rating_applies`).

    Override reason: the tariff rate of a substandard risk reads the table at the shifted age, and the
    shift ends with the rating on the reserve, products/kapitallebensversicherung/technical-notes.md,
    "The end of the Risikozuschlaege"
    """
    year_open = 12 * (int(t) // 12)                                  # noqa: F821
    return mort_rate_tariff_at_age(age(t) + rating_shift_at(year_open, purpose), purpose)   # noqa: F821


def joint_mort_rate_mth(t):
    """The monthly death rate of the contract's in-force in month t: :func:`mort_rate_mth` on every tariff
    but ``verbunden``. On the tariff verbunden under ``first`` the joint monthly rate of the two lives,
    ``q1 + q2 - q1 q2`` of :func:`mort_rate_mth` and :func:`mort_rate_mth2`, the first death ending the
    contract (product-spec.md footnote 77). Under ``last`` the conditional rate of the second death,
    ``prob_second_death(t) / prob_any_alive(t)`` of the core's state probabilities, so the in-force is the
    survivors of either life and the death is the second one (footnote 78).
    """
    if not joint_life():                                             # noqa: F821
        return mort_rate_mth(t)                                      # noqa: F821
    if joint_form() == "last":                                       # noqa: F821
        alive = prob_any_alive(t)                                    # noqa: F821
        if alive <= 0.0:
            return 0.0
        return min(1.0, max(0.0, prob_second_death(t) / alive))      # noqa: F821
    q1 = mort_rate_mth(t)                                            # noqa: F821
    q2 = mort_rate_mth2(t)                                           # noqa: F821
    return min(1.0, q1 + q2 - q1 * q2)


def bonus_mort_rate_at_age2(x):
    """q_B2(x): the first-order death rate of the bonus basis of the second life at attained age x, generation
    2025, as :func:`bonus_mort_rate_at_age` for the first life: the table of the second life's smoker status
    (the items ``mort_r_table``, ``mort_nr_table``, otherwise ``mort_table``), at factor 1, and the unisex blend
    of the two sexes. No age shift, the rating being the first life's.
    """
    status = smoker_key2()                                           # noqa: F821
    if status == "R":
        table = param("mort_r_table")                                # noqa: F821
    elif status == "N":
        table = param("mort_nr_table")                               # noqa: F821
    else:
        table = mort_table_name()                                    # noqa: F821
    q_m = mort_rate_table_of2(table, "M", x, 0, 1.0)                 # noqa: F821
    q_f = mort_rate_table_of2(table, "F", x, 0, 1.0)                 # noqa: F821
    return unisex_blend(q_m, q_f)                                    # noqa: F821


def bonus_q_year(y):
    """The annual death rate of the bonus basis in policy year y: :func:`bonus_mort_rate_at_age` of the first
    life at ``age_y(y)``, and on the tariff verbunden the joint rate with :func:`bonus_mort_rate_at_age2` of the
    second life at ``age2(12 y)``, ``q1 + q2 - q1 q2``, capped at 1 (product-spec.md footnote 77). Under ``last``
    the rate of the second death on the bonus survivorship of either life, :func:`bonus_survival_last` (footnote 78).
    """
    if joint_last():                                                 # noqa: F821
        s0 = bonus_survival_last(y)
        if s0 <= 0.0:
            return 1.0
        return min(1.0, max(0.0, 1.0 - bonus_survival_last(y + 1) / s0))
    q1 = bonus_mort_rate_at_age(age_y(y))                            # noqa: F821
    if not joint_life():                                             # noqa: F821
        return q1
    q2 = bonus_mort_rate_at_age2(age2(12 * y))                       # noqa: F821
    return min(1.0, q1 + q2 - q1 * q2)


def bonus_survival_last(y):
    """The survivorship of the contract on the last death on the bonus basis to the start of policy year y: ``p1 + p2 -
    p1 p2`` of the two lives' survivorships on :func:`bonus_mort_rate_at_age` (first life, ``age_y(j)``) and
    :func:`bonus_mort_rate_at_age2` (second life, ``age2(12 j)``) over ``j < y`` (product-spec.md footnote 78).
    """
    p1 = 1.0
    p2 = 1.0
    for j in range(y):
        p1 *= 1.0 - bonus_mort_rate_at_age(age_y(j))                 # noqa: F821
        p2 *= 1.0 - bonus_mort_rate_at_age2(age2(12 * j))            # noqa: F821
    return p1 + p2 - p1 * p2


# --- the projection frame --------------------------------------------------

# --- the bases -------------------------------------------------------------

def mort_be_factor():
    """The step from the first-order table to the best estimate, 0.75, from *param_tariff_type.csv*.

    The table rates are those of the tariff's table, ``mort_table`` in
    *param_tariff_type.csv*, read from the core's table factory: the core's
    ``mort_rate_at_age(x)`` on this policy's own ``sex``, the base of the best estimate
    ``mort_rate(t)`` this factor stands on, and the core's ``mort_rate_tariff_at_age(x)``, the
    unisex blend at ``unisex_mix_male`` (or the own sex's rate before 2013, :func:`mort_tariff_unisex`),
    which every pricing and reserving formula reads and which no factor touches.

    Override reason: the best estimate is 0.75 of the first-order table, a 33 % safety
    loading and a tariff parameter in *param_tariff_type.csv*,
    products/kapitallebensversicherung/model.md:512
    """
    return param("mort_be_factor")                                   # noqa: F821


def mort_tariff_unisex():
    """Whether the first-order tariff rate reads the unisex blend (1) or the table of the
    insured's own sex (0), from the item ``mort_tariff_unisex``.

    1 for the generations from 2013 on, whose tariff prices unisex since 21 December 2012
    [REG-R34], and 0 for the generations before 2013 (1942 to 2012), which price and reserve
    on the table of the insured's own sex, ``mort_rate_table_basis(sex(), x, purpose)`` in
    :func:`mort_rate_tariff_at_age`.  The item is a generation fact, a row of
    *param_keyed.csv* per generation before 2013 (decision of 2026-11-26), and the
    *param_tariff_type.csv* row holds the unisex value 1 for every other generation.  The
    decrement :func:`mort_rate_base` reads the own sex on every generation, as before.

    Override reason: the first-order tariff rate of the generations before 2013 is the table
    of the insured's own sex, products/kapitallebensversicherung/param_keyed.csv
    """
    return int(param("mort_tariff_unisex"))                          # noqa: F821


def mort_female_discount():
    """The *Abschlag* on the men's death rate at which a woman is priced, reserved and
    projected, from the item ``mort_female_discount``: 0.30 for generation 1942, 0 elsewhere.

    Where it is 0 a woman takes the table rate of her own sex, as before. Where it is positive
    a woman's rate is ``1 - mort_female_discount()`` times the **men's** rate of the same table
    at the same age (:func:`mort_female_rate`), in the tariff rate :func:`mort_rate_tariff_at_age`
    and in the best estimate :func:`mort_rate_at_age`, so the discount reaches the premium, the
    reserve and the projection alike (decision of 2026-11-26).

    Override reason: the women of generation 1942 take 70 % of the men's death rate,
    products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("mort_female_discount"))                      # noqa: F821


def mort_female_rate(q_m):
    """The woman's rate that a generation with a discount takes from the men's rate ``q_m``:
    ``(1 - mort_female_discount()) q_m``, a rate of 1 staying 1 as the core's table caps it.

    Override reason: the discount is taken on the men's probability, not on the women's own
    table entry, products/kapitallebensversicherung/technical-notes.md
    """
    if q_m >= 1.0:
        return 1.0
    return (1.0 - mort_female_discount()) * q_m


def mort_rate_sex_tariff(sex_code, x, purpose):
    """The first-order rate of ``purpose`` of ``sex_code`` at attained age x, before the unisex
    blend: the table rate of the sex, or, for a woman of a generation with a discount, the men's
    rate less it (:func:`mort_female_rate`).

    Override reason: the tariff rate of a woman of generation 1942 is the men's table rate less
    30 %, products/kapitallebensversicherung/technical-notes.md
    """
    if sex_code == "F" and mort_female_discount() > 0.0:
        return mort_female_rate(mort_rate_table_basis("M", x, purpose))  # noqa: F821
    return mort_rate_table_basis(sex_code, x, purpose)               # noqa: F821


def mort_rate_tariff_at_age(x, purpose):
    """The first-order base rate of ``purpose`` at attained age x: the rate of the insured's own
    sex where :func:`mort_tariff_unisex` is 0 (generations before 2013), else the unisex blend of
    the two sexes; each sex's rate is :func:`mort_rate_sex_tariff`, so the female discount of a
    generation enters the premium and the reserve.

    Under the tariff kapitalisierung (:func:`kapitalisierung`) the rate is 0 on the purposes ``prem``, ``res``
    and ``surr``: the premium and the reserves stand on no mortality (product-spec.md footnote 84). The purpose
    ``bonus`` keeps its table, as the bonus basis is not the premium or the reserve.

    Override reason: the tariff of generations before 2013 reads the own sex, and the women of
    generation 1942 take the men's rate less 30 %,
    products/kapitallebensversicherung/technical-notes.md
    """
    if kapitalisierung() and purpose != "bonus":                     # noqa: F821
        return 0.0
    if not mort_tariff_unisex():                                     # noqa: F821
        return mort_rate_sex_tariff(sex(), x, purpose)               # noqa: F821
    return unisex_blend(mort_rate_sex_tariff("M", x, purpose),       # noqa: F821
                        mort_rate_sex_tariff("F", x, purpose))       # noqa: F821


def mort_rate_base(t):
    """The annual table death rate in month t before the best-estimate factor: the table rate at the
    attained age ``age(t)`` plus :func:`rating_shift_at` on the best estimate (``be``), so that a
    substandard risk's shift ends with its rating (``rating_end_m``).

    Override reason: the best estimate reads the table at the shifted age while the rating holds,
    products/kapitallebensversicherung/technical-notes.md, "The end of the Risikozuschlaege"
    """
    return mort_rate_at_age(age(t) + rating_shift_at(t, "be"))      # noqa: F821


def mort_rate_at_age(x):
    """The table death rate at attained age x on the model point's own sex, the base of the best
    estimate :func:`mort_rate_base`: the core's table rate of the sex, or, for a woman of a
    generation with a discount, the men's table rate less it (:func:`mort_female_rate`).

    Override reason: the best estimate of a woman of generation 1942 stands on 70 % of the men's
    table rate, products/kapitallebensversicherung/technical-notes.md
    """
    if sex() == "F" and mort_female_discount() > 0.0:                # noqa: F821
        return mort_female_rate(mort_rate_table("M", x))             # noqa: F821
    return mort_rate_table(sex(), x)                                 # noqa: F821


def rating_add_rate():
    """The additive *Risikozuschlag* as an annual rate: ``rating_add_permille`` of the model point
    divided by 1000, per policy year, of the sum.

    It is the extra annual death rate that :func:`mort_rate` adds to the second-order rate while
    the rating holds (:func:`rating_add_active`), and its premium is this rate times
    :func:`sum_assured` (:func:`rating_prem_pp`).  Zero on every shipped point.
    """
    return float(model_point()["rating_add_permille"]) / 1000.0      # noqa: F821


def rating_add_active(t):
    """Whether the additive *Risikozuschlag* holds in month t: a rate above 0 and the rating not yet ended.

    ``rating_end_m`` is the last policy month with the rating, counted from 1, and 0 for never
    ending (docs/core.md, "The agreed events").  Month ``t`` is policy month ``t + 1`` counted from
    issue, so the rating holds while ``t < rating_end_m``.

    Override reason: the additive rating of the model point ends with its column ``rating_end_m``,
    products/kapitallebensversicherung/technical-notes.md, "The additive Risikozuschlag"
    """
    if rating_add_rate() <= 0.0:                                     # noqa: F821
        return False
    end = int(model_point()["rating_end_m"])                         # noqa: F821
    return end == 0 or t < end


def rating_prem_pp(k):
    """The additive *Risikozuschlag* on the premium in policy year k, in euros per policy:
    :func:`rating_add_rate` times :func:`sum_assured`, times the share of the year's twelve
    months in which the rating holds, charged in the first month of the year.  Zero otherwise.

    The rating ends after policy month ``rating_end_m`` (:func:`rating_add_active`), so a year
    in which it ends part way is charged for the rated months only: the count of months
    ``t`` in ``[12 k, 12 k + 12)`` with ``t < rating_end_m``, divided by 12. A year the rating
    holds through is charged in full, and ``rating_end_m`` of 0 never ends it.

    It is added to :func:`prem_pp`, unloaded by ``phi``, and it is not part of the premium
    equivalence or of the reserves: see the technical notes, "The additive Risikozuschlag".
    """
    if rating_add_rate() <= 0.0:                                     # noqa: F821
        return 0.0
    end = int(model_point()["rating_end_m"])                         # noqa: F821
    if end == 0:
        months = 12
    else:
        months = min(12, max(0, end - 12 * k))
    if months <= 0:
        return 0.0
    return rating_add_rate() * sum_assured() * months / 12.0         # noqa: F821


def mort_rate(t):
    """q2(t): the second-order **annual** death rate of the policy year containing month t, the
    best estimate that drives every decrement and claim.

    The core's :func:`mort_rate` on the best-estimate factor and trend, capped at 1, with the
    additive *Risikozuschlag* :func:`rating_add_rate` added while :func:`rating_add_active` holds,
    and the sum capped at 1 again.  A table rate of 1 is a certainty and stays 1 whatever the
    rating.  The first-order rates :func:`mort_rate_tariff_at_age` of the premium and the reserves
    do not read it.

    Override reason: the additive rating loads the second-order death rate by the per mille of the
    sum of the model point, products/kapitallebensversicherung/technical-notes.md, "The additive Risikozuschlag"
    """
    q_base = mort_rate_base(t)                                       # noqa: F821
    if q_base >= 1.0:
        return 1.0
    q = min(1.0, q_base * mort_be_factor() * mort_be_trend(t))       # noqa: F821
    if rating_add_active(t):                                         # noqa: F821
        q = min(1.0, q + rating_add_rate())                          # noqa: F821
    return q


# rating_age_shift() is the core's read cell of the column (docs/core.md, "The tariff
# features"): the reads of the life's table add it to the attained age through
# rating_shift_at(), the premium for the whole term, the reserves and the best estimate while
# the rating holds, technical-notes.md, "The age shift of a substandard risk".


def rating_applies(t, purpose):
    """Whether the Risikozuschlag of the factor and of the age shift holds in month t on the bases of ``purpose``.

    The premium (``prem``) and the bonus basis (``bonus``) stand on the rated values for the whole
    term: the premium the contract was struck with stays as it is, and a bonus sum keeps the price
    it was bought at. The reserve (``res``), the surrender value (``surr``) and the best estimate
    (``be``, the second-order rate of the projection) hold the rating while ``t < rating_end_m``, the
    last policy month with it, 0 for never ending (docs/core.md, "The agreed events"), and read the
    neutral values after it. A tariff rate is read at the opening month of its policy year, so a
    year is rated or not as a whole, as the annual reserve and its roll-forward require.

    Override reason: the rating of the model point ends with its column ``rating_end_m``,
    products/kapitallebensversicherung/technical-notes.md, "The end of the Risikozuschlaege"
    """
    if purpose in ("prem", "bonus"):
        return True
    end = int(model_point()["rating_end_m"])                         # noqa: F821
    return end == 0 or t < end


def rating_factor_at(t, purpose):
    """The Risikozuschlag factor :func:`rating_factor` where :func:`rating_applies` holds, and 1 after it has ended.

    Override reason: the factor ends with the rating, products/kapitallebensversicherung/technical-notes.md,
    "The end of the Risikozuschlaege"
    """
    if rating_applies(t, purpose):                                   # noqa: F821
        return rating_factor()                                       # noqa: F821
    return 1.0


def rating_shift_at(t, purpose):
    """The age shift :func:`rating_age_shift` where :func:`rating_applies` holds, and 0 after the rating has ended.

    The shift is added to the attained age by the reads of the life's table (:func:`mort_rate_base`,
    :func:`mort_rate_tariff_base`, :func:`tariff_q_year`), since the table access no longer carries it.

    Override reason: the age shift ends with the rating, products/kapitallebensversicherung/technical-notes.md,
    "The end of the Risikozuschlaege"
    """
    if rating_applies(t, purpose):                                   # noqa: F821
        return rating_age_shift()                                    # noqa: F821
    return 0


def mort_table_access(sex_code):
    """The access of the main mortality role for the insured life of ``sex_code``:
    ``(table, age_shift, factor)``, the table of the life's smoker status from generation 2008 on,
    the item ``mort_smoker_from_gen`` of *param_tariff_type.csv*.

    From generation 2008 on a smoker (``R``) is priced, reserved and projected on the table of
    the item ``mort_r_table`` (``dav2008t_r_proxy`` of the core's table factory) and a non-smoker
    (``N``) on that of ``mort_nr_table`` (``dav2008t_nr_proxy``), both rows of
    *param_tariff_type.csv*, each at factor 1, for the tariff rate and the best estimate alike
    (decision of 2026-11-26). The age shift of the life, :func:`rating_age_shift`, is no longer
    carried by the access: the reads that price, reserve and project a life add :func:`rating_shift_at`
    to the attained age, so the shift can end with the rating (``rating_end_m``) on the reserve and
    the best estimate while the premium keeps it. The access therefore gives the shift 0. A life of ``-`` in the smoker
    status, and every generation before 2008, takes the table of the item ``mort_table`` as
    before, which the core's :func:`mort_table_access` gives. The access reads the model point's smoker status,
    :func:`smoker_key`, and not a row of ``param_table_keys.csv``: the loader refuses a keyed
    row of ``mort_table`` while ``param_keyed.csv`` holds that item for the generations 1942 to
    2007.

    Override reason: from generation 2008 on the smoker status chooses the death table,
    products/kapitallebensversicherung/technical-notes.md, "Generations from 2008"
    """
    if int(tariff_generation()) >= param("mort_smoker_from_gen"):    # noqa: F821
        status = smoker_key()                                        # noqa: F821
        if status == "R":
            return (param("mort_r_table"), 0, 1.0)                   # noqa: F821
        if status == "N":
            return (param("mort_nr_table"), 0, 1.0)                  # noqa: F821
    return (mort_table_name(), 0, 1.0)                               # noqa: F821


def hoechstrechnungszins():
    """The § 2 DeckRV *Höchstrechnungszins* for this contract's tariff generation.

    A **generation fact**: the ceiling of the generation the contract is sold in applies for
    the whole term, whatever the year of issue.  Every generation of the list has its row of
    *deckrv_table.csv*; the generations without a rate of their own take the rate of the next
    older one **[std]**.

    Override reason: the ceiling is read from the product's generation-keyed
    *deckrv_table.csv* at ``tariff_generation()``, products/kapitallebensversicherung/technical-notes.md,
    section "(a) Contractual / guaranteed elements"
    """
    return float(data.deckrv_table_dict()["hoechstrechnungszins"][int(tariff_generation())])   # noqa: F821


def zillmer_max():
    """The § 4 DeckRV *Höchstzillmersatz* for this contract's tariff generation.

    40 ‰ of the *Beitragssumme* to generation 2013 and **25 ‰ from generation 2015**, the LVRG
    cut; generations 1942, 1967 and 1987 carry **35 ‰ of the Versicherungssumme** instead
    (decision of 2026-11-26), on the base :func:`zillmer_base` reads.  A cap on the **charge**,
    and not to be confused with § 169 Abs. 3 VVG's five-year spreading, which is a floor on
    the **value**: :func:`check_zillmer_cap` and :func:`check_surr_floor` assert the two
    separately for that reason.
    """
    return float(data.deckrv_table_dict()["hoechstzillmersatz"][int(tariff_generation())])   # noqa: F821


def zillmer_base_sum():
    """1 where the § 4 *Zillmersatz* of this contract's generation is a fraction of the
    *Versicherungssumme*, 0 where it is a fraction of the *Beitragssumme*.

    Read from the ``zillmer_base_sum`` column of *deckrv_table.csv* at ``tariff_generation()``:
    1 for generations 1942, 1967 and 1987 (decision of 2026-11-26), 0 for every other.

    Override reason: the base of the Zillmer ceiling is a generation fact in the product's
    generation-keyed *deckrv_table.csv*, products/kapitallebensversicherung/product-spec.md,
    "Charges"
    """
    return int(data.deckrv_table_dict()["zillmer_base_sum"][int(tariff_generation())])   # noqa: F821


def zillmer_cap_base():
    """The base of the § 4 DeckRV ceiling of this contract's generation: the *Versicherungssumme*
    where :func:`zillmer_base_sum` is 1, else the *Beitragssumme* :func:`beitragssumme`.

    The ceiling of the generation is struck on this base whatever the sales channel; the
    *Zillmersatz* of a makler contract is struck on the *Beitragssumme* in :func:`zillmer_base`.

    Override reason: the ceiling of generations 1942, 1967 and 1987 is struck on the
    *Versicherungssumme*, products/kapitallebensversicherung/deckrv_table.csv
    """
    if zillmer_base_sum():
        return sum_assured()                                         # noqa: F821
    return beitragssumme()                                           # noqa: F821


def zillmer_base():
    """The base the *Zillmersatz* is struck on, ``Z``: the *Beitragssumme* :func:`beitragssumme`
    for a makler contract, else :func:`zillmer_cap_base`, the *Versicherungssumme* for
    generations 1942, 1967 and 1987 and the *Beitragssumme* for every other.

    Override reason: the Zillmer base of generations 1942, 1967 and 1987 is the
    *Versicherungssumme*, and the makler's 25 ‰ is a *Beitragssumme* rate,
    products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    if is_makler():                                                  # noqa: F821
        return beitragssumme()                                       # noqa: F821
    return zillmer_cap_base()


def zillmer_rate(purpose):
    """The *Zillmersatz* of the costs of ``purpose`` on the base :func:`zillmer_base`.

    For a direkt contract 0: no one-off acquisition cost is zillmered (decision of 2026-11-26).
    For a makler contract the ``zillmer_bsum_makler`` of *param_tariff_type.csv*, 25 ‰ of the
    *Beitragssumme* (decision of 2026-11-26).  Otherwise, where :func:`zillmer_base_sum` is 1,
    the ``load_acq_ssum_zill`` of ``param_keyed.csv`` (35 ‰, decision of 2026-11-26); elsewhere
    :func:`alpha_rate`, the *Beitragssumme* rate.  The *Zillmersatz* is the ceiling's level, so
    it stands at the ceiling of the generation.

    Override reason: the Zillmersatz of a generation with the Versicherungssumme base is
    its own rate in products/kapitallebensversicherung/param_keyed.csv; a direkt contract is not
    zillmered, products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_single():                                                  # noqa: F821
        return 0.0
    if is_direkt():                                                  # noqa: F821
        return 0.0
    if is_makler():                                                  # noqa: F821
        return tier_cost_share() * param("zillmer_bsum_makler")      # noqa: F821
    if zillmer_base_sum():
        return tier_cost_share() * param_basis(purpose, "load_acq_ssum_zill")   # noqa: F821
    return alpha_rate(purpose)


def zillmer_amount(purpose):
    """The zillmered acquisition charge on the costs of ``purpose``,
    ``zillmer_on() x zillmer_rate(purpose) x zillmer_base()``.

    The core's ``zillmer_on() x alpha_rate(purpose) x beitragssumme()`` on the *Beitragssumme*,
    for every generation but 1942, 1967 and 1987, whose *Zillmersatz* is 35 ‰ of the
    *Versicherungssumme* (decision of 2026-11-26).  The premium's acquisition load stays
    :func:`alpha_rate` on the *Beitragssumme* in :func:`prem_net_level_pp` and
    :func:`check_equivalence_resid`, whatever the Zillmer base.

    Override reason: the Zillmer base is the *Versicherungssumme* for generations 1942, 1967
    and 1987, products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    return zillmer_on() * zillmer_rate(purpose) * zillmer_base()     # noqa: F821


def prem_freq_load():
    """phi: the *Ratenzahlungszuschlag* multiplier on the annual *Bruttobeitrag*.

    The table value where :func:`unterjaehrig_form` is ``unecht`` - 1.000 annual, 1.020
    half-yearly, 1.030 quarterly, 1.050 monthly **[std]** - and **exactly 1.000 where it is
    ``echt``**, because a genuine sub-annual *Versicherungsperiode* is not an instalment of an
    annual one and carries no loading.  Model points 4 and 5 are the same monthly contract
    under the two readings.

    Override reason: an ``echt`` sub-annual payment is a genuine *Versicherungsperiode* and
    carries no loading, products/kapitallebensversicherung/technical-notes.md:142
    """
    if unterjaehrig_form() == "echt":
        return 1.0
    return float(data.prem_freq_table_dict()["prem_freq_load"][      # noqa: F821
        prem_freq()])


def prem_freq_changes():
    """The agreed change of the premium payment frequency: the pair ``(m, frequency)``, from the model
    point's ``change_m`` and ``prem_freq_next``; ``()`` where no change is agreed.

    The hook of :func:`prem_freq_mth`. ``change_m`` is the policy month the new frequency is agreed for; the
    change takes effect at the first policy-year start at or after it, the policy month ``12 k + 1``. The
    premium of a policy year is one annual amount, charged in instalments from its first month
    (:func:`prem_annual_charge_pp`), so a cadence or a loading cannot change inside a year: no pro rata rule
    for the rest of the year is in the sources (products/kapitallebensversicherung/product-spec.md, footnote 64,
    **[std]**). ``change_m`` 0 is *never*, and a change whose month lies in the past is without effect
    (:func:`event_acts`). A single premium has no frequency to change. Raises ``ValueError`` where a change is
    agreed and ``prem_freq_next`` names no frequency of the table.

    Override reason: the contract agrees a change of its Zahlweise in its columns ``change_m`` and
    ``prem_freq_next``, effective from the next policy-year start, products/kapitallebensversicherung/product-spec.md,
    footnote 64
    """
    m = int(model_point()["change_m"])                               # noqa: F821
    if prem_form() == "single" or not event_acts(m):                 # noqa: F821
        return ()
    nxt = model_point()["prem_freq_next"]                            # noqa: F821
    if nxt not in data.prem_freq_table_dict()["instalments"]:        # noqa: F821
        raise ValueError(f"invalid prem_freq_next {nxt} for change_m {m}")
    return ((12 * ((m + 10) // 12) + 1, nxt),)


def prem_freq_load_mth(t):
    """phi in month t: the *Ratenzahlungszuschlag* of :func:`prem_freq_mth` in month t, from *prem_freq_table.csv*.

    The same reading as :func:`prem_freq_load` - the table value where :func:`unterjaehrig_form` is ``unecht``,
    exactly 1.000 where it is ``echt`` - but for the frequency in force in month t, so an agreed change of the
    frequency brings its own loading. The premium reads it at the first month of its policy year, ``t = 12 k``
    (:func:`prem_annual_charge_pp`). :func:`prem_freq_load` remains the loading of the model point's frequency.

    Override reason: the Ratenzahlungszuschlag follows the Zahlweise an agreed change gives the contract,
    products/kapitallebensversicherung/product-spec.md, footnote 64
    """
    if unterjaehrig_form() == "echt":                                # noqa: F821
        return 1.0
    return float(data.prem_freq_table_dict()["prem_freq_load"][      # noqa: F821
        prem_freq_mth(t)])                                           # noqa: F821


def alpha_rate(purpose):
    """alpha: the *Zillmersatz* of the costs of ``purpose``, a fraction of the *Beitragssumme*.

    25 ‰, sitting **at** the § 4 DeckRV ceiling for a contract of a generation from 2015, and
    40 ‰ for a contract of a generation before 2015, which is the value the product's
    ``param_keyed.csv`` gives those generations (decision of 2026-11-26); the ceiling is cited,
    the level is **[std]**, and no German carrier's actual acquisition cost is public.  It is
    charged in the premium whether or not the contract is zillmered; only
    :func:`zillmer_amount` carries ``zillmer_on``.

    For a net tariff (:func:`is_net_tariff`) 0, whatever the channel: it carries no acquisition
    cost at all (decision of 2026-11-26).  For a direkt contract 0: there is no one-off acquisition cost, the running cost is
    :func:`acq_run_prem_rate` (decision of 2026-11-26).  For a makler contract it is the total
    *Abschlusskosten* of ``acq_total_bsum_makler`` in
    *param_tariff_type.csv*, 40 ‰ of the *Beitragssumme* for every generation: 25 ‰ of it is
    zillmered (:func:`zillmer_rate`), the rest is the surcharge (:func:`surcharge_frac`).

    Override reason: the Zillmersatz is 40 ‰ for a generation before 2015 and 25 ‰ from 2015, a
    value per generation in products/kapitallebensversicherung/param_keyed.csv; the makler's
    total is 40 ‰ of the Beitragssumme, products/kapitallebensversicherung/product-spec.md, "Charges";
    the direkt contract carries no one-off acquisition cost, the same source
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_single():                                                  # noqa: F821
        return tier_cost_share() * param("acq_single_prem_rate")     # noqa: F821
    if is_direkt():                                                  # noqa: F821
        return 0.0
    if is_makler():                                                  # noqa: F821
        return tier_cost_share() * param("acq_total_bsum_makler")    # noqa: F821
    return tier_cost_share() * param_basis(purpose, "load_acq_bsum_once")   # noqa: F821


def surcharge_frac():
    """θ: the share of the *Beitragssumme* the surcharge of a makler contract recovers, the
    *Abschlusskosten* less the zillmered part, ``alpha_rate("prem") - zillmer_rate("prem")``
    = 15 ‰; 0 for every other sales channel.

    The surcharge is the premium-side recovery of the acquisition cost that is not zillmered:
    the whole of it, θ × BS, is collected in the first :func:`surcharge_years` policy years in
    equal instalments of :func:`surcharge_pp` (decision of 2026-11-26).

    Override reason: the makler's acquisition cost is zillmered at 25 ‰ and the rest is a
    surcharge on the premium, products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    if not is_makler() or is_net_tariff() or is_single():            # noqa: F821
        return 0.0
    return alpha_rate("prem") - zillmer_rate("prem")


def surcharge_years():
    """s: the number of policy years the surcharge is collected over, ``min(5, prem_term())``.

    The five years of ``acq_surcharge_years`` in *param_tariff_type.csv*, cut to the premium term
    where that is shorter, so a single premium carries its surcharge in its one year.

    Override reason: the surcharge runs over the first five policy years,
    products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    return min(int(param("acq_surcharge_years")), prem_term())       # noqa: F821


def ann_surcharge(purpose):
    """ä_s: the first-order annuity-due of the surcharge years on the bases of ``purpose``,
    ``sum over y < surcharge_years() of v^y p1(y)``.

    The premium equivalence weighs the surcharge with it, so that its present value at issue
    is exactly the share of the *Beitragssumme* it recovers, on the same bases as the level
    premium.

    Override reason: the surcharge is collected in the first five policy years only,
    products/kapitallebensversicherung/technical-notes.md, "The makler acquisition cost"
    """
    return sum(disc_factor(y, purpose) * pols_tariff(y, purpose)    # noqa: F821
               for y in range(surcharge_years()))                   # noqa: F821


def surcharge_pp():
    """Z: the constant annual surcharge per policy in each of the first :func:`surcharge_years`
    policy years, ``θ × BS / s`` with ``BS`` the :func:`beitragssumme`; 0 for every other sales
    channel.

    It is added to the annual *Zahlbeitrag* of those years in :func:`prem_pp`, after the
    *Ratenzahlungszuschlag* (it is no price loading), and it is part of the premium the
    renewal commission is charged on, like any premium instalment.  Its undiscounted total
    over the surcharge years is θ × BS; its present value is the equivalence's term in
    :func:`prem_equiv_gross_pp`.

    Override reason: the surcharge is a constant amount per year of the first five policy years,
    products/kapitallebensversicherung/technical-notes.md, "The makler acquisition cost"
    """
    s = surcharge_years()                                            # noqa: F821
    if s <= 0 or surcharge_frac() == 0.0:                            # noqa: F821
        return 0.0
    return surcharge_frac() * beitragssumme() / s                    # noqa: F821


def load_admin_prem_inst(purpose):
    """beta: the collection loading of the costs of ``purpose``, a fraction of the
    *Bruttobeitrag* over ``prem_term``.

    3,0 % **[std]**.  The *form* - a percentage of the gross premium over the premium-paying
    period - is what the corpus establishes; the level is not.
    """
    if is_single():                                                  # noqa: F821
        return 0.0
    return param_basis(purpose, "load_admin_prem_inst")              # noqa: F821


def acq_run_prem_rate():
    """The *laufende Abschlusskosten* of a direkt contract, a fraction of each premium over the
    *Beitragszahlungsdauer*: ``acq_run_prem_direkt`` of *param_tariff_type.csv*, 2,5 % (decision of
    2026-11-26); 0 for every other sales channel.

    It loads the first-order premium equivalence in the form of :func:`load_admin_prem_inst`, on
    the same annuity over the premium term, and it stands in for the one-off acquisition cost,
    which a direkt contract does not carry. It is not a cash-flow line: as with
    the collection loading, the premium carries it, and no expense is booked against it.

    Override reason: the direkt contract's acquisition cost is a running share of each premium,
    products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_single():                                                  # noqa: F821
        return 0.0
    if is_direkt():                                                  # noqa: F821
        return tier_cost_share() * param("acq_run_prem_direkt")      # noqa: F821
    return 0.0


def load_admin_sum_ann(purpose):
    """gamma: the administration loading of the costs of ``purpose``, a fraction of the
    *Versicherungssumme* p.a.

    1,5 ‰ over the whole *Versicherungsdauer* **[std]**.  Neither the form nor the level is
    established anywhere in the corpus, which is why the reserve carries no separate
    *Verwaltungskostenrückstellung* for the years after the *Beitragszahlungsdauer*: the
    pricing equation funds the running cost and the classical reserve convention assumes the
    ongoing loadings meet it.
    """
    return param_basis(purpose, "load_admin_sum_ann")                # noqa: F821


# --- the stepped Rechnungszins (Zinstreppe) --------------------------------

def int_step_id():
    """The *Zinstreppe* of the model point: ``none``, ``treppe_a`` or ``treppe_b``.

    From the model point's ``int_step_id`` column; raises ``ValueError`` for any other value.

    Override reason: KLV's *Zinstreppe* is its own two stairs by policy year on a short single
    premium, ``int_step_drop``, not the core's stair from *Rentenbeginn* of a row of
    ``int_step_table.csv``, products/kapitallebensversicherung/technical-notes.md:1799
    """
    v = model_point()["int_step_id"]                                 # noqa: F821
    if v not in ("none", "treppe_a", "treppe_b"):
        raise ValueError("invalid int_step_id")
    return v


def int_step_active():
    """Whether the *Zinstreppe* of the point applies: a stepped rate on an *Einmalbeitrag*
    (``prem_term_m() == 12``) over a term of at most ``int_step_max_term`` whole years.

    Every other point keeps the contract's *Rechnungszins* in every year, and its formulas are
    then the level-rate formulas term for term.
    """
    return (int_step_id() != "none"                                  # noqa: F821
            and prem_term_m() == 12                                  # noqa: F821
            and policy_term() <= param("int_step_max_term"))         # noqa: F821


def int_step_drop(k):
    """The reduction of the *Rechnungszins* in policy year k, a rate: ``int_step_drop`` where the
    *Zinstreppe* applies in that year, else 0.0.

    ``treppe_a`` applies in the first ``int_step_a_years`` policy years, ``treppe_b`` in every
    year of the term.  The reduction is the same for both steps; the two differ only in how
    long it runs.
    """
    if not int_step_active():                                        # noqa: F821
        return 0.0
    if int_step_id() == "treppe_a" and k >= param("int_step_a_years"):  # noqa: F821
        return 0.0
    return param("int_step_drop")                                    # noqa: F821


def int_rate_yr(k, purpose):
    """The *Rechnungszins* of ``purpose`` in policy year k: :func:`int_rate` less
    :func:`int_step_drop`.

    The rate the year's Fackler roll-forward, its surplus and its discount read.  Where no
    *Zinstreppe* applies the drop is 0.0 and the value is :func:`int_rate` exactly.
    """
    return int_rate(purpose) - int_step_drop(k)                      # noqa: F821


def disc_factor_fwd(k, s, purpose):
    """The discount factor from the start of policy year k to the start of year ``k + s`` on the
    interest of ``purpose``: ``prod over j = k .. k + s - 1 of 1 / (1 + int_rate_yr(j))``.

    Without a *Zinstreppe* it is ``(1 + int_rate(purpose)) ** -s``, the core's expression, bit for
    bit.  With one it multiplies the year's own factors, so that a reserve struck at the start of
    year k is discounted on the rates of the years it runs through.
    """
    if not int_step_active():                                        # noqa: F821
        return (1.0 + int_rate(purpose)) ** -s                       # noqa: F821
    v = 1.0
    for j in range(k, k + s):
        v /= 1.0 + int_rate_yr(j, purpose)                           # noqa: F821
    return v


def disc_factor(y, purpose):
    """v^y: the discount factor to the start of policy year y on the interest of ``purpose``,
    :func:`disc_factor_fwd` from issue.

    The core reads one rate for every year, ``(1 + int_rate(purpose)) ** -y``.  Every
    first-order annuity and benefit of the core (:func:`tariff_annuity`, :func:`tariff_death_pv`,
    :func:`tariff_maturity_pv`, :func:`tariff_term_annuity`) is built on this factor, so the
    *Zinstreppe* reaches the premium equivalence through it.

    Override reason: the first-order discount of a single premium with a stepped rate runs on
    the year's own rate, products/kapitallebensversicherung/technical-notes.md, "The stepped Rechnungszins"
    """
    return disc_factor_fwd(0, y, purpose)                            # noqa: F821


# --- pricing on the first-order basis --------------------------------------

def sum_death():
    """SD: the guaranteed *Todesfallleistung*, ``sum_assured() * death_ratio()``.

    The **tariff** death sum, which is what the pricing and the reserve are struck on.  What a
    death claim actually pays is :func:`benefit_death_pp`, which adds the surplus balances and
    substitutes the *Rückkaufswert* on the § 161 VVG suicide share; and a paid-up contract's
    guaranteed death sum is ``bfz_si_pp() * death_ratio()`` instead.
    """
    return sum_assured() * death_ratio()


def tariff_death_sum():
    """SD: the guaranteed *Todesfallleistung*, :func:`sum_death`, the death leg's sum.

    The core's :func:`tariff_death_pv` multiplies its sum over the policy years by it. Under termfix there is no
    death benefit, so the sum is 0 (product-spec.md footnote 74).

    Override reason: the death leg pays the guaranteed Todesfallleistung SD,
    products/kapitallebensversicherung/technical-notes.md:642
    """
    if termfix():                                                    # noqa: F821
        return 0.0
    return sum_death()


def tariff_death_load(y):
    """f: the *Risikozuschlag* :func:`rating_factor`, on the **claim rate in the death leg only**.

    The premium's death leg: it is struck on the rated factor for the whole term, so the premium stays as
    it is when the rating ends (``rating_end_m``); the reserve's death leg reads :func:`rating_factor_at`.

    Override reason: the Risikozuschlag loads the death leg only, never the survival leg,
    products/kapitallebensversicherung/technical-notes.md:662
    """
    return rating_factor()


def tariff_maturity_sum():
    """SE: the *Erlebensfallleistung*, :func:`sum_assured`, paid at the end of the term.

    The core's :func:`tariff_maturity_pv` multiplies the discounted survivorship to the end
    of the term by it.

    Override reason: the endowment pays the Erlebensfallleistung SE at maturity,
    products/kapitallebensversicherung/technical-notes.md:643
    """
    return sum_assured()


def tariff_maturity_pv(purpose):
    """The first-order present value at issue of the survival benefit, ``SE v^n p1(n)``, on the bases of ``purpose``,
    as the core's, except under termfix. There the sum is paid at the *Ablauf* to every policy in force, the dead
    included, so it carries no survivorship on the tariff's mortality: ``SE v^n`` (product-spec.md footnote 74).
    The premium annuity, :func:`tariff_annuity`, keeps the survivorship, since the death ends the premium.

    Override reason: under termfix the Ablauf is paid on the in-force, the dead included, products/kapitallebensversicherung/product-spec.md, footnote 74
    """
    if termfix():                                                    # noqa: F821
        return tariff_maturity_sum() * disc_factor(policy_term(), purpose)  # noqa: F821
    if teil_years():                                                 # noqa: F821
        # under a part-payment plan the survival benefit is paid in parts at the part years and the rest at the
        # Ablauf, each payment to the policies in force at its date (product-spec.md footnote 75)
        n = policy_term()                                            # noqa: F821
        pv = sum(teil_part_share() * disc_factor(y, purpose) * pols_tariff(y, purpose)  # noqa: F821
                 for y in teil_years())                              # noqa: F821
        pv = pv + (teil_remaining_share(n) * disc_factor(n, purpose)  # noqa: F821
                   * pols_tariff(n, purpose))                        # noqa: F821
        return tariff_maturity_sum() * pv                            # noqa: F821
    return (tariff_maturity_sum() * disc_factor(policy_term(), purpose)  # noqa: F821
            * pols_tariff(policy_term(), purpose))                   # noqa: F821


# --- Teilauszahlung (part payments of the sum insured, plan_a and plan_b) ---

def teil_plan():
    """The part-payment plan of the model point, ``"plan_a"`` or ``"plan_b"``, or ``"none"`` where it carries none.

    ``"none"`` unless the model point's ``tariff_id`` is ``teilauszahlung`` and its ``payout_plan_id`` is not ``none``.
    The two plans are the keys implemented (product-spec.md footnote 75); any other key under ``teilauszahlung``
    raises a ``ValueError``.
    """
    if model_point()["tariff_id"] != "teilauszahlung":               # noqa: F821
        return "none"
    plan = str(model_point()["payout_plan_id"])                      # noqa: F821
    if plan == "none":
        return "none"
    if plan not in ("plan_a", "plan_b"):
        raise ValueError("invalid payout_plan_id for tariff teilauszahlung")
    return plan


def teil_part_share():
    """The share of the sum insured paid in each part payment: one quarter under ``plan_a``, one tenth under
    ``plan_b``, the items ``teil_a_share`` and ``teil_b_share`` of *param_tariff_type.csv*. 0.25 where the model point carries no plan, as before.
    """
    if teil_plan() == "plan_b":                                      # noqa: F821
        return param("teil_b_share")                                 # noqa: F821
    return param("teil_a_share")                                     # noqa: F821


def teil_years():
    """The policy years whose end carries a part payment, as a tuple, empty where the model point carries none.

    Empty unless the model point's ``tariff_id`` is ``teilauszahlung`` and its ``payout_plan_id`` is not ``none``
    (:func:`teil_plan`). Under ``plan_a`` the two part years are the first whole policy year at or after the half and
    at or after the three quarters of the term, ``(Y1, Y2) = (ceil(n / 2), ceil(3 n / 4))``, the term ``n`` in whole
    years (:func:`policy_term`); a term too short for two of them before the *Ablauf* (``1 <= Y1 < Y2 < n``) raises
    a ``ValueError``. Under ``plan_b`` the part years are every fifth policy year below the term (the item ``teil_b_step``), ``5, 10, ...``
    ``< n``: a part due in the year that closes the term is the *Ablauf*'s own, so a term of five years or less has
    no part year and raises. A payment at time Y is the end of policy year Y - 1, the month ``is_anniv`` in which
    ``duration(t) = Y - 1``; the rest is paid at the *Ablauf*. A part payment is not yet made at the valuation date
    for a contract that has passed it: the model point states no paid part, so the rule takes the parts that fall in
    the frame as still to come.
    """
    plan = teil_plan()                                               # noqa: F821
    if plan == "none":
        return ()
    n = policy_term()                                                # noqa: F821
    if plan == "plan_a":
        y1 = (n + 1) // 2
        y2 = (3 * n + 3) // 4
        if not 1 <= y1 < y2 < n:
            raise ValueError("term too short for the part payments of plan_a")
        return (y1, y2)
    step = param("teil_b_step")                                      # noqa: F821
    years = tuple(range(step, int(n), step))
    if not years:
        raise ValueError("term too short for the part payments of plan_b")
    return years


def teil_part_due(y):
    """The share of the sum insured paid as a part payment at time y years after issue: :func:`teil_part_share`
    where ``y`` is one of the part years of :func:`teil_years`, else 0.
    """
    years = teil_years()                                             # noqa: F821
    if y not in years:
        return 0.0
    return teil_part_share()                                         # noqa: F821


def teil_part_at(t):
    """The share of the sum insured paid as a part payment at the end of month t: :func:`teil_part_due` of the year
    closing in it (:func:`is_anniv`), else 0.
    """
    if not is_anniv(t):                                              # noqa: F821
        return 0.0
    return teil_part_due(duration(t) + 1)                            # noqa: F821


def teil_remaining_share(T):
    """The share of the sum insured still due at time T years after issue, after the part payments made before T:
    1 less the part shares of the part years Y < T. Read by the *Ablauf* (T = n: the rest is 1/2 under plan_a, and
    0.6 under plan_b on a term of 25 years, four parts of a tenth), by an early maturity at its anniversary
    (:func:`maturity_total_pp`) and by the reserve; 1 where the model point carries no part payment.
    """
    years = teil_years()                                             # noqa: F821
    if not years:
        return 1.0
    return 1.0 - sum(teil_part_share() for y in years if y < T)      # noqa: F821


def prem_female_reduction():
    """The flat reduction of the *Bruttobeitrag* of a woman, from the item ``prem_female_reduction``:
    0.015 for generation 1967, 0 elsewhere.

    Read only where :func:`sex` is ``F``, see :func:`prem_reduction_factor`. The reduction is a
    price concession on the derived premium and does not touch the reserve, which rolls forward
    on the net premium (decision of 2026-11-26).

    Override reason: the women of generation 1967 pay 1,5 % less than the derived premium,
    products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("prem_female_reduction"))                     # noqa: F821


def prem_reduction_factor():
    """The factor on the derived *Bruttobeitrag*: ``1 - prem_female_reduction()`` for a woman,
    1 for a man.

    Override reason: the flat reduction applies to the premium of women only,
    products/kapitallebensversicherung/technical-notes.md
    """
    if sex() == "F":                                                 # noqa: F821
        return 1.0 - prem_female_reduction()
    return 1.0


def prem_round_step():
    """The rounding step of the derived annual *Bruttobeitrag* in euros: ``prem_round_early`` (0.10, ten
    cents) for the generations up to ``prem_round_to_gen`` (1999), that is those before 2000, and
    ``prem_round_late`` (0.01, one cent) for the later ones.

    Override reason: the generations before 2000 round the annual premium to full ten cents, the later ones
    to the cent, products/kapitallebensversicherung/product-spec.md footnote 101
    """
    if int(tariff_generation()) <= int(param("prem_round_to_gen")):  # noqa: F821
        return float(param("prem_round_early"))                      # noqa: F821
    return float(param("prem_round_late"))                           # noqa: F821


def prem_round_pp(x):
    """``x`` rounded to the nearest multiple of :func:`prem_round_step` (halves upwards), in euros.

    Override reason: the annual *Bruttobeitrag* is rounded to the step of its generation,
    products/kapitallebensversicherung/technical-notes.md, "The rounding of the premium"
    """
    step = prem_round_step()                                         # noqa: F821
    return round(int(x / step + 0.5) * step, 2)


def sum_rebate_from():
    """The *Versicherungssumme* from which the *Summenrabatt* applies, the item ``sum_rebate_from``:
    100 000 EUR, inclusive (product-spec.md footnote 103).

    Override reason: the sum-insured rebate on the administration loadings starts at 100 000 EUR,
    products/kapitallebensversicherung/product-spec.md footnote 103
    """
    return float(param("sum_rebate_from"))                           # noqa: F821


def sum_rebate_admin_share():
    """The rebate on the administration loadings of the premium, the item ``sum_rebate_admin_share``:
    5 percent (product-spec.md footnote 103).
    """
    return float(param("sum_rebate_admin_share"))                    # noqa: F821


def sum_rebate_rate():
    """The *Summenrabatt* on the administration loadings: :func:`sum_rebate_admin_share` where
    ``sum_assured()`` is at or above :func:`sum_rebate_from`, else 0 (product-spec.md footnote 103).

    The rebate is read at issue on the contract's sum insured, as the equivalence is struck once.

    Override reason: the sum-insured rebate applies to the administration part of the premium only,
    products/kapitallebensversicherung/product-spec.md footnote 103
    """
    if sum_assured() >= sum_rebate_from():                           # noqa: F821
        return sum_rebate_admin_share()
    return 0.0


def load_admin_prem_eff(purpose):
    """The premium-based collection loading :func:`load_admin_prem_inst` after the *Summenrabatt*:
    ``beta`` times ``1 - sum_rebate_rate()``. Read by the first-order equivalence in place of the
    loading itself (footnote 103)."""
    return load_admin_prem_inst(purpose) * (1.0 - sum_rebate_rate())  # noqa: F821


def load_admin_sum_eff(purpose):
    """The sum-based administration loading :func:`load_admin_sum_ann` after the *Summenrabatt*:
    ``gamma`` times ``1 - sum_rebate_rate()``. Read by the first-order equivalence in place of the
    loading itself (footnote 103)."""
    return load_admin_sum_ann(purpose) * (1.0 - sum_rebate_rate())   # noqa: F821


def prem_equiv_gross_pp():
    """B before the reduction: the annual *Bruttobeitrag* per policy that the first-order
    equivalence principle strikes, before :func:`prem_reduction_factor`.

    The two administration loadings of the premium, :func:`load_admin_prem_eff` and
    :func:`load_admin_sum_eff`, are the loadings after the *Summenrabatt* of footnote 103, so the
    administration part of the premium is 5 percent lower on a sum insured from 100 000 EUR on.

    Struck by the first-order equivalence principle, which is linear in ``B`` because the
    *Beitragssumme* is ``B * m``::

        B (1 - beta - delta) a_m + Z a_s - alpha B m = tariff_benefit_pv + gamma SE a_n

    with the makler's surcharge ``Z = theta B m / s`` (:func:`surcharge_pp`, zero for every other
    channel) and the direkt contract's running cost :func:`acq_run_prem_rate` as a further
    loading of the premium, so ``B = (tariff_benefit_pv + gamma SE a_n) / ((1 - beta - delta) a_m + theta m a_s / s - alpha m)``
    with ``delta`` the running cost (zero where it does not apply).
    :func:`check_equivalence` asserts that the identity closes on this value.

    Override reason: the equivalence is struck on the premium before the flat reduction of
    women of generation 1967, products/kapitallebensversicherung/param_keyed.csv; the makler's
    surcharge enters the premium's present value, products/kapitallebensversicherung/product-spec.md;
    the direkt contract's running cost loads the premium, the same source
    """
    return ((tariff_benefit_pv("prem")                               # noqa: F821
             + load_admin_sum_eff("prem") * sum_assured() * tariff_term_annuity("prem"))  # noqa: F821
            / ((1.0 - load_admin_prem_eff("prem") - acq_run_prem_rate())  # noqa: F821
               * tariff_annuity("prem")                                  # noqa: F821
               + surcharge_frac() * prem_term() * ann_surcharge("prem")  # noqa: F821
               / surcharge_years()                                       # noqa: F821
               - alpha_rate("prem") * prem_term()))                      # noqa: F821


def prem_stated_pp():
    """The premium the model point states, per policy, in euros; 0 where it states none.

    Two columns of the model point can state it. ``prem_gross_level_pp`` is the agreed level
    *Bruttobeitrag* and goes first. Where that is 0 and ``prem_current_pp`` is above zero, the
    premium of a year as currently paid is taken as the *Bruttobeitrag* as it stands, in place of
    the premium the equivalence derives (decision of 2026-11-27). Otherwise 0, and the premium is
    derived. A negative ``prem_current_pp`` is read as not stated.

    Override reason: the premium the point states is taken in place of the equivalence, and where
    the point states it in ``prem_current_pp`` as the premium of the year as currently paid,
    products/kapitallebensversicherung/technical-notes.md "The stated premium"
    """
    stated = float(model_point()["prem_gross_level_pp"])            # noqa: F821
    if stated > 0.0:
        return stated
    current = float(model_point()["prem_current_pp"])               # noqa: F821
    if current > 0.0:
        return current
    return 0.0


def prem_gross_level_pp():
    """B: the annual *Bruttobeitrag* per policy before the *Ratenzahlungszuschlag*.

    A premium the point states (:func:`prem_stated_pp`, the column ``prem_gross_level_pp`` or,
    where that is 0, ``prem_current_pp``) is the *Bruttobeitrag* as it stands: the cell returns it,
    the flat reduction does not apply to it again, and the equivalence has nothing to assert there.
    Otherwise the derived premium :func:`prem_equiv_gross_pp` times :func:`prem_reduction_factor`,
    which is 1 except for a woman of generation 1967, who pays 1,5 % less (decision of 2026-11-26),
    rounded by :func:`prem_round_pp` to ten cents for the generations before 2000 and to the cent after
    (product-spec.md footnote 101).

    No shipped point states the *Bruttobeitrag*: no German endowment premium rate table is
    public for any carrier, so a shipped rate would be an invention.  Both columns are 0 on every
    one of them, and the premium is derived, reported, and it rises with :func:`rating_factor`.
    It is identical for two points differing only in :func:`sex` on a generation from 2013 on;
    on the generations before 2013 the sex enters the tariff rate and so the premium, and on
    generation 1967 the reduction enters too.

    Override reason: the premium follows from the benefit by the equivalence where the model
    point states none, and a woman of generation 1967 pays the flat reduction on it,
    products/kapitallebensversicherung/technical-notes.md:186
    """
    stated = prem_stated_pp()                                       # noqa: F821
    if stated > 0.0:
        return stated
    return prem_round_pp(prem_equiv_gross_pp() * prem_reduction_factor())  # noqa: F821


def prem_zill_pp():
    """P^Z: the Zillmer premium, ``prem_net_level_pp() + zillmer_amount() / tariff_annuity()``.

    The net premium plus the level annual charge that amortises the zillmered acquisition cost
    over the *Beitragszahlungsdauer*.  It is the premium the Zillmer reserve rolls forward on,
    which is why :func:`check_res_roll_fwd` reads it and not :func:`prem_pp`: one is a
    first-order reserving quantity and the other is a cash flow.
    """
    return prem_net_level_pp("res") + zillmer_amount("res") / tariff_annuity("res")


# --- the top-up that buys out premium (Zuzahlung, topup_effect prem_buyout) --

def topup_effect():
    """What the top-up of the model point raises or changes, from the column ``topup_effect``, a value
    of the list of the schema (``term`` on every shipped point). Three values are built: ``prem_buyout``, where the
    top-up buys out future premium from its policy year on (:func:`buyout_prem_cut_pp`), the sum insured and the
    term stay; ``benefit``, where the top-up buys an additional sum insured at its anniversary
    (:func:`topup_benefit_sum_pp`), the premium and the term stay (product-spec.md footnote 121); and ``term``,
    where the top-up raises the *Deckungskapital* and shortens the policy term and the premium term by whole years
    (:func:`topup_term_cut_m`), the sum insured and the premium stay (product-spec.md footnote 122). The other values
    are the core's list and no formula of this product reads them yet, so their top-up is not paid here (decision
    of 2026-11-27, product-spec.md footnote 60).
    """
    v = model_point()["topup_effect"]                                # noqa: F821
    if v not in ("term", "benefit", "fund", "new_slice", "prem_buyout",
                 "guarantee_new_basis", "guarantee_unchanged"):
        raise ValueError("invalid topup_effect")
    return v


def topup_amount():
    """The *Zuzahlung* per policy, in euros, from the model point's column ``topup_amount``, paid in the
    month the agreed top-up falls (:func:`topup_m`); 0 on every shipped point.

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return float(model_point()["topup_amount"])                      # noqa: F821


def topup_term_year():
    """The 0-based policy year k_T at whose start a ``term`` top-up is paid; -1 where none.

    Set where :func:`topup_effect` is ``term``, :func:`topup_m` is above 0, the amount is above zero and the top-up
    is set and not past (:func:`event_acts`). The payment falls at the start of a policy year, so ``topup_m - 1``
    must be a multiple of 12 (``ValueError`` otherwise, **[std]**, as for the other top-ups). The year must lie
    inside the policy term and before the end of the premium term, as the shortening needs a term and a premium
    left to shorten (``ValueError`` otherwise). It reads the issued terms, :func:`policy_term_m_issued` and
    :func:`prem_term_m_issued`, never :func:`policy_term_m`, which calls this cell through :func:`topup_term_cut_m`.
    """
    if topup_effect() != "term" or topup_m() <= 0 or topup_amount() <= 0.0:  # noqa: F821
        return -1
    if not event_acts(topup_m()):                                    # noqa: F821
        return -1
    m = topup_m()                                                    # noqa: F821
    if (m - 1) % 12 != 0:
        raise ValueError("term top-up needs the top-up on an anniversary: topup_m - 1 divisible by 12")
    kt = (m - 1) // 12
    if kt >= policy_term_m_issued() // 12:                           # noqa: F821
        raise ValueError("term top-up after the policy term: no term left to shorten")
    if kt >= prem_term_m_issued() // 12:                             # noqa: F821
        raise ValueError("term top-up after the premium term: no premium left to shorten")
    return kt


def topup_term_check():
    """The contract a ``term`` top-up shortens must be premium-paying: no *Beitragsfreistellung* election, no
    reinstatement, no paid-up state at the valuation and no premium pause (``ValueError``; these combinations
    are not built, as for :func:`topup_buyout_year`). Read where the top-up is paid (:func:`topup_pp`), not in
    the term itself, since the election reads the term.

    Returns ``True`` where the contract passes the check, so that the cell has a value for :func:`topup_pp`."""
    if (bfz_year() > 0 or reinstate_m() > 0                          # noqa: F821
            or paid_up_at_valuation() or pause_m_left() > 0):        # noqa: F821
        raise ValueError("term top-up is not built beside a Beitragsfreistellung, a reinstatement, "
                         "a paid-up state or a premium pause")
    return True


def topup_term_cut_m():
    """The months by which a ``term`` top-up shortens the policy term and the premium term, in months; 0 where
    there is no such top-up.

    Whole years: ``N`` is the number of full annual premiums the amount holds, ``topup_amount() //
    prem_stated_pp()`` (rounded down), capped so that the term and the premium term do not end before one year
    after the month of the top-up, ``N <= n - (k_T + 1)`` for each of the two terms of whole years ``n``. The
    annual premium is the one the point states (:func:`prem_stated_pp`), because a derived premium is struck on
    the premium term and would move with the cut; a point that states none and has a top-up raises ``ValueError``.
    It is subtracted in :func:`policy_term_m` and :func:`prem_term_m`, so the frame, :func:`proj_len`, runs to the
    shortened *Ablauf* (product-spec.md footnote 122).
    """
    kt = topup_term_year()                                           # noqa: F821
    if kt < 0:
        return 0
    p = prem_stated_pp()                                             # noqa: F821
    if p <= 0.0:
        raise ValueError("term top-up needs a stated premium: the full annual premiums are counted on it")
    full = int(topup_amount() // p)                                  # noqa: F821
    years_pol = policy_term_m_issued() // 12                         # noqa: F821
    years_prem = prem_term_m_issued() // 12                          # noqa: F821
    n = min(full, years_pol - (kt + 1), years_prem - (kt + 1))
    return 12 * max(0, n)


def topup_buyout_year():
    """The 0-based policy year from which a ``prem_buyout`` top-up reduces the premium; -1 where none.

    Set where :func:`topup_effect` is ``prem_buyout``, the amount is above zero and the top-up is
    set and not past (:func:`event_acts`). The top-up falls at the start of a policy year, so
    ``topup_m - 1`` must be a multiple of 12 (``ValueError`` otherwise, **[std]**, as for the manual
    correction). The year must lie before the end of the *Beitragszahlungsdauer*, since otherwise there
    is no premium left to buy out (``ValueError``), and the contract must stay premium-paying: no
    *Beitragsfreistellung* election, no reinstatement and no premium pause (``ValueError``; these
    combinations are not built).
    """
    if topup_effect() != "prem_buyout" or topup_amount() <= 0.0:    # noqa: F821
        return -1
    if not event_acts(topup_m()):                                    # noqa: F821
        return -1
    m = topup_m()                                                    # noqa: F821
    if (m - 1) % 12 != 0:
        raise ValueError("prem_buyout needs the top-up on an anniversary: topup_m - 1 divisible by 12")
    kb = (m - 1) // 12
    if kb >= prem_term():                                            # noqa: F821
        raise ValueError("prem_buyout after the premium term: no premium left to buy out")
    if (bfz_year() > 0 or reinstate_m() > 0                          # noqa: F821
            or paid_up_at_valuation() or pause_m_left() > 0):        # noqa: F821
        raise ValueError("prem_buyout is built for a premium-paying contract without election, "
                         "reinstatement or premium pause")
    return kb


def topup_benefit_year():
    """The 0-based policy year k_T at whose start a ``benefit`` top-up buys its additional sum insured; -1 where none.

    Set where :func:`topup_effect` is ``benefit``, the amount is above zero and the top-up is set and not past
    (:func:`event_acts`). The payment falls at the start of a policy year, so ``topup_m - 1`` must be a multiple of
    12 (``ValueError`` otherwise, **[std]**, as for :func:`topup_buyout_year`). The year must lie inside the policy
    term (``ValueError`` otherwise), and the contract must not carry a *Beitragsfreistellung* election or a
    reinstatement (``ValueError``; these combinations are not built). A top-up before the valuation date is not
    an error and is no top-up.
    """
    if topup_effect() != "benefit" or topup_amount() <= 0.0:         # noqa: F821
        return -1
    if not event_acts(topup_m()):                                    # noqa: F821
        return -1
    m = topup_m()                                                    # noqa: F821
    if (m - 1) % 12 != 0:
        raise ValueError("benefit top-up needs the top-up on an anniversary: topup_m - 1 divisible by 12")
    kt = (m - 1) // 12
    if kt >= policy_term():                                          # noqa: F821
        raise ValueError("benefit top-up after the policy term: no term left to buy a sum over")
    if bfz_year() > 0 or reinstate_m() > 0:                          # noqa: F821
        raise ValueError("benefit top-up is not built beside a Beitragsfreistellung or a reinstatement")
    return kt


def topup_cost_rate():
    """The acquisition cost of a ``benefit`` top-up as a share of its amount: the one-off cost of an *Einmalbeitrag*,
    ``tier_cost_share()`` times ``acq_single_prem_rate`` (3 %), as :func:`alpha_rate` loads a single premium; 0 for a
    net tariff (:func:`is_net_tariff`). It is booked in :func:`expenses_pp` in the top-up's month."""
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    return tier_cost_share() * param("acq_single_prem_rate")         # noqa: F821


def topup_benefit_sum_pp():
    """The additional sum insured per policy that a ``benefit`` top-up buys at its anniversary k_T, in euros.

    By the equivalence principle on the first-order basis ``prem`` at the age reached, over the remaining term, with
    the cost of the single premium and the sum-based administration loading of the contract:

        topup_amount (1 - cost) = S (unit_pv(k_T) + gamma term_ann(k_T))

    where ``cost`` is :func:`topup_cost_rate`, ``unit_pv`` :func:`dyn_sum_unit_pv`, ``gamma`` :func:`load_admin_sum_eff`
    and ``term_ann`` :func:`dyn_term_ann_fut`, the same terms as an increase of the sum under the dynamic
    (product-spec.md footnote 121). No premium of the contract changes. Zero where there is no top-up.
    """
    kt = topup_benefit_year()                                        # noqa: F821
    if kt < 0:
        return 0.0
    den = dyn_sum_unit_pv(kt, "prem") + load_admin_sum_eff("prem") * dyn_term_ann_fut(kt, "prem")  # noqa: F821
    if den <= 0.0:
        raise ValueError("benefit top-up buys a sum over a remaining term with no value")
    return topup_amount() * (1.0 - topup_cost_rate()) / den          # noqa: F821


def topup_sum_pp(k):
    """The additional sum insured of a ``benefit`` top-up in force in policy year k, per policy: the sum
    :func:`topup_benefit_sum_pp` from its anniversary k_T on, zero before and where there is no such top-up.
    Read by :func:`sum_insured_pp`, the death, maturity and surrender cells, and the risk surplus."""
    kt = topup_benefit_year()                                        # noqa: F821
    if kt < 0 or k < kt:
        return 0.0
    return topup_benefit_sum_pp()


def topup_res_pp(k, purpose):
    """The reserve the ``benefit`` top-up adds per policy at the start of policy year k, on the bases of ``purpose``
    (``res`` and ``surr``; 0.0 for the premium basis): the prospective reserve of the additional sum,
    ``topup_sum_pp(k) dyn_sum_unit_pv(k)``. It jumps at k_T by the sum's own present value, the cash less the costs
    and the administration loading; the difference is the margin of the top-up. Added to :func:`res_net_pp`."""
    if purpose not in ("res", "surr"):
        return 0.0
    s = topup_sum_pp(k)                                              # noqa: F821
    if s <= 0.0:
        return 0.0
    return s * dyn_sum_unit_pv(k, purpose)                           # noqa: F821


def topup_term_res_pp(k, purpose):
    """The reserve a ``term`` top-up adds per policy in policy year k, on the bases of ``purpose`` (``res`` and
    ``surr``; 0.0 for the premium basis): the amount paid at the start of k_T, carried forward on the recursion of
    the reserve, ``topup_amount() * prod (1 + i_j) / (1 - q_j)`` over the years j from k_T to k - 1. A fund of the
    contract that earns the *Rechnungszins* and is not paid on death, since the sum insured stays; so the closing of
    year k_T - 1 (:func:`topup_close_pp`) and the prospective reserve of k_T agree, and the reserve rolls forward
    with the decrements. Added to :func:`res_net_pp`; zero before k_T and where there is no such top-up."""
    kt = topup_term_year()                                           # noqa: F821
    if kt < 0 or k < kt or purpose not in ("res", "surr"):
        return 0.0
    f = topup_amount()                                               # noqa: F821
    for j in range(kt, k):
        q = tariff_q_year(j, purpose)                                # noqa: F821
        if q >= 1.0:
            break
        f *= (1.0 + int_rate_yr(j, purpose)) / (1.0 - q)             # noqa: F821
    return f


def topup_close_pp(k):
    """The reserve of a ``benefit`` or ``term`` top-up added to the closing reserve of policy year k, per policy: the
    top-up's reserve at its anniversary, ``topup_res_pp(k_T, "res")`` for ``benefit`` and the amount itself for
    ``term`` (:func:`topup_term_res_pp` at k_T), in the year before it, ``k = k_T - 1``; zero otherwise.
    The reserve of the top-up paid at the start of k_T is the close of year k_T - 1, as :func:`buyout_close_pp` does
    for ``prem_buyout``, so :func:`check_res_roll_fwd` closes at the junction."""
    kt = topup_benefit_year()                                        # noqa: F821
    if kt >= 0 and k == kt - 1:
        return topup_res_pp(kt, "res")                               # noqa: F821
    kt = topup_term_year()                                           # noqa: F821
    if kt >= 0 and k == kt - 1:
        return topup_term_res_pp(kt, "res")                          # noqa: F821
    return 0.0


def topup_res_month_pp(t):
    """The reserve the top-up raises in month t, per policy, the amount :func:`res_survival_pp` of the month before
    subtracts as a flow (a addition to the reserve at the end of the month before the top-up): for
    ``prem_buyout`` and ``term`` the top-up itself (:func:`topup_pp`), for ``benefit`` the reserve of the additional
    sum, :func:`topup_res_pp`, in its month; zero otherwise. :func:`res_prem_pp` does not subtract it."""
    kt = topup_benefit_year()                                        # noqa: F821
    if kt < 0:
        return topup_pp(t)                                           # noqa: F821
    if not event_falls(topup_m(), t):                                # noqa: F821
        return 0.0
    return topup_res_pp(kt, "res")                                   # noqa: F821


def topup_pp(t):
    """The *Zuzahlung* per policy paid in month t by a ``prem_buyout``, a ``benefit`` or a ``term`` top-up, or zero.

    The payment is the event's own: :func:`topup_amount` in the month :func:`event_falls` names
    (``topup_m``), zero in every other month and for every other ``topup_effect``. It is collected
    with the premium (:func:`premiums`) and counts in the *aufgelaufene Beitragssumme*
    (:func:`prem_settled_pp`). It is not an instalment, so it is not in :func:`prem_inst_pp`, which the
    deposit reads, and it bears no renewal commission (:func:`comm_renew` reads the charged instalment).
    A ``term`` top-up is checked by :func:`topup_term_check` where it is paid.
    """
    kt_term = topup_term_year()                                      # noqa: F821
    if (topup_buyout_year() < 0 and topup_benefit_year() < 0 and kt_term < 0) or not event_falls(topup_m(), t):   # noqa: F821
        return 0.0
    if kt_term >= 0:
        topup_term_check()                                           # noqa: F821
    return topup_amount()                                            # noqa: F821


def buyout_prem_cut_pp():
    """The gross *Bruttobeitrag* per policy that a ``prem_buyout`` top-up removes from every premium
    from its policy year on, before the *Ratenzahlungszuschlag*; zero where there is no top-up.

    ``topup_amount() / ann_due_prem_pause(k_B, "prem")``: the top-up is the present value, on the
    first-order premium basis, of the premium it removes. The reduction is struck on the gross premium
    at its face value, without a loading, and the acquisition cost and the *Beitragssumme* of the
    equivalence stay those of the contract as issued. ``ValueError`` where the top-up would remove more
    than the whole premium (**[std]**).
    """
    kb = topup_buyout_year()                                         # noqa: F821
    if kb < 0:
        return 0.0
    cut = topup_amount() / ann_due_prem_pause(kb, "prem")            # noqa: F821
    if cut > prem_gross_level_pp():                                  # noqa: F821
        raise ValueError("prem_buyout buys out more premium than the contract pays")
    return cut


def buyout_res_cut_pp(purpose):
    """The reserve premium per policy that a ``prem_buyout`` top-up removes from the reserve premium
    of ``purpose`` from its policy year on: ``topup_amount() / ann_due_prem_pause(k_B, purpose)``, so
    the top-up adds exactly ``topup_amount()`` to the reserve at the start of its policy year on that
    purpose; zero where there is no top-up."""
    kb = topup_buyout_year()                                         # noqa: F821
    if kb < 0:
        return 0.0
    return topup_amount() / ann_due_prem_pause(kb, purpose)          # noqa: F821


def buyout_res_pp(k, purpose):
    """The reserve a ``prem_buyout`` top-up adds per policy at the start of policy year k, on the bases
    of ``purpose``: ``buyout_res_cut_pp(purpose) * ann_due_prem_pause(k, purpose)`` from the top-up's
    year k_B on, which is the prospective reserve of the reduced premium less the original one. It is
    added to :func:`res_net_pp`, so the Zillmer and the § 169 constructions carry it too. Zero before
    k_B and where there is no top-up."""
    kb = topup_buyout_year()                                         # noqa: F821
    if kb < 0 or k < kb or purpose not in ("res", "surr"):
        return 0.0                                                   # the premium basis is pricing, not reserve
    return buyout_res_cut_pp(purpose) * ann_due_prem_pause(k, purpose)  # noqa: F821


def buyout_credit_cut_pp(k):
    """The reduction of the reserve premium credited in policy year k by a ``prem_buyout`` top-up, per
    policy: :func:`buyout_res_cut_pp` on the purpose ``res`` from k_B on, zero before; read by
    :func:`prem_credit_pp`, so that :func:`check_res_roll_fwd` closes with the reduced premium."""
    kb = topup_buyout_year()                                         # noqa: F821
    if kb < 0 or k < kb:
        return 0.0
    return buyout_res_cut_pp("res")                                  # noqa: F821


def buyout_close_pp(k):
    """The top-up a ``prem_buyout`` top-up adds to the closing reserve of policy year k, per policy: the
    top-up itself in the year before its own, ``k = k_B - 1``, and zero otherwise.

    The top-up is paid at the start of policy year k_B, which is the close of year k_B - 1, so the
    closing *Deckungskapital* of that year (:func:`res_pp_at`, ``AFT_INT``) includes it, and so does the
    opening reserve of k_B (:func:`res_pp`), with no jump in between. :func:`check_res_roll_fwd` reads
    the closing reserve; the surplus base reads it too, so the top-up earns the declared surplus from
    the allocation date on (**[std]**).
    """
    kb = topup_buyout_year()                                         # noqa: F821
    if kb < 0 or k != kb - 1:
        return 0.0
    return topup_amount()                                            # noqa: F821


# --- the reinstatement (Wiederinkraftsetzung) -------------------------------

def reinstate_m():
    """The policy month of the reinstatement, counted from 1, from the model point's column
    ``reinstate_m``; 0 for never. The read cell of the column, as :func:`pup_m` is of its own
    (decision of 2026-11-26, product-spec.md footnote 46).

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return int(model_point()["reinstate_m"])                         # noqa: F821


def reinstate_year():
    """The 0-based policy year from which a *beitragsfreier* contract is premium-paying again, by
    its reinstatement (*Wiederinkraftsetzung*); -1 where there is none.

    The model point's ``reinstate_m`` is a policy month counted from 1, as ``pup_m`` is: the
    reinstatement falls in month ``reinstate_m - 1`` from issue, and the annual layer takes it at
    the first anniversary at or after that month, ``ceil((reinstate_m - 1) / 12)``, so the contract
    pays again from an anniversary and never before the month (**[std]**, decision of 2026-11-26,
    product-spec.md footnote 46). 0 is never.

    It is a reinstatement only where it does something: the year must lie in the frame
    (:func:`duration_init` or later) and before the end of the *Beitragszahlungsdauer*, it must be
    after the election year :func:`bfz_year` of a *Beitragsfreistellung*, and the contract must be
    *beitragsfrei* in that year by its raw state (:func:`prem_status_raw`). Without an election the
    contract must hold the paid-up sum it was made *beitragsfrei* with, :func:`paid_up_at_valuation`:
    the reinstated premium is struck on the reserve of that sum (:func:`reinst_prem_net_pp`), and a
    contract paid-up by its state without a paid-up sum carries no such reserve, so a reinstatement
    month there is no reinstatement. A contract that pays in
    the frame, such as a point with a reinstatement month and no election (point 21), is therefore
    unaffected. The test reads the state, the election year and the paid-up sum the model point
    states, never a reserve or a computed paid-up sum, so the reserves of the reinstated contract do
    not depend on it.
    """
    m = reinstate_m()                                                # noqa: F821
    if m <= 0:
        return -1
    kr = (m - 1 + 11) // 12
    if kr < duration_init() or kr >= prem_term():                    # noqa: F821
        return -1
    if bfz_year() > 0 and kr <= bfz_year():                          # noqa: F821
        return -1
    if bfz_year() <= 0 and not paid_up_at_valuation():               # noqa: F821
        return -1
    if prem_status_raw(12 * kr) != "paid_up":                        # noqa: F821
        return -1
    return kr


def reinstated(k):
    """Whether the contract is premium-paying again at the start of policy year k, after a
    reinstatement: ``reinstate_year() >= 0`` and ``k >= reinstate_year()``."""
    kr = reinstate_year()
    return kr >= 0 and k >= kr


def reinst_prem_net_pp(purpose):
    """P_R(p): the net premium of the reinstated contract per policy and year, on the bases of
    ``purpose``; zero where there is no reinstatement.

    ``(pv_benefit_fut(kr, p) - R0(p)) / ann_due_prem_fut(kr, p)`` at the reinstatement year ``kr``,
    with ``R0(p) = bfz_si_pp() x pu_single_prem(kr, p)``, the paid-up reserve the contract holds
    at that anniversary. The premium is struck so that the reserve of the reinstated contract
    starts at exactly the reserve it held, on every purpose: continuity holds by construction.
    It carries no acquisition cost, since none is charged on a reinstatement (**[std]**).
    """
    kr = reinstate_year()
    if kr < 0:
        return 0.0
    r0 = bfz_si_pp() * pu_single_prem(kr, purpose)                   # noqa: F821
    return ((pv_benefit_fut(kr, purpose) - r0)                       # noqa: F821
            / ann_due_prem_fut(kr, purpose))                         # noqa: F821


def prem_credit_pp(k):
    """The reserve premium credited in policy year k, per policy: the reinstated net premium
    :func:`reinst_prem_net_pp` ``("res")`` in a reinstated year, the Zillmer premium
    :func:`prem_zill_pp` otherwise, plus the net premiums of the additional sums of a premium dynamic
    (:func:`dyn_credit_pp`)."""
    if reinstated(k):                                                # noqa: F821
        return reinst_prem_net_pp("res")                             # noqa: F821
    return ((prem_zill_pp() - buyout_credit_cut_pp(k)                # noqa: F821
             - prem_adj_credit_cut_pp(k))                            # noqa: F821
            * (1.0 - pause_lost_frac(k))                             # noqa: F821
            + dyn_credit_pp(k)
            + nv_credit_pp(k))                                       # noqa: F821


def reinst_prem_gross_pp():
    """The annual *Bruttobeitrag* of a reinstated contract per policy, before the
    *Ratenzahlungszuschlag* and the state gate: the reinstated net premium on the premium basis,
    loaded by the loading factor of the original premium, ``prem_gross_level_pp() /
    prem_net_level_pp("prem")`` (1 where that net premium is not positive). Floored at zero, so
    no reinstatement pays a negative premium (**[std]**, decision of 2026-11-26).
    """
    net0 = prem_net_level_pp("prem")                                 # noqa: F821
    factor = prem_gross_level_pp() / net0 if net0 > 0.0 else 1.0    # noqa: F821
    return max(0.0, reinst_prem_net_pp("prem") * factor)             # noqa: F821


def prem_level_pp(k):
    """The annual *Bruttobeitrag* per policy in policy year k: :func:`reinst_prem_gross_pp` in a
    reinstated year, :func:`prem_gross_level_pp` less the premium a *prem_buyout* top-up buys out
    (:func:`buyout_prem_cut_pp`) from its year on, otherwise, and in the last case times the
    :func:`prem_pattern_factor` of the year (1 on ``level``, footnote 86). The premium every cash-flow
    cell reads in place of ``prem_gross_level_pp()``. Where the premium dynamic acts
    (:func:`dyn_active`) the level premium of the year is the premium of issue times
    :func:`dyn_prem_factor` (form ``premium``) plus the premiums the increases of the sum add
    (:func:`dyn_prem_extra_pp`, form ``benefit``); 1 and 0 everywhere else."""
    if reinstated(k):                                                # noqa: F821
        return reinst_prem_gross_pp()                                # noqa: F821
    if topup_buyout_year() >= 0 and k >= topup_buyout_year():        # noqa: F821
        return prem_gross_level_pp() - buyout_prem_cut_pp()          # noqa: F821
    return (prem_gross_level_pp() * prem_pattern_factor(k) * dyn_prem_factor(k)   # noqa: F821
            + dyn_prem_extra_pp(k)
            + nv_prem_extra_pp(k))                                   # noqa: F821


# --- the dynamic of the premium and of the sum (dyn_rate, dyn_form premium or benefit) ----

def dyn_form():
    """Where the indexation is set, from the model point's column ``dyn_form``, a value of the list of
    the schema: ``premium`` (the neutral value), which raises the premium and buys the sums, or ``benefit``,
    which raises the sum insured and buys the premium (product-spec.md footnote 119); the schema refuses a
    value outside its list. The read cell of the column, since the core has none.
    """
    return str(model_point()["dyn_form"])                            # noqa: F821


def dyn_step_form():
    """The rhythm of the indexation steps, from the model point's column ``dyn_step_form``: ``annual`` (the neutral
    value), a rise at every anniversary, or ``triennial``, a rise only at every third anniversary, with the rate
    ``(1 + dyn_rate)^3 - 1`` (:func:`dyn_rate_year`). The schema refuses a value outside its list. The read cell of
    the column, since the core has none.
    """
    return str(model_point()["dyn_step_form"])                       # noqa: F821


def dyn_active():
    """Whether the dynamic acts on the contract: ``dyn_rate()`` above 0 and :func:`dyn_form` ``premium`` or
    ``benefit``. False on every other point, whatever the other columns of the dynamic say, so that the
    neutral value of either column changes nothing and no formula of the dynamic is asked.

    Where it acts, the contract must stay premium-paying as issued: a *Beitragsfreistellung*, a reinstatement,
    a *prem_buyout* top-up, a premium pattern other than ``level`` and a ``prem_status`` other than ``paying`` or
    ``complete`` raise ``ValueError``, since the sums and premiums of an increase are not built beside them
    (**[std]**, product-spec.md footnote 119).
    """
    if dyn_rate() <= 0.0 or dyn_form() not in ("premium", "benefit"):   # noqa: F821
        return False
    if (bfz_year() > 0 or reinstate_m() > 0 or topup_buyout_year() >= 0   # noqa: F821
            or premium_pattern() != "level"                          # noqa: F821
            or prem_status() not in ("paying", "complete")):         # noqa: F821
        raise ValueError("the premium dynamic is not built beside a paid-up, reinstated, paused, bought-out "
                         "or patterned premium")
    return True


def dyn_end_m():
    """The last policy month with the indexation, from the model point's column ``dyn_end_m``, counted from 1, and
    0 for never ending (the same reading as ``rating_end_m``, docs/core.md, "The agreed events"). Month ``t`` is
    policy month ``t + 1``, so an increase at the start of month ``t`` falls in it while ``t < dyn_end_m``.

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return int(model_point()["dyn_end_m"])                           # noqa: F821


def dyn_objections_init():
    """The number of indexation steps the policyholder has declined up to the valuation date, from the model point's
    column ``dyn_objections_init`` (int, 0 on every point). From 3 on the dynamic has ended: no rise is made at any
    later anniversary (:func:`dyn_increase_year`). The read cell of the column, since the core has none.
    """
    return int(model_point()["dyn_objections_init"])                 # noqa: F821


def dyn_min_prem_m():
    """The fewest months of premium payment that must remain after an anniversary for the dynamic to raise there,
    from the item ``dyn_min_prem_m`` of *param_tariff_type.csv*: 60 (decision of the owner of 2026-12-08, formerly
    a literal of :func:`dyn_increase_year`, product-spec.md footnote 119).

    Any value below 0 raises a ``ValueError``.
    """
    v = int(param("dyn_min_prem_m"))                                 # noqa: F821
    if v < 0:
        raise ValueError("dyn_min_prem_m must not be negative")
    return v


def dyn_increase_year(k):
    """Whether the premium is raised at the start of policy year k: where :func:`dyn_active` holds, k lies after
    the policy year of the valuation date (the anniversaries after the *Stichtag*, ``k > k_start()``) and a
    premium falls due in the first month of the year (:func:`prem_due`), so not after the end of the premium term.
    Further, the rise is not made after the policy month :func:`dyn_end_m` (the anniversary month ``12 k`` must lie
    before it, where that column is not 0), and not at an anniversary after which fewer than ``dyn_min_prem_m`` months of premium
    payment remain (``prem_term_m() - 12 k < dyn_min_prem_m()``, the item of *param_tariff_type.csv*), the decision of 2026-11-27 (product-spec.md footnote 119).
    Both forms are raised in the same years: the premium under ``premium``, the sum under ``benefit``, where the
    premium that buys the rise must still fall due. Under ``dyn_step_form`` ``triennial`` a rise is made only at
    every third anniversary, the month ``12 k`` with k a multiple of 3 (months 36, 72, ..., which begin the policy
    years 4, 7, ... counted from 1), so the other anniversaries carry no rise.

    The dynamic rests at an anniversary on which the contract is deferred, paused, waived or paid up, the state of
    the month ``12 k`` from the core (:func:`is_prem_deferred`, :func:`is_prem_paused`, :func:`is_prem_waived`,
    :func:`is_prem_paid_up`), and it has ended where :func:`dyn_objections_init` is 3 or more: no rise at all. Both
    gates are inert on the neutral values, the state ``paying`` and the count 0. The cell the later rules of the
    dynamic (a pause) are asked through; a bool.
    """
    if not dyn_active():
        return False
    t = 12 * k
    if k <= k_start() or not prem_due(t):                            # noqa: F821
        return False
    if dyn_objections_init() >= 3:                                   # noqa: F821
        return False
    if is_prem_deferred(t) or is_prem_paused(t) or is_prem_waived(t) or is_prem_paid_up(t):   # noqa: F821
        return False
    if dyn_step_form() == "triennial" and k % 3 != 0:                # noqa: F821
        return False
    end = dyn_end_m()
    if end > 0 and not t < end:
        return False
    if prem_term_m() - t < dyn_min_prem_m():                         # noqa: F821
        return False
    return True


def dyn_rate_year(k):
    """The rate of the increase of policy year k, against the premium of the year before: ``dyn_rate()`` where
    :func:`dyn_increase_year` holds, 0.0 otherwise; under ``dyn_step_form`` ``triennial`` the rise of three years,
    ``(1 + dyn_rate())^3 - 1``. The cell the later rules of the dynamic change the rate through.
    """
    if not dyn_increase_year(k):
        return 0.0
    r = float(dyn_rate())                                            # noqa: F821
    if dyn_step_form() == "triennial":                               # noqa: F821
        return (1.0 + r) ** 3 - 1.0
    return r


def dyn_growth(k):
    """The factor the increases of the policy years up to k have raised a figure by, the product of
    ``1 + dyn_rate_year(j)`` over the years ``j`` up to k; 1.0 where no increase has fallen yet and where no
    dynamic acts. Under ``premium`` it is the premium factor, under ``benefit`` the factor of the sum."""
    f = 1.0
    if not dyn_active():
        return f
    for j in range(k_start() + 1, k + 1):                            # noqa: F821
        f *= 1.0 + dyn_rate_year(j)
    return f


def dyn_prem_factor(k):
    """The factor of the level premium of policy year k against the premium of issue, the product of
    ``1 + dyn_rate_year(j)`` over the years ``j`` up to k, under the form ``premium`` only; 1.0 where no
    increase has fallen yet, and everywhere under the form ``benefit``, where the premium rises by the premiums
    of the sums (:func:`dyn_prem_extra_pp`)."""
    if dyn_form() != "premium":                                      # noqa: F821
        return 1.0
    return dyn_growth(k)


def dyn_prem_add_pp(j):
    """The additional annual *Bruttobeitrag* per policy that the increase of policy year j adds, before the
    *Ratenzahlungszuschlag*; 0.0 where there is none.

    Under ``premium`` it is the premium of the year before times :func:`dyn_rate_year`. Under ``benefit`` it is the
    premium that buys the additional sum of year j (:func:`dyn_sum_add_pp`) by the equivalence principle on the
    basis ``prem`` at the age reached, over the remaining premium term, with the loadings of the premium and of the
    sum: ``P (1 - beta - delta) ann_due_prem_fut(j) = S (unit_pv(j) + gamma dyn_term_ann_fut(j))``, solved for ``P``
    (**[std]**, product-spec.md footnote 119).

    The level premium of year k is the premium of issue plus these amounts over the years to k under ``benefit``, and
    the premium of issue times :func:`dyn_prem_factor` under ``premium``, which is the same sum by telescoping.
    """
    r = dyn_rate_year(j)
    if r <= 0.0:
        return 0.0
    if dyn_form() == "benefit":                                      # noqa: F821
        s = dyn_sum_add_pp(j)
        if s <= 0.0:
            return 0.0
        den = (1.0 - load_admin_prem_eff("prem") - acq_run_prem_rate()) * ann_due_prem_fut(j, "prem")  # noqa: F821
        if den <= 0.0:
            raise ValueError("the premium of an increase of the sum has no premium term left to fall due in")
        num = s * (dyn_sum_unit_pv(j, "prem") + load_admin_sum_eff("prem") * dyn_term_ann_fut(j, "prem"))  # noqa: F821
        return num / den
    return prem_gross_level_pp() * dyn_prem_factor(j - 1) * r        # noqa: F821


def dyn_prem_extra_pp(k):
    """The premiums the increases of the sum add to the level premium of policy year k, per policy, under the
    form ``benefit``: the sum of :func:`dyn_prem_add_pp` over the increases up to k; 0.0 under ``premium``
    (its rise is in :func:`dyn_prem_factor`) and where no dynamic acts."""
    if not dyn_active() or dyn_form() != "benefit":                  # noqa: F821
        return 0.0
    return sum(dyn_prem_add_pp(j) for j in range(k_start() + 1, k + 1))   # noqa: F821


def dyn_term_ann_fut(k, purpose):
    """The first-order annuity-due factor over the **remaining policy term** from policy year k, on the bases of
    ``purpose``: the base of the administration loading on the sum, which runs while there is a sum at risk, as
    :func:`tariff_term_annuity` does from issue.
    """
    s = 0.0
    p = 1.0
    for i in range(max(0, policy_term() - k)):                       # noqa: F821
        s += disc_factor_fwd(k, i, purpose) * p                      # noqa: F821
        p *= 1.0 - tariff_q_year(k + i, purpose)
    return s


def dyn_sum_unit_pv(k, purpose):
    """The first-order present value at the start of policy year k of one euro of sum insured over the
    remaining term, ``pv_benefit_fut(k) / sum_assured()``, on the bases of ``purpose``: the death leg with
    the death ratio, the maturity and the part payments of the contract."""
    return pv_benefit_fut(k, purpose) / sum_assured()                # noqa: F821


def dyn_sum_add_pp(j):
    """The additional sum insured the increase of policy year j adds, per policy.

    Under ``premium`` it is the sum that the premium increase of year j buys by the equivalence principle on the
    bases of the contract at the age reached, the remaining term and the remaining premium term:

        dyn_prem_add_pp(j) (1 - beta - delta) ann_due_prem_fut(j) = S (unit_pv(j) + gamma dyn_term_ann_fut(j))

    on the basis ``prem``, with the loadings of the premium :func:`load_admin_prem_eff`, :func:`acq_run_prem_rate`
    and of the sum :func:`load_admin_sum_eff`, so the Mehrbeitrag is the premium of the extra sum as the premium
    of issue is of the first.

    Under ``benefit`` the sum is given: it is the rate of the year times the sum insured of the year before,
    ``sum_assured_pause() dyn_growth(j - 1) dyn_rate_year(j)``, and the premium is what buys it
    (:func:`dyn_prem_add_pp`). The sum insured of each year is then ``sum_assured_pause() dyn_growth(k)``.

    No acquisition cost and no surcharge of a channel is struck on an increase, since the increase pays no
    *Abschlusskosten* of its own (**[std]**, product-spec.md footnote 119). 0.0 where there is no increase in year j.
    """
    if dyn_form() == "benefit":                                      # noqa: F821
        r = dyn_rate_year(j)
        if r <= 0.0:
            return 0.0
        return sum_assured_pause() * dyn_growth(j - 1) * r           # noqa: F821
    add = dyn_prem_add_pp(j)
    if add <= 0.0:
        return 0.0
    num = (add * (1.0 - load_admin_prem_eff("prem") - acq_run_prem_rate())   # noqa: F821
           * ann_due_prem_fut(j, "prem"))                            # noqa: F821
    den = dyn_sum_unit_pv(j, "prem") + load_admin_sum_eff("prem") * dyn_term_ann_fut(j, "prem")  # noqa: F821
    return num / den


def dyn_sum_pp(k):
    """The sum of all the additional sums in force in policy year k, per policy: the sum of
    :func:`dyn_sum_add_pp` over the years after the valuation's up to k, 0.0 where no premium dynamic acts. The
    sum insured of the year is the contractual sum plus this (:func:`sum_insured_pp`)."""
    if not dyn_active():
        return 0.0
    return sum(dyn_sum_add_pp(j) for j in range(k_start() + 1, k + 1))   # noqa: F821


def dyn_res_prem_pp(j, purpose):
    """The net premium per policy that the increase of policy year j credits to the reserve of ``purpose``
    every year of the premium term from j on: the net premium of the additional sum on the bases of
    ``purpose``, ``dyn_sum_add_pp(j) unit_pv(j) / ann_due_prem_fut(j)``, so that the reserve of the slice is
    zero at its start. 0.0 where there is no increase in year j."""
    s = dyn_sum_add_pp(j)
    if s <= 0.0:
        return 0.0
    return s * dyn_sum_unit_pv(j, purpose) / ann_due_prem_fut(j, purpose)   # noqa: F821


def dyn_credit_pp(k):
    """The reserve premium the increases credit in policy year k, per policy: the sum of
    :func:`dyn_res_prem_pp` on the purpose ``res`` over the increases up to k. Read by :func:`prem_credit_pp`."""
    if not dyn_active():
        return 0.0
    return sum(dyn_res_prem_pp(j, "res") for j in range(k_start() + 1, k + 1))   # noqa: F821


def dyn_res_pp(k, purpose):
    """The reserve the increases add per policy at the start of policy year k, on the bases of ``purpose``
    (``res`` and ``surr``; 0.0 for the premium basis): the prospective reserve of every additional sum from its
    year on, ``S_j unit_pv(k) - P_j ann_due_prem_fut(k)``, summed. Zero where no premium dynamic acts and in the
    year an increase falls, since each slice starts at zero. Added to :func:`res_net_pp`, so the Zillmer and the
    § 169 constructions carry it too."""
    if purpose not in ("res", "surr") or not dyn_active():
        return 0.0
    total = 0.0
    for j in range(k_start() + 1, k + 1):                            # noqa: F821
        s = dyn_sum_add_pp(j)
        if s > 0.0:
            total += (s * dyn_sum_unit_pv(k, purpose)
                      - dyn_res_prem_pp(j, purpose) * ann_due_prem_fut(k, purpose))   # noqa: F821
    return total


# --- the Bausteine of the dynamic (the riders follow the sum, their premium by equivalence, footnote 120) ----

def rider_base_sum(rider):
    """The contractual amount of a rider per policy, from the model point's columns: the sum ``risk_rider_sum`` of the
    term rider, ``accident_rider_sum`` of the accident rider, the annuities ``di_rider_annuity``, ``care_rider_annuity``
    and ``survivor_rider_annuity``. 0.0 for every other name: the advance ``ci`` is a share of the contract's sum and
    follows it without a sum of its own (footnote 94)."""
    if rider == "risk":                                              # noqa: F821
        return float(risk_rider_sum())                               # noqa: F821
    if rider == "accident":                                          # noqa: F821
        return float(accident_rider_sum())                           # noqa: F821
    if rider == "di":                                                # noqa: F821
        return float(di_rider_annuity())                             # noqa: F821
    if rider == "care":                                              # noqa: F821
        return float(care_rider_annuity())                           # noqa: F821
    if rider == "survivor":                                          # noqa: F821
        return float(survivor_rider_annuity())                       # noqa: F821
    return 0.0


def rider_sum_factor(k):
    """The factor by which the sums and annuities of the riders stand in policy year k against their contractual amounts:
    the sum insured of the year over the contractual sum, ``(sum_assured_pause() + dyn_sum_pp(k)) / sum_assured_pause()``.
    A rider thus rises in the same ratio as the main sum (footnote 120). 1.0 where no dynamic acts, where the sum is 0,
    and before the first increase."""
    if not dyn_active():                                             # noqa: F821
        return 1.0
    sa = sum_assured_pause()                                         # noqa: F821
    if sa <= 0.0:
        return 1.0
    return (sa + dyn_sum_pp(k)) / sa                                 # noqa: F821


def rider_sum_add_pp(rider, j):
    """The additional sum or annuity of the rider that the increase of policy year j adds, per policy: the contractual amount
    of the rider times the increase of the main sum over the contractual sum, ``dyn_sum_add_pp(j) / sum_assured_pause()``,
    so that the rider's ratio of rise equals the main sum's (footnote 120). 0.0 where the rider has no amount, where the
    contractual sum is 0 and where no increase falls in year j."""
    base = rider_base_sum(rider)
    if base <= 0.0:
        return 0.0
    sa = sum_assured_pause()                                         # noqa: F821
    if sa <= 0.0:
        return 0.0
    return base * dyn_sum_add_pp(j) / sa                             # noqa: F821


def rider_ann_claim(k, decrement):
    """The first-order annuity-due factor of a claim in policy year k over the remaining policy term, one euro a year, on
    the basis ``prem``: the payments fall at the start of each year, and with ``decrement`` the claimed policy survives
    to them at the first-order death rate :func:`tariff_q_year`, as the claims of footnote 91 and 95 leave with the
    decrements of the in-force count; without it (the survivors' annuity of footnote 96, whose insured is dead) the
    annuity runs on undiminished."""
    s = 0.0
    p = 1.0
    for l in range(max(0, policy_term() - k)):                       # noqa: F821
        s += disc_factor_fwd(k, l, "prem") * p                       # noqa: F821
        if decrement:
            p *= 1.0 - tariff_q_year(k + l, "prem")                  # noqa: F821
    return s


def rider_unit_pv(rider, j):
    """The first-order present value at the start of policy year j of the benefit of one euro of the rider's amount, on the
    basis ``prem`` at the age reached (footnote 120): the term rider's sum (``risk``) and the accident rider's share of it
    (``accident``) on the deaths within the premium term, the death rate :func:`tariff_q_year` in the year of death; the
    disability and the care annuity (``di``, ``care``) on the policies in force that fall into claim within the premium
    term, at the incidence ``di_annuity_incidence`` and ``care_annuity_incidence`` (the care one from the attained age
    ``care_annuity_min_age``), paid as the claim's annuity to the end of the policy, the claimed policy decrementing at the
    death rate; and the survivors' annuity (``survivor``) on every death of the policy term, the annuity of the death
    running on to its end. Zero under termfix for the death-based riders (footnote 74), and 0.0 for every other name.
    The first-order approximation: the lapse and the joint mortality are not in it.
    """
    if rider not in ("risk", "accident", "di", "care", "survivor"):  # noqa: F821
        return 0.0
    if termfix() and rider in ("risk", "accident", "survivor"):      # noqa: F821
        return 0.0
    rem = max(0, prem_term() - j)                                    # noqa: F821
    total = 0.0
    p = 1.0
    for i in range(max(0, policy_term() - j)):                       # noqa: F821
        k = j + i
        q = tariff_q_year(k, "prem")                                 # noqa: F821
        if rider in ("risk", "accident"):
            if i < rem:
                share = accident_death_share() if rider == "accident" else 1.0   # noqa: F821
                total += disc_factor_fwd(j, i + 1, "prem") * p * q * share      # noqa: F821
        elif rider == "survivor":
            total += disc_factor_fwd(j, i + 1, "prem") * p * q * rider_ann_claim(k + 1, False)   # noqa: F821
        elif i < rem:
            if rider == "di":
                inc = float(param("di_annuity_incidence"))           # noqa: F821
            else:
                inc = 0.0
                if age_y(k) >= float(param("care_annuity_min_age")):  # noqa: F821
                    inc = float(param("care_annuity_incidence"))     # noqa: F821
            total += disc_factor_fwd(j, i, "prem") * p * inc * rider_ann_claim(k, True)   # noqa: F821
        p *= 1.0 - q
    return total


def rider_inc_prem_pp(rider, j):
    """The annual premium per policy that the increase of the rider's amount in policy year j adds, by the equivalence principle
    at the age reached over the remaining premium term (footnote 120): ``rider_sum_add_pp(j)`` times
    :func:`rider_unit_pv` over ``ann_due_prem_fut(j)``, on the basis ``prem``. 0.0 where no increase of the rider falls in
    year j. Raises ``ValueError`` where an increase has no premium term left to fall due in, as :func:`dyn_prem_add_pp` does.
    """
    s = rider_sum_add_pp(rider, j)
    if s <= 0.0:
        return 0.0
    den = ann_due_prem_fut(j, "prem")                                # noqa: F821
    if den <= 0.0:
        raise ValueError("the premium of an increase of a rider has no premium term left to fall due in")
    return s * rider_unit_pv(rider, j) / den


def rider_inc_prem_annual_pp(rider, k):
    """The annual premium per policy that the increases of the rider's amount up to policy year k add, the sum of
    :func:`rider_inc_prem_pp` over the increases after the valuation's up to k; 0.0 for the riders without a premium of
    their own and where no dynamic acts (footnote 120)."""
    if rider not in ("risk", "accident", "di", "care", "survivor"):  # noqa: F821
        return 0.0
    if not dyn_active():                                             # noqa: F821
        return 0.0
    return sum((rider_inc_prem_pp(rider, j) for j in range(k_start() + 1, k + 1)), 0.0)   # noqa: F821


# --- the premium pattern (premium_pattern_id, steigend_a and fallend_a) ----

def premium_pattern():
    """The premium pattern of the model point, from the column ``premium_pattern_id``: ``level`` (the
    level premium, the neutral value), ``steigend_a`` (rising, footnote 86: half in the first years, a
    higher constant factor after) or ``fallend_a`` (falling, footnote 87: a higher constant factor first,
    half in the last years of the premium term). Any other value raises ``ValueError``.
    """
    v = model_point()["premium_pattern_id"]                          # noqa: F821
    if v not in ("level", "steigend_a", "fallend_a"):
        raise ValueError("invalid premium_pattern_id")
    return v


def prem_pattern_years():
    """The number of policy years of the half-premium phase of the pattern, the item
    ``prem_pattern_years`` of *param_tariff_type.csv*: 5. Under ``steigend_a`` they are the first
    years of the premium term, under ``fallend_a`` the last ones."""
    return int(param("prem_pattern_years"))                          # noqa: F821


def prem_pattern_share():
    """The share of the level premium paid in the half-premium phase of the pattern, the item
    ``prem_pattern_share`` of *param_tariff_type.csv*: 0.5, half."""
    return float(param("prem_pattern_share"))                        # noqa: F821


def prem_pattern_in_share_phase(k):
    """True when policy year k lies in the half-premium phase of the point's pattern: the first
    :func:`prem_pattern_years` years under ``steigend_a``, the last ones of the premium term under
    ``fallend_a``. Not called on ``level``."""
    n = prem_pattern_years()                                         # noqa: F821
    if premium_pattern() == "fallend_a":                             # noqa: F821
        return k >= prem_term() - n                                  # noqa: F821
    return k < n


def prem_pattern_ann():
    """The premium annuity-due of the half-premium phase on the ``prem`` basis, from issue:
    ``sum v^y p1(y)`` over the policy years y of the phase (:func:`prem_pattern_in_share_phase`), a
    partial sum of :func:`tariff_annuity`."""
    return sum(disc_factor(y, "prem") * pols_tariff(y, "prem")       # noqa: F821
               for y in range(prem_term())                           # noqa: F821
               if prem_pattern_in_share_phase(y))


def prem_pattern_second_factor():
    """The factor on the level premium in the other phase of the pattern (from policy year
    ``prem_pattern_years()`` to the end of the premium term under ``steigend_a``, over the first years
    before the last ``prem_pattern_years()`` under ``fallend_a``), the constant ``c`` that makes the two
    phases together equal the level premium in present value (footnote 86)::

        share * a_N + c (a_m - a_N) = a_m     so     c = (a_m - share * a_N) / (a_m - a_N)

    with ``a_m`` = :func:`tariff_annuity` ``("prem")`` over the premium term and ``a_N`` =
    :func:`prem_pattern_ann` over the half-premium phase. A premium term not longer than the
    half-premium phase has no second phase and raises ``ValueError``.
    """
    n = prem_pattern_years()                                         # noqa: F821
    if prem_term() <= n:                                             # noqa: F821
        raise ValueError("premium_pattern_id needs a premium term longer than prem_pattern_years")
    a_m = tariff_annuity("prem")                                     # noqa: F821
    a_n = prem_pattern_ann()
    return (a_m - prem_pattern_share() * a_n) / (a_m - a_n)


def prem_pattern_factor(k):
    """The factor on the level *Bruttobeitrag* in policy year k, from the premium pattern of the point:
    1 on ``level``; on ``steigend_a`` and ``fallend_a`` :func:`prem_pattern_share` (one half) in the
    half-premium phase (:func:`prem_pattern_in_share_phase`) and :func:`prem_pattern_second_factor`
    in the other phase. Only the premium is shaped: the reserve rolls forward on the level net premium
    (:func:`prem_zill_pp`), and the equivalence :func:`prem_equiv_gross_pp` is struck on the level
    premium. The pattern is not built with a reinstatement or a *prem_buyout* top-up of the same
    contract, which raises ``ValueError``, nor on a premium term not longer than the half-premium
    phase, which has no second phase to carry the rest of the level premium and raises the
    ``ValueError`` of :func:`prem_pattern_second_factor` in every year, the years of the phase too.
    """
    if premium_pattern() == "level":                                 # noqa: F821
        return 1.0
    if reinstate_year() >= 0 or topup_buyout_year() >= 0:           # noqa: F821
        raise ValueError("premium_pattern_id steigend_a or fallend_a with a reinstatement or a prem_buyout top-up is not built")
    second = prem_pattern_second_factor()                            # noqa: F821
    if prem_pattern_in_share_phase(k):                               # noqa: F821
        return prem_pattern_share()                                  # noqa: F821
    return second


# --- the premium pause (Beitragspause) -------------------------------------

def pause_effect():
    """What a premium pause reduces, from the model point's column ``pause_effect``, a value of the
    list of the schema. ``benefit`` and ``reserve`` are built: ``benefit`` lowers the sum insured so that
    premium and benefit are equivalent again after the pause (:func:`pause_si_factor`); ``reserve`` keeps
    sum and term and carries the pause on the *Deckungskapital* (:func:`pause_reserve_active`); ``term``
    keeps the sum and lengthens the policy and the premium term by the months of the pause
    (:func:`pause_term_active`). The other values are the core's list and raise ``ValueError`` where a
    pause runs (decision of 2026-11-26, product-spec.md footnotes 48, 48a and 49).
    """
    v = model_point()["pause_effect"]                                # noqa: F821
    if v not in ("benefit", "term", "reserve", "fund", "premium",
                 "guarantee_new_basis", "guarantee_unchanged"):
        raise ValueError("invalid pause_effect")
    return v


def pause_m_used_init():
    """The months of premium pause already used before the valuation date, from the model point's column
    ``pause_m_used_init``, whole months. Read by :func:`pause_m_run`, where it counts against
    :func:`pause_m_cap` (decision of 2026-11-26).
    """
    v = int(model_point()["pause_m_used_init"])                      # noqa: F821
    if v < 0:
        raise ValueError("invalid pause_m_used_init")
    return v


def pause_m_cap():
    """The most months of premium pause a contract may use in all, from the item ``pause_max_m`` of
    *param_tariff_type.csv*: 24 (decision of 2026-11-26, product-spec.md footnote 50).

    Any value below 0 raises a ``ValueError``.
    """
    v = int(param("pause_max_m"))                                    # noqa: F821
    if v < 0:
        raise ValueError("pause_max_m must not be negative")
    return v


def pause_m_run():
    """The months of premium pause the frame still runs, counted from the valuation date: ``pause_m_left``
    where ``pause_m_used_init`` plus it stays within :func:`pause_m_cap`, otherwise what the cap leaves,
    never below 0 (decision of 2026-11-26, **[std]**; product-spec.md footnote 50).
    """
    return max(0, min(pause_m_left(), pause_m_cap() - pause_m_used_init()))  # noqa: F821


def pause_m_excess():
    """The months of the requested premium pause that lie beyond the cap, in the frame: ``pause_m_left``
    less :func:`pause_m_run`, that is ``pause_m_used_init`` plus ``pause_m_left`` above
    :func:`pause_m_cap`, limited to ``pause_m_left``. These months are not a pause: from the cap on the
    contract is *beitragsfrei*, a *Beitragsfreistellung* that holds for the rest of the term unless the
    contract is reinstated (decision of 2026-11-26, **[std]**; product-spec.md footnote 50).
    """
    return pause_m_left() - pause_m_run()                            # noqa: F821


def pause_paid_up_year():
    """The policy year label of the *Beitragsfreistellung* that the pause excess of :func:`pause_m_excess`
    stands for, read where the contract has no election of its own: ``ceil((duration_m_init() +
    pause_m_run()) / 12)``, at least 1, or 0 where no pause excess runs. It is the same convention as
    :func:`arrears_paid_up_year`: the state of the month is ``paid_up`` from the cap, and the annual cells
    read the election at the end of the policy year the cap falls in (decision of 2026-11-26, **[std]**).
    """
    if prem_status() != "paused" or pause_m_excess() <= 0:           # noqa: F821
        return 0
    p = duration_m_init() + pause_m_run()                            # noqa: F821
    return max(1, (p + 11) // 12)


def pause_running():
    """Whether a premium pause runs at the valuation date: ``prem_status`` is ``paused`` and the pause the
    frame runs, :func:`pause_m_run`, is above 0, whatever its ``pause_effect`` (decision of 2026-11-26).
    """
    return prem_status() == "paused" and pause_m_run() > 0          # noqa: F821


def pause_benefit_active():
    """Whether a running premium pause reduces the sum insured, that is a running pause whose
    ``pause_effect`` is ``benefit``. A ``reserve`` pause does not (:func:`pause_reserve_active`), nor does a
    ``term`` pause, which lengthens the term instead (:func:`pause_term_active`). A pause with any other
    effect raises ``ValueError``, since that effect is not built (decision of 2026-11-26).
    """
    if not pause_running():                                          # noqa: F821
        return False
    e = pause_effect()                                               # noqa: F821
    if e in ("reserve", "term"):
        return False
    if e != "benefit":
        raise ValueError("pause_effect other than benefit, term and reserve is not built")
    return True


def pause_reserve_active():
    """Whether a running premium pause is carried by the *Deckungskapital* (``pause_effect`` ``reserve``).
    The sum insured and the term stay; the loadings of the instalments not collected are drawn from the
    reserve (:func:`pause_loading_inst_pp`), and the *Erlebensfallleistung* falls by what is missing at
    the end (:func:`pause_deficit_end`). The net premium stays credited, as in a premium-paying year.
    """
    return pause_running() and pause_effect() == "reserve"           # noqa: F821


def pause_term_active():
    """Whether a running premium pause lengthens the term (``pause_effect`` ``term``): the premium is not
    paid for :func:`pause_m_run` months, nothing is repaid and the sum insured stays, while the policy term and
    the premium term are longer by the same months (:func:`pause_term_ext_m`). The months not paid are lost
    premium (:func:`pause_lost_by_year`), so the reserve follows the premium that is actually paid
    (decision of 2026-11-26, **[std]**; product-spec.md footnote 48a).
    """
    return pause_running() and pause_effect() == "term"              # noqa: F821


def pause_term_ext_m():
    """The months by which a term pause lengthens the policy term and the premium term, in months:
    :func:`pause_m_run` where :func:`pause_term_active`, 0 otherwise. A single premium (model point
    ``prem_term_m`` 12) is not lengthened. Read by :func:`policy_term_m` and :func:`prem_term_m`, so the frame,
    :func:`proj_len`, runs to the extended *Ablauf* (decision of 2026-11-26, **[std]**; footnote 48a).

    It reads the model point's ``prem_term_m`` directly, not :func:`prem_term_m`, which calls this cell.
    """
    if int(model_point()["prem_term_m"]) == 12:                      # noqa: F821
        return 0
    if not pause_term_active():                                      # noqa: F821
        return 0
    return pause_m_run()                                             # noqa: F821


def pause_loading_inst_pp(t):
    """The loading of the instalment a reserve-carried pause does not collect in month t, per policy, in euros;
    zero otherwise. Where :func:`prem_due` makes an instalment due in a month the contract is ``paused``, the
    part of ``prem_annual_charge_pp(duration(t))`` above the net premium ``prem_net_level_pp("prem")`` is the
    *Risiko- und Kostenanteil* the premium would have carried. It is taken from the *Deckungskapital* instead,
    as ``max(0, charge - net) / instalments_mth(t)`` (decision of 2026-11-26, **[std]**).
    """
    if not pause_reserve_active() or not prem_due(t) or prem_status_mth(t) != "paused":  # noqa: F821
        return 0.0
    loading = prem_annual_charge_pp(duration(t)) - prem_net_level_pp("prem")  # noqa: F821
    return max(0.0, loading) / instalments_mth(t)                    # noqa: F821


def pause_deficit_end():
    """The *Fehlbetrag* of a reserve-carried pause at the end of the projection, per policy, in euros: the
    loadings drawn in the pause months, each accrued at the monthly rate ``(1 + i) ** (1/12)`` of the reserve's
    *Rechnungszins* to the last month. The *Erlebensfallleistung* is reduced by it (:func:`benefit_maturity_pp`),
    and the reserve carries its present value (:func:`pause_deficit_pv`). Zero where no reserve-carried pause runs
    (decision of 2026-11-26, **[std]**; product-spec.md footnote 49).
    """
    if not pause_reserve_active():                                   # noqa: F821
        return 0.0
    g = (1.0 + int_rate("res")) ** (1.0 / 12.0)                      # noqa: F821
    bal = 0.0
    for t in range(t_start(), proj_len()):                           # noqa: F821
        bal = bal * g + pause_loading_inst_pp(t)                     # noqa: F821
    return bal


def pause_deficit_at(t):
    """The *Fehlbetrag* of a reserve-carried pause accrued to the end of month t, per policy, in euros: the
    same accrual as :func:`pause_deficit_end`, run over the months up to and including t. At the last projected
    month it is :func:`pause_deficit_end`; it is the deduction of an early maturity under ``dauerabkuerzung``
    (:func:`maturity_total_pp`, footnote 67). Zero where no reserve-carried pause runs.
    """
    if not pause_reserve_active():                                   # noqa: F821
        return 0.0
    g = (1.0 + int_rate("res")) ** (1.0 / 12.0)                      # noqa: F821
    bal = 0.0
    for s in range(t_start(), min(t, proj_len() - 1) + 1):           # noqa: F821
        bal = bal * g + pause_loading_inst_pp(s)                     # noqa: F821
    return bal


def pause_deficit_pv(k, purpose):
    """The present value at the start of policy year k of the maturity reduction :func:`pause_deficit_end`,
    per policy, on the bases of ``purpose``: the deficit discounted over the remaining term ``policy_term() - k``
    and weighted with the survival to the maturity, as the maturity leg of :func:`pv_benefit_fut`. Zero where no
    reserve-carried pause runs or the term is over, and zero in a policy year before the valuation's,
    ``k < k_start()``: the pause runs from the valuation date, so a reserve of an earlier year, such as the one
    that bought the paid-up sum of an election made before it (:func:`bfz_si_pp`), does not carry it.
    """
    if k < k_start():                                                # noqa: F821
        return 0.0
    d = pause_deficit_end()                                          # noqa: F821
    rem = policy_term() - k                                          # noqa: F821
    if d == 0.0 or rem < 0:
        return 0.0
    p = 1.0
    for j in range(rem):
        p *= (1.0 - tariff_q_year(k + j, purpose))                   # noqa: F821
    return d * disc_factor_fwd(k, rem, purpose) * p                  # noqa: F821


def pause_lost_by_year():
    """The premium the pause does not collect, per policy year, as a dict from the policy year ``k`` to
    the share of that year's annual premium that falls due in a month the contract is ``paused``
    (:func:`prem_status_mth`): each such instalment counts ``1 / instalments_mth(t)``. Nothing is repaid
    (decision of 2026-11-26, **[std]**). Empty where no pause reduces the benefit or lengthens the term
    (:func:`pause_term_active`); a ``reserve`` pause keeps the premium in the reserve, so it is empty too.
    """
    lost = {}
    if not (pause_benefit_active() or pause_term_active()):          # noqa: F821
        return lost
    for t in range(t_start(), proj_len()):                           # noqa: F821
        if prem_due(t) and prem_status_mth(t) == "paused":           # noqa: F821
            y = duration(t)                                          # noqa: F821
            lost[y] = lost.get(y, 0.0) + 1.0 / instalments_mth(t)    # noqa: F821
    return lost


def pause_lost_frac(k):
    """The share of the annual premium of policy year k that the pause does not collect, 0 to 1;
    :func:`pause_lost_by_year` at k, 0 elsewhere. :func:`prem_credit_pp` reads it, so the reserve is
    not credited with a premium the contract did not pay.
    """
    return pause_lost_by_year().get(k, 0.0)


def pause_lost_ann(k, purpose):
    """The first-order annuity-due of the premium the pause does not collect from policy year k on, on
    the bases of ``purpose``: ``sum over j of disc_factor_fwd(k, j) p_j`` times the lost share of year
    ``k + j``, the survival ``p_j`` as in :func:`ann_due_prem_fut`. Zero without a pause benefit.
    """
    lost = pause_lost_by_year()                                      # noqa: F821
    later = [y for y in lost if y >= k]
    if not later:
        return 0.0
    p = 1.0
    total = 0.0
    for j in range(max(later) - k + 1):
        total += lost.get(k + j, 0.0) * disc_factor_fwd(k, j, purpose) * p   # noqa: F821
        p *= (1.0 - tariff_q_year(k + j, purpose))                   # noqa: F821
    return total


def ann_due_prem_pause(k, purpose):
    """The annuity-due of the premium the contract still pays from policy year k on: :func:`ann_due_prem_fut`
    less the instalments the pause does not collect (:func:`pause_lost_ann`). Equal to
    :func:`ann_due_prem_fut` where no pause reduces the benefit. The reserves read it in place of
    :func:`ann_due_prem_fut`, so the Zillmer and the net reserve follow the premium that is actually paid.
    """
    return ann_due_prem_fut(k, purpose) - pause_lost_ann(k, purpose)  # noqa: F821


def pause_si_factor():
    """The factor the pause puts on the sum insured: the premium annuity that remains after the pause over
    the whole one, on the basis ``prem``, 1 where no pause reduces the benefit.

    ``1 - pause_lost_ann(k0, "prem") / ann_due_prem_fut(k0, "prem")`` at the valuation year ``k0``. Where
    the contract was equivalent before the pause, the reduced sum and the premium that is still paid are
    equivalent after it: ``f PV(k0) = P (ann_due_prem_fut - pause_lost_ann)`` (decision of 2026-11-26,
    **[std]**; product-spec.md footnote 48).
    """
    if not pause_benefit_active():                                   # noqa: F821
        return 1.0
    k0 = k_start()                                                   # noqa: F821
    full = ann_due_prem_fut(k0, "prem")                              # noqa: F821
    if full <= 0.0:
        return 1.0
    return 1.0 - pause_lost_ann(k0, "prem") / full                   # noqa: F821


def sum_assured_pause():
    """The contractual sum insured times :func:`pause_si_factor`: the sum a premium pause reduces. Equal to
    :func:`sum_assured` where no pause reduces the benefit.
    """
    return sum_assured() * pause_si_factor()                         # noqa: F821


# --- the Deckungskapital ---------------------------------------------------

def pv_benefit_fut(k, purpose):
    """The first-order present value of the remaining guaranteed benefits at the start of k,
    on the bases of ``purpose``.

    Prospective, over the remaining term ``n - k`` for the 0-based **policy year** ``k``, on
    the attained age ``age_y(k)``, with the *Risikozuschlag* on the death leg only.  At
    ``k = n`` the remaining term is zero and the value is ``SE``, the maturity payment then
    due; beyond that it is zero.

    The argument is a policy year and not a month, like every pricing and reserving cells
    here: a first-order reserve is struck on the tariff's annual bases against an annual
    *Rechnungszins*, so it stays on the annual clock whatever the projection grid is.
    """
    rem = policy_term() - k
    if rem < 0:
        return 0.0
    if rem == 0:
        return sum_assured() * teil_remaining_share(policy_term())   # noqa: F821
    if termfix():                                                    # noqa: F821
        return sum_assured() * disc_factor_fwd(k, rem, purpose)      # noqa: F821
    years = teil_years()                                             # noqa: F821
    death = 0.0
    part = 0.0
    p = 1.0
    for j in range(rem):
        q = tariff_q_year(k + j, purpose)
        death += disc_factor_fwd(k, j + 1, purpose) * p * rating_factor_at(12 * (k + j), purpose) * q
        p *= (1.0 - q)
        if years:                                                    # noqa: F821
            # a part payment at the end of year k + j is paid to the policies that survive to it
            part += teil_part_due(k + j + 1) * disc_factor_fwd(k, j + 1, purpose) * p  # noqa: F821
    if not years:                                                    # noqa: F821
        return sum_death() * death + sum_assured() * disc_factor_fwd(k, rem, purpose) * p
    # the parts still to come and the rest at the Ablauf; the death leg stays the full sum (footnote 75)
    rest = teil_remaining_share(policy_term()) * disc_factor_fwd(k, rem, purpose) * p  # noqa: F821
    return sum_death() * death + sum_assured() * (part + rest)


def ann_due_prem_fut(k, purpose):
    """The first-order annuity-due factor over the **remaining** premium-paying period, on the
    bases of ``purpose``.

    ``sum over j = 0 .. max(0, m - k) - 1 of v1^j * jp(x(k))`` for the 0-based **policy
    year** ``k``.  Zero once the *Beitragszahlungsdauer* has run out, which is what makes the
    reserve of an *abgekürzte Beitragszahlungsdauer* roll forward on interest and mortality
    alone.
    """
    rem = max(0, prem_term() - k)
    if rem <= 0:
        return 0.0
    s = 0.0
    p = 1.0
    for j in range(rem):
        s += disc_factor_fwd(k, j, purpose) * p
        p *= (1.0 - tariff_q_year(k + j, purpose))
    return s


def res_net_pp(k, purpose):
    """V^n: the **net** prospective reserve at the start of policy year k, per policy, on the
    bases of ``purpose``: ``res`` for the reserve, ``surr`` for the surrender value.

    ``pv_benefit_fut(k) - prem_net_level_pp() * ann_due_prem_fut(k)``, and therefore exactly
    zero at ``k = 0`` on a new-business point - which is the equivalence principle stated as a
    reserve.  It carries no acquisition cost at all, so it is neither what the insurer holds
    nor what the customer gets; it is the construction the other two are built from.

    This and the two below are the **premium-paying constructions**, computed on the full
    :func:`sum_assured` for the whole remaining term, whether or not the contract has been
    made paid-up.  What the contract actually holds is :func:`res_pp`.
    """
    if reinstated(k):                                                # noqa: F821
        return (pv_benefit_fut(k, purpose)                           # noqa: F821
                - reinst_prem_net_pp(purpose) * ann_due_prem_fut(k, purpose))  # noqa: F821
    return (pause_si_factor() * pv_benefit_fut(k, purpose)           # noqa: F821
            - prem_net_level_pp(purpose) * ann_due_prem_pause(k, purpose)  # noqa: F821
            - pause_deficit_pv(k, purpose)                           # noqa: F821
            + buyout_res_pp(k, purpose)                              # noqa: F821
            + dyn_res_pp(k, purpose)                                 # noqa: F821
            + topup_res_pp(k, purpose)                               # noqa: F821
            + topup_term_res_pp(k, purpose)
            + nv_res_pp(k, purpose)                                  # noqa: F821
            + prem_adj_res_pp(k, purpose))                           # noqa: F821


def res_zill_pp(k, purpose):
    """V^Z: the *gezillmerte Deckungskapital* at the start of policy year k, per policy, on the
    bases of ``purpose``.

    ``res_net_pp(k) - zillmer_amount() * ann_due_prem_fut(k) / tariff_annuity()``: the net
    reserve less the part of the acquisition cost the future premiums have yet to repay.

    **It is exactly ``-zillmer_amount()`` at ``k = 0``**, which on the anchor cell is
    -1 252,53 €.  That is not a defect: it is the arithmetic of *Zillmerung*, and it is the
    reason § 169 Abs. 3 VVG needs a floor at all.  **How long it stays negative is a parameter
    question.**  At the post-2015 25 ‰ ceiling over a twenty-five-year *Beitragszahlungsdauer*
    the zillmered cost is 0,625 of one annual premium, so the first Zillmer premium more than
    repays it and the reserve is positive from the first anniversary; at the pre-2015 40 ‰
    ceiling, or over a long term with a short premium period, it is negative for longer.  With
    ``zillmer_on = 0`` it coincides with :func:`res_net_pp`.
    """
    if reinstated(k):                                                # noqa: F821
        return res_net_pp(k, purpose)                                # no new acquisition cost
    return (res_net_pp(k, purpose)
            - zillmer_amount(purpose) * ann_due_prem_pause(k, purpose)  # noqa: F821
            / tariff_annuity(purpose))


def res_min_pp(k, purpose):
    """V^min: the § 169 Abs. 3 VVG floor reserve at the start of policy year k, per policy,
    on the bases of ``purpose``.

    ``res_net_pp(k) - zillmer_amount() * max(0, 1 - k/5)`` for the 0-based **policy year** ``k``:
    the same net reserve with the *angesetzte Abschluss- und Vertriebskosten* spread **evenly over the
    first five contract years** rather than over the whole premium term.  The straight-line
    reading is **[std]**; the alternative - a five-year *Zillmerung* - gives a slightly lower
    floor at durations 1 to 4 and the same value from duration 5.

    On a long *gezillmert* contract this floor **normally binds**, with equality to
    :func:`res_zill_pp` only at durations 0 and ``m``.  A model publishing only the Zillmer
    reserve as the surrender value understates it at essentially every duration.
    """
    if reinstated(k):                                                # noqa: F821
        return res_net_pp(k, purpose)                                # no new acquisition cost
    return (res_net_pp(k, purpose) - zillmer_amount(purpose)
            * max(0.0, 1.0 - k / param("surr_spread_years")))        # noqa: F821


def is_paid_up(k):
    """Whether the contract is *beitragsfrei* at the start of policy year k.

    True only where a *Beitragsfreistellung* was elected (``bfz_year > 0``), the election
    year has passed **and the election succeeded** - that is, the
    *beitragsfreie Versicherungssumme* it bought reached the agreed
    *Mindestversicherungsleistung* ``bfz_min_sum``.  Where it did not, § 165 VVG obliges the
    insurer to pay the § 169 value instead and the election **becomes a surrender**; see
    :func:`lapse_rate`.

    ``bfz_year()`` is the **contractual, 1-based** policy year at whose end the election
    falls, so the election year is period ``bfz_year() - 1`` and the contract is paid-up from
    period ``bfz_year()`` onwards: hence ``k >= bfz_year()`` here.

    The year is the core's question of the state, ``is_prem_paid_up(12 k)``: paid-up in the
    first month of policy year k, from :func:`pup_start_mth` on.

    The clause order matters and is not cosmetic: testing the year **before** calling
    :func:`bfz_si_pp` is what keeps the election year itself off the paid-up basis, so that
    :func:`res_guar_pp` can price the purchase without depending on its own result.

    A **partial** election (``bfz_share`` below 1) never makes the contract paid-up as a whole:
    the paid-up part is :func:`pu_share`, and this cell stays false where the rest still pays
    (decision of 2026-11-26).

    A contract paid-up at the valuation date with its own paid-up sum (:func:`paid_up_at_valuation`)
    is not tested again: the minimum was met when that sum was bought, and no election in the
    frame exists to fail (decision of 2026-11-26).

    Where the core's state is paid-up in a year before the agreed election, ``k < bfz_year()``
    (a point paid-up, in arrears or in a pause at the valuation date with an election still to
    come), the year is not paid-up here: the paid-up sum of that election is bought with the
    guaranteed value of the election year ``bfz_year() - 1``, which :func:`res_guar_pp` strikes
    on this cell's answer for that year, so the year is tested before :func:`bfz_si_pp` is
    asked, as the clause order above requires.
    """
    if reinstated(k):                                                # noqa: F821
        return False
    if not is_prem_paid_up(12 * k):                                  # noqa: F821
        return False
    if paid_up_at_valuation():                                       # noqa: F821
        return True
    if bfz_year() > 0 and k < bfz_year():                            # noqa: F821
        return False
    return bfz_si_pp() >= param("bfz_min_sum")                       # noqa: F821


def manual_adj_pp_init():
    """The manual correction of the opening value per policy, in euros, from the column
    ``manual_adj_pp_init`` of the model point.

    It is added to the *Deckungskapital* at the valuation date, ``t_start()``, through
    :func:`manual_adj_res_pp` (product-spec.md footnote 57). Zero on the neutral points; it may
    be negative, a downward correction. The reserve is struck at the start of policy years, so a
    non-zero correction needs the valuation on an anniversary, ``t_start() % 12 == 0``, and raises
    a ``ValueError`` otherwise (**[std]**).

    Override reason: the reserve is struck at the start of policy years, so a correction stands
    only on a valuation at an anniversary, products/kapitallebensversicherung/model.md,
    "Manuelle Korrektur des Deckungskapitals"
    """
    v = float(model_point()["manual_adj_pp_init"])                   # noqa: F821
    if v != 0.0 and t_start() % 12 != 0:                             # noqa: F821
        raise ValueError("manual_adj_pp_init needs the valuation on an anniversary")
    return v


def manual_adj_res_pp(k):
    """The manual correction carried in the *Deckungskapital* per policy at the start of policy
    year k, in euros; 0 before ``k_start()``.

    At ``k_start()`` it is :func:`manual_adj_pp_init`, the amount the valuation date adds to the
    reserve. From there it rolls forward like the reserve itself, on the Fackler recursion that
    :func:`res_pp_at` reads (``AFT_INT``):

        A(k + 1) = A(k) (1 + i(k)) / (1 - q(k)),   i(k) = int_rate_yr(k, "res"),
        q(k) = mort_rate_tariff_at_age(age_y(k), "res").

    So the amount accrues at the *Rechnungszins* and is released to the survivors, exactly as the
    guaranteed reserve is, and :func:`check_res_roll_fwd` closes with it in the reserve. It is
    added to the reserve of the purpose ``res`` only (see :func:`res_pp`); the § 169 value does
    not carry it. After a year whose first-order rate is a certainty, ``q(k)`` = 1, no policy
    survives to carry it, and it is 0.
    """
    if k < k_start():                                                # noqa: F821
        return 0.0
    if k == k_start():                                               # noqa: F821
        return manual_adj_pp_init()                                  # noqa: F821
    j = k - 1
    q = tariff_q_year(j, "res")                                      # noqa: F821
    if q >= 1.0:
        return 0.0
    return manual_adj_res_pp(j) * (1.0 + int_rate_yr(j, "res")) / (1.0 - q)  # noqa: F821


def res_pp(k, purpose):
    """V(k): the guaranteed *Deckungskapital* per policy at the **start** of policy year k, on
    the bases of ``purpose``: ``res`` for the reserve, ``surr`` where the surrender value
    reads it.

    The *gezillmerte* construction :func:`res_zill_pp` while the contract is premium-paying,
    and ``bfz_si_pp() * pu_single_prem(k)`` once it is *beitragsfrei* - the reserve of the
    reduced paid-up endowment the § 169 value bought.

    On the purpose ``res`` the manual correction of the opening value, :func:`manual_adj_res_pp`,
    is added (product-spec.md footnote 57); the purpose ``surr`` does not carry it, so the § 169
    value and the surrender floor stay the tariff's.

    Defined at ``k = proj_len_y()``, where it is :func:`sum_assured` (or the paid-up sum):
    the closing reserve of the last policy year is the maturity payment itself.  That value
    weights no cash flow and exists for :func:`check_res_roll_fwd`.

    This is the model's contribution to the § 341f HGB *Deckungsrückstellung* line and is
    **not** floored at zero as the balance sheet would floor it, so the negative early
    *gezillmert* values stay visible.  ``av_sur_pp(k)`` is explicitly not part of it.

    After a *Entnahme* (product-spec.md footnote 123) it is multiplied by :func:`wd_factor`, so the
    reserve falls by the amount paid, as the sum and the premium do.
    """
    return wd_factor(k) * res_base_pp(k, purpose)                    # noqa: F821


def res_base_pp(k, purpose):
    """The *Deckungskapital* per policy at the start of policy year k before any *Entnahme*, on the bases of
    ``purpose``: the construction of :func:`res_pp` without :func:`wd_factor`. :func:`wd_share` reads it at
    the year of the withdrawal, so it must not read :func:`wd_factor` itself."""
    s = pu_share(k)
    if s <= 0.0:
        base = res_zill_pp(k, purpose)
    else:
        paid = s * bfz_si_pp() * pu_single_prem(k, purpose)          # noqa: F821
        if s >= 1.0:
            base = paid
        else:
            base = (1.0 - s) * res_zill_pp(k, purpose) + paid        # noqa: F821
    if purpose == "res":
        return base + manual_adj_res_pp(k)                           # noqa: F821
    return base


def termfix_death_res(k):
    """The death leg of the annual reserve under termfix, at the start of policy year k, on the bases of ``res``:
    the deferred sum ``SI(k-1) v^(n-k)`` that a policy dying at the close of year k-1 keeps, to be paid at the
    *Ablauf* (product-spec.md footnote 74). The sum is the one insured in the year of the death,
    :func:`sum_insured_pp` of year k-1: the contractual sum, or the paid-up sum of a *Beitragsfreistellung*, which
    the dead policy keeps as the living one does. At the term's end, k = n, it is that sum itself: a policy dying in
    the last policy year is paid at the *Ablauf* that closes it. Zero after the term's end. Read by
    :func:`res_pp_at` under termfix only; it is not a death benefit, since a termfix death pays nothing before the
    *Ablauf*.
    """
    rem = policy_term() - k                                          # noqa: F821
    if rem < 0:
        return 0.0
    return sum_insured_pp(k - 1) * disc_factor_fwd(k, rem, "res")    # noqa: F821


def res_pp_at(k, timing):
    """The guaranteed *Deckungskapital* per policy at a point inside policy year k.

    ``"BEF_PREM"``
        ``res_pp(k)``, the opening reserve before the year's *Beitrag*.

    ``"AFT_PREM"``
        after the first-order Zillmer premium has been credited, and after any
        :func:`bfz_uplift_pp`.  The premium credited here is ``prem_zill_pp()`` - a
        **first-order reserving quantity**, not the *Zahlbeitrag* of
        :func:`prem_pp` - and it is credited only while the contract is
        premium-paying.

    ``"AFT_INT"``
        the **closing** guaranteed reserve of policy year k: the Fackler roll-forward of
        ``AFT_PREM`` at :func:`rechnungszins` with the first-order mortality released
        over the survivors,

            (V + P^Z) (1 + i1) = f q1 SD + (1 - q1) V(k+1)

        This is the ***Deckungskapital* at the allocation date** that the declared surplus
        rate multiplies, and it is computed **retrospectively** here while
        :func:`res_pp` computes the same quantity prospectively - which is what gives
        :func:`check_res_roll_fwd` its teeth.

        In a year whose first-order rate is a certainty, ``q1`` = 1, as the tables give at the
        highest ages of the *Sterbegeld*'s term to age 100, no policy survives the year and the
        roll-forward does not define a value per survivor; the closing reserve is then the
        prospective one of the next year, ``res_pp(k + 1)``.
    """
    if timing == "BEF_PREM":
        return res_pp(k, "res")
    if timing == "AFT_PREM":
        prem = ((1.0 - pu_share(k)) * prem_credit_pp(k) * wd_factor(k)   # noqa: F821
                if k < prem_term() else 0.0)
        return res_pp(k, "res") + prem + bfz_uplift_pp(k)
    if timing == "AFT_INT":
        q = tariff_q_year(k, "res")
        if q >= 1.0:
            return res_pp(k + 1, "res")
        si = sum_insured_pp(k)
        if termfix():                                                # noqa: F821
            death = q * termfix_death_res(k + 1)                     # noqa: F821
        else:
            death = rating_factor_at(12 * k, "res") * q * si * death_ratio()   # noqa: F821
        closing = ((res_pp_at(k, "AFT_PREM") * (1.0 + int_rate_yr(k, "res"))
                    - death) / (1.0 - q)
                   + buyout_close_pp(k)                              # noqa: F821
                   + topup_close_pp(k)                               # noqa: F821
                   - wd_close_pp(k)                                  # noqa: F821
                   + prem_adj_close_pp(k))                           # noqa: F821
        if not teil_years():                                         # noqa: F821
            return closing
        # under a part-payment plan the Fackler form gives the value before the part payment at the year's end, V(k+1) + A(k);
        # the closing value here is the one after it, V(k+1), which check_res_roll_fwd reads (product-spec.md footnote 75)
        return closing - teil_part_due(k + 1) * si                   # noqa: F821
    raise ValueError("invalid timing")


def res_prem_pp(t):
    """The reserve premium in month t: the Zillmer premium :func:`prem_zill_pp` in the first
    month of each premium-paying policy year, 0.0 in every other month.

    The core's reserve on the month grid (:func:`res_tariff_pp`) rolls back on it; it is the
    premium :func:`res_pp_at` credits, and none once the contract is *beitragsfrei*.

    An *Entnahme* (:func:`wd_pp`), a premium adjustment (:func:`prem_adj_res_month_pp`) and a top-up
    (:func:`topup_res_month_pp`) do not enter it: the flows from their month on carry the event (the reserve premium on :func:`wd_factor` and on the new premium
    :func:`prem_credit_pp`), so the reserve in that month already stands after it; the reserve before is brought
    to the same value by the flow of :func:`res_survival_pp` in the month before.

    The manual correction :func:`manual_adj_pp_init` enters in the valuation month ``t_start()``
    as a negative reserve premium, so the reserve on the month grid is raised by it there, as
    :func:`manual_adj_res_pp` raises the annual reserve; 0.0 in every other month without it
    (product-spec.md footnote 57). A top-up does not enter: the flows from its month on stand on its effect (the
    additional sum in :func:`sum_insured_pp` for ``benefit``, the reduced premium :func:`prem_credit_pp` for
    ``prem_buyout``), so the reserve in its month already stands after it, and the reserve before is brought to the
    same value by the flow of :func:`res_survival_pp` in the month before (product-spec.md footnotes 60 and 121).

    Override reason: the gezillmerte Deckungskapital stands on the Zillmer premium, due at the
    start of each premium-paying policy year, products/kapitallebensversicherung/technical-notes.md:642;
    the manual correction is a reserve item of the valuation month, products/kapitallebensversicherung/technical-notes.md
    (section "The manual correction of the opening reserve")
    """
    adj = manual_adj_pp_init() if t == t_start() else 0.0            # noqa: F821
    k = duration(t)
    if duration_mth(t) % 12 != 0 or k >= prem_term():
        prem = 0.0
    else:
        prem = (1.0 - pu_share(k)) * prem_credit_pp(k) * wd_factor(k)   # noqa: F821
    # a withdrawal, a premium adjustment and a top-up are not entered here: the flows from their month on already
    # stand on wd_factor, on the new premium, on the additional sum (benefit) or on the reduced premium (prem_buyout),
    # so their present value is the reserve after the event, and the event itself leaves the reserve at the end of
    # the month before, as a flow of res_survival_pp
    return prem - adj


def res_death_pp(t):
    """The guaranteed death benefit of the reserve in month t: the *Risikozuschlag* times the
    *Todesfallleistung*, on the *beitragsfreie Versicherungssumme* once paid-up.

    The death leg of :func:`pv_benefit_fut`, paid at the end of the policy year, where the
    core's :func:`res_mort_mth` places the year's death rate.

    Override reason: the reserve pays the guaranteed Todesfallleistung with the Risikozuschlag
    on the death leg, products/kapitallebensversicherung/technical-notes.md:662
    """
    if termfix():                                                    # noqa: F821
        # under termfix the death leg is the deferred sum the dead policy keeps, discounted from the
        # term's end on the monthly grid (product-spec.md footnote 74); no Risikozuschlag applies to it, and the
        # sum is the one insured in the month's policy year, the paid-up sum once paid-up
        rem_m = 12 * policy_term() - duration_mth(t)                 # noqa: F821
        if rem_m <= 0:
            return 0.0
        return (sum_insured_pp(duration(t))                          # noqa: F821
                * (1.0 + int_rate("res")) ** (-rem_m / 12.0))        # noqa: F821
    si = sum_insured_pp(duration(t))                                 # noqa: F821
    return rating_factor_at(12 * duration(t), "res") * si * death_ratio()   # noqa: F821


def res_survival_pp(t):
    """The guaranteed *Erlebensfallleistung* of the reserve, at the end of the last month of
    the term ``t = proj_len() - 1``, on the *beitragsfreie Versicherungssumme* once paid-up;
    0.0 before it. Under a part-payment plan the part payment of the year's end, :func:`teil_part_at`, is paid
    in its month, and the Ablauf carries the rest (product-spec.md footnote 75).

    In every month but the last it also carries, at the end of the month before the event, the *Entnahme* paid
    in the next month (:func:`wd_pp` of ``t + 1``) and, with the opposite sign, the reserve jump of a premium
    adjustment in the next month (:func:`prem_adj_res_month_pp` of ``t + 1``; a reduction of the premium is a
    credit) and, with the opposite sign too, the reserve of a top-up in the next month
    (:func:`topup_res_month_pp` of ``t + 1``, an addition to the reserve) and, with the opposite sign too, the
    uplift of an agreed *Beitragsfreistellung* in the next month (:func:`bfz_res_month_pp` of ``t + 1``, the
    reserve of the paid-up contract rises by the § 169 uplift, an addition), for the contracts that stay in
    force. With an event in the valuation month there is no month
    before and no flow; the reserve of that month already stands after it.

    Override reason: the reserve pays the Erlebensfallleistung SE at maturity,
    products/kapitallebensversicherung/technical-notes.md:643
    """
    if t == proj_len() - 1:
        return sum_insured_pp(duration(t)) * teil_remaining_share(duration(t) + 1)  # noqa: F821
    return (teil_part_at(t) * sum_insured_pp(duration(t))            # noqa: F821
            + wd_pp(t + 1) - prem_adj_res_month_pp(t + 1)            # noqa: F821
            - topup_res_month_pp(t + 1)                              # noqa: F821
            - bfz_res_month_pp(t + 1))                               # noqa: F821


def res_mort_mth(t):
    """The first-order death probability of the reserve, the core's annual tariff
    :func:`res_mort_tariff_mth`: the year's rate on the bases of ``res`` in its last month.

    Override reason: the reserve is struck on the tariff's annual first-order table, the death
    benefit at the end of the policy year, products/kapitallebensversicherung/technical-notes.md:662
    """
    return res_mort_tariff_mth(t)                                    # noqa: F821


def res_lapse_mth(t):
    """The lapse probability the *Zinszusatzreserve* reads, the product's monthly lapse rate
    :func:`lapse_rate_mth`.

    Override reason: the endowment carries a lapse rate, which § 5 DeckRV lets the
    Zinszusatzreserve read, products/kapitallebensversicherung/technical-notes.md:831
    """
    return lapse_rate_mth(t)                                         # noqa: F821


def res_surr_pp(t):
    """The guaranteed *Rückkaufswert* a lapse in month t is paid at its end, the guaranteed
    leg of :func:`surr_value_pp`: the § 169 value less the *Stornoabzug*.

    The surplus balances are not the reserve's and stay out of it. In the call phase the leg is
    the mix of the surrender's and the call's, by :func:`call_share`, as :func:`benefit_lapse_pp`
    (the call's guaranteed leg has no *Stornoabzug*, :func:`call_value_pp`).

    Override reason: a lapse pays the Rueckkaufswert, of which the reserve covers the
    guaranteed leg, products/kapitallebensversicherung/technical-notes.md:831
    """
    s = call_share(t)                                                # noqa: F821
    if s <= 0.0:
        return res_guar_leg_pp(t)
    return (1.0 - s) * res_guar_leg_pp(t) + s * surr_guar_close_pp(t)  # noqa: F821


def pu_single_prem(k, purpose):
    """The first-order single premium at the start of year k for **one unit** of paid-up cover,
    on the bases of ``purpose``: ``prem`` for the paid-up sum, ``bonus`` for the bonus sum,
    ``res`` and ``surr`` for the reserve of a paid-up contract.

    ``pv_benefit_fut(k) / sum_assured()``: the present value of one euro of
    *Erlebensfallleistung* with ``death_ratio`` euros of *Todesfallleistung* over the
    remaining term, on the contract's own *Rechnungsgrundlagen der Prämienkalkulation*
    including the *Risikozuschlag*.

    It is the price at which the § 169 value buys the *beitragsfreie Versicherungssumme*
    (:func:`bfz_si_pp`), and the price at which the *Bonussystem* buys bonus sum insured
    (:func:`bonus_si_pp`).  At ``k = proj_len_y()`` it is exactly 1.
    """
    return pv_benefit_fut(k, purpose) / sum_assured()


def bfz_si_pp():
    """The *beitragsfreie Versicherungssumme* the § 169 value buys, in euros; 0 if never.

    ``res_guar_pp(e) / pu_single_prem(e + 1)`` with ``e = bfz_year() - 1``, the 0-based index
    of the election year - exactly what § 165 VVG
    prescribes, the paid-up benefit being calculated by recognised actuarial rules on the
    *Rechnungsgrundlagen der Prämienkalkulation* **on the basis of the *Rückkaufswert* under
    § 169 Abs. 3 bis 5**.  Two structural consequences follow: the paid-up sum inherits the
    five-year spreading floor, and because that floor generally exceeds the Zillmer reserve
    the sum bought is worth more than the reserve released - the difference being
    :func:`bfz_uplift_pp`.

    Where the result falls below ``bfz_min_sum`` (5 000 € **[std]**, task decision of 2026-11-27) the election is **not** a
    *Beitragsfreistellung* at all; see :func:`is_paid_up` and :func:`lapse_rate`.

    A contract that is *beitragsfrei* at the valuation date and holds a paid-up sum there
    (:func:`paid_up_at_valuation`) carries that sum as its *beitragsfreie Versicherungssumme*
    (:func:`paid_up_si_init`), whatever the election date says: it is the Bestandswert, not
    a figure re-derived from the *Freistellungstermin* (decision of 2026-11-26).
    """
    if paid_up_at_valuation():
        return paid_up_si_init()
    if bfz_year() <= 0:
        return 0.0
    e = bfz_year() - 1
    # The tariff vl floors the paid-up sum at a share of the premiums paid to date (footnote 83); elsewhere 0.
    return max(res_guar_pp(e) / pu_single_prem(e + 1, "prem"),
               vl_paid_up_floor_pp())                                    # noqa: F821


def bfz_uplift_pp(k):
    """The § 169 uplift credited to the reserve in the *Beitragsfreistellung* year; else 0.

    ``(res_guar_pp(k) - res_zill_pp(k+1)) * (1 - q1(k)) / (1 + i1)`` at ``k = bfz_year() - 1``
    - the 0-based index of the election year -
    where the election succeeds, and zero everywhere else.  It is the § 169 Abs. 3 floor
    uplift - the amount by which the value the paid-up sum is bought with exceeds the Zillmer
    reserve released - discounted back to the start of the election year so that it can enter
    :func:`res_pp_at` as a credit.

    It exists so that :func:`check_res_roll_fwd` **still closes in the election year** rather
    than being switched off there, and the identity it then asserts is a real one: that
    ``bfz_si_pp() * pu_single_prem(bfz_year())`` really is ``res_guar_pp(bfz_year() - 1)``,
    i.e. that the paid-up purchase was made at the right price.

    A contract that is already *beitragsfrei* in the election year, one paid-up at the valuation
    date with its paid-up sum (:func:`paid_up_at_valuation`) and an election still to come, releases
    no Zillmer reserve there: its reserve is the paid-up one already, and the uplift is zero.

    The core's reserve, the value of the flows, has no jump in the uplift's year: the uplift is carried as the
    flow :func:`bfz_res_month_pp` of the month before the first paid-up month, which
    :func:`res_survival_pp` of that month subtracts, so that the reserve before it is that of the paying contract.
    """
    if bfz_year() <= 0 or k != bfz_year() - 1:
        return 0.0
    if pu_share(k) >= 1.0:                                           # noqa: F821
        return 0.0
    s = pu_share(k + 1)                                              # noqa: F821
    if s <= 0.0:
        return 0.0
    # The purchase is struck on the paid-up sum actually bought, which is res_guar_pp(k) unless the tariff vl's
    # floor (footnote 83) binds; the uplift then closes the roll on the larger purchase.
    purchase = max(res_guar_pp(k), vl_paid_up_floor_pp() * pu_single_prem(k + 1, "prem"))  # noqa: F821
    return (s * (purchase - res_zill_pp(k + 1, "res"))               # noqa: F821
            * (1.0 - tariff_q_year(k, "res")) / (1.0 + int_rate_yr(k, "res")))


def bfz_res_month_pp(t):
    """The jump of the reserve per policy in the first month after the election year of a *Beitragsfreistellung*,
    the amount :func:`res_survival_pp` of the month before subtracts as a flow (an addition to the reserve at the
    end of the month before the first paid-up month); zero in every other month.

    With ``y = bfz_year()`` and ``e = y - 1``: 0.0 if ``y`` is not above 0, if ``duration_mth(t)`` is not
    ``12 * y`` or if ``tariff_q_year(e, "res")`` is 1.0 or more; else the uplift of the election year,
    :func:`bfz_uplift_pp` of ``e``, struck on the end of that year,
    ``bfz_uplift_pp(e) * (1 + i) / (1 - q)``. It is zero on a point without a
    *Beitragsfreistellung*, with a failed election and with a contract paid-up at the valuation date, whose
    uplift is zero.
    """
    y = bfz_year()
    e = y - 1
    if y <= 0 or duration_mth(t) != 12 * y:                          # noqa: F821
        return 0.0
    if tariff_q_year(e, "res") >= 1.0:
        return 0.0
    return (bfz_uplift_pp(e) * (1.0 + int_rate_yr(e, "res"))
            / (1.0 - tariff_q_year(e, "res")))


def res_guar_pp(k):
    """G(k): the § 169 VVG guaranteed value at the **end** of policy year k, per policy.

    ``max(res_zill_pp(k+1), res_min_pp(k+1), 0)`` while the contract is premium-paying, and
    ``max(res_pp(k+1), 0)`` once it is *beitragsfrei*, where the floor is already inside the
    paid-up sum that was bought.

    It reads the reserves at ``k + 1`` because § 169 Abs. 3 VVG strikes the value **zum
    Schluss der laufenden Versicherungsperiode** and not at the cancellation date, and it
    takes the maximum because the *Mindestrückkaufswert* is a **floor on the value**: the
    customer gets whichever construction is higher.  It is the base of the *Stornoabzug*, the
    base of the paid-up purchase and the base of the *Bewertungsreserven* share.
    """
    s = pu_share(k)                                                  # noqa: F821
    if s >= 1.0:
        return max(res_pp(k + 1, "surr"), 0.0)
    g_prem = max(res_zill_pp(k + 1, "surr"), res_min_pp(k + 1, "surr"), 0.0)   # noqa: F821
    if s <= 0.0:
        return g_prem
    paid = max(bfz_si_pp() * pu_single_prem(k + 1, "surr"), 0.0)   # noqa: F821
    return (1.0 - s) * g_prem + s * paid


# --- the Ueberschussbeteiligung --------------------------------------------

def decl_rate(k):
    """d(k): the declared *laufende Verzinsung* in policy year k, from the scenario table.

    The **total** declared rate - the *Garantieverzinsung* plus the *laufende
    Zinsüberschussbeteiligung* - and not an increment over the guarantee.  2,70 % on the
    ``base`` path, one carrier's 2026 rate for its classic endowment book held level for the
    whole projection **[std]**; 1,20 % on ``low``; 0 on ``nil``.  It is
    insurer-discretionary, revisable annually and **may be zero euros**, which is why it is a
    scenario rather than an assumption.

    The table is keyed by the **contractual, 1-based** ``policy_year``, so the lookup goes
    through :func:`policy_year`, clamped at the table's last row.
    """
    hi = data.surplus_rate_years()[scenario_id()][1]                 # noqa: F821
    y = min(policy_year_y(k), hi)
    table = data.surplus_rate_table_dict_of(                         # noqa: F821
        table_generation(data.surplus_rate_table_generations()))     # noqa: F821
    return float(table["decl_rate"][(scenario_id(), y)])


def zins_ueberschuss_rate(k):
    """z(k): the interest-surplus rate in policy year k, ``max(0, d(k) - i1)``.

    **Derived and never an input.**  A declared 2,70 % on a 1,00 % guarantee is a 1,70 pp
    credit, not 2,70 pp on top of 1,00 pp - the single most common way to get this product
    wrong.  The ``max`` matters on the ``nil`` scenario, where the declared rate falls below
    the guarantee: the reserve still rolls forward at the guarantee of the year, so the
    surplus is zero and never negative.  Under a *Zinstreppe* the guarantee of the stepped years
    is the lower rate, :func:`int_rate_yr`, and the declared rate is the same total, so the
    surplus of those years is the difference of the two.
    """
    return max(0.0, decl_rate(k) - int_rate_yr(k, "bonus"))


def term_rate(k):
    """s(k): the *Schlussüberschussanteilsatz* in policy year k, from the scenario table.

    0,40 % p.a. of the *Deckungskapital* on the ``base`` path **[std]** - **nothing in the
    corpus fixes a terminal-bonus level, for any insurer, in any year**.  It accrues on the
    same base as the interest surplus and is paid at the *Ablauf* in full, and on death and surrender
    from the Wartezeit of :func:`term_bonus_pay_share` on (footnote 111).  Keyed by the contractual, 1-based
    ``policy_year``, so the lookup goes through :func:`policy_year`.  Generations 1942, 1967 and
    1987 do not accrue on it: their accrual is :func:`term_bonus_ssum_rate`, read by
    :func:`term_bonus_pp`, and the cell here is published for them unchanged but no formula
    reads it for their terminal bonus.
    """
    hi = data.surplus_rate_years()[scenario_id()][1]                 # noqa: F821
    y = min(policy_year_y(k), hi)
    table = data.surplus_rate_table_dict_of(                         # noqa: F821
        table_generation(data.surplus_rate_table_generations()))     # noqa: F821
    return float(table["term_rate"][(scenario_id(), y)])


def ans_terminal_rate(k):
    """The terminal component of the *Gesamtverzinsung* in policy year k, as a rate: :func:`term_rate`
    for every generation that accrues the *Schlussüberschussanteil* on the *Deckungskapital*, and zero
    for generations 1942, 1967 and 1987 (``term_bonus_ssum_rate`` above zero).  Those accrue their terminal
    share as 3 ‰ of the *Versicherungssumme* a year, which is no rate on the *Deckungskapital*, and
    :func:`term_rate` is not read for them (:func:`term_bonus_pp`), so it is not counted here either.

    Override reason: the *Gesamtverzinsung* is the laufende Verzinsung plus the terminal component, and a
    generation whose terminal share is not a rate contributes none to it,
    products/kapitallebensversicherung/product-spec.md, footnote 110
    """
    if term_bonus_ssum_rate() > 0.0:                                 # noqa: F821
        return 0.0
    return term_rate(k)                                              # noqa: F821


def gesamt_rate(k):
    """The *Gesamtverzinsung* of policy year k: :func:`decl_rate` (the laufende Verzinsung, the guarantee
    plus the declared interest surplus) plus :func:`ans_terminal_rate` (the terminal component).

    Override reason: the *Ansammlungszins* is struck below the Gesamtverzinsung,
    products/kapitallebensversicherung/product-spec.md, footnote 110
    """
    return decl_rate(k) + ans_terminal_rate(k)                       # noqa: F821


def ans_rate(k):
    """a(k): the *Ansammlungszinssatz* in policy year k: the *Gesamtverzinsung* less ``ans_rate_margin``
    (0,2 points), and never below the *Rechnungszins* of the year (:func:`int_rate_yr`, ``bonus``).

    A rule, not a table cell: the column ``ans_rate`` of *surplus_rate_table.csv* is no longer read.
    Because the *Gesamtverzinsung* on the ``base`` path is 2,70 % + 0,40 % = 3,10 %, the rate there is
    2,90 %, above the *Rechnungszins*, so ``ans_rate > rechnungszins`` still holds in the base run and the
    *verzinsliche Ansammlung* still out-accumulates the *Bonussystem* at maturity. On the ``nil`` path the
    floor binds and the rate equals the *Rechnungszins*: the asymmetry is then gone there, by the floor.

    Override reason: the Ansammlungszins is 0,2 points under the Gesamtverzinsung and at least the
    Rechnungszins, products/kapitallebensversicherung/product-spec.md, footnote 110
    """
    return max(gesamt_rate(k) - float(param("ans_rate_margin")),    # noqa: F821
               int_rate_yr(k, "bonus"))                              # noqa: F821


def surplus_base_pp(k):
    """The *Deckungskapital* the year-k surplus rates are applied to, per policy.

    ``max(res_pp_at(k, "AFT_INT"), 0) + bonus_res_pp(k + 1)``: the **closing** guaranteed reserve
    of the year, after that year's interest and mortality and before this year's surplus - the
    reserve "calculated at the allocation date", which the sources put at the *Bilanzstichtag* -
    plus the **closing own reserve of the bonus sum**, ``BR(k) (1 + i_B)``, since the bonus sum is
    itself entitled to surplus (footnote 70). The bonus part is zero wherever ``bonus_res_pp_init``
    is zero, which is every shipped point but schema point 19.

    The ``max`` is load-bearing wherever the base is negative, and a *gezillmerte
    Deckungskapital* is negative at issue.  A positive rate on a negative base credits a
    **negative** surplus - so a contract whose *Zillmerung* is not yet recovered earns no
    interest surplus at all, even though the § 153 VVG entitlement runs from inception:
    economically right, because there is no fund to earn on, and worth saying because it looks
    like a bug.

    On the shipped parameters the guard is **inert**: the base here is the *closing* reserve,
    and at a 25 ‰ *Zillmersatz* over a twenty-five-year premium term that is already positive
    in the first policy year, ``k = 0`` (570,75 € on the anchor cell against an opening
    -1 252,53 €).  It is not
    inert at the pre-2015 40 ‰ ceiling, and it is the kind of guard whose absence is invisible
    until the parameter that needs it arrives.
    """
    return max(res_pp_at(k, "AFT_INT"), 0.0) + bonus_res_pp(k + 1)


def surplus_int_rate(k):
    """The rate of the interest surplus of policy year k, :func:`zins_ueberschuss_rate`.

    Override reason: the interest surplus is the declared rate above the guarantee,
    products/kapitallebensversicherung/technical-notes.md:754
    """
    return zins_ueberschuss_rate(k)


def surplus_int_base_pp(k):
    """The base of the interest surplus of policy year k, :func:`surplus_base_pp`.

    Override reason: the interest surplus applies to the closing guaranteed reserve,
    products/kapitallebensversicherung/technical-notes.md:755
    """
    return surplus_base_pp(k)


def risk_surplus_share():
    """The share of the *Risikoergebnis* credited as *Risikoüberschuss*: ``risk_surplus_share_early``
    (0.75, 75 %) for the generations up to ``risk_surplus_share_to_gen`` (2013), ``risk_surplus_share_late``
    (0.90, 90 %) for the later ones.

    Override reason: the *Risikoüberschuss* passes at least 75 % (generations up to 2013) or 90 % (later
    generations) of the *Risikoergebnis* to the policyholders, products/kapitallebensversicherung/product-spec.md footnote 26
    """
    if int(tariff_generation()) <= int(param("risk_surplus_share_to_gen")):  # noqa: F821
        return float(param("risk_surplus_share_early"))              # noqa: F821
    return float(param("risk_surplus_share_late"))                   # noqa: F821


def risk_result_pp(k):
    """RR(k): the *Risikoergebnis* of policy year k per policy, in euros: the first-order death rate of
    the tariff less the best-estimate death rate, times the net sum at risk, both at the start of the year.

    ``(q_T(k) - q(k)) x max(0, SD - V^n(k))``, floored at zero, where ``q_T(k)`` is :func:`tariff_q_year` on
    the premium's bases, ``q(k)`` is :func:`mort_rate` of the year (the best estimate with the additive
    *Risikozuschlag*), ``SD`` is :func:`sum_death` and ``V^n(k)`` is the net reserve :func:`res_net_pp` on the
    reserve's bases, without Zillmer. The wedge between the two rates is the release of the margin the
    tariff carries (the *Sicherheitszuschlag* of :func:`mort_be_factor`) and the *Risikozuschlag* of the
    best estimate reduces it; a negative result is not credited (the base is floored).

    The annual rates and the start-of-year reserve are the model's approximation, one value per policy year.
    Only read where :func:`risk_surplus_active` holds.

    Override reason: the risk surplus of generations 1942 to 2013 and later credits a share of the
    *Risikoergebnis*, products/kapitallebensversicherung/product-spec.md footnote 26
    """
    q_tariff = tariff_q_year(k, "prem")                              # noqa: F821
    q_best = mort_rate(12 * k)                                       # noqa: F821
    at_risk = max(0.0, sum_death() + (dyn_sum_pp(k) + topup_sum_pp(k) + nv_sum_pp(k)) * death_ratio() - res_net_pp(k, "res"))   # noqa: F821
    return max(0.0, q_tariff - q_best) * at_risk


def risk_surplus_from_year():
    """The first **contractual, 1-based** policy year in which the risk surplus is credited,
    from the item ``risk_surplus_from_year``: 3 (the third policy year), common to all generations.

    Override reason: the risk surplus starts in the third policy year, for every generation,
    products/kapitallebensversicherung/param_tariff_type.csv
    """
    return int(param("risk_surplus_from_year"))                      # noqa: F821


def risk_surplus_active(k):
    """Whether a risk surplus is credited for policy year k: the contract is on a *laufender Beitrag*
    (``prem_term_m`` is not 12, so an *Einmalbeitrag* never qualifies), the year is the risk surplus's
    first year or later, and a premium is charged in the year (:func:`prem_pp` is positive, which is
    false after the *Beitragszahlungsdauer* and in a *beitragsfreie* year). A contract on two lives
    (:func:`joint_life`) is not credited: :func:`risk_result_pp` reads the first life's rates only.

    The credit is therefore struck on the premium-paying years only, as the decision of 2026-11-26
    states it: a *Beitragsfreistellung* stops it.
    """
    return (prem_term_m() != 12                                      # noqa: F821
            and not joint_life()                                     # noqa: F821
            and policy_year_y(k) >= risk_surplus_from_year()         # noqa: F821
            and prem_pp(k) > 0.0)                                    # noqa: F821


def surplus_risk_rate(k):
    """The rate of the risk surplus of policy year k: :func:`risk_surplus_share` (75 % or 90 %) where
    :func:`risk_surplus_active` holds, else 0.

    Replaces the core's neutral rate. The rate is the share of the *Risikoergebnis* the policyholders
    receive, a factor of the stream's rate as the core's floors and shares are, and the base is the
    result itself, :func:`surplus_risk_base_pp`, so the risk surplus of the year is the share times the
    result per policy; it enters :func:`surplus_credit_pp` through :func:`surplus_total_pp` and is applied
    by the year's *Überschussverwendung* like the interest surplus.

    Override reason: the risk surplus credits 75 % of the *Risikoergebnis* up to generation 2013 and 90 %
    from later generations, products/kapitallebensversicherung/product-spec.md footnote 26
    """
    return risk_surplus_share() if risk_surplus_active(k) else 0.0  # noqa: F821


def surplus_risk_base_pp(k):
    """The base of the risk surplus of policy year k: the *Risikoergebnis* :func:`risk_result_pp` per policy,
    times the premium-paying share ``1 - pu_share(k)``, where :func:`risk_surplus_active` holds, else 0.

    The result is floored at zero by :func:`risk_result_pp`, so a negative result is not credited.

    Override reason: the base of the risk surplus is the *Risikoergebnis* of the year, the wedge between the
    tariff's and the best estimate's death rate on the net sum at risk, products/kapitallebensversicherung/technical-notes.md, "The risk surplus on the Risikoergebnis"
    """
    return risk_result_pp(k) * (1.0 - pu_share(k)) if risk_surplus_active(k) else 0.0  # noqa: F821


def base_surplus_ssum_rate():
    """The *Grundüberschuss* of a year as a share of the *Versicherungssumme*, from the item
    ``base_surplus_ssum_rate``: 0.001 (1 ‰) for generations 1942, 1967 and 1987, 0 elsewhere.

    Override reason: generations 1942, 1967 and 1987 credit a basic surplus of 1 ‰ of the
    Versicherungssumme per year from the third policy year on, products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("base_surplus_ssum_rate"))                    # noqa: F821


def base_surplus_from_year():
    """The first **contractual, 1-based** policy year in which the *Grundüberschuss* is credited,
    from the item ``base_surplus_from_year``: 3 (the third policy year), common to all generations.

    Override reason: the basic surplus of generations 1942, 1967 and 1987 starts in the third
    policy year, products/kapitallebensversicherung/param_tariff_type.csv
    """
    return int(param("base_surplus_from_year"))                      # noqa: F821


def base_surplus_active(k):
    """Whether a *Grundüberschuss* is credited for policy year k: the rate is above 0, the contract
    is on a *laufender Beitrag* (``prem_term_m`` is not 12, so an *Einmalbeitrag* never qualifies),
    the year is the item's first year or later, and a premium is charged in the year
    (:func:`prem_pp` is positive, which is false after the *Beitragszahlungsdauer* and in a
    *beitragsfreie* year).

    The same gate as :func:`risk_surplus_active`: a *Beitragsfreistellung* stops the credit.
    """
    return (base_surplus_ssum_rate() > 0.0                           # noqa: F821
            and prem_term_m() != 12                                  # noqa: F821
            and policy_year_y(k) >= base_surplus_from_year()         # noqa: F821
            and prem_pp(k) > 0.0)                                    # noqa: F821


def base_surplus_pp(k):
    """The *Grundüberschuss* of policy year k per policy, in euros: ``base_surplus_ssum_rate()``
    times the *Versicherungssumme* :func:`sum_assured` where :func:`base_surplus_active` holds, else 0.

    A flat amount on the sum insured, not a rate on the reserve, so it does not move with the
    *Deckungskapital* and needs no ``max`` guard. It is added to the year's surplus in
    :func:`surplus_credit_pp`, and so is applied by the contract's *Überschussverwendung* like the
    interest and the risk surplus, and it appears in the ledgers :func:`check_surplus_roll_fwd` reads.
    It does not enter :func:`term_bonus_pp`, and the guaranteed reserve is not touched.

    Override reason: generations 1942, 1967 and 1987 credit a basic surplus of 1 ‰ of the
    Versicherungssumme per year, products/kapitallebensversicherung/technical-notes.md, "The basic surplus of generations 1942, 1967 and 1987"
    """
    return base_surplus_ssum_rate() * (1.0 - pu_share(k)) * sum_assured_pause() if base_surplus_active(k) else 0.0  # noqa: F821


def surplus_wait_years():
    """The *Wartezeit* of the *Überschussbeteiligung* in whole policy years, from the item ``surplus_wait_years``
    of the product's tables: 2 for the tariff ``vl`` (``param_keyed.csv``), 0 for every other tariff.

    A *Kollektivtarif* (:func:`is_kollektiv`) has no Wartezeit whatever its tariff, so the item is read as 0 there.

    Override reason: the tariff vl credits its surplus only after two policy years, and the group tariff has no
    Wartezeit, products/kapitallebensversicherung/product-spec.md, footnote 109
    """
    if is_kollektiv():                                               # noqa: F821
        return 0
    return int(param("surplus_wait_years"))                          # noqa: F821


def surplus_waiting(k):
    """Whether policy year k lies in the *Wartezeit* of the surplus: the contractual policy year, :func:`policy_year_y`,
    is no later than :func:`surplus_wait_years`. In such a year no surplus is declared (:func:`surplus_credit_pp` is
    zero) and no *Schlussüberschussanteil* accrues for it (:func:`term_bonus_pp`). Always False where the item is 0,
    since every policy year is at least the first.

    Override reason: the surplus of the tariff vl starts in its third policy year,
    products/kapitallebensversicherung/product-spec.md, footnote 109
    """
    return policy_year_y(k) <= surplus_wait_years()                  # noqa: F821


def surplus_credit_pp(k):
    """C(k): the surplus allocated to the contract for policy year k, per policy.

    Zero in the *Wartezeit* of the surplus, :func:`surplus_waiting` (the tariff vl, footnote 109); the rest of this
    paragraph describes the year after the Wartezeit.

    The core's :func:`surplus_total_pp`, the interest, the risk and the cost surplus of the
    year, plus the *Grundüberschuss* :func:`base_surplus_pp` of generations 1942, 1967 and 1987;
    the interest surplus is ``zins_ueberschuss_rate(k) * surplus_base_pp(k)``, the risk
    surplus is :func:`surplus_risk_rate` times :func:`surplus_risk_base_pp` (the share of 75 % or 90 %
    of the *Risikoergebnis* :func:`risk_result_pp`, from the third policy year while the premium is paid),
    the basic surplus is 1 ‰ of the Versicherungssumme on the same gate, the cost surplus is 0, and the
    surplus of the riders is :func:`rider_surplus_pp` (product-spec.md footnote 97), which is 0 on every shipped point.
    Zero before the frame opens - a
    defensive floor only: no cells reads it there, because :func:`prem_rebate_pp` returns zero
    in the first projected year instead of reaching for a predecessor outside the frame.

    The declared surplus is the sum above less the *Direktgutschrift* :func:`surplus_direct_pp` of the
    year, a quarter of the interest surplus, which is paid out at once and so is not allocated to the
    *Überschussverwendung* (footnote 112). What it is applied *to* is decided by :func:`surplus_use`,
    not here: this cells is the amount allocated, and the three systems differ in what they do with it.

    Override reason: a quarter of the interest surplus is credited directly in the year it is declared,
    so the rest alone is allocated, products/kapitallebensversicherung/product-spec.md, footnote 112
    """
    if k < k_start():
        return 0.0
    if surplus_waiting(k):                                           # noqa: F821
        return 0.0
    return (surplus_total_pp(k) + base_surplus_pp(k) + rider_surplus_pp(k)  # noqa: F821
            - surplus_direct_pp(k))                                  # noqa: F821


def direct_credit_share():
    """The share of the interest surplus credited *Direktgutschrift*, from the item ``direct_credit_share``
    of *param_tariff_type.csv*: 0.25, a quarter, for every generation.

    Override reason: a quarter of the interest surplus is credited directly in the year it is declared,
    products/kapitallebensversicherung/product-spec.md, footnote 112
    """
    return float(param("direct_credit_share"))                       # noqa: F821


def surplus_direct_pp(k):
    """D(k): the *Direktgutschrift* of policy year k per policy, in euros: :func:`direct_credit_share` times the
    interest surplus :func:`surplus_int_pp` of the year, where the year's surplus is declared, that is not in the
    *Wartezeit* of :func:`surplus_waiting` and not before the frame opens; zero otherwise.

    The interest surplus only: the risk, basic and rider surplus stay in the allocated part. The amount is paid
    out at the anniversary that closes the year (:func:`direct_paid_pp`), so it is in no balance and earns no
    interest, and it is not in the *Schlussüberschussanteil*, which is struck on the reserve and not on the surplus.
    No premium is charged on it and the reserves and the premium equivalence do not move, as with the
    *Barauszahlung*.

    Override reason: a quarter of the interest surplus is credited directly in the year it is declared,
    products/kapitallebensversicherung/product-spec.md, footnote 112
    """
    if k < k_start() or surplus_waiting(k):                          # noqa: F821
        return 0.0
    share = direct_credit_share()                                    # noqa: F821
    if share <= 0.0:
        return 0.0
    return share * surplus_int_pp(k)                                 # noqa: F821


def term_bonus_ssum_rate():
    """The accrual of the *Schlussüberschussanteil* per completed policy year, as a share of the
    *Versicherungssumme*, from the item ``term_bonus_ssum_rate``: 0.003 (3 ‰) for generations
    1942, 1967 and 1987, 0 elsewhere.

    0 means the rate on the *Deckungskapital*, :func:`term_rate`, which every other generation
    keeps; any value above 0 replaces that rule for the point (see :func:`term_bonus_pp`).

    Override reason: generations 1942, 1967 and 1987 accrue the Schlussüberschussanteil at 3 ‰ of
    the Versicherungssumme per completed policy year instead of the rate on the Deckungskapital,
    products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("term_bonus_ssum_rate"))                      # noqa: F821


def term_bonus_pp(k):
    """S(k): the accrued *Schlussüberschussanteil* at the start of policy year k, per policy.

    ``S(k+1) = S(k) + term_rate(k) * surplus_base_pp(k)``, opening at :func:`term_bonus_pp_init`
    at ``k_start()``, zero on new business.  For a point whose :func:`term_bonus_ssum_rate` is
    above zero (generations 1942, 1967 and 1987, decision of 2026-11-26) the accrual of each
    completed policy year is that rate times the *Versicherungssumme* instead:
    ``S(k+1) = S(k) + term_bonus_ssum_rate() * sum_assured()``, 3 ‰ a year, and the
    *Deckungskapital* plays no part in it.  The Versicherungssumme is the contractual sum, which
    stays the base after a *Beitragsfreistellung* [std].  No accrual is made for a policy year in the
    *Wartezeit* of the surplus, :func:`surplus_waiting` (the tariff vl, footnote 109), so the share stays
    at its value of the Wartezeit's end.  It is paid at the *Ablauf* and on death
    and on surrender, in the share :func:`term_bonus_pay_share` (footnote 111), which the balance itself does
    not carry: this function is the accrued balance. It accrues but never
    compounds: no source describes interest on an accrued terminal share.
    """
    if k <= k_start():
        return term_bonus_pp_init()
    if surplus_waiting(k - 1):                                       # noqa: F821
        return term_bonus_pp(k - 1)
    if term_bonus_ssum_rate() > 0.0:
        return term_bonus_pp(k - 1) + term_bonus_ssum_rate() * sum_assured_pause()  # noqa: F821
    return term_bonus_pp(k - 1) + term_rate(k - 1) * surplus_base_pp(k - 1)


def av_sur_pp(k):
    """U(k): the *Überschussguthaben* per policy at the start of policy year k, in euros.

    The *verzinsliche Ansammlung* balance: it receives declared surplus and **never premium**.
    There is no unit fund and no policyholder account fed by contributions in this product, so
    the house vocabulary's ``prem_to_av_pp`` has no counterpart here and is not published.

    **Named ``av_sur_*`` and not ``av_*``.**  Across delib ``av_pp`` / ``av_pp_at`` / ``av`` /
    ``av_at`` is the *principal* account balance — the *Deckungskapital* on ``RV_DE_S``,
    ``Index_DE_S`` and ``Basis_DE_S``, the *Fondsguthaben* on ``FRV_DE_S`` — and ``av_sur_*``
    is the *verzinsliche Ansammlung* side account beside it, which is ``RV_DE_S``'s spelling
    on the one model that carries both.  This product's principal balance is a **reserve**
    rather than an account and is published as ``res_pp`` / ``res_zill_pp``, so ``KLV_DE_S``
    publishes the ``av_sur_*`` half of the pair and no ``av_pp``.

    It is explicitly **not** part of the *Deckungsrückstellung*: § 341f HGB forms that
    provision *excluding verzinslich angesammelte Überschussanteile*.
    """
    return pool_value_pp("old", k) + pool_value_pp("new", k)


def pool_form(pool):
    """The form of a balance pool: ``"old"`` the pool of the *Überschussguthaben* accumulated under the
    model point's :func:`surplus_use`, which it keeps after the switch; ``"new"`` the pool of the
    surplus declared under :func:`surplus_use_next` from the switch on. ``"none"`` for the new pool
    where no switch acts, so that the column is not read there.

    Override reason: the balance is kept in the form it was accumulated in, so the switch of the use
    opens a second pool and leaves the first one as it was,
    products/kapitallebensversicherung/product-spec.md, footnote 71
    """
    if pool == "old":
        return surplus_use()                                         # noqa: F821
    if not surplus_switch_acts():                                    # noqa: F821
        return "none"
    return surplus_use_next()                                        # noqa: F821


def pool_credit_pp(pool, k):
    """The declared surplus of policy year k that the pool takes, per policy, in euros: :func:`surplus_credit_pp`
    where the pool is the one in force for year k (the old pool before the switch, the new from it),
    and its form accumulates (``ansammlung``, ``dauerabkuerzung``, ``fonds``, ``erlebensbonus``); zero otherwise.

    Override reason: the declared surplus goes to the pool of the use that declares it,
    products/kapitallebensversicherung/product-spec.md, footnote 71
    """
    if (pool == "new") != surplus_switched(k):                       # noqa: F821
        return 0.0
    if pool_form(pool) not in ("ansammlung", "dauerabkuerzung", "fonds", "erlebensbonus"):
        return 0.0
    return surplus_credit_pp(k)                                      # noqa: F821


def pool_rate(pool, k):
    """The rate at which the pool's balance grows before the year's credit: :func:`fund_growth_rate`
    where the form is ``fonds``, :func:`ans_rate` otherwise, and zero where no pool is held.
    """
    form = pool_form(pool)
    if form == "none":
        return 0.0
    if form == "fonds":
        return fund_growth_rate()                                    # noqa: F821
    return ans_rate(k)                                               # noqa: F821


def pool_units_pp(pool, k):
    """The fund units of the pool per policy at the start of policy year k, under the form ``fonds``.

    The opening units are ``surplus_units_init`` in the old pool when its form is ``fonds`` and zero
    otherwise; ``U(k + 1) = U(k) + C_P(k) / P(k + 1)``, the credit of the pool in year k buying units
    at the unit price of the following year (:func:`pool_credit_pp`). The opening balance
    ``av_sur_pp_init`` is not a fund holding and must be zero under ``fonds``; a value other than
    zero raises a ``ValueError``.

    Override reason: the surplus is held as fund units, bought at the unit price of the year,
    products/kapitallebensversicherung/product-spec.md, footnote 68
    """
    if k <= k_start():                                               # noqa: F821
        if pool == "old" and pool_form("old") == "fonds":            # noqa: F821
            if av_sur_pp_init() != 0.0:                              # noqa: F821
                raise ValueError("av_sur_pp_init must be zero under fonds")
            return float(model_point()["surplus_units_init"])        # noqa: F821
        return 0.0
    return (pool_units_pp(pool, k - 1)
            + pool_credit_pp(pool, k - 1) / fund_unit_price(k))      # noqa: F821


def pool_value_pp(pool, k):
    """The balance of the pool per policy at the start of policy year k, in euros.

    Under the form ``fonds`` the units of :func:`pool_units_pp` at :func:`fund_unit_price`. Under the
    other forms the old pool opens at :func:`av_sur_pp_init` and the new one at zero, and then
    accumulates as :func:`pool_at_pp` gives it at ``AFT_CREDIT`` of the year before. Zero where no
    pool is held.
    """
    form = pool_form(pool)
    if form == "none":
        return 0.0
    if form == "fonds":
        return pool_units_pp(pool, k) * fund_unit_price(k)           # noqa: F821
    if k <= k_start():                                               # noqa: F821
        return av_sur_pp_init() if pool == "old" else 0.0            # noqa: F821
    return pool_at_pp(pool, k - 1, "AFT_CREDIT")


def pool_at_pp(pool, k, timing):
    """The balance of one pool at a point inside policy year k, with the timings of :func:`av_sur_pp_at`:
    ``pool_value_pp(pool, k)``; that times ``1 + pool_rate``; and that after the year's credit of the pool.
    """
    if timing == "BEF_INT":
        return pool_value_pp(pool, k)                                # noqa: F821
    if timing == "AFT_INT":
        return pool_value_pp(pool, k) * (1.0 + pool_rate(pool, k))   # noqa: F821
    if timing == "AFT_CREDIT":
        return pool_at_pp(pool, k, "AFT_INT") + pool_credit_pp(pool, k)  # noqa: F821
    raise ValueError("invalid timing")


def av_sur_pp_at(k, timing):
    """The *Überschussguthaben* per policy at a point inside policy year k.

    ``"BEF_INT"``
        the opening balance, ``av_sur_pp(k)``.

    ``"AFT_INT"``
        after the year's *Ansammlungszins*, ``av_sur_pp(k) * (1 + accum_rate(k))``, the
        *Ansammlungszins* under ``ansammlung`` and the fund's growth under ``fonds``.  The
        balance earns its own interest whatever the current *Überschussverwendung* is.

    ``"AFT_CREDIT"``
        after this year's declared surplus has been added, which happens under ``ansammlung``,
        under ``dauerabkuerzung``, under ``fonds`` and under ``erlebensbonus``, the systems that
        accumulate.  This is the closing balance ``av_sur_pp(k + 1)``, and it is what a death,
        maturity or surrender at the end of year k is paid on top of the guaranteed benefit, save
        that under ``erlebensbonus`` a death pays none of it (:func:`death_surplus_pp`).
    """
    if timing == "BEF_INT":
        return av_sur_pp(k)
    if timing == "AFT_INT":
        return pool_at_pp("old", k, "AFT_INT") + pool_at_pp("new", k, "AFT_INT")  # noqa: F821
    if timing == "AFT_CREDIT":
        return pool_at_pp("old", k, "AFT_CREDIT") + pool_at_pp("new", k, "AFT_CREDIT")  # noqa: F821
    raise ValueError("invalid timing")


def av_sur(k):
    """The *Überschussguthaben* of the whole model point at the start of year k, in euros.

    ``av_sur_pp(k) * pols_if(12 * k)``: the per-policy balance weighted by the in-force count
    **at the anniversary opening policy year k**, which is the quantity a portfolio roll-up
    consumes.  The balance is an annual one and so is the weight; a mid-year in-force count
    would pair a start-of-year balance with a population that has already decremented.
    """
    return av_sur_pp(k) * pols_if(12 * k)


def av_sur_at(k, timing):
    """The aggregate *Überschussguthaben* at a point inside policy year k.

    ``av_sur_pp_at(k, timing) * pols_if(12 * k)``, on the in-force at the anniversary opening
    policy year k.  The timings are :func:`av_sur_pp_at`'s.
    """
    return av_sur_pp_at(k, timing) * pols_if(12 * k)


# --- Anlage in Fondsanteilen -----------------------------------------------

def fund_growth_rate():
    """The *Wertzuwachs* of the fund units of the surplus, per policy year, as a share: the item
    ``fund_growth_rate`` of ``param_tariff_type.csv``, 0.04 (4 % a year) for every generation.

    It takes the place of :func:`ans_rate` under ``fonds`` only, in :func:`accum_rate`.

    Override reason: the fund holding of the surplus grows at a fixed rate per year,
    products/kapitallebensversicherung/product-spec.md, footnote 68
    """
    return float(param("fund_growth_rate"))                          # noqa: F821


def accum_rate(k):
    """The rate at which the surplus balance of policy year k grows before this year's credit:
    :func:`fund_growth_rate` under ``fonds``, :func:`ans_rate` under every other system.

    Override reason: under ``fonds`` the balance is a fund holding and grows at the fund's rate,
    products/kapitallebensversicherung/product-spec.md, footnote 68
    """
    return pool_rate("old", k)                                       # noqa: F821


def fund_unit_price(k):
    """P(k): the price of a fund unit at the start of policy year k, in euros.

    ``unit_price_init`` at ``k_start()``, grown by :func:`fund_growth_rate` a year:
    ``P(k) = unit_price_init * (1 + g) ** (k - k_start())``.  The units bought with the surplus
    of year k - 1 are bought at this price, since the surplus is declared at the close of that year.

    Override reason: the unit price of the surplus fund is the model point's ``unit_price_init``
    grown at the fund's rate, products/kapitallebensversicherung/product-spec.md, footnote 68
    """
    return (float(model_point()["unit_price_init"])                   # noqa: F821
            * (1.0 + fund_growth_rate()) ** (k - k_start()))         # noqa: F821


def fund_units_pp(k):
    """U(k): the fund units per policy that stem from surplus at the start of policy year k.

    ``U(k_start()) = surplus_units_init``; ``U(k + 1) = U(k) + C(k) / P(k + 1)``, the declared
    surplus of year k buying units at the unit price of the following year.  Under ``fonds``
    the *Überschussguthaben* is ``U(k) * P(k)`` (:func:`av_sur_pp`), so its opening value is
    ``surplus_units_init * unit_price_init``, the *Bestand*.  The opening balance ``av_sur_pp_init``
    is not a fund holding and must be zero under ``fonds``; a value other than zero raises a
    ``ValueError``.

    Override reason: the surplus is held as fund units, bought at the unit price of the year,
    products/kapitallebensversicherung/product-spec.md, footnote 68
    """
    return pool_units_pp("old", k)                                   # noqa: F821


# --- Bonus mit eigenen Grundlagen ------------------------------------------

def bonus_basis_generation():
    """The tariff generation on whose basis the bonus sum and its own reserve are priced, as text:
    ``"2025"``, whatever generation the contract was concluded under.

    Literal, as :func:`increase_generation` gives ``"2025"`` for ``current``; it is not a parameter,
    products/kapitallebensversicherung/product-spec.md, footnote 70
    """
    return "2025"


def bonus_basis_rate():
    """i_B: the *Rechnungszins* of the bonus basis, the *Höchstrechnungszins* of generation
    :func:`bonus_basis_generation` from *deckrv_table.csv*, 1,00 % a year.

    Read from the generation's row and not from the contract's :func:`rechnungszins`, so a contract
    concluded at a higher rate has its bonus sum priced at the 2025 rate. The *Zinstreppe* does not
    reach the bonus basis, products/kapitallebensversicherung/product-spec.md, footnote 70
    """
    return float(data.deckrv_table_dict()["hoechstrechnungszins"][int(bonus_basis_generation())])   # noqa: F821


def bonus_mort_rate_at_age(x):
    """q_B(x): the first-order death rate of the bonus basis at attained age x, generation 2025.

    The table of the life's smoker status as :func:`mort_table_access` gives it from generation
    2008 on (the item ``mort_r_table`` for a smoker, ``mort_nr_table`` for a non-smoker, otherwise
    ``mort_table``), at the age shift :func:`rating_age_shift` and factor 1, and the unisex blend
    of the two sexes, since generation 2025 prices unisex and carries no female discount. The base
    is the tariff table, without the best-estimate factor of :func:`mort_be_factor`.
    """
    shift = rating_age_shift()                                       # noqa: F821
    status = smoker_key()                                            # noqa: F821
    if status == "R":
        table = param("mort_r_table")                                # noqa: F821
    elif status == "N":
        table = param("mort_nr_table")                               # noqa: F821
    else:
        table = mort_table_name()                                    # noqa: F821
    q_m = mort_rate_table_of(table, "M", x, shift, 1.0)              # noqa: F821
    q_f = mort_rate_table_of(table, "F", x, shift, 1.0)              # noqa: F821
    return unisex_blend(q_m, q_f)                                    # noqa: F821


def pv_bonus_basis(k):
    """The first-order present value of the bonus sum's benefits at the start of policy year k on
    the bonus basis: the analogue of :func:`pv_benefit_fut` on :func:`bonus_basis_rate` and
    :func:`bonus_mort_rate_at_age`, with the *Risikozuschlag* on the death leg only, ``sum_death()``
    on death and ``sum_assured()`` at maturity, ``sum_assured()`` itself at the end of the term.
    """
    rem = policy_term() - k                                          # noqa: F821
    if rem < 0:
        return 0.0
    if rem == 0:
        return sum_assured()                                         # noqa: F821
    i = bonus_basis_rate()
    death = 0.0
    p = 1.0
    for j in range(rem):
        q = bonus_q_year(k + j)
        death += (1.0 + i) ** -(j + 1) * p * rating_factor() * q     # noqa: F821
        p *= 1.0 - q
    return sum_death() * death + sum_assured() * (1.0 + i) ** -rem * p   # noqa: F821


def bonus_pu_single_prem(k):
    """The first-order single premium at the start of policy year k for one unit of bonus sum, on the
    bonus basis: ``pv_bonus_basis(k) / sum_assured()``. It is the price at which :func:`bonus_si_pp`
    buys bonus sum insured under the *Bonussystem*, and it is 1 at ``k = proj_len_y()``.
    """
    return pv_bonus_basis(k) / sum_assured()                         # noqa: F821


def bonus_res_pp_init():
    """The reserve of the bonus sum per policy at ``t_start()``, in euros: the column
    ``bonus_res_pp_init``. Zero on every point that opens at issue.
    """
    return float(model_point()["bonus_res_pp_init"])                 # noqa: F821


def bonus_res_pp(k):
    """BR(k): the reserve of the bonus sum per policy at the start of policy year k, in euros.

    ``BR(k_start) = bonus_res_pp_init()`` and ``BR(k + 1) = BR(k) * (1 + i_B)`` with
    :func:`bonus_basis_rate`. It accrues interest on the bonus basis and nothing else: no premium,
    no decrement and no death benefit are charged to it. The surplus declared on it is the
    contract's surplus under its *Überschussverwendung*, like all surplus, and it enters the surplus
    base only through :func:`surplus_base_pp`, products/kapitallebensversicherung/product-spec.md, footnote 70
    """
    if k <= k_start():                                               # noqa: F821
        return bonus_res_pp_init()
    return bonus_res_pp(k - 1) * (1.0 + bonus_basis_rate())


def bonus_si_pp(k):
    """Z(k): the bonus sum insured bought out of surplus, per policy, at the start of year k.

    ``Z(k+1) = Z(k) + surplus_credit_pp(k) / bonus_pu_single_prem(k+1)`` under the *Bonussystem*,
    and frozen at :func:`bonus_si_init` under the other two systems. The price is on the bonus
    basis of generation 2025, :func:`bonus_pu_single_prem`, not on the contract's own basis.

    The bonus sum is **paid-up insurance**: it raises the death benefit immediately by its
    full face amount, which is why the *Bonussystem* pays more on an early death. Its own reserve
    :func:`bonus_res_pp` accumulates at :func:`bonus_basis_rate`, and the surplus is declared on it
    as on the guaranteed reserve.
    """
    if k <= k_start():
        return bonus_si_init()
    add = (surplus_credit_pp(k - 1) / bonus_pu_single_prem(k)
           if surplus_use_of(k - 1) == "bonus" else 0.0)            # noqa: F821
    return bonus_si_pp(k - 1) + add


def prem_rebate_pp(k):
    """The *Beitragsverrechnung* offset applied to the year-k *Zahlbeitrag*, per policy.

    ``min(prem_pp(k), surplus_credit_pp(k - 1))`` under ``beitragsverrechnung`` and
    zero otherwise: **last** year's declared surplus reduces **this** year's premium, floored
    at zero so that a surplus larger than the premium never becomes a payment to the
    policyholder.  In the first projected year there is no last year, so the offset is zero
    outright rather than reaching for a predecessor outside the frame.

    What it reduces is a *Zahlbeitrag*, not a *Bruttobeitrag*: the tariff premium is unchanged
    and the offset is a **discretionary** rebate the insurer may withdraw without invoking
    § 163 VVG at all.  That is why the renewal commission is charged on
    :func:`prem_pp` and not on :func:`prem_paid_pp`.
    """
    if k <= k_start():
        return 0.0
    if surplus_use_of(k - 1) != "beitragsverrechnung":               # noqa: F821
        return 0.0
    return min(prem_pp(k), surplus_credit_pp(k - 1))


def surplus_paid_pp(t):
    """The *Barauszahlung* per policy paid at the end of month t, in euros.

    Under ``bar`` the surplus declared for policy year k, :func:`surplus_credit_pp` at ``k``, is
    paid out in cash at the anniversary that closes that year, the month ``t`` with
    ``is_anniv(t)`` and ``duration(t) = k``.  Nothing is held back: no *Überschussguthaben*
    (:func:`av_sur_pp` stays at its opening value, which must be zero), no bonus sum insured and
    no premium offset are built, so the surplus enters no death, maturity or surrender benefit
    and no expense on the balance.  Zero in every other month and under every other system.

    The payout is a partial payment of the contract (*Teilauszahlung*, the core's
    ``claims_partial``), not a claim, and it does not touch the reserve or the premium
    equivalence, since the declared surplus enters neither (decision of 2026-11-27,
    product-spec.md footnote 65).

    Override reason: the *Barauszahlung* is a cash payment of the declared surplus at the
    anniversary, which the core's ``claims_partial`` cell publishes for a product,
    products/kapitallebensversicherung/product-spec.md, footnote 65
    """
    if not is_anniv(t):                                              # noqa: F821
        return 0.0
    if surplus_use_of(duration(t)) != "bar":                         # noqa: F821
        return 0.0
    return surplus_credit_pp(duration(t))                            # noqa: F821


def direct_paid_pp(t):
    """The *Direktgutschrift* paid per policy at the end of month t, in euros.

    :func:`surplus_direct_pp` of the policy year k at the anniversary that closes it: the month t with
    ``is_anniv(t)`` and ``duration(t) = k``, the same month as the *Barauszahlung* and the allocation of the
    year's surplus. Zero in every other month and where the year declares no interest surplus. It is paid
    whatever the *Überschussverwendung*, and it is not held: no balance, no bonus sum and no premium offset is
    built from it, so it enters no death, maturity or surrender benefit later on.

    It is a partial payment of the contract, a *Teilauszahlung* like the *Barauszahlung*, and it enters
    :func:`claims_partial` (product-spec.md footnote 112).

    Override reason: a quarter of the interest surplus is paid out at once at the anniversary that closes its year,
    products/kapitallebensversicherung/product-spec.md, footnote 112
    """
    if not is_anniv(t):                                              # noqa: F821
        return 0.0
    return surplus_direct_pp(duration(t))                            # noqa: F821


def claims_partial(t):
    """The partial payouts of month t: the *Barauszahlung* of :func:`surplus_paid_pp` and the *Direktgutschrift*
    of :func:`direct_paid_pp`, on the contracts in force at the start of the month, :func:`pols_if`; zero except
    under ``bar`` or in an anniversary month. Plus the part payment of the sum insured under a part-payment plan, :func:`teil_part_at`
    times :func:`sum_insured_pp`, on the policies that survive the month's deaths and lapses, as the
    *Ablaufleistung* is weighted in :func:`pols_maturity` (product-spec.md footnote 75). Plus the *Entnahme* of
    :func:`wd_pp` on the contracts in force at the start of the month, :func:`pols_if` (footnote 123).

    Override reason: the *Barauszahlung* of the declared surplus and the *Direktgutschrift* of a quarter of the
    interest surplus are partial payouts of the contract, which the core's ``claims_partial`` cell carries for a product that pays one
    (docs/core.md, "The cash flows"), products/kapitallebensversicherung/technical-notes.md,
    "The cash payout of surplus (Barauszahlung)" and "The Direktgutschrift"
    """
    return (surplus_paid_pp(t) * pols_if(t)                          # noqa: F821
            + direct_paid_pp(t) * pols_if(t)                         # noqa: F821
            + teil_part_at(t) * sum_insured_pp(duration(t))          # noqa: F821
            * pols_if_at(t, "AFT_DEATH") * (1.0 - lapse_rate_mth(t))  # noqa: F821
            + wd_pp(t) * pols_if(t))                                 # noqa: F821


# --- the Entnahme (partial withdrawal, wd_m and wd_amount; product-spec.md footnote 123) ---

def wd_amount():
    """The *Entnahme* per policy, in euros, from the model point's column ``wd_amount``: paid at the start of the
    policy year its month ``wd_m`` opens (:func:`wd_year`), out of the *Deckungskapital*; 0 on every shipped point.

    A negative value raises a ``ValueError``.

    Override reason: the product's read cell of the column gives the value the core's gives and
    refuses a negative one, docs/core.md, "The agreed events"
    """
    v = float(model_point()["wd_amount"])                            # noqa: F821
    if v < 0.0:
        raise ValueError("invalid wd_amount")
    return v


def wd_year():
    """The 0-based policy year k_W at whose start the *Entnahme* is paid; -1 where none.

    Set where ``wd_m`` is above 0, ``wd_amount`` is above 0 and the withdrawal is set and not past
    (:func:`event_acts`). The payment falls at the start of a policy year, so ``wd_m - 1`` must be a multiple of 12
    (``ValueError`` otherwise, **[std]**, as for :func:`topup_benefit_year`). The year must lie inside the policy term
    (``ValueError`` otherwise), and the contract must carry no *Beitragsfreistellung* election and no reinstatement
    (``ValueError``; these combinations are not built). A withdrawal before the valuation date is no withdrawal.
    """
    if wd_m() <= 0 or wd_amount() <= 0.0:                            # noqa: F821
        return -1
    if not event_acts(wd_m()):                                       # noqa: F821
        return -1
    m = wd_m()                                                       # noqa: F821
    if (m - 1) % 12 != 0:
        raise ValueError("withdrawal needs the withdrawal on an anniversary: wd_m - 1 divisible by 12")
    kw = (m - 1) // 12
    if kw >= policy_term():                                          # noqa: F821
        raise ValueError("withdrawal after the policy term: no term left to pay it from")
    if bfz_year() > 0 or reinstate_m() > 0:                          # noqa: F821
        raise ValueError("withdrawal is not built beside a Beitragsfreistellung or a reinstatement")
    return kw


def wd_share():
    """The share of the contract that remains after the *Entnahme*, from the policy year k_W on; 1 where no
    withdrawal is paid.

    With ``V`` the *Deckungskapital* per policy at the start of k_W before the payment, :func:`res_base_pp` at
    ``k_W`` on the purpose ``res``, the share is ``1 - wd_amount() / V``. The payment is not made, the share is 1 and
    nothing changes, where ``V`` is not above ``wd_amount()`` (the reserve cannot pay it), or where the sum insured
    that stays, ``share x SI``, with ``SI`` the sum before the payment (:func:`sum_insured_base_pp` at ``k_W``), falls
    below ``wd_min_sum`` (2 500 EUR, footnote 123). A contract paid-up at ``k_W`` raises ``ValueError``.

    The share multiplies the sum, the premium and the reserve from ``k_W`` on (:func:`wd_factor`), so the reserve drops
    by the amount, which :func:`wd_close_pp` takes out of the closing reserve of the year before.
    """
    kw = wd_year()                                                   # noqa: F821
    if kw < 0:
        return 1.0
    if pu_share(kw) > 0.0:                                           # noqa: F821
        raise ValueError("withdrawal needs a premium-paying contract at its anniversary")
    amount = wd_amount()                                             # noqa: F821
    v = res_base_pp(kw, "res")                                       # noqa: F821
    if v <= 0.0 or amount >= v:
        return 1.0
    share = 1.0 - amount / v
    if share * sum_insured_base_pp(kw) < param("wd_min_sum"):       # noqa: F821
        return 1.0
    return share


def wd_factor(k):
    """The factor on the sum insured, the premium and the reserve of policy year k: :func:`wd_share` from the
    withdrawal year on, 1 before it and where no withdrawal is paid (product-spec.md footnote 123)."""
    kw = wd_year()                                                   # noqa: F821
    if kw < 0 or k < kw:
        return 1.0
    return wd_share()                                                # noqa: F821


def wd_paid():
    """Whether the *Entnahme* is paid in the frame: a withdrawal is set (:func:`wd_year` at or above 0) and its
    share is below 1 (:func:`wd_share`)."""
    return wd_year() >= 0 and wd_share() < 1.0                       # noqa: F821


def wd_pp(t):
    """The *Entnahme* per policy paid in month t, in euros: :func:`wd_amount` in the month :func:`event_falls`
    names (``wd_m``), where it is paid (:func:`wd_paid`); zero otherwise. It is a partial payout, carried in
    :func:`claims_partial` and, in the month before, as a flow of the monthly reserve in :func:`res_survival_pp`."""
    if not event_falls(wd_m(), t) or not wd_paid():                  # noqa: F821
        return 0.0
    return wd_amount()                                               # noqa: F821


def wd_close_pp(k):
    """The *Entnahme* taken out of the closing reserve of policy year k, per policy: :func:`wd_amount` at
    ``k = k_W - 1``, the year before the payment, where it is paid; zero otherwise. The closing value of
    :func:`res_pp_at` ``AFT_INT`` then stands on the reserve after the payment, as :func:`topup_close_pp` does
    for a top-up, so :func:`check_res_roll_fwd` closes at the junction."""
    if wd_year() < 0 or k != wd_year() - 1 or not wd_paid():         # noqa: F821
        return 0.0
    return wd_amount()                                               # noqa: F821


# --- Todesfallbonus --------------------------------------------------------

def death_bonus_rate():
    """The *Todesfallbonus* granted per declared policy year as a share of the *Versicherungssumme*:
    the model point's column ``risk_bonus_pct`` in per cent, divided by 100; 0 on every shipped point.

    A negative value raises a ``ValueError``.

    Override reason: the bonus on the risk benefit is a percentage of the sum insured,
    products/kapitallebensversicherung/product-spec.md, footnote 66
    """
    v = float(model_point()["risk_bonus_pct"])                       # noqa: F821
    if v < 0.0:
        raise ValueError("invalid risk_bonus_pct")
    return v / 100.0


def death_bonus_grant_pp(k):
    """G(k): the *Todesfallbonus* granted at the close of policy year k, per policy, in euros.

    Under ``todesfallbonus`` the surplus declared for the year, :func:`surplus_credit_pp` at ``k``,
    is not credited to a balance; it is converted into a death benefit of :func:`death_bonus_rate`
    times :func:`sum_assured_pause`, granted once in each policy year whose declared surplus is
    positive.  The grant does not depend on the size of the surplus beyond that gate: it is a fixed
    share of the sum, as the model point states it.  Zero before the frame opens and under every
    other system.

    Override reason: the *Todesfallbonus* is a death benefit granted per declared year, a share of
    the sum insured, products/kapitallebensversicherung/product-spec.md, footnote 66
    """
    if k < k_start():                                                # noqa: F821
        return 0.0
    if surplus_use_of(k) != "todesfallbonus":                        # noqa: F821
        return 0.0
    if surplus_credit_pp(k) <= 0.0:                                  # noqa: F821
        return 0.0
    return death_bonus_rate() * sum_assured_pause()                  # noqa: F821


def death_bonus_pp(k):
    """D(k): the *Todesfallbonus* per policy at the start of policy year k, in euros.

    ``D(k+1) = D(k) + G(k)``, opening at zero: the model point carries no opening value for it,
    so no shipped point starts with one.  It accrues without interest and is paid on death only,
    through :func:`benefit_full_pp`; it is not a reserve and not in the premium equivalence.

    Override reason: the granted death benefit accumulates per policy year without interest,
    products/kapitallebensversicherung/product-spec.md, footnote 66
    """
    if k <= k_start():                                               # noqa: F821
        return 0.0
    return death_bonus_pp(k - 1) + death_bonus_grant_pp(k - 1)       # noqa: F821


def death_bonus_close_pp(t):
    """The *Todesfallbonus* per policy standing at the end of month t, in euros.

    ``death_bonus_pp(duration(t) + 1)`` in an anniversary month and ``death_bonus_pp(duration(t))``
    otherwise, on the closing rule of :func:`bonus_si_close_pp`: the grant falls at the anniversary.
    """
    k = duration(t)                                                  # noqa: F821
    return death_bonus_pp(k + 1) if is_anniv(t) else death_bonus_pp(k)  # noqa: F821


# --- premium ---------------------------------------------------------------

def prem_pp(k):
    """The **annual** *Zahlbeitrag* charged per policy in policy year k, before any offset.

    ``prem_gross_level_pp() * prem_freq_load_mth(12 k)`` in a policy year whose first month
    :func:`prem_due` makes a premium payable **and** in which the premium flows, the core's
    ``prem_flows(12 k)``: the contract is not *beitragsfrei* nor in another state that
    stops the premium; zero otherwise.  ``m`` premiums fall in years ``k = 0 ... m - 1``, the
    0-based reading of "payable over the *Beitragszahlungsdauer*".  An annual amount:
    ``phi`` loads the year's *Bruttobeitrag* once, and what is collected in a month is
    :func:`prem_charged_inst_pp`.  In the first :func:`surcharge_years` policy years a makler
    contract adds the constant :func:`surcharge_pp` to it, unloaded by ``phi``.  The additive
    *Risikozuschlag* :func:`rating_prem_pp` is added the same way, in the years the rating holds.
    """
    if not prem_due(12 * k):
        return 0.0
    if not prem_flows(12 * k):                                       # noqa: F821
        return 0.0
    return prem_annual_charge_pp(k)


def prem_annual_charge_pp(k):
    """The annual *Zahlbeitrag* per policy of policy year k **before the state gate**: the amount
    :func:`prem_pp` charges where the premium flows, whatever the state of the contract.

    ``prem_gross_level_pp() * prem_freq_load_mth(12 k)``, the loading of the frequency in force at the
    first month of year k (:func:`prem_freq_changes`), the makler surcharge in the first
    :func:`surcharge_years` years, the *Risikozuschlag* :func:`rating_prem_pp`, times
    ``1 - pu_share(k)``. :func:`prem_owed_inst_pp` reads it for the instalments an arrears
    contract owes and does not pay.
    """
    premium = prem_level_pp(k) * prem_freq_load_mth(12 * k)          # noqa: F821
    if k < surcharge_years() and not reinstated(k):                  # noqa: F821
        premium += surcharge_pp()                                    # noqa: F821
    premium += rating_prem_pp(k)
    return premium * (1.0 - pu_share(k)) * wd_factor(k) * prem_adj_factor_k(k)  # noqa: F821


def prem_owed_inst_pp(t):
    """The premium instalment owed and **not collected** in month t by a contract in arrears, per
    policy, in euros; zero otherwise.

    Where :func:`prem_due` makes an instalment due in month t and the contract is in arrears
    (:func:`is_prem_arrears`), the instalment ``prem_annual_charge_pp(duration(t)) / instalments_mth(t)``
    is owed and accrues as arrears (:func:`arrears_accrued_pp`) instead of being collected. The
    amount is the charged instalment before the *Beitragsverrechnung* offset, which is a
    policyholder rebate on a premium that is paid, and so is not owed here (**[std]**).

    Override reason: the instalment that falls due in arrears is owed, not collected, and is set
    off at the exit, products/kapitallebensversicherung/product-spec.md, footnote 45
    """
    if not prem_due(t) or not is_prem_arrears(t):                    # noqa: F821
        return 0.0
    return prem_annual_charge_pp(duration(t)) / instalments_mth(t)   # noqa: F821


def prem_paid_pp(k):
    """The **annual** *Zahlbeitrag* actually paid per policy in year k, after the offset.

    ``prem_pp(k) - prem_rebate_pp(k)``.  It differs from :func:`prem_pp` only
    under ``beitragsverrechnung``, and the difference is a policyholder rebate rather than a
    price change - which is why the two are separate cells and why the commission reads the
    first of them.
    """
    return prem_pp(k) - prem_rebate_pp(k)


def prem_due(t):
    """Whether a premium instalment falls due at the **beginning** of month t.

    ``duration_mth(t) % prem_cycle_mth(t) == 0`` inside the *Beitragszahlungsdauer*,
    ``duration(t) < prem_term()``.  An annual payer is due in the first month of every
    paying policy year and nowhere else; a *monthly* payer is due in every month of one.
    This cell is the only source of a zero for the end of the premium term: the annual
    :func:`prem_pp` reads it at ``12 k``, the first month of its year, and no premium cell
    tests ``prem_term()`` itself.  A *Beitragsfreistellung* is no end of the term and
    stays in :func:`prem_pp`.

    **This is what the ``echt`` / ``unecht`` distinction was always about.** Under ``unecht``
    the *Versicherungsperiode* remains the year and the twelve payments are instalments of an
    annual premium, which is exactly what the *Ratenzahlungszuschlag* compensates; under
    ``echt`` the period is genuinely monthly and no loading applies.  On the annual grid this
    model ran on, both readings collected the same amount at the same instant and the whole
    distinction lived in a multiplier.  Here they differ in the frame: model points 4 and 5
    are the same monthly contract, and only the *Ratenzahlungszuschlag* separates them.

    Where a term pause lengthens the premium term (:func:`pause_term_ext_m` above 0), the end is read in
    months, ``duration_mth(t) < prem_term_m()``, so the months the extension adds that are no whole year
    fall due too (decision of 2026-11-26, product-spec.md footnote 48a). Elsewhere the whole-year reading
    of the term stands, as before.
    """
    if pause_term_ext_m() > 0:                                       # noqa: F821
        if duration_mth(t) >= prem_term_m():                         # noqa: F821
            return False
    elif duration(t) >= prem_term():
        return False
    return duration_mth(t) % prem_cycle_mth(t) == 0                  # noqa: F821


def prem_charged_inst_pp(t):
    """The *Zahlbeitrag* instalment **charged** in month t before any offset, or zero.

    ``prem_pp(duration(t)) / instalments_mth(t)`` where :func:`prem_due` makes one due.
    The instalments of a policy year therefore sum to exactly that year's annual charge, the
    loading included: ``phi`` multiplies the annual amount once and the division into
    instalments is what it pays for.  Loading each instalment again charges it twice.

    This, and not :func:`prem_inst_pp`, is the base of the renewal commission: under
    *Beitragsverrechnung* the intermediary is paid on the tariff premium, the surplus offset
    being a policyholder rebate.
    """
    return (prem_pp(duration(t)) / instalments_mth(t)
            if prem_due(t) and prem_flows(t) else 0.0)               # noqa: F821


def prem_inst_pp(t):
    """The *Zahlbeitrag* instalment actually **collected** in month t, or zero.

    ``prem_paid_pp(duration(t)) / instalments_mth(t)`` where :func:`prem_due` makes one due — the
    year's premium net of the *Beitragsverrechnung* offset, divided into the elected number of
    instalments.  Formed from the annual amount so that the offset is spread over the year's
    instalments exactly as the charge is, and the two cannot fall on different cycles.

    Override reason: the instalment is the year's *Zahlbeitrag*, net of the
    *Beitragsverrechnung*, over the elected instalments where one falls due,
    products/kapitallebensversicherung/technical-notes.md:811
    """
    return (prem_paid_pp(duration(t)) / instalments_mth(t)
            if prem_due(t) and prem_flows(t) else 0.0)               # noqa: F821


def premiums(t):
    """Premium income at the start of month t, an inflow: the instalment collected, :func:`prem_inst_pp`,
    plus the repayment of the deferred premiums in the Nachzahlung window, :func:`deferral_repay_pp`, each
    times :func:`pols_prem`. The repayment is paid *zusätzlich zum Beitrag* and is income of the same kind
    (decision of 2026-11-26, **[std]**). The instalment paid out of the premium deposit, :func:`deposit_draw_pp`,
    is not collected and is deducted (decision of 2026-11-26, product-spec.md footnote 52).

    Override reason: the repayment of the deferred premiums (*Stundung*) is collected with the premium,
    products/kapitallebensversicherung/product-spec.md, footnote 47; the premium deposit (*Beitragsdepot*) pays
    part of the instalment, products/kapitallebensversicherung/product-spec.md, footnote 52; the
    *Zuzahlung* of a *prem_buyout* top-up is collected with it, products/kapitallebensversicherung/product-spec.md, footnote 60.
    With the disability rider's waiver of premium (footnote 89) the premium of the waived policies, :func:`pols_waiver`,
    is paid by the rider and is income of the same kind, and the rider's own premium, :func:`rider_premiums`, is collected
    from the premium-paying count; both are zero where the rider does not insure the waiver. The premium of the accident
    rider (footnote 92), :func:`rider_premiums` for ``accident``, is collected beside it in the same way, and so is the
    premium of the term rider (footnote 93), :func:`rider_premiums` for ``risk``; the premium of the care rider
    (footnote 95), :func:`rider_premiums` for ``care``, is collected beside it in the same way; the premium of the increases
    of the riders' sums under the dynamic (footnote 120), :func:`rider_premiums` for ``survivor``, is too.

    Override reason: the waiver of premium (*Beitragsbefreiung*) is paid by the rider on the waived policies, and the
    rider's premium is collected beside the contract's, products/kapitallebensversicherung/product-spec.md, footnote 89;
    the accident rider's premium is collected beside the contract's too, footnote 92; the term rider's premium likewise, footnote 93;
    the care rider's premium likewise, footnote 95
    """
    return ((prem_inst_pp(t) + deferral_repay_pp(t) - deposit_draw_pp(t)            # noqa: F821
             + topup_pp(t)) * pols_prem(t)                                          # noqa: F821
            + rider_premiums(t, "di")                                               # noqa: F821
            + rider_premiums(t, "accident")                                         # noqa: F821
            + rider_premiums(t, "risk")                                             # noqa: F821
            + rider_premiums(t, "care")                                             # noqa: F821
            + rider_premiums(t, "survivor")                                         # noqa: F821
            + prem_inst_pp(t) * pols_waiver(t))                                     # noqa: F821


def prem_settled_pp(t):
    """The premium paid per policy in month t, in euros, counted for the *aufgelaufene Beitragssumme*: the
    instalment that settles in month t, :func:`prem_inst_pp`, plus the repayment of the deferred premiums,
    :func:`deferral_repay_pp`.

    The instalment counts **whole**, whether it is collected in cash or drawn from the premium deposit
    (:func:`deposit_draw_pp`): a deposit draw settles a premium that falls due, so it is a premium paid
    in the month it is drawn, and the deposit's own balance is counted only as it is drawn. An instalment
    owed in arrears or deferred is not paid and is not counted (:func:`prem_owed_inst_pp`,
    :func:`deferral_inst_pp`). Per policy, not weighted by :func:`pols_if`, as the cumulative sum is a
    per-policy amount (product-spec.md footnote 54).
    """
    return prem_inst_pp(t) + deferral_repay_pp(t) + topup_pp(t)      # noqa: F821


def prem_cum_pp(t):
    """The *aufgelaufene Beitragssumme* per policy **standing at the end of month t**, in euros: the premiums
    paid to date, seeded at :func:`prem_cum_pp_init` and carried forward through the frame by
    :func:`prem_settled_pp`.

    Before ``t_start()`` it is the valuation-date value :func:`prem_cum_pp_init`; from ``t_start()`` on it is the
    balance of the month before plus the premium settled in month t. It never falls, since no benefit or
    surrender is set off against it (product-spec.md footnote 54).
    """
    if t < t_start():                                                # noqa: F821
        return prem_cum_pp_init()                                    # noqa: F821
    return prem_cum_pp(t - 1) + prem_settled_pp(t)                   # noqa: F821


# --- decrements ------------------------------------------------------------

def lapse_rate(t):
    """w(t): the annual surrender rate applied at the **end** of policy year t.

    From *lapse_table.csv* by the contractual, 1-based ``policy_year`` - so the lookup goes
    through :func:`policy_year` - and **[std]** throughout: 5,0 % in policy years 1-2,
    3,5 % in 3-8, 2,0 % in 9-11, **6,0 % in policy year 12** and 2,5 % from 13.  The *shape* is the
    one thing the evidence supports - the income-tax half-income rule needs twelve years and
    age 60 or 62, so surrenders are suppressed approaching duration 12 and spike at it.  The
    **levels are not sourced**: the only German data are market aggregates that are neither
    endowment-specific nor by duration, and the headline one counts conversions to
    *beitragsfrei* as well as surrenders, so calibrating a surrender decrement to it
    double-counts.

    Two overrides.  **Zero through the whole final policy year**,
    ``duration(t) >= proj_len_y() - 1``: its end is the *Ablauf*, so the survivors leave as a
    maturity - and unlike a term cover this is a real payment decision, a surrender paying the
    § 169 value while a maturity pays the sum insured plus surplus.  The zero covers the year
    and not merely its last month, because that is what the annual-step model this replaced
    said of it.  **1.0 in the year a *Beitragsfreistellung* election fails the
    *Mindestversicherungsleistung* test**, where § 165 VVG turns the election into a
    surrender and the whole cohort leaves; that override is a statutory consequence and not a
    behavioural rate, and it is the only place the shipped table is departed from.

    This is the **annual** rate of the policy year containing month ``t``;
    :func:`lapse_rate_mth` is what the recursion applies, and it is where the election year's
    1.0 is placed on the anniversary rather than spread.

    The *Abrufphase* (:func:`call_active`, decision of 2026-11-27, product-spec.md footnote 62) adds
    its call to the table rate: in a month of the call phase the annual exit rate is
    ``1 - (1 - w)(1 - c)`` with ``c = call_rate()``, the surrender and the call together, the
    surrender paying :func:`surr_value_pp` and the call :func:`call_value_pp`, split by
    :func:`call_share`. The final policy year is excluded from the call as from the surrender, and
    the election year's 1.0 is not added to.

    Under ``dauerabkuerzung`` the anniversary at which the contract falls due early
    (:func:`dauerabk_month`, footnote 67) is 1.0 as well, in that month only: the whole cohort leaves
    there, paying the *Ablauf* amount and not the surrender value (:func:`benefit_lapse_pp`).

    The *Widerruf* (product-spec.md footnote 117, decision of 2026-11-27) is added on top of the contract's own
    rate here: in the first month of a contract, ``duration_mth(t) == 0``, a share ``widerruf_rate`` of the
    contracts in force is revoked, so the monthly exit is ``1 - (1 - m)(1 - b)``, with ``m`` the monthly rate of the
    year and ``b`` the revocation share, and the annual rate returned is the one whose geometric twelfth is that monthly
    rate, ``1 - (1 - w)(1 - b)^12``. In every other month the rate is the contract's own, unchanged. A rate of 1 is
    never changed, since the whole cohort leaves there in any case.

    Override reason: § 165 VVG turns a *Beitragsfreistellung* election that fails the
    minimum-sum test into a surrender, a rate of 1 in that year, and the final year's end is
    the *Ablauf*, products/kapitallebensversicherung/technical-notes.md:738
    """
    w = lapse_rate_contract(t)                                       # noqa: F821
    if w >= 1.0:
        return w
    b = widerruf_rate_mth(t)                                         # noqa: F821
    if b <= 0.0:
        return w
    return 1.0 - (1.0 - w) * (1.0 - b) ** 12


def lapse_rate_contract(t):
    """The annual exit rate of the contract's own decrements in the policy year of month t, before the *Widerruf*
    (:func:`widerruf_rate_mth`, footnote 117): the table rate, the overrides and the call phase of :func:`lapse_rate`.
    """
    if duration(t) >= proj_len_y() - 1:
        return 0.0
    if bfz_fails() and duration(t) == bfz_year() - 1:
        return 1.0
    if dauerabk_month(t):                                            # noqa: F821
        return 1.0
    if call_active(t):                                               # noqa: F821
        return 1.0 - (1.0 - lapse_rate_base(t)) * (1.0 - call_rate())  # noqa: F821
    return lapse_rate_base(t)


def widerruf_rate():
    """The share of the contracts in force at the start of their first month that are revoked, from the item
    ``widerruf_rate`` of *param_tariff_type.csv*: 0,0100, one in a hundred new contracts (footnote 117)."""
    return float(param("widerruf_rate"))                             # noqa: F821


def widerruf_rate_mth(t):
    """The revocation share of month t: :func:`widerruf_rate` in the first month of the contract, where
    ``duration_mth(t) == 0``, and 0 in every later month and for a contract already in force at the valuation date
    (its ``duration_mth`` is at least 1 from the frame on). Product-spec.md footnote 117."""
    if duration_mth(t) != 0:                                         # noqa: F821
        return 0.0
    return widerruf_rate()


def widerruf_share(t):
    """The share of the lapse exits of month t that are revocations, 0 where there is none.

    Of the exits of the month, the revocations are ``b`` of the survivors and the surrenders ``(1 - b)`` of the
    contract's own rate ``m``, so the revocations are ``b / (1 - (1 - m)(1 - b))`` of them, the monthly
    :func:`lapse_rate_mth` being the total. 0 where the lapse is a whole cohort (rate 1) or no revocation is made.
    """
    b = widerruf_rate_mth(t)                                         # noqa: F821
    if b <= 0.0 or lapse_rate(t) >= 1.0:                             # noqa: F821
        return 0.0
    return b / lapse_rate_mth(t)                                     # noqa: F821


def widerruf_refund_pp(t):
    """What a revocation in month t pays per revoked policy, in euros: the premiums paid to date,
    :func:`prem_cum_pp` at the end of the month, which includes the premium of the month (footnote 117).

    The whole of the premiums is refunded, as the task states it: no *Stornoabzug*, no *Rückkaufswert*, no
    deduction of the open acquisition cost, and no set-off of the premium deposit, arrears or loan."""
    return prem_cum_pp(t)                                            # noqa: F821


def bfz_fails():
    """Whether a *Beitragsfreistellung* was elected and **failed** the minimum-sum test.

    ``bfz_year() > 0 and pu_share(bfz_year()) <= 0``, for an election with a share: the election was made and the
    *beitragsfreie Versicherungssumme* it bought fell short of ``bfz_min_sum``, so § 165 VVG
    obliges the insurer to pay the § 169 value instead and the election **becomes a
    surrender**.  Named because two cells need the same test and a monthly grid makes them
    read it at different arguments — :func:`lapse_rate` at a month, :func:`is_paid_up` at a
    policy year.  Model point 12 is the failing cell.
    """
    return bfz_year() > 0 and bfz_share() > 0.0 and pu_share(bfz_year()) <= 0.0


# --- the call phase (Abrufphase) -------------------------------------------

def payout_start_mth():
    """The completed policy months at *Rentenbeginn*: -1, none.

    A *Kapitallebensversicherung* pays its sum at maturity and has no payout phase, so the
    phase of a month, the core's ``claim_status_mth``, never turns ``annuity`` here and the
    *Abrufphase* of a point stated ``call_phase`` holds to the end of the frame, as
    :func:`call_active` reads it; the column ``ret_age`` of a point is read by no formula of
    this product.

    Override reason: KLV has no Rentenbeginn; the core counts it from ret_age, which a KLV
    point need not leave at 0 (technical-notes.md, "The call phase (*Abrufphase*)")
    """
    return -1


def call_rate():
    """The share of the in-force called in each policy year of the *Abrufphase*, from the item
    ``call_rate_pa``: 0,20, one fifth of the contracts still in force a year."""
    return float(param("call_rate_pa"))                              # noqa: F821


def call_active(t):
    """Whether the *Abrufphase* calls contracts in month t: the phase holds and the month lies before the
    final policy year.

    The phase holds either by the agreed event of :func:`call_from_m` (:func:`event_in_effect`), or by the
    contract's phase :func:`claim_status_mth` being ``call_phase``, from the valuation date (the Stichtag,
    the start of the frame, :func:`t_start`) on to the end of the frame. The two are alternatives: a contract
    with ``call_from_m`` 0 and ``claim_status`` ``call_phase`` is called from the Stichtag on, one fifth a
    year as the agreed phase is, and the neutral ``claim_status`` ``none`` changes nothing.

    The final policy year is left out as the surrender is (:func:`lapse_rate`): its end is the
    *Ablauf*, and the survivors leave as maturities. A call at the *Ablauf* would pay the surplus
    balances in place of the sum insured plus surplus, which is no call.
    """
    if call_rate() <= 0.0:                                           # noqa: F821
        return False
    if duration(t) >= proj_len_y() - 1:                              # noqa: F821
        return False
    if claim_status_mth(t) == "call_phase":                          # noqa: F821
        return True
    return event_in_effect(call_from_m(), t)                         # noqa: F821


def call_share(t):
    """The share of the exits of month t that are calls rather than surrenders, 0 outside the call phase.

    The exits of a policy year are a surrender at the table rate ``w`` and a call at ``c`` on the
    survivors of it, ``(1 - w) c`` in all; the call's share of the year's exits is therefore
    ``(1 - w) c / (1 - (1 - w)(1 - c))``. It is the same in every month of the year, so the calls
    of a year are the year's share of its exits whatever the monthly grid. 0 where no call is made,
    and in the election year of :func:`bfz_fails`, where the whole cohort is a surrender.
    """
    if not call_active(t):                                           # noqa: F821
        return 0.0
    if bfz_fails() and duration(t) == bfz_year() - 1:                # noqa: F821
        return 0.0
    c = call_rate()                                                  # noqa: F821
    w = lapse_rate_base(t)                                           # noqa: F821
    return (1.0 - w) * c / (1.0 - (1.0 - w) * (1.0 - c))


def call_value_pp(t):
    """What a call in month t pays per called policy: the *Rückkaufswert* of the surrender without
    the *Stornoabzug*, with the *Schlussüberschussanteil* accrued so far (decision of 2026-11-27).

    The guaranteed leg is :func:`res_guar_close_pp`, the § 169 value at the last anniversary, with no
    deduction of any kind; the surplus balances are :func:`av_sur_close_pp` and the accrued terminal share
    in the share a surrender pays, :func:`term_bonus_paid_pp` (the Wartezeit of a third of the term, footnote 111). The premium deposit
    and the premium arrears, the deferred premiums and the loan (:func:`setoff_pp`) stand as at a
    surrender, as does the open acquisition cost :func:`acq_open_bal_pp`, which is deducted here as it
    is there: the call waives the *Stornoabzug* and nothing else. Zero while the surrender gate of
    :func:`surr_gate_open` is closed; floored at zero.
    """
    if not surr_gate_open(t):                                        # noqa: F821
        return 0.0
    gross = (surr_guar_close_pp(t)                                   # noqa: F821
             + av_sur_close_pp(t)                                    # noqa: F821
             + term_bonus_paid_pp(t)                                 # noqa: F821
             + bwr_key_part_pp(t)                                    # noqa: F821, footnote 127
             + surplus_prorata_pp(t))                                # noqa: F821, footnote 113
    gross = gross + bwr_key_part_pp(t)                               # noqa: F821, footnote 127
    value = max(0.0, gross + deposit_bal_pp(t)                       # noqa: F821
                - acq_open_bal_pp(t) - setoff_pp(t))                 # noqa: F821
    # the call's value is capped at the death claim as the surrender value is (footnote 114)
    return surr_death_cap_pp(t, value)                               # noqa: F821


# --- the Dauerabkürzung (early maturity) -----------------------------------

def dauerabk_gap_pp(k):
    """The shortfall of the *Deckungskapital* and the accumulated surplus against the sum insured at the
    close of policy year k, per policy, in euros: ``sum_insured_pp(k)`` less the *Deckungskapital* at that
    close, ``res_pp(k + 1, "res")`` floored at zero, and the *Überschussguthaben* standing there,
    ``av_sur_pp(k + 1)``.

    Zero or less where the two together reach the sum insured. Both balances move once a year, so the
    gap changes only at an anniversary and is read there alone (decision of 2026-11-27, product-spec.md
    footnote 67).
    """
    return sum_insured_pp(k) - (max(res_pp(k + 1, "res"), 0.0) + av_sur_pp(k + 1))  # noqa: F821


def dauerabk_due(k):
    """Whether a contract under ``dauerabkuerzung`` falls due at the close of policy year k: the
    *Überschussverwendung* is ``dauerabkuerzung``, the year is not the final one (whose close is the
    *Ablauf* already), no *Beitragsfreistellung* election fails in it (:func:`bfz_fails`, which takes
    precedence as a statutory surrender), and :func:`dauerabk_gap_pp` is closed.

    The first such anniversary ends the contract: every policy in force leaves in that month, so no later
    year is read for it (decision of 2026-11-27, product-spec.md footnote 67).
    """
    if surplus_use_of(k) != "dauerabkuerzung":                       # noqa: F821
        return False
    if k >= proj_len_y() - 1:                                        # noqa: F821
        return False
    if bfz_fails() and k == bfz_year() - 1:                          # noqa: F821
        return False
    return dauerabk_gap_pp(k) <= 0.0


def dauerabk_month(t):
    """Whether month t is the anniversary at which the contract falls due early under ``dauerabkuerzung``:
    ``is_anniv(t)`` and :func:`dauerabk_due` of the policy year closing in it.

    In that month :func:`lapse_rate` is 1, so the whole cohort in force leaves at its end
    (:func:`lapse_rate_mth`), the survivors of the month's deaths; the exit is booked on the lapse
    decrement, as the calls of the *Abrufphase* are (:func:`benefit_lapse_pp`), and pays the *Ablauf*
    amount of :func:`benefit_maturity_pp` in place of the surrender value.
    """
    return is_anniv(t) and dauerabk_due(duration(t))                 # noqa: F821


def stornoabzug_rate(k):
    """sigma(k): the *Stornoabzug* rate on a surrender at the end of policy year k.

    10 % of the guaranteed value in policy years 1-5, 7,5 % in 6-10, 5 % in 11-15 and 2,5 %
    from 16 **[std]** - contractual, 1-based policy years, so the lookup goes through
    :func:`policy_year` - against an observed range of 5 % to 20 % of the *Deckungskapital* from
    **one carrier**, under collective action and a BGH remittal.

    § 169 Abs. 5 VVG permits a deduction only where it is *vereinbart*, *beziffert* and
    *angemessen*, and a deduction for *noch nicht getilgte Abschluss- und Vertriebskosten* is
    unwirksam - which is what stops an insurer recovering through the deduction what the
    five-year spreading denies it.  It bites on the **guaranteed value only**; see
    :func:`surr_value_pp`.

    This is the deduction of every generation but those with a :func:`stornoabzug_risk_rate`
    above 0 (1994 to 2007, decision of 2026-11-26), whose deduction is :func:`stornoabzug_risk_pp`,
    and those with a :func:`stornoabzug_prem_rate` above 0 (1942, 1967 and 1987, decision of
    2026-11-26), whose deduction is :func:`stornoabzug_prem_pp`, and the tariff ``sterbegeld``
    (:func:`stornoabzug_fix_pp`, decision of 2026-11-26), whose deduction is a fixed euro amount;
    for those groups the percentage of this cell is not read by :func:`res_guar_leg_pp`.
    """
    rates = data.lapse_table_dict_of(                                # noqa: F821
        table_generation(data.lapse_table_generations()))["stornoabzug_rate"]   # noqa: F821
    return float(rates[min(policy_year_y(k), int(max(rates)))])


def stornoabzug_risk_rate():
    """The *Stornoabzug* rate on the *riskierte Kapital*, from the item ``stornoabzug_risk_rate``:
    0.010 (10 ‰) for generations 1994 to 2007, 0 elsewhere.

    0 is the default and means the percentage of the *Deckungskapital* of :func:`stornoabzug_rate`
    applies. Where the rate is above 0 the deduction is this rate times :func:`stornoabzug_risk_pp`,
    and :func:`stornoabzug_rate` is not read by the surrender value.

    Override reason: generations 1994 to 2007 deduct 10 per mille of the riskierte Kapital,
    products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("stornoabzug_risk_rate"))                     # noqa: F821


def stornoabzug_risk_pp(t):
    """The *Stornoabzug* in euros per policy on a surrender at the end of month t, on the
    *riskierte Kapital*: :func:`stornoabzug_risk_rate` times the sum insured less the
    *Deckungskapital*, floored at zero.

    The *Deckungskapital* is the reserve ``res`` at the date :func:`res_guar_close_pp` reads the
    guaranteed value: the year's own closing reserve in an anniversary month, and in the other
    eleven the reserve at the last anniversary, that is ``res_pp(k, "res")`` with ``k`` one above
    the policy year that closes there. The sum is :func:`sum_assured`, or the *beitragsfreie
    Versicherungssumme* once the contract is paid-up, as in :func:`res_death_pp`.

    A negative reserve, the Zillmer reserve of the first years, makes the risk capital larger
    than the sum insured, as the formula gives it; the floor at zero is the only limit.

    Override reason: the Stornoabzug of generations 1994 to 2007 is 10 per mille of the riskierte
    Kapital, products/kapitallebensversicherung/technical-notes.md
    """
    k = duration(t) + 1 if is_anniv(t) else duration(t)              # noqa: F821
    si = sum_insured_pp(k)                                           # noqa: F821
    return stornoabzug_risk_rate() * max(0.0, si - res_pp(k, "res"))  # noqa: F821


def stornoabzug_prem_rate():
    """The *Stornoabzug* rate on the *noch ausstehende Beiträge*, from the item ``stornoabzug_prem_rate``:
    0.02 (2 %) for generations 1942, 1967 and 1987, 0 elsewhere.

    0 is the default and means no such deduction. Where the rate is above 0 the deduction is this
    rate times :func:`stornoabzug_prem_pp`, and neither :func:`stornoabzug_rate` nor
    :func:`stornoabzug_risk_rate` is read by the surrender value.

    Override reason: generations 1942, 1967 and 1987 deduct 2 % of the premiums still outstanding,
    products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("stornoabzug_prem_rate"))                     # noqa: F821


def stornoabzug_prem_pp(t):
    """The *Stornoabzug* in euros per policy on a surrender at the end of month t, on the sum of
    the premiums still outstanding: :func:`stornoabzug_prem_rate` times :func:`premiums_outstanding_pp`.

    The base is the *Zahlbeitrag* instalments still to fall due after the end of month t, so the
    instalment of the month of exit itself, and every one already collected, is not in it. The
    instalments are the charged amounts of :func:`prem_charged_inst_pp`, before any
    *Beitragsverrechnung* offset, and a contract that is *beitragsfrei* has none outstanding.

    Override reason: the Stornoabzug of generations 1942, 1967 and 1987 is 2 % of the premiums still
    outstanding, products/kapitallebensversicherung/technical-notes.md
    """
    return stornoabzug_prem_rate() * premiums_outstanding_pp(t)      # noqa: F821


def stornoabzug_fix_pp():
    """The fixed *Stornoabzug* per policy on a surrender, in euros, from the item ``stornoabzug_fix_pp``:
    50 for the tariff ``sterbegeld`` (a row of ``param_keyed.csv``), 0 for every other tariff.

    0 is the default and means no fixed deduction. Where the amount is above 0 it is the deduction of
    the point in every generation: :func:`res_guar_leg_pp` takes it in place of the rules of
    generations 1994 to 2007 and 1942, 1967 and 1987, and of the percentage of :func:`stornoabzug_rate`.
    It is read through ``param``, so it is keyed by the point's tariff. The amount is flat: it is
    neither inflated nor a band of the policy year, and it is struck on the guaranteed value at the
    end of the month of exit (:func:`res_guar_close_pp`), like the other deductions.

    Override reason: the tariff sterbegeld deducts a fixed 50 euro per policy on a surrender,
    products/kapitallebensversicherung/product-spec.md, footnote 41
    """
    return float(param("stornoabzug_fix_pp"))                        # noqa: F821


# special_terms_key() is the core's read cell of the column ``special_terms_id`` (docs/core.md,
# "The tariff features"): ``sonder_a`` waives the Stornoabzug on a surrender and ``sonder_b``
# grants a Kulanzgutschrift at the Ablauf here, product-spec.md, footnotes 55 and 56.


def stornoabzug_waived():
    """Whether the special terms of the contract waive the *Stornoabzug* on a surrender: the key
    ``sonder_a`` of :func:`special_terms_key`.

    The switch of :func:`res_guar_leg_pp`. Where it holds the guaranteed leg is the § 169 value
    :func:`res_guar_close_pp` with no deduction at all, in every generation and for every tariff,
    the percentage, the euro amounts of generations 1994 to 2007 and of 1942, 1967 and 1987, and
    the fixed 50 euro of the tariff ``sterbegeld`` alike. Nothing else in the surrender value
    changes: the gate, the surplus balances, the premium deposit, the premium arrears, the policy
    loan and the open acquisition cost of :func:`acq_open_bal_pp` are as before.

    Override reason: a Sondervereinbarung that waives the Stornoabzug on a surrender,
    products/kapitallebensversicherung/product-spec.md, footnote 55
    """
    return special_terms_key() == "sonder_a"


def stornoabzug_free_years():
    """The number of the last policy years of the contract in which no *Stornoabzug* is taken on a surrender,
    from the item ``stornoabzug_free_years`` of ``param_tariff_type.csv``: 5, the final policy year included.

    0 means no such rule. Read by :func:`stornoabzug_free`.

    Override reason: no Stornoabzug is taken in the last five policy years of the contract,
    products/kapitallebensversicherung/product-spec.md, footnote 107
    """
    return int(param("stornoabzug_free_years"))                      # noqa: F821


def stornoabzug_free(t):
    """Whether no *Stornoabzug* is taken on a surrender at the end of month t, for the reason of the time
    alone: the month lies in the *Abrufphase* (:func:`event_in_effect` of :func:`call_from_m`), or in the last
    :func:`stornoabzug_free_years` policy years of the contract, ``duration(t) >= proj_len_y() - years``.

    Where it holds :func:`res_guar_leg_pp` takes no deduction, as it does under :func:`stornoabzug_waived`, and the
    leg is :func:`res_guar_close_pp` itself. Nothing else in the surrender value changes. A call (:func:`call_value_pp`)
    carries no Stornoabzug in any case. The final policy year lies within the last five, and there the surrender
    rate is zero anyway (:func:`lapse_rate`).

    Override reason: no Stornoabzug in the Abrufphase and in the last five policy years of the contract,
    products/kapitallebensversicherung/product-spec.md, footnote 107
    """
    if event_in_effect(call_from_m(), t):                            # noqa: F821
        return True
    return duration(t) >= proj_len_y() - stornoabzug_free_years()    # noqa: F821


def premiums_outstanding_pp(t):
    """The sum of the premium instalments per policy still to fall due after the end of month t,
    in euros: the *noch ausstehende Beiträge* of the contract at that date.

    The sum runs over the months ``t + 1`` to the frame's end, and :func:`prem_charged_inst_pp`
    is zero outside the premium term and in every month the premium does not flow, so the sum is
    the premium of the years and instalments still to pay. Zero at the end of the frame.
    """
    return sum(prem_charged_inst_pp(s) for s in range(t + 1, proj_len()))  # noqa: F821


def res_guar_leg_pp(t):
    """The guaranteed leg of :func:`surr_value_pp` at the end of month t: the § 169 value
    :func:`surr_guar_close_pp` less the *Stornoabzug* (the value of the last anniversary, interpolated
    between the anniversaries for a monthly payer, footnote 116).

    Where :func:`stornoabzug_fix_pp` is above 0 (the tariff sterbegeld) the deduction is that fixed
    euro amount, and it is taken first, whatever the generation. Else where :func:`stornoabzug_risk_rate`
    is above 0 the deduction is the euro amount :func:`stornoabzug_risk_pp`; where
    :func:`stornoabzug_prem_rate` is above 0 it is the euro amount :func:`stornoabzug_prem_pp` on the
    premiums still outstanding. In all three the leg is floored at zero, since the deduction can exceed
    the guaranteed value. Elsewhere the leg is the percentage of :func:`stornoabzug_rate` taken on the
    guaranteed value, as before. Where :func:`stornoabzug_waived` holds (the special terms ``sonder_a``,
    footnote 55) no deduction is taken of any kind and the leg is :func:`res_guar_close_pp` itself. The same holds
    where :func:`stornoabzug_free` does (the *Abrufphase* and the last five policy years, footnote 107).

    Override reason: a lapse pays the Rueckkaufswert, of which the reserve covers the guaranteed
    leg, products/kapitallebensversicherung/technical-notes.md
    """
    if stornoabzug_waived() or stornoabzug_free(t):                  # noqa: F821
        return surr_guar_close_pp(t)                                 # noqa: F821
    if stornoabzug_fix_pp() > 0.0:                                   # noqa: F821
        return max(0.0, surr_guar_close_pp(t) - stornoabzug_fix_pp())  # noqa: F821
    if stornoabzug_risk_rate() > 0.0:                                # noqa: F821
        return max(0.0, surr_guar_close_pp(t) - stornoabzug_risk_pp(t))  # noqa: F821
    if stornoabzug_prem_rate() > 0.0:                                # noqa: F821
        return max(0.0, surr_guar_close_pp(t) - stornoabzug_prem_pp(t))  # noqa: F821
    return surr_guar_close_pp(t) * (1.0 - stornoabzug_rate(duration(t)))  # noqa: F821


# coinsurance_share() is the core's read cell of the column (docs/core.md, "The tariff
# features"): the carrier's count opens at the share in pols_if(), so every flow and balance
# weighted by the count takes it, product-spec.md footnote 88.


def pols_if(t):
    """l(t): the number of policies in force at the **start** of month t.

    ``coinsurance_share() * pols_if_init()`` at ``t_start()`` (the carrier's share of the contract, product-spec.md
    footnote 88; the share is 1 on every shipped point), then ``l(t+1) = l(t) (1 - qm(t)) (1 - wm(t))`` on the
    **best-estimate** monthly rates.  This is the weight on every cash flow of the same
    :func:`result_cf` row.

    Because both monthly rates compound back to their policy year's annual rate, twelve months
    of this recursion collapse to ``l(t+12) = l(t) (1 - q(t)) (1 - w(t))`` — the annual-step
    recursion this replaced, term for term — so the in-force **at every policy anniversary**
    is the annual model's own figure, ``pols_if(12k)`` here equalling its ``pols_if(k)`` to
    floating point.  That is what leaves the whole annual layer of this product — the three
    reserves, the § 169 value, the surplus ledgers, the paid-up purchase — unmoved by the
    conversion.

    A contract made *beitragsfrei* stays here: § 165 VVG keeps it in force with a reduced sum
    insured, and only a *Kündigung* removes it.  ``pols_if(proj_len())`` is defined and is
    the maturing cohort; it is read by :func:`check_pols_roll_fwd` and
    :func:`check_decrement_closure` and weights no cash flow.

    Override reason: the roll-forward subtracts no maturity, so ``pols_if(proj_len())`` is
    the maturing cohort its checks read, and it multiplies the survival factors, another
    float order, products/kapitallebensversicherung/technical-notes.md:817
    """
    if t < t_start() or t > proj_len():
        return 0.0
    if t == t_start():
        return coinsurance_share() * pols_if_init()
    return pols_if_at(t - 1, "AFT_DEATH") * (1.0 - lapse_rate_mth(t - 1))


def termfix():
    """Whether the model point is of the tariff ``termfix`` (the *Termfixversicherung*), the model point's
    ``tariff_id`` column.

    The sum insured is paid at the *Ablauf* whether or not the insured is then alive; a death ends only the
    premium payment, and the contract stays in force (product-spec.md footnote 74). Read by :func:`pols_if_at`,
    :func:`pols_death`, :func:`pols_prem`, :func:`benefit_death_pp`, :func:`tariff_death_sum`,
    :func:`tariff_maturity_pv`, :func:`pv_benefit_fut`, :func:`res_pp_at` and :func:`res_death_pp`.
    """
    return model_point()["tariff_id"] == "termfix"                   # noqa: F821


def sterbegeld():
    """Whether the model point is of the tariff ``sterbegeld`` (the lifelong death benefit), the model point's
    ``tariff_id`` column.

    The sum insured is paid on a death at any age before the *Ablauf*, and at the *Ablauf* to the survivors at the
    attained age ``sterbegeld_age_ablauf`` (100); the premium is paid up to the attained age ``sterbegeld_age_praemie``
    (85) or to a death, whichever comes first. The contract is otherwise the endowment's (product-spec.md footnote 79).
    Read by :func:`policy_term_m` and :func:`prem_term_m`.
    """
    return model_point()["tariff_id"] == "sterbegeld"                # noqa: F821


def erleben_brg():
    """Whether the model point is of the tariff ``erleben_brg`` (the *Erlebensfallversicherung mit
    Beitragsrückgewähr*), the model point's ``tariff_id`` column.

    The sum insured is paid only at the *Ablauf* if the insured is then alive; on a death before it the
    premiums paid to date are refunded, :func:`prem_cum_pp`, and no sum is paid (product-spec.md footnote 81).
    Read by :func:`death_leg_pp`.
    """
    return model_point()["tariff_id"] == "erleben_brg"               # noqa: F821


def tariff_vl():
    """Whether the model point is of the tariff ``vl``, the model point's ``tariff_id`` column.

    The tariff carries no *Zusatzbausteine*: no rider is modelled for any tariff of this product (model.md).
    Its one rule of its own is that the *Rückkaufswert* and the *beitragsfreie Versicherungssumme* are at least a
    share of the premiums paid to date, from the start of the contract (product-spec.md footnote 83). Read by
    :func:`vl_prem_floor_pp` and :func:`vl_paid_up_floor_pp`.
    """
    return model_point()["tariff_id"] == "vl"                        # noqa: F821


def vl_prem_floor_pp(t):
    """The floor of the *Rückkaufswert* per policy at the end of month t, in euros: the item
    ``vl_prem_floor_share`` (0.5) of the *aufgelaufene Beitragssumme* :func:`prem_cum_pp` standing then.

    Zero on every tariff but ``vl``. On ``vl`` it is zero before the first premium and rises with the premiums
    paid, so the payable value is at least that share of the premiums from the start. :func:`surr_value_pp`
    pays the larger of its own value and this floor.
    """
    if not tariff_vl():                                              # noqa: F821
        return 0.0
    return float(param("vl_prem_floor_share")) * prem_cum_pp(t)      # noqa: F821


def vl_paid_up_floor_pp():
    """The floor of the *beitragsfreie Versicherungssumme* per policy, in euros: the item ``vl_prem_floor_share``
    of the *aufgelaufene Beitragssumme* at the end of the month before the first paid-up month, that is at the end
    of the election year (``12 x bfz_year() - 1``).

    Zero on every tariff but ``vl``, and zero where no election is made. :func:`bfz_si_pp` takes the larger of the
    sum the § 169 value buys and this floor. The premiums read here are those of the premium-paying years before
    the election, so the floor does not depend on the paid-up sum itself.
    """
    if not tariff_vl() or bfz_year() <= 0:                           # noqa: F821
        return 0.0
    return float(param("vl_prem_floor_share")) * prem_cum_pp(12 * bfz_year() - 1)   # noqa: F821


def kapitalisierung():
    """Whether the model point is of the tariff ``kapitalisierung`` (the *Kapitalisierungsgeschäft*), the model point's
    ``tariff_id`` column.

    The premium and the reserves stand on no mortality: :func:`mort_rate_tariff_at_age` is 0 on the purposes ``prem``,
    ``res`` and ``surr``, so the premium is that of a pure endowment and the reserves are the pure endowment's. On a
    death before the *Ablauf* the *Guthaben* of :func:`kapital_guthaben_pp` is paid, in place of the sum
    (product-spec.md footnote 84). Read by :func:`mort_rate_tariff_at_age` and :func:`death_leg_pp`.
    """
    return model_point()["tariff_id"] == "kapitalisierung"          # noqa: F821


def kapital_guthaben_pp(t):
    """The *Guthaben* a death in month t pays per policy, in euros: the guaranteed *§ 169 value*
    :func:`res_guar_close_pp` standing at the end of month t, with the surplus balances the death benefit carries
    (:func:`death_surplus_pp`), the *Todesfallbonus* (:func:`death_bonus_close_pp`) and the *Sockelbetrag*
    (:func:`sockel_pp`). No *Stornoabzug* and no open acquisition cost is taken on a death, as on the death benefit.

    Override reason: the tariff kapitalisierung pays its *Guthaben* on death, not a sum,
    products/kapitallebensversicherung/product-spec.md, footnote 84
    """
    return (res_guar_close_pp(t) + death_surplus_pp(t)               # noqa: F821
            + death_bonus_close_pp(t) + sockel_pp()                  # noqa: F821
            + bwr_key_part_pp(t))                                    # noqa: F821, footnote 127


def premium_refund():
    """Whether the death benefit of the contract refunds the premiums paid to date where they exceed it, from the
    item ``premium_refund`` of *param_tariff_type.csv*: 1 for every tariff, 0 switches the rule off. Any other value
    raises a ``ValueError``.

    On a death the claim is the larger of the *Todesfallleistung* of :func:`benefit_full_pp` (with its surplus
    balances, its *Todesfallbonus* and any death floor) and the *aufgelaufene Beitragssumme* :func:`prem_cum_pp`;
    the premiums are refunded only where they exceed the benefit. Read by :func:`death_leg_pp`, which applies it
    to the full claim and not to the tariffs erleben_brg (which refunds the premiums in any case) and to the
    Wartezeit refund of the tariff sterbegeld (product-spec.md footnote 82).

    Override reason: the death benefit of every tariff is the larger of the sum and the premiums paid to date,
    products/kapitallebensversicherung/product-spec.md, footnote 82
    """
    v = float(param("premium_refund"))                               # noqa: F821
    if v not in (0.0, 1.0):
        raise ValueError("invalid premium_refund")
    return v == 1.0


def sterbegeld_issue_age():
    """The age at issue of a point of the tariff ``sterbegeld``, from :func:`issue_age`, ``0`` to ``83``, the item
    ``sterbegeld_age_issue_max`` of *param_tariff_type.csv*.

    From the age of 84 the premium term would be one year, and a premium term of twelve months is read as an
    *Einmalbeitrag* (``prem_term_m() == 12``); the envelope is closed there, so a point outside it raises
    ``ValueError`` (product-spec.md footnote 79).
    """
    x = issue_age()                                                  # noqa: F821
    if not 0 <= x <= param("sterbegeld_age_issue_max"):              # noqa: F821
        raise ValueError("tariff sterbegeld: the age at issue must be 0 to 83 (footnote 79)")
    return x


def policy_term_m_issued():
    """The policy term in months as issued, before the premium pause and the top-up that shortens it: from the
    model point's ``policy_term_m`` column; under the tariff ``sterbegeld`` it is ``12 x (sterbegeld_age_ablauf -
    issue_age())``, the *Ablauf* at the attained age of 100 (product-spec.md footnote 79). Read by
    :func:`topup_term_year` and :func:`topup_term_cut_m`, which :func:`policy_term_m` calls, so it must not call them."""
    if sterbegeld():                                                 # noqa: F821
        return 12 * (int(param("sterbegeld_age_ablauf")) - sterbegeld_issue_age())  # noqa: F821
    return int(model_point()["policy_term_m"])                       # noqa: F821


def prem_term_m_issued():
    """The premium payment term in months as issued, before the premium pause and the top-up that shortens it: from
    the model point's ``prem_term_m`` column; under the tariff ``sterbegeld`` it is ``12 x (sterbegeld_age_praemie -
    issue_age())``, the premium paid up to the attained age of 85 (product-spec.md footnote 79). Read by
    :func:`topup_term_year` and :func:`topup_term_cut_m`, which :func:`prem_term_m` calls, so it must not call them."""
    if sterbegeld():                                                 # noqa: F821
        return 12 * (int(param("sterbegeld_age_praemie")) - sterbegeld_issue_age())  # noqa: F821
    return int(model_point()["prem_term_m"])                         # noqa: F821


def policy_term_m():
    """The policy term in months, from the model point's ``policy_term_m`` column; under the tariff ``sterbegeld`` it is
    ``12 x (sterbegeld_age_ablauf - issue_age())``, the *Ablauf* at the attained age of 100 (product-spec.md footnote 79).
    A premium pause with ``pause_effect`` term lengthens it by its months, and a ``term`` top-up shortens it by the whole
    years of :func:`topup_term_cut_m` (product-spec.md footnote 122).

    Override reason: the lifelong death benefit of the tariff sterbegeld falls due at the age of 100, not at a term
    the point states, products/kapitallebensversicherung/product-spec.md, footnote 79; a premium pause with
    ``pause_effect`` term lengthens the term by its months, :func:`pause_term_ext_m`, so the *Ablauf* moves and the
    frame runs to it, products/kapitallebensversicherung/product-spec.md, footnote 48a; a ``term`` top-up shortens the
    term by whole years, :func:`topup_term_cut_m`, so the frame runs to the shortened *Ablauf*, products/kapitallebensversicherung/product-spec.md, footnote 122
    """
    return policy_term_m_issued() + pause_term_ext_m() - topup_term_cut_m()  # noqa: F821


def prem_term_m():
    """The premium payment term in months, from the model point's ``prem_term_m`` column; under the tariff ``sterbegeld``
    it is ``12 x (sterbegeld_age_praemie - issue_age())``, the premium paid up to the attained age of 85
    (product-spec.md footnote 79). A premium pause with ``pause_effect`` term lengthens it by its months, and a ``term``
    top-up shortens it by the same whole years as the policy term (:func:`topup_term_cut_m`, footnote 122).

    Override reason: the premiums of the tariff sterbegeld end at the age of 85, not at a term the point states,
    products/kapitallebensversicherung/product-spec.md, footnote 79; a premium pause with ``pause_effect`` term
    lengthens the premium term by its months, :func:`pause_term_ext_m`, products/kapitallebensversicherung/product-spec.md,
    footnote 48a; a ``term`` top-up shortens the premium term by the whole years of :func:`topup_term_cut_m`,
    products/kapitallebensversicherung/product-spec.md, footnote 122
    """
    return prem_term_m_issued() + pause_term_ext_m() - topup_term_cut_m()  # noqa: F821


def pols_if_at(t, timing):
    """The policy count at a point inside month t, in the order of the month's decrements: the core's
    :func:`pols_if_at`, except the ``"AFT_DEATH"`` count of the tariff termfix. There a death does not end the
    contract, so the count after the month's deaths is the count at the start of the month
    (product-spec.md footnote 74).

    Override reason: under termfix the death is not an exit from the in-force, products/kapitallebensversicherung/product-spec.md, footnote 74
    """
    if timing == "BEF_DECR":
        return pols_if(t)                                            # noqa: F821
    if timing == "AFT_DEATH":
        if termfix():                                                # noqa: F821
            return pols_if(t)                                        # noqa: F821
        return pols_if(t) * (1.0 - joint_mort_rate_mth(t))           # noqa: F821
    if timing == "AFT_DECR":
        return pols_if(t + 1)                                        # noqa: F821
    raise ValueError("invalid timing")


def pols_death(t):
    """l(t) q^m(t): the expected deaths in month t, the core's :func:`pols_death` for every tariff but termfix,
    on the rate :func:`joint_mort_rate_mth`, the death that ends the contract under the tariff verbunden (the first
    death of the two lives under ``first``, the second under ``last``, product-spec.md footnotes 77 and 78).
    Under termfix a death is no exit from the in-force, since the sum is paid at the *Ablauf* to every policy
    in force, so the count is 0 (product-spec.md footnote 74); the death ends the premium instead, see
    :func:`pols_prem`.

    Override reason: under termfix the death leaves the premium-paying cohort only, products/kapitallebensversicherung/product-spec.md, footnote 74
    """
    if termfix():                                                    # noqa: F821
        return 0.0
    return pols_if(t) * joint_mort_rate_mth(t)                       # noqa: F821


def pols_prem_base(t):
    """The premium-paying cohort at the start of month t before the waiver of premium: the core's ``pols_if(t)`` for
    every tariff but termfix. Under termfix the premium stops at a death, so the count is the premium-paying cohort: the
    policies in force at the valuation date, less the deaths and the surrenders of each month (product-spec.md footnote
    74). It is not the in-force count, which the deaths do not reduce there. The waived policies of footnote 89 are
    still in it; :func:`pols_prem` takes them out.

    Override reason: under termfix the death ends the premium, products/kapitallebensversicherung/product-spec.md, footnote 74
    """
    if not termfix():                                                # noqa: F821
        return pols_if(t)                                            # noqa: F821
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if t == t_start():
        return coinsurance_share() * pols_if_init()                  # noqa: F821
    return (pols_prem_base(t - 1) * (1.0 - mort_rate_mth(t - 1))     # noqa: F821
            * (1.0 - lapse_rate_mth(t - 1)))                         # noqa: F821


def pols_prem(t):
    """The count the premium is collected from at the start of month t: the premium-paying cohort of
    :func:`pols_prem_base` less the policies waived by the disability rider (:func:`pols_waiver`), which pay no premium
    of their own (footnote 89); with the rider not insured the waiver is 0 and the count is the cohort's.

    Override reason: the waived policies of the disability rider pay no premium, products/kapitallebensversicherung/product-spec.md, footnote 89
    """
    return pols_prem_base(t) - pols_waiver(t)                        # noqa: F821


def di_waiver_prem_share():
    """The premium of the disability rider's waiver of premium (*Beitragsbefreiung*) as a share of the contract's
    instalment, 3 %: an item of ``param_tariff_type.csv``, read by :func:`rider_prem_inst_pp`."""
    return param("di_waiver_prem_share")                             # noqa: F821


def di_waiver_inc_m():
    """The monthly rate at which a paying policy becomes disabled and so waived: the geometric twelfth of the annual
    incidence ``di_waiver_incidence`` (0,3 %) of ``param_tariff_type.csv``, read by :func:`pols_waiver`."""
    q = param("di_waiver_incidence")                                 # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def di_annuity_prem_share():
    """The premium of the disability rider's annuity as a share of the annual annuity ``di_rider_annuity``, 4 %: an item
    of ``param_tariff_type.csv``, read by :func:`rider_prem_inst_pp` (footnote 91)."""
    return param("di_annuity_prem_share")                            # noqa: F821


def di_annuity_inc_m():
    """The monthly rate at which a policy in force becomes disabled and so receives the disability annuity: the geometric
    twelfth of the annual incidence ``di_annuity_incidence`` (0,3 %) of ``param_tariff_type.csv``, read by
    :func:`pols_dis_annuity` (footnote 91)."""
    q = param("di_annuity_incidence")                                # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def pols_dis_annuity(t):
    """The policies in claim for the disability annuity at the start of month t (product-spec.md footnote 91): the policies
    in force that became disabled while the rider stood in the premium term. Zero where the model point's
    ``di_rider_annuity`` is 0, before the frame opens and at the valuation date.

    Each month of the premium term, while the rider stands (:func:`rider_in_force`), a fraction :func:`di_annuity_inc_m` of
    the policies in force that are not yet in claim becomes disabled. The claimed policies leave with the decrements of the
    in-force count (the joint mortality, the termfix mortality under termfix, and the lapse), as :func:`pols_waiver` does.
    A claim is not ended by the premium term: the annuity is paid on it to the end of the policy.

    Override reason: the disability annuity is paid on a claim ledger of its own, products/kapitallebensversicherung/product-spec.md, footnote 91
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if di_rider_annuity() <= 0.0 or t <= t_start():                  # noqa: F821
        return 0.0
    prev = t - 1
    new = 0.0
    if duration_mth(prev) < prem_term_m() and rider_in_force("di", prev):  # noqa: F821
        new = (pols_if(prev) - pols_dis_annuity(prev)) * di_annuity_inc_m()  # noqa: F821
    if termfix():                                                    # noqa: F821
        surv = 1.0 - mort_rate_mth(prev)                             # noqa: F821
    else:
        surv = 1.0 - joint_mort_rate_mth(prev)                       # noqa: F821
    return (pols_dis_annuity(prev) + new) * surv * (1.0 - lapse_rate_mth(prev))  # noqa: F821


def pols_waiver(t):
    """The waived policies at the start of month t: policies in force whose premium the disability rider pays
    (*Beitragsbefreiung*, product-spec.md footnote 89). Zero where the model point does not insure the waiver
    (``di_waiver`` 0), before the frame opens and, unless the contract is already waived, at the valuation date.

    With ``prem_status`` ``waiver`` (footnote 90) the contract is waived from the valuation date on: the rider pays
    the premium of the whole premium-paying cohort, :func:`pols_prem_base`, in every month of the frame, and no
    incidence is applied. That state needs the waiver insured (``di_waiver`` 1); without it a ``ValueError``.

    Otherwise, each month, the rider stands (:func:`rider_in_force`), a fraction :func:`di_waiver_inc_m` of the policies
    still paying (:func:`pols_prem_base` less the waived) becomes waived, and the waived ones leave with the decrements of
    the in-force count (joint mortality where it applies, the termfix mortality on the premium cohort, and the lapse).
    The waived policies stay in :func:`pols_if`; only the premium count :func:`pols_prem` leaves them out.

    Override reason: the waiver of premium acts on a share of the in-force that is ledgered, not on the contract, so the
    premium count is reduced by a ledger of its own, products/kapitallebensversicherung/product-spec.md, footnote 89;
    a contract with the status ``waiver`` is waived as a whole from the valuation date, footnote 90
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if prem_status() == "waiver":                                    # noqa: F821
        if di_waiver() != 1:                                         # noqa: F821
            raise ValueError("prem_status waiver needs di_waiver = 1 (the waiver of premium insured)")
        return pols_prem_base(t)                                     # noqa: F821
    if di_waiver() != 1 or t <= t_start():                           # noqa: F821
        return 0.0
    prev = t - 1
    new = 0.0
    if duration_mth(prev) < prem_term_m() and rider_in_force("di", prev):  # noqa: F821
        new = (pols_prem_base(prev) - pols_waiver(prev)) * di_waiver_inc_m()  # noqa: F821
    if termfix():                                                    # noqa: F821
        surv = 1.0 - mort_rate_mth(prev)                             # noqa: F821
    else:
        surv = 1.0 - joint_mort_rate_mth(prev)                       # noqa: F821
    return (pols_waiver(prev) + new) * surv * (1.0 - lapse_rate_mth(prev))  # noqa: F821


def care_annuity_prem_share():
    """The premium of the care rider's annuity as a share of the annual annuity ``care_rider_annuity``, 2 %: an item of
    ``param_tariff_type.csv``, read by :func:`rider_prem_inst_pp` for the rider ``care`` (product-spec.md footnote 95)."""
    return param("care_annuity_prem_share")                          # noqa: F821


def care_annuity_inc_m(t):
    """The monthly rate at which a policy in force becomes care-dependent and so receives the care annuity, in month t
    (product-spec.md footnote 95): zero where the attained age :func:`age` of month t is below ``care_annuity_min_age``
    (60, an item of ``param_tariff_type.csv``); from that age the geometric twelfth of the annual incidence
    ``care_annuity_incidence`` (0,2 %) of ``param_tariff_type.csv``. Read by :func:`pols_care_annuity`.
    """
    if age(t) < float(param("care_annuity_min_age")):                # noqa: F821
        return 0.0
    q = param("care_annuity_incidence")                              # noqa: F821
    return 1.0 - (1.0 - q) ** (1.0 / 12.0)


def pols_care_annuity(t):
    """The policies in claim for the care annuity at the start of month t (product-spec.md footnote 95): the policies in
    force that became care-dependent while the rider stood in the premium term. Zero where the model point's
    ``care_rider_annuity`` is 0, before the frame opens and at the valuation date.

    Each month t - 1 of the premium term, while the rider stands (:func:`rider_in_force`), a fraction
    :func:`care_annuity_inc_m` of the policies in force that are not yet in claim becomes care-dependent. The claimed
    policies leave with the decrements of the in-force count (the joint mortality, the termfix mortality under termfix,
    and the lapse), as :func:`pols_dis_annuity` does. A claim is not ended by the premium term.

    Override reason: the care annuity is paid on a claim ledger of its own, products/kapitallebensversicherung/product-spec.md, footnote 95
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if care_rider_annuity() <= 0.0 or t <= t_start():                # noqa: F821
        return 0.0
    prev = t - 1
    new = 0.0
    if duration_mth(prev) < prem_term_m() and rider_in_force("care", prev):  # noqa: F821
        new = (pols_if(prev) - pols_care_annuity(prev)) * care_annuity_inc_m(prev)  # noqa: F821
    if termfix():                                                    # noqa: F821
        surv = 1.0 - mort_rate_mth(prev)                             # noqa: F821
    else:
        surv = 1.0 - joint_mort_rate_mth(prev)                       # noqa: F821
    return (pols_care_annuity(prev) + new) * surv * (1.0 - lapse_rate_mth(prev))  # noqa: F821


def pols_survivor_annuity(t):
    """The claims of the survivors' annuity at the start of month t (product-spec.md footnote 96): the policies whose
    insured died while the rider stood, each of them a claim paying the annual annuity to the end of the policy. Zero
    where the model point's ``survivor_rider_annuity`` is 0, before the frame opens and at the valuation date.

    Each month t - 1 the deaths of the month, :func:`pols_death`, enter the ledger where the rider stands
    (:func:`rider_in_force`). The ledger has no decrement: the insured is dead and the annuity runs on to the end of the
    policy; the survivors' own mortality is not modelled. Under termfix :func:`pols_death` is 0, so the ledger stays 0
    there (product-spec.md footnote 74), as the term rider's sum is not paid on death there either.

    Override reason: the survivors' annuity is paid on a claim ledger that the deaths feed, products/kapitallebensversicherung/product-spec.md, footnote 96
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if survivor_rider_annuity() <= 0.0 or t <= t_start():            # noqa: F821
        return 0.0
    prev = t - 1
    new = 0.0
    if rider_in_force("survivor", prev):                             # noqa: F821
        new = pols_death(prev)                                       # noqa: F821
    return pols_survivor_annuity(prev) + new


def accident_death_share():
    """The share of the deaths that are accidental deaths and pay the accident rider's sum (*Unfalltod*), 5 %: an item of
    ``param_tariff_type.csv``, read by :func:`rider_benefit_pp` for the rider ``accident`` (product-spec.md footnote 92)."""
    return param("accident_death_share")                             # noqa: F821


def accident_prem_rate():
    """The annual premium of the accident rider as a share of its sum ``accident_rider_sum``, 0,8 per mille: an item of
    ``param_tariff_type.csv``, read by :func:`rider_prem_inst_pp` for the rider ``accident`` (product-spec.md footnote 92)."""
    return param("accident_prem_rate")                               # noqa: F821


def rider_base_prem_inst_pp(rider, t):
    """The base premium of the riders per paying policy at the start of month t, on the contractual sums and annuities (the
    premium of the increases of the dynamic is :func:`rider_prem_inst_pp`, footnote 120). The premium of the disability rider,
    two charges added (footnote 89 and
    footnote 91): the waiver of premium, 3 % of the contract's instalment where the model point insures it
    (``di_waiver`` 1); and the disability annuity, 4 % of the annual annuity ``di_rider_annuity`` a year, in the
    instalments of the contract (``instalments_mth``) in the months a premium instalment falls due and flows, on a regular
    premium only (a single premium carries none). Zero in a month in which no instalment falls due, and zero for every
    other rider.

    The rider ``accident`` (footnote 92) has its premium of its own: 0,8 per mille of its sum ``accident_rider_sum`` a year,
    in the instalments of the contract in the months they fall due and flow, on a regular premium only.

    The rider ``risk`` (footnote 93) is priced on the tariff's table: the first-order death rate of the premium basis at
    the attained age of month t (:func:`mort_rate_tariff`, purpose ``prem``) times its sum ``risk_rider_sum`` a year, in
    the same instalments and on a regular premium only.

    The rider ``care`` (footnote 95) has the premium of its annuity: 2 % of the annual annuity ``care_rider_annuity`` a year,
    in the same instalments and on a regular premium only.

    Override reason: the waiver of premium and the annuity are priced by the disability rider's own premium, products/kapitallebensversicherung/product-spec.md, footnotes 89 and 91;
    the accidental death rider has its own premium, products/kapitallebensversicherung/product-spec.md, footnote 92;
    the term rider is priced on the tariff's table, products/kapitallebensversicherung/product-spec.md, footnote 93;
    the care rider's annuity is priced by its own premium, products/kapitallebensversicherung/product-spec.md, footnote 95
    """
    if rider == "risk":                                              # noqa: F821
        if prem_form() == "regular" and prem_due(t) and prem_flows(t):  # noqa: F821
            return mort_rate_tariff(t, "prem") * risk_rider_sum() / instalments_mth(t)  # noqa: F821
        return 0.0
    if rider == "accident":                                          # noqa: F821
        if prem_form() == "regular" and prem_due(t) and prem_flows(t):  # noqa: F821
            return accident_prem_rate() * accident_rider_sum() / instalments_mth(t)  # noqa: F821
        return 0.0
    if rider == "care":                                              # noqa: F821
        if care_rider_annuity() > 0.0 and prem_form() == "regular" and prem_due(t) and prem_flows(t):  # noqa: F821
            return care_annuity_prem_share() * care_rider_annuity() / instalments_mth(t)  # noqa: F821
        return 0.0
    if rider != "di":                                                # noqa: F821
        return 0.0
    p = 0.0
    if di_waiver() == 1:                                             # noqa: F821
        p = di_waiver_prem_share() * prem_inst_pp(t)                 # noqa: F821
    if di_rider_annuity() > 0.0 and prem_form() == "regular" and prem_due(t) and prem_flows(t):  # noqa: F821
        p = p + di_annuity_prem_share() * di_rider_annuity() / instalments_mth(t)  # noqa: F821
    return p


def rider_prem_inst_pp(rider, t):
    """The premium of the rider per paying policy at the start of month t: the base premium of
    :func:`rider_base_prem_inst_pp` (footnotes 89, 91 to 93 and 95), plus, where the dynamic raises the sums and annuities of
    the riders, the premium that buys the increases, :func:`rider_inc_prem_annual_pp` (footnote 120). The increases are paid
    in the instalments of a regular premium in the months they fall due and flow, as the base premium is; a single premium
    carries none.

    Override reason: the riders' sums and annuities rise with the sum of the contract, and each increase is paid for by its own
    premium, products/kapitallebensversicherung/product-spec.md, footnote 120
    """
    p = rider_base_prem_inst_pp(rider, t)                            # noqa: F821
    if prem_form() == "regular" and prem_due(t) and prem_flows(t):  # noqa: F821
        p = p + rider_inc_prem_annual_pp(rider, duration(t)) / instalments_mth(t)   # noqa: F821
    return p


def rider_benefit_pp(rider, t):
    """The benefit of the rider per policy in force at the start of month t, two parts added: the premium the rider pays on
    the waived policies (footnote 89), the instalment times the share of the in-force that is waived; and the disability
    annuity (footnote 91), a twelfth of ``di_rider_annuity`` times the share of the in-force that is in claim
    (:func:`pols_dis_annuity`). The rider ``accident`` pays its sum on the accidental share of the deaths, the death rate of
    :func:`joint_mort_rate_mth` times the sum and :func:`accident_death_share` (footnote 92). The rider ``risk`` pays its
    sum on every death, the death rate of :func:`joint_mort_rate_mth` times ``risk_rider_sum`` (footnote 93). The advance
    on a critical illness ``ci`` is :func:`ci_benefit_pp` (footnote 94). The rider ``care`` pays a twelfth of
    ``care_rider_annuity`` times the share of the in-force in claim, :func:`pols_care_annuity` (footnote 95). The rider
    ``survivor`` pays a twelfth of ``survivor_rider_annuity`` times the share of the in-force whose insured died, the
    claims of :func:`pols_survivor_annuity` (footnote 96). Zero for every other rider.
    Multiplied by the in-force count it is the column ``claims_rider``; the waiver's part is the premium in premiums, the
    annuity's part is an outgo of ``net_cf``, the accidental death's sum and the term sum are an outgo of ``net_cf`` as well.

    Override reason: the rider's benefit is the premium it pays on the waived policies and the annuity of the claims, products/kapitallebensversicherung/product-spec.md, footnotes 89 and 91;
    the accidental death rider pays its sum on the accidental deaths, products/kapitallebensversicherung/product-spec.md, footnote 92;
    the term rider pays its sum on the deaths, products/kapitallebensversicherung/product-spec.md, footnote 93;
    the care rider pays its annuity on the claims of care-dependency, products/kapitallebensversicherung/product-spec.md, footnote 95;
    the survivors' rider pays its annuity on the deaths, products/kapitallebensversicherung/product-spec.md, footnote 96
    """
    if rider == "risk":                                              # noqa: F821
        # the term rider's sum on every death: the death rate of the joint mortality, as the contract's own deaths; under
        # termfix no death is paid on death (footnote 74), so the rider pays nothing there either
        if termfix():                                                # noqa: F821
            return 0.0
        return risk_rider_sum() * rider_sum_factor(duration(t)) * joint_mort_rate_mth(t)  # noqa: F821
    if rider == "accident":                                          # noqa: F821
        # the accident rider's sum on the accidental share of the deaths: the death rate of the joint mortality, the rate
        # that pols_death uses, times the sum and the share (footnote 92); under termfix no death is paid on death
        # (footnote 74), so the rider pays nothing there either, as pols_death is 0
        if termfix():                                                # noqa: F821
            return 0.0
        return accident_rider_sum() * rider_sum_factor(duration(t)) * accident_death_share() * joint_mort_rate_mth(t)  # noqa: F821
    if rider == "ci":                                                # noqa: F821
        # the advance on a critical illness, net of the sums the claimed policies no longer receive (footnote 94)
        return ci_benefit_pp(t)                                      # noqa: F821
    if rider == "care":                                              # noqa: F821
        # the care annuity: a twelfth of the annual annuity times the share of the in-force in claim (footnote 95)
        n = pols_if(t)                                               # noqa: F821
        if n <= 0.0 or care_rider_annuity() <= 0.0:                  # noqa: F821
            return 0.0
        return care_rider_annuity() * rider_sum_factor(duration(t)) / 12.0 * pols_care_annuity(t) / n  # noqa: F821
    if rider == "survivor":                                          # noqa: F821
        # the survivors' annuity: a twelfth of the annual annuity times the share of the in-force whose insured died
        # (footnote 96)
        n = pols_if(t)                                               # noqa: F821
        if n <= 0.0 or survivor_rider_annuity() <= 0.0:              # noqa: F821
            return 0.0
        return survivor_rider_annuity() * rider_sum_factor(duration(t)) / 12.0 * pols_survivor_annuity(t) / n  # noqa: F821
    if rider != "di":                                                # noqa: F821
        return 0.0
    n = pols_if(t)                                                   # noqa: F821
    if n <= 0.0:
        return 0.0
    b = 0.0
    if di_waiver() == 1:                                             # noqa: F821
        b = prem_inst_pp(t) * pols_waiver(t) / n                     # noqa: F821
    if di_rider_annuity() > 0.0:                                     # noqa: F821
        b = b + di_rider_annuity() * rider_sum_factor(duration(t)) / 12.0 * pols_dis_annuity(t) / n  # noqa: F821
    return b


def rider_end_mth(rider):
    """The completed policy months from which the rider has ended; the end of the premium term for the waiver of
    premium alone (footnote 89), -1 for none. With a disability annuity the rider has no end of its own (footnote 91): the
    annuity of a claim runs to the end of the policy, and the premium stops with the premium term, as its instalments do.

    The rider ``accident`` (footnote 92) stands only while the premium runs: it ends at the end of the premium term on a
    regular premium, and on a single premium it does not stand at all (0). The rider ``risk`` (footnote 93) does the same.

    Override reason: the waiver of premium runs to the end of the premium payment (Ende der Beitragszahlung), and the disability annuity runs to the Ablauf, products/kapitallebensversicherung/product-spec.md, footnotes 89 and 91;
    the accidental death rider and the term rider run with the premium, products/kapitallebensversicherung/product-spec.md, footnotes 92 and 93
    """
    if rider in ("accident", "risk"):                                # noqa: F821
        if prem_form() != "regular":                                 # noqa: F821
            return 0
        return prem_term_m()                                         # noqa: F821
    if rider == "di" and di_waiver() == 1 and di_rider_annuity() <= 0.0:  # noqa: F821
        return prem_term_m()                                         # noqa: F821
    return -1


def riders():
    """The riders of the core, and the advance on a critical illness ``ci`` (product-spec.md footnote 94): a benefit
    of the contract's sum, not a rider with a premium of its own, that stands for the whole policy.

    Override reason: the advance on a critical illness is a benefit of the sum on a claim ledger of its own, products/kapitallebensversicherung/product-spec.md, footnote 94
    """
    return ("risk", "accident", "di", "care", "survivor", "ci")


def rider_agreed_other(rider):
    """Whether the contract insures a rider outside the core's :func:`riders`: the advance on a critical illness ``ci``,
    where :func:`ci_share` is above 0 (footnote 94). Every other name raises ``ValueError``, as in the core.

    Override reason: the advance is insured by its share of the sum, products/kapitallebensversicherung/product-spec.md, footnote 94
    """
    if rider == "ci":                                                # noqa: F821
        return ci_share() > 0.0                                      # noqa: F821
    raise ValueError("invalid rider")


def rider_prem_states(rider):
    """The premium states in which the rider stands. The advance ``ci`` stands in every state of the contract, since
    it is a benefit of the policy and not of its premium (footnote 94); the survivors' annuity ``survivor`` stands in every
    state as well, its claim running to the end of the policy (footnote 96); every other rider stands in ``paying`` only.

    Override reason: the advance on a critical illness and the survivors' annuity run to the end of the policy whatever the premium state, products/kapitallebensversicherung/product-spec.md, footnotes 94 and 96
    """
    if rider in ("ci", "survivor"):                                  # noqa: F821
        return ("paying", "complete", "paid_up", "deferred", "paused", "arrears", "waiver", "dormant")
    return ("paying",)


def ci_share():
    """The share of the sum insured paid early on a critical illness, from the model point's ``ci_share``; 0 for none.
    Above 0 the contract takes the advance (footnote 94), see :func:`ci_benefit_pp`."""
    return float(model_point()["ci_share"])                          # noqa: F821


def ci_incidence_factor():
    """The annual incidence of a critical illness as a multiple of the annual death probability, 1,5: an item of
    ``param_tariff_type.csv``, read by :func:`ci_inc_m` (footnote 94)."""
    return param("ci_incidence_factor")                              # noqa: F821


def ci_death_rate_mth(t):
    """The monthly death rate on which the critical illness incidence is struck: the contract's own decrement, the joint
    rate :func:`joint_mort_rate_mth`, and under termfix the rate :func:`mort_rate_mth`, the table's death rate there."""
    if termfix():                                                    # noqa: F821
        return mort_rate_mth(t)                                      # noqa: F821
    return joint_mort_rate_mth(t)                                    # noqa: F821


def ci_inc_m(t):
    """The monthly rate at which a policy in force that has not yet claimed takes the advance (footnote 94): the annual
    death probability q of the month's rate m, ``1 - (1 - m)^12``, times :func:`ci_incidence_factor`, capped at 1, turned
    into a monthly rate as the geometric twelfth."""
    q = 1.0 - (1.0 - ci_death_rate_mth(t)) ** 12.0                   # noqa: F821
    q_ci = min(1.0, ci_incidence_factor() * q)                       # noqa: F821
    return 1.0 - (1.0 - q_ci) ** (1.0 / 12.0)


def pols_ci(t):
    """The policies in force at the start of month t that have taken the advance on a critical illness (footnote 94).

    Each month a fraction :func:`ci_inc_m` of the policies in force that have not yet claimed takes it. The claimed ones stay
    in :func:`pols_if` with the reduced sum and leave with the decrements of the in-force count, the joint mortality (none
    under termfix, where the death does not leave the in-force) and the lapse, as :func:`pols_dis_annuity` does. Zero where
    the model point's ``ci_share`` is 0, before the frame opens and at the valuation date.

    Override reason: the advance is paid on a claim ledger of its own, so that each policy takes it once, products/kapitallebensversicherung/product-spec.md, footnote 94
    """
    if t < t_start() or t > proj_len():                              # noqa: F821
        return 0.0
    if ci_share() <= 0.0 or t <= t_start():                          # noqa: F821
        return 0.0
    prev = t - 1
    new = (pols_if(prev) - pols_ci(prev)) * ci_inc_m(prev)           # noqa: F821
    surv = 1.0 if termfix() else 1.0 - joint_mort_rate_mth(prev)     # noqa: F821
    return (pols_ci(prev) + new) * surv * (1.0 - lapse_rate_mth(prev))  # noqa: F821


def ci_benefit_pp(t):
    """The advance on a critical illness per policy in force at the start of month t (product-spec.md footnote 94):
    ``ci_share()`` times ``S new / n - f (SD q_d + S m)``, where S is the guaranteed sum :func:`sum_insured_pp` of the
    policy year, SD its death sum ``S x death_ratio()``, n the policies in force, new the policies taking the advance this
    month, f the claimed share ``pols_ci / pols_if``, q_d the death rate of the claims (0 under termfix, footnote 74) and
    m the maturing share ``pols_maturity / pols_if``. The first term is the advance paid; the second the death and maturity
    sums the claimed policies no longer receive, since their sum falls by the advance. Multiplied by the in-force count it
    is the rider's outgo in :func:`claims_rider`.

    The reserves, the surrender values and the premium do not read the reduced sum (the reserve checks stay as they are),
    so the reduction is a cash-flow correction only; see the technical-notes.

    Override reason: the advance falls on the claim ledger and the sum of the claimed policies falls by it, products/kapitallebensversicherung/product-spec.md, footnote 94
    """
    n = pols_if(t)                                                   # noqa: F821
    if ci_share() <= 0.0 or n <= 0.0:                                # noqa: F821
        return 0.0
    s = sum_insured_pp(duration(t))                                  # noqa: F821
    f = pols_ci(t) / n                                               # noqa: F821
    new = (n - pols_ci(t)) * ci_inc_m(t)                             # noqa: F821
    q_d = 0.0 if termfix() else joint_mort_rate_mth(t)               # noqa: F821
    m = pols_maturity(t) / n                                         # noqa: F821
    return ci_share() * (s * new / n - f * (s * death_ratio() * q_d + s * m))  # noqa: F821


def rider_surplus_share():
    """The share of the premium income of all riders of a policy year that is declared as surplus of the main contract,
    from the item ``rider_surplus_share`` of ``param_tariff_type.csv``; 0 where the task sets none (product-spec.md
    footnote 97), so that no shipped point moves."""
    return float(param("rider_surplus_share"))                       # noqa: F821


def rider_surplus_pp(k):
    """The surplus the riders of policy year k add to the contract's surplus, per policy, in euros (product-spec.md
    footnote 97): :func:`rider_surplus_share` times the premium income of all riders in the year, the twelve months of
    :func:`rider_premiums`, divided by the policies in force at the start of the year (:func:`pols_if` at ``12 k``).
    The division undoes the weight of the year's balance, as :func:`av_sur` multiplies it back by that count, so that
    the year's aggregate is the share of the rider premium income. Zero where the share is 0, before the frame opens and
    where no policy is in force at the start of the year.

    It enters :func:`surplus_credit_pp` beside the contract's own surplus, so it is applied by the contract's
    :func:`surplus_use`: under ``ansammlung`` it accrues to the *Ueberschussguthaben* of the main contract, under the other
    uses it is allocated as their surplus is. The surplus ledger :func:`check_surplus_roll_fwd` reads it through
    :func:`surplus_credit_pp`, so it is not a new leg of that check.
    """
    share = rider_surplus_share()                                    # noqa: F821
    if share <= 0.0 or k < k_start():                                # noqa: F821
        return 0.0
    n = pols_if(12 * k)                                              # noqa: F821
    if n <= 0.0:                                                     # noqa: F821
        return 0.0
    prem = sum((rider_premiums(t) for t in range(max(t_start(), 12 * k), min(12 * k + 12, proj_len()))),  # noqa: F821
               0.0)
    return share * prem / n


# --- benefits --------------------------------------------------------------

def av_sur_close_pp(t):
    """The *Überschussguthaben* per policy **standing at the end of month t**, in euros.

    ``av_sur_pp(duration(t) + 1)`` in an anniversary month and ``av_sur_pp(duration(t))`` in
    every other — the balance a claim leaving at the end of that month is actually paid.

    **This is the rule for every time-varying benefit leg on this model, and it is what the
    monthly grid is for.** The *Überschussdeklaration* is an annual act: § 153 VVG's
    entitlement is settled once a year, the rates are declared for a *Versicherungsjahr* and
    the credit lands at the anniversary.  A death or surrender in March is therefore paid the
    balance that was standing at the last anniversary, not the one the coming anniversary will
    produce.  The annual-step model this replaced could only pay a March exit the December
    balance, which is a forward-looking payment at a date it is not yet due; it did so because
    on that grid the exit and the crediting were the same instant.

    The balance itself is not accrued pro rata: a *pro rata temporis* accrual of the balance, crediting a twelfth
    of the year's declared surplus in each month, remains a **variant and not the base**. What a leaver does get
    in the year is the pro rata share of the declared surplus, paid as a separate leg on exit,
    :func:`surplus_prorata_pp` (product-spec.md footnote 113); the balance and the ledgers of the continuing
    contracts are not changed by it.
    """
    k = duration(t)
    return av_sur_pp(k + 1) if is_anniv(t) else av_sur_pp(k)


def bonus_si_close_pp(t):
    """The bonus sum insured per policy standing at the end of month t, in euros.

    ``bonus_si_pp(duration(t) + 1)`` in an anniversary month and ``bonus_si_pp(duration(t))``
    otherwise, on :func:`av_sur_close_pp`'s rule: the *Bonussystem* buys its paid-up cover out
    of the year's declared surplus, so the purchase falls at the anniversary too.
    """
    k = duration(t)
    return bonus_si_pp(k + 1) if is_anniv(t) else bonus_si_pp(k)


def term_bonus_close_pp(t):
    """The accrued *Schlussüberschussanteil* per policy at the end of month t, in euros.

    ``term_bonus_pp(duration(t) + 1)`` in an anniversary month and
    ``term_bonus_pp(duration(t))`` otherwise.  The *Schlussüberschussanteilsatz* is declared
    for a *Versicherungsjahr* and accrues on that year's closing *Deckungskapital*, so it
    lands at the anniversary like the rest.
    """
    k = duration(t)
    return term_bonus_pp(k + 1) if is_anniv(t) else term_bonus_pp(k)


def surplus_prorata_pp(t):
    """The pro rata share of the declared surplus of the policy year, per policy, in euros, that a claim leaving
    at the end of month t carries: ``(duration_mth(t) % 12 + 1) / 12`` times the year's declared surplus
    ``surplus_credit_pp(k) + surplus_direct_pp(k)``, where ``k = duration(t)`` and the *Direktgutschrift* is included
    with the allocated surplus, the year's surplus being one declaration.

    It counts the months of the *Versicherungsjahr* that have run by the end of month t, the *abgelaufene Monate*,
    and it is zero in an anniversary month: there the year's declared surplus is already in the closing balances
    (:func:`av_sur_close_pp`, :func:`bonus_si_close_pp`) or paid at the anniversary (:func:`surplus_paid_pp`,
    :func:`direct_paid_pp`), so nothing is counted twice, and the share rises to the whole at the anniversary
    without a jump in the benefit. Zero in the *Wartezeit* of the surplus, since the declared surplus is then zero.

    The share is a payment to the leaver. It is not a balance of the continuing contracts, so no ledger of
    :func:`check_surplus_roll_fwd_resid` carries it.

    Override reason: a contract that leaves in the year is paid the part of the year's declared surplus that its
    months have earned, products/kapitallebensversicherung/product-spec.md, footnote 113
    """
    if is_anniv(t):                                                  # noqa: F821
        return 0.0
    k = duration(t)                                                  # noqa: F821
    declared = surplus_credit_pp(k) + surplus_direct_pp(k)           # noqa: F821
    return declared * (duration_mth(t) % 12 + 1) / 12.0              # noqa: F821


def term_bonus_wait_years():
    """The *Wartezeit* of the *Schlussüberschussanteil* on death and on surrender, in years: the policy term
    :func:`policy_term_m` over ``term_bonus_wait_divisor`` (3, one third of the term), but at most
    ``term_bonus_wait_max_years`` (10). Read by :func:`term_bonus_pay_share`.

    Override reason: the terminal share is paid on death and on surrender only once a third of the term has run,
    and at most after ten years, products/kapitallebensversicherung/product-spec.md, footnote 111
    """
    term = policy_term_m() / 12.0                                    # noqa: F821
    divisor = float(param("term_bonus_wait_divisor"))                # noqa: F821
    max_years = float(param("term_bonus_wait_max_years"))            # noqa: F821
    return min(term / divisor, max_years)


def term_bonus_pay_share(t):
    """The share of the accrued *Schlussüberschussanteil* that a death or a surrender at the end of month t pays:
    zero while the policy years completed at the end of month t (``duration(t)``, one more in an anniversary
    month, as :func:`term_bonus_close_pp` counts them) are fewer than :func:`term_bonus_wait_years`; from then on the completed years over the policy term, pro rata
    (*anteilig*), capped at one. The *Ablauf* is not affected: it pays the whole share (:func:`maturity_total_pp`).

    Override reason: the *Schlussüberschussanteil* is paid on death and on surrender only after a third of the term
    and at most after ten years, then pro rata, products/kapitallebensversicherung/product-spec.md, footnote 111
    """
    term = policy_term_m() / 12.0                                    # noqa: F821
    if term <= 0.0:
        return 1.0
    done = duration(t) + (1 if is_anniv(t) else 0)                   # noqa: F821
    if done < term_bonus_wait_years():
        return 0.0
    return min(1.0, done / term)


def term_bonus_paid_pp(t):
    """The accrued *Schlussüberschussanteil* per policy at the end of month t that a death or a surrender pays, in euros:
    :func:`term_bonus_close_pp` times :func:`term_bonus_pay_share`. Read by :func:`death_surplus_pp`,
    :func:`surr_value_pp` (with ``term_surr_share`` = 1) and :func:`call_value_pp`. The balance itself,
    :func:`term_bonus_close_pp`, is unchanged, and :func:`maturity_total_pp` still reads it whole.

    Override reason: the terminal share is paid on death and on surrender only from the Wartezeit of
    :func:`term_bonus_wait_years` on, pro rata, products/kapitallebensversicherung/product-spec.md, footnote 111
    """
    return term_bonus_close_pp(t) * term_bonus_pay_share(t)          # noqa: F821


def res_guar_close_pp(t):
    """G(t): the § 169 VVG guaranteed value **standing at the end of month t**, per policy.

    ``res_guar_pp(duration(t))`` in an anniversary month and ``res_guar_pp(duration(t) - 1)``
    in every other — the value struck at the **last** anniversary, which is what an
    administration system holds and what a mid-year surrender is quoted.

    § 169 Abs. 3 VVG strikes the value "zum Schluss der laufenden Versicherungsperiode", and
    § 12 VVG makes that period follow the *Zahlweise*, so on a monthly-paying contract the
    statute would strike it monthly.  **This function does not strike it monthly, and says so**: a monthly § 169
    value needs a monthly *Deckungskapital*, and the tariff defines the *Rechnungsgrundlagen der Prämienkalkulation*
    on an annual *Rechnungszins* and an annual first-order table.  The surrender leg of a **monthly payer** reads
    the linear interpolation between the two anniversaries instead, :func:`surr_guar_close_pp` (product-spec.md
    footnote 116); here it is the value of the last anniversary.  What the monthly grid does remove is the opposite and worse
    error, which the annual grid had to make — paying a surrender in the first month of a
    policy year the value that year will close at.

    In the first eleven months of the contract ``res_guar_pp(-1)`` is the § 169 value at issue,
    which on a *gezillmert* contract is exactly zero: a surrender inside the first policy year
    is paid the accumulated *Überschussguthaben* and nothing guaranteed, which is the
    consumer fact this product is best known for.
    """
    k = duration(t)
    return res_guar_pp(k) if is_anniv(t) else res_guar_pp(k - 1)


def surr_month_interp_active(t):
    """Whether the guaranteed leg of the *Rückkaufswert* in month t is interpolated between the two anniversaries:
    true where the item ``surr_month_interp`` of ``param_tariff_type.csv`` is 1 and the contract pays its premium
    monthly in month t, ``instalments_mth(t) == 12``.

    Override reason: a monthly payer's *Rückkaufswert* between two anniversaries is the § 169 value interpolated
    linearly in the months run, products/kapitallebensversicherung/product-spec.md, footnote 116
    """
    return float(param("surr_month_interp")) > 0.5 and instalments_mth(t) == 12  # noqa: F821


def surr_guar_close_pp(t):
    """The guaranteed § 169 value of a surrender or a call standing at the end of month t, per policy, in euros.

    Where :func:`surr_month_interp_active` does not hold, :func:`res_guar_close_pp`, the value of the last
    anniversary. Otherwise, with ``k = duration(t)`` and ``m = duration_mth(t) % 12 + 1`` the months of the policy
    year that have run by the end of month t, the value is the linear interpolation
    ``G(k - 1) + (G(k) - G(k - 1)) * m / 12`` with ``G`` = :func:`res_guar_pp`. It is one twelfth of the year's
    accrual above ``G(k - 1)`` in the first month of the year and ``G(k)`` in the anniversary month (``m`` = 12), so
    it reaches the closing value at the anniversary without a jump. Only the guaranteed leg is interpolated; the balances stay at the last
    anniversary (:func:`av_sur_close_pp`).

    Override reason: a monthly payer's guaranteed *Rückkaufswert* in a month between two anniversaries is the § 169
    value interpolated linearly in the months run, products/kapitallebensversicherung/product-spec.md, footnote 116
    """
    if not surr_month_interp_active(t):                              # noqa: F821
        return res_guar_close_pp(t)                                  # noqa: F821
    k = duration(t)                                                  # noqa: F821
    lo = res_guar_pp(k - 1)                                          # noqa: F821
    hi = res_guar_pp(k)                                              # noqa: F821
    return lo + (hi - lo) * (duration_mth(t) % 12 + 1) / 12.0        # noqa: F821


def death_floor_ratio():
    """The *Todesfallleistung* floor as a share of the sum insured, from the item
    ``death_floor_ratio``: 1.2 (120 %) for generations 1942, 1967 and 1987, 0 elsewhere.

    Override reason: generations 1942, 1967 and 1987 pay a death benefit of at least 120 % of the
    Versicherungssumme while a laufender Beitrag is paid, products/kapitallebensversicherung/param_keyed.csv
    """
    return float(param("death_floor_ratio"))                         # noqa: F821


def death_floor_active(k):
    """Whether the death floor applies in policy year k: the ratio is above 0, the contract is on a
    *laufender Beitrag* (``prem_term_m`` is not 12, so an *Einmalbeitrag* never qualifies), and a
    premium is charged in the year (:func:`prem_pp` is positive, which is false after the
    *Beitragszahlungsdauer* and in a *beitragsfreie* year).

    The same test as :func:`risk_surplus_active`: the floor stops with the premium, so a
    *Beitragsfreistellung* and the years after the premium term pay the death benefit as they
    would without it.
    """
    return (death_floor_ratio() > 0.0                                # noqa: F821
            and prem_term_m() != 12                                  # noqa: F821
            and prem_pp(k) > 0.0)                                    # noqa: F821


def death_min_from_gen():
    """The first tariff generation to which the *Mindesttodesfallschutz* of :func:`death_min_floor_pp` applies,
    from the item ``death_min_from_gen`` of ``param_tariff_type.csv``: 2012, so every generation from 2012 on;
    0 = no such rule.

    Override reason: the death benefit of the generations from 2012 on is at least half the Beitragssumme or 10 %
    above the Deckungskapital, products/kapitallebensversicherung/product-spec.md footnote 100
    """
    return int(param("death_min_from_gen"))                          # noqa: F821


def death_min_active(k):
    """Whether the *Mindesttodesfallschutz* applies in policy year k: the rule is on (``death_min_from_gen`` above 0),
    the tariff generation is from that year on, the contract is on a *laufender Beitrag* (``prem_term_m`` is not 12,
    so an *Einmalbeitrag* never qualifies), and a premium is charged in the year (:func:`prem_pp` is positive). The
    same premium test as :func:`death_floor_active`, so a *Beitragsfreistellung* and the years after the premium term
    pay the death benefit as they would without it.

    Override reason: the death benefit of the generations from 2012 on is at least half the Beitragssumme or 10 %
    above the Deckungskapital, products/kapitallebensversicherung/product-spec.md footnote 100
    """
    from_gen = death_min_from_gen()                                  # noqa: F821
    return (from_gen > 0                                             # noqa: F821
            and int(tariff_generation()) >= from_gen                 # noqa: F821
            and prem_term_m() != 12                                  # noqa: F821
            and prem_pp(k) > 0.0)                                    # noqa: F821


def death_min_floor_pp(k):
    """The *Mindesttodesfallschutz* per claim at the start of policy year k, per policy, in euros.

    The death benefit must satisfy one of two limbs: it is at least ``death_min_bsum_share`` (one half) of the
    *Beitragssumme* :func:`beitragssumme`, or it exceeds the *Deckungskapital* :func:`res_pp` (purpose ``res``) by
    ``death_min_res_margin`` (10 %). A benefit meets at least one of them exactly when it is at least the smaller of
    the two amounts, so the floor is ``min(share x BS, (1 + margin) x DK)``, where :func:`death_min_active` holds, and
    zero elsewhere. Where the Deckungskapital is negative (the *gezillmerte* early years) the second amount is
    negative and the floor is inert, which is the statutory outcome, since the second limb is then met.

    The floor is a rule of the **claim** only, like the death floor of the generations 1942, 1967 and 1987: the
    guaranteed death sum :func:`sum_death`, the premium and the reserve do not carry it. It is applied in
    :func:`benefit_full_pp`, and its time profile is the flat one of the task (the statute lets the second limb
    run from the fifth policy year, with the margin falling to zero by the end of the term).

    Override reason: the death benefit of the generations from 2012 on is at least half the Beitragssumme or 10 %
    above the Deckungskapital, products/kapitallebensversicherung/product-spec.md footnote 100
    """
    if not death_min_active(k):                                      # noqa: F821
        return 0.0
    share = float(param("death_min_bsum_share"))                     # noqa: F821
    margin = float(param("death_min_res_margin"))                    # noqa: F821
    return min(share * beitragssumme(), (1.0 + margin) * res_pp(k, "res"))  # noqa: F821


def death_surplus_pp(t):
    """The surplus the death benefit carries at the end of month t, per policy, in euros:
    :func:`av_sur_close_pp`, :func:`bonus_si_close_pp` and the terminal share :func:`term_bonus_paid_pp` (the
    accrued share in the Wartezeit's payable share, footnote 111), the three legs :func:`benefit_full_pp` adds
    to the guaranteed leg. A death in a non-anniversary month adds the pro rata share of the year's declared
    surplus :func:`surplus_prorata_pp` (footnote 113), except under ``erlebensbonus``.

    Under ``erlebensbonus`` it is zero: the declared surplus accumulates and is paid at the *Ablauf*
    only (footnote 69), so the death benefit is the guaranteed leg and the *Todesfallbonus* alone.
    After a switch (footnote 71) the balance of each pool is in the form it was accumulated in: a pool
    of the form ``erlebensbonus`` is left out, the other pools are paid, and the bonus sum and the
    terminal bonus are left out in a year whose use is ``erlebensbonus``.
    This cell only leaves the balances out of the death benefit; the balances themselves are
    unchanged, and :func:`maturity_total_pp` and :func:`surr_value_pp` still read them.

    Override reason: under ``erlebensbonus`` the surplus raises the *Ablaufleistung* and not the
    *Todesfallleistung*, products/kapitallebensversicherung/product-spec.md, footnote 69
    """
    k = duration(t)                                                  # noqa: F821
    balances = 0.0
    for pool in ("old", "new"):
        if pool_form(pool) != "erlebensbonus":                       # noqa: F821
            close = k + 1 if is_anniv(t) else k                      # noqa: F821
            balances = balances + pool_value_pp(pool, close)         # noqa: F821
    if surplus_use_of(k) == "erlebensbonus":                         # noqa: F821
        return balances
    # the pro rata share of the year's declared surplus of a death in the year (footnote 113); none under erlebensbonus
    return balances + bonus_si_close_pp(t) + term_bonus_paid_pp(t) + surplus_prorata_pp(t)


def benefit_full_pp(t):
    """The full death benefit per claim in month t, before the § 161 VVG substitution.

    The guaranteed *Todesfallleistung* plus **the three surplus balances standing at the end
    of the month**: the *Überschussguthaben*, the bonus sum insured and the accrued
    *Schlussüberschussanteil*, each through the closing rule of :func:`av_sur_close_pp`, which
    :func:`death_surplus_pp` carries (zero under ``erlebensbonus``, footnote 69), and the
    *Todesfallbonus* of :func:`death_bonus_close_pp` (footnote 66), which is zero unless
    ``surplus_use`` = ``todesfallbonus``.  The
    surplus is added to the death benefit whole - the two benefits of a *gemischte
    Versicherung* differ only in their guaranteed leg.

    The guaranteed leg carries no timing question at all: it is a **sum**, not a balance.  A
    *beitragsfrei* contract's is ``bfz_si_pp() * death_ratio()`` instead of ``sum_death()``.

    The *Sockelbetrag* :func:`sockel_pp` is paid on death in every case, whatever ``bwr_rate`` says: no
    entitlement to the participation is modelled on death, so the base amount is paid whole and is the
    participation on death (footnote 73). It is added to the surplus and the bonus before the floor, as the
    surplus is, so the floor credits it too.

    The *Beteiligung an den Bewertungsreserven* from the key, :func:`bwr_key_part_pp` of the month of death, is
    added after the floors, in addition to everything else and not credited against them (footnote 127).

    The floor of :func:`death_floor_active`: while a *laufender Beitrag* is paid, the death benefit
    is the larger of ``death_floor_ratio() * sum_assured()`` and the sum above, so the surplus
    balances are **credited against** the 120 % and do not add to it.  The floor is a rule of the
    benefit only: :func:`sum_death`, the tariff's and the reserve's death sum, does not carry it.

    The *Mindesttodesfallschutz* of :func:`death_min_floor_pp` (generations from 2012 on, product-spec.md
    footnote 100) is a second floor of the same kind: the larger of the benefit and the smaller of half the
    *Beitragssumme* and 110 % of the *Deckungskapital*, while :func:`death_min_active` holds.

    Override reason: the death benefit of generations 1942, 1967 and 1987 is at least 120 % of the
    Versicherungssumme while a laufender Beitrag is paid, products/kapitallebensversicherung/technical-notes.md, "The death floor of generations 1942, 1967 and 1987"
    """
    si = sum_insured_pp(duration(t))                                 # noqa: F821
    benefit = (si * death_ratio() + death_surplus_pp(t)
               + death_bonus_close_pp(t) + sockel_pp())                            # noqa: F821
    if death_floor_active(duration(t)):                              # noqa: F821
        benefit = max(benefit, death_floor_ratio() * sum_assured_pause() * (1.0 - pu_share(duration(t))))  # noqa: F821
    # the Mindesttodesfallschutz of the generations from 2012 on, credited against the surplus like the 120 %
    benefit = max(benefit, death_min_floor_pp(duration(t)))          # noqa: F821
    # the Beteiligung an den Bewertungsreserven from the key, paid in addition on a death in month t, with the key of
    # that month (product-spec.md footnote 127); zero where bwr_key_init is 0, and not credited against the floors
    return benefit + bwr_key_part_pp(t)                              # noqa: F821


def wait_years():
    """The *Wartezeit* in whole policy years, from the item ``sterbegeld_wait_years`` of the product's
    tables: 2 for the tariff ``sterbegeld`` (``param_keyed.csv``), 0 for every other tariff, 0 = no Wartezeit.

    Override reason: the tariff sterbegeld pays only the premiums paid on a death in its first two policy years,
    products/kapitallebensversicherung/product-spec.md, footnote 80
    """
    return float(param("sterbegeld_wait_years"))                     # noqa: F821


def wait_accident_share():
    """The share of the deaths in the *Wartezeit* that are accidental deaths and pay the full benefit, from the item
    ``sterbegeld_accident_share``: 0.05 for the tariff ``sterbegeld`` (``param_keyed.csv``), 0 elsewhere.

    Override reason: an accidental death in the first two years of the tariff sterbegeld pays the full benefit,
    products/kapitallebensversicherung/product-spec.md, footnote 80
    """
    return float(param("sterbegeld_accident_share"))                 # noqa: F821


def death_leg_pp(t):
    """The death claim per claim in month t on the non-suicide share, per policy, in euros, after the set-off.

    Outside the *Wartezeit* this is the full death benefit, ``max(0, benefit_full_pp(t) + deposit_bal_pp(t) -
    setoff_pp(t))``, as it has always been. Inside it (``duration(t) < wait_years()``, a tariff with a Wartezeit) a
    death pays **the premiums paid to date** instead: ``max(0, prem_cum_pp(t) + deposit_bal_pp(t) - setoff_pp(t))``,
    the *aufgelaufene Beitragssumme* of :func:`prem_cum_pp` with the same deposit and the same set-off, except that
    an accidental death, a share ``wait_accident_share()`` of the deaths in the window, pays the full benefit above.
    The leg is the weighted sum of the two, with the weights ``wait_accident_share()`` and one minus it.

    The § 161 VVG substitution of :func:`benefit_death_pp` stands on top of this leg, so the suicide share of the
    window is still paid the surrender value and the rest of the window's deaths the leg here.

    Under the tariff erleben_brg (:func:`erleben_brg`) the leg is the premiums paid to date on every death, in every
    policy year, with no accident share and no full benefit (product-spec.md footnote 81).

    Under the tariff kapitalisierung (:func:`kapitalisierung`) the leg is the *Guthaben* :func:`kapital_guthaben_pp` on
    every death, in place of the sum and of the premium refund (product-spec.md footnote 84).

    Under :func:`premium_refund` (every tariff, footnote 82) the full benefit in the sum is the larger of the
    *Todesfallleistung* and :func:`prem_cum_pp`, so the premiums are refunded only where they exceed the benefit;
    the Wartezeit's refund is the premiums in any case and is not raised by it.

    Override reason: the tariff sterbegeld pays the premiums paid in its first two policy years on a death that is
    not an accident, products/kapitallebensversicherung/product-spec.md, footnote 80; the tariff erleben_brg pays the
    premiums paid to date on every death, products/kapitallebensversicherung/product-spec.md, footnote 81; every
    tariff pays the larger of the benefit and the premiums paid to date, footnote 82
    """
    arr = setoff_pp(t)                                               # noqa: F821
    dep = deposit_bal_pp(t)                                          # noqa: F821
    if kapitalisierung():                                            # noqa: F821
        # the tariff kapitalisierung pays its Guthaben on every death, no sum and no premium refund
        # (product-spec.md footnote 84)
        return max(0.0, kapital_guthaben_pp(t) + dep - arr)          # noqa: F821
    if erleben_brg():                                                # noqa: F821
        # the tariff erleben_brg refunds the premiums paid to date on every death, in every policy year
        # (product-spec.md footnote 81); no sum, no surplus balance and no death floor is paid on it
        return max(0.0, prem_cum_pp(t) + dep - arr)                  # noqa: F821
    sum_claim = benefit_full_pp(t)                                   # noqa: F821
    if premium_refund():                                             # noqa: F821
        # the premiums paid to date where they exceed the benefit (product-spec.md footnote 82)
        sum_claim = max(sum_claim, prem_cum_pp(t))                   # noqa: F821
    full = max(0.0, sum_claim + dep - arr)                           # noqa: F821
    if wait_years() > 0.0 and duration(t) < wait_years():            # noqa: F821
        refund = max(0.0, prem_cum_pp(t) + dep - arr)                # noqa: F821
        share = wait_accident_share()                                # noqa: F821
        return share * full + (1.0 - share) * refund
    return full


def benefit_exclusion_share():
    """The share of the deaths that pay the *Rückkaufswert* instead of the death benefit under the agreed exclusion
    of benefits of the model point, ``benefit_exclusion_id``: the column ``death_surr_share`` of
    *benefit_exclusion_table.csv* at the point's key, 0 for ``none``, 0,10 for ``ausschluss_a`` and 0,25 for
    ``ausschluss_b`` (product-spec.md footnote 119).

    A key the table does not hold raises a ``ValueError``; a share outside the interval from 0 to 1 raises one too.

    Override reason: the agreed exclusion of benefits pays the *Rückkaufswert* on a fixed share of the deaths,
    products/kapitallebensversicherung/product-spec.md, footnote 119
    """
    key = model_point()["benefit_exclusion_id"]                      # noqa: F821
    shares = data.benefit_exclusion_table_dict()["death_surr_share"]  # noqa: F821
    if key not in shares:
        raise ValueError("benefit_exclusion_id " + str(key) + " is not modelled in this product")
    v = float(shares[key])
    if v < 0.0 or v > 1.0:
        raise ValueError("invalid death_surr_share")
    return v


def benefit_death_pp(t):
    """What a death claim in month t actually pays, per claim, in euros.

    :func:`benefit_full_pp` from policy year 4 (``duration(t) >= 3``) onwards.  In policy
    years 1 to 3 — the **first thirty-six months** — the § 161 VVG
    *Selbsttötung* rule applies to a share ``suicide_share`` of deaths: the insurer is
    *leistungsfrei* **and must nevertheless pay the *Rückkaufswert* including
    *Überschussanteile* under § 169**.  The German rule is a benefit **substitution**, not a
    forfeiture - materially unlike art. L. 132-7 of the French code, where the cover is of no
    effect in the first year and there is no surrender value to fall back on.

    The window is measured in whole years from conclusion, so its boundary falls on an
    anniversary and ``duration(t) < 3`` is the same statement as ``t < 36``: the monthly grid
    resolves it exactly rather than approximately.

    ``suicide_share = 0.02`` **[std]** stands for "about one death in fifty inside the window
    is an excluded suicide"; no source gives a suicide share of deaths at any age.  Setting it
    to zero is a defensible variant.  Paying **nil** on the excluded share is not.

    Override reason: a death pays the full benefit, with the *Rückkaufswert* on the suicide
    share in the first three years, products/kapitallebensversicherung/technical-notes.md:821

    The non-suicide share of a death is :func:`death_leg_pp`. Under the tariff sterbegeld, in the *Wartezeit* of
    :func:`wait_years` (two policy years), it is the premiums paid to date, :func:`prem_cum_pp`, except for the
    accidental deaths of :func:`wait_accident_share` (5 %), which pay the full benefit; product-spec.md footnote 80.

    The Kriegsklausel of :func:`war_death_share` (0,1 % of the deaths, product-spec.md footnote 115) applies on top
    of the two: a war death pays the *Rückkaufswert* of :func:`surr_value_pp` in place of the death claim, in every
    policy year and every tariff but ``termfix``, and the share ``war_death_share`` of the deaths is weighted at it. It
    is a substitution of the amount, not of the count: the deaths of the decrements are unchanged.

    The premium owed and the policy loan (:func:`setoff_pp`: the premium arrears, :func:`arrears_bal_pp`, the
    deferred premiums still unpaid, :func:`deferred_prem_bal_pp`, and the loan, :func:`loan_bal_pp`) is set off
    against the death benefit, floored at zero; the *Rückkaufswert* on the suicide share is already net of it
    (:func:`surr_value_pp`).

    Override reason: the death benefit is struck net of the premium arrears and of the unpaid deferred
    premiums, products/kapitallebensversicherung/product-spec.md, footnotes 44 and 47

    The remainder of the premium deposit, :func:`deposit_bal_pp`, is paid with the benefit: it is added to
    the full benefit before the set-off, and the sum is floored at zero (decision of 2026-11-26, footnote 52).
    """
    if termfix():                                                    # noqa: F821
        return 0.0
    if duration(t) < param("suicide_years"):                         # noqa: F821
        base = ((1.0 - param("suicide_share")) * death_leg_pp(t)     # noqa: F821
                + param("suicide_share") * surr_value_pp(t))         # noqa: F821
    else:
        base = death_leg_pp(t)                                       # noqa: F821
    # the agreed exclusion of benefits: a share benefit_exclusion_share() of the deaths pays the Rueckkaufswert
    # instead, in every policy year (product-spec.md footnote 119); zero, the key none, leaves the benefit as it was
    excl = benefit_exclusion_share()                                 # noqa: F821
    if excl > 0.0:
        base = (1.0 - excl) * base + excl * surr_value_pp(t)         # noqa: F821
    # the Kriegsklausel: a share war_death_share() of the deaths pays the Rueckkaufswert instead, in every policy year
    # (product-spec.md footnote 115); zero leaves the benefit as it was
    war = war_death_share()                                          # noqa: F821
    if war <= 0.0:
        return base
    return (1.0 - war) * base + war * surr_value_pp(t)               # noqa: F821


def war_death_share():
    """The share of the deaths that are war deaths and pay the *Rückkaufswert* instead of the death benefit, from the
    item ``war_death_share`` of ``param_tariff_type.csv``: 0.001 (product-spec.md footnote 115).

    A value outside the interval from 0 to 1 raises a ``ValueError``.

    Override reason: the Kriegsklausel pays the *Rückkaufswert* on 0,1 % of the deaths,
    products/kapitallebensversicherung/product-spec.md, footnote 115
    """
    v = float(param("war_death_share"))                              # noqa: F821
    if v < 0.0 or v > 1.0:
        raise ValueError("invalid war_death_share")
    return v


def kulanz_rate():
    """The *Kulanzgutschrift* at the *Ablauf* as a share of the sum insured, from the item
    ``special_terms_kulanz_rate`` of *param_tariff_type.csv*: 1 % (footnote 56).

    A negative value raises a ``ValueError``.

    Override reason: the goodwill credit of the Sondervereinbarung ``sonder_b`` is a share of the
    sum insured, products/kapitallebensversicherung/product-spec.md, footnote 56
    """
    v = float(param("special_terms_kulanz_rate"))                    # noqa: F821
    if v < 0.0:
        raise ValueError("invalid special_terms_kulanz_rate")
    return v


def kulanz_active():
    """Whether the special terms of the contract grant the *Kulanzgutschrift*: the key ``sonder_b``
    of :func:`special_terms_key`, and no other.

    Override reason: a Sondervereinbarung that grants a goodwill credit at the Ablauf,
    products/kapitallebensversicherung/product-spec.md, footnote 56
    """
    return special_terms_key() == "sonder_b"                         # noqa: F821


def kulanz_pp(t):
    """The *Kulanzgutschrift* paid per surviving policy at the *Ablauf* in month t, in euros:
    :func:`kulanz_rate` times the sum insured :func:`sum_insured_pp` of the policy year of month t,
    where :func:`kulanz_active` holds; zero otherwise.

    It is paid only with the *Ablauf*, not on death or surrender, and it is not a term of the
    premium, so the first-order equivalence :func:`check_equivalence_resid` does not carry it.
    It is read by :func:`benefit_maturity_pp` and so enters the claims at the *Ablauf* only.

    Override reason: the goodwill credit is a payment at the Ablauf, products/kapitallebensversicherung/product-spec.md, footnote 56
    """
    if not kulanz_active():                                          # noqa: F821
        return 0.0
    return kulanz_rate() * sum_insured_pp(duration(t))               # noqa: F821


def annuitize_share():
    """The share of the *Ablaufleistung* that is handed over as *Verrentungskapital* and not paid, from the
    model point's column ``annuitize_share`` (a number from 0 to 1); 0 on every shipped point, so the
    *Ablauf* is paid in full. A value outside 0 to 1 raises a ``ValueError``.

    Read by :func:`annuity_capital_pp` and through it by :func:`benefit_maturity_pp` only.

    Override reason: part of the *Ablauf* may be taken as an annuity instead of being paid,
    products/kapitallebensversicherung/product-spec.md, footnote 63
    """
    v = float(model_point()["annuitize_share"])                      # noqa: F821
    if not 0.0 <= v <= 1.0:
        raise ValueError("invalid annuitize_share")
    return v


def annuity_capital_pp(t):
    """The *Verrentungskapital* handed over at the *Ablauf* per surviving policy, in euros: :func:`annuitize_share`
    times :func:`maturity_total_pp`, in the last projected month ``t = proj_len() - 1``; zero before it.

    The share is taken of the *Ablaufleistung* **after** the set-off of :func:`maturity_total_pp` (the premium
    arrears, the deferred premiums, the policy loan and the pause deficit), since those are owed whatever the form
    of the payout. The capital is not paid to the policyholder and is not a claim of the cash flow. It is handed to
    an annuity, whose payments and reserve lie beyond the projection, which ends at the *Ablauf*. No *Rentenfaktor*
    is applied, since none for an endowment was established (footnote 63), so the amount is the capital itself.

    Override reason: the annuitised share of the *Ablauf* leaves the cash flow as capital handed to an annuity,
    products/kapitallebensversicherung/product-spec.md, footnote 63
    """
    return annuitize_share() * maturity_total_pp(t)                  # noqa: F821


def benefit_maturity_pp(t):
    """What the *Ablauf* pays **in cash** per surviving policy at the end of the last projected month
    ``t = proj_len() - 1``, or at the anniversary of an early maturity under ``dauerabkuerzung``
    (:func:`dauerabk_month`, footnote 67); zero in every other month. It is :func:`maturity_total_pp` less
    :func:`annuity_capital_pp`, the part of the *Ablaufleistung* not handed over to an annuity (footnote 63).
    With ``annuitize_share`` 0 it is :func:`maturity_total_pp` exactly.

    Override reason: the *Ablauf* pays the sum assured plus the surplus balances, less the premium arrears
    and the unpaid deferred premiums, net of the share handed over as an annuity,
    products/kapitallebensversicherung/technical-notes.md:824 and footnote 63
    """
    return maturity_total_pp(t) - annuity_capital_pp(t)              # noqa: F821


def bwr_rate_eff():
    """The rate of the *Beteiligung an den Bewertungsreserven* this contract takes, a rate on the guaranteed value.

    Zero where the contract's *Rechnungszins* (:func:`rechnungszins`, the model point's own rate)
    is above ``bwr_rechnungszins_cap`` (2,0 %, a row of *param_tariff_type.csv*), whatever ``bwr_rate``
    says: a contract with a rate above the cap has no participation, since its *Sicherungsbedarf*
    is taken to exhaust the reserves (footnote 72). Otherwise the rate is ``bwr_rate``, which is
    zero in the base run as before. The comparison is strict, so a rate of exactly 2,0 % keeps
    ``bwr_rate``. No shipped point has a *Rechnungszins* above the cap, so no shipped point moves.

    Override reason: the participation is cut to zero for a contract whose Rechnungszins is above 2,0 %,
    products/kapitallebensversicherung/product-spec.md, footnote 72
    """
    if rechnungszins() > param("bwr_rechnungszins_cap"):             # noqa: F821
        return 0.0
    return param("bwr_rate")                                         # noqa: F821


def sockel_pp():
    """The *Sockelbetrag* per policy, in euros: the model point's column ``sockel_pp_init``, the base amount of the
    *Beteiligung an den Bewertungsreserven* the contract holds at the valuation date, a constant per policy and not
    accumulated with interest; the neutral value is 0. It is paid on the *Ablauf*, on death and on surrender
    whatever ``bwr_rate`` and :func:`bwr_rate_eff` give, and it is credited against the participation, so it is
    not paid twice (:func:`bwr_participation_pp`, footnote 73). A negative value raises a ``ValueError``.

    Override reason: the base amount of the participation is paid on every exit and credited against the
    participation, products/kapitallebensversicherung/product-spec.md, footnote 73
    """
    v = float(model_point()["sockel_pp_init"])                       # noqa: F821
    if v < 0.0:
        raise ValueError("invalid sockel_pp_init")
    return v


def bwr_participation_pp(t):
    """The *Beteiligung an den Bewertungsreserven* per policy paid at the *Ablauf* in month t, in euros: the larger of
    the entitlement :func:`bwr_rate_eff` times :func:`res_guar_close_pp` and the *Sockelbetrag* :func:`sockel_pp`.
    The base amount is paid in full and is credited against the entitlement, so the entitlement is paid only where it
    exceeds the base amount and the two are never added. With ``bwr_rate`` zero, as in the base run, the result is the
    base amount alone (footnote 73).

    Override reason: the participation paid at the Ablauf is not less than the base amount,
    products/kapitallebensversicherung/product-spec.md, footnote 73
    """
    return max(bwr_rate_eff() * res_guar_close_pp(t), sockel_pp())   # noqa: F821


def bwr_key_init():
    """The model point's ``bwr_key_init``: the key of the *Bewertungsreserven* at the Stichtag, per policy; 0 = none.

    This is the trigger of the key rule (product-spec.md footnote 126): where it is 0, the neutral value of the column,
    :func:`bwr_key` and :func:`bwr_key_part_pp` are zero and nothing else moves. A negative value raises a ``ValueError``.
    """
    v = float(model_point()["bwr_key_init"])                         # noqa: F821
    if v < 0.0:
        raise ValueError("invalid bwr_key_init")
    return v


def bwr_key(t):
    """The key by which the *Bewertungsreserven* are allotted, per policy, in month t: ``bwr_key_init`` in the month of the
    Stichtag (``t = 0``), and from there on it grows at every anniversary after the Stichtag by the *Deckungskapital* of
    the anniversary, ``res_pp(k, "res")`` at the start of policy year k, floored at 0 so a negative *gezillmerte* value
    never lowers it. The anniversary of month t is included in the key of month t. Zero where ``bwr_key_init`` is 0.

    The sum runs over the anniversaries, not month by month: the policy years ``duration(0) + 1`` to ``duration(t)``.
    """
    if bwr_key_init() <= 0.0:                                        # noqa: F821
        return 0.0
    key = bwr_key_init()                                             # noqa: F821
    for k in range(duration(0) + 1, duration(t) + 1):                # noqa: F821
        key += max(0.0, res_pp(k, "res"))                            # noqa: F821
    return key


def bwr_key_part_pp(t):
    """The *Beteiligung an den Bewertungsreserven* from the key, per policy, for an exit in month ``t``, in euros:
    ``bwr_key_share`` (one half) of ``bwr_key_rate`` (2 %) of :func:`bwr_key` of month t, both rows of
    *param_tariff_type.csv*. Zero where ``bwr_key_init`` is 0.

    The argument is the month of the exit: :func:`maturity_total_pp` reads it at the *Ablauf* (footnote 126), and
    :func:`benefit_full_pp`, :func:`kapital_guthaben_pp`, :func:`surr_value_uncapped_pp` and :func:`call_value_pp`
    read it on a death, a surrender and a call, with the key of their own month (footnote 127). It is paid in
    addition to :func:`bwr_participation_pp`, and the *Sicherungsbedarf* cap :func:`bwr_rate_eff` does not reduce it.
    """
    if bwr_key_init() <= 0.0:                                        # noqa: F821
        return 0.0
    return param("bwr_key_share") * param("bwr_key_rate") * bwr_key(t)  # noqa: F821


def maturity_total_pp(t):
    """What the *Ablauf* pays per surviving policy before the *Verrentung*, at the end of the last projected month
    ``t = proj_len() - 1``, and at the anniversary at which a contract under ``dauerabkuerzung`` falls due early
    (:func:`dauerabk_month`, footnote 67); zero in every other month.

    An early maturity pays what the *Ablauf* pays, on the balances standing at that anniversary, with the
    pause deficit accrued to that month (:func:`pause_deficit_at`) and the set-off of the month of exit.

    The guaranteed *Erlebensfallleistung* plus the three surplus balances, plus the
    *Beteiligung an den Bewertungsreserven* at ``bwr_rate`` on the guaranteed value, but not less than the
    *Sockelbetrag* :func:`sockel_pp`, which is credited against it (:func:`bwr_participation_pp`, footnote 73), plus the
    *Kulanzgutschrift* :func:`kulanz_pp` of the Sondervereinbarung ``sonder_b`` (footnote 56).  The last
    projected month **is** an anniversary month, so every closing balance here is the year's
    closing one and the *Ablauf* is unchanged by the conversion.

    ``bwr_rate = 0`` in the base run **[std]**: § 153 Abs. 3 VVG allocates half the
    *Bewertungsreserven* determined on termination, but § 139 VAG permits participation only
    to the extent they exceed the *Sicherungsbedarf* arising from contracts with an interest
    guarantee, and that need has routinely exhausted them.  The parameter exists so the
    reasoning is visible and reversible.  The rate taken is :func:`bwr_rate_eff`, which is zero
    above a *Rechnungszins* of 2,0 % whatever ``bwr_rate`` says (footnote 72).

    A *beitragsfrei* contract matures on ``bfz_si_pp()`` in place of :func:`sum_assured`.
    The premium owed and the policy loan (:func:`setoff_pp` at the last month, the whole of the arrears, of the
    deferred premiums still unpaid and of the loan) is set off against the *Ablauf*, floored at zero. Under a reserve-carried premium
    pause the *Ablauf* falls by the pause deficit :func:`pause_deficit_end` (product-spec.md footnote 49).

    Override reason: the *Ablauf* pays the sum assured plus the surplus balances, less the premium arrears
    and the unpaid deferred premiums, products/kapitallebensversicherung/technical-notes.md:824

    The remainder of the premium deposit, :func:`deposit_bal_pp`, is added before the set-off (footnote 52).
    """
    if t != proj_len() - 1 and not dauerabk_month(t):                # noqa: F821
        return 0.0
    # under a part-payment plan the sum still due is the rest after the part payments made before this anniversary (footnote 75)
    si = sum_insured_pp(duration(t)) * teil_remaining_share(duration(t) + 1)  # noqa: F821
    gross = (si + av_sur_close_pp(t) + bonus_si_close_pp(t)
             + term_bonus_close_pp(t)
             + bwr_participation_pp(t)                # noqa: F821
             + bwr_key_part_pp(t)                                    # noqa: F821
             + kulanz_pp(t))                                         # noqa: F821
    return max(0.0, gross + deposit_bal_pp(t) - setoff_pp(t) - pause_deficit_at(t))  # noqa: F821


def surr_gate_prem_years():
    """The number of annual premiums that must be paid before any *Rückkaufswert* is paid, from
    the item ``surr_gate_prem_years``: 3 for generations 1942, 1967 and 1987, 0 elsewhere.

    Override reason: the generations 1942, 1967 and 1987 pay no surrender value before three
    annual premiums are paid, products/kapitallebensversicherung/param_keyed.csv
    """
    return int(param("surr_gate_prem_years"))                        # noqa: F821


def surr_gate_open(t):
    """Whether the *Rückkaufswert* of the contract may be paid at the end of month t.

    The gate is open once the premium instalments collected up to and including month t
    (:func:`prem_due` and :func:`prem_flows`, counted from month 0) amount to
    ``surr_gate_prem_years()`` annual premiums, that is ``surr_gate_prem_years() * instalments()``
    instalments.  For an annual payer one instalment is one annual premium; for a monthly payer
    the gate opens at the instalment that completes the third year's worth of premiums.  A
    *Einmalbeitrag* has one premium year only, so under any gate above 1 it never opens.  The
    gate is 0 for a generation without one, and then it is open in every month.

    Override reason: the surrender value of generations 1942, 1967 and 1987 is zero until three
    annual premiums are paid, products/kapitallebensversicherung/technical-notes.md
    """
    need = surr_gate_prem_years() * instalments()                    # noqa: F821
    if need <= 0:
        return True
    paid = 0
    for s in range(t + 1):
        if prem_due(s) and prem_flows(s):                            # noqa: F821
            paid += 1
    return paid >= need


def surr_half_net_active():
    """Whether the *Rückkaufswert* is floored at a share of the *ungezillmerte Deckungskapital* for this
    contract's tariff generation: true where ``tariff_generation()`` is at most ``surr_half_net_to_gen()``.

    The item ``surr_half_net_to_gen`` is 2007 for every generation up to 2007 and 0 where no such rule
    holds, so a generation from 2008 on is never floored and the test is false there.

    Override reason: the *Rückkaufswert* of generations up to 2007 is at least half the ungezillmerte
    Deckungskapital, products/kapitallebensversicherung/product-spec.md footnote 99
    """
    to_gen = int(param("surr_half_net_to_gen"))                      # noqa: F821
    return to_gen > 0 and int(tariff_generation()) <= to_gen         # noqa: F821


def res_unzill_pp(k):
    """V^u: the *ungezillmerte Deckungskapital* at the start of policy year k, per policy, on the
    surrender bases ``surr``.

    :func:`res_net_pp` while the contract is premium-paying, which carries no acquisition cost at all
    and so is the reserve of the same tariff without the *Zillmerung* (:func:`res_zill_pp` coincides with
    it where ``zillmer_on`` is 0). Once it is *beitragsfrei* the reserve is the paid-up endowment the
    § 169 value bought, as in :func:`res_pp`: a single premium carries no acquisition cost to take out, so
    that part is already unzillmerte. The blend of :func:`pu_share` is the one of :func:`res_pp`.

    Override reason: the floor of the *Rückkaufswert* of generations up to 2007 reads the reserve without
    Zillmer, products/kapitallebensversicherung/product-spec.md footnote 99
    """
    s = pu_share(k)                                                  # noqa: F821
    if s <= 0.0:
        return res_net_pp(k, "surr")                                 # noqa: F821
    paid = s * bfz_si_pp() * pu_single_prem(k, "surr")               # noqa: F821
    if s >= 1.0:
        return paid
    return (1.0 - s) * res_net_pp(k, "surr") + paid                  # noqa: F821


def res_unzill_close_pp(t):
    """The *ungezillmerte Deckungskapital* standing at the end of month t, per policy, on the same
    timing as :func:`res_guar_close_pp`: :func:`res_unzill_pp` at ``duration(t) + 1`` in an anniversary
    month and at ``duration(t)`` in every other, the reserve struck at the last anniversary.

    Override reason: the floor of the *Rückkaufswert* of generations up to 2007 is read at the same date
    as the § 169 value it floors, products/kapitallebensversicherung/product-spec.md footnote 99
    """
    k = duration(t)                                                  # noqa: F821
    return res_unzill_pp(k + 1) if is_anniv(t) else res_unzill_pp(k)  # noqa: F821


def surr_half_net_floor_pp(t):
    """The floor of the *Rückkaufswert* per policy at the end of month t, in euros: the item
    ``surr_half_net_share`` (0.5) of :func:`res_unzill_close_pp`, where :func:`surr_half_net_active` holds
    and :func:`surr_gate_open` is open; zero elsewhere.

    The gate comes first: where the *Rückkaufswert* is not paid at all, as for generations 1942, 1967 and
    1987 before three annual premiums, no floor can make it payable. :func:`surr_value_pp` pays the
    larger of its value and this floor, after the *Stornoabzug*, the open acquisition cost and the set-off.

    Override reason: the *Rückkaufswert* of generations up to 2007 is at least half the ungezillmerte
    Deckungskapital, products/kapitallebensversicherung/product-spec.md footnote 99
    """
    if not surr_half_net_active() or not surr_gate_open(t):          # noqa: F821
        return 0.0
    return float(param("surr_half_net_share")) * res_unzill_close_pp(t)  # noqa: F821


def surr_cap_active():
    """Whether the *Rückkaufswert* and the call's value are capped at the death claim of the month: true where
    the item ``surr_death_cap`` of ``param_tariff_type.csv`` is 1 and the contract is not a termfix contract,
    whose death pays nothing (:func:`termfix`).

    Override reason: the *Rückkaufswert* above the death benefit is paid only up to that benefit, the rest being
    continued beitragsfrei, products/kapitallebensversicherung/product-spec.md, footnote 114
    """
    return float(param("surr_death_cap")) > 0.5 and not termfix()   # noqa: F821


def surr_death_cap_pp(t, value):
    """The cap of a *Rückkaufswert* or of a call's value in month t, per policy, in euros:
    ``min(value, death_leg_pp(t))`` where :func:`surr_cap_active` holds, ``value`` elsewhere.

    The death claim is :func:`death_leg_pp`, the Todesfallleistung of the month after the set-off and the
    premium deposit, so the cap compares like with like. Where the value exceeds the death claim only the
    death claim is paid in cash; the excess is not paid, and the rest of the contract is continued
    *beitragsfrei*, which the projection does not carry (the annuitisation of footnote 63 is treated the same
    way). :func:`death_leg_pp` reads no surrender value, so the cap introduces no circularity; the suicide
    substitution of :func:`benefit_death_pp` pays the capped value and so stays within the death claim.

    Override reason: the *Rückkaufswert* above the death benefit is paid only up to that benefit, the rest being
    continued beitragsfrei, products/kapitallebensversicherung/product-spec.md, footnote 114
    """
    if not surr_cap_active():                                        # noqa: F821
        return value
    return min(value, death_leg_pp(t))                               # noqa: F821


def surr_excess_pp(t):
    """The part of the *Rückkaufswert* of month t that the cap of :func:`surr_death_cap_pp` does not pay in cash,
    per policy, in euros: the value before the cap less the value after it, zero where the cap does not bind.
    It is the amount continued beitragsfrei (footnote 114) and is reported, not paid.

    Override reason: the excess above the death benefit is continued beitragsfrei and not paid,
    products/kapitallebensversicherung/product-spec.md, footnote 114
    """
    return max(0.0, surr_value_uncapped_pp(t) - surr_value_pp(t))  # noqa: F821


def surr_value_pp(t):
    """RK(t): the *Rückkaufswert* payable per policy on a surrender at the end of month t, capped at the death
    claim of the month (:func:`surr_death_cap_pp`, footnote 114); the value before the cap is
    :func:`surr_value_uncapped_pp`.
    """
    return surr_death_cap_pp(t, surr_value_uncapped_pp(t))           # noqa: F821


def surr_value_uncapped_pp(t):
    """The *Rückkaufswert* payable per policy on a surrender at the end of month t before the cap at the death
    claim (:func:`surr_death_cap_pp`, footnote 114).

    Zero while :func:`surr_gate_open` is closed, which is the generations 1942, 1967 and 1987
    before three annual premiums are paid.  Otherwise
    ``res_guar_leg_pp(t) + av_sur_close_pp(t) + term_surr_share * term_bonus_paid_pp(t)``,
    the guaranteed leg being the § 169 value less the *Stornoabzug* (:func:`res_guar_leg_pp`) — every leg struck on the balance standing at
    the end of the month of exit, which is the rule :func:`av_sur_close_pp` states — less the open
    acquisition cost :func:`acq_open_bal_pp` still standing at the end of that month, floored at
    zero (decision of 2026-11-26). Only the deduction and the floor are new; the gate and the legs
    are as before. The premium owed and the policy loan, :func:`setoff_pp` at month t (the premium arrears,
    the unpaid deferred premiums and the loan, :func:`loan_bal_pp`), is set off in the same deduction, so the
    *Rückkaufswert* is net of them, floored
    with the rest.

    The ***Stornoabzug* bites on the guaranteed value alone**: the published deduction is a
    percentage of the *Deckungskapital*, for generations 1994 to 2007 10 per mille of the
    *riskierte Kapital* (:func:`stornoabzug_risk_pp`), for generations 1942, 1967 and 1987 2 % of
    the premiums still outstanding (:func:`stornoabzug_prem_pp`), or for the tariff sterbegeld a fixed
    50 euro per policy (:func:`stornoabzug_fix_pp`), so the accumulated *Überschussguthaben*
    passes through undeducted.  Its band is a **policy-year** band and steps on the anniversary.
    ``term_surr_share = 1`` (decision of 2026-11-27, footnote 111): the accrued *Schlussüberschussanteil*
    is payable on surrender as on death, in the share :func:`term_bonus_pay_share` gives, which is zero
    until a third of the term has run (at most ten years) and then pro rata. The parameter stays a switch
    because that choice moves surrender values most.

    A surrender in a non-anniversary month adds the pro rata share of the year's declared surplus,
    :func:`surplus_prorata_pp` (product-spec.md footnote 113), inside the gate and undeducted by the *Stornoabzug*.

    The *Sockelbetrag* :func:`sockel_pp` is part of the gated leg: it is paid on surrender like the other legs,
    not deducted by the *Stornoabzug*, and the gate that holds the whole *Rückkaufswert* back for generations
    1942, 1967 and 1987 holds it back too (footnote 73, a reading of "always paid" that keeps the gate).
    The *Beteiligung an den Bewertungsreserven* from the key, :func:`bwr_key_part_pp` of the month of exit, is
    paid in the same way: inside the gate, not deducted by the *Stornoabzug* (footnote 127).

    The premium deposit, :func:`deposit_bal_pp`, is added to the payable value after the gate and the
    Stornoabzug, and the deduction then applies to the total, floored at zero (decision of 2026-11-26,
    product-spec.md footnote 52).

    For generations up to 2007 the payable value is at least half the *ungezillmerte Deckungskapital*
    :func:`res_unzill_close_pp`, where the gate is open (:func:`surr_half_net_floor_pp`, footnote 99); the floor
    is taken after the deductions, so it is the last word on the amount. The reserves and the § 169 floor
    :func:`res_guar_pp` are not changed by it.

    This is also what a § 161 VVG suicide inside three years is paid, and what a failed
    *Beitragsfreistellung* election is paid under § 165 VVG — the latter falling in the
    election year's last month, where the closing rule makes it the year's own § 169 value.
    """
    gross = 0.0
    if surr_gate_open(t):
        gross = (res_guar_leg_pp(t)
                 + av_sur_close_pp(t)
                 + param("term_surr_share") * term_bonus_paid_pp(t)
                 + sockel_pp()                                           # noqa: F821
                 + bwr_key_part_pp(t)                                    # noqa: F821, footnote 127
                 + surplus_prorata_pp(t))                                # noqa: F821, footnote 113
    # The premium deposit stands outside the gate and the Stornoabzug: it is the policyholder's own
    # balance, paid out with the surrender value and set off in the same deduction (footnote 52).
    payable = max(0.0, gross + deposit_bal_pp(t) - acq_open_bal_pp(t) - setoff_pp(t))  # noqa: F821
    # The tariff vl pays at least a share of the premiums paid to date, from the start (footnote 83); 0 elsewhere.
    # Generations up to 2007 pay at least half the ungezillmerte Deckungskapital, where the gate is open (footnote 99).
    return max(payable, vl_prem_floor_pp(t), surr_half_net_floor_pp(t))  # noqa: F821


def claim_kinds():
    """The benefit kinds of :func:`claims` in the order of its total: death, maturity, lapse.

    Override reason: the claim columns are death, maturity and lapse in that order,
    products/kapitallebensversicherung/technical-notes.md:857
    """
    return ("DEATH", "MATURITY", "LAPSE")


def benefit_lapse_pp(t):
    """What a surrender in month t pays, the *Rückkaufswert* :func:`surr_value_pp`.

    Unlike a *Risikolebensversicherung*, where a lapse pays nothing, this is a real and
    often large outflow, and in the last month the distinction between it and a maturity
    decides a payment rather than only a label.

    In the call phase the exit of the lapse decrement is a surrender or a call (:func:`lapse_rate`),
    and the outgo per exit is the mix of the two by :func:`call_share`: ``(1 - s) surr_value_pp(t)
    + s call_value_pp(t)``. The core's ``claims(t, "LAPSE")`` therefore carries the calls too, and
    the claim expense counts them as claims (:func:`claim_expenses`).

    A revocation of the first month (:func:`widerruf_share`, footnote 117) is a lapse exit too, and pays the
    premiums paid to date, :func:`widerruf_refund_pp`, in its share of the exits of the month; the rest of the
    exits pay the surrender or the call as before.

    Override reason: a lapse pays the *Rückkaufswert*,
    products/kapitallebensversicherung/technical-notes.md:831
    """
    if dauerabk_month(t):                                            # noqa: F821
        return benefit_maturity_pp(t)
    s = call_share(t)                                                # noqa: F821
    if s <= 0.0:
        exit_pp = surr_value_pp(t)
    else:
        exit_pp = (1.0 - s) * surr_value_pp(t) + s * call_value_pp(t)  # noqa: F821
    f = widerruf_share(t)                                            # noqa: F821
    if f <= 0.0:
        return exit_pp
    return (1.0 - f) * exit_pp + f * widerruf_refund_pp(t)           # noqa: F821


# --- expenses and commission -----------------------------------------------

def claim_expenses(t):
    """The claim handling expense on the month's exits **[std]**.

    120 € per death, maturity or surrender claim, uninflated; a call of the *Abrufphase* is a surrender
    claim here, as it sits in :func:`pols_lapse`.  Named separately because it is
    the only expense line that scales with **claims** rather than with policies, and it is
    inside :func:`expenses`.
    """
    ce = param("expense_claim_pp_once")                              # noqa: F821
    return ce * (pols_death(t) + pols_lapse(t) + pols_maturity(t))


def stueck_infl_cap():
    """The highest rate a year at which the *Stückkosten* inflate, the item ``stueck_infl_cap``.

    3 % a year (product-spec.md footnote 102). The core's rate :func:`expense_infl` is 2 %, so the
    cap does not bind on the shipped tariff; it binds where the core item is raised above 3 %.
    """
    return param("stueck_infl_cap")                                  # noqa: F821


def stueck_infl_last_year():
    """The last policy year in which the *Stückkosten* rise, the item ``stueck_infl_last_year``.

    20 (product-spec.md footnote 102). The rise of a policy year takes effect at its start, the
    policy anniversary, so the last rise is at the start of policy year 20 and no rise falls in
    policy year 21 or later: the factor is flat from policy year 20 on.
    """
    return param("stueck_infl_last_year")                            # noqa: F821


def stueck_infl_factor(t):
    """The inflation factor of the *Stückkosten* in month t (product-spec.md footnote 102).

    ``(1 + min(expense_infl(), stueck_infl_cap())) ** min(duration(t), stueck_infl_last_year() - 1)``:
    the completed policy years, counted from issue and stepping on the policy anniversary as the
    core's :func:`inflation_factor` counts them, but at most ``stueck_infl_last_year() - 1`` of them,
    so no increase takes effect after the last policy year. 1.0 in the first policy year.

    The core's :func:`inflation_factor` and :func:`inflation_years` are not overridden, so the
    cap and the freeze are a product rule of the one cost that inflates here, the maintenance
    expense of :func:`expenses_pp`, and the core's expense inflation is read by no other cell
    of this product.
    """
    rate = min(expense_infl(), stueck_infl_cap())                    # noqa: F821
    years = min(duration(t), stueck_infl_last_year() - 1)            # noqa: F821
    return (1.0 + rate) ** years


def expenses_pp(t):
    """The per-policy expense in **month** t, in euros, excluding claim handling **[std]**.

    On an *Einmalbeitrag* (:func:`is_single`) the acquisition expense at issue is :func:`acq_single_pp`,
    3 % of the premium, in place of the 300 € below (decision of 2026-11-26).

    The 300 € acquisition expense at issue - **only** in month ``t_start()`` and **only** for a
    new-business point, an in-force point having incurred it long ago, and a single amount
    rather than a twelfth of one, and **not** on a direkt contract, which carries no one-off
    acquisition cost (:func:`is_direkt`; decision of 2026-11-26), nor on a net tariff
    (:func:`is_net_tariff`; decision of 2026-11-26) - plus **one twelfth** of the 45 € annual maintenance
    expense, inflated to the policy year the month falls in.  A policy that runs a full year
    therefore carries the same annual maintenance charge it did on the annual grid, but it is
    borne by the in-force of **each month** rather than of the anniversary, which is what makes
    a decrementing block cost less.  On a group tariff (:func:`is_kollektiv`) the 300 € and the 45 €
    are one half each (:func:`tier_cost_share`, footnote 85); an *Einmalbeitrag* carries its half
    in :func:`acq_single_pp`. From the month the group contract leaves its agreement (:func:`collective_exit_year`,
    footnote 128) the 45 € are the individual tariff's in full (:func:`maint_cost_share`). The 45 € inflate at :func:`stueck_infl_factor`, at most 3 % a year
    and not after policy year 20 (product-spec.md footnote 102).

    The *Stückkosten* are charged once per contract: on a contract of several slices only the
    slice with ``slice_no`` = 1 carries them (:func:`slice_no`, from the core; decision of 2026-11-27).
    The other slices carry no 300 € at issue and no 45 € maintenance expense, and they carry no
    :func:`expenses_pp` at all; their own administration (paid-up, bonus, Ansammlungsguthaben) stays
    on their own balances. Of the shipped points only the slice-2 schema points 16 and 24 move: they
    carry no *Stückkosten* now, so they no longer compute as the points they descend from (open point,
    technical-notes.md, "The per-contract Stückkosten").

    All levels are placeholders: **no charge level of any kind was established for any German
    carrier**, and the levels shipped are sized so that the first-year acquisition outgo
    modestly exceeds what the *Zillmerung* recovers, so that the anchor cell carries the
    new-business strain a real German endowment carries.

    Override reason: the per-policy *Stückkosten* fall once per contract, not per slice,
    products/kapitallebensversicherung/technical-notes.md, "The per-contract Stückkosten"
    """
    if slice_no() != 1:                                              # noqa: F821
        return 0.0
    acq = 0.0
    if t == t_start() and is_new_business() and not is_net_tariff():
        if is_single():                                              # noqa: F821
            acq = acq_single_pp()                                    # noqa: F821
        elif not is_direkt():                                        # noqa: F821
            acq = tier_cost_share() * param("expense_acq_pp_once")   # noqa: F821
    if topup_benefit_year() >= 0 and event_falls(topup_m(), t):      # noqa: F821
        acq += topup_cost_rate() * topup_amount()                    # noqa: F821
    return (acq + maint_cost_share(t) * param("expense_admin_pp_ann") / 12.0   # noqa: F821
            * stueck_infl_factor(t))


def increment_basis():
    """The basis an increase of the contract is priced on, its ``increment_basis`` column, as
    text: ``inception`` (the basis of the contract as concluded) or ``current`` (the basis of
    generation 2025).  The read cell of the column; a rule reads it here, never
    ``model_point()["increment_basis"]`` itself.

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return str(model_point()["increment_basis"])                     # noqa: F821


def increase_generation():
    """The tariff generation on whose basis the model point is priced, as text.

    Where the point is the *Stammscheibe* of its contract (``is_stamm_slice()``), the contract
    as concluded, this is its own ``tariff_generation()``.  Where it is an increase of the
    contract (*Dynamik*, *Zuzahlung*, *Nachversicherung*, a slice of another kind) it follows
    ``increment_basis()``: ``current`` prices the increase on the basis of generation 2025,
    whatever generation the contract was concluded under; ``inception`` prices it on the basis
    of the contract as concluded, the generation the *Stammscheibe* states,
    ``contract_slice_value(contract_stamm_slice(), "tariff_generation")`` (rule 4 of
    ``docs/core.md``, "The contract and its slices").

    The value is the key a generation-keyed read takes (the table of ``hoechstrechnungszins``
    or a row of ``param_keyed.csv``), and it is the key an increase's own reads take where
    those reads exist.  No formula of this product prices an increase yet, so no read takes it
    yet and no value of the product moves; the increase's formulas are the rule's to build
    on it.  ``increment_basis`` is read by this cell only and is not in ``CARRIED_COLUMNS`` of
    ``tests/helpers.py``, which this product's cells therefore do not list (open, as with
    ``special_terms_id``).

    Override reason: the basis of an increase is a per-slice choice that no core cell gives;
    the core's ``param`` and ``table_generation`` read ``tariff_generation()`` of the point
    alone, products/kapitallebensversicherung/technical-notes.md, "The basis of an increase"
    """
    if is_stamm_slice():                                             # noqa: F821
        return tariff_generation()                                   # noqa: F821
    if increment_basis() == "current":                               # noqa: F821
        return "2025"
    return str(contract_slice_value(contract_stamm_slice(),          # noqa: F821
                                    "tariff_generation"))            # noqa: F821


def admin_paid_up_rate():
    """The *Verwaltungskosten* of a *beitragsfreier* Vertrag, 2 ‰ of the *Deckungskapital* per
    policy year, ``load_admin_paid_up_res`` of *param_tariff_type.csv* (decision of 2026-11-26).

    It replaces the 1,5 ‰ of the *Versicherungssumme* of :func:`load_admin_sum_ann` for a paid-up
    contract. That loading is a pricing item of a premium-paying contract and is booked nowhere
    in the cash flows; a paid-up contract pays no premium, so nothing funds a running cost after
    the premium term, and this rate is the cost line of the paid-up contract. No premium-based
    cost reaches a paid-up contract: :func:`load_admin_prem_inst`, the makler surcharge, the
    running acquisition cost and the renewal commission all stand on a premium, and
    :func:`prem_pp` is zero once the contract is ``paid_up``.

    Override reason: the paid-up contract's administration is 2 ‰ of its Deckungskapital p.a.,
    products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    return param("load_admin_paid_up_res")                           # noqa: F821


def expenses_paid_up_pp(t):
    """The *Verwaltungskosten* of a *beitragsfreier* Vertrag per policy in month t, in euros.

    :func:`admin_paid_up_rate` times the *Deckungskapital* per policy at the start of the policy
    year the month falls in, ``res_pp(duration(t), "res")`` floored at zero, a twelfth of it in
    each month of that year; zero where the contract is not paid-up (:func:`is_paid_up`) in that
    year. The *Deckungskapital* of a paid-up contract is the reserve of the paid-up sum, so the
    charge follows the reserve and not the sum insured. It is not inflated: the rate is a share
    of a balance, not a price. :func:`expenses_maint` books it on :func:`pols_if`, beside the
    maintenance expense, which it does not replace.

    Override reason: the paid-up contract's administration is 2 ‰ of its Deckungskapital p.a.,
    products/kapitallebensversicherung/product-spec.md, "Charges"
    """
    if pu_share(duration(t)) <= 0.0:                                 # noqa: F821
        return 0.0
    return admin_paid_up_rate() * max(res_paid_up_pp(duration(t)), 0.0) / 12.0   # noqa: F821


def admin_res_pp_init():
    """The reserve for administration expenses per policy standing at ``t_start()``, in euros.

    The column ``admin_res_pp_init`` of the model point, 0 on every shipped point. A positive
    reserve is the first source of the *Verwaltungskosten* of a *beitragsfreier* Vertrag: those
    costs are drawn from it, in the month they fall, until it is used up, and only the balance
    beyond it is booked as expense (:func:`expenses_paid_up_draw_pp`; decision of 2026-11-26).
    The reserve is not priced into the premium and it is not a surrender deduction.
    """
    return float(model_point()["admin_res_pp_init"])                 # noqa: F821


def admin_res_left_pp(t):
    """The administration reserve per policy **unspent at the start** of month t, in euros.

    :func:`admin_res_pp_init` at ``t_start()``, and thereafter the balance of the month before less
    the paid-up cost of that month, :func:`expenses_paid_up_pp`, floored at zero. A recursion over
    the paid-up cost only, in the manner of :func:`pols_exits_cum`, so the reserve is drawn once and
    never twice. Per policy, like the cost it funds; :func:`expenses_maint` multiplies by :func:`pols_if`.
    """
    if t <= t_start():                                               # noqa: F821
        return max(0.0, admin_res_pp_init())                         # noqa: F821
    return max(0.0, admin_res_left_pp(t - 1) - expenses_paid_up_pp(t - 1))   # noqa: F821


def expenses_paid_up_draw_pp(t):
    """The part of the paid-up *Verwaltungskosten* of month t met from the administration reserve,
    per policy, in euros: ``min(expenses_paid_up_pp(t), admin_res_left_pp(t))``.

    It is zero wherever the reserve is empty, and zero for every contract that is not paid-up, since
    the draw is taken only from :func:`expenses_paid_up_pp`. The booked expense of the paid-up contract is
    the cost less this draw, see :func:`expenses_maint`. The draw moves no premium and no reserve of
    the contract, only the expense line (decision of 2026-11-26).
    """
    return min(expenses_paid_up_pp(t), admin_res_left_pp(t))         # noqa: F821


def admin_bonus_rate():
    """The *Verwaltungskosten* on the *Bonussumme*, 1,0 ‰ of the bonus sum insured p.a.,
    ``load_admin_bonus_si`` of *param_tariff_type.csv* (decision of 2026-11-26).

    It is charged **in addition** to the other administration costs, on every contract that holds
    a bonus sum insured, whether it pays premium or is paid up. The bonus sum is paid-up insurance
    bought out of surplus and is administered as such. It is not a premium-based cost, so it does
    not enter :func:`load_admin_prem_inst` or the first-order premium equivalence of
    :func:`check_equivalence_resid`; like the paid-up rate it is a cash-flow line only.

    Override reason: the bonus sum carries 1 ‰ of its face amount p.a. as Verwaltungskosten,
    products/kapitallebensversicherung/product-spec.md, "Charges" (footnote 34)
    """
    return param("load_admin_bonus_si")                              # noqa: F821


def expenses_bonus_pp(t):
    """The *Verwaltungskosten* on the *Bonussumme* per policy in month t, in euros **[std]**.

    :func:`admin_bonus_rate` times the bonus sum insured per policy at the start of the policy
    year the month falls in, ``bonus_si_pp(duration(t))`` floored at zero, a twelfth of it in each
    month of that year. Not inflated: the rate is a share of a balance, not a price. Zero where no
    bonus sum is held. Under the *Bonussystem* the bonus sum grows with the surplus; under the other
    two systems it is frozen at :func:`bonus_si_init`, so the charge follows what is held.
    :func:`expenses_maint` books it on :func:`pols_if`, beside the maintenance expense.

    Override reason: the bonus sum carries 1 ‰ of its face amount p.a. as Verwaltungskosten,
    products/kapitallebensversicherung/product-spec.md, "Charges" (footnote 34)
    """
    return admin_bonus_rate() * max(bonus_si_pp(duration(t)), 0.0) / 12.0   # noqa: F821


def admin_av_rate():
    """The *Verwaltungskosten* on the *Ansammlungsguthaben*, 0,5 ‰ of the *Überschussguthaben* p.a.,
    ``load_admin_av_sur`` of *param_tariff_type.csv* (decision of 2026-11-26).

    It is charged **in addition** to the other administration costs, on every contract that holds
    an *Überschussguthaben*, whatever the *Überschussverwendung* and whether it pays premium or is
    paid up. It is not a premium-based cost, so it does not enter :func:`load_admin_prem_inst` or
    the first-order premium equivalence of :func:`check_equivalence_resid`; like the bonus rate it is
    a cash-flow line only.

    Override reason: the accumulated surplus carries 0,5 ‰ of its balance p.a. as Verwaltungskosten,
    products/kapitallebensversicherung/product-spec.md, "Charges" (footnote 35)
    """
    return param("load_admin_av_sur")                                # noqa: F821


def expenses_av_pp(t):
    """The *Verwaltungskosten* on the *Ansammlungsguthaben* per policy in month t, in euros **[std]**.

    :func:`admin_av_rate` times the *Überschussguthaben* per policy at the start of the policy
    year the month falls in, ``av_sur_pp(duration(t))`` floored at zero, a twelfth of it in each
    month of that year. Not inflated: the rate is a share of a balance, not a price. Zero where no
    balance is held. The balance is the one :func:`av_sur_pp` carries, so the charge follows what is
    held under any *Überschussverwendung*. :func:`expenses_maint` books it on :func:`pols_if`, beside
    the maintenance expense.

    Override reason: the accumulated surplus carries 0,5 ‰ of its balance p.a. as Verwaltungskosten,
    products/kapitallebensversicherung/product-spec.md, "Charges" (footnote 35)
    """
    return admin_av_rate() * max(av_sur_pp(duration(t)), 0.0) / 12.0   # noqa: F821


def expenses_maint(t):
    """The per-policy expense on the in-force,
    ``(expenses_pp(t) + expenses_paid_up_pp(t) - expenses_paid_up_draw_pp(t) + expenses_bonus_pp(t) + expenses_av_pp(t)) x pols_if(t)`` **[std]**.

    :func:`expenses_pp` folds the acquisition expense of month ``t_start()`` into the
    month's per-policy rate beside the maintenance, so the core's acquisition term keeps its
    neutral 0.  :func:`expenses_paid_up_pp` adds the paid-up contract's *Verwaltungskosten* on the
    reserve, zero where the contract is not paid-up, less the part :func:`expenses_paid_up_draw_pp`
    meets from the administration reserve :func:`admin_res_pp_init`, which is drawn first (decision of
    2026-11-26); :func:`expenses_bonus_pp` adds the
    *Verwaltungskosten* on the bonus sum insured, zero where none is held; :func:`expenses_av_pp`
    adds the *Verwaltungskosten* on the *Ansammlungsguthaben*, zero where none is held.  Commission is not in the expenses:
    :func:`commissions` is a separate line, so the flow columns of :func:`result_cf` sum to
    :func:`net_cf` rather than double-counting the commission.  This is the rule on **every delib model that has a
    commission to publish** — ``Basis_DE_S``, ``Riester_DE_S``, ``RLV_DE_S`` and
    ``FRV_DE_S`` — so ``expenses`` means the same quantity across the library.

    Override reason: the in-force carries the acquisition expense at issue,
    products/kapitallebensversicherung/technical-notes.md:833, and the monthly maintenance,
    products/kapitallebensversicherung/technical-notes.md:834, in one per-policy rate, and a
    paid-up contract the administration on its reserve
    """
    return (expenses_pp(t) + expenses_paid_up_pp(t) - expenses_paid_up_draw_pp(t)                              # noqa: F821
            + expenses_bonus_pp(t) + expenses_av_pp(t)) * pols_if(t)                                             # noqa: F821


def expenses_claim(t):
    """The claim handling expense, :func:`claim_expenses`.

    Override reason: the claim expense falls per death, lapse and maturity,
    products/kapitallebensversicherung/technical-notes.md:835
    """
    return claim_expenses(t)


def comm_init_rate():
    """The initial commission rate on the *Beitragssumme*, ``comm_acq_bsum_once`` **[std]**.

    2,5 % of the *Beitragssumme* at conclusion for a generation from 2015, anchored to the 25 ‰
    § 4 DeckRV ceiling and to one carrier's reported 25 ‰; 4,0 % for a generation before 2015,
    at the 40 ‰ ceiling of that generation (``param_keyed.csv``, decision of 2026-11-26).  A
    single amount in month ``t_start()``.  It does not
    apply at ``t_start()`` on an in-force point: it was paid at conclusion, long before the
    frame opens.  Commission is excluded from :func:`expenses`.

    A makler contract (:func:`is_makler`) pays 40 ‰ of the *Beitragssumme* in every generation,
    ``comm_acq_bsum_makler`` of *param_tariff_type.csv* (decision of 2026-11-26), in place of the
    generation's ``comm_acq_bsum_once``.  A direkt contract (:func:`is_direkt`) pays no initial
    commission at all, 0 (decision of 2026-11-26).  A net tariff (:func:`is_net_tariff`) pays
    none either, whatever its channel (decision of 2026-11-26).  A group tariff (:func:`is_kollektiv`)
    pays one half of the rate it would otherwise pay (:func:`tier_cost_share`, footnote 85).

    Override reason: the initial commission is the tariff's ``comm_acq_bsum_once`` of the
    *Beitragssumme*, the makler's is its own 40 ‰, and the direkt contract has none,
    products/kapitallebensversicherung/technical-notes.md:575
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    if is_direkt():                                                  # noqa: F821
        return 0.0
    if is_makler():                                                  # noqa: F821
        return tier_cost_share() * param("comm_acq_bsum_makler")     # noqa: F821
    return tier_cost_share() * param("comm_acq_bsum_once")           # noqa: F821


def comm_renew(t):
    """The 1,5 % *Bestandsprovision* on each *Bruttobeitrag* **instalment** **[std]**.

    From the second policy year from issue, ``duration(t) > 0``: the first year's
    intermediary is paid by the initial commission.  An in-force point pays it from its first
    projected month, its first policy year lying before the frame.  The **rate** is a
    policy-year rate and steps on the anniversary; the **base** is the instalment actually
    charged, so a fractionated payer earns the renewal commission in instalments too.  It is
    charged on :func:`prem_charged_inst_pp` and **not** on :func:`prem_inst_pp`: under
    *Beitragsverrechnung* the intermediary is paid on the tariff premium, the surplus offset
    being a policyholder rebate rather than a price reduction.

    A makler contract (:func:`is_makler`) receives 1,0 % instead of 1,5 %, ``comm_renew_makler``
    of *param_tariff_type.csv* (decision of 2026-11-26), on the same base.  A direkt contract keeps
    the tariff's 1,5 %, since only its initial commission is struck off.  A net tariff
    (:func:`is_net_tariff`) receives no renewal commission at all, 0 (decision of 2026-11-26).

    Override reason: the renewal commission is a rate on the charged instalment from the
    second policy year, and the makler's rate is its own, products/kapitallebensversicherung/technical-notes.md:837
    """
    if is_net_tariff():                                              # noqa: F821
        return 0.0
    rate = param("comm_renew_makler") if is_makler() else param("comm_renew_prem_inst")   # noqa: F821
    return (rate * prem_charged_inst_pp(t) * pols_if(t)                                # noqa: F821
            if duration(t) > 0 else 0.0)


# --- the Stornohaftung (clawback of the initial commission) -----------------

def comm_clawback_years():
    """The length of the Stornohaftung in whole policy years, the item ``comm_clawback_years``: 5.

    product-spec.md footnote 104. The period in months is twelve times this item, the denominator
    of :func:`comm_clawback_frac`.
    """
    return float(param("comm_clawback_years"))                       # noqa: F821


def comm_clawback_frac(t):
    """The share of the *Abschlussprovision* a surrender in month t repays: one sixtieth for each month
    of the Stornohaftung period still missing at the exit.

    The exit falls at the end of month t, which counts from issue, so the contract has run
    ``t + 1`` months by then and ``12 x comm_clawback_years() - (t + 1)`` months of the period
    are missing; the share is that count over the period, ``(60 - (t + 1)) / 60`` for the shipped
    five years. Zero from the month the period is complete, and zero for an exit later than it.
    """
    months = 12.0 * comm_clawback_years()                            # noqa: F821
    missing = months - (t + 1)
    if missing <= 0.0:
        return 0.0
    return missing / months


def comm_clawback(t):
    """The Stornohaftung in month t: the *Abschlussprovision* the intermediaries repay on the exits of
    month t, ``comm_init_rate() x beitragssumme() x comm_clawback_frac(t) x pols_lapse(t)`` (product-spec.md
    footnote 104).

    The base is the commission paid at conclusion, :func:`comm_init_rate` times the *Beitragssumme*,
    so it follows the channel, the tariff tier and the net tariff exactly as the commission does; a
    direkt or net contract carries none, since its rate is 0. The base is read whether or not the point is
    new business, as the commission was paid before an in-force point's frame opens. The renewal
    commission is not clawed back, since only the initial commission is repaid.

    Only the exits that pay the *Rückkaufswert* carry it. A *Dauerabkürzung* exit (:func:`dauerabk_month`)
    pays the *Ablauf* amount and is not a *Rückkauf*, so it does not. The calls of the *Abrufphase* and a
    failed *Beitragsfreistellung* election are surrenders in the cash flow and carry it.

    A cash-flow line only: the surrender value, the reserves and the premium are unchanged, since the
    intermediary, not the policyholder, bears the repayment, and the pricing equivalence carries no commission.
    """
    rate = comm_init_rate()                                          # noqa: F821
    if rate == 0.0 or dauerabk_month(t):                             # noqa: F821
        return 0.0
    return rate * beitragssumme() * comm_clawback_frac(t) * pols_lapse(t)   # noqa: F821


def comm_cap_cut_pp(t):
    """The Provisionsprüfung cut per policy in month t: the part of the *Abschlussprovision* still held
    after the Stornohaftung that would lift the *Abschlussprovision* plus the *Rückkaufswert* above the
    *gezahlte Beiträge*, in euros (product-spec.md footnote 105).

    The commission retained after the Stornohaftung is ``comm_init_rate() x beitragssumme() x (1 - comm_clawback_frac(t))``.
    The room left under the premiums paid is ``prem_cum_pp(t) - surr_value_pp(t)``, floored at zero. The cut is
    what the retained commission exceeds that room by, floored at zero, so that the commission kept plus the
    *Rückkaufswert* do not exceed the premiums paid. The Stornohaftung and the cut together repay at most the
    commission paid at conclusion.

    Only the exits that pay the *Rückkaufswert* carry it, as with the Stornohaftung: zero where the commission
    rate is zero (direkt, net) and at a *Dauerabkürzung* exit (:func:`dauerabk_month`), which pays the *Ablauf* amount.
    A revocation of the first month (footnote 117) pays the premiums paid to date, which leave no room for the
    commission, so its share of the exits carries the whole retained commission.
    """
    rate = comm_init_rate()                                          # noqa: F821
    if rate == 0.0 or dauerabk_month(t):                             # noqa: F821
        return 0.0
    retained = rate * beitragssumme() * (1.0 - comm_clawback_frac(t))   # noqa: F821
    room = max(0.0, prem_cum_pp(t) - surr_value_pp(t))               # noqa: F821
    cut = max(0.0, retained - room)
    # a revocation pays the premiums paid to date, so its room is zero and the whole retained commission is cut (footnote 117)
    f = widerruf_share(t)                                            # noqa: F821
    return (1.0 - f) * cut + f * retained


def comm_cap_cut(t):
    """The Provisionsprüfung repayment in month t: :func:`comm_cap_cut_pp` on the surrenders of month t,
    ``comm_cap_cut_pp(t) x pols_lapse(t)`` (product-spec.md footnote 105).

    A cash-flow line only, like :func:`comm_clawback`: the surrender value, the reserves, the premium and the
    pricing equivalence are unchanged, since the cut is borne by the intermediary.
    """
    return comm_cap_cut_pp(t) * pols_lapse(t)                        # noqa: F821


def commissions(t):
    """Commission outgo in month t, net of the Stornohaftung and of the Provisionsprüfung:
    ``comm_init(t) + comm_renew(t)`` less :func:`comm_clawback` less :func:`comm_cap_cut` (product-spec.md
    footnotes 104 and 105).

    The clawback and the cut are repayments by the intermediary, so they reduce the commission line of the
    statement in the months of a surrender. :func:`net_cf` subtracts this line once, so they are an income
    there, and :func:`check_net_cf` reconciles them, the statement carrying the same ``commissions`` column.

    Override reason: an initial commission is repaid pro rata on a surrender in the first five years, and
    the commission is cut where it would lift the Abschlussprovision plus the Rückkaufswert above the premiums
    paid, products/kapitallebensversicherung/technical-notes.md, "The Stornohaftung" and "The Provisionsprüfung"
    """
    return comm_init(t) + comm_renew(t) - comm_clawback(t) - comm_cap_cut(t)   # noqa: F821


# --- the fees of the events (Gebuehren) ------------------------------------

def fee_deferral():
    """The fee per *Stundung* in euros per policy in force, the item ``fee_deferral`` of
    *param_tariff_type.csv*: 15 (product-spec.md footnote 106).
    """
    return float(param("fee_deferral"))                              # noqa: F821


def fee_topup():
    """The fee per *Zuzahlung* in euros per policy in force, the item ``fee_topup`` of
    *param_tariff_type.csv*: 15 (product-spec.md footnote 106).
    """
    return float(param("fee_topup"))                                 # noqa: F821


def fee_payment_change():
    """The fee per change of the *Zahlweise* in euros per policy in force, the item ``fee_payment_change``
    of *param_tariff_type.csv*: 15 (product-spec.md footnote 106).
    """
    return float(param("fee_payment_change"))                        # noqa: F821


def change_m():
    """The policy month in which the agreed change of the premium payment frequency is agreed, counted
    from 1; 0 = none. From the model point's column ``change_m``, the month :func:`prem_freq_changes` reads
    (product-spec.md footnote 64). The fee of the change falls in this month (footnote 106).

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return int(model_point()["change_m"])                            # noqa: F821


def fee_deferral_pp(t):
    """The *Stundung* fee per policy in month t, in euros: :func:`fee_deferral` in the month the deferral
    starts, :func:`duration_m_init` (the valuation month), where the contract is ``deferred`` at the valuation
    date and a deferral still runs (:func:`deferral_m_left`); zero otherwise.

    The *Stundung* is read as agreed at the valuation date, the month the deferral starts in the frame
    (footnote 47), and carries its fee there (**[std]**, footnote 106).
    """
    if t != duration_m_init():                                       # noqa: F821
        return 0.0
    if prem_status() != "deferred" or deferral_m_left() <= 0:        # noqa: F821
        return 0.0
    return fee_deferral()                                            # noqa: F821


def fee_topup_pp(t):
    """The *Zuzahlung* fee per policy in month t, in euros: :func:`fee_topup` in the month the agreed top-up
    falls, :func:`topup_m` (:func:`event_falls`), where :func:`topup_amount` is above zero; zero otherwise.

    It is charged on every *Zuzahlung* the contract agrees, whatever its ``topup_effect``: the fee belongs to
    the event, and the effect of the top-up is the product's own (footnote 106).
    """
    if topup_amount() <= 0.0 or not event_falls(topup_m(), t):      # noqa: F821
        return 0.0
    return fee_topup()                                               # noqa: F821


def fee_payment_change_pp(t):
    """The fee of a change of the *Zahlweise* per policy in month t, in euros: :func:`fee_payment_change` in
    the month the change is agreed, :func:`change_m` (:func:`event_falls`), where :func:`prem_freq_changes`
    gives a change to a frequency other than :func:`prem_freq`; zero otherwise.

    The change takes effect at the next policy-year start, as before (footnote 64); its fee falls in the
    month it is agreed (footnote 106).
    """
    changes = prem_freq_changes()                                    # noqa: F821
    if not changes or changes[0][1] == prem_freq():                  # noqa: F821
        return 0.0
    if not event_falls(change_m(), t):                               # noqa: F821
        return 0.0
    return fee_payment_change()                                      # noqa: F821


def fees_pp(t):
    """The fees per policy in month t, in euros: the *Stundung*, *Zuzahlung* and *Zahlweise* fees of the
    month, :func:`fee_deferral_pp`, :func:`fee_topup_pp` and :func:`fee_payment_change_pp` (footnote 106).
    """
    return fee_deferral_pp(t) + fee_topup_pp(t) + fee_payment_change_pp(t)   # noqa: F821


def fees_cf(t):
    """The fee income of month t, :func:`fees_pp` times the contracts in force at the start of the month,
    :func:`pols_if`. Income positive: it enters :func:`net_cf` beside the loan interest, and it is the
    column ``fees_cf`` of the statement, which :func:`check_net_cf` reconciles (footnote 106). Zero in every
    month where no event falls in the frame.
    """
    return fees_pp(t) * pols_if(t)                                   # noqa: F821


# --- the reinsurance of the sum above the retention ------------------------

def reins_retention():
    """The retention of the reinsurance in euros, from the item ``reins_retention`` of *param_tariff_type.csv*:
    250 000 EUR. The part of the guaranteed death sum above it is ceded to the reinsurer (product-spec.md
    footnote 108). A retention at or above every sum insured leaves the reinsurance inert.

    Override reason: the sum above 250 000 EUR is reinsured, products/kapitallebensversicherung/product-spec.md, footnote 108
    """
    return float(param("reins_retention"))                           # noqa: F821


def reins_loading():
    """The reinsurance premium as a multiple of the risk premium of the ceded part, from the item ``reins_loading``:
    1.10, 110 percent (product-spec.md footnote 108).

    Override reason: the reinsurance premium is 110 percent of the risk premium of the ceded part,
    products/kapitallebensversicherung/product-spec.md, footnote 108
    """
    return float(param("reins_loading"))                             # noqa: F821


def reins_sum_pp(t):
    """RS(t): the ceded part of the guaranteed death sum per policy in month t, in euros:
    ``max(0, SI(k) x death_ratio() - reins_retention())`` with ``k = duration(t)``, where ``SI(k)`` is
    :func:`sum_insured_pp`, so a paid-up contract cedes the part of its paid-up sum above the retention.
    The guaranteed sum only: the surplus balances of :func:`benefit_full_pp` are not ceded. Zero under termfix.

    Override reason: the sum above the retention is ceded, products/kapitallebensversicherung/product-spec.md, footnote 108
    """
    if termfix():                                                    # noqa: F821
        return 0.0
    death_sum = sum_insured_pp(duration(t)) * death_ratio()          # noqa: F821
    return max(0.0, death_sum - reins_retention())


def reins_prem(t):
    """The reinsurance premium of month t, in euros, outgo positive: ``reins_loading() x pols_death(t) x
    reins_sum_pp(t)``, the risk premium of the ceded part, the expected deaths of the month times the ceded sum, at
    the death rate the contract's exits are taken at (:func:`joint_mort_rate_mth`), loaded to 110 percent.
    It is charged on the policies in force, whether or not a premium is paid, and it enters :func:`net_cf` as an
    outgo, the column ``reins_prem`` of the statement (product-spec.md footnote 108). It is not in the premium
    equivalence: the policyholder's premium and reserves are the direct business's.

    Override reason: the reinsurance premium is an outgo of the statement, products/kapitallebensversicherung/product-spec.md, footnote 108
    """
    return reins_loading() * pols_death(t) * reins_sum_pp(t)         # noqa: F821


def reins_recovery_pp(t):
    """The recovery of the reinsurance per death claim in month t, per policy, in euros: the ceded part paid by the
    reinsurer, ``reins_sum_pp(t)``, capped at the death leg :func:`death_leg_pp` of the claim, and on the non-suicide
    share only in the first policy years (``1 - suicide_share`` where ``duration(t) < suicide_years``), since the
    suicide share is paid the surrender value, which the reinsurer does not cover. Likewise the war share of
    :func:`war_death_share` is not covered: the recovery is on the share ``1 - war_death_share()`` only. Likewise
    the share :func:`benefit_exclusion_share` of an agreed exclusion of benefits (footnote 119) is not covered.

    Override reason: the reinsurer pays the ceded part of the death claim, products/kapitallebensversicherung/product-spec.md, footnote 108
    """
    share = 1.0
    if duration(t) < param("suicide_years"):                         # noqa: F821
        share = 1.0 - param("suicide_share")                         # noqa: F821
    # the war death pays the Rückkaufswert, which the reinsurer does not cover either (footnote 115)
    share = share * (1.0 - war_death_share())                        # noqa: F821
    # the agreed exclusion pays the Rueckkaufswert on its share of the deaths, which the reinsurer does not cover
    # either (product-spec.md footnote 119)
    share = share * (1.0 - benefit_exclusion_share())                # noqa: F821
    return share * min(reins_sum_pp(t), death_leg_pp(t))             # noqa: F821


def reins_recovery(t):
    """The reinsurance recovery of month t, in euros, income positive: ``pols_death(t) x reins_recovery_pp(t)``,
    the death claims of the month times the recovery per claim, the same count the column ``claims_death`` takes.
    It enters :func:`net_cf` as an income, the column ``reins_recovery`` of the statement (product-spec.md footnote 108),
    and it leaves the gross death claims of :func:`claims` unchanged.

    Override reason: the reinsurance recovery is an income of the statement, products/kapitallebensversicherung/product-spec.md, footnote 108
    """
    return pols_death(t) * reins_recovery_pp(t)                      # noqa: F821


# --- output ----------------------------------------------------------------

def check_net_cf_scale(t):
    """The scale of :func:`check_net_cf`'s tolerance in month t: the sum insured, at least 1.

    :func:`check_net_cf` is true when the cash flow statement reconciles in every projected
    policy year.

    **This library's first ruling**: every model publishes the identity that reconstructs
    ``net_cf(t)`` from its own cash flow statement's published parts, so that the headline
    number of a cash flow model is not the one quantity nothing checks.  No argument, one bool
    over all ``t``; :func:`check_net_cf_resid` gives the signed residual of the year that
    failed.

    Override reason: the statement is checked relative to the sum insured,
    products/kapitallebensversicherung/technical-notes.md:904
    """
    return max(sum_assured(), 1.0)                                   # noqa: F821


def check_pols_roll_fwd_resid(t):
    """The in-force roll-forward residual in policy year t; zero everywhere.

    ``pols_if(t) - pols_if(t+1) - pols_death(t) - pols_lapse(t)``, plus in the final policy
    year the difference between :func:`pols_maturity` and the survivors of that year's
    mortality.  The recursion multiplies ``(1 - q)(1 - w)`` while the exits are formed
    separately, so the two agree by algebra when - and only when - every one of them is read
    at the same ``t``.  What it catches is a **misindexed recursion**, and in the last year a
    maturity count that is not exactly the cohort that survived to it.
    """
    r = (pols_if(t) - pols_if(t + 1) - pols_death(t) - pols_lapse(t))
    if t == proj_len() - 1:
        r += pols_maturity(t) - pols_if_at(t, "AFT_DEATH")
    return r


def check_pols_roll_fwd():
    """True when the in-force roll-forward closes in every projected policy year.

    No argument, one bool over all ``t``; :func:`check_pols_roll_fwd_resid` gives the signed
    residual of the year that failed.
    """
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)                  # noqa: F821
    return all(abs(check_pols_roll_fwd_resid(t)) <= tol
               for t in range(t_start(), proj_len()))


def pols_exits_cum(t):
    """The deaths, surrenders and maturities from ``t_start()`` through t; 0 before.

    A running total: each month adds ``pols_death(t) + pols_lapse(t) + pols_maturity(t)`` to
    the month before, so a month costs one step rather than re-summing the frame.  It equals
    the direct sum over the exit cells up to floating-point noise (Python's ``sum`` is
    compensated, this total is not), far inside the tolerance of
    :func:`check_decrement_closure`.  A recursion over the exit cells only, never over
    :func:`pols_if`.
    """
    if t < t_start():
        return 0
    return pols_exits_cum(t - 1) + (pols_death(t) + pols_lapse(t) + pols_maturity(t))


def check_decrement_closure_resid(t):
    """The cumulative decrement-closure residual at the end of policy year t; zero.

    Deaths plus surrenders plus maturities up to ``t``, plus the survivors carried into
    ``t + 1`` before the *Ablauf*, less the original cohort.  It is built by **direct
    summation over the exit cells**, the running total :func:`pols_exits_cum`, with no
    reference to the recursion that produced :func:`pols_if`, which is what makes it more
    than the telescope of :func:`check_pols_roll_fwd`: it catches a wrong starting cohort,
    an exit counted in two places, and a maturity that double-counts the final year's
    surrenders.
    """
    exits = pols_exits_cum(t)
    carried = pols_if(t + 1) if t < proj_len() - 1 else 0.0
    return exits + carried - coinsurance_share() * pols_if_init()


def check_decrement_closure():
    """True when deaths, surrenders, maturities and survivors account for the whole cohort.

    No argument, one bool over all ``t``; :func:`check_decrement_closure_resid` gives the
    signed residual of the year that failed.  At ``t = proj_len() - 1`` it is the notes'
    closure identity: the three exit streams sum to the carrier's opening count, :func:`coinsurance_share` times
    :func:`pols_if_init` (the whole count where the share is 1), exactly.
    """
    tol = roll_fwd_tol() * max(pols_if_init(), 1.0)                  # noqa: F821
    return all(abs(check_decrement_closure_resid(t)) <= tol
               for t in range(t_start(), proj_len()))


def check_res_roll_fwd_resid(k):
    """The *Deckungskapital* roll-forward residual in **policy year** k; zero everywhere.

    ``res_pp_at(k, "AFT_INT") - res_pp(k + 1)``: the Fackler recursion

        (V(k) + P^Z + uplift) (1 + i1) = f q1(k) SD + (1 - q1(k)) V(k+1)

    computed **retrospectively** on the left and **prospectively** on the right.  This is the
    strongest single check in the model: it proves that the premium, the first-order
    mortality, the interest rate and the prospective reserve formula are mutually consistent,
    and it fails on a *Risikozuschlag* applied to the survivorship, a Zillmer premium
    amortised over the wrong annuity, a reserve read at the wrong duration, and an
    *abgekürzte Beitragszahlungsdauer* that keeps crediting a premium after it has stopped.

    In the *Beitragsfreistellung* year the identity it asserts is a different one -
    :func:`bfz_uplift_pp` is defined to close it - and there it says that the paid-up sum was
    bought at exactly the § 169 value.

    It is a **policy-year** identity and stays one on the monthly grid: an annual Fackler
    recursion at an annual *Rechnungszins*, which is what the tariff defines.
    """
    return res_pp_at(k, "AFT_INT") - res_pp(k + 1, "res")


def check_res_roll_fwd():
    """True when the guaranteed reserve rolls forward in every projected policy year.

    No argument, one bool over all policy years ``k``; :func:`check_res_roll_fwd_resid` gives
    the signed residual of the year that failed.
    """
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    return all(abs(check_res_roll_fwd_resid(k)) <= tol
               for k in range(k_start(), proj_len_y()))


def check_surplus_roll_fwd_resid(k):
    """The active *Überschussverwendung* ledger's residual in **policy year** k; zero.

    The legs are read at the use of the year, :func:`surplus_use_of`: the old use before the switch and
    :func:`surplus_use_next` from it (footnote 71). The balance leg ``av_sur_pp(k+1) - [av_sur_pp_at(k, "AFT_INT")
    + C(k)]``, with ``C(k)`` counted where the use accumulates (``ansammlung``, ``dauerabkuerzung``, ``fonds``,
    ``erlebensbonus``), the bonus leg ``bonus_si_pp(k+1) - [bonus_si_pp(k) + C(k) / bonus_pu_single_prem(k+1)]``
    under ``bonus``, the price on the bonus basis of generation 2025 (footnote 70); the *Barauszahlung* leg
    ``B(12k+11) - C(k)`` under ``bar``; the *Todesfallbonus* leg ``D(k+1) - [D(k) + G(k)]`` under
    ``todesfallbonus``; and the *Beitragsverrechnung* leg ``prem_rebate_pp(k) - min(prem_pp(k), C(k-1))`` where
    the year before was ``beitragsverrechnung``; and the *Direktgutschrift* leg ``direct_paid_pp(12k+11) - D(k)``
    (footnote 112), the amount paid at the anniversary less the amount declared as the direct credit, under every use.
    Under ``bar`` and ``todesfallbonus`` the balance of the pool in
    force in the year must be zero at both ends, since no balance is held there; a pool of the old form held over
    a switch is not that pool and is not read.

    The function returns the largest leg, signed, so that a model that credits the same surplus to two ledgers
    fails here rather than paying it twice. All legs are **policy-year** ledgers and stay so: the declaration is
    an annual act and the finer grid does not subdivide it.
    """
    use = surplus_use_of(k)                                          # noqa: F821
    in_force = "new" if surplus_switched(k) else "old"               # noqa: F821
    held = pool_value_pp(in_force, k) + pool_value_pp(in_force, k + 1)  # noqa: F821
    balance = (surplus_credit_pp(k)                                  # noqa: F821
               if use in ("ansammlung", "dauerabkuerzung", "fonds", "erlebensbonus") else 0.0)
    legs = [av_sur_pp(k + 1) - (av_sur_pp_at(k, "AFT_INT") + balance)]
    price_credit = (surplus_credit_pp(k) / bonus_pu_single_prem(k + 1)  # noqa: F821
                    if use == "bonus" else 0.0)
    legs.append(bonus_si_pp(k + 1) - (bonus_si_pp(k) + price_credit))
    legs.append(surplus_paid_pp(12 * k + 11)                         # noqa: F821
                - (surplus_credit_pp(k) if use == "bar" else 0.0)    # noqa: F821
                + (held if use == "bar" else 0.0))
    legs.append(death_bonus_pp(k + 1)                                # noqa: F821
                - (death_bonus_pp(k) + death_bonus_grant_pp(k))      # noqa: F821
                + (held if use == "todesfallbonus" else 0.0))
    rebate_due = (min(prem_pp(k), surplus_credit_pp(k - 1))          # noqa: F821
                  if k > k_start() and surplus_use_of(k - 1) == "beitragsverrechnung"  # noqa: F821
                  else 0.0)
    legs.append(prem_rebate_pp(k) - rebate_due)                      # noqa: F821
    legs.append(direct_paid_pp(12 * k + 11) - surplus_direct_pp(k))  # noqa: F821
    return max(legs, key=abs)


def check_surplus_roll_fwd():
    """True when the live surplus ledger closes in every projected policy year.

    No argument, one bool over all policy years ``k``; :func:`check_surplus_roll_fwd_resid`
    gives the signed residual of the year that failed.
    """
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    return all(abs(check_surplus_roll_fwd_resid(k)) <= tol
               for k in range(k_start(), proj_len_y()))


def check_surr_floor_resid(k):
    """The § 169 Abs. 3 VVG surrender-floor residual in **policy year** k; zero everywhere.

    The sum of four one-sided violations, each of which can only be negative:
    ``res_guar_pp(k)`` below :func:`res_zill_pp` at ``k + 1``, below :func:`res_min_pp` at
    ``k + 1``, below zero, and the *Rückkaufswert* payable at that year's anniversary —
    ``surr_value_pp(12k + 11)`` — below zero.  The two reserve comparisons
    are made only while the contract is premium-paying: once it is *beitragsfrei* the
    premium-paying constructions describe a contract that no longer exists, and the floor is
    already inside the paid-up sum that was bought.

    The payable leg is only asserted non-negative. For generations 1942, 1967 and 1987 the
    surrender value is zero while :func:`surr_gate_open` is closed, which is below the § 169
    floor of the reserves in those years; that is the product's deliberate gate (decision of
    2026-11-26), not a breach this check reads, and the reserve legs above are unchanged by it.

    Near-trivial by construction, since :func:`res_guar_pp` is that maximum - and published
    for the same reason frlib publishes its gate checks: the rule is written twice, so the two
    disagree if either is edited.  What it guards against is the specific and tempting error
    of publishing the Zillmer reserve alone as the surrender value, which understates it at
    essentially every duration on a *gezillmert* contract.
    """
    r = min(0.0, res_guar_pp(k)) + min(0.0, surr_value_pp(12 * k + 11))
    if pu_share(k) <= 0.0:                                           # noqa: F821
        r += min(0.0, res_guar_pp(k) - res_zill_pp(k + 1, "surr"))
        r += min(0.0, res_guar_pp(k) - res_min_pp(k + 1, "surr"))
    return r


def check_surr_floor():
    """True when the § 169 Abs. 3 floor holds in every projected policy year.

    No argument, one bool over all policy years ``k``; :func:`check_surr_floor_resid` gives
    the signed residual of the year that failed.  The *Rückkaufswert* is also checked
    non-negative in **every month** by :func:`check_surr_nonneg`, because the monthly grid
    quotes one in eleven months the annual grid never priced.
    """
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    return all(abs(check_surr_floor_resid(k)) <= tol
               for k in range(k_start(), proj_len_y()))


def check_surr_nonneg_resid(t):
    """``min(0, surr_value_pp(t))``: the *Rückkaufswert* payable in month t, one-sided.

    Zero everywhere, and it exists because the monthly grid quotes a surrender value in the
    eleven months of each policy year the annual grid never priced.  Those months are paid on
    the **last** anniversary's § 169 value (:func:`res_guar_close_pp`), which is a different
    and smaller number than the one the annual model used — for a monthly payer interpolated
    between the anniversaries (:func:`surr_guar_close_pp`, footnote 116), so the guaranteed leg
    rises by a twelfth of the year's accrual a month. In the first eleven months of a *gezillmert*
    contract an annual payer's guaranteed leg is exactly zero; a monthly payer's is the linear
    accrual of the first year, which the residual does not bound from above.  A model that reached for the coming
    anniversary's value instead would pay a forward-looking amount; a model that subtracted a
    *Stornoabzug* from a zero guaranteed value and forgot the *Überschussguthaben* could go
    negative.  This says it does not.

    The open acquisition cost of an in-force point (:func:`acq_open_bal_pp`) is deducted inside
    :func:`surr_value_pp`, and that deduction can exceed the balances standing in the early months
    of a *gezillmert* contract.  :func:`surr_value_pp` floors the result at zero, so this residual
    is zero by construction for that deduction; it stays as the guard that the floor is not
    removed.
    """
    return min(0.0, surr_value_pp(t))


def check_surr_nonneg():
    """True when the *Rückkaufswert* is non-negative in every projected month."""
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    return all(abs(check_surr_nonneg_resid(t)) <= tol
               for t in range(t_start(), proj_len()))


def check_equivalence_resid(t):
    """The first-order pricing equivalence residual; the same value at every month t.

    ``B (1 - beta - delta) a_m + Z a_s - alpha B m - tariff_benefit_pv - gamma SE a_n``, with ``beta`` and
    ``gamma`` the loadings after the *Summenrabatt* (:func:`load_admin_prem_eff`, :func:`load_admin_sum_eff`,
    footnote 103), ``delta`` the
    direkt contract's running cost :func:`acq_run_prem_rate` (zero otherwise) and ``B`` the derived
    premium of :func:`prem_equiv_gross_pp` rounded by :func:`prem_round_pp`, *before* the flat reduction of
    :func:`prem_reduction_factor`: the equivalence is struck on that premium, and the reduction is
    a price concession on top of it, not a change of the tariff's loadings.  The rounding moves ``B``
    by at most half a step, so the residual of the rounded premium is at most the rounding band that
    :func:`check_equivalence` allows for it.  ``Z a_s`` is the present
    value of the makler's surcharge, zero for every other sales channel (:func:`surcharge_frac`).
    It does not depend on ``t`` - the equivalence is struck once, at issue - and it carries the argument only so
    that every ``check_*`` in this library has the same shape.  Zero where the model point
    states the premium, in ``prem_gross_level_pp`` or in ``prem_current_pp`` (:func:`prem_stated_pp`):
    there is no equivalence to assert.

    Note that it charges ``alpha_rate() * B * m`` on the tariff's own *Beitragssumme* and **not**
    :func:`zillmer_amount`: the acquisition cost is in the premium whether or not the contract is
    zillmered, which is why a *gezillmerte* and a non-*gezillmerte* edition of one tariff cost the same.

    Override reason: the premium the equivalence is tested on is the rounded one the contract charges,
    products/kapitallebensversicherung/product-spec.md footnote 101
    """
    if prem_stated_pp() > 0.0:                                       # noqa: F821
        return 0.0
    return equiv_resid_at(prem_round_pp(prem_equiv_gross_pp()))     # noqa: F821


def equiv_resid_at(B):
    """The first-order pricing equivalence residual at the annual premium ``B`` per policy, in euros:
    the expression of :func:`check_equivalence_resid`, with ``B`` for ``prem_equiv_gross_pp()``.

    The residual is linear in ``B``. Its slope is the present value of the premium per euro, the
    :func:`equiv_resid_slope`, which :func:`check_equivalence` reads to size the rounding band.
    """
    surcharge_pv = (surcharge_frac() * B * prem_term()                # noqa: F821
                    * ann_surcharge("prem") / surcharge_years())      # noqa: F821
    return (B * (1.0 - load_admin_prem_eff("prem") - acq_run_prem_rate())  # noqa: F821
            * tariff_annuity("prem")                                  # noqa: F821
            + surcharge_pv
            - alpha_rate("prem") * B * prem_term()                    # noqa: F821
            - tariff_benefit_pv("prem")                               # noqa: F821
            - load_admin_sum_eff("prem") * sum_assured() * tariff_term_annuity("prem"))  # noqa: F821


def equiv_resid_slope():
    """The slope of :func:`equiv_resid_at` in ``B``: the residual per euro of annual premium, the
    present value of the premium per policy less its loadings. Read by :func:`check_equivalence` for the
    rounding band, ``abs(slope) * prem_round_step() / 2``, the largest residual the rounding can cause."""
    return equiv_resid_at(1.0) - equiv_resid_at(0.0)                 # noqa: F821


def check_equivalence():
    """True when the first-order pricing equivalence closes.

    No argument, one bool; :func:`check_equivalence_resid` gives the signed residual.  It is
    what makes :func:`prem_gross_level_pp` a derived quantity rather than an asserted one, and it is
    the only check that would fail if the *Beitragssumme* were formed on the loaded
    *Zahlbeitrag* instead of on the *Bruttobeitrag*.  The tolerance is the roll-forward tolerance plus
    the rounding band of the premium (:func:`equiv_resid_slope`, half a :func:`prem_round_step`), since
    the premium charged is the derived one rounded to its step.
    """
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    tol += abs(equiv_resid_slope()) * prem_round_step() / 2.0        # noqa: F821
    return all(abs(check_equivalence_resid(t)) <= tol
               for t in range(t_start(), proj_len()))


def check_prem_pattern_resid(t):
    """The premium pattern's present-value residual; the same value at every month t, zero on ``level``.

    ``sum v^y p1(y) prem_pattern_factor(y)`` over the premium term, less :func:`tariff_annuity` ``("prem")``:
    the premiums of the pattern, discounted on the premium basis with survivorship, carry the same present
    value as the level premium they shape (footnote 86). The pattern is struck once, at issue, so the
    residual does not depend on ``t``; it carries the argument so that every ``check_*`` has the same shape.
    Zero on ``level``, since the factor is then 1 in every year.
    """
    if premium_pattern() == "level":                                 # noqa: F821
        return 0.0
    pattern_pv = sum(disc_factor(y, "prem") * pols_tariff(y, "prem")  # noqa: F821
                     * prem_pattern_factor(y)                         # noqa: F821
                     for y in range(prem_term()))                     # noqa: F821
    return pattern_pv - tariff_annuity("prem")                        # noqa: F821


def check_prem_pattern():
    """True when the premium pattern carries the present value of the level premium.

    No argument, one bool; :func:`check_prem_pattern_resid` gives the signed residual. True on ``level``.
    """
    tol = roll_fwd_tol() * max(tariff_annuity("prem"), 1.0)          # noqa: F821
    return abs(check_prem_pattern_resid(t_start())) <= tol           # noqa: F821


def check_rechnungszins_cap_resid(t):
    """The § 2 DeckRV ceiling residual; zero unless the guarantee exceeds the generation's cap.

    ``min(0, hoechstrechnungszins() - rechnungszins())``, the same value at every ``t``.
    A **parameter invariant rather than a roll-forward identity**, and it lives in the model rather than in
    a build script because a German model point's generation *is* an assumption: a 4,00 %
    guarantee on a 2025 generation is not a stress, it is a data error.
    """
    return min(0.0, hoechstrechnungszins() - int_rate("res"))


def check_rechnungszins_cap():
    """True when the contract's *Rechnungszins* is within its generation's *Höchstrechnungszins*.

    No argument, one bool; :func:`check_rechnungszins_cap_resid` gives the signed shortfall.
    """
    return all(abs(check_rechnungszins_cap_resid(t)) <= roll_fwd_tol()  # noqa: F821
               for t in range(t_start(), proj_len()))


def check_zillmer_cap_resid(t):
    """The § 4 DeckRV ceiling residual; zero unless the *Zillmersatz* exceeds the generation's cap.

    ``min(0, zillmer_max() - zillmer_rate() zillmer_base() / zillmer_cap_base()) + min(0,
    zillmer_max() * zillmer_cap_base() - zillmer_amount())``, the same value at every ``t``: the
    rate against the ceiling and the zillmered amount against the ceiling applied to the base of
    the generation, the *Beitragssumme* or, for generations 1942, 1967 and 1987, the
    *Versicherungssumme*.  A makler's 25 ‰ of the *Beitragssumme* is therefore tested against the
    ceiling of a generation that is struck on the *Versicherungssumme* in euros, not in rates.

    It is asserted **separately** from :func:`check_surr_floor` on purpose.  § 4 DeckRV caps
    **how much** may be zillmered at all - a cap on the *charge* - while § 169 Abs. 3 VVG
    fixes **how** the acquisition cost is spread for the surrender floor - a floor on the
    *value*.  Conflating the two is a documented failure mode, and one search summary in the
    research corpus does exactly that.
    """
    # The rate is restated on the base of the ceiling, so that a makler's Beitragssumme rate is
    # compared with the ceiling of a generation struck on the Versicherungssumme; for every other
    # channel the two bases coincide and the ratio is 1.
    return (min(0.0, zillmer_max() - zillmer_rate("res") * zillmer_base() / zillmer_cap_base())
            + min(0.0, zillmer_max() * zillmer_cap_base() - zillmer_amount("res")))


def check_zillmer_cap():
    """True when the *Zillmersatz* is within its generation's *Höchstzillmersatz*.

    No argument, one bool; :func:`check_zillmer_cap_resid` gives the signed shortfall.
    """
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    return all(abs(check_zillmer_cap_resid(t)) <= tol
               for t in range(t_start(), proj_len()))


def check_pause_cap():
    """True when the premium pause is split at the cap: the months the frame runs as a pause and the months
    carried as a *Beitragsfreistellung* add up to ``pause_m_left``, neither is negative, and where a pause
    runs the months used before it and the months it runs stay within :func:`pause_m_cap`.

    No argument, one bool. Zero excess and a used count within the cap, as on every shipped point, is the
    neutral case (decision of 2026-11-26, product-spec.md footnote 50).
    """
    run = pause_m_run()                                              # noqa: F821
    exc = pause_m_excess()                                           # noqa: F821
    return (run >= 0 and exc >= 0 and run + exc == pause_m_left()    # noqa: F821
            and (run == 0 or pause_m_used_init() + run <= pause_m_cap()))  # noqa: F821


# --- the guaranteed insurability increases (Nachversicherung) --------------

def nv_sum_used_init():
    """The sum of guaranteed insurability increases already taken before the valuation date, per policy, from
    the model point's column ``nv_sum_used_init``. Read by :func:`nv_sum_cap`, where it counts against the
    original sum insured (decision of 2026-11-27, product-spec.md footnote 61).

    Any value below 0 raises a ``ValueError``.
    """
    v = float(model_point()["nv_sum_used_init"])                     # noqa: F821
    if v < 0:
        raise ValueError("invalid nv_sum_used_init")
    return v


def nv_sum_cap():
    """The most a contract may take in guaranteed insurability increases in all, per policy: the original sum
    insured :func:`sum_assured` less :func:`nv_sum_used_init`, never below 0. The increases already taken and
    the new one together do not exceed the sum insured at issue (decision of 2026-11-27, **[std]**;
    product-spec.md footnote 61).
    """
    return max(0.0, sum_assured() - nv_sum_used_init())              # noqa: F821


def nv_sum_run():
    """The sum of the requested increase the contract takes, per policy: the model point's ``nv_sum`` where it
    stays within :func:`nv_sum_cap`, otherwise what the cap leaves, never below 0 (decision of 2026-11-27,
    **[std]**; product-spec.md footnote 61).
    """
    requested = float(model_point()["nv_sum"])                       # noqa: F821
    return max(0.0, min(requested, nv_sum_cap()))                    # noqa: F821


def nv_sum_excess():
    """The part of the requested increase that lies beyond the cap: ``nv_sum`` less :func:`nv_sum_run`. It is
    not granted, and it does not enter the sum insured (decision of 2026-11-27, **[std]**; product-spec.md
    footnote 61).
    """
    return float(model_point()["nv_sum"]) - nv_sum_run()             # noqa: F821


def check_nv_sum_cap():
    """True when the requested increase is split at the cap: the part taken and the part refused add up to
    ``nv_sum``, neither is negative, and the increases taken in all, ``nv_sum_used_init`` plus the part taken,
    stay within the original sum insured :func:`sum_assured`.

    No argument, one bool. A zero increase and a used sum within the sum insured, as on every shipped point,
    is the neutral case (decision of 2026-11-27, product-spec.md footnote 61).
    """
    run = nv_sum_run()                                               # noqa: F821
    exc = nv_sum_excess()                                            # noqa: F821
    tol = roll_fwd_tol() * max(sum_assured(), 1.0)                   # noqa: F821
    return (run >= 0 and exc >= -tol
            and abs(run + exc - float(model_point()["nv_sum"])) <= tol  # noqa: F821
            and nv_sum_used_init() + run <= sum_assured() + tol)     # noqa: F821


def nv_year():
    """The 0-based policy year k_N at whose start the guaranteed insurability increase (*Nachversicherung*) is
    granted, or -1 where none.

    Set where the model point's ``nv_m`` is above 0, the granted part :func:`nv_sum_run` is above 0 and the
    increase is set and not past (:func:`event_acts`). The increase falls at the start of a policy year, so
    ``nv_m - 1`` must be a multiple of 12 (``ValueError`` otherwise, **[std]**, as for the other top-ups). The year
    must lie inside the policy term and before the end of the premium term (``ValueError`` otherwise), and the
    contract must be premium-paying as issued: no *Beitragsfreistellung*, reinstatement, paid-up state at the
    valuation, premium pause, *prem_buyout* top-up or premium pattern other than ``level`` (``ValueError``; these
    combinations are not built). No increase is granted where the attained age :func:`age` of month ``nv_m - 1``
    is above ``nv_end_age`` (product-spec.md footnote 124).
    """
    m = int(model_point()["nv_m"])                                   # noqa: F821
    if m <= 0 or not event_acts(m) or nv_sum_run() <= 0.0:          # noqa: F821
        return -1
    if (m - 1) % 12 != 0:
        raise ValueError("guaranteed increase needs the increase on an anniversary: nv_m - 1 divisible by 12")
    kn = (m - 1) // 12
    if kn >= policy_term() or kn >= prem_term():                     # noqa: F821
        raise ValueError("guaranteed increase after the policy term or the premium term: nothing left to buy over")
    if (bfz_year() > 0 or reinstate_m() > 0 or paid_up_at_valuation()   # noqa: F821
            or pause_m_left() > 0 or topup_buyout_year() >= 0          # noqa: F821
            or premium_pattern() != "level"                            # noqa: F821
            or prem_status() not in ("paying", "complete")):           # noqa: F821
        raise ValueError("guaranteed increase is not built beside a paid-up, reinstated, paused, bought-out "
                         "or patterned premium")
    if age(m - 1) > int(model_point()["nv_end_age"]):                # noqa: F821
        return -1
    return kn


def nv_sum_add_pp():
    """The additional sum insured the guaranteed increase adds per policy, in euros: the granted part
    :func:`nv_sum_run` where the increase is granted (:func:`nv_year` at or above 0), otherwise 0.0. The increase
    carries no *Risikozuschlag* of its own and no acquisition cost (product-spec.md footnote 124).
    """
    if nv_year() < 0:                                                # noqa: F821
        return 0.0
    return nv_sum_run()                                              # noqa: F821


def nv_sum_pp(k):
    """The additional sum insured of the guaranteed increase in force in policy year k, per policy: the sum
    :func:`nv_sum_add_pp` from its anniversary k_N on, zero before and where there is no increase. Read by
    :func:`sum_insured_base_pp` and the risk surplus."""
    kn = nv_year()                                                   # noqa: F821
    if kn < 0 or k < kn:
        return 0.0
    return nv_sum_add_pp()                                           # noqa: F821


def nv_prem_add_pp():
    """The additional annual *Bruttobeitrag* per policy that the guaranteed increase adds, before the
    *Ratenzahlungszuschlag*; 0.0 where there is no increase.

    By the equivalence principle on the first-order basis ``prem`` of the contract at the age reached, over the
    remaining premium term, with the loadings of the premium and of the sum and no acquisition cost, as the premium
    of an increase of the sum under the dynamic (:func:`dyn_prem_add_pp`):

        P (1 - beta - delta) ann_due_prem_fut(k_N) = S (unit_pv(k_N) + gamma dyn_term_ann_fut(k_N))

    (product-spec.md footnote 124).
    """
    kn = nv_year()                                                   # noqa: F821
    if kn < 0:
        return 0.0
    s = nv_sum_add_pp()                                              # noqa: F821
    den = (1.0 - load_admin_prem_eff("prem") - acq_run_prem_rate()) * ann_due_prem_fut(kn, "prem")  # noqa: F821
    if den <= 0.0:
        raise ValueError("the guaranteed increase has no premium term left to fall due in")
    num = s * (dyn_sum_unit_pv(kn, "prem") + load_admin_sum_eff("prem") * dyn_term_ann_fut(kn, "prem"))  # noqa: F821
    return num / den


def nv_prem_extra_pp(k):
    """The premium the guaranteed increase adds to the level premium of policy year k, per policy: the premium
    :func:`nv_prem_add_pp` from its anniversary k_N on, zero before and where there is no increase. Read by
    :func:`prem_level_pp`."""
    kn = nv_year()                                                   # noqa: F821
    if kn < 0 or k < kn:
        return 0.0
    return nv_prem_add_pp()                                          # noqa: F821


def nv_res_prem_pp(purpose):
    """The net premium per policy the guaranteed increase carries on the bases of ``purpose`` every year of the
    premium term from k_N on: ``nv_sum_add_pp() unit_pv(k_N) / ann_due_prem_fut(k_N)``, so that its reserve is zero
    at its start, as :func:`dyn_res_prem_pp`. 0.0 where there is no increase."""
    kn = nv_year()                                                   # noqa: F821
    if kn < 0:
        return 0.0
    den = ann_due_prem_fut(kn, purpose)                              # noqa: F821
    if den <= 0.0:
        raise ValueError("the guaranteed increase has no premium term left to fall due in")
    return nv_sum_add_pp() * dyn_sum_unit_pv(kn, purpose) / den      # noqa: F821


def nv_credit_pp(k):
    """The reserve premium the guaranteed increase credits in policy year k, per policy: :func:`nv_res_prem_pp` on
    the purpose ``res`` from k_N on, zero before. Read by :func:`prem_credit_pp`."""
    kn = nv_year()                                                   # noqa: F821
    if kn < 0 or k < kn:
        return 0.0
    return nv_res_prem_pp("res")                                     # noqa: F821


def nv_res_pp(k, purpose):
    """The reserve the guaranteed increase adds per policy at the start of policy year k, on the bases of ``purpose``
    (``res`` and ``surr``; 0.0 for the premium basis): the prospective reserve of the additional sum from k_N on,
    ``nv_sum_add_pp() unit_pv(k) - nv_res_prem_pp(purpose) ann_due_prem_fut(k)``, zero at k_N. Added to
    :func:`res_net_pp`."""
    if purpose not in ("res", "surr"):
        return 0.0
    kn = nv_year()                                                   # noqa: F821
    if kn < 0 or k < kn:
        return 0.0
    return (nv_sum_add_pp() * dyn_sum_unit_pv(k, purpose)            # noqa: F821
            - nv_res_prem_pp(purpose) * ann_due_prem_fut(k, purpose))  # noqa: F821


# --- the premium adjustment (Beitragsanpassung, prem_adj_m and prem_adj_factor; product-spec.md footnote 125) ---

def prem_adj_m():
    """The policy month of a premium adjustment, counted from 1; 0 = none.

    From the model point's ``prem_adj_m`` column: the policy month from which the premium is multiplied by
    :func:`prem_adj_factor`. Policy month ``m`` is month ``t = m - 1`` on the inception clock.

    Override reason: the product's read cell of the column gives the value the core's gives and stays as
    it was, docs/core.md, "The agreed events"
    """
    return int(model_point()["prem_adj_m"])                          # noqa: F821


def prem_adj_factor():
    """The factor of the premium adjustment, from the model point's ``prem_adj_factor`` column; 1.0 on every
    shipped point. The premium from the adjustment's policy year on is multiplied by it, the sum insured is not.

    A value not above zero raises a ``ValueError``; it is read only where an adjustment is set (:func:`prem_adj_year`).
    """
    if collective_exit_year() >= 0:                                  # noqa: F821
        return collective_exit_factor()                              # noqa: F821
    v = float(model_point()["prem_adj_factor"])                      # noqa: F821
    if v <= 0.0:
        raise ValueError("invalid prem_adj_factor")
    return v


def prem_adj_year():
    """The 0-based policy year k_P at whose start the premium adjustment takes effect; -1 where none.

    Set where :func:`prem_adj_m` is above 0 and the adjustment is set and not past (:func:`event_acts`). The
    adjustment falls at the start of a policy year, so ``prem_adj_m - 1`` must be a multiple of 12 (``ValueError``
    otherwise, as for the other top-ups). The year must lie before the end of the premium term (``ValueError``
    otherwise), and the contract must be premium-paying: no *Beitragsfreistellung* election, no reinstatement, no
    paid-up state at the valuation and no premium pause (``ValueError``; these combinations are not built).

    The premium of a group contract that leaves its agreement is re-set by the same machinery at the exit year
    :func:`collective_exit_year` (product-spec.md footnote 128); the two are not built together (``ValueError``).
    """
    kx = collective_exit_year()                                      # noqa: F821
    if kx >= 0:
        if prem_adj_m() > 0 and event_acts(prem_adj_m()):            # noqa: F821
            raise ValueError("a premium adjustment and a collective exit are not built together")
        return kx
    m = prem_adj_m()                                                 # noqa: F821
    if m <= 0 or not event_acts(m):                                  # noqa: F821
        return -1
    if (m - 1) % 12 != 0:
        raise ValueError("premium adjustment needs the adjustment on an anniversary: prem_adj_m - 1 divisible by 12")
    kp = (m - 1) // 12
    if kp >= prem_term():                                            # noqa: F821
        raise ValueError("premium adjustment after the premium term: no premium left to adjust")
    if (bfz_year() > 0 or reinstate_m() > 0 or paid_up_at_valuation()   # noqa: F821
            or pause_m_left() > 0):                                  # noqa: F821
        raise ValueError("premium adjustment is not built beside a Beitragsfreistellung, a reinstatement, "
                         "a paid-up state or a premium pause")
    return kp


def prem_adj_factor_k(k):
    """The factor on the annual premium of policy year k, per policy: :func:`prem_adj_factor` from the adjustment's
    policy year on, 1 before it and where no adjustment is set. Read by :func:`prem_annual_charge_pp`, so the
    *Zahlbeitrag*, the instalments and the commission follow it (product-spec.md footnote 125)."""
    kp = prem_adj_year()                                             # noqa: F821
    if kp < 0 or k < kp:
        return 1.0
    return prem_adj_factor()                                         # noqa: F821


def prem_adj_cut_pp(purpose):
    """The reduction of the net reserve premium of ``purpose`` per policy that the adjustment makes from its year on:
    ``(1 - prem_adj_factor()) prem_net_level_pp(purpose)``, the net premium scaled with the gross one; 0 where none."""
    if prem_adj_year() < 0:                                          # noqa: F821
        return 0.0
    return (1.0 - prem_adj_factor()) * prem_net_level_pp(purpose)    # noqa: F821


def prem_adj_res_pp(k, purpose):
    """The reserve the premium adjustment adds per policy at the start of policy year k, on the bases of ``purpose``
    (``res`` and ``surr``; 0.0 for the premium basis): ``prem_adj_cut_pp(purpose) ann_due_prem_pause(k, purpose)``
    from the adjustment's year k_P on, the prospective reserve of the lower net premium less the original one. Added
    to :func:`res_net_pp`, as :func:`buyout_res_pp` is."""
    kp = prem_adj_year()                                             # noqa: F821
    if kp < 0 or k < kp or purpose not in ("res", "surr"):
        return 0.0
    return prem_adj_cut_pp(purpose) * ann_due_prem_pause(k, purpose)  # noqa: F821


def prem_adj_credit_cut_pp(k):
    """The reduction of the reserve premium credited in policy year k by the premium adjustment, per policy:
    :func:`prem_adj_cut_pp` on the purpose ``res`` from k_P on, zero before. Read by :func:`prem_credit_pp`, so that
    :func:`check_res_roll_fwd` closes with the reduced premium."""
    kp = prem_adj_year()                                             # noqa: F821
    if kp < 0 or k < kp:
        return 0.0
    return prem_adj_cut_pp("res")                                    # noqa: F821


def prem_adj_jump_pp():
    """The change of the reserve per policy at the adjustment's anniversary k_P: the prospective reserve of the new
    premium less the old one at the start of k_P, :func:`prem_adj_res_pp` at ``res``. Zero where none. It is no
    payment: it is shown as its own cash-flow position (:func:`prem_adj_cf`)."""
    kp = prem_adj_year()                                             # noqa: F821
    if kp < 0:
        return 0.0
    return prem_adj_res_pp(kp, "res")                                # noqa: F821


def prem_adj_close_pp(k):
    """The change of the reserve at the adjustment, :func:`prem_adj_jump_pp`, added to the closing reserve of policy
    year k per policy: in the year before it, ``k = k_P - 1``, and zero otherwise. The reserve of k_P stands on the
    new premium, so the closing of k_P - 1 must carry the jump for :func:`check_res_roll_fwd` to close at the junction,
    as :func:`buyout_close_pp` does for ``prem_buyout``."""
    kp = prem_adj_year()                                             # noqa: F821
    if kp < 0 or k != kp - 1:
        return 0.0
    return prem_adj_jump_pp()                                        # noqa: F821


def prem_adj_res_month_pp(t):
    """The reserve change per policy the premium adjustment makes in month t, the amount :func:`res_survival_pp`
    of the month before takes out with the opposite sign: :func:`prem_adj_jump_pp` in the adjustment's month ``prem_adj_m`` (:func:`event_falls`), zero otherwise."""
    if not event_falls(premium_change_m(), t):                       # noqa: F821
        return 0.0
    return prem_adj_jump_pp()                                        # noqa: F821


def prem_adj_cf(t):
    """The premium adjustment's own cash-flow position of month t, income positive, for the contracts in force at the
    start of the month (:func:`pols_if`): the reserve change :func:`prem_adj_res_month_pp` in the adjustment's month.
    It is not a payment and is shown apart, so that the reserve rolls forward with the statement; it enters
    :func:`net_cf` as an income column, ``prem_adj_cf`` (product-spec.md footnote 125). Zero in every other month."""
    return prem_adj_res_month_pp(t) * pols_if(t)                     # noqa: F821


def result_surplus():
    """Result table of the surplus machinery and the reserves, indexed by ``policy_year``.

    **The annual frame, and deliberately so.** ``decl_rate``, ``zins_ueberschuss_rate``,
    ``surplus_base_pp``, ``surplus_credit_pp``, ``res_pp``, ``av_sur_pp`` and
    ``term_bonus_pp`` are annual **state** and move once a year; publishing them monthly would
    repeat each value twelve times and invite a reader to think a *Deckungskapital* accrues
    through the year.  ``surr_value_pp`` is the *Rückkaufswert* payable at that policy year's
    **anniversary**, ``surr_value_pp(12k + 11)``; what a mid-year surrender is paid is in
    :func:`result_cf` through :func:`res_guar_close_pp`, and is smaller.

    They are state, not cash flow, which is why they are published here rather than in
    :func:`result_cf`: a cash flow statement whose columns do not all sum to its bottom line
    is a statement a reader has to know which columns to skip.

    Read the first rows of this frame beside the first rows of :func:`result_cf_annual` and
    the product is visible in two numbers.  ``res_pp`` opens at ``-zillmer_amount()`` - the whole
    of the *Zillmerung*, unrecovered - while ``surplus_credit_pp`` is struck on the year's
    *closing* reserve and is therefore small but positive from the first year.  The gap
    between the two columns in the early durations is the entire economics of a German
    endowment's first years.
    """
    ks = list(range(k_start(), proj_len_y()))
    return pd.DataFrame(                                             # noqa: F821
        {
            "decl_rate": [decl_rate(k) for k in ks],
            "zins_ueberschuss_rate": [zins_ueberschuss_rate(k) for k in ks],
            "surplus_base_pp": [surplus_base_pp(k) for k in ks],
            "surplus_credit_pp": [surplus_credit_pp(k) for k in ks],
            "res_pp": [res_pp(k, "res") for k in ks],
            "av_sur_pp": [av_sur_pp(k) for k in ks],
            "term_bonus_pp": [term_bonus_pp(k) for k in ks],
            "surr_value_pp": [surr_value_pp(12 * k + 11) for k in ks],
        },
        index=pd.Index([k + 1 for k in ks], name="policy_year"),     # noqa: F821
    )


def income_other(t):
    """Income in month t beside the premium: the interest of the policy loan, :func:`loan_cf`.

    The core's :func:`net_cf` adds it once, so :func:`net_cf` is the premium plus the loan interest less the
    claims, the expenses and the commission (decision of 2026-11-26). Zero on the neutral points.

    Override reason: the policy loan's interest is income of the insurer,
    products/kapitallebensversicherung/technical-notes.md, "The policy loan"
    """
    return loan_cf(t)                                                # noqa: F821


def net_cf_income_columns():
    """The income columns :func:`check_net_cf_resid` adds from the frame: ``premiums``, ``loan_cf``, ``fees_cf`` and
    ``reins_recovery`` (footnote 108, the reinsurer's payment on a death).

    The core's default is ``premiums`` alone; the policy loan's interest enters :func:`net_cf` through
    :func:`income_other`, so the frame's own ``loan_cf`` column is added beside the premium (decision of
    2026-11-26, the term of :func:`check_net_cf` that reconciles the statement). The fees of the events
    (:func:`fees_cf`, footnote 106) are the third income column, added the same way.

    Override reason: the policy loan's interest and the fees of the events are income columns of the statement,
    products/kapitallebensversicherung/technical-notes.md, "Published identities"
    """
    return ("premiums", "loan_cf", "fees_cf", "reins_recovery", "prem_adj_cf")


def result_cf_added_columns():
    """The result columns of the schema build behind the core's statement.

    ``res_tariff``, ``zzr``, ``claims_partial``, ``claims_rider``, ``loan_cf`` and ``fees_cf``, each the core's cell
    of its name, or the product's where it has none. ``loan_cf`` is the policy loan's interest (:func:`loan_cf`) and
    ``fees_cf`` the fees of the events (:func:`fees_cf`, footnote 106); both enter :func:`net_cf` as income
    columns (:func:`net_cf_income_columns`). ``claims_partial`` is the partial payout of :func:`claims_partial`, the
    *Barauszahlung* under ``bar``, the *Direktgutschrift* at the anniversary (footnote 112) and the part payments of the plan,
    zero otherwise; it enters :func:`net_cf` as an
    outgo (:func:`net_cf_outgo_columns`). ``reins_recovery`` is the reinsurer's payment on a death (:func:`reins_recovery`)
    and enters :func:`net_cf` as an income column, ``reins_prem`` the reinsurance premium (:func:`reins_prem`) and enters
    as an outgo (footnote 108). The other
    two are zero in every month, as no formula computes them yet, and do not enter ``net_cf`` or a check.

    Override reason: the tariff publishes five result columns of the schema behind the core's
    statement, products/kapitallebensversicherung/technical-notes.md:884-892
    """
    return (
        ("res_tariff", res_tariff),                                  # noqa: F821
        ("zzr", zzr),                                                # noqa: F821
        ("claims_partial", claims_partial),                          # noqa: F821
        ("claims_rider", claims_rider),                              # noqa: F821
        ("loan_cf", loan_cf),                                        # noqa: F821
        ("fees_cf", fees_cf),                                        # noqa: F821
        ("reins_recovery", reins_recovery),                          # noqa: F821
        ("reins_prem", reins_prem),                                  # noqa: F821
        ("prem_adj_cf", prem_adj_cf),                                # noqa: F821
    )


def net_cf(t):
    """The net liability cash flow of month t, **income positive**: the core's :func:`net_cf`, less
    the partial payout :func:`claims_partial` of the month (the *Barauszahlung*, the part payments of the plan).

    The core's order, ``premiums(t) + income_other(t) + fees_cf(t)``, the fees of the events (footnote 106)
    beside the loan interest, plus the reinsurer's payment :func:`reins_recovery` (footnote 108), less each of ``claims(t, kind)``, then
    :func:`claims_partial` (zero except under ``bar`` and a part-payment plan), then ``annuity_outgo(t)``, ``expenses(t)``,
    ``commissions(t)`` and the reinsurance premium :func:`reins_prem`; the zero terms add nothing, so the shipped points keep their bits.
    The partial payout :func:`claims_partial` carries the *Direktgutschrift* of the anniversary too (footnote 112), in every use.

    Override reason: the *Barauszahlung* of the declared surplus is an outgo of the statement
    beside the claims, products/kapitallebensversicherung/product-spec.md, footnote 65
    """
    out = premiums(t) + income_other(t) + fees_cf(t) + reins_recovery(t) + prem_adj_cf(t)  # noqa: F821
    for kind in claim_kinds():                                       # noqa: F821
        out = out - claims(t, kind)                                  # noqa: F821
    out = out - claims_partial(t)                                    # noqa: F821
    out = out - claims_rider(t)                                      # noqa: F821
    return out - annuity_outgo(t) - expenses(t) - commissions(t) - reins_prem(t)  # noqa: F821


def net_cf_outgo_columns():
    """The outgo columns :func:`check_net_cf_resid` subtracts: one ``claims_<kind>`` column per kind
    of ``claim_kinds()``, then ``claims_partial`` (the *Barauszahlung*), then ``claims_rider`` (the disability rider's
    annuity, footnote 91), then ``expenses`` and ``commissions``, each subtracted once, in the order of :func:`net_cf`.

    Override reason: the *Barauszahlung* is an outgo column of the statement, so the rebuilt cash
    flow of :func:`check_net_cf_resid` must subtract it as :func:`net_cf` does,
    products/kapitallebensversicherung/product-spec.md, footnote 65; the rider's benefit is an outgo of the statement too,
    footnote 91; the reinsurance premium is the last outgo (footnote 108)
    """
    return tuple("claims_" + kind.lower()                            # noqa: F821
                 for kind in claim_kinds()) + (                      # noqa: F821
                     "claims_partial", "claims_rider", "expenses", "commissions", "reins_prem")


# --- the exit from the group agreement (Ausscheiden aus dem Kollektiv, collective_exit_m; product-spec.md footnote 128) ---

def collective_exit_m():
    """The policy month in which a group contract leaves its agreement, counted from 1; 0 = never.

    From the model point's ``collective_exit_m`` column. It acts only on a group tariff (:func:`is_kollektiv`) and
    only where the month lies in the future (:func:`event_acts`); on an individual tariff it changes nothing and
    raises nothing, whatever its value.
    """
    return int(model_point()["collective_exit_m"])                   # noqa: F821


def maint_cost_share(t):
    """The share of the *Stückkosten* maintenance expense of month t: :func:`tier_cost_share`, and 1.0 from the
    month the group contract leaves its agreement on (:func:`event_in_effect`), the individual tariff's cost.

    The acquisition cost is not read here: it is paid at issue, before any exit, which is at a policy year of 1 or
    later (:func:`collective_exit_year`). The renewal commission and the claim expense are not scaled.
    """
    m = collective_exit_m()                                          # noqa: F821
    if m > 0 and is_kollektiv() and event_in_effect(m, t):           # noqa: F821
        return 1.0
    return tier_cost_share()                                         # noqa: F821


def collective_exit_year():
    """The 0-based policy year k_E at whose start a group contract leaves its agreement; -1 where none.

    Set where the point is a group tariff (:func:`is_kollektiv`), :func:`collective_exit_m` is above 0 and the exit is
    not past (:func:`event_acts`). The exit falls at the start of a policy year, so ``collective_exit_m - 1`` must be a
    multiple of 12 (``ValueError`` otherwise: a mid-year exit is not built, the premium changing only at an anniversary,
    as for the premium adjustment). The exit must come after issue (``ValueError`` at issue), before the end of the
    premium term (``ValueError`` otherwise), and the contract must be premium-paying as issued, with no
    *Beitragsfreistellung* election, reinstatement, paid-up state at the valuation or premium pause, and not a makler
    contract, whose surcharge is not re-struck (each ``ValueError``).
    """
    m = collective_exit_m()                                          # noqa: F821
    if m <= 0 or not is_kollektiv() or not event_acts(m):            # noqa: F821
        return -1
    if (m - 1) % 12 != 0:
        raise ValueError("collective exit needs the exit on an anniversary: collective_exit_m - 1 divisible by 12")
    ke = (m - 1) // 12
    if ke < 1:
        raise ValueError("collective exit at issue is not built: the group rate is struck at issue")
    if ke >= prem_term():                                            # noqa: F821
        raise ValueError("collective exit after the premium term: no premium left to re-set")
    if (bfz_year() > 0 or reinstate_m() > 0 or paid_up_at_valuation()   # noqa: F821
            or pause_m_left() > 0):                                  # noqa: F821
        raise ValueError("collective exit is not built beside a Beitragsfreistellung, a reinstatement, "
                         "a paid-up state or a premium pause")
    if is_makler():                                                  # noqa: F821
        raise ValueError("collective exit of a makler contract is not built: its surcharge is not re-struck")
    return ke


def ann_due_term_fut(k, purpose):
    """The first-order annuity-due over the **remaining cover term** from policy year k, on the bases of ``purpose``:
    ``sum over j = 0 .. policy_term - k - 1 of v^j p(k + j)``, the counterpart of :func:`ann_due_prem_fut` over the
    term of the sum insured rather than the premium term. Zero at the end of the term."""
    rem = policy_term() - k                                          # noqa: F821
    if rem <= 0:
        return 0.0
    s = 0.0
    p = 1.0
    for j in range(rem):
        s += disc_factor_fwd(k, j, purpose) * p                      # noqa: F821
        p *= (1.0 - tariff_q_year(k + j, purpose))                   # noqa: F821
    return s


def collective_exit_run_rate():
    """delta of the individual tariff after the exit: the running acquisition cost of a direkt contract,
    ``acq_run_prem_direkt`` at full rate (:func:`acq_run_prem_rate` with :func:`tier_cost_share` equal to 1), a
    share of each remaining premium; 0 otherwise. A makler contract is refused by :func:`collective_exit_year`."""
    if is_net_tariff() or is_single():                               # noqa: F821
        return 0.0
    if is_direkt():                                                  # noqa: F821
        return param("acq_run_prem_direkt")                          # noqa: F821
    return 0.0


def collective_exit_deckung_pp(k):
    """The *Deckungskapital* per policy at the start of policy year k before the exit, on the contract's own bases:
    the gezillmerte prospective reserve ``pv_benefit_fut(k, res) - prem_zill_pp() ann_due_prem_fut(k, res)``, which
    is ``- zillmer_amount`` at issue and carries the unamortised acquisition cost in the early years.

    It is built here from the closed form and not read from :func:`res_pp`, which carries the premium adjustment
    this rule is itself struck to set, so reading it would be circular."""
    return (pv_benefit_fut(k, "res")                                 # noqa: F821
            - prem_zill_pp() * ann_due_prem_fut(k, "res"))           # noqa: F821


def collective_exit_prem_pp():
    """B': the annual *Bruttobeitrag* per policy from the exit on, struck by the equivalence principle over the
    remaining terms, the *Deckungskapital* of the exit as the fund, and the individual tariff's costs that still fall
    after the exit::

        B' (1 - beta - delta) a_rem = pv_fut + (gamma + sigma / SE) SE a_term_rem - DK

    with ``a_rem`` the premium annuity over the remaining premium term (:func:`ann_due_prem_fut`), ``a_term_rem`` the
    annuity over the remaining cover term (:func:`ann_due_term_fut`), ``pv_fut`` the remaining benefits
    (:func:`pv_benefit_fut`), ``DK`` :func:`collective_exit_deckung_pp`, ``beta`` and ``gamma`` the premium-basis
    loadings (:func:`load_admin_prem_eff`, :func:`load_admin_sum_eff`), ``delta`` the direkt running cost
    (:func:`collective_exit_run_rate`), and ``sigma`` the *Stückkosten* of the individual tariff, ``expense_admin_pp_ann``
    at full rate, a flat sum per policy and year over the cover term. The acquisition loading ``alpha`` is not struck
    again: the acquisition cost was paid at issue and is carried in the gezillmerte fund. The sum insured is not changed.
    Raises ``ValueError`` where the premium struck is not positive.
    """
    k = collective_exit_year()                                       # noqa: F821
    a_rem = ann_due_prem_fut(k, "prem")                              # noqa: F821
    a_term = ann_due_term_fut(k, "prem")
    num = (pv_benefit_fut(k, "prem")                                 # noqa: F821
           - collective_exit_deckung_pp(k)
           + (load_admin_sum_eff("prem") * sum_assured()             # noqa: F821
              + param("expense_admin_pp_ann")) * a_term)             # noqa: F821
    den = (1.0 - load_admin_prem_eff("prem") - collective_exit_run_rate()) * a_rem  # noqa: F821
    if den <= 0.0:
        raise ValueError("collective exit: the premium denominator is not positive")
    b = num / den
    if b <= 0.0:
        raise ValueError("collective exit: the premium from the exit is not positive")
    return b


def collective_exit_factor():
    """The factor of the premium from the exit, B' over the premium of issue, :func:`prem_gross_level_pp`.

    Read as :func:`prem_adj_factor` where the exit acts (:func:`collective_exit_year`): the premium from its year on is
    multiplied by it, the sum insured is not, and the reserve follows the premium as the premium adjustment's reserve
    does (product-spec.md footnote 128).
    """
    b_old = prem_gross_level_pp()                                    # noqa: F821
    if b_old <= 0.0:
        raise ValueError("collective exit needs a positive premium of issue")
    return collective_exit_prem_pp() / b_old


def premium_change_m():
    """The policy month of the premium change the reserve and the cash position read: the collective exit where it acts
    (:func:`collective_exit_year`), else :func:`prem_adj_m`. Both fall on an anniversary, so the month is a multiple of 12
    plus 1."""
    if collective_exit_year() >= 0:                                  # noqa: F821
        return collective_exit_m()                                   # noqa: F821
    return prem_adj_m()                                              # noqa: F821


# ---------------------------------------------------------------------------
# References

data = ("Interface", ("..", "Data"), "auto")

tables = ("Interface", ("..", "CoreTables"), "auto")

point_id = 1

pd = ("Module", "pandas")
