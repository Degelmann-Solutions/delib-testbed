# Product Specification

**Status:** Draft, 2026-08-29; citations re-verified against the primary documents 2026-08-30.

**Scope note.** This is a *standardized composite specification* assembled for reference liability
cash-flow modeling of the German **kapitalbildende Lebensversicherung** — the classic endowment, the
*gemischte Versicherung auf den Todes- und Erlebensfall*, which pays a guaranteed
*Erlebensfallleistung* at the *Ablauf* (maturity) if the *versicherte Person* is then alive and a
*Todesfallleistung* if she dies before it, both increased by the *Überschussbeteiligung*. **It
describes no single insurer's contract.** Source tags — [S#] (primary product documents: AVB,
*Basisinformationsblatt*, *Standmitteilung*, insurer product pages) and [R#] (product-specific
regulatory and actuarial references), both numbered per `_research/kapitallebensversicherung.md` and
resolved in `sources.md`, numbering frozen; and [REG-R#] (the cross-product library
`references/regulatory-and-actuarial-references.md`, whose R1–R56 numbering is separate and also
frozen) — name the instrument a claim should be checked against. **[std]** marks a standardization
introduced for the reference implementation, each with a numbered footnote giving the rationale and,
where one was established, the observed range; [unverified] marks a claim no search corroborated.

**Read this before relying on a citation.** delib was **drafted** under an organisation network
policy that blocked all direct HTTP egress from the build environment — `gesetze-im-internet.de`,
`bafin.de`, `gdv.de`, `aktuar.de`, `dejure.org` and `de.wikipedia.org` were tried and refused — so no
document was retrieved and the first draft rested on `WebSearch` result summaries, a budget exhausted
after twenty-four searches on this product, and on the authoring model's own knowledge of German
insurance law and practice, disciplined by the [std] and [unverified] tags. **That policy has since
been lifted and the citations re-verified against the primary documents.** For this product,
**forty-five of the forty-seven entries in `sources.md` now rest on a document that was opened and
read — 96 %**: the statutory core as canonical XML from `gesetze-im-internet.de` with each
instrument's amendment status (`Stand`) recorded, and the carrier material as PDF, six
*Bedingungswerke* among it. **Two entries were not retrieved at all** — [S8], HTTP 404 at the cited
die Bayerische URL, and [R24], a rechtsportal.de report of the older BGH line answering HTTP 429 —
and several more were retrieved only in part; every entry says which it is. **Where an entry says
`Retrieved: yes`, treat the claim it carries as sound; where it does not, the citation is still a
pointer, not a certificate** — it names the instrument a claim should be checked against and does not
assert that anyone checked it. Re-verification also changed this document: it corrected the surplus
base read from Debeka [S3], the Debeka edition dates, the *Standmitteilung* field list [S2] and the
lapse figures [R20], and each correction is marked where it stands. What it did not change is the
thinness of the insurer-by-insurer parameter sweep — of twenty-six named carriers, seven produced a
document and **three** produced quantified terms. Where a level could not be established it is a
**[std]** parameter with a stated rationale rather than a citation, because a `[std]` number is
honest and a wrong `[S#]` number is not.

**Composite base.** The seven carriers that produced a document are set out in *Variations across
insurers* below: Debeka [S3] [S4] [S5] [S6], Gothaer [S7], die Bayerische [S8] [S9], VPV [S18],
Allianz [S11], ERGO [S12] and ÖSA [S10]. **Only two of those documents are endowment wordings** —
Gothaer's, of 2011, and VPV's, of 2019; the three Debeka *Bedingungswerke* and both die Bayerische
editions are annuity wordings, used only where the rule transfers, which is said wherever a fact is
taken from them. The GDV *Musterbedingungen* [S1] and *Muster-Standmitteilung* [S2] are the market
template, and the GDV states its model conditions are *unverbindlich* and their use purely optional,
so an S1-tagged fact is weaker evidence about a carrier than the same fact from that carrier's own
AVB. Consumer material [S13] [S15] [S16] is context. *Betriebliche Altersversorgung*,
*Gruppenversicherung*, *Sterbegeldversicherung* and *private Krankenversicherung* are outside the
delib library entirely.

---

## Product overview and market role

A German *Kapitallebensversicherung* is **life assurance in Sparte 19 (Leben)** of Anlage 1 to the
VAG [REG-R5], written as an individual contract on a single life against an individual
*Versicherungsschein* — every carrier document located is such a contract, with no subscribing
association anywhere in the chain [S3] [S4] [S5] [S7] [S8], a structural difference from the French
corpus where five of eight carriers used a *contrat de groupe à adhésion facultative*. The
supervisor's own one-sentence definition is that the product "combines a *Risikolebensversicherung*,
which pays on death, with a savings process whose proceeds are paid with interest at the end of the
contract" [R18-family]; Allianz gives the same structure from the manufacturer's side, as "a
guaranteed interest rate, a savings component and death cover in one product" [S11]. Four features
make the German chassis what it is, and each changes the shape of the projected cash flows.

1. **Participation is the default and it is all-or-nothing.** § 153 Abs. 1 VVG entitles the
   policyholder to a share in the surplus **and** in the *Bewertungsreserven* unless participation is
   excluded by express agreement, and such an exclusion can only be made for the whole of it [R1]
   [REG-R24]. There is no partially participating German endowment, and every carrier document located
   is participating [S3] [S7] [S9] [S11].
2. **The surplus is declared as a percentage of the contract's own reserve.** Four retrieved
   wordings agree on the base. Gothaer: "Es werden Jahresanteile zugewiesen. Diese bestehen aus einem
   Risikoanteil in Promille der Versicherungssumme und in Prozent des Risikobeitrags sowie einem
   Ertragsanteil in Prozent des maßgeblichen Deckungskapitals" [S7]. VPV, more precisely still: "Das
   um ein Jahr mit dem Rechnungszins abgezinste Deckungskapital wird mit dem deklarierten
   Zinsüberschussanteilsatz multipliziert" [S18]. Die Bayerische books its *Zinsüberschussanteile* at
   each *Bilanztermin*, being 31 December, **into** the *Deckungskapital* [S9], and Debeka declares in
   percent of the reserve for its annuity chassis too [S3] — so the reserve is both the base of the
   declaration and its destination. This is the single most useful mechanical fact in the corpus.
3. **The reserve is normally *gezillmert*, so it is negative in the early years.** *Zillmerung*
   reduces the *Deckungskapital* by the present value of the acquisition costs not yet recovered, and
   § 4 DeckRV caps the *Zillmersatz* at **25 ‰ — 2,5 % — of the *Beitragssumme***, cut from 40 ‰ by
   the LVRG with effect from 1 January 2015 [R7] [R28] [S15] [REG-R16] [REG-R20]. That negative early
   reserve is why § 169 Abs. 3 VVG needs a *Mindestrückkaufswert* [R2].
4. **The guarantee travels with the contract, not with the calendar.** The *Rechnungszins* is fixed
   at conclusion and stays with the contract for its whole term [REG-R14], so a German endowment
   book is a stack of cohorts running from **4,00 %** (July 1994 to June 2000) down to **0,25 %**
   (2022 to 2024) and back up to **1,00 %** from 1 January 2025 — the first increase in about thirty
   years [REG-R15] [R7] [R15]. The *Sicherungsbedarf* machinery of § 139 VAG exists because of the
   top of that range [R8] [REG-R9], and the *Zinszusatzreserve* for the same reason [REG-R17].

**Market role: a large in-force book with a thin new-business layer.** Allianz says of its own
historic flagship that it "is rarely newly concluded today, because modern annuity insurance typically
offers better flexibility and earnings opportunities" [S11]; the trade characterisation for 2026 is
*"Klassik wird zur Nische"* [R26]; and Assekurata reports business shifting to capital-market-linked
products with fewer guarantees even as surplus participation edges
up [R25]. **No quantification of the shift was established**: GDV publishes new-business
*Beitragssumme* and Annual Premium Equivalent series [R21], but no endowment-specific figure and no
time series showing the effect of the 1 January 2005 *Alterseinkünftegesetz* boundary, so the
market-role argument here is qualitative and is labelled as such. For scale, 2024 German life premium
income on the GDV basis was **+2,8 % to 94,6 Mrd €**, *laufende Beiträge* **66,3 Mrd €** roughly flat,
*Einmalbeitragsgeschäft* about **+10 % to 28 Mrd €** and the contract count **−1,4 % to 80,3 Mio**;
the GDV taxonomy's *Kapitalversicherungen* line is this product, and the BaFin basis gives
life-segment *verdiente Bruttobeiträge* of **90,4 Mrd €** for the same year on a different population,
so the two must never appear in the same table [REG-R53]. Lapse: the GDV publishes one headline
figure, and the retrieved 2024 annual reports it for the **2023** year — "Die Stornoquote (Anzahl)
stieg im Jahr 2023 leicht auf **2,56 %** (Vorjahr: 2,51 %)" [R20]. It is a **count** measure over all
life business, not endowment-specific and not split by duration, so it is a market-level indicator
and not a surrender decrement. The figures previously recorded here — 2,72 % for 2024 and a second
count measure of 1,2 % — are **not in the retrieved publication** and are withdrawn. The supervisory
observation that matters more for this product is BaFin's: some products show "sehr hohen
Stornoquoten ... speziell in den ersten Jahren nach Vertragsabschluss, in denen ein großer Teil der
Kosten anfällt", which BaFin treats as evidence of an inadequate *Kundennutzen* [R18].

Retrieval also supplies the endowment-specific market figures this section previously lacked. At
31 December 2023 the *Kapitalversicherungen (klassisch)* line held **15,7 %** of the in-force book by
annual premium, down from 17,0 %; new regular-premium business in 2023 was **158 Mio €**, a 3,9 %
share; and the count of newly issued classic endowments fell from **1.954,9 thousand (26,8 % of all
new business) in 2000** to 1.354,2 (18,5 %) in 2005, 742,1 (12,1 %) in 2010, 527,2 (10,3 %) in 2015,
392,3 (8,4 %) in 2020 and **325,3 (7,4 %) in 2023** [R20]. That series is the quantitative form of
the qualitative market-role argument: a large in-force book with a thin and still-thinning
new-business layer.

**The charge level is a supervised parameter, not a free one.** BaFin's *Merkblatt 01/2023 (VA)*
requires an appropriate *Kundennutzen* and undertakes to examine closely any undertaking whose
*Effektivkosten* or *Aufwendungen für Versicherungsvermittler* are notably high against industry
norms [R17] [REG-R35], and "Kosten von kapitalbildenden Lebensversicherungen" is a named focus risk
in BaFin's 2026 risk agenda three years later [R18]. **No numerical threshold was established** — not
for *Effektivkosten*, not for commission, not for the required real return — so no figure is
attributed to the *Merkblatt* anywhere in delib, and **every charge level here is [std]**.

---

## Representative specification

The representative design is a single-life, individual, participating endowment with **equal death
and survival sums**, a **level annual *Beitrag* over the full term**, priced and reserved at the
**1,00 % *Höchstrechnungszins*** on a **DAV 2008 T-shaped, medically underwritten** basis,
**gezillmert to the 25 ‰ ceiling**, surplus declared **annually as a percentage of the
*Deckungskapital* at the balance date** and applied by ***verzinsliche Ansammlung***, a **surrender
value equal to the *gezillmert* prospective reserve floored by the five-year-spread
*Mindestrückkaufswert*** less a **pre-declared *Stornoabzug***, a **contractually tabulated
*beitragsfreie Versicherungssumme*** subject to a *Mindestversicherungsleistung* test, and a
**three-year *Selbsttötung* window paying the *Rückkaufswert***. Every choice the corpus does not
source carries a **[std]** tag with the observed range beside it.

### Product identity and issue rules

| Parameter | Representative value | Basis |
|---|---|---|
| Design type | *Gemischte Versicherung auf den Todes- und Erlebensfall*; Sparte 19 (Leben); *überschussberechtigt*; *Neubestand*; under `tariff_id` = `erleben_brg` a death refunds the premiums paid instead of the sum (footnote 81); in every tariff a death refunds the premiums paid where they exceed the benefit (`premium_refund` = 1, footnote 82); under `tariff_id` = `vl` the *Rückkaufswert* and the *beitragsfreie Versicherungssumme* are at least half the premiums paid, from the start, with no *Zusatzbausteine* (footnote 83); under `tariff_id` = `kapitalisierung` the premium and the reserves stand on no mortality and a death pays the *Guthaben* (footnote 84) | [S3] [S7] [S11]; [REG-R5]; [R1]; [REG-R11]; the refunds, the vl floor and the kapitalisierung rule **[std]** (footnotes 81, 82, 83 and 84) |
| Legal wrapper | Individual contract on a single life against an individual *Versicherungsschein*; document pair *Bedingungen* + *Verbraucherinformationen*, with an IPID and a PRIIP-*Basisinformationsblatt* alongside | [S3] [S4] [S5] [S7] [S8]; [S18]; [S6] [S10] [R19] |
| Benefit form (model-point parameter) | `death_ratio` = *Todesfallleistung* ÷ *Erlebensfallleistung*; 1.00 for the endowment proper, lower for a savings-dominant design | 1.00 [S3] [S7] [S11]; ratio as a parameter **[std]** (1) |
| Premium form (model-point parameter) | (i) `prem_term_m = policy_term_m` — level *Beitrag* over the whole term; (ii) `prem_term_m < policy_term_m` — *abgekürzte Beitragszahlungsdauer*; (iii) `prem_term_m = 12` — *Einmalbeitrag* | form (i)–(ii) [S3] [R28-family]; the single-premium point **[std]** (2) |
| Lives basis, entry age | Single life on the representative design — no joint-life basis appears in any located German endowment wording; the joint-life tariff `verbunden` (benefit on the first death of two lives, footnote 77, or on the second death, `joint_form` = `last`, footnote 78) is a **[std]** variant and not the representative design; entry age 25 to 60, an envelope chosen so a 25-year contract issued at the top still matures before age 90 and one at the bottom after the age-62 tax threshold | [S3] [S4] [S5] [S7] [S8]; entry age **not established** for any carrier, envelope **[std]** |
| *Versicherungsdauer* | 12 to 40 years; the composite runs 25 years | tax minimum 12 [R10] [REG-R45]; 20–40 as sold and a 25–35 maximum, both from one fused consumer summary [S11] [S12] [S13] [S15] group; term choice **[std]** (3); under `tariff_id` = `sterbegeld` the term is fixed by age, to the attained age of 100, and the premium is paid to the age of 85 (footnote 79) |
| *Versicherungssumme* | 50,000 EUR | **not established**; observed minima 2,500 / 5,000 EUR from the same fused summary and probably belonging to a different product; level **[std]** (4) |
| *Rechnungszins* | 1.00% for new business written from 1 January 2025; the model point carries its own rate, which may not exceed the *Höchstrechnungszins* of its tariff generation | [R7] [R15] [REG-R14] [REG-R15] |
| *Zinstreppe* (stepped *Rechnungszins*) | A single premium over up to 8 years may carry a stepped rate: `treppe_a` 0,5 pp lower in the first 3 policy years, `treppe_b` 0,5 pp lower over the whole term; every other contract keeps its rate in every year | **[std]** (23) |
| *Steigender Beitrag* (`premium_pattern_id` `steigend_a`) | The premium is half the level premium in the first 5 policy years, then a constant higher premium over the rest of the premium term, the two phases together carrying the present value of the level premium; `level` for every other contract | **[std]** (86) |
| *Fallender Beitrag* (`premium_pattern_id` `fallend_a`) | A constant higher premium over the first part of the premium term, then half the level premium in the last 5 policy years of the premium term, the two phases together carrying the present value of the level premium; not carried by any shipped model point | **[std]** (87) |
| *Zillmerung* | On, at the 25 ‰ ceiling; the ceiling is a maximum, not a mandate, so a lower or nil *Zillmersatz* is open to a carrier | [R7] [S15] [REG-R16]; **no carrier pair evidences it** — the two [S9] editions are the same tariff two years apart and both are zillmered, so `zillmer_on` = 0 is **[std]** |
| *Überschussverwendung* | *Verzinsliche Ansammlung*; *Bonussystem*, *Beitragsverrechnung* and *Barauszahlung* (`surplus_use` = `bar`, footnote 65), *Todesfallbonus* (`surplus_use` = `todesfallbonus`, footnote 66) and *Dauerabkürzung* (`surplus_use` = `dauerabkuerzung`, footnote 67) and *Anlage in Fondsanteilen* (`surplus_use` = `fonds`, footnote 68) and *Erlebensfallbonus* (`surplus_use` = `erlebensbonus`, footnote 69) carried as variants | system choice **[std]** (5); the four named systems [R28] [S15] |
| Age basis, sex, *Wartezeit* | Age last birthday at issue, stepping at the policy anniversary **[std]** (6); sex carried for decrements, and for the tariff rate of the generations before 2013 (1942 to 2012, the own sex's table rate, `mort_tariff_unisex` = 0, decision of 2026-11-26), since **sex may not enter the premium of the generations from 2013 on** — unisex since 21 December 2012; no *Wartezeit* **[std]** (7); under `tariff_id` = `sterbegeld` a *Wartezeit* of three policy years applies, on the death benefit only (footnote 80) | age basis and *Wartezeit* **[std]**; unisex [REG-R34] |
| Anchor model cell | Male 37, *Versicherungsdauer* 25 years, *Beitragszahlungsdauer* 25 years, *Versicherungssumme* 50,000 EUR, `death_ratio` 1.00, annual mode, *Rechnungszins* 1.00%, *gezillmert*, *verzinsliche Ansammlung*, new business | **[std]** (8) |
| *Mitversicherung* (`coinsurance_share`) | The share of the contract this carrier holds in a coinsurance, above 0 to 1; every cash flow and every balance of the contract enters at that share, the per-policy amounts unchanged; `1.0` for every contract not coinsured | **[std]** (88) |

Footnotes to **[std]** rows:

1. Tax law forces a floor on the death sum but not equality. § 20 Abs. 1 Nr. 6 Satz 6 EStG, read in
   the statute for this pass, disapplies the half-income rule where **both** of two limbs hold: (a)
   in a contract "mit vereinbarter laufender Beitragszahlung in mindestens gleichbleibender Höhe" the
   benefit on the insured event is **less than 50 % of the sum of the premiums payable over the whole
   term** — the *Mindesttodesfallschutz*, or "50 %-Regel"; and (b) that benefit fails, **at the latest
   five years after conclusion**, to exceed the *Deckungskapital* or *Zeitwert* by at least **10 %** of
   the *Deckungskapital*, the *Zeitwert* or the premiums paid [R12] [REG-R45]. § 52 Abs. 28 Satz 8
   applies the provision to contracts concluded after **31 March 2009** or whose first premium was
   paid after that date. Equal sums satisfy limb (a) comfortably at any realistic charge level; a
   savings-dominant design does not. The ratio is therefore a parameter with the floor as a design
   constraint on every model point, one point being written at `death_ratio = 0.60` to exercise it.
   **The tag on the second limb is discharged**: its base is any of the three named, its time
   profile is "spätestens fünf Jahre nach Vertragsabschluss", and the trailing words that would not
   parse are its own second sentence — "Dieser Prozentsatz darf bis zum Ende der Vertragslaufzeit in
   jährlich gleichen Schritten auf Null sinken." The model still checks limb (a) only, at model-point
   build time. From generation 2012 on the death benefit is floored at the smaller of the two limbs' amounts,
   which applies limb (b) to the claim as well (footnote 100); the tax-law time profile of limb (b) is not followed.
2. **No source states the range of abbreviated-payment options offered**, so the
   *Beitragszahlungsdauer* is a free model-point parameter. The single-premium point is included
   because *Einmalbeitragsgeschäft* is now roughly 30 % of German life premium income and growing an
   order of magnitude faster than regular premium [REG-R53]; this corpus says nothing about
   single-premium endowment specifically.
3. The corpus contradicts itself: a "minimum term" of 12 years and one of 3 to 5 years both appear in
   the same fused summary, together with the 2,500 / 5,000 EUR minimum sums [S11] [S12] [S13] [S15]
   group, and the second set most likely belongs to a *Sterbegeldversicherung* or a short savings
   contract the same search matched. The honest reading is that the corpus supports **a long-term
   contract of the order of two to three decades and nothing finer**; twelve years is a hard floor
   because it is the condition of the half-income tax rule [R10] [REG-R45].
4. See footnote 3 on the provenance of the observed minima. **No maximum *Versicherungssumme* and no
   premium level of any kind was established.** 50,000 EUR is a round mid-market figure chosen so the
   *Beitragssumme* over 25 years is of the order of the sum insured, which makes both the
   *Mindesttodesfallschutz* test [R12] and the *Zillmerung* visibly material.
5. Four systems are named, and the corpus says that as a rule "either the *verzinsliche Ansammlung* or
   the *Bonussystem*" applies, **without saying which is more common** [R28]; the fourth,
   ***Anlage in Fondsanteilen***, is named by no source and stays [unverified]. Retrieval names all
   four in a carrier's own wording — Gothaer offers *Verzinsliche Ansammlung*, *Barauszahlung*,
   *Gewinnsystem BE* and *Gewinnsystem BS* [S7] — and VPV accumulates with interest as its stated form
   [S18], which is why *verzinsliche Ansammlung* is the base case. **Any statement that one system is
   "the market default" would still be [unverified]**: two wordings are not a market.
6. **No German endowment wording located states an age basis.** Age last birthday is the ordinary
   German convention, adopted without a citation; the alternative worth naming is
   *versicherungstechnisches Alter*. The choice moves the first-year risk premium by up to one year
   of mortality and nothing else; the attained age steps at the anniversary whatever the projection
   step, so a monthly grid does not refine it. For the generations before 1994 the age at issue is the
   difference of the calendar years instead (footnote 98).
7. **Nothing in the corpus establishes a waiting period for an underwritten German endowment**; German
   *Wartezeit* constructions belong to *Sterbegeldversicherung* and simplified-issue covers. The only
   period that operates like one is the **three-year *Selbsttötung* window** of § 161 VVG [R4]
   [REG-R26], a benefit substitution rather than an exclusion.
8. Issue age 37 with a 25-year term makes the *Ablauf* fall at attained age **62** — the age the
   half-income tax rule requires for contracts concluded after 31 December 2011 [R10] [REG-R45] — and
   comfortably exceeds the twelve-year minimum, so the anchor is a contract a German buyer would
   actually have been sold; and twenty-five rows is a projection a reader can check by hand.


### Premiums

| Parameter | Representative value | Basis |
|---|---|---|
| *Bruttobeitrag* | Level over the *Beitragszahlungsdauer*, computed by the model's own equivalence principle on the first-order basis; for a woman of generation 1967 reduced by a flat 1,5 % (decision of 2026-11-26), the reduction being a price concession on top of the equivalence and not a change of the loadings. Where a contract states a premium of its own, that premium is the *Bruttobeitrag* in place of the equivalence (footnote 53). The derived premium is rounded to ten cents for the generations before 2000 and to the cent from 2000 on (footnote 101). **No German premium rate table, gross premium scale or tariff grid was located for any carrier** | mechanics [S3] [R28-family]; every premium level **[std]** (9) |
| Premium decomposition | *Sparanteil* + *Risikoanteil* + *Kostenanteil*, the *Risikoanteil* depending on age, health, smoking and dangerous hobbies | [S11] [S12] [S13] [S15] group |
| *Beitragssumme* | Total of all premiums payable over the agreed term = annual *Bruttobeitrag* × *Beitragszahlungsdauer*, before any *Ratenzahlungszuschlag* and without the makler's surcharge of footnote 29. Whether the base is measured before or after that loading **was not established**; before gives the smaller cap and is adopted | reference base for the acquisition-cost cap [R7] [S15] and the tax test [R12]; measurement **[std]** |
| Payment frequency | Annual, half-yearly, quarterly, monthly | [S11] [S12] [S13] [S15] group |
| *Ratenzahlungszuschlag* | 2% half-yearly, 3% quarterly, 5% monthly, applied **only** to *unechte unterjährige Beiträge* | market levels [R28]; the *echt*/*unecht* gate [R28]; the single value chosen **[std]** (10) |
| Wechsel der Zahlweise (`change_m`, `prem_freq_next`) | From the policy month `change_m` the contract is paid in `prem_freq_next` with its *Ratenzahlungszuschlag*; the change takes effect at the next policy-year start at or after `change_m`, the premium of a year being one annual amount (footnote 64) | **[std]** (64) |
| Premium cessation | On death, on *Beitragsfreistellung*, and at the end of the *Beitragszahlungsdauer*; a *Wiederinkraftsetzung* (footnote 46) makes the contract premium-paying again from its anniversary | death [S7]; paid-up [R3] [REG-R28]; reinstatement [std] (46) |
| Repricing | The *Bruttobeitrag* of a *kapitalbildende* contract is **not** treated as adjustable in this model. § 163 VVG's adjustment power exists, and whether it reaches *kapitalbildende* premiums in practice or is effectively confined to biometric covers **was not settled** | [REG-R27]; treatment **[std]** (11) |
| *Zahlbeitrag* under *Beitragsverrechnung* | The declared surplus is set off against the premium, so the policyholder pays only part of it. **The *Zahlbeitrag* is not guaranteed** | mechanics [R28]; the guarantee point [REG-R53] [REG-R27] |
| *Aufgelaufene Beitragssumme* | The premiums paid per policy to date: the valuation-date column `prem_cum_pp_init`, carried forward by every premium settled in the frame, in cash or from the premium deposit, and by the repayment of deferred premiums. Not set off against any benefit; arrears and deferred instalments are not paid and do not count (footnote 54) | **[std]** (54) |
| *Zuzahlung* that buys out premium (`topup_effect` `prem_buyout`) | The *Zuzahlung* of the model point, `topup_amount` per policy, paid at the start of the policy year its month `topup_m` opens, **reduces the *Bruttobeitrag* from that year to the end of the *Beitragszahlungsdauer***, by the amount of the same present value on the first-order premium basis; the *Versicherungssumme*, the *Ablauf* and the term stay (footnote 60) | **[std]** (60) |

9. **This is the sharpest contrast with the frlib corpus**, which had one published attained-age rate
    card for its comparable product. Delib has none: not one German endowment premium rate table,
    underwriting grid or *Risikozuschlag* scale is public, for any carrier. Every premium here is
    computed by the model's own equivalence principle on **[std]** first-order bases, and **no delib
    premium reproduces a published figure**; the pricing equation is in `technical-notes.md`.
10. The three loadings are the customary market levels reported for German life business generally
    [R28]; **no carrier document in this corpus publishes its own scale**, so they are a cited market
    range and any single value chosen is **[std]**. The ***echte* / *unechte* distinction is
    load-bearing**: a contract providing for sub-annual premiums **from the outset** carries **no**
    loading, which attaches only where an annual contract is paid in instalments [R28]. A model
    applying a frequency loading to a genuinely monthly contract is wrong, so the form is a
    model-point column and both are exercised.
11. § 163 VVG permits an adjustment on three cumulative conditions and expressly excludes one to the
    extent the benefits were insufficiently calculated originally [REG-R27]. The implementation treats
    the *Bruttobeitrag* as level and guaranteed and says so; a model point running *Beitragsverrechnung*
    carries a *Zahlbeitrag* below it, and that gap is a discretionary surplus rebate withdrawable
    without invoking § 163 at all [REG-R53].


### Benefit provisions

| Parameter | Representative value | Basis |
|---|---|---|
| *Erlebensfallleistung* | The agreed *Versicherungssumme* at the *Ablauftermin* named in the *Versicherungsschein*, **plus** the accumulated *Überschussbeteiligung*; the contract ends with the payment | [S7] § 3 I (3); [S1] § 1 (1); surplus [R1]; reported as a guaranteed part plus a *Schlussüberschuss* and a *Bewertungsreserven* share on the annual *Standmitteilung* [S2] [REG-R25]; a Sondervereinbarung `sonder_b` adds a *Kulanzgutschrift* of 1 % of the *Versicherungssumme*, paid with it (footnote 56); a share of it may be handed over as *Verrentungskapital* instead of being paid (footnote 63); under `surplus_use` = `dauerabkuerzung` the same amount falls due earlier, at the first anniversary at which the *Deckungskapital* and the accumulated surplus together reach the sum insured (footnote 67) |
| *Todesfallleistung* | The agreed death sum on death before the *Ablauf*, **plus** the accumulated *Überschussbeteiligung*, **plus** under `surplus_use` = `todesfallbonus` the *Todesfallbonus* of `risk_bonus_pct` per cent of the sum per year granted from the surplus (footnote 66); the contract ends with the payment, so no further premium falls due; under `tariff_id` = `sterbegeld` in the first three policy years only the premiums paid to date, except on an accidental death (5 %), which pays the full benefit (footnote 80); in every tariff the claim is the larger of this benefit and the premiums paid to date, so the premiums are refunded where they exceed it (`premium_refund` = 1, footnote 82); **generations from 2012 on [std]:** while a *laufender Beitrag* is paid the claim is at least the smaller of 50 % of the *Beitragssumme* and 110 % of the *Deckungskapital* (footnote 100) | [S7] § 3 I (5); [S1] § 1 (1); [S11]; the refund **[std]** (footnote 82). **Premium cessation is expressly stipulated only in the *Termfixversicherung*** — "Bei Tod der versicherten Person vor dem Ablauftermin werden keine Beiträge mehr fällig" [S7] § 3 II — where the benefit falls due at the fixed date irrespective of survival and the contract does not end on death |
| *Schlussüberschussanteil* | Accrued over the term and paid at the *Ablauf* in full. On **death and on surrender** it is paid only once a third of the term has run, and at most after ten years (the smaller of a third of the term and ten years), and from then on **pro rata** to the completed policy years over the term; before that nothing is paid on death or surrender (footnote 111). **Generations 1942, 1967 and 1987 [std] (decision of 2026-11-26):** accrued at 3 ‰ of the *Versicherungssumme* per completed *Versicherungsjahr* (footnote 25), not at a rate on the *Deckungskapital* | mechanism [S16] [S3]; **no rate of any kind was established** — level and payability **[std]** (12) |
| *Risikoüberschuss* (all generations) | 75 % of the *Risikoergebnis* of the *Versicherungsjahr* for generations up to 2013, 90 % for later ones, from the third one, credited while a premium is paid on a *laufender Beitrag*, added to the interest surplus and allocated by the *Überschussverwendung* like it; nothing in a *beitragsfreie* year | **[std]** (26) — the shares are a product decision; the *Risikoergebnis* is the wedge of the first-order over the best-estimate death rate on the net sum at risk |
| *Grundüberschuss* (generations 1942, 1967 and 1987 only) | 1 ‰ of the *Versicherungssumme* per *Versicherungsjahr* from the third one, credited while a premium is paid on a *laufender Beitrag*, added to the year's surplus and allocated by the *Überschussverwendung* like it; nothing in a *beitragsfreie* year | **[std]** (28) — no level was established |
| *Wartezeit der Überschussbeteiligung* (tariff `vl`) | No surplus is declared in the first two policy years, neither the interest surplus nor the others, and no *Schlussüberschussanteil* accrues in them; credited from the third one. **No Wartezeit on a `kollektiv` point**, whatever its tariff (`surplus_wait_years` = 2 for `vl` in `param_keyed.csv`, 0 elsewhere) | **[std]**, task decision of 2026-11-27 (footnote 109) |
| *Direktgutschrift* (all generations) | A **quarter of the interest surplus** of a *Versicherungsjahr* (the declared rate above the guarantee on the *Deckungskapital*, not the risk, basic or rider surplus) is credited at once: paid out in cash at the anniversary that closes the year, whatever the *Überschussverwendung*; it is held in no balance, earns no interest and is not in any later benefit. The rest of the declared surplus is allocated by the *Überschussverwendung* as before; nothing in a *Wartezeit* year (footnote 109) | **[std]**, task decision of 2026-11-27 (footnote 112) |
| *Anteiliger Überschuss beim Abgang im Jahr* (all generations) | On a death or a surrender in a month that is not the last of the *Versicherungsjahr*, the surplus declared for that year (the allocated surplus and the *Direktgutschrift*) pro rata to the months run, that is the months run over twelve; zero in the last month, where the year's surplus is in the balances or paid at the anniversary; not under `erlebensbonus` on death; zero in a *Wartezeit* year (footnote 113) | **[std]**, task decision of 2026-11-27 (footnote 113) |
| *Beteiligung an den Bewertungsreserven* | On termination, half of the amount then determined, allocated by a causation-oriented procedure — **but only to the extent the *Bewertungsreserven* exceed the *Sicherungsbedarf*** from contracts with an interest guarantee | [R1] [R8] [REG-R24] [REG-R9]; **set to zero in the base run** **[std]** (13); **zero for a contract whose *Rechnungszins* is above 2,0 %, whatever the rate** **[std]** (72); the *Sockelbetrag* `sockel_pp_init` is paid on the *Ablauf*, on death and on surrender in every case and credited against it **[std]** (73) |
| *Selbsttötung* | The insurer is *leistungsfrei* where the *versicherte Person* intentionally takes her own life **within three years of conclusion**, unless the act was done in a state excluding free determination of the will caused by a *krankhafte Störung der Geistestätigkeit*; the period may be **extended** by agreement. **The insurer must nevertheless pay the *Rückkaufswert* including *Überschussanteile* under § 169** | [R4] [REG-R26] |
| *Kriegsklausel* (all generations) | On **0,1 % of the deaths**, in every policy year and every tariff but `termfix`, the *Rückkaufswert* is paid in place of the death benefit: the value of a surrender in the month of death, capped at the death claim (footnote 114), and the reinsurer's recovery is reduced by the same share; the rest of the deaths pay the death benefit as before (footnote 115) | **[std]**, task decision of 2026-11-27 (footnote 115) |
| Acceleration benefit | **None in the base product.** Nothing in the corpus describes a terminal-illness or disability acceleration as a standard feature; the German market attaches a *Berufsunfähigkeits-Zusatzversicherung* as a separate rider, and § 165 VVG's practical note records that such riders are **regularly lost on *Beitragsfreistellung*** [R3] | scope **[std]** |
| Payout alternatives | A *Kapitalwahlrecht* / annuitisation option at the *Ablauf* is a live German feature. **No located endowment wording sets out one**, and no *Rentenfaktor* for an endowment was established | **modeled as a share only** (footnote 63): the share `annuitize_share` of the *Ablaufleistung* is handed over as *Verrentungskapital* and not paid; no *Rentenfaktor* is applied and no annuity is projected. The annuity chassis is `products/klassische_rentenversicherung/` |

12. **No *Schlussüberschuss* rate of any kind was established** — for any insurer, in any year. The
    corpus establishes what a *Schlussüberschussanteil* is, that it is declared as a percentage of the
    *Deckungskapital* at the allocation date, and that the *Gesamtverzinsung* is the *laufende
    Verzinsung* plus the terminal component [S3] [S16], but **not one number**. The implementation
    accrues a **[std]** terminal rate on the *Deckungskapital* and pays it at maturity and on death,
    and **any *Gesamtverzinsung* printed anywhere in this library is a construction, not a citation**.
    That the terminal share is **not** paid on surrender is likewise **[std]**: the corpus says it is
    allocated at the *Ablauf* "or on some earlier exits" [S16] without saying which, and paying
    nothing is the choice that does not invent an entitlement.
13. The mechanism is established in full and **the amount is not established at all** — not for any
    year, by any insurer [R1] [R8] [R23] [REG-R9] [REG-R24]. In the sustained low-rate environment the
    *Sicherungsbedarf* routinely exhausted the *Bewertungsreserven*, so the exit half share has often
    been nil: on a 3,25 % or 4,00 % *Höchstrechnungszins* it has for most of the last decade exceeded
    the fixed-income valuation reserves outright [REG-R9]. The base run sets the participation to
    **zero**, exposes it as a parameter, and says exactly this. Retrieval narrows the statutory rule:
    § 139 Abs. 3 VAG cuts back only the reserves "aus ... festverzinslichen Anlagen und
    Zinsabsicherungsgeschäften", not the whole of the *Bewertungsreserven* [R8]. The ***Sockelbetrag***
    is **no longer an open question**: three independent retrieved documents carry it — the GDV model
    *Standmitteilung*'s "Sockelbeteiligung an Bewertungsreserven" [S2], die Bayerische's
    *Mindestbeteiligung* [S9], and VPV's "Sie erhalten jedoch einen Mindestwert als Beteiligung an den
    Bewertungsreserven. Diese Mindestbeteiligung an den Bewertungsreserven wird als zusätzlicher
    Schlussgewinn festgelegt" [S18]. It is contractual and declaratory, not statutory; **its size is
    still unobserved**, and all three documents say it can fall away.


### Underwriting and rating

| Parameter | Representative value | Basis |
|---|---|---|
| *Gesundheitsprüfung* | Retained. § 19 Abs. 1 Satz 1 VVG obliges the applicant to disclose the *gefahrerhebliche Umstände* known to her **that the insurer has asked about in *Textform*** — a question-bounded duty; the provision gives the insurer the right to put health questions and to accept with restrictions or only at an increased premium | [R5] [REG-R30] |
| Rating factors and the *Risikozuschlag* | Age, health status, smoking, dangerous hobbies, smoker differentiation being supported at table level by DAV 2008 T R / NR, which from generation 2008 on chooses the death table of the contract (`dav2008t_r_proxy` for a smoker, `dav2008t_nr_proxy` for a non-smoker, decision of 2026-11-26; the `rating_factor` is not linked to it); carried as `rating_factor`, a multiplier on the risk premium, 1.00 at standard rates. **No German carrier publishes a *Risikozuschlag* scale** | [S11] [S12] [S13] [S15] group; [R14] [REG-R48]; mechanics [R5]; level **[std]** (14) |
| Sex | **Not a rating factor.** Unisex since 21 December 2012; § 20 Abs. 2 Satz 1 AGG, which allowed sex-differentiated pricing on actuarial data, was repealed. For the generations before 2013 the premium and the reserve are struck on the table of the insured's own sex (`mort_tariff_unisex` = 0, decision of 2026-11-26), which is not a rating factor either but a generation's basis. For the women of generation 1942 the death rate is a further 30 % below the men's (`mort_female_discount` = 0,30, decision of 2026-11-26), in the premium, the reserve and the projection alike **[std]**. The women of generation 1967 are priced and projected on the men's rate, the women's entries of the table being the men's numbers, so no discount applies to them; their *Bruttobeitrag* is reduced by a flat 1,5 % (`prem_female_reduction` = 0,015, decision of 2026-11-26), a price concession that does not reach the reserve **[std]** | [REG-R34] |
| Additive *Risikozuschlag* (`rating_add_permille`) | An extra mortality of `rating_add_permille` ‰ of the *Versicherungssumme* a year, added to the second-order death rate, and a premium surcharge of the same ‰ of the *Versicherungssumme* a year, not loaded by the *Ratenzahlungszuschlag*; it ends after `rating_end_m` (0 for never), the surcharge pro rata to the rated months of its year. Zero on every shipped point | **[std]**, decision of 2026-11-26 (footnote 37) |
| Age shift of a substandard risk (`rating_age_shift`) | The death rates of the life are read at the attained age plus `rating_age_shift` years, in the premium, the reserves and the projection alike; the premium follows by the equivalence. Holds for the whole term in the premium; in the reserves and the best estimate it ends with the rating after `rating_end_m` (0 for never). Zero on every shipped point but one (3 years on point 18) | **[std]**, decision of 2026-11-26 (footnote 38), end of the rating **[std]** (footnote 38) |
| Underwriting is a precondition of the table | DAV 2008 T R and NR are **not suitable for policies written without a *Gesundheitsprüfung*** — a simplified- or guaranteed-issue endowment would need a different basis | [R14] |
| Breach of the *vorvertragliche Anzeigepflicht* | The insurer may adjust the contract retrospectively — excluding the undisclosed risk or raising the premium by a *Risikozuschlag* — instead of refusing to perform; for negligent breach this is the usual outcome. The rights lapse **five years** after conclusion for negligence and **ten years** for intentional or *arglistig* breach | [R5] [REG-R30] |
| Underwriting thresholds | **No age/amount grid was established for any German carrier** | **not modeled** |

14. The blank here is the same one frlib found for France and it has the same cause: the grids are
    not public, and retrieving every source in the corpus did not produce one. `rating_factor` is
    therefore a pure model-point input, exercised on one model point at 1.50 and left at 1.00
    elsewhere. The statutory hook for it is § 19 Abs. 4 Satz 2 VVG, under which the *anderen
    Bedingungen* — an exclusion or a *Risikozuschlag* — become part of the contract retrospectively
    on the insurer's demand, with § 19 Abs. 6 giving the policyholder an immediate right to cancel
    if the change raises the premium by more than **10 Prozent** [R5].

### Charges

| Parameter | Representative value | Basis |
|---|---|---|
| *Abschluss- und Vertriebskosten*, zillmered | 25 ‰ of the *Beitragssumme* — the statutory ceiling, used as the composite's level | ceiling [R7] [S15] [REG-R16]; the choice to sit at the ceiling **[std]** (15) |
| *Abschluss- und Vertriebskosten*, *Vertriebsweg Makler* (`sales_channel` = `makler`) | 40 ‰ of the *Beitragssumme* for every generation, of which **25 ‰ zillmered** on the *Beitragssumme* and the remaining **15 ‰** recovered by a constant surcharge on the premium of the first five policy years (`acq_surcharge_years` = 5) | **[std]**, decision of 2026-11-26 (footnote 29); the ceiling [R7] applies to the zillmered part only |
| *Abschluss- und Vertriebskosten*, *Vertriebsweg direkt* (`sales_channel` = `direkt`) | **No one-off acquisition cost**: no *Abschlusskosten* on the *Beitragssumme*, no *Zillmerung* and no 300 EUR acquisition expense at issue. Instead **laufende Abschlusskosten of 2,5 % of each premium** over the whole *Beitragszahlungsdauer* (`acq_run_prem_direkt` = 0,0250 in `param_tariff_type.csv`) | **[std]**, decision of 2026-11-26 (footnote 30) |
| *Abschluss- und Vertriebskosten*, *Nettotarif* (`net_tariff` = 1) | **None**: no *Abschlusskosten* of any kind, no *Zillmerung*, no makler surcharge, no running acquisition cost and no 300 EUR acquisition expense at issue, whatever the `sales_channel` (footnote 31) | **[std]**, decision of 2026-11-26 |
| *Höchstzillmersatz* | May not exceed **25 ‰ (2,5 %)** of the *Beitragssumme* for the tariff generations from 2015, cut from **40 ‰** by the LVRG with effect from 1 January 2015; the ceiling is read by the tariff generation of the contract (40 ‰ up to generation 2013, 25 ‰ from 2015; decision of 2026-11-26), so a contract of an earlier generation keeps its 40 ‰ basis; the *Zillmersatz* and the initial commission of a generation before 2015 are 40 ‰ too, not 25 ‰ (`param_keyed.csv`, decision of 2026-11-26); for the generations **1942, 1967 and 1987** the ceiling is **35 ‰ of the *Versicherungssumme*** (`deckrv_table.csv`, `zillmer_base_sum` = 1), the *Zillmersatz* is that 35 ‰ on the *Versicherungssumme*, and the premium acquisition load and the initial commission stay 40 ‰ of the *Beitragssumme* (decision of 2026-11-26) | [R7] [S15] [REG-R16] [REG-R20] |
| *Abschluss- und Vertriebskosten*, *Einmalbeitrag* (`prem_term_m` = 12) | **3 % of the *Einmalbeitrag***, paid **at once at issue**, for every `sales_channel` (not a *Nettotarif*); no *Zillmerung*, no makler surcharge and no running acquisition cost; it replaces the 300 EUR expense at issue and is loaded into the premium as the acquisition rate (`acq_single_prem_rate` = 0,0300 in `param_tariff_type.csv`) | **[std]**, decision of 2026-11-26 (task Einmalbeitrag) |
| *Abschluss- und Vertriebskosten*, *Kollektivtarif* (`tariff_tier` = `kollektiv`) | **One half** of every acquisition cost of the rows above: the 40 ‰ or 25 ‰ of the *Beitragssumme* (or of the *Versicherungssumme* for generations 1942, 1967 and 1987), the *Zillmersatz*, the makler's 40 ‰ and its surcharge, the 3 % of an *Einmalbeitrag* and the 2,5 % running cost of a direkt contract (`kollektiv_cost_share` = 0,5000 in `param_tariff_type.csv`); the *Abschlussprovision* and the *Stückkosten* of the two rows below are halved as well (footnote 85). A net tariff keeps none of it | **[std]**, decision of 2026-11-27 (footnote 85) |
| *Abschlussprovision*, *Kollektivtarif* (`tariff_tier` = `kollektiv`) | **One half** of the initial commission of the tariff's generation, or of the makler's 40 ‰ where it applies (`comm_acq_bsum_once`, `comm_acq_bsum_makler`); the renewal commission (*Bestandsprovision*) is not an *Abschlussprovision* and is not halved | **[std]**, decision of 2026-11-27 (footnote 85) |
| *Stückkosten*, *Kollektivtarif* (`tariff_tier` = `kollektiv`) | **One half** of the 300 EUR acquisition expense at issue and of the 45 EUR maintenance expense per policy p.a. (footnote 58), so 150 EUR and 22,50 EUR; the 120 EUR claim expense is not a *Stückkosten* and is not halved | **[std]**, decision of 2026-11-27 (footnote 85) |
| *Abschluss- und Vertriebskosten*, *noch nicht getilgt* (in-force point with `acq_open_pp_init` above 0) | The open balance per policy at the valuation date, `acq_open_pp_init` (400 EUR on points 20 and 24), is repaid out of the premium in equal monthly parts over `acq_m_left_init` months (36), and a surrender in a month in which it is still open is paid less by the balance standing then, floored at zero. The repayment is an allocation of premium already collected and moves no cash flow; the premium is not changed. The deduction is the one of footnote 32 | **[std]**, decision of 2026-11-26 (footnote 32) |
| *Verwaltungskosten*, *Einmalbeitrag* | **No collection loading on the single premium**: the 3,0 % *Inkassokosten* of the premium are not charged on an *Einmalbeitrag* (`load_admin_prem_inst` = 0) | **[std]**, decision of 2026-11-26 (task Einmalbeitrag) |
| *Verwaltungskosten* | 3.0% of the *Bruttobeitrag* over the *Beitragszahlungsdauer*, plus 1.5 ‰ of the *Versicherungssumme* p.a. over the whole *Versicherungsdauer*, for a premium-paying contract (a *beitragsfreier* Vertrag is under the next row) | premium-proportional form established as "a percentage of the ongoing premium" [R28], level **[std]** (16); the sum-proportional form **not established** — gap 17; **[std]** (17) |
| *Verwaltungskosten*, *beitragsfreier* Vertrag (`is_paid_up`) | **2,0 ‰ of the *Deckungskapital* p.a.**, in place of the 1,5 ‰ of the *Versicherungssumme*; charged a twelfth a month on the in-force, not inflated; **no cost on the premium**, a paid-up contract paying none, so the 3,0 % collection loading and the other premium-based costs do not apply (`load_admin_paid_up_res` = 0,0020 in `param_tariff_type.csv`); where the model point carries an *Verwaltungskostenrückstellung* (`admin_res_pp_init` > 0), these costs are met from it first, until it is used up (footnote 36) | **[std]**, decision of 2026-11-26 (footnotes 33 and 36) |
| *Verwaltungskosten auf den Bonus* (every contract holding a *Bonussumme*, premium-paying or *beitragsfrei*) | **1,0 ‰ of the *Bonussumme* p.a.**, in addition to the other administration costs; charged a twelfth a month on the in-force, not inflated; no premium-based cost and no effect on the premium equivalence; zero where no bonus sum is held (`load_admin_bonus_si` = 0,0010 in `param_tariff_type.csv`) | **[std]**, decision of 2026-11-26 (footnote 34) |
| *Verwaltungskosten auf das Ansammlungsguthaben* (every contract holding an *Überschussguthaben*, whatever the *Überschussverwendung*, premium-paying or *beitragsfrei*) | **0,5 ‰ of the *Überschussguthaben* p.a.**, in addition to the other administration costs; charged a twelfth a month on the in-force, not inflated; no premium-based cost and no effect on the premium equivalence; zero where no balance is held (`load_admin_av_sur` = 0,0005 in `param_tariff_type.csv`) | **[std]**, decision of 2026-11-26 (footnote 35) |
| Commission | Initial 25 ‰ of the *Beitragssumme* at conclusion, 40 ‰ for a generation before 2015; renewal (*Bestandsprovision*) 1.5% of the *Bruttobeitrag* from year 2. For the *Vertriebsweg Makler* (`sales_channel` = `makler`), decision of 2026-11-26: initial **40 ‰** of the *Beitragssumme* for every generation and renewal **1,0 %** of the *Bruttobeitrag* from year 2 (footnote 29). For the *Vertriebsweg direkt* (`sales_channel` = `direkt`), decision of 2026-11-26: **no initial commission**, the renewal stays at 1.5 % (footnote 30). For a *Nettotarif* (`net_tariff` = 1), decision of 2026-11-26: **no commission at all**, neither initial nor renewal (footnote 31) | initial set at the statutory *zillmering* ceiling [R7], which is **not** a commission cap — "Eine Deckelung der Provisionen ist gesetzlich nicht vorgesehen" [R29]; the *Abschluss-/Bestandsprovision* trade-off named at ERGO [R29]; levels **[std]** (18) |
| *Gebühren* (*Stundung*, *Zuzahlung*, change of the *Zahlweise*) | **15 EUR per event, per policy in force**: for a *Stundung* in the month the deferral starts (the valuation month), for a *Zuzahlung* in its month `topup_m`, for a change of the *Zahlweise* in the month it is agreed (`change_m`); income of the insurer, no effect on the premium, the reserves or the *Rückkaufswert* | **[std]**, task decision of 2026-11-27 (footnote 106) |
| *Rückversicherung* (the part of the *Todesfallleistung* above the retention) | The guaranteed death sum above **250 000 EUR** is reinsured (`reins_retention`); the reinsurance premium is **110 % of the risk premium of the ceded part** (`reins_loading`), charged on the policies in force; the reinsurer pays the ceded part on a death, not the surplus and not a suicide's surrender value; an outgo and an income of the insurer, no effect on the policyholder's premium, reserves or *Rückkaufswert* | **[std]**, task decision of 2026-11-27 (footnote 108) |
| Insurer expenses | Acquisition 300 EUR per policy at issue over and above commission (not on a `direkt` contract, footnote 30, nor on a *Nettotarif*, footnote 31); maintenance 45 EUR p.a. inflating at 2.0% p.a., at most 3 % a year and not after policy year 20 (footnote 102); both once per contract, on slice 1 only (footnote 58); claim expense 120 EUR per death, maturity or surrender claim | **[std]** (18) |
| *Stornoabzug* | A pre-declared schedule falling from 10% of the *Deckungskapital* in years 1–5 to 2.5% from year 16; for generations **1994 to 2007** instead **10 ‰ of the *riskierte Kapital*** (the *Versicherungssumme* less the *Deckungskapital*), footnote 39; **none** for a contract with the special terms `sonder_a` (footnote 55) | one of **three observed shapes**, none of them this one: 5 % of the *Deckungskapital* plus 0/5/10/15 % by *Kapitalmarktsituation*, both decaying linearly to nil over the last ten years [S3] [R30]; 50 € + 0,15 % of premiums paid × years remaining [S9]; 100 € + 0,2 % of (*Versicherungssumme* − *Rückkaufswert*) [S18]; schedule **[std]** (19) |
| *Effektivkosten* | Disclosed, not modeled. **No supervisory threshold exists**; the two observed values are BaFin's finding that in individual cases 2021 new business carried *Effektivkosten* "über vier Prozent" [R18] and the ÖSA BIB's own 5,3 % annual cost impact at twenty years [S10] | [R9] [R17] [R18] [S10] [REG-R31]; treatment **[std]** (20) |

15. Sitting the composite at the statutory ceiling is deliberate: it makes the *Zillmerung* mechanics
    maximally visible, makes the § 169 Abs. 3 floor bite where a real contract's would, and is the one
    acquisition-cost level in the corpus with a citation behind it — as a **ceiling**, not an observed
    level. **No actual acquisition-cost level was established for any German carrier.** The market data
    are that *Abschlusskosten* fell by **7,9 %** after the LVRG, on the Procontra *LV-Check* of
    insurer balance sheets reported in July 2016, against a *Beitragssumme des Neuzugangs* down only
    5,7 % over the same period, so the fall is not a volume effect [R29]. **No named carrier's
    commission rate is established anywhere in this corpus**: the only carrier named in the retrieved
    LVRG reporting is ERGO, and only qualitatively — a stepwise shift under which "eine höhere
    Bestandsprovision dann eine geringere Abschlussprovision ausgleicht" [R29].
16. The corpus establishes exactly one administration-cost form: "it is customary in life insurance
    that ongoing costs are charged annually as a percentage of the ongoing premium and/or as a
    percentage of the *Vertragsguthaben*" [R28]. The **level** is not established, for any carrier.
17. **The sum-insured form was not confirmed by any search result** — gap 17. The composite uses a
    per-mille-of-*Versicherungssumme* charge anyway, for a reason worth stating rather than hiding: the
    *Vertragsguthaben* **is negative in the early years on a *gezillmert* contract**, and a percentage
    of a negative fund is a negative charge. A sum-insured base is the smallest departure from the
    sourced forms that is well defined at every duration.
18. **No carrier charge level is established** — not one *Abschluss-* or *Verwaltungskostenquote*,
    and **no commission rate at all** (gap 7). The single product-level cost disclosure now in the
    corpus is the ÖSA *Basisinformationsblatt* [S10], whose model case (47-year-old, 1.000 € annual
    premium, 20 years) shows total costs of **6.216 €**, an annual cost impact of **5,3 %**, entry
    costs of 2,2 % and ongoing administration of 28,5 % "der Summe aller Anlagebeträge", and a return
    of "2,4 % vor Kosten und -2,9 % nach Kosten" — one product of one public-sector insurer, far too
    narrow to calibrate against but enough to show the order of magnitude BaFin is exercised about.
    The market aggregate that exists is a *Verwaltungskostenquote* of
    **2,4 %** on one 2024 measurement and **2,19 %** on another, spread from under 2 % to over 4 %
    [REG-R53] — a whole-book ratio, not a tariff parameter. The levels above are placeholders sized so
    the first-year acquisition outgo (300 EUR plus 25 ‰ of the *Beitragssumme*) modestly exceeds what
    the *Zillmerung* recovers, producing the new-business strain a real German endowment carries.
19. **Three carriers now publish a quantified *Stornoabzug*, on three incompatible bases, and one of
    the three is sub judice.** Debeka: 5 % of the *Deckungskapital* as an *Ausgleich für kollektiv
    gestelltes Risikokapital*, plus a *kapitalmarktabhängige* deduction of **0 %, 5 %, 10 % or 15 %**
    of the *Deckungskapital* according to which of four *Kapitalmarktsituationen* obtains, both
    components falling **linearly to nil over the last ten years** before maturity and both lapsing
    altogether on a late cancellation after age 62 [S3]; the consumer bodies describe the same clause,
    omitting the nil case, as "5 Prozent ... zusätzlich ... 5, 10 oder 15 Prozent des Deckungskapitals"
    [R30]. Die Bayerische: "50 EUR plus 0,15 %" of the premiums fallen due multiplied by the years
    remaining to the original maturity [S9]. VPV: "100 € für erhöhte Verwaltungsaufwendungen" plus
    "0,2 % der Differenz zwischen Versicherungssumme und dem Rückkaufswert" [S18]. The Debeka clause is
    the subject of a live Verbraucherzentrale collective action [R30] and the BGH **remitted the
    *Angemessenheit* question rather than deciding it** [R22]. Three figures on three bases are not a
    market range; the composite's declining percentage-of-reserve schedule is **[std]**, matching one
    of the three shapes and falling with duration as all three effectively do, which is what
    *Angemessenheit* points towards [R24].
20. The *Effektivkostenquote* (Reduction in Yield) discloses all costs as the reduction they cause in
    the contract's annual yield; the basis is § 7 Abs. 2 und 3 VVG i. V. m. §§ 2 und 3 VVG-InfoV, it
    was introduced by the LVRG and has been mandatory in quotations since 1 January 2015, and under
    PRIIPs it must appear in the *Basisinformationsblatt* [R9] [R19] [REG-R31] [REG-R32].
    **Reproducing one exactly needs the PRIIPs Annex VI algorithm and a specified holding period,
    neither of which delib implements**, so it is a validation target and not an input.
23. The *Zinstreppe* is a **product decision of 2026-11-26**, not a finding: the corpus holds no stepped
    *Rechnungszins* for any carrier, so the step, its size of 0,5 percentage points, its two forms and its
    limit of eight years are **[std]**. It applies to a single premium only, since a stepped guarantee on a
    level premium would need a premium basis the corpus does not give either. The step lowers the guarantee
    of the stepped years and leaves the declared total of the year where it is, so the interest surplus of
    those years is larger by the same 0,5 pp (`technical-notes.md`, "The stepped Rechnungszins").
24. **The surrender gate of generations 1942, 1967 and 1987 is a product decision of 2026-11-26, not a
    finding.** No retrieved source states a waiting period for the *Rückkaufswert*; the three-premium
    figure, the counting of instalments and the zero before the gate are **[std]** (`param_keyed.csv`,
    `surr_gate_prem_years` = 3). Below the gate the value sits under the § 169 Abs. 3 floor of the reserves,
    which the model does not hide: the gate is a departure taken by decision and its legal footing is not
    established here. A *Einmalbeitrag* never opens it (one premium year only), and a *Beitragsfreistellung*
    before the third premium leaves it shut. No shipped model point carries these generations.
25. **The terminal bonus of generations 1942, 1967 and 1987 is a product decision of 2026-11-26, not a
    finding.** For these generations the *Schlussüberschussanteil* accrues at 3 ‰ of the *Versicherungssumme*
    for each completed *Versicherungsjahr*, instead of the 0,40 % p.a. on the *Deckungskapital* that the
    other generations carry (footnote 12). The rate, its base, and the choice to take the contractual sum
    rather than the sum in force after a *Beitragsfreistellung* are **[std]** (`param_keyed.csv`,
    `term_bonus_ssum_rate` = 0,003); the payability is the general one of footnote 111: paid at the *Ablauf* in
    full, and on death and surrender only from the Wartezeit on, pro rata. No shipped model point carries these generations.
26. **The risk surplus is a share of the *Risikoergebnis*, a product decision of 2026-11-27, not a finding.**
    The *Risikoergebnis* of a *Versicherungsjahr* is the first-order death rate of the tariff less the
    best-estimate rate, times the net sum at risk (the *Deckungskapital* without *Zillmerung* deducted from the
    *Todesfallleistung*), floored at zero. Every generation credits a share of it as *Risikoüberschuss*: **75 %**
    for the generations up to 2013 and **90 %** for the later ones (`param_tariff_type.csv`,
    `risk_surplus_share_early` = 0,75, `risk_surplus_share_late` = 0,90, `risk_surplus_share_to_gen` = 2013),
    from the third *Versicherungsjahr* on (`risk_surplus_from_year` = 3), while a premium is paid on a
    *laufender Beitrag* (not an *Einmalbeitrag*, and not after a *Beitragsfreistellung* or the end of the
    *Beitragszahlungsdauer*). It is an addition to the interest surplus, allocated like it by the contract's
    *Überschussverwendung*. This replaces the flat 1,0 % of the annual *Bruttobeitrag* that generations 1942,
    1967 and 1987 carried under the decision of 2026-11-26: the core has one risk stream, so the two could not
    stand together, and the old items `risk_surplus_pct` are removed. The shares follow the
    statutory minimum of the *Risikoergebnis* as the table above states it (75 % before the LVRG of 7 August 2014,
    90 % after), but the cut is the task's: generations up to 2013 take 75 %, the later ones 90 %, and the shares and
    the cut are **[std]**.
27. **The death floor of generations 1942, 1967 and 1987 is a product decision of 2026-11-26, not a
    finding.** While a premium is paid on a *laufender Beitrag* (not an *Einmalbeitrag*, and not after a
    *Beitragsfreistellung* or the end of the *Beitragszahlungsdauer*), the *Todesfallleistung* is at least
    **120 %** of the *Versicherungssumme*. The *Überschussbeteiligung* is credited against that 120 %: the
    guaranteed sum plus the surplus balances is compared with the floor, and the larger is paid, so the
    surplus does not add to the floor. No retrieved source gives the level of such a floor for an endowment.
28. **The basic surplus of generations 1942, 1967 and 1987 is a product decision of 2026-11-26, not a
    finding.** No retrieved source gives a *Grundüberschuss* level for an endowment, so these generations
    credit a flat **1 ‰** of the *Versicherungssumme* per *Versicherungsjahr* as a *Grundüberschuss*, from the
    third one, while a premium is paid on a *laufender Beitrag* (not an *Einmalbeitrag*, and not after a
    *Beitragsfreistellung* or the end of the *Beitragszahlungsdauer*). The base is the contractual
    *Versicherungssumme*. It is an addition to the year's surplus, allocated by the contract's
    *Überschussverwendung* like the interest and the risk surplus; it is not a release of the
    *Sicherheitszuschlag*, and the guaranteed reserve does not move with it. The rate is **[std]**
    (`param_keyed.csv`, `base_surplus_ssum_rate` = 0,001; `param_tariff_type.csv`, `base_surplus_from_year` = 3).
    No shipped model point carries these generations.
29. **The makler's acquisition cost is a product decision of 2026-11-26, not a finding.** No retrieved source
    gives the split of the *Abschlusskosten* between a zillmered and a premium-recovered part for any carrier or
    *Vertriebsweg*. For a contract with `sales_channel` = `makler` the *Abschlusskosten* are **40 ‰ of the
    *Beitragssumme***, of which **25 ‰** are zillmered on the *Beitragssumme* (for every generation, including
    1942, 1967 and 1987, whose own Zillmer base is the *Versicherungssumme*) and the other **15 ‰** are collected
    by a **constant surcharge** on the premium of the first **five** policy years, each year the same amount
    (`acq_total_bsum_makler`, `zillmer_bsum_makler`, `acq_surcharge_years` in `param_tariff_type.csv`). The
    surcharge is not part of the *Beitragssumme*, is not loaded by the *Ratenzahlungszuschlag*, and is not
    zillmered; it is struck so that its undiscounted total is 15 ‰ of the *Beitragssumme* and its present value
    enters the pricing equivalence (`technical-notes.md`, "The makler acquisition cost"). The makler's commission
    is likewise its own, decided on the same date: the initial commission is **40 ‰ of the *Beitragssumme***
    for every generation (`comm_acq_bsum_makler`), and the renewal commission is **1,0 %** of the charged
    *Bruttobeitrag* instalment from the second policy year (`comm_renew_makler`), in place of 1,5 %.
    The `standard` channel keeps the tariff's own cost and commission; the `direkt` channel is footnote 30.
    Model points 15 and 24 carry the makler, but both are *Nettotarife* (footnote 31), so the makler's costs and
    commission are not charged on them.
    The floor is a rule of the claim only; the premium and the reserve are still struck on the guaranteed
    sum, which the model does not raise (see technical-notes, "The death floor"). `death_floor_ratio` = 1,2
    (`param_keyed.csv`); 0 for every other generation (`param_tariff_type.csv`). No shipped model point
    carries these generations.
30. **The direkt channel's acquisition cost is a product decision of 2026-11-26, not a finding.** For a contract
    with `sales_channel` = `direkt` there is **no one-off acquisition cost**: no *Abschlusskosten* of 40 ‰ or 25 ‰
    of the *Beitragssumme*, no *Zillmerung* (the zillmered amount is zero for every generation), no initial
    commission (*Abschlussprovision*), and no 300 EUR acquisition expense at issue. Its acquisition cost is
    instead **2,5 % of each premium** over the whole *Beitragszahlungsdauer* (`acq_run_prem_direkt` in
    `param_tariff_type.csv`), a loading of the premium in the form of the collection loading, in the premium
    equivalence (`technical-notes.md`, "The direkt acquisition cost"). The renewal commission is unchanged at 1,5 %.
    No shipped model point carries the channel.
31. **The *Nettotarif* carries no acquisition cost and no commission. This is a product decision of 2026-11-26, not a
    finding.** For a contract with `net_tariff` = 1 (a tariff without acquisition commission) there is no
    *Abschlusskosten* of any kind: no 40 ‰ or 25 ‰ of the *Beitragssumme*, no *Zillmerung*, no makler surcharge, no
    running acquisition cost of the direkt channel, no 300 EUR acquisition expense at issue, and no initial or renewal
    commission. The premium is struck without any acquisition load (`technical-notes.md`, "The net tariff"). The
    administration is unchanged: the collection loading of 3,0 %, the sum-insured loading, the 45 EUR maintenance
    expense inflating at 2,0 % p.a. (at most 3 % a year, and not after policy year 20, footnote 102), and the 120 EUR claim expense. The switch takes precedence over `sales_channel`.
    Model points 15 and 24 carry `net_tariff` = 1 with the makler channel, so their makler costs and commission no
    longer apply to them.
32. **The open acquisition cost of an in-force contract is deducted from the *Rückkaufswert*. This is a product
    decision of 2026-11-26 and conflicts with the reading of the *Stornoabzug* rule recorded in "Termination and
    values" and in the paragraph on the five-year spreading.** A point with `acq_open_pp_init` above 0 repays that
    amount in equal monthly parts over `acq_m_left_init` months, out of the premium, and a surrender pays the
    *Rückkaufswert* less the balance still open at the end of its month, floored at zero. The spec's own statement is
    that a deduction for *noch nicht getilgte Abschluss- und Vertriebskosten* is void as a *Stornoabzug*, with the
    burden of proof on the insurer, citing a BGH judgment of 18 March 2026. The deduction as decided is therefore
    **open for legal review**; it is implemented as decided and the statement above is not changed here. The
    technical notes give the mechanics ("The open acquisition cost of an in-force contract").
33. **The *beitragsfreie* Vertrag carries 2 ‰ of its *Deckungskapital* p.a. as *Verwaltungskosten*, and no cost on the
    premium. This is a product decision of 2026-11-26, not a finding.** A contract in *Beitragsfreistellung* that passes
    the *Mindestversicherungsleistung* (footnote 22) pays no premium, and its administration is 2,0 ‰ of the *Deckungskapital*
    per policy year, one twelfth a month, in place of the 1,5 ‰ of the *Versicherungssumme* that the premium-paying
    contract's premium funds. No premium-based cost applies to it, so the 3,0 % collection loading, the makler surcharge,
    the running acquisition cost and the renewal commission do not reach it. The charge is a cash-flow line only: the
    reserves, the § 169 value and the paid-up sum are unchanged. The technical notes give the mechanics ("The paid-up
    administration cost").
34. **Every contract that holds a bonus sum carries 1,0 ‰ of that bonus sum p.a. as *Verwaltungskosten*, on top of the other
    administration costs. This is a product decision of 2026-11-26, not a finding.** The *Bonussumme* is the paid-up sum
    bought out of surplus under the *Bonussystem* (footnote 5), frozen at its initial value under the other two systems. The charge is one twelfth of 1,0 ‰ of it a
    month, not inflated, and it applies whether the contract pays premium or is *beitragsfrei*. It is not a premium-based cost,
    so it does not enter the first-order premium equivalence and the premium is not raised by it; like the paid-up charge of
    footnote 33 it is a cash-flow line only, and the reserves, the § 169 value and the bonus sum are unchanged. Where no bonus
    sum is held, the charge is zero. The technical notes give the mechanics ("The bonus administration cost").
35. **Every contract that holds an *Überschussguthaben* carries 0,5 ‰ of that balance p.a. as *Verwaltungskosten*, on top of the other
    administration costs. This is a product decision of 2026-11-26, not a finding.** The *Überschussguthaben* is the accumulated surplus
    of the *Ansammlung* and the balance the model carries as `av_sur_pp`. The charge is one twelfth of 0,5 ‰ of it a month, not
    inflated, and it applies whatever the *Überschussverwendung* and whether the contract pays premium or is *beitragsfrei*. It is not a
    premium-based cost, so it does not enter the first-order premium equivalence and the premium is not raised by it; like the bonus
    charge of footnote 34 it is a cash-flow line only, and the reserves, the § 169 value and the balances are unchanged. Where no balance
    is held, the charge is zero. The technical notes give the mechanics ("The accumulated-surplus administration cost").
36. **An *Verwaltungskostenrückstellung* is drawn first for the *beitragsfreie* Vertrag's administration. This is a product
    decision of 2026-11-26, not a finding.** Where the model point carries a reserve for administration expenses per policy at
    the valuation date (`admin_res_pp_init` > 0), the *Verwaltungskosten* of a *beitragsfreier* Vertrag under footnote 33 are
    taken from that reserve, month by month, until it is used up; only the part beyond it is booked as expense. The reserve is
    not drawn for the premium-paying contract, nor for the bonus and surplus-balance charges of footnotes 34 and 35. The draw
    changes the expense line alone: no premium, reserve, § 169 value or surrender value moves. The base run carries `0,0` on every
    point, so the draw is inert there. The technical notes give the mechanics ("The paid-up administration cost").
37. **An additive *Risikozuschlag* raises the second-order death rate and the premium by `rating_add_permille` ‰ of the
    *Versicherungssumme* a year. This is a product decision of 2026-11-26, not a finding.** While the rating holds, the
    best-estimate death rate is raised by that rate, so the expected extra claims are that rate times the *Todesfallleistung*;
    the premium carries a surcharge of that rate times the *Versicherungssumme*, charged once a year in the first month of each
    premium-paying policy year, pro rata to the months of that year in which the rating holds, not loaded by the
    *Ratenzahlungszuschlag*. The surcharge is not part of the first-order premium
    equivalence and the premium of a new contract is not raised by it; the reserves, the § 169 value and the surrender value
    are unchanged, the first-order tariff rates not being raised. The rating ends after policy month `rating_end_m`, where 0
    means never; a premium year in which it ends part way is surcharged for its rated months only. Zero on every shipped point. The multiplier `rating_factor` of footnote 14 and the age shift of footnote 38 end with
    the rating as well, under the rule of footnote 38. The technical notes give the mechanics ("The additive Risikozuschlag").
38. **A substandard risk is priced, reserved and projected at an older age, the attained age plus `rating_age_shift` years.
    This is a product decision of 2026-11-26, not a finding.** The death rates of the life are read at that age in the
    first-order tariff rate, which prices and reserves, and in the best estimate, which drives the decrements and claims.
    The premium follows by the premium equivalence, so a rated contract pays more; no separate surcharge is added. The
    reserves, the § 169 value and the surrender value follow the tariff's rates and so carry the shift while the rating holds.
    **End of the rating** (task befristeter Risikozuschlag, a product decision): where `rating_end_m` is greater than 0, all
    Risikozuschläge of the contract end after policy month `rating_end_m`. From then on the multiplier `rating_factor` reads
    1, the age shift reads 0 and the additive rate `rating_add_permille` reads 0 in the reserves, the § 169 value, the
    surrender value and the best estimate. The premium is not recalculated: the premium struck at issue on the rated factor
    and shift stays as it is, and the premium's own surcharge of footnote 37 ends as it did before. Where `rating_end_m` is 0
    (never ending) nothing changes. Zero on every shipped point but one, point 18 (3 years).
    The technical notes give the mechanics ("The end of the Risikozuschlaege").
39. **For generations 1994 to 2007 the *Stornoabzug* is 10 ‰ of the *riskierte Kapital*, not a percentage of the
    *Deckungskapital*. This is a product decision of 2026-11-26, not a finding.** The *riskierte Kapital* is the
    *Versicherungssumme* less the *Deckungskapital* standing at the surrender date, floored at zero, the *Deckungskapital*
    being the reserve on the tariff's own basis (`res`) at that date, the date the guaranteed value stands at. The
    deduction is that 10 ‰ in euros, taken from the guaranteed value and floored at zero, so the *Überschussguthaben* passes
    through undeducted as before. The rate is `stornoabzug_risk_rate` = 0,0100 in `param_keyed.csv` for the generations
    1994, 2000, 2002, 2004, 2005, 2006 and 2007 of the list; every other generation keeps the percentage schedule of the
    lapse table. The § 169 Abs. 5 VVG conditions of the Stornoabzug in the Termination section apply unchanged. The technical
    notes give the mechanics ("The Stornoabzug on the risk capital").
40. **For generations 1942, 1967 and 1987 the *Stornoabzug* is 2 % of the *noch ausstehende Beiträge*, not a percentage of the
    *Deckungskapital*. This is a product decision of 2026-11-26, not a finding.** The *noch ausstehende Beiträge* are the
    premium instalments still to fall due after the month of surrender, that is the premiums of the years and instalments
    left in the *Beitragszahlungsdauer* and not yet collected, before any *Beitragsverrechnung* offset; a contract that is
    *beitragsfrei* has none outstanding, so its deduction is zero. The deduction is 2 % of that sum in euros, taken from the
    guaranteed value and floored at zero, so the *Überschussguthaben* passes through undeducted as before. The rate is
    `stornoabzug_prem_rate` = 0,0200 in `param_keyed.csv` for the generations 1942, 1967 and 1987; every other generation keeps
    the percentage schedule of the lapse table, and the generations 1994 to 2007 keep footnote 39. The § 169 Abs. 5 VVG
    conditions of the Stornoabzug in the Termination section apply unchanged. The technical notes give the mechanics ("The
    Stornoabzug on the outstanding premiums").
41. **For the tariff `sterbegeld` the *Stornoabzug* is a fixed 50 euro per policy, not a percentage of the
    *Deckungskapital*. This is a product decision of 2026-11-26, not a finding.** The deduction is 50 € per policy,
    taken from the guaranteed value at the end of the month of surrender and floored at zero, so the
    *Überschussguthaben* passes through undeducted as before. It holds in every generation of the tariff and
    replaces the percentage schedule of the lapse table, footnote 39 and footnote 40 for it. It is flat: it is not
    inflated and it is not a band of the policy year, so it does not step on the anniversary. The rate is the
    item `stornoabzug_fix_pp` = 50,0 in `param_keyed.csv` on the row of the tariff `sterbegeld` (all generations),
    where `param_tariff_type.csv` holds 0. The § 169 Abs. 5 VVG conditions of the Stornoabzug in the Termination
    section apply unchanged. The comparison of carrier schedules in this file records one carrier at 50 € plus
    0,15 % of premiums paid times the years remaining; the flat 50 € is this model's decision and not that
    schedule. Open for the owner: the introduction excludes the separate *Sterbegeldversicherung* from the library,
    and this tariff value of the endowment class does not reopen that exclusion, but it is a tariff of the product
    class in `schema_values.csv`. The technical notes give the mechanics ("The fixed Stornoabzug of the tariff
    sterbegeld").
42. **A contract that is already *beitragsfrei* at the valuation date carries its own paid-up sum as the
    *beitragsfreie Versicherungssumme*. This is a product decision of 2026-11-26, not a finding.** Where the contract
    is paid-up at the valuation date and the model point's `paid_up_si_init` is above 0, that amount is the sum
    insured of the paid-up contract, for the death sum, the maturity sum and the reserve; it is not re-derived from
    the *Freistellungstermin*, which for such a contract lies before the projection. The minimum test of
    *Mindestversicherungsleistung* is not run again on it, since the minimum was met when the sum was bought. A
    contract paid-up at the valuation date without a paid-up sum (`paid_up_si_init` = 0) keeps the earlier rule: it is
    paid-up only through an election in the projection. No shipped model point is paid-up at the valuation date. The
    technical notes give the mechanics ("The paid-up sum of a contract paid-up at the valuation date").
43. **A *Beitragsfreistellung* may be partial: only a share of the contract is made paid-up. This is a product decision of
    2026-11-26, not a finding.** Where the model point's `bfz_share` is below 1 and the election is made (`pup_m`), the share
    `bfz_share` of the contract becomes *beitragsfrei* from the election on, its *beitragsfreie Versicherungssumme* being
    that share of the paid-up sum the whole contract would buy. The rest of the contract, the remaining share, continues to
    be *beitragspflichtig* on its own with its premium and its *Versicherungssumme* in the same proportion, so the two parts
    together are the contract as it was. Premiums, the premium-based costs and the renewal commission follow the premium-paying
    part; the reserve and the sum insured of the benefits are the two parts added; the paid-up administration of footnote 33
    is charged on the paid-up part's reserve alone. The *Mindestversicherungsleistung* of footnote 22 is tested on the paid-up
    sum actually bought, the share times the whole contract's paid-up sum, and where that falls short the whole election
    becomes a surrender, as a whole *Beitragsfreistellung* does. No source states a partial election's minimum or its
    arithmetic; the rule is **[std]**. The basic surplus, the risk surplus and the death floor of footnotes 26 to 28 are
    credited on the premium-paying part only, and the terminal bonus of generations 1942, 1967 and 1987 keeps the contractual
    sum as its base, as after a whole election. A partial election at or before the valuation date is not supported. No
    shipped model point carries a share below 1 with an election: point 21 carries 0.5 with `pup_m` 0. The technical notes
    give the mechanics ("The partial Beitragsfreistellung").
44. **The premium arrears (*Beitragsrückstand*) are set off against the benefit of every exit and of the paid-up
    contract. This is a product decision of 2026-11-26, not a finding.** The model point's `arrears_pp_init` is the
    premium owed per policy at the valuation date; the instalments that accrue in the frame (footnote 45) are added to it.
    The total is deducted, in euros and floored at zero, from the *Rückkaufswert*
    on a surrender (the deduction is in the payable value, after the *Stornoabzug* and the open acquisition cost), from the
    death benefit (the *Todesfallleistung* including the surplus balances; on the suicide share the *Rückkaufswert* is taken net of it
    as well, since it is the same surrender value), and from the *Ablauf*. On a *Beitragsfreistellung* the arrears are set
    off against the *beitragsfreie Leistung*: the paid-up contract's benefits are paid net of them at their own exit, so the
    election itself carries no payment and the paid-up sum is not reduced, which keeps the § 169 purchase of the paid-up
    sum and the reserve unchanged. Each contract pays the arrears once, since every exit ends the contract. The rule is **[std]**:
    no source states how arrears are set off against each benefit, and § 38 VVG, which would govern the premium default,
    has not been researched (gap 20). Neutral points carry 0. The technical notes give the mechanics ("The premium arrears").
45. **Premium default (*Zahlungsverzug*) within the projection. This is a product decision of 2026-11-26, not a finding.**
    A contract whose `prem_status` is `arrears` pays no premium while it is in arrears. Two months after the valuation date
    (the item `arrears_m_to_paid_up` of `param_tariff_type.csv`, 2) it becomes *beitragsfrei*. For a contract of the
    layer `direct` the period is three months, not two (decision of 2026-11-27, the item `arrears_m_to_paid_up_direct`, 3;
    the model point's `layer` decides which item is read). The instalments that fall
    due in those months are not collected; they accrue as arrears on top of the valuation-date `arrears_pp_init`, and
    the total is set off against the benefits of footnote 44 at the exit, so an exit in the arrears months pays only what
    had accrued by then and the *Ablauf* pays the whole. The paid-up contract is read as electing at the end of the policy
    year its two months fall in: its paid-up sum is the § 169 value of that year's end bought at the paid-up price, and it
    is the same paid-up contract as a *Beitragsfreistellung* at that date, failing the minimum sum as one does (footnote 42
    and the *Mindestversicherungsleistung*). No shipped model point is in arrears. The rule is **[std]**: the product
    spec states no rule for the default, § 38 VVG has not been researched (gap 20), and the two months, and the three of layer `direct`, are a Setzung. The
    technical notes give the mechanics ("Zahlungsverzug").
46. **Reinstatement (*Wiederinkraftsetzung*) of a *beitragsfreie* contract. This is a product decision of 2026-11-26, not a
    finding.** From the policy month `reinstate_m` (counted from 1, as `pup_m` is) a contract that is *beitragsfrei* by its raw
    state pays premium again, and is insured again for the original *Versicherungssumme*: the *beitragsfreie Versicherungssumme*
    of the paid-up contract is given up. The reinstatement takes effect at the first anniversary at or after that month, so the
    annual layer never switches a contract mid-year. The new premium is struck from the *Deckungskapital* the contract already
    holds: its reserve at the anniversary is the paid-up reserve, and the net premium is the one that carries that reserve over the
    remaining *Beitragszahlungsdauer* to the original *Versicherungssumme* and the *Ablauf*. The gross premium is that net premium
    loaded by the loading factor of the original premium. No acquisition cost, no *Zillmerung* and no makler surcharge is charged
    on the reinstatement, so the reinstated *Deckungskapital* and the *Rückkaufswert* are not zillmered. The *Beitragszahlungsdauer*
    is not extended by it, so a reinstatement at or after its end is no reinstatement. The rule is **[std]**: no source states a
    reinstatement right or its premium, and the timing rounding is a convention of the annual grid. No shipped model point
    reinstates: point 21 carries `reinstate_m` = 133 on a contract with no election, which is paying in the frame and inert. The
    technical notes give the mechanics ("The reinstatement").
47. **Premium deferral (*Stundung*) within the projection. This is a product decision of 2026-11-26, not a finding.** A
    contract whose `prem_status` is `deferred` pays no premium for `deferral_m_left` months from the valuation date (the
    model point's column, counted in months); from then on it is premium-paying again. The instalments that fall due in
    those months are not collected. They are carried to a deferred stock that starts at the valuation-date `deferred_prem_pp_init`
    and is kept on the books. If `deferral_interest` is 1 the stock bears interest at the *Rechnungszins* of the reserve basis,
    compounded monthly, in every month of the frame, also on the opening stock; if 0 it bears none. The stock is repaid in
    `deferral_instalments_left` monthly instalments on top of the premium, starting after the deferral (at the valuation month where
    the contract is not deferred); a count of 0 repays it in one amount. The repayment is collected in the months the premium is
    paid and the premium term has not run out; a month without premium does not pay it, and the rest stays owed. Each instalment
    is an equal share of what still stands, so the last one clears the stock. Whatever the stock still stands at an exit (surrender,
    death or *Ablauf*) is set off against the benefit, as the premium arrears are (footnote 44). The reserves still credit
    the Zillmer premium of a deferred year, since the premium is owed and only its collection is postponed. Neutral points
    carry `deferred_prem_pp_init` 0.0, `deferral_m_left` 0, `deferral_interest` 0 and `deferral_instalments_left` 0, and no shipped
    point is deferred. The rule is **[std]**: no source states the deferral's length, its interest or its repayment. The technical
    notes give the mechanics ("The premium deferral (*Stundung*)").
48. **Premium pause (*Beitragspause*) with a reduced benefit within the projection. This is a product decision of 2026-11-26, not a finding.**
    A contract whose `prem_status` is `paused` and whose `pause_effect` is `benefit` pays no premium for `pause_m_left` months from
    the valuation date (the model point's column, counted in months). The instalments that fall due in those months are not collected,
    and nothing is repaid afterwards: the contract stays premium-paying, and from the end of the pause the premium is the same as
    before. The sum insured falls by the share of the premium annuity that the pause removes, so that premium and benefit are
    equivalent again after the pause: the sum is multiplied by the premium annuity that remains over the whole one (the first-order
    basis of the premium). The reduced sum applies to the death, maturity and surrender benefits, the surplus of the flat rates and the
    reserves, and the reserves credit no premium for a pause year. `pause_effect` `term` is built as footnote 48a. A pause with another
    `pause_effect` (`fund`, `premium`, `guarantee_new_basis`, `guarantee_unchanged`) is not built and raises an error. Neutral points carry `pause_m_left` 0 and
    `pause_effect` `benefit`, and no shipped point is paused. The rule is **[std]**: no source states the pause's length, its
    effect on the sum or the repayment. The technical notes give the mechanics ("The premium pause (*Beitragspause*)").
48a. **Premium pause with a longer term (`pause_effect` `term`). This is a product decision of 2026-11-26, not a finding.**
    A contract whose `prem_status` is `paused` and whose `pause_effect` is `term` pays no premium for `pause_m_left` months from the valuation
    date, as under footnote 48, counted within the cap of footnote 50 (the pause the frame runs). Nothing is repaid and the sum insured does not
    change. Instead the policy term (*Versicherungsdauer*) and the premium term (*Beitragsdauer*) are each longer by the months of the pause, so
    the *Ablauf* moves back by them, the premiums resume when the pause ends and run to the extended end of the premium term. The months not paid are lost premium: the
    reserve credits no premium for them and carries the premium that is still paid, and the premium annuity of the reserve is the one of the
    extended term less those months. Months beyond the cap of footnote 50 are a *Beitragsfreistellung* and do not extend the term. A premium
    the model point states (`prem_gross_level_pp` or `prem_current_pp`) is kept; where the premium is derived by the equivalence, it is struck on
    the extended term, as the equivalence strikes it on every term of the point. The rule is **[std]**: no source states how a pause of a term
    policy is lengthened, nor whether the premium is recalculated. Neutral points carry `pause_effect` `benefit`, so nothing changes there. The
    technical notes give the mechanics ("The premium pause with a longer term (`pause_effect` `term`)").
49. **Premium pause carried by the *Deckungskapital* (`pause_effect` `reserve`). This is a product decision of 2026-11-26, not a finding.**
    A contract whose `prem_status` is `paused` and whose `pause_effect` is `reserve` pays no premium for `pause_m_left` months from the
    valuation date, as under footnote 48. The sum insured and the term are unchanged. The net premium stays credited to the reserve, as in
    a premium-paying year, while the loadings of the instalments not collected, the part of the annual charge above the net premium, are
    drawn from the *Deckungskapital* instead. Each draw is accrued at the monthly rate of the *Rechnungszins* to the end of the projection.
    That accumulated amount, the *Fehlbetrag*, is what is missing at the end: the *Erlebensfallleistung* falls by it, and the reserves carry
    its present value, so the reserve reaches the maturity at the reduced payment. The death benefit and the *Rückkaufswert* are not reduced
    by the deficit as such; the surrender value follows the reserve. The rule is **[std]**: no source states the draw's basis, the rate it
    accrues at, or the treatment of the deficit on death and surrender. The technical notes give the mechanics ("The premium pause
    carried by the *Deckungskapital*"). Footnote 48 (`benefit`) is unchanged; other `pause_effect` values raise an error where a pause runs.
50. **Grenze der Pause: a premium pause uses at most 24 months in all, the months beyond are a Beitragsfreistellung. This is a product decision of 2026-11-26, not a finding.**
    A contract may use at most 24 months of premium pause (footnotes 48 and 49) in all, the item `pause_max_m` of `param_tariff_type.csv`.
    The months used before the valuation date (`pause_m_used_init`) count against it, and the pause the frame runs is the requested
    `pause_m_left` up to what the cap leaves. The months beyond the cap, `pause_m_used_init` plus `pause_m_left` above 24, are not a pause:
    from the cap on the contract is *beitragsfrei* (a *Beitragsfreistellung*, the same state as an election under § 165 VVG, with the
    paid-up sum bought from the § 169 value and subject to the Mindestversicherungsleistung), and it stays so for the rest of the term
    unless it is reinstated (footnote 46). Where the months used already reach 24 the whole request is such an excess. The rule is
    **[std]**: no source states a maximum length of a premium pause. The technical notes give the mechanics ("The cap on the premium pause").
51. **Policendarlehen (*Beleihung*): interest is paid on the loan, and the loan is set off against the benefits. This is a product decision of 2026-11-26, not a finding.**
    The contract may carry a policy loan of `loan_pp_init` euros per policy, the model point's column, at the interest rate `loan_rate` a year. The loan stands at that amount from the valuation date. The customer pays the interest in advance at the start of each policy year, `loan_pp_init` times `loan_rate`, and it falls due whatever the premium state of the contract. The interest is income of the insurer: it is published as the result column `loan_cf` and enters the net cash flow beside the premium. The loan is not repaid in the frame. An exit sets the loan standing at that month against its benefit: the *Rückkaufswert* (footnote 44 for the other deductions), the death benefit including on the suicide share, and the *Ablauf*. The deduction is floored at zero, so a loan above the benefit is not paid out by the insurer, and nothing further is recovered. Neutral points carry 0. The rule is **[std]**: no located German endowment wording states the interest due date, the rule for a loan above the benefit, or a maximum loan. The technical notes give the mechanics ("The policy loan").
52. **Beitragsdepot (premium deposit): the premiums are paid out of a deposit while it reaches, the deposit earns 1,0 % a year, and the rest is paid with the benefit. This is a product decision of 2026-11-26, not a finding.**
    The contract may carry a premium deposit of `prem_deposit_pp_init` euros per policy, the model point's column, at the valuation date. While the deposit reaches, each premium instalment falls due and is paid out of the deposit instead of being collected from the customer; where the deposit runs short, the rest of the instalment is collected in cash. The deposit earns interest at 1,0 % a year (`deposit_rate`, `param_tariff_type.csv`), credited monthly to the balance and not paid out before an exit. At an exit (death, surrender or the *Ablauf*) the balance standing then is paid with the benefit, and the premium arrears, the deferred premiums and the policy loan of footnotes 44, 47 and 51 are set off against the total, floored at zero. The deposit is outside the surrender gate of generations 1942, 1967 and 1987 and outside the *Stornoabzug*, which act on the guaranteed value only. Neutral points carry 0; point 20 carries 1500. The rule is **[std]**: no located German wording states the treatment of a deposit that runs short, or of a deposit on a gated surrender. The technical notes give the mechanics ("The premium deposit (*Beitragsdepot*)").
53. **Gesetzter Beitrag (stated premium): a premium the contract states is the *Bruttobeitrag* in place of the premium the equivalence derives. This is a product decision of 2026-11-27, not a finding.**
    A contract may state its own premium per policy and year. Where the model point's column `prem_gross_level_pp` is above zero, that is the *Bruttobeitrag*; otherwise the column `prem_current_pp`, the premium of a year as currently paid, is, where it is above zero. The stated premium is taken as it stands: the *Risikozuschlag* and the reduction of a woman of generation 1967 do not apply to it again, and the equivalence is not asserted for such a contract. Where neither column is above zero, the premium is derived by the equivalence as before. Neutral points carry 0 in both columns, so no shipped contract changes. The rule is **[std]**: no source states how a stated premium is to be read when it differs from the equivalence. The technical notes give the mechanics ("The stated premium").
54. **Aufgelaufene Beitragssumme (premiums paid to date): the premiums paid per policy are carried through the projection from the valuation date. This is a product decision of 2026-11-27, not a finding.**
    The premiums paid per policy start at the model point's column `prem_cum_pp_init`, and every premium settled in the frame adds to them: the instalment falls due and is paid, in cash or out of the premium deposit (footnote 52), and the repayment of deferred premiums (footnote 47) is paid with it. An instalment owed in arrears (footnote 45) or deferred is not paid and is not counted; a *Beitragsverrechnung* offset is a policyholder rebate and is not a payment, so the amount counted is the premium net of it. Nothing is set off against the sum and no benefit reads it. The sum is per policy and is not weighted by the number in force. The rule is **[std]**: no located source gives a premium-paid-to-date base for an endowment. The composite carries no premium refund, so the sum has no benefit base in this product and is published as a state of the contract. The technical notes give the mechanics ("The aufgelaufene Beitragssumme").
55. **Sondervereinbarung `sonder_a`: no *Stornoabzug* on a surrender. This is a product decision of 2026-11-27, not a finding.**
    A contract may carry an individually agreed special term, the model point's column `special_terms_id`. The key `sonder_a` waives
    the *Stornoabzug* on a surrender (*Rückkauf*): the *Rückkaufswert* is the § 169 value without any deduction, whether it would
    have been the percentage of the *Deckungskapital*, the 10 ‰ of the *riskierte Kapital* of generations 1994 to 2007, the 2 % of
    the premiums outstanding of generations 1942, 1967 and 1987, or the fixed 50 euro of the tariff `sterbegeld` (footnotes 39 to 41).
    The waiver reaches the suicide leg, which is the same surrender value (§ 161 VVG), and the paid-up benefit's surrender leg. It
    does not waive the surrender gate of footnote 24, the premium deposit, the premium arrears, the policy loan, or the open
    acquisition cost of footnote 32, which is not a *Stornoabzug* in this product's terms and stays open for legal review.
    The key `none` is every other contract, and `sonder_b` is the goodwill credit of footnote 56. Points 15 and 24 carry `sonder_a`.
    The rule is **[std]**: a special term of this kind is an individual agreement, and no located source states what such an agreement
    usually contains or what the *angemessen* test would say of a waiver. The technical notes give the mechanics ("The special terms
    (Sondervereinbarung `sonder_a`)").
56. **Sondervereinbarung `sonder_b`: a Kulanzgutschrift at the *Ablauf*. This is a product decision of 2026-11-27, not a finding.**
    A contract may carry the individually agreed special term `sonder_b` in the model point's column `special_terms_id`. It grants a
    *Kulanzgutschrift* (goodwill credit) of 1 % of the *Versicherungssumme* per policy, paid with the *Ablauf* on top of the
    *Erlebensfallleistung*, the surplus balances and the *Bewertungsreserven* share. The sum is the sum insured of the policy year of the
    maturity (`sum_insured_pp`, so a *Beitragsfreistellung* credits its reduced sum), not the surplus-including payment. The credit is in
    the maturity benefit before the set-off, so the premium arrears, the deferred premiums and the policy loan are set off against it
    together with the rest, floored at zero, as footnotes 44, 47, 51 and 52 do for the *Ablauf*. It is paid at the *Ablauf* only, not on
    death or surrender, does not enter the *Rückkaufswert* or the reserves, and is not a term of the premium: the premium is the same as
    without it. The rate is the item `special_terms_kulanz_rate` of `param_tariff_type.csv`. The key `sonder_a` waives the *Stornoabzug*
    (footnote 55) and is not this term; `none` is every other contract. No shipped point carries `sonder_b`. The rule is **[std]**: no
    located source states what such a goodwill credit usually amounts to, whether it is measured on the sum insured or on the total
    payment, or whether it is set off. The technical notes give the mechanics ("The special terms (Sondervereinbarung `sonder_b`)").

57. **The manual correction of the opening *Deckungskapital* is a product decision of 2026-11-27, not a finding.** A contract may
    carry a correction of its *Deckungskapital* at the valuation date in the model point's column `manual_adj_pp_init`, in euros per
    policy; it may be negative, a downward correction. The amount is added to the *Deckungskapital* at the valuation and carried in
    it from there on the *Rechnungszins* and the first-order mortality, released to the survivors as the reserve itself is, so the
    reserve at every later date includes it. It is not a benefit of its own: it is not in the *Rückkaufswert*, the § 169 value, the
    surrender floor or the paid-up sum, and it is not paid at an exit. It reaches the policyholder through the surplus only, because the
    *Deckungskapital* is the base of the declared surplus ("Überschussbeteiligung — the entitlement, the base and the timing"). The
    residue the amount leaves at the end of the term is not paid either. No source establishes which opening value a manual correction
    corrects, or whether it is tied to a special term; this decision reads it as the reserve, and the column carries no special term.
    A non-zero correction needs the valuation on an anniversary. Points 20 and 24 carry `-50.0` in the shipped table, both valued on
    an anniversary, so the correction is live on them; the table is not changed here. The rule is **[std]**. The technical notes give
    the mechanics ("The manual correction of the opening reserve").
58. **The *Stückkosten* are charged once per contract, not per slice. This is a product decision of 2026-11-27, not a finding.** The 300 EUR
    acquisition expense at issue and the 45 EUR maintenance expense per policy p.a. are *Stückkosten*. On a contract of several slices (a
    *Scheibe* of the contract, `slice_no`) only the slice with `slice_no` = 1 carries them; the other slices carry no *Stückkosten*. The
    administration that a slice carries on its own balance (the *beitragsfreie* Vertrag, the bonus sum, the *Überschussguthaben*) and the
    120 EUR claim expense per claim are not *Stückkosten* and are unchanged. The premium does not change, since the *Stückkosten* are not in
    the equivalence. Every shipped point is slice 1 except the schema points 16 and 24, which are slice 2 and so carry no *Stückkosten*; their
    values therefore no longer equal those of the points they descend from. That is open, pending the `CARRIED_COLUMNS` and the schema-point
    change ("The per-contract Stückkosten"). On a group tariff (`tariff_tier` = `kollektiv`) both amounts are one half, 150 EUR and 22,50 EUR (footnote 85). The rule is **[std]**.
59. **An increase is priced on the basis the contract states for it.** An increase of the contract (*Dynamik*, *Zuzahlung*, *Nachversicherung*, any slice that is not the *Stammscheibe*) with `increment_basis` `current` is priced on the basis of **generation 2025**, whatever generation the contract was concluded under; with `inception` it is priced on the basis of the contract as concluded, the generation the *Stammscheibe* states. The Stammscheibe itself keeps its own generation. This is a task decision, not a finding, and it is **[std]**. The product has no formula of an increase yet, so no value of any shipped point moves; the generation of an increase is the cell `increase_generation()`, and the increase's own formulas will read it (technical-notes.md, "The basis of an increase"). The column `increment_basis` is not in `CARRIED_COLUMNS` of `tests/helpers.py` for this product; that is open.
60. **A *Zuzahlung* may buy out future premium instead of raising the benefit. This is a task decision of 2026-11-27, not a finding.** With `topup_effect` `prem_buyout` the top-up `topup_amount` per policy is paid in the month `topup_m`, which must open a policy year (`topup_m` - 1 a multiple of 12). It reduces the *Bruttobeitrag* from that policy year to the end of the *Beitragszahlungsdauer* by the amount whose present value on the first-order premium basis equals the top-up. The *Versicherungssumme*, the *Ablauf* and the term are unchanged. The top-up is collected with the premium and counts in the *aufgelaufene Beitragssumme*; it bears no renewal commission, since that is struck on the charged instalment. It adds to the *Deckungskapital* at its policy year, so the reserve, the § 169 value and the surplus base carry it from the top-up on, and the reduced premium is struck so that the reserve at every later date is the original reserve plus the top-up's own accumulation. The *Beitragssumme* of the equivalence, the acquisition cost and the *Zillmerung* stay those of the contract as issued. Not built, and each raises a `ValueError`: a top-up after the premium term, before the valuation date, or with a *Beitragsfreistellung*, a reinstatement or a premium pause on the contract. Every other `topup_effect` is not paid by this product, as before. No shipped point carries `prem_buyout`; points 21 and 24 carry `fund` with 5000 EUR in month 61, which this product does not pay. The rule is **[std]**. The technical notes give the mechanics ("The top-up that buys out premium").
61. **Grenze der Nachversicherung: all guaranteed insurability increases together reach at most the original sum insured. This is a task decision of 2026-11-27, not a finding.** The increases already taken, `nv_sum_used_init` of the model point, count against the *Versicherungssumme* at issue, which is the sum insured `sum_assured()`. A requested increase `nv_sum` is granted only up to what the cap leaves, `sum_assured()` less `nv_sum_used_init`, never below zero; the part beyond it is not granted and does not enter the sum insured. The cap is the original sum, 100 %, and no item of `param_tariff_type.csv` states it. The product has no formula of an increase yet, so no value of any shipped point moves and no benefit or premium reads the cap; the cells `nv_sum_cap()`, `nv_sum_run()` and `nv_sum_excess()` and the check `check_nv_sum_cap()` state the rule for the increase's own formula, which will read the granted part. The rule is **[std]**: no source states the limit of guaranteed increases in this product's terms. The technical notes give the mechanics ("The cap on the guaranteed insurability increases (*Grenze der Nachversicherung*)").
62. **Abrufphase: from the policy month `call_from_m` the contract may be called without a *Stornoabzug*, at the value accrued so far. This is a task decision of 2026-11-27, not a finding.** From the policy month `call_from_m` of the model point (counted from 1; 0 = never) each policy year one fifth of the contracts still in force, `call_rate_pa` = 0,20 of `param_tariff_type.csv`, is called; the monthly share is the geometric twelfth of that rate, as the surrender's. A call pays the *Rückkaufswert* **without the *Stornoabzug*** and **with the *Schlussüberschussanteil* accrued so far** (the accrued term bonus in the share footnote 111 gives it, `term_bonus_paid_pp`, which is zero before the Wartezeit of a third of the term), together with the surplus balances; the § 169 value is the guaranteed leg at the last anniversary, as for the surrender. The premium deposit, the premium arrears, the deferred premiums and the policy loan are set off as at a surrender, and the open acquisition cost of footnote 32 is deducted as there, so the call waives the *Stornoabzug* and nothing else; the deduction is open for the same legal review. The surrender gate of footnote 24 applies to a call too. The surrender continues at its table rate in the call phase, and the two exits are taken together as one annual rate, `1 - (1 - w)(1 - c)`, so that a surrender and a call of the same policy year are one exit of the lapse decrement; a call is a claim for the 120 EUR claim expense as a surrender is. Calls are not made in the final policy year, as surrenders are not (the survivors mature). The phase is driven by `call_from_m` alone: the column `claim_status` = `call_phase` that points 20 and 24 carry is not read; that is open. Which shipped points carry a `call_from_m` that acts is not stated here: the table is not changed, and the values are the table's own. The column `call_from_m` is not in `CARRIED_COLUMNS` of `tests/helpers.py` for this product (not changed, as instructed), so a schema point does not take it from its point of descent; that is open. The rule is **[std]**: no German wording located states an *Abrufphase* for an endowment or its share. The technical notes give the mechanics ("The call phase (*Abrufphase*)").
63. **Verrentung bei Ablauf: a share of the *Ablaufleistung* is handed over as *Verrentungskapital* and not paid. This is a task decision of 2026-11-27, not a finding.** The model point's column `annuitize_share`, a number from 0 to 1 and 0 on every shipped point, is the share of the *Ablaufleistung* that is taken as an annuity instead of being paid; any other value is refused. The share is taken of the *Ablaufleistung* **after** the set-off of footnotes 44, 47, 49 and 51, so the premium arrears, the deferred premiums, the pause deficit and the policy loan are settled first whatever the form of the payout; the premium deposit balance and the *Kulanzgutschrift* of footnote 56 are part of the total and are shared as the rest is. The policyholder receives the remainder in cash, and the cash flow carries only that remainder as the *Ablauf* claim. The annuitised capital is handed over to an annuity and is not a claim of this projection: the annuity's payments and its reserve lie beyond the projection, which ends at the *Ablauf*, so the limit of the rule is that the liability the annuity creates is not in `net_cf`. No *Rentenfaktor* is applied, since none for an endowment was established, so the amount is the capital itself. The premium, the pricing equivalence and the reserves are unchanged, since no reserve reads the payout. With `annuitize_share` 0 the *Ablauf* is paid in full, as before. The rule is **[std]**: no located endowment wording sets out an annuitisation option, so the share is a per-point assumption. The technical notes give the mechanics ("The annuitisation at the Ablauf (*Verrentung*)").
64. **Wechsel der Zahlweise: from the policy month `change_m` the contract is paid in the frequency `prem_freq_next`, with its *Ratenzahlungszuschlag*. This is a task decision of 2026-11-27, not a finding.** The model point's `change_m` (counted from 1; 0 = never) and `prem_freq_next` (one of the frequencies of `prem_freq_table.csv`, or `-` for none) agree the change. Because the premium of a policy year is one annual amount charged in instalments from its first month, a change cannot take effect inside a year without a pro rata rule for the rest of it, and no source gives one. The change therefore takes effect at the first policy-year start at or after `change_m`, the policy month `12 k + 1`: a `change_m` of 1 or 13 is exact, and any other month is rounded **up** to the next policy year, so no premium is charged earlier than the agreed month. From that year on the instalment cycle, the instalment count and the *Ratenzahlungszuschlag* (`prem_freq_load_mth`) are those of `prem_freq_next`; the annual charge of the year carries the loading of its first month, and the premium is no longer the one of the model point's `prem_freq` from that year on. Under `unterjaehrig_form` `echt` the loading stays 1.000. A single premium has no change. A `change_m` that acts with `prem_freq_next` `-` raises a `ValueError`. Not decided, and left as it was: the gate of footnote 24 counts `surr_gate_prem_years() * instalments()` with the model point's frequency, and the change does not alter the premium equivalence, the acquisition cost or the *Beitragssumme* of the contract as issued. The rule is **[std]**: no source states the frequency change of an endowment in force. The technical notes give the mechanics ("The change of the Zahlweise (*Wechsel der Zahlweise*)").
65. **Barauszahlung: under `surplus_use` = `bar` the declared surplus of each policy year is paid out in cash, and no balance is kept. This is a task decision of 2026-11-27, not a finding.** The model point's `surplus_use` value `bar` pays the surplus declared for policy year k, `surplus_credit_pp(k)`, per policy in force, at the anniversary that closes the year (the month with `is_anniv`, the last month of the year). The payment is the core's partial payout `claims_partial`, a cash outflow of the statement beside the claims; it is not a claim, and it is not in any death, maturity or surrender benefit. Nothing accumulates: the *Überschussguthaben*, the bonus sum insured and the premium offset stay at zero, so the surplus carries no interest, no *Verwaltungskosten* on a balance and no share in the benefits on death or at the *Ablauf*, and a contract that lapses or dies in the year does not receive the surplus of that year. A contract with an opening balance (`av_sur_pp_init` not zero) is not a *Barauszahlung* contract, and the check `check_surplus_roll_fwd` fails on it. The reserve, the premium and the pricing equivalence do not move, since the declared surplus enters none of them and the payout only takes it out of the statement. The rule is **[std]**: no German carrier wording located states the cash form's timing, its base or whether a year's surplus is paid at the year's end or at the next one; the anniversary is the date on which the annual declaration is credited under the other systems too, so the timing follows the *Ansammlung* credit. The technical notes give the mechanics ("The cash payout of surplus (*Barauszahlung*)").
66. **Todesfallbonus: under `surplus_use` = `todesfallbonus` the declared surplus of each policy year grants a death benefit instead of a balance. This is a task decision of 2026-11-27, not a finding.** The model point's `surplus_use` value `todesfallbonus` replaces the *Überschussguthaben* by a *Todesfallbonus*: in each policy year whose declared surplus, `surplus_credit_pp(k)`, is positive, the death benefit is raised by `risk_bonus_pct` per cent of the *Versicherungssumme* (`sum_assured_pause()`), per policy, and the increase accumulates over the years without interest. Nothing is credited to a balance, so the *Überschussguthaben*, the bonus sum insured and the premium offset stay at zero, and the surplus carries no interest, no *Verwaltungskosten* on a balance and no share in the maturity benefit or in the surrender value. The *Todesfallbonus* is paid on death only, not at the *Ablauf* and not on surrender, and it is added before the 120 % floor of footnote 27, so it is credited against that floor as the other surplus balances are. A contract that dies in the year before its anniversary does not receive that year's grant. The model point's column `risk_bonus_pct` is the percentage; 0 on every shipped point, so no shipped point moves, and the model point table is not changed here. The grant is not a reserve and not in the premium equivalence, so it is not funded by the premium: the cost of the death benefit falls on the surplus, which the model does not cap against the declared amount. The rule is **[std]**: no German endowment wording located states a death bonus paid as a share of the sum insured; the corpus describes the *Todesfallbonus* for term insurance only (`products/risikolebensversicherung/product-spec.md`, the *Todesfallbonus* form). The technical notes give the mechanics ("The death bonus (*Todesfallbonus*)").
67. **Dauerabkürzung: under `surplus_use` = `dauerabkuerzung` the surplus accumulates as in the *verzinsliche Ansammlung*, and the contract falls due early once the *Deckungskapital* and the accumulated surplus together reach the *Versicherungssumme*. This is a task decision of 2026-11-27, not a finding.** At each anniversary, the close of policy year k, the gap is tested: the sum insured `sum_insured_pp(k)` less the *Deckungskapital* at that close (floored at zero) less the *Überschussguthaben* standing there. Where the gap is zero or less, the whole cohort in force falls due at that anniversary, and the *Ablauf* amount is paid per survivor: the sum insured, the surplus balances, the accrued *Schlussüberschussanteil*, the *Kulanzgutschrift* of footnote 56 and the *Beteiligung an den Bewertungsreserven* at its rate, less the set-offs of the month of exit (footnotes 44 and 47) and the pause deficit accrued to that month (footnote 49); the *Verrentung* share of footnote 63 applies to it too. The first such anniversary ends the contract: no premium falls due after it, and no later year is read for it. The test is not made in the final policy year, whose close is the *Ablauf* in any case, and not in a year in which a *Beitragsfreistellung* election fails the minimum-sum test of § 165 VVG, where that statutory surrender takes precedence. Both balances move only at an anniversary, so a month inside a year never triggers the rule. The exit is booked on the lapse decrement, the lapse rate being 1 in the anniversary month, so the cohort's exit is counted in `pols_lapse` and its amount in `claims(t, "LAPSE")`; the `MATURITY` claim stays the scheduled *Ablauf*. This is the booking the calls of footnote 62 use, and it is a presentation choice the model makes because the scheduled maturity is not an input of the rule. Surrender before the trigger is as in the *Ansammlung*. The rule is **[std]**: no German wording located states a *Dauerabkürzung* of an endowment, its threshold or its test date; the comparison of the sum with the reserve plus the accumulated surplus is the task's own. The technical notes give the mechanics ("The Dauerabkürzung").
68. **Anlage in Fondsanteilen: under `surplus_use` = `fonds` the declared surplus of each policy year buys fund units, and the holding grows at 4 % a year. This is a task decision of 2026-11-27, not a finding.** The model point's `surplus_use` value `fonds` invests the surplus in units instead of crediting a balance at a declared rate. The holding opens at the *Bestand*, `surplus_units_init` units times `unit_price_init` (the model point's columns, 0 units on every shipped point). The unit price is `unit_price_init` at the start of the projection and grows at `fund_growth_rate` = 0,04 a year; the surplus `surplus_credit_pp(k)` of policy year k buys units at the price of the following year, so the holding grows at the fund rate over the year and the year's surplus is added at its close, as in the *verzinsliche Ansammlung* with 4 % in place of the *Ansammlungszins*. The holding is an *Überschussguthaben*: it is paid with the benefit on death, at the *Ablauf* and on surrender, and it carries the *Verwaltungskosten auf das Ansammlungsguthaben* of footnote 35. Premium, reserves and pricing equivalence are unchanged. The growth is a fixed rate of the holding, not a market return on units, so no price risk, no fund charge and no switching are modelled. The opening balance `av_sur_pp_init` must be zero under `fonds`. No shipped point carries `fonds`. The rule is **[std]**: no German endowment wording located states a fund for the surplus of an endowment, and no source gives a growth rate for one; the 4 % is the task's figure. The technical notes give the mechanics ("The Anlage in Fondsanteilen").
69. **Erlebensfallbonus: under `surplus_use` = `erlebensbonus` the declared surplus accumulates, but the death benefit does not carry it. This is a task decision of 2026-11-27, not a finding.** The model point's `surplus_use` value `erlebensbonus` credits the surplus of each policy year to the *Überschussguthaben* exactly as the *verzinsliche Ansammlung* does (`ans_rate`), and the balance is paid at the *Ablauf* with the guaranteed *Versicherungssumme*. On a death the balance is not paid: the death benefit is the guaranteed *Todesfallleistung* (`sum_insured × death_ratio`) and the 120 % floor of footnote 27 where it applies, with no *Todesfallbonus* of footnote 66, which only `todesfallbonus` grants. The *Schlussüberschussanteil* and the bonus sum insured are excluded from the death benefit as well, since both are surplus; the *Schlussüberschussanteil* stays in the *Ablaufleistung*. The closest wording in the corpus is the *Gewinnsystem BE* of source [S7], which "vor allem die Leistung Ihrer Versicherung im Erlebensfall verstärkt" [S7]; it names no death-benefit rule, so the split is the task's own reading of it. Surrender is **not** changed by this decision: the *Rückkaufswert* pays the *Überschussguthaben* as under `ansammlung` (the *Überschussanteile* on surrender of the "Termination and values" table), because the accumulated surplus is part of the § 169 VVG surrender value. A reading that also drops the balance on surrender is a legal review, not a model choice made here. Premium, reserves and the pricing equivalence are unchanged, since the declared surplus enters none of them; the balance carries the *Verwaltungskosten auf das Ansammlungsguthaben* of footnote 35 as under `ansammlung`. No shipped point carries `erlebensbonus`, so no shipped point moves. The rule is **[std]**: no German endowment source located states the death-benefit rule of this system or its surrender treatment. The technical notes give the mechanics ("The Erlebensfallbonus (`surplus_use` = `erlebensbonus`)").
70. **Bonus mit eigenen Grundlagen: the bonus sum is priced on the basis of generation 2025, is itself entitled to surplus, and has its own reserve. This is a task decision of 2026-11-27, not a finding.** The bonus sum insured `Z(k)`, which the *Bonussystem* buys out of surplus, is priced by `bonus_pu_single_prem(k)`: the first-order single premium of one unit of paid-up cover on the basis of generation 2025 whatever generation the contract was concluded under, with the 2025 *Höchstrechnungszins* of 1,00 % (`deckrv_table.csv`, generation 2025) as its interest, the unisex blend of the tariff table (smoker table from generation 2008 on, no female discount), and the *Risikozuschlag* on the death leg. The bonus sum has its **own reserve** `BR(k)`: it opens at the column `bonus_res_pp_init` at the valuation date, and accrues at the bonus interest 1,00 % a year with no premium, decrement or death benefit charged to it. The surplus base of the declaration, `surplus_base_pp(k)`, is the closing guaranteed reserve **plus** this closing own reserve, so the bonus sum is entitled to the declared rate on its own reserve, and so is the *Schlussüberschussanteil* accrued on that base. The surplus declared is then applied by the contract's *Überschussverwendung* as all surplus is; the own reserve carries no balance of its own. The benefits, the premium and the pricing equivalence are unchanged except through the surplus base. Every shipped point has `bonus_res_pp_init` = 0 except schema point 19 (400 EUR), which the schema tests hold to its point of descent; that point now moves. The rule is **[std]**: no German endowment wording located states the basis of a bonus sum or the share of a bonus reserve in surplus. The technical notes give the mechanics ("Bonus mit eigenen Grundlagen").
71. **Wechsel der Überschussverwendung: from the policy month `surplus_switch_m` the surplus is used as `surplus_use_next`; the balance accumulated before stays in its old form. This is a task decision of 2026-11-27, not a finding.** The model point's `surplus_use` is the use in force until the switch; `surplus_switch_m` is the policy month from which `surplus_use_next` applies, 0 for never, and `surplus_use_next` is read only where the switch acts, that is set and after the valuation date (a past switch is without effect and the model point states the use in force). The declaration of each policy year is made at its closing anniversary, so the policy year that contains the switch month, and every later one, declares under `surplus_use_next`, and the years before it under `surplus_use`. Within a year the switch is not split, as the declaration is annual. Every gate of a use reads the use of the year that declares the surplus it gates, so the bonus sum, the premium offset, the *Barauszahlung*, the *Todesfallbonus* and the *Dauerabkürzung* test follow the same year. The balance is held in two pools: the **old pool** keeps the form it accumulated in, grows at that form's rate (`ans_rate`, or the fund's `fund_growth_rate` under `fonds`) and receives no further credit after the switch, so an old `fonds` holding stays in units; the **new pool** opens at zero at the switch and takes the credits of the years under `surplus_use_next` at that form's rate. The death benefit leaves out a pool of the form `erlebensbonus` (footnote 69) and pays the others; the bonus sum insured and the *Schlussüberschussanteil* are left out in a year whose use is `erlebensbonus`. Surrender, the *Ablauf* and the *Dauerabkürzung* gap read the sum of both pools. Premium, reserves and the pricing equivalence are unchanged. The model point's `surplus_use_next` and `surplus_switch_m` are neutral (`-` and 0) on every shipped point except two rows that carry `ansammlung` to `ansammlung` at month 61 (`DE-KLV-0010` and the schema point `DE-KLV-0019`): with the same use on both sides the balance is the same in every month up to rounding, so those rows are not expected to move beyond rounding; the comparison with the parent commit has not been run (no shell). The rule is **[std]**: no German endowment wording located states a change of the surplus use during the term, nor how an accumulated balance is carried across it; the two-pool reading is the task's own. The technical notes give the mechanics ("The switch of the surplus use").
72. **Sicherungsbedarf: a contract whose *Rechnungszins* is above 2,0 % takes no participation in the *Bewertungsreserven*. This is a task decision of 2026-11-27, not a finding.** The model point's `rechnungszins` is the contract's own *Rechnungszins*, fixed at conclusion. Where it exceeds 2,0 % (`bwr_rechnungszins_cap` = 0,02, a row of `param_tariff_type.csv`, read by `bwr_rate_eff`), the *Beteiligung an den Bewertungsreserven* on termination is zero, whatever `bwr_rate` says. At or below 2,0 % the rate is `bwr_rate`, which stays zero in the base run, so the rule changes no number today. The test is strict (a rate of exactly 2,0 % keeps `bwr_rate`) and reads the contract's rate, not the *Höchstrechnungszins* of its generation, although the task speaks of generations: the ceilings of generations 1942, 1967 and 1987 (3,00 % and 3,50 %) are not what the contract carries. No shipped model point has a *Rechnungszins* above 2,0 % (the highest is 1,75 %), so no shipped point moves. The rule is **[std]**: the cut-off is the task's; no source located states a *Rechnungszins* above which § 139 VAG or any carrier excludes the participation. The link to the *Sicherungsbedarf* is the reasoning of footnote 13. The technical notes give the mechanics ("The Sicherungsbedarf cap").
73. **Sockelbeteiligung: the base amount `sockel_pp_init` is paid on the *Ablauf*, on death and on surrender in every case, and is credited against the *Beteiligung an den Bewertungsreserven*. This is a task decision of 2026-11-27, not a finding.** The model point's `sockel_pp_init` is the *Sockelbetrag* per policy at the valuation date (a constant, neutral at 0, not accumulated with interest). It is paid whatever `bwr_rate` and the cap of footnote 72 give. On the *Ablauf* the participation is the larger of the entitlement, `bwr_rate` (`bwr_rate_eff`) on the guaranteed value, and the base amount: the base amount is paid in full and is credited against the entitlement, so the entitlement is paid only where it exceeds it and the two are never added. On death no entitlement to the participation is modelled, so the base amount is paid whole, added to the surplus and bonus before the death floor of footnote 27, which credits it as it credits the surplus. On surrender the base amount is added to the gated legs of the *Rückkaufswert* without a *Stornoabzug*, so it is held back by the gate of generations 1942, 1967 and 1987 as the rest of the value is. Premium, reserves and the pricing equivalence are unchanged, the base amount being a participation outside the premium as the surplus is. The task's words "U-9 und U-10" name the catalogue entries of the class, which are not in this repository, so the crediting rule is read from the task and from the *Sockelbetrag* entries of the catalogue as cited in `docs/vorbau.md`. The rule is **[std]**: the corpus carries the *Sockelbeteiligung* as a fact of three insurers' wording and never its size or its treatment on death and surrender (footnote 13). The technical notes give the mechanics ("The Sockelbeteiligung").
74. **Termfixversicherung: under `tariff_id` = `termfix` the sum insured is paid at the *Ablauf* whether or not the insured is then alive, and a death ends only the premium. This is a task decision of 2026-11-27, not a finding.** The model point's `tariff_id` value `termfix` (points 15 and 24 of the model point table; the table is not changed) makes the following rules. On a death before the *Ablauf* no death benefit is paid: the death claim is zero, the § 161 VVG suicide substitution does not arise, and the death does not end the contract. The policy stays in force and receives the *Ablaufleistung* at the end of the term, the sum insured with the surplus balances, the accrued *Schlussüberschussanteil*, the *Beteiligung an den Bewertungsreserven* and the *Sockelbeteiligung* of footnote 73, whether the insured is alive or not. The premium stops at the death: the premium is collected from the premium-paying cohort, which starts at the policies in force at the valuation date and loses the deaths and the surrenders of each month, so no premium falls due on a dead insured. Surrender and the lapse rate are as for every tariff; a lapse is taken from the in-force, the dead included, and the in-force roll-forward `pols_if` counts no death as an exit. Pricing: the death leg of the premium equivalence is zero, the *Ablauf* is priced as ``SE v^n`` on the in-force without survivorship, and the premium annuity keeps the mortality, since the death ends the premium. Reserve: the death leg of the annual *Deckungskapital* is the deferred sum that a dead policy keeps, ``D(k+1) = SE v^(n-k-1)``, so the Fackler roll reads ``(V + P)(1 + i) = q D(k+1) + (1 - q) V(k+1)``; the monthly reserve discounts the same sum from the term's end on the monthly grid. Premium, surplus and the other tariffs are unchanged, and every other tariff's cells are read by the same formulas as before. The rule is **[std]**: the corpus carries the *Termfixversicherung* only in the stipulation that premiums cease on death while the benefit is payable at the fixed date irrespective of survival (technical-notes, pitfall 11, [S7] § 3 II); no German wording located gives a reserve or a pricing basis for it, so the death leg of the reserve and the premium-paying cohort are the task's reading. The technical notes give the mechanics ("The Termfixversicherung").

75. **Teilauszahlung: under `tariff_id` = `teilauszahlung` and `payout_plan_id` = `plan_a` the sum insured is paid in parts, and the death benefit stays the full sum. This is a task decision of 2026-11-27, not a finding.** Each of the two part payments is one quarter of the sum insured. It is paid at the end of the first whole policy year at or after the half of the term and at or after three quarters of it, `Y1 = ceil(n/2)` and `Y2 = ceil(3n/4)` with the term `n` in whole years: for a term of 25 years at the end of policy years 13 and 19. The rest, one half of the sum insured, is paid at the *Ablauf* together with the surplus balances and the other items the *Ablauf* carries. A part payment goes to the policies in force at its date, after the month's deaths and lapses, as the *Ablaufleistung* does. The death benefit is the full *Todesfallleistung* whatever has been paid before, so a death after a part payment pays the whole sum again, and no part payment reduces it. Pricing: the survival leg of the premium equivalence is the two parts and the rest, each discounted and weighted by the survivorship to its date, so the derived premium rises with the parts; the premium is otherwise struck as before. Reserve: the prospective reserve carries the parts still to come, and the closing reserve of the year in which a part is paid is the value after that part, so the surrender value and the surplus base follow it and the roll-forward `check_res_roll_fwd` holds without a change to the check. An early maturity under `dauerabkuerzung` pays the rest still due at its anniversary, the parts before it deducted and a part due at that anniversary replaced by it. Not modelled: no claim expense is charged for a part payment (the 120 € of `claim_expenses` applies to deaths, maturities and surrenders only), and a contract that has passed a part year at the valuation date is taken to have it still to come, since the model point states no paid part. The shipped points carry `payout_plan_id` = `plan_a` only on points 18 (`gemischt`) and 24 (`termfix`), so no shipped point moves. The rule is **[std]**: no German endowment wording located states a part payment of the sum of this kind, its dates, or its effect on the death benefit; the dates and the death benefit are the task's reading. The technical notes give the mechanics ("The Teilauszahlung (`payout_plan_id` = `plan_a`)").

76. **Teilauszahlung, plan_b: under `tariff_id` = `teilauszahlung` and `payout_plan_id` = `plan_b` one tenth of the sum insured is paid every five years, and the rest at the *Ablauf*. This is a task decision of 2026-11-27, not a finding.** Footnote 75 applies with the plan's own dates and share. The part years are every fifth policy year below the term, 5, 10, and so on: a part due in the year that closes the term is the *Ablauf*'s own, so the rest is paid there with the *Ablaufleistung*, and a term of five years or less has no part year and raises a `ValueError`. Each part payment is one tenth of the sum insured, paid at the end of its policy year to the policies in force at its date, after the month's deaths and lapses. The rest is `1 - 0.1 x` (the number of parts before the term), so for a term of 25 years four parts of a tenth at the end of policy years 5, 10, 15 and 20, and 0.6 of the sum insured at the *Ablauf*. The death benefit is the full *Todesfallleistung* whatever has been paid before, as under plan_a. Pricing, reserve, surplus, the early maturity under `dauerabkuerzung` and the checks follow footnote 75 unchanged, since they read the parts and the rest through the same cells. The shipped points carry no `plan_b` (the model point table is not changed), so no shipped point moves. The rule is **[std]**: as for footnote 75, no German wording located states a part payment of this kind; the five-year grid and the treatment of the year that closes the term are the task's reading. The technical notes give the mechanics ("The Teilauszahlung (`payout_plan_id` = `plan_b`)").

77. **Tarif verbunden: under `tariff_id` = `verbunden` the contract insures two lives and pays the sum insured on the first death of them, or at the *Ablauf* if both are then alive. This is a task decision of 2026-11-27, not a finding.** The point is a contract on two lives: `lives` = 2, `joint_form` = `first` or `last` (the latter is footnote 78), `life2_alive_init` = 1, and the second life is described by the columns ending in 2 (`issue_age2`, `birth_year2`, `sex2`, `smoker2`). Any other `joint_form` (`survivor`), a single life, or a second life already dead at the valuation date raises a `ValueError`: no other form is built, and a contract on two lives that has lost one of them under *first* has ended. The two lives die independently. Under `first` the first death of either ends the contract and is the only exit on death: the death benefit is paid once, as a single life's is, with its surplus balances, and nothing further falls due. If both are alive at the *Ablauf* the *Ablaufleistung* is paid as on a single life. The premium is collected while both are alive, since the first death ends it. The second life takes the table of its own sex and smoker status: from generation 2008 on a smoker `dav2008t_r_proxy` and a non-smoker `dav2008t_nr_proxy`, at factor 1 and no age shift, and a woman of generation 1942 the men's rate less 30 % as the first life does; the first-order tariff is the unisex blend from generation 2013 on, as for the first life. The joint rate of a year is `q1 + q2 - q1 q2` of the two lives' rates, and it is the survival of both lives in the tariff, the premium, the reserve and the projection alike: the premium annuity, the death leg and the sum at the *Ablauf* stand on it. The first life's *Risikozuschlag* of footnote 37 and its age shift of footnote 38 load the joint death leg as they load a single life; the second life carries neither. The bonus basis of footnote 70 is joint too, its death leg being priced on the same two lives. Not modelled: the premium concession of a woman of generation 1967 reads the first life's sex alone; the two lives are independent, with no common shock and no change of the survivor's rate on a death; and the second life's age steps on the contract's anniversary, not on its birthday. The rule is **[std]**: no German wording located states a joint-life endowment, and the independence of the lives and the choice of the first death are the task's reading. No shipped model point carries `tariff_id` = `verbunden`, so no shipped point moves through this rule; the model point table is not changed. The technical notes give the mechanics ("The tariff verbunden (`tariff_id` = `verbunden`)").
78. **Tarif verbunden, `joint_form` = `last`: under `tariff_id` = `verbunden` with `joint_form` = `last` the sum insured is paid on the second death of the two lives, or at the *Ablauf* if the contract is then still in force. This is a task decision of 2026-11-27, not a finding.** The contract stays in force while at least one of the two lives is alive. The death benefit is paid once, at the death of the second life, which is the last death of the two. The first death is no exit and no claim: the contract continues on the survivor, the premium is still collected, the surplus balances keep being credited, and the *Ablaufleistung* is paid at the *Ablauf* if at least one life is then alive. The two lives die independently, and the survivorship of the contract is `p1 + p2 - p1 p2`, the probability that at least one of them is alive. The annual rate of a year is the rate of the second death on the survivors of either life, `1 - p(y+1)/p(y)` on that survivorship in the first-order tariff; in the projection it is the conditional monthly rate of the second death, the second death's probability over the probability that either life is alive. The premium equivalence, the reserves, the bonus basis and the projection all stand on this one survivorship. The reserve is the average over the states of the contract, both lives alive or the survivor alone, conditional on the contract being in force, so the roll-forward of footnote 77's reserve closes on the exit rate of the second death; a survivor's reserve is not split out as a single-life contract. The § 161 VVG suicide substitution applies to the death that ends the contract, as to any death under footnote 77, without regard to which life. The premium concession of a woman of generation 1967 reads the first life's sex alone, as under footnote 77. Not modelled: the two lives are independent, with no common shock and no change of the survivor's rate on a death; a contract on a survivor alone at the valuation date is not started, `life2_alive_init` must be 1. The rule is **[std]**: no German wording located states a joint-last-survivor endowment; the second death as the one that ends the contract and the cohort-averaged reserve are the task's reading. No shipped model point carries `last`, so no shipped point moves; the model point table is not changed. The technical notes give the mechanics ("The tariff verbunden (`tariff_id` = `verbunden`)").


79. **Tarif sterbegeld: under `tariff_id` = `sterbegeld` the contract is a lifelong death benefit. The sum insured is paid on death at any age, and at the latest at the attained age of 100 to the survivors; the premium is paid up to the attained age of 85, or to a death before it. This is a task decision of 2026-11-27, not a finding.** The contract is the endowment's, with the *Ablauf* at the attained age `sterbegeld_age_ablauf` (100) and the premium term ending at the attained age `sterbegeld_age_praemie` (85), both items of `param_tariff_type.csv` and both counted from the age at issue: the term is `12 x (100 - x)` months and the premium term `12 x (85 - x)` months, and the model point's columns `policy_term_m` and `prem_term_m` are not read for this tariff. A death ends the contract and the premium, as on the endowment, and the claim is the *Todesfallleistung* with its surplus balances; a survivor at the age of 100 receives the *Erlebensfallleistung* with its balances. The surrender is the endowment's, with the fixed 50 euro of footnote 41. A point of the tariff is issued at an age of 0 to 83: from 84 the premium term would be one year, which the model reads as an *Einmalbeitrag*, so a point outside that envelope raises a `ValueError`. The rule is **[std]**: no German wording located states a lifelong death benefit with a fixed maturity age and a premium age; the ages 100 and 85 are the task's reading. The tariff value does not reopen the exclusion of the separate *Sterbegeldversicherung* from the library (footnote 41). No shipped model point carries `tariff_id` = `sterbegeld`, so no shipped point moves; the model point table is not changed. The technical notes give the mechanics ("The tariff sterbegeld (`tariff_id` = `sterbegeld`)").

80. **Tarif sterbegeld, Wartezeit: under `tariff_id` = `sterbegeld` a death in the first two policy years pays only the premiums paid to date, except an accidental death, which pays the full sum. This is a task decision of 2026-11-27, amended to two years by the task "Selbsttötung: Wartezeit zwei statt drei Jahre im Tarif sterbegeld", not a finding.** In the first two policy years (the months `t` = 0 to 23, `duration(t) < 2`, the window of the Wartezeit) the non-suicide share of a death is the *aufgelaufene Beitragssumme* per policy, `prem_cum_pp(t)` of footnote 54, with the premium deposit and the set-off of footnote 44 applied as they are on every death, in place of the full *Todesfallleistung* with its surplus balances. An accidental death is a share of 5 % of the deaths in the window (`sterbegeld_accident_share` = 0,05, a row of `param_keyed.csv` on the tariff `sterbegeld`) and pays the full benefit as it would after the window. The § 161 VVG substitution stays on top and keeps its own three-year window (the statutory *Selbsttötung* period, `duration(t) < 3`, which the task does not change): a suicide in the first three policy years pays the *Rückkaufswert* as before, and the rest of the Wartezeit's deaths pay the leg above. From the third policy year, the first outside the Wartezeit, the death benefit is the full one, as on every endowment, except that a suicide in the third year still pays the *Rückkaufswert*. The window (`sterbegeld_wait_years` = 2) and the accident share are keyed items; every other tariff keeps the value 0 and is unchanged. Not changed: the premium, the first-order tariff, the reserves and the pricing equivalence still stand on the full death sum of footnote 79 (`sum_death`, `tariff_death_sum`), so the premium is not lowered for the refund paid in the window. The refund is therefore a claim rule on a full-sum tariff: conservative for the insurer, and not the premium a *Wartezeit* product would carry, which is an open point for the owner. The rule is **[std]**: no German wording located states a *Wartezeit* for a lifelong death benefit of this kind, and the two years, the 5 % and the premium refund are the task's reading (the corpus's own *Wartezeit* constructions belong to the *Sterbegeldversicherung*, footnote 7). The technical notes give the mechanics ("The Wartezeit of the tariff sterbegeld").

81. **Tarif erleben_brg: under `tariff_id` = `erleben_brg` the contract is an endowment that pays only on survival, and a death before the *Ablauf* refunds the premiums paid. This is a task decision of 2026-11-27, not a finding.** The sum insured, the *Erlebensfallleistung*, is paid at the *Ablauf* if the insured is then alive, as on the endowment (the design-type row of the table). On a death before the *Ablauf* no sum is paid: the claim is the *aufgelaufene Beitragssumme* per policy, `prem_cum_pp(t)`, with the premium deposit and the set-off of footnote 44 applied as on every death. This refund is paid in every policy year, not only in a window, and carries no surplus balance, no *Todesfallbonus* and no death floor (`death_floor_ratio`). The § 161 VVG substitution of footnote 80 stays on top in the first three policy years: a suicide there pays the *Rückkaufswert*, as on every endowment. The surrender is the endowment's. The premium term and the term are the model point's columns, `prem_term_m` and `policy_term_m`, as on the endowment; the tariff does not read the ages of footnote 79. No keyed item is needed: the rule is a gate on the tariff, `Projection.erleben_brg()`. The source named for the task, [S15] (the Verivox pages of `sources.md`), records the Höchstzillmersatz and the surplus, and states no refund rule; the refund rule is therefore **[std]**, and the task's reading is the only basis located for it. Not changed: the premium, the first-order tariff, the reserves and the pricing equivalence still stand on the full death sum (`sum_death`, `tariff_death_sum`, `res_death_pp`), so the premium is not lowered for the refund and the reserve is held against a larger death claim than is paid. That is conservative for the insurer and not the premium an *Erlebensfall mit Beitragsrückgewähr* would carry; it is an open point for the owner. No shipped model point carries `tariff_id` = `erleben_brg`, so no shipped point moves; the model point table is not changed. The technical notes give the mechanics ("The tariff erleben_brg (`tariff_id` = `erleben_brg`)").

82. **Todesfallleistung `premium_refund`, every tariff: on a death the claim is the larger of the *Todesfallleistung* and the premiums paid to date, so the premiums are refunded where they exceed the benefit. This is a task decision of 2026-11-27, not a finding.** The *Todesfallleistung* is the benefit as it stood before this rule: the guaranteed sum with its surplus balances, the *Todesfallbonus* and any death floor of `death_floor_ratio`. Where the *aufgelaufene Beitragssumme* per policy, `prem_cum_pp(t)` of footnote 54, is above that benefit at the month of death, the claim is the premiums instead; where it is below, nothing changes. The rule is a claim rule of the item `premium_refund` = 1 in `param_tariff_type.csv`, read by `Projection.premium_refund()`, and so applies to every tariff; 0 switches it off. The premium deposit and the set-off of footnote 44 are applied as on every death. It does not apply to the tariff erleben_brg, which refunds the premiums in any case (footnote 81), and the Wartezeit refund of the tariff sterbegeld (footnote 80) is not raised by it; the § 161 VVG substitution of footnote 80 stays on top. Not changed: the premium, the first-order tariff, the reserves and the pricing equivalence still stand on the full death sum (`sum_death`, `tariff_death_sum`), so the premium is not lowered for a refund that is paid where the premiums exceed the sum. The refund is therefore a claim rule on a full-sum premium, conservative for the insurer and not a premium a *Beitragsrückgewähr* product would carry; it is an open point for the owner. Because the rule is on for every tariff, shipped model points move where the premiums paid to date exceed the death benefit (on a `death_ratio` below 1 this happens in the later policy years). The rule is **[std]**: no German wording located states the refund for these endowments in the corpus, and the reading of "the premiums where they exceed the benefit" for every tariff is the task's reading (the refund rule of footnote 81 is the same [std] basis). The technical notes give the mechanics ("The premium refund `premium_refund`").

83. **Tarif vl: the *Rückkaufswert* and the *beitragsfreie Versicherungssumme* are at least half of the premiums paid, from the start. No *Zusatzbausteine*. This is a task decision of 2026-11-27, not a finding.** Under `tariff_id` = `vl` the *Rückkaufswert* payable on a surrender at the end of month `t` is at least `vl_prem_floor_share` (0,5) of the *aufgelaufene Beitragssumme* per policy, `prem_cum_pp(t)` of footnote 54; the floor is taken after the *Stornoabzug*, the set-off of footnote 44 and the premium deposit, so the payable value is the larger of the value those rules give and half the premiums paid. It is zero before the first premium and rises with each one, so the rule holds from the start of the contract and not only after a window. On a *Beitragsfreistellung* elected in policy year `bfz_year()` the paid-up sum bought is at least the same share of the premiums paid to date at the end of the election year, `prem_cum_pp(12 x bfz_year() - 1)`: the *beitragsfreie Versicherungssumme* of `bfz_si_pp()` is the larger of the sum the § 169 value buys and that floor. The § 169 value itself, the reserves, the premium and the pricing equivalence are not changed; where the floor binds, the insurer pays for the difference, and the § 169 uplift of the election year (`bfz_uplift_pp`) is struck on the larger purchase so that the reserve roll-forward still closes. The tariff carries **no *Zusatzbausteine***: no rider is modelled for any tariff of this product (model.md), and the rule is the tariff's only rule of its own. No shipped model point carries `tariff_id` = `vl` (the tariff is a schema value of the model point), so no shipped point moves. The floor is **[std]**: no German wording located states a fixed share of half the premiums as a surrender value or a paid-up sum for an endowment; the half and its start from the first premium are the task's reading. Where the election is partial (`bfz_share` below 1) the floor applies to the paid-up part as bought. Where the election year lies before the frame opened, `prem_cum_pp` reads the valuation-date value. The technical notes give the mechanics ("The tariff vl (`tariff_id` = `vl`)").

84. **Tarif kapitalisierung: under `tariff_id` = `kapitalisierung` the premium and the reserves stand on no mortality, and a death pays the *Guthaben*. This is a task decision of 2026-11-27, not a finding.** The first-order death rate of the premium (purpose `prem`), of the reserve (`res`) and of the surrender value (`surr`) is zero, so the premium is the pure endowment's premium: the sum at the *Ablauf* discounted at the *Rechnungszins* over the premium annuity without survivorship, with the loadings of the tariff as they stand. The reserve, the § 169 value and the paid-up sum are the pure endowment's on the same zero rate, and the reserve roll-forward (`check_res_roll_fwd`) still closes, since its death term is zero. The best-estimate mortality of the projection is not changed: deaths still occur at `mort_rate`, and on a death in month `t` the claim is the *Guthaben* `kapital_guthaben_pp(t)`, the guaranteed § 169 value `res_guar_close_pp(t)` with the surplus balances, the *Todesfallbonus* and the *Sockelbetrag* the death benefit carries, plus the premium deposit and less the set-off of footnote 44. The sum insured is not paid on a death, and the *Todesfallleistung*, the death floor, the premium refund of footnote 82 and the risk surplus do not apply to this tariff, the *Guthaben* replacing them. No *Stornoabzug* and no open acquisition cost is taken on a death. The *Erlebensfallleistung* is paid at the *Ablauf* to the survivor as on the endowment, and the surrender is the endowment's. The § 161 VVG suicide substitution of footnote 80 stays on top, its surrender value being the endowment's. The bonus basis (purpose `bonus`, footnote 70) keeps the table's mortality: the bonus sum and the surplus it carries are not the premium or the reserve, so no change is made there (an open point). The rule is a gate on the tariff, `Projection.kapitalisierung()`, read by `mort_rate_tariff_at_age` and `death_leg_pp`; no keyed item is needed. The rule is **[std]**: no German wording located states a death benefit equal to the *Guthaben* of a savings contract without mortality in the premium; the zero mortality of the premium and reserve and the payment of the balance on death are the task's reading, and the sum insured is not the death benefit of this tariff. No shipped model point carries `tariff_id` = `kapitalisierung`, so no shipped point moves; the model point table is not changed. The technical notes give the mechanics ("The tariff kapitalisierung (`tariff_id` = `kapitalisierung`)").
85. **Kollektivtarif: under `tariff_tier` = `kollektiv` the acquisition cost, the *Abschlussprovision* and the *Stückkosten* are one half. This is a task decision of 2026-11-27, not a finding.** The model point's `tariff_tier` value `kollektiv` (the group tariff; `einzel` is the individual one and the value of every shipped point, so no shipped point moves) halves the following. The one-off *Abschlusskosten* of the premium, `alpha_rate`, and with it the *Zillmersatz* of `zillmer_rate` and the makler surcharge, which is the difference of the two, take `kollektiv_cost_share` = 0,5000 of `param_tariff_type.csv` in every channel's rate and every generation's ceiling, the 35 ‰ of the *Versicherungssumme* of generations 1942, 1967 and 1987 included. The *Einmalbeitrag*'s 3 % (`acq_single_pp`) and the direkt contract's running 2,5 % (`acq_run_prem_rate`) are halved too. The *Abschlussprovision* of `comm_init_rate` is halved; the *Bestandsprovision* of `comm_renew` is not an *Abschlussprovision* and stays. The *Stückkosten* of footnote 58, the 300 EUR at issue and the 45 EUR per policy p.a., are halved in `expenses_pp`; the 120 EUR claim expense is not. Because the premium equivalence reads `alpha_rate`, a group tariff's premium is struck on the halved loading, and the *Zillmerung* of the reserve moves with it, so the reserve roll-forward and the Zillmer cap still close and no check cell changes. The *Stückkosten* are not in the equivalence, so they do not move the premium. The collection loading, the administration loadings of the premium and the sum insured, and the other premium-based costs are not Abschlusskosten and are unchanged. The tariff keeps the same product and the same generation, and it carries no rider. The model reads the tier from the model point alone: the vorbau plan's note that `kollektiv` goes with a `collective_id` other than `none` (`docs/vorbau.md`) is not enforced here, and no shipped point carries `kollektiv`, so no shipped point moves; the model point table is not changed. The rule is **[std]**: no German wording located states the cost or commission of a group tariff of an endowment, and the halving of each of the three items is the task's reading. The technical notes give the mechanics ("The Kollektivtarif (`tariff_tier` = `kollektiv`)").

86. **Steigender Beitrag: under `premium_pattern_id` = `steigend_a` the premium is half the level premium in the first five policy years and a constant higher premium from the fifth policy year to the end of the premium term; the two phases together carry the present value of the level premium. This is a task decision of 2026-11-27, not a finding.** The level premium is the *Bruttobeitrag* the point states (`prem_gross_level_pp`, or `prem_current_pp` where that is 0) or the equivalence derives, as before. The factor is one half for the policy years 0 to 4 (`prem_pattern_share` = 0,5 and `prem_pattern_years` = 5, items of `param_tariff_type.csv`), and from policy year 5 a constant factor `c`, struck so that the premium annuity of the first phase at one half and of the second at `c` equals the premium annuity of the level premium over the premium term, on the `prem` basis with survivorship: `c = (a_m - 0,5 a_N) / (a_m - a_N)`, which is above one. The premium the contract pays is that factor times the level premium, in the same frequency and with the same loading, the *Risikozuschlag* and the makler surcharge being added as before. The reserves, the *Zillmer* premium, the premium equivalence and the loadings struck on the level premium (the one-off *Abschlusskosten*) do not change; the *Stückkosten* and the other fixed charges do not change; the loadings on the cash premium and the commissions read the cash premium and follow the pattern. The model point's `premium_pattern_id` is `steigend_a` on points 18 and 24 and `level` on every other point; the falling pattern `fallend_a` is footnote 87. A reinstatement or a *prem_buyout* top-up of the same contract is not combined with the pattern (a `ValueError`), and a premium term of five years or less has no second phase (a `ValueError`). The rule is **[std]**: no German wording located states a rising premium of an endowment with a fixed first-phase share; the half, the five years and the present-value equivalence are the task's reading. **Open point for the owner:** point 24 is in force from policy year 15 and carries `prem_current_pp` = 1260 as the premium of the year as currently paid; the model reads that figure as the level premium, so from policy year 15 the point pays `c` times 1260, a change of the premium in force at the valuation date. Whether the stated figure is the level premium or the second-phase premium already paid is not settled by the data, and the model does not change the point's stated value. The technical notes give the mechanics ("The rising premium (`premium_pattern_id` = `steigend_a`)").

87. **Fallender Beitrag: under `premium_pattern_id` = `fallend_a` the premium is a constant higher premium over the policy years of the premium term up to the last five, and half the level premium in the last five policy years of the premium term; the two phases together carry the present value of the level premium. This is a task decision of 2026-11-27, not a finding.** It is the mirror of footnote 86, with the same items: `prem_pattern_share` = 0,5 and `prem_pattern_years` = 5 of `param_tariff_type.csv`, the five years now counted from the end of the premium term. The factor on the first phase is the constant `c = (a_m - 0,5 a_N) / (a_m - a_N)` of footnote 86, with `a_N` the premium annuity of the last five policy years on the `prem` basis with survivorship and `a_m` that of the premium term, so `c` is above one. The level premium, the premium equivalence, the reserves, the loadings and the fixed charges are treated as in footnote 86. No shipped model point carries `fallend_a`; the table is not changed to add one. A reinstatement or a *prem_buyout* top-up of the same contract is not combined with the pattern (a `ValueError`), and a premium term of five years or less has no first phase (a `ValueError`). The rule is **[std]**: no German wording located states a falling premium with a fixed last-phase share; the mirror of footnote 86 is the task's reading.
88. **Mitversicherung: under `coinsurance_share` below 1 every cash flow and every balance of the contract enters at that share.** This is a task decision of 2026-11-27, not a finding. The model point's `coinsurance_share` is the share of the contract this carrier holds in a coinsurance, a number above 0 and at most 1, and 1 on every shipped point, so no shipped point moves. The carrier's count opens at the share of the contract's count: `coinsurance_share` times `pols_if_init` at the start of the projection. Every flow is a sum over the policies in force and is weighted by that count (the premiums, the claims by kind, the expenses, the commissions, the policy loan's interest and the surplus payout), and every balance that the frames publish in total is the count times a per-policy amount, so the whole of the carrier's cash flow and of its totals is the share of the contract's. The per-policy amounts are not scaled: the premium rate, the sum insured per policy, the reserve and the surplus balances per policy, and the premium struck by the equivalence are rates, the same for the carrier as for the contract, and the carrier's total of each is the count times the rate. The checks read the carrier's opening count where they close on it (`check_decrement_closure`); the others are per policy or on tolerances that do not change. Not modelled: a share that differs between the premium and the benefits of the same contract, a share that changes in the term, and any settlement between the co-insurers of the contract. The rule is **[std]**: no German endowment wording located states a coinsurance of an endowment or the share of the carrier in its cash flows; the proportional reading is the task's. A schema point that carries a share other than 1 (point 16, as on the schema build, `coinsurance_share` = 0.5 on point 2's contract) now computes at that share and so no longer equals point 2; the model point table is not changed here, and that is open. The technical notes give the mechanics ("The Mitversicherung (`coinsurance_share`)").
89. **Beitragsbefreiung: with the disability rider's waiver of premium (`di_waiver` = 1) the rider costs 3 % of the premium, and each year 0,3 % of the premium payers become disabled; for them the rider pays the premium to the end of the premium term. This is a task decision of 2026-11-27, not a finding.** Where the model point insures the waiver, the rider's premium is 3 % of the instalment collected, paid by each premium-paying policy while the rider stands. Each year 0,3 % of the premium-paying policies become disabled, the monthly share being the geometric twelfth of that rate; a disabled policy stays in force and its premium is paid by the rider to the end of the premium term. The waiver ends with the *Beitragsfreistellung*, and the rider stands only while the contract pays the premium (no waiver after a paid-up election, a pause, arrears, a deferral or in a single premium). The waived policies are counted in the in-force, its decrements and the reserve, and leave the premium-paying count only. The premium the rider pays for them is income of the company, so the contract's premium income is that of all the policies in force; the rider's premium is collected beside it. The waiver is therefore cash-neutral in the statement, and the premium paid for the waived policies is shown as the rider's benefit in `claims_rider`. Both rates are items of `param_tariff_type.csv` (`di_waiver_prem_share`, `di_waiver_incidence`). No shipped point insures the waiver, so no shipped point moves. The rule is **[std]**: no German wording located states the premium waiver of the disability rider of an endowment, its incidence or its price; the 3 % and the 0,3 % are the task's figures. The technical notes give the mechanics ("The Beitragsbefreiung (waiver of premium of the disability rider, `di_waiver`)").
90. **Schon befreit: with `prem_status` = `waiver` the rider pays the premium from the valuation date, the customer pays nothing, and the contract runs as premium-paying.** This is a task decision of 2026-11-27, not a finding. The status is the state of a contract whose premium is already waived. It needs the waiver of premium of the disability rider insured (`di_waiver` = 1, footnote 89); without it the model raises a `ValueError`, as the status would otherwise leave the premium with no payer. The contract's state runs as `paying` in every month of the frame, so the rider stands (its end is the end of the premium term) and the reserves, the benefits and the premium-paying terms are those of a premium-paying contract. The waived count is the whole premium-paying cohort from the valuation date on, not the incidence of footnote 89: every policy of the cohort is waived at once, and the count leaves the customer's premium count, so the customer's premium is nil. The rider pays the instalment of each waived policy, which is income of the company, as in footnote 89; the rider's own 3 % premium is not collected, since it is charged on the premium-paying count only, which is nil. The model point has one premium state, so no pause, deferral or arrears runs with this status; an agreed *Beitragsfreistellung* (`pup_m`) is read as for a paying contract and ends the rider as in footnote 89. The rule is **[std]**: the task's reading of a waiver already granted; no German wording located states the premium-paying treatment of a waived endowment. The technical notes give the mechanics ("The waiver already granted (`prem_status` = `waiver`)").

91. **Berufsunfähigkeitsrente: with `di_rider_annuity` above 0 the disability rider pays that annual annuity on a claim to the end of the policy, for a premium of 4 % of the annual annuity a year. This is a task decision of 2026-11-27, not a finding.** The rider is agreed by the annuity, alone or with the waiver of premium (footnote 89). While the rider stands in the premium term, each year 0,3 % of the policies in force become disabled (`di_annuity_incidence`, the monthly share the geometric twelfth); a disabled policy is in claim, and the rider pays it a twelfth of the annual annuity in every month to the end of the policy. The claimed policies leave with the decrements of the in-force count, as the waived ones do, and a claim is not ended by the end of the premium term. The rider's premium is 4 % of the annual annuity a year (`di_annuity_prem_share`), paid in the instalments of a regular premium in the months they fall due and flow, and collected beside the contract's premium; a single premium carries no rider premium. The annuity is an outgo of the statement: `net_cf` subtracts `claims_rider`, which `net_cf_outgo_columns` names, so `check_net_cf` rebuilds the statement with it. The premium the rider pays for the waived policies (footnote 89), which `claims_rider` carries too, is thereby cash-neutral in `net_cf` as footnote 89 states it. Both rates are items of `param_tariff_type.csv`. No shipped point insures the annuity, so no shipped point moves. The rule is **[std]**: no German wording located states the price or the incidence of the disability annuity of an endowment; the 4 % and the 0,3 % are the task's figures. The reserves and the premium equivalence do not include the annuity or its premium, so the expected cost of the rider is not established. Open: the rider stands in the state `paying` only, so a *Beitragsfreistellung* ends the rider and with it the annuity of a claim in payment, as footnote 89 has it for the waiver; whether an annuity in payment should outlast a paid-up election is the owner's question. The technical notes give the mechanics ("The Berufsunfähigkeitsrente (`di_rider_annuity`)").
92. **Unfalltod: with `accident_rider_sum` above 0 the accident rider pays that sum on an accidental death, 5 % of the deaths, for a premium of 0,8 per mille of the sum a year, while the premium runs. This is a task decision of 2026-11-27, not a finding.** The rider is agreed by the sum (`accident_rider_sum` above 0, the core's `rider_agreed("accident")`). On a death in month `t` the rider pays its sum on the accidental share of the deaths: the death rate of the joint mortality, the rate `pols_death` uses, times the share `accident_death_share` of 0,05 (an item of `param_tariff_type.csv`), so the expected sum paid is `accident_rider_sum` times 5 % of the deaths of the in-force. The rider's death is an additional payment: the death benefit of the contract is unchanged, and the accidental death pays the contract's benefit as well as the sum. The rider's premium is 0,8 per mille of the sum a year (`accident_prem_rate`, an item of `param_tariff_type.csv`), paid by each premium-paying policy in the instalments of a regular premium in the months they fall due and flow, and collected beside the contract's premium. The rider stands only while the premium runs: it ends with the end of the premium term, and a single premium carries neither the premium nor the sum. It stands in the state `paying` and so is not paid in a *Beitragsfreistellung*, a pause, arrears or a deferral; as footnote 90 has it, a waiver of premium (`prem_status` `waiver`) runs as premium-paying and the rider stands in it. Under termfix (footnote 74) no death is paid on death, so the sum is not paid there either; the rider's premium is charged on the premium-paying count, as the contract's is. The sum is an outgo of the statement: `net_cf` subtracts `claims_rider`, which `net_cf_outgo_columns` names, and the premium is income of `premiums`. The reserves and the premium equivalence do not include the rider or its premium. Both rates are items of `param_tariff_type.csv`. No shipped point insures the rider, so no shipped point moves. The rule is **[std]**: no German wording located states the price or the accidental share of an accidental death rider of an endowment; the 0,8 per mille and the 5 % are the task's figures. The technical notes give the mechanics ("The Unfalltod (`accident_rider_sum`)").
93. **Risikozusatz: with `risk_rider_sum` above 0 the contract insures a term rider that pays that sum on every death, for a premium at the tariff's death table while the premium runs. This is a task decision of 2026-11-27, not a finding.** The rider is agreed by the sum (`risk_rider_sum` above 0, the core's `rider_agreed("risk")`). On a death in month `t` the rider pays its sum in addition to the contract's death benefit: the death rate of the joint mortality, the rate `pols_death` uses, times `risk_rider_sum`, so the expected sum paid is the sum times the deaths of the in-force. Its premium is the risk premium (*Risikobeitrag*) on the tariff's first-order table, the death rate of the premium basis (purpose `prem`) at the attained age of the month, `mort_rate_tariff`, times the sum a year, paid by each premium-paying policy in the instalments of a regular premium in the months they fall due and flow, and collected beside the contract's premium. The premium carries no safety loading of the best estimate (`mort_be_factor` is not applied) and no rating surcharge (`rating_add_permille` is not in it). The rider stands only while the premium runs: it ends with the end of the premium term, and a single premium carries neither the premium nor the sum, as footnote 92 has it for the accident rider. It stands in the state `paying`, so it is not paid in a *Beitragsfreistellung*, a pause, arrears or a deferral; a waiver of premium (`prem_status` `waiver`) runs as premium-paying and the rider stands in it. Under termfix (footnote 74) no death is paid on death, so the sum is not paid there either. The sum is an outgo of the statement: `net_cf` subtracts `claims_rider`, which `net_cf_outgo_columns` names, and the premium is income of `premiums`. The reserves and the premium equivalence do not include the rider or its premium. The rule is **[std]**: no German wording located states the price of a term rider of an endowment; the tariff's table as the premium basis and the sum on every death are the task's reading. The technical notes give the mechanics ("The Risikozusatz (`risk_rider_sum`)"). No shipped point insures the rider, so no shipped point moves.
94. **Schwere Krankheit: with `ci_share` above 0 the contract pays that share of the sum on a critical illness, in advance, and the sum falls by the amount paid. This is a task decision of 2026-11-27, not a finding.** The critical illness is a benefit of the contract's sum, not a rider with a premium of its own, so the contract carries no premium for it. Each month a fraction of the policies in force that have not yet claimed takes the advance: the annual incidence is 1,5 times the annual death probability of the month's rate (the joint mortality, `joint_mort_rate_mth`, or under termfix the table's `mort_rate_mth`), turned into a monthly rate as the geometric twelfth; the factor 1,5 is an item of `param_tariff_type.csv` (`ci_incidence_factor`). Each policy takes the advance once. The claimed policies stay in force with the reduced sum and leave with the decrements of the in-force count, as the disability annuity's claims do (footnote 91). The advance paid is `ci_share` times the guaranteed sum `sum_insured_pp` of the policy year, per policy taking it, and is an outgo of the statement: `net_cf` subtracts `claims_rider`, which carries it, and `check_net_cf` rebuilds it. Because the sum falls, the death and maturity sums the claimed policies would receive are reduced by `ci_share` times the sum, in the death and maturity months of the claimed share; that reduction is in `claims_rider` too, so the expected cash flow of the claimed policies is the advance less the reduced sums. The rider stands in every premium state, since the advance is a benefit of the policy: it is not ended by a *Beitragsfreistellung*, a pause, arrears or a deferral. The advance is not charged a premium and is not in the premium equivalence. **Open:** the reserves, the surrender values and the premium equivalence still read the full sum, so the reduction of the sum is a cash-flow correction only; the reserve checks are not changed and the reserve of a claimed policy is not released by the advance. The rule is **[std]**: no German wording located states the critical illness share, the incidence or the reduction of an endowment; the share `ci_share` is the model point's value, the factor 1,5 is the task's figure. The technical notes give the mechanics ("The Schwere Krankheit (`ci_share`)"). No shipped point carries a critical illness share, so no shipped point moves.

95. **Pflege-Zusatz: with `care_rider_annuity` above 0 the contract pays that annual annuity on a care-dependency, for a premium of 2 % of the annual annuity a year. This is a task decision of 2026-11-27, not a finding.** The rider is agreed by the annuity (`care_rider_annuity` above 0, the core's `rider_agreed("care")`). While the rider stands in the premium term, each year 0,2 % of the policies in force become care-dependent (`care_annuity_incidence`, the monthly share the geometric twelfth), but only from the attained age of 60 on (`care_annuity_min_age`); before that age no policy becomes care-dependent. A care-dependent policy is in claim, and the rider pays it a twelfth of the annual annuity in every month to the end of the policy, as the disability annuity does (footnote 91). The claimed policies leave with the decrements of the in-force count, and a claim is not ended by the end of the premium term. The rider's premium is 2 % of the annual annuity a year (`care_annuity_prem_share`), paid in the instalments of a regular premium in the months they fall due and flow, and collected beside the contract's premium; a single premium carries no rider premium. The annuity is an outgo of the statement: `net_cf` subtracts `claims_rider`, which `net_cf_outgo_columns` names, so `check_net_cf` rebuilds it. The three figures are items of `param_tariff_type.csv`. No shipped point insures the annuity, so no shipped point moves. The rule is **[std]**: no German wording located states the price, the incidence or the age limit of a long-term care rider of an endowment; the 2 %, the 0,2 % and the age 60 are the task's figures. Open, as footnote 91 has it: the rider stands in the state `paying` only, so a *Beitragsfreistellung* ends the rider and with it the annuity of a claim in payment; whether an annuity in payment should outlast a paid-up election is the owner's question. The technical notes give the mechanics ("The Pflege-Zusatz (`care_rider_annuity`)").

96. **Hinterbliebenenzusatz: with `survivor_rider_annuity` above 0 the contract pays that annual annuity after the death of the insured, to the end of the policy. This is a task decision of 2026-11-27, not a finding.** The rider is agreed by the annuity (`survivor_rider_annuity` above 0, the core's `rider_agreed("survivor")`). Each death of the in-force, the deaths `pols_death` of the month, while the rider stands, starts a claim of the survivors' annuity: the claim is a policy whose insured has died, and the rider pays it a twelfth of the annual annuity in every month to the end of the policy. The claims leave with no decrement, since the insured is dead and the survivors' own mortality is not modelled; the rider stands in every premium state, as the advance on a critical illness does (footnote 94), so the claim runs to the end of the policy whatever the premium state. Under termfix (footnote 74) the death is no exit from the in-force, so no claim arises there either. The annuity is an outgo of the statement: `net_cf` subtracts `claims_rider`, which `net_cf_outgo_columns` names, so `check_net_cf` rebuilds it. **Open:** the task states no premium for the rider, so the rider carries no premium (`rider_prem_inst_pp` is 0 for it) and no price is set; the cover is unpriced until the owner decides the premium. The rule is **[std]**: no German wording located states the annuity of a survivors' rider of an endowment; the annual annuity is the contract's column and the death the model's own. The technical notes give the mechanics ("The Hinterbliebenenzusatz (`survivor_rider_annuity`)"). No shipped point insures the annuity, so no shipped point moves.

97. **Überschuss der Bausteine: the surplus shares of a rider flow into the Überschussguthaben of the main contract, after the riders' group (footnotes 89 to 96).** This is a task decision of 2026-11-27, not a finding. The riders of footnotes 89 to 96 are not surplus-bearing in the base run; the task asks that a rider's surplus share enter the surplus of the main contract, and this footnote is that rule. Each policy year the riders' premium income, the premiums of `rider_premiums` for all riders of the year (the waiver, the accident rider, the term rider, the disability and the care annuity; the survivors' annuity and the critical illness advance carry no premium), is multiplied by the share `rider_surplus_share` (an item of `param_tariff_type.csv`), and the result is declared with the contract's own surplus of the year. It is added to :func:`surplus_credit_pp` beside the interest, risk, cost and basic surplus (`rider_surplus_pp`), so it is allocated by the contract's *Überschussverwendung* like those. Under ``ansammlung`` it accrues to the *Überschussguthaben* of the main contract, bearing the *Ansammlungszins* and paid with the benefit at a death, maturity or surrender; under the other uses it is applied as that use applies the surplus. The share is per policy and is struck on the policies in force at the start of the year, so that the year's aggregate balance is the share of the rider premium income. The surplus ledger check reads the same credit, so it is not changed. **The level of the share is not set by the task: the item is 0 in the shipped table, so no shipped point moves, and the mechanism is switched on by entering a share.** The rule is **[std]**: no German wording located states the surplus of a rider of an endowment or the share of the rider premium that is declared as surplus; the mechanism is the task's reading, and the share is the owner's decision. The technical notes give the mechanics ("The surplus of the riders (`rider_surplus_share`)").
98. **Eintrittsalter vor 1994: for the generations before 1994 the age at issue is the difference of the calendar years, `issue_year` less `birth_year` (the *Beginnjahr* less the *Geburtsjahr*), not the age last birthday of the `issue_age` column. This is a task decision of 2026-11-27, not a finding.** The generations are 1942, 1967 and 1987 (`tariff_generation` below 1994). On them `issue_age()` is `issue_year() - birth_year()`; from generation 1994 on it stays the column's age last birthday at issue, as footnote 6 states. The age at issue is the base of every age the model derives from it: the attained age `age(t)` and the table rate read at it, the Ablauf ages and the terms, and the sterbegeld's age at issue (footnote 79). Where the calendar difference and the age last birthday differ, the calendar difference governs the older generations. The model point's `issue_age` and `birth_year` columns are not changed; no shipped point is of a generation before 1994, so no shipped point moves. The rule is **[std]**: no German wording located states that the older generations count the age at issue in calendar years; the reading of the task is the difference of the years, and the generations it applies to are the task's. The technical notes give the mechanics ("The age at issue before 1994").
99. **Rückkaufswert ab der Hälfte: for generations up to 2007 the *Rückkaufswert* is at least half the *ungezillmerte Deckungskapital*. This is a task decision of 2026-11-27, not a finding.** The generations are those up to 2007 (`surr_half_net_to_gen` = 2007 in `param_tariff_type.csv`; 0 switches the rule off). The floor is `surr_half_net_share` (0,5) of the net reserve without *Zillmerung*, `res_unzill_pp`: the net construction of the surrender bases, which is the reserve of the same tariff with the acquisition cost taken out, so `res_zill_pp` coincides with it where `zillmer_on` is 0. It is struck at the same date as the § 169 value it floors, the last anniversary, as the mid-year surrender of the monthly grid is quoted (`res_unzill_close_pp`, the twin of `res_guar_close_pp`). On a *beitragsfrei* contract the reserve is the paid-up endowment bought, as in `res_pp`. The floor is the last word on the payable value: it is taken after the *Stornoabzug*, the open acquisition cost, the premium deposit and the set-off, so none of these can take the value below it. It does not apply where the gate of footnote 24 is closed, since no *Rückkaufswert* is payable then. It changes neither the reserves, the § 169 floor, the paid-up sum nor the death and maturity benefits. No shipped point is of a generation up to 2007, so no shipped point moves. The rule is **[std]**: no German wording located states the half of the unzillmerte Deckungskapital as a surrender floor; the generation limit and the share are the task's. The technical notes give the mechanics ("The surrender floor of generations up to 2007").

100. **Mindesttodesfallschutz ab 2012: for the generations from 2012 on the *Todesfallleistung* of a *laufende Beitrag* is at least the smaller of 50 % of the *Beitragssumme* and 110 % of the *Deckungskapital*. This is a task decision of 2026-11-27, not a finding.** The generations are those from 2012 on (`death_min_from_gen` = 2012 in `param_tariff_type.csv`; 0 switches the rule off). The two limbs of footnote 1 are alternatives: a death benefit satisfies one of them when it is at least 50 % of the premiums payable over the whole term, or when it exceeds the *Deckungskapital* by 10 %. A benefit that satisfies at least one limb is therefore at least the smaller of the two amounts, so the floor is `min(death_min_bsum_share x beitragssumme(), (1 + death_min_res_margin) x res_pp(k, "res"))` per policy at the start of the policy year, with `death_min_bsum_share` 0,5 and `death_min_res_margin` 0,10. Where the *Deckungskapital* is negative (the *gezillmerte* early years) the second amount is negative and the floor is inert. The floor applies while a *laufender Beitrag* is paid, on the same premium test as the death floor of generations 1942, 1967 and 1987 (technical notes, "The death floor of generations 1942, 1967 and 1987"): not on an *Einmalbeitrag*, and not in a *Beitragsfreistellung* or after the *Beitragszahlungsdauer*. It is a rule of the claim only. The death benefit is the larger of the benefit with its surplus balances and the floor, the balances being credited against it; the guaranteed death sum `sum_death`, the premium and the reserves do not carry it, so the premium and the reserve are those of the unfloored sum. The suicide substitution of § 161 VVG and the maturity benefit are not floored. The time profile is the flat one the task states: the statute lets the second limb count from the fifth policy year, with the margin falling to zero by the end of the term, and the model does not follow that profile. The model point table is unchanged and no shipped point has been run (no shell), so the effect on the shipped points is not measured. The rule is **[std]**: the two limbs are the statute's (footnote 1), while the reading of "oder" as the smaller of the two amounts and the flat time profile are the task's. The technical notes give the mechanics ("The Mindesttodesfallschutz of generations from 2012 on").
101. **Rundung des Jahresbeitrags: the derived annual *Bruttobeitrag* is rounded to the nearest ten cents for the generations before 2000 and to the nearest cent from 2000 on.** This is a task decision of 2026-11-27, not a finding. The generations before 2000 are those up to 1999 (`prem_round_to_gen` = 1999 in `param_tariff_type.csv`); their step is `prem_round_early` (0,10 EUR), the later generations' is `prem_round_late` (0,01 EUR), and halves round upwards. The rounding is applied to the premium the equivalence derives after the flat reduction of generation 1967 (the *Bruttobeitrag* row of the premiums table), so it is the premium the contract charges and the *Beitragssumme* is formed on it. A premium the model point states (footnote 53) is taken as it stands and is not rounded. The equivalence itself is struck on the unrounded premium; `check_equivalence` tests the rounded premium and allows for the rounding by a band of half a step times the slope of the residual, so the check still fails on a premium that is not the equivalence premium to within its step. The model point table is unchanged and no shipped point has been run (no shell), so the premiums of the shipped points before 2000 are not recomputed here; they move by at most half a step. The rule is **[std]**: no German wording located states a rounding of the *Bruttobeitrag*; the steps and the generation limit are the task's. The technical notes give the mechanics ("The rounding of the premium").
102. **Stückkosten-Inflation: the maintenance expense of 45 EUR inflates at most 3 % a year, and not after the twentieth policy year. This is a task decision of 2026-11-27, not a finding.** The *Stückkosten* that inflate are the 45 EUR maintenance expense per policy p.a. (`expense_admin_pp_ann`, footnote 58); the 300 EUR acquisition expense is charged at issue and carries no inflation. The rate is the core's expense inflation `expense_infl`, 2 % a year, capped at `stueck_infl_cap` = 3 %. Its factor counts the completed policy years, as the core does, but at most `stueck_infl_last_year` − 1 = 19 of them: the rise of a policy year takes effect at its start, so the last rise is at the start of policy year 20 and the expense is flat from policy year 20 on, with no rise in policy year 21 or later. The rise at the twentieth anniversary, which would begin policy year 21, is therefore excluded; a reading that keeps it, and so lets the expense rise once more in policy year 21, is the other possible one, and the composite does not take it. The cap does not bind at 2 %, so the rate is unchanged; the freeze moves the expense from policy year 21 on, so the shipped points that run into policy year 21 change from that year on. The premium is not affected, since the maintenance expense is second order. The rule is **[std]**: no German wording located states a cap of the cost inflation of an endowment or a freeze after a fixed policy year; the 3 % and the 20 years are the task's figures. The technical notes give the mechanics ("The Stückkosten inflation").
103. **Summenrabatt: from a *Versicherungssumme* of 100 000 EUR the administration part of the *Bruttobeitrag* is 5 % lower.** This is a task decision of 2026-11-27, not a finding. The rebate applies to the *Versicherungssumme* (`sum_assured()`), at or above `sum_rebate_from` = 100 000 EUR (an item of `param_tariff_type.csv`; the comparison is inclusive). Below it there is no rebate. Where it applies, the two administration loadings of the premium are reduced by `sum_rebate_admin_share` = 5 %: the premium-based collection loading (*beta*, `load_admin_prem_inst`) and the loading on the sum insured (*gamma*, `load_admin_sum_ann`). The *Bruttobeitrag* is struck by the first-order equivalence with these reduced loadings, so the premium is lower by the share of the administration loadings in it, and the equivalence and its check use the same reduced loadings. The acquisition costs (*alpha*, the Zillmer rates, the commission, the makler surcharge, the direkt running cost) and the *Stückkosten* booked in the cash flows (footnote 58, footnote 102) are not reduced: the rebate lowers the premium the contract is charged, not the expenses it bears. A premium the model point states (footnote 53) is taken as it stands and carries no rebate. The rebate is read on the sum insured at issue, since the equivalence is struck once. The threshold and the share are the task's figures; the rule is **[std]**, as no German wording located states a Summenrabatt of a particular level for an endowment and the task does not say which loading of the premium it reduces, so the reading that reduces both administration loadings is the one taken. The model point table is unchanged and no shipped point has been run (no shell), so the premiums of the shipped points at 100 000 EUR or more are not recomputed here. The technical notes give the mechanics ("The Summenrabatt on the administration loadings").
104. **Stornohaftung: on a surrender in the first five policy years the intermediary repays the *Abschlussprovision* pro rata, one sixtieth for each month of the five years still missing at the exit.** This is a task decision of 2026-11-27, not a finding. The period is `comm_clawback_years` = 5 in `param_tariff_type.csv`, so 60 months. A surrender at the end of month `t`, counted from issue, leaves `t + 1` months of the contract run, and the repayment is `(60 - (t + 1)) / 60` of the initial commission of the contract, `comm_init_rate` times the *Beitragssumme* (footnote 29 and footnote 85 for the makler and the *Kollektivtarif*): nothing from the sixtieth month on, 59/60 at the first. The base follows the channel and the tier as the commission does, so a direkt or net contract repays nothing. The clawback is the base times that share times the policies that surrender in the month; it is a line of the cash flow, taken from the commission outgo of the month, so the statement's `commissions` line is net of it. It is not a deduction from the *Rückkaufswert*, which is unchanged, and the premium and the first-order equivalence are unchanged too. The *Dauerabkürzung* exit, which pays the *Ablauf* amount, is not a *Rückkauf* and carries none; the calls of the *Abrufphase* and a failed *Beitragsfreistellung* election are surrenders and carry it. The renewal commission is not clawed back. The rule is **[std]**: no German wording located states a pro rata clawback of the commission at a particular period; the five years and the sixtieth are the task's. The technical notes give the mechanics ("The Stornohaftung (clawback of the initial commission)"). No shipped point has been run (no shell), so the effect on the shipped points is not measured.
105. **Provisionsprüfung: the *Abschlussprovision* and the *Rückkaufswert* together are at most the premiums paid; the commission is cut above that.** This is a task decision of 2026-11-27, not a finding. On a surrender at the end of month `t`, the *Abschlussprovision* the intermediary still holds after the Stornohaftung of footnote 104 is `comm_init_rate` times the *Beitragssumme* times `1 - comm_clawback_frac(t)`. Where that retained commission plus the *Rückkaufswert* (`surr_value_pp(t)`) exceeds the *gezahlte Beiträge* (`prem_cum_pp(t)`, per policy), the excess is cut from the commission: the cut per policy is the retained commission less the room `max(0, prem_cum_pp(t) - surr_value_pp(t))`, floored at zero. The commission kept therefore never lifts the sum above the premiums paid, unless the *Rückkaufswert* alone exceeds them, when the commission kept is zero. The Stornohaftung and the cut together repay at most the commission paid at conclusion. The cut is the policies that surrender in the month times the cut per policy; it is a line of the cash flow, taken from the commission outgo of the month, like the Stornohaftung. The *Rückkaufswert* is not reduced, and the premium and the first-order equivalence are unchanged. The same exclusions as in footnote 104 apply: a direkt or net contract has no commission and no cut, and a *Dauerabkürzung* exit, which pays the *Ablauf* amount, carries none. The rule is **[std]**: no German wording located states this cap on the commission; the task states the rule, and the reading that the cap is tested against the premiums paid per policy at the surrender, with the Stornohaftung applied first, is the one taken. No shipped point has been run (no shell), so the effect on the shipped points is not measured.
106. **Gebühren: 15 EUR per *Stundung*, per *Zuzahlung* and per change of the *Zahlweise*, per policy in force. This is a task decision of 2026-11-27, not a finding.** Each of the three events costs the contract a fee, the items `fee_deferral`, `fee_topup` and `fee_payment_change` of `param_tariff_type.csv`, 15 EUR each, per policy in force in the month the fee falls. The fee is income of the insurer: the fee income `fees_cf` is a column of the statement beside the loan interest, enters `net_cf`, and is reconciled by `check_net_cf`. The *Stundung* (footnote 47) is read as agreed at the valuation date, the month the deferral starts in the frame, and carries its fee in that month, where the contract is `deferred` at the valuation date with a deferral still running; a contract that is not deferred there carries none. The *Zuzahlung* (footnote 60) carries its fee in the month `topup_m`, where the top-up is above zero, whatever its `topup_effect`: the fee belongs to the event, and the top-up's effect is the product's own, so the fund top-up of point 21, which this product does not pay, carries the fee in month 61; the top-up of point 24 falls before its valuation month 180 and is past, so it carries none. The change of the *Zahlweise* (footnote 64) carries its fee in the month `change_m` in which it is agreed, where it changes the frequency to another one; the change takes effect at the next policy year as before. The fees change neither the premium, nor the reserves, nor the *Rückkaufswert*, nor the equivalence. The rule is **[std]**: no German wording located states a fee for a *Stundung*, a *Zuzahlung* or a change of the *Zahlweise*; the amount of 15 EUR and the timing are the task's. The model point records only that a deferral runs at the valuation date, not when it was granted, so a *Stundung* granted before that date and charged then would be charged again here; this is open. No shipped point has been run (no shell), so the effect on the shipped points is not measured. The technical notes give the mechanics ("The fees of the events (*Gebühren*)").
107. **No *Stornoabzug* in the *Abrufphase* and in the last five policy years of the contract. This is a task decision of 2026-11-27, not a finding.** On a surrender at the end of month `t` no *Stornoabzug* is taken, whatever the generation and the tariff, in two cases: in every month of the *Abrufphase* (footnote 62, from the policy month `call_from_m` on, the final policy year included), and in the last five policy years of the contract, the final one included, that is every month with `duration(t)` >= `proj_len_y()` - 5. The period is `stornoabzug_free_years` = 5 of `param_tariff_type.csv`. Where the rule holds the guaranteed leg of the *Rückkaufswert* is the § 169 value at the last anniversary with no deduction, as under the waiver of footnote 55. The gate of footnote 24, the surplus balances, the premium deposit, the premium arrears, the policy loan and the open acquisition cost of footnote 32 stand as before. The suicide substitution of § 161 VVG pays the same surrender value and so takes the rule in the *Abrufphase* as well. The call of footnote 62 carries no *Stornoabzug* in any case. The rule is **[std]**: no German wording located states a waiver of the *Stornoabzug* for the last years or for a call phase; the task states it. The reading taken is that the *Abrufphase* is every month from `call_from_m` on, not only the months in which a call falls. No shipped point has been run (no shell), so the effect on the shipped points is not measured. The technical notes give the mechanics ("The Stornoabzug in the Abrufphase and in the last five years").
108. **Rückversicherung: the part of the guaranteed death sum above 250 000 EUR is reinsured; the reinsurance premium is 110 % of the risk premium of that part, and the reinsurer pays it on a death.** This is a task decision of 2026-11-27, not a finding. The retention is `reins_retention` = 250000 and the loading `reins_loading` = 1.10 of `param_tariff_type.csv`. The ceded part is `reins_sum_pp(t)`, the guaranteed death sum per policy in month `t` (the sum insured of the policy year, `sum_insured_pp`, times `death_ratio`, so a paid-up contract cedes the part of its paid-up sum above the retention) less the retention, floored at zero. Only the guaranteed sum is ceded: the surplus balances, the bonus sum and the terminal bonus that the death benefit adds stay with the insurer. The reinsurer's payment on a death is the ceded part capped at the death leg of the claim, `reins_recovery_pp(t)`, with the non-suicide share only in the first three policy years, since the § 161 VVG suicide share is paid the *Rückkaufswert*, which the reinsurer does not cover; the recovery is the column `reins_recovery` of the statement, an income beside the premiums and the fees, and the gross death claim `claims_death` is unchanged. The reinsurance premium is `reins_prem(t)` = 1.10 × the expected deaths of the month (`pols_death(t)`, at the death rate the contract's exits are taken at) × the ceded part: the risk premium of that part on the best-estimate basis, loaded to 110 %, charged on the policies in force whatever the premium status, and an outgo, the column `reins_prem`. The reinsurance is a cost of the insurer. It changes neither the premium, nor the first-order equivalence, nor the reserves, nor the *Rückkaufswert*, nor the surplus. The rule is **[std]**: no German wording located states a retention of 250 000 EUR or a loading of 110 % of a reinsurer; the figures are the task's, and the choice of the best-estimate death rate as the basis of the risk premium, and of the excess-of-sum form in place of a quota share, are the reading taken. On the shipped model points no sum insured exceeds 250 000 EUR (the largest is 50 000 EUR), so the reinsurance is inert there and no shipped result changes; no shipped point has been run (no shell), so this is not measured. The technical notes give the mechanics ("The reinsurance of the sum above 250 000 EUR").
109. **Wartezeit der Überschussbeteiligung: in the tariff `vl` no surplus is declared in the first two policy years; a *Kollektivtarif* has no Wartezeit.** This is a task decision of 2026-11-27, not a finding. The item `surplus_wait_years` of `param_tariff_type.csv` is 0 for every tariff, and `param_keyed.csv` sets it to 2 for the tariff `vl`. In a policy year up to that number, the contractual policy year (`policy_year_y`, 1-based) being 1 or 2, the declared surplus `surplus_credit_pp` is zero, whatever its parts: the interest surplus, the risk and basic surplus, and the rider surplus. The *Schlussüberschussanteil* does not accrue for such a year either, so `term_bonus_pp` stands still in it, and the surplus is credited from the third policy year on. That is the year from which the risk and basic surplus already run (footnotes 26 and 28), so for those two parts the wait changes nothing. The wait is read on the one declaration of the year, so the surplus ledger `check_surplus_roll_fwd` sees no credit and no balance in those years and is not changed; the guaranteed reserve, the premium, the *Rückkaufswert* and the death and maturity benefits are not touched. A point of `tariff_tier` = `kollektiv` (footnote 85) has no Wartezeit whatever its tariff, so the item reads 0 there; where a point were both `vl` and `kollektiv`, the group tariff's rule governs, which is the reading of the task's two clauses taken here, and no shipped point is of either. The rule is **[std]**: the sources observe no wait, one year and three years (section "Überschussbeteiligung — the entitlement, the base and the timing"), the individual tariffs of the model keep none, and the two years of the `vl` and the exemption of the group tariff are the task's figures. The technical notes give the mechanics ("The Wartezeit der Überschussbeteiligung").
110. **Ansammlungszins: the *Ansammlungszinssatz* is 0,2 points below the *Gesamtverzinsung*, and never below the *Rechnungszins*.** This is a task decision of 2026-11-27, not a finding. The *Gesamtverzinsung* is the *laufende Verzinsung* (`decl_rate`, the guarantee plus the declared interest surplus, see the section "The laufende Verzinsung is not a surplus rate on top of the guarantee") plus the terminal component, the rate `term_rate` of the *Deckungskapital* (footnote 12). For generations 1942, 1967 and 1987 the terminal share accrues as 3 ‰ of the *Versicherungssumme* a year (footnote 25), which is no rate on the *Deckungskapital*, so the terminal component is zero for them and the *Gesamtverzinsung* is the *laufende Verzinsung* alone. The rate is `max(Gesamtverzinsung − 0,002, Rechnungszins of the year)`, the margin `ans_rate_margin` of `param_tariff_type.csv`, and the *Rechnungszins* of the year is the contract's, `int_rate_yr(k, "bonus")`, so the *Zinstreppe* of footnote 23 lowers the floor where it runs. On the ``base`` path the rate before the floor is 2,70 % + 0,40 % − 0,20 % = 2,90 %; on the ``low`` path 1,10 %; on the ``nil`` path the margin takes the rate below zero, and the rate is the *Rechnungszins*. The rate is read by `ans_rate()` for every use that accumulates at it (the *verzinsliche Ansammlung*, the *Dauerabkürzung* and the *Erlebensfallbonus*; the *Fondsanlage* grows at its own rate, footnote 68), not from the column `ans_rate` of `surplus_rate_table.csv`, which is no longer read. The rule is **[std]**: no source records an Ansammlungszins struck against the *Gesamtverzinsung*, which is itself a construction (footnote 12); the margin of 0,2 points and the floor are the task's. The technical notes give the mechanics ("The Ansammlungszins (`ans_rate`)").
111. **Schlussüberschuss bei Tod und Rückkauf: paid only after a third of the term, at most after ten years, then pro rata. This is a task decision of 2026-11-27, not a finding.** The accrued *Schlussüberschussanteil* (`term_bonus_close_pp`) is paid on a death and on a surrender, and on the call of footnote 62, only once the policy years completed at the end of the month reach the Wartezeit: the smaller of a third of the policy term and ten years (`term_bonus_wait_divisor` = 3 and `term_bonus_wait_max_years` = 10 of `param_tariff_type.csv`, the term `policy_term_m`). Before that the share paid is zero. From the Wartezeit on it is **pro rata**: the completed policy years over the policy term, capped at one, so a contract that has run 12 of 30 years pays 40 % of its accrued share. The surrender switch `term_surr_share` is 1 (it was 0 in the base run, when the share was paid at the *Ablauf* and on death only). The *Ablauf* pays the share whole, as before, and the accrual of the balance (footnote 25 and footnote 12) is unchanged. The § 161 VVG suicide substitution pays the surrender value and so takes the share too. The rule is **[std]**: no German wording located states a Wartezeit of a third of the term for the *Schlussüberschussanteil* on death or surrender, nor its cap or its pro rata form; the figures are the task's, and the reading of *anteilig* as the completed years over the term is the one taken. The technical notes give the mechanics ("The Schlussüberschussanteil on death and on surrender"). No shipped point has been run (no shell), so the effect on the shipped points is not measured.
112. **Direktgutschrift: a quarter of the interest surplus is credited at once, in the year it is declared.** This is a task decision of 2026-11-27, not a finding. Of the interest surplus of a *Versicherungsjahr* k, the declared rate `zins_ueberschuss_rate(k)` (the *laufende Verzinsung* above the guarantee, footnote 12) times the *Deckungskapital* `surplus_base_pp(k)`, the share `direct_credit_share` = 0,25 of `param_tariff_type.csv` is the *Direktgutschrift* `surplus_direct_pp(k)`. It is paid out in cash at the anniversary that closes the year, the same month as the declared surplus is allocated (`direct_paid_pp`, the month `12k + 11`), on the contracts in force, and it enters the partial payouts `claims_partial` and so the statement as an outgo, under every *Überschussverwendung*. It is held in no balance: it earns no *Ansammlungszins*, builds no bonus sum and no premium offset, and enters no death, maturity or surrender benefit afterwards. The declared surplus that remains, `surplus_credit_pp(k)`, is the interest surplus less the *Direktgutschrift*, plus the risk, basic and rider surplus, and that is what the *Überschussverwendung* of footnote 71 allocates. The direct credit is not part of the risk, basic or rider surplus, and nothing in a *Wartezeit* year (footnote 109) is credited. The reserves, the premium, the premium equivalence and the *Rückkaufswert* are not touched, as with the *Barauszahlung* (footnote 65). The surplus ledger `check_surplus_roll_fwd` has a leg for it, so the direct credit is reconciled to the amount declared. The rule is **[std]**: no German wording located states a quarter of the interest surplus as a *Direktgutschrift*; the figure is the task's. The reading taken is that a *Direktgutschrift* is paid out of the declared surplus in the year it is declared, the amount the MindZV deducts from the RfB transfer [R6] [REG-R18], and that the anniversary that closes the year is the year's moment, since the declaration is annual. The structural fact behind it is the one the prudential section states: § 139 Abs. 1 VAG sends amounts earmarked for the *Überschussbeteiligung* out at once as *Direktgutschrift* or into the RfB [REG-R9]. No shipped point has been run (no shell), so the effect on the shipped points is not measured. The technical notes give the mechanics ("The Direktgutschrift").
113. **Anteiliger Überschuss beim Abgang im Jahr: a leaver is paid the pro rata share of the year's declared surplus for the months of the policy year that have run.** This is a task decision of 2026-11-27, not a finding. On a death or a surrender, or a call of footnote 62, in a month that is not the last month of its *Versicherungsjahr*, the claim carries the share `surplus_prorata_pp` of the surplus declared for that year, `surplus_credit_pp(k) + surplus_direct_pp(k)` (the allocated surplus and the *Direktgutschrift* of footnote 112). The share is the months of the year run up to the end of the exit month over twelve, so an exit at the end of the fourth month of a year pays a third of that year's declared surplus. In the last month of the year the share is zero, since that year's declared surplus is already in the closing balances or paid at the anniversary; the share therefore reaches the whole at the anniversary without a jump. It is paid in addition to the balances standing at the last anniversary, which are unchanged (footnotes 12, 25 and 111), and it is not taken into the *Stornoabzug*. It is paid under every *Überschussverwendung*, except that a death under `erlebensbonus` takes none, that surplus being paid at the *Ablauf* only (footnote 69). It is zero in the *Wartezeit* of the surplus (footnote 109). It is a payment to the leaver and not a balance of the continuing contracts, so no leg of `check_surplus_roll_fwd` carries it and no check cell is changed. The rule is **[std]**: no German wording located states a pro rata credit of the declared surplus on a mid-year exit; the reading of *anteilig* as the months of the year run is the task's. The technical notes give the mechanics ("The pro rata share of the surplus on an exit in the year"). No shipped point has been run (no shell), so the effect on the shipped points is not measured.
114. **Deckelung des Rückkaufswerts: where the *Rückkaufswert* exceeds the death claim of the month, only the death claim is paid and the rest is continued *beitragsfrei*.** This is a task decision of 2026-11-27, not a finding. On a surrender, and on a call of footnote 62, the value payable `surr_value_pp(t)` and `call_value_pp(t)` is capped at the death claim of the same month, `death_leg_pp(t)`: the Todesfallleistung after the premium deposit and the set-off, and, under `premium_refund` (footnote 82), not less than the premiums paid to date. Where the *Rückkaufswert* is above that claim the excess, `surr_excess_pp(t)`, is not paid in cash; only the death claim is paid, and the rest of the contract is continued *beitragsfrei*. The projection does not carry that continuation, so the excess is reported and is not an outgo, as the annuity of the share handed over at the *Ablauf* is not projected either (footnote 63). The cap also reaches the § 161 VVG suicide substitution, which pays the capped surrender value and so stays within the death claim. The cap compares the value after every deduction (the *Stornoabzug*, the open acquisition cost, the arrears, the deferred premiums, the loan, the premium deposit and the floors of footnotes 99 and 83), so it is the amount finally paid that is limited. It does not apply under the tariff of a `termfix` contract, whose death pays nothing. The switch is `surr_death_cap` = 1 in `param_tariff_type.csv`. The reserves, the § 169 value, the premium and the pricing equivalence are not changed, and no check cell is changed: `check_surr_floor` and `check_surr_nonneg` still assert only that the payable value is non-negative, which the cap preserves. Where the cap binds, the cash paid can fall below the § 169 value of the year; the continuation *beitragsfrei* is the part that carries it, and that is not projected. The rule is **[std]**: no German wording located states a cap of the *Rückkaufswert* at the *Todesfallleistung* with the excess continued as a paid-up contract; the rule is the task's. The technical notes give the mechanics ("The cap of the surrender value at the death claim"). No shipped point has been run (no shell), so the effect on the shipped points is not measured.
115. **Kriegsklausel: for 0,1 % of the deaths the *Rückkaufswert* is paid instead of the death benefit.** This is a task decision of 2026-11-27, not a finding. The share is `war_death_share` = 0,001 of `param_tariff_type.csv`. Of the deaths of a month, that share pays the value `surr_value_pp(t)` of a surrender in the same month, the *Rückkaufswert* after every deduction and floor of footnotes 99 and 114 and with the cap of footnote 114 (so it never exceeds the death claim), and the rest pays the death benefit as before, including the § 161 VVG suicide substitution of the first three policy years, which the war share takes on top of. The share applies in every policy year, not only in the first three, and under every tariff but `termfix`, whose death pays nothing; in the *Wartezeit* of the tariff `sterbegeld` the same value is paid on a war death instead of the premiums paid to date. The count of the deaths is not changed: the decrements, the reserves, the premium, the premium equivalence and the *Rückkaufswert* are not touched, and the surplus that the death benefit carries is released as the surrender releases it. The reinsurer does not cover the value paid on a war death, so its recovery of footnote 108 is reduced by the same share (`reins_recovery_pp`); the reinsurance premium is unchanged. With the surplus of the war death paid as on a surrender, the cash paid on a war death is the value of footnote 114, not the guaranteed sum with its surplus. The rule is **[std]**: no German wording located states the level of a war clause of an endowment, nor that the *Rückkaufswert* is paid on a war death in place of the sum; the 0,1 % and the substitution of the amount are the task's. The technical notes give the mechanics ("The Kriegsklausel (`war_death_share`)"). No shipped point has been run (no shell), so the effect on the shipped points is not measured.
116. **Monatlicher Rückkaufswert bei monatlicher Zahlweise: the guaranteed leg of a monthly payer is interpolated linearly between the anniversaries.** This is a task decision of 2026-11-27, not a finding. For a contract that pays its premium monthly (`instalments_mth` = 12), a surrender, a call or a § 161 VVG suicide substitution in a month between two anniversaries no longer pays the § 169 value of the last anniversary alone. The guaranteed leg is `G(k − 1) + (G(k) − G(k − 1)) × m / 12`, where `G(k)` is the § 169 value at the end of the policy year `k` (`res_guar_pp`), `k` is the policy year of the exit month and `m` the months of that year run by the end of the exit month, 1 to 11 in a month between anniversaries and 12 in the anniversary month, where it equals `G(k)` and so reaches the closing value without a jump. In the first month of a policy year it is `G(k − 1)` plus one twelfth of the year's accrual. The Stornoabzug of footnotes 39 to 41, 55 and 107 is taken from this leg as before, and the call of footnote 62 pays it without the Stornoabzug. The balances stay on the step at the last anniversary: the surplus balances, the bonus sum, the terminal bonus (footnotes 12, 25 and 111) and the pro rata share of the surplus (footnote 113). The gate of footnote 24, the § 169 floor of footnote 99, the reserves, the premium, the paid-up sum, the death, maturity and reinsurance benefits are not changed. Consequence, stated rather than hidden: on a *gezillmert* contract a monthly payer who surrenders in the first policy year is paid a part of that year's accrual of the guaranteed value instead of nothing guaranteed, whereas an annual payer still receives nothing guaranteed through the whole of the first year. The rule is **[std]**: § 169 Abs. 3 VVG strikes the value "zum Schluss der laufenden Versicherungsperiode", and a monthly *Zahlweise* makes that period monthly (§ 12 VVG), but the model has no monthly *Deckungskapital* and the tariff is defined on annual bases (technical notes, section "What the § 169 value does not resolve"); linear interpolation is the simplest reading of a value between two anniversaries, and no German wording located prescribes it. The switch `surr_month_interp` = 1 of `param_tariff_type.csv` turns it off, and the value of the last anniversary then stands for the whole year as before. No check cell is changed: `check_surr_floor` reads the value at the anniversary, where the interpolation equals the closing value, and `check_surr_nonneg` asserts only that the payable value is non-negative. No shipped point has been run (no shell), so the effect on the shipped points is not measured. The technical notes give the mechanics ("The monthly Rückkaufswert of a monthly payer").
117. **Widerruf: 1 % of the new contracts are revoked in their first month, and the premiums paid are refunded.** This is a task decision of 2026-11-27, not a finding. A contract in its first month (`duration_mth` = 0; a contract already in force at the valuation date is not revoked) is revoked under the *Widerruf* of § 152 VVG in the share `widerruf_rate` = 0,0100 of `param_tariff_type.csv` of the contracts in force, at the end of that month. The revocation is a lapse exit of the month, taken from the survivors of the month's deaths, so the deaths are not changed; it takes the policy out of the in-force, and the reserves are released as every lapse releases them. The revoked policy is paid the premiums paid to date, `prem_cum_pp` at the end of the month, which includes the premium of that month: all of them, with no *Stornoabzug*, no deduction of the open acquisition cost, no set-off of the premium deposit, the arrears or the policy loan, and no *Rückkaufswert*. The revocation is a claim of the month and carries the claim expense (`expense_claim_pp_once`, 120 EUR) as every lapse does. The *Stornohaftung* (footnote 104) applies to it as to a surrender, and the *Provisionsprüfung* (footnote 105) cuts the whole retained commission, since the premiums paid leave no room for it. The premium, the reserves, the first-order equivalence (which carries no lapse) and the *Rückkaufswert* are not changed, and no check cell is changed. In the monthly grid the first month's exit is ``1 - (1 - m)(1 - 0,01)``, where `m` is the monthly rate of the contract's own decrement in that month; the annual rate whose geometric twelfth is that is what `lapse_rate` returns in the month. The rule is **[std]**: the 1 % and the full refund of the premiums paid are the task's. The statutory measure is not established here: the corpus records for another product (fondsgebundene_rentenversicherung, product-spec.md, the *Widerruf* row) that § 152 Abs. 2 VVG repays the *Rückkaufswert* plus the unearned premium, a different amount where it falls below the premiums paid; that reading is not checked for this product and the full refund is open for legal review. The technical notes give the mechanics ("The Widerruf in the first month").
118. **Leistungsausschluss: for a fixed share of the deaths the *Rückkaufswert* is paid instead of the death benefit, where an exclusion of benefits is agreed.** This is a task decision of 2026-11-27, not a finding. The model point's `benefit_exclusion_id` selects the agreement: `none` (the neutral key, no exclusion), `ausschluss_a`, under which 10 % of the deaths pay the *Rückkaufswert* in place of the death benefit, and `ausschluss_b`, under which 25 % do. The shares are the column `death_surr_share` of the product's table `benefit_exclusion_table.csv`, one row per key. The value paid on an excluded death is the value `surr_value_pp(t)` of a surrender in the month of death, after every deduction and floor and with the cap of footnote 114, so it never exceeds the death claim; the rest of the deaths pay the death benefit as before, including the § 161 VVG suicide substitution and the Kriegsklausel of footnote 115, which the exclusion takes on top. The share applies in every policy year and under every tariff but `termfix`, whose death pays nothing. The count of the deaths, the reserves, the premium and the premium equivalence are not changed. The reinsurer does not cover the value paid on an excluded death, so its recovery of footnote 108 is reduced by the same share; the reinsurance premium is unchanged. No shipped point other than those carrying the exclusion is changed, and the neutral key leaves every figure as it was. The rule is **[std]**: no German wording located states the level of an agreed exclusion of benefits as a share of the deaths, nor that the *Rückkaufswert* is the amount paid on them; the 10 % and 25 % are the task's. The technical notes give the mechanics ("The agreed exclusion of benefits (`benefit_exclusion_id`)"). No shipped point has been run (no shell), so the effect on the shipped points is not measured.
119. **Dynamik des Beitrags und der Leistung: where an indexation is agreed, under `premium` the premium rises every year and each rise buys an additional sum, under `benefit` the sum insured rises every year and the premium buys it. This is a task decision of 2026-11-27, not a finding.** The rule acts only where the model point's `dyn_rate` is above 0 **and** its `dyn_form` is `premium` or `benefit`; with `dyn_rate` 0, whatever the `dyn_form`, nothing changes. Under `premium`, where it acts, at every anniversary after the valuation date (policy year `k` above the policy year of the valuation date, inside the premium term) the *Bruttobeitrag* rises by `dyn_rate` against the premium of the year before, so that the premium of year `k` is the premium of issue times `(1 + dyn_rate)` to the number of the increases up to `k`. The additional premium buys an additional sum insured by the equivalence principle on the bases of the contract (the first-order bases `prem` of the generation of the contract), at the age reached, over the remaining term and the remaining premium term, with the loadings of the premium and of the sum as the premium of issue carries them. Under `benefit` the sum insured of each anniversary rises by `dyn_rate` against the sum insured of the year before, and the premium rises by the premium that buys that additional sum by the same equivalence, on the same bases, at the age reached, over the same terms and with the same loadings; the level premium is the premium of issue plus these premiums. No acquisition cost and no surcharge of a sales channel is struck on an increase. The sum insured of a policy year is the sum insured at issue plus all the additional sums bought or given up to that year; it is the sum that the death, maturity and surrender benefits, the reserves and the risk surplus read. The reserve of each additional sum starts at zero at its anniversary and is built on the net premium of that sum, so the reserves roll forward as before; the surplus on the sum (*Terminbonus*, the bonus basis) stays on the sum of issue. The rule is built for a premium-paying contract as issued: a *Beitragsfreistellung*, a reinstatement, a *prem_buyout* top-up, a premium pattern other than `level` and a `prem_status` other than `paying` or `complete` raise `ValueError` where the dynamic acts. Only the increases are built; the end of the indexation (`dyn_end_m`), its rhythm (`dyn_step_form`) and its pause are left to later rules, which join the two cells that say whether the premium is raised in policy year `k` (`dyn_increase_year(k)`) and at what rate (`dyn_rate_year(k)`). The shipped points 21 and 24 carry the rate 0.03 with the form `benefit`, so under this rule their sums and premiums move; no other shipped point carries a rate, so no other shipped figure changes. The rule is **[std]**: no source states how an indexation is priced. The technical notes give the mechanics ("The dynamic of the premium").


### Termination and values

| Parameter | Representative value | Basis |
|---|---|---|
| *Rückkaufswert* and its floor | The *Deckungskapital* computed **by recognised actuarial rules**, on the ***Rechnungsgrundlagen der Prämienkalkulation*** — the pricing basis, not a current or reserving basis — **as at the end of the current *Versicherungsperiode***; and on *Kündigung* **at least** the *Mindestrückkaufswert*, the *Deckungskapital* obtained when the *angesetzte Abschluss- und Vertriebskosten* are spread **evenly over the first five contract years** | [R2] [REG-R28]; the even-spread reading **[std]** (21). **Generations 1942, 1967 and 1987 [std] (decision of 2026-11-26):** no *Rückkaufswert* is paid before three annual premiums have been paid; it is zero until then, with the reserves, the § 169 floor and the paid-up sum unchanged (footnote 24). **Monthly payers [std] (task decision of 2026-11-27):** between two anniversaries the guaranteed leg is interpolated linearly in the months run, the closing value being reached at the anniversary (footnote 116) |
| *Deckelung des Rückkaufswerts* (all generations) | Where the *Rückkaufswert* exceeds the death claim of the month (the *Todesfallleistung* after the set-off, not less than the premiums paid under the refund), on a surrender, a call or a § 161 suicide only that death claim is paid in cash; the excess is not paid and the rest of the contract is continued *beitragsfrei*, which is not projected; not under `termfix` (footnote 114) | **[std]**, task decision of 2026-11-27 (footnote 114) |
| *Stornoabzug* | Permissible **only if *vereinbart*, *beziffert* and *angemessen***; for generations 1994 to 2007 the deduction is 10 ‰ of the *riskierte Kapital* (footnote 39), for generations 1942, 1967 and 1987 2 % of the *noch ausstehende Beiträge* (footnote 40), and for the tariff `sterbegeld` a fixed 50 € per policy (footnote 41), the same conditions applying; a deduction for *noch nicht getilgte Abschluss- und Vertriebskosten* is **unwirksam**, with the burden of proof on the insurer (the open-cost deduction of footnote 32 conflicts with this and is open for legal review). *Beziffert* does **not** require a concrete euro amount at conclusion: an unambiguous calculation procedure free of *Ermessensspielraum* suffices, so a **capital-market-dependent** deduction is lawful in principle. A Sondervereinbarung with `special_terms_id` `sonder_a` waives the deduction altogether, in every generation (footnote 55); no deduction is taken either in the *Abrufphase* and in the last five policy years of the contract (footnote 107) | [R2] [R22] [R24] [REG-R28]; footnote 55 [std] |
| *Widerruf* (first month, all generations) | 1 % of the contracts in force in their first month are revoked at its end, under § 152 VVG, and are refunded the premiums paid to date (`prem_cum_pp`), with no *Stornoabzug* and no *Rückkaufswert*; an in-force point is not revoked | **[std]**, task decision of 2026-11-27 (footnote 117); the statutory measure of the refund is open |
| *Leistungsausschluss* (agreed per contract, `benefit_exclusion_id`) | `ausschluss_a`: 10 %, `ausschluss_b`: 25 % of the deaths pay the *Rückkaufswert* instead of the death benefit, in every policy year; the reinsurer's recovery is reduced by the same share; `none` (the neutral key) changes nothing (footnote 118) | **[std]**, task decision of 2026-11-27 (footnote 118) |
| *Dynamik des Beitrags und der Leistung* (agreed per contract, `dyn_rate` above 0 with `dyn_form` `premium` or `benefit`) | Under `premium` the premium rises at every anniversary after the valuation date inside the premium term by the rate against the premium of the year before, and each rise buys an additional sum by the equivalence principle at the age reached; under `benefit` the sum insured rises by the rate against the year before, and the premium rises by the premium that buys that additional sum by the same equivalence; `dyn_rate` 0 changes nothing (footnote 119) | **[std]**, task decisions of 2026-11-27 (footnote 119) |
| *Stornohaftung* (the intermediary's, not the policyholder's) | On a surrender in the first five policy years the *Abschlussprovision* is repaid pro rata, one sixtieth for each month of the five years still missing at the exit; the *Rückkaufswert* is not affected | **[std]**, task decision of 2026-11-27 (footnote 104) |
| *Provisionsprüfung* (the intermediary's, not the policyholder's) | On a surrender the *Abschlussprovision* still held after the Stornohaftung is cut where it, plus the *Rückkaufswert*, would exceed the *gezahlte Beiträge*; the *Rückkaufswert* is not affected | **[std]**, task decision of 2026-11-27 (footnote 105) |
| *Überschussanteile* on surrender | The accumulated *Überschussguthaben* is paid with the *Rückkaufswert*; the investment return earned and the *Überschussbeteiligung* are **included in** the calculation, and the value **can be below the premiums paid, especially in the early contract years**. Premium arrears are set off against the *Rückkaufswert*, the death benefit and the *Ablauf* (footnote 44), and so is a *Policendarlehen* (footnote 51). Under `tariff_id` = `vl` the payable value is at least half the *aufgelaufene Beitragssumme* from the start (footnote 83). **Generations up to 2007 [std] (decision of 2026-11-27):** the payable value is at least half the *ungezillmerte Deckungskapital*, where the gate is open (footnote 99) | [S11] [R4]; footnotes 44, 51, 83 and 99 [std] |
| *Abrufphase* (`call_from_m`) | From the policy month `call_from_m`, one fifth of the contracts in force a year are called, paid the *Rückkaufswert* **without the *Stornoabzug*** with the *Schlussüberschussanteil* accrued so far; the surrender continues alongside, and the final policy year is not called | **[std]** (62); the amount is the surrender value of footnote 62 |
| *Beitragsfreistellung* | Conversion into a *prämienfreie Versicherung* **at any time, with effect for the end of the current *Versicherungsperiode***, **provided the agreed *Mindestversicherungsleistung* is reached**, the reduction being available **in whole or in part** (partial: footnote 43). Below the minimum the insurer must instead **pay the *Rückkaufswert* including *Überschussanteile* under § 169** — the election **becomes a surrender**. Under `tariff_id` = `vl` the paid-up sum is at least half the premiums paid to the election (footnote 83) | [R3] [REG-R28]; partial [S7]; the vl floor **[std]** (83) |
| *Beitragsfreie Versicherungssumme* | Computed by recognised actuarial rules, on the *Rechnungsgrundlagen der Prämienkalkulation*, **on the basis of the *Rückkaufswert* under § 169 Abs. 3 bis 5** — so it **inherits the five-year spreading floor** — and **stated in the contract for each *Versicherungsjahr***; *Prämienrückstände* are netted at the same date. For a contract already *beitragsfrei* at the valuation date, the sum in force is the Bestandswert `paid_up_si_init` (footnote 42), not one derived from the election | [R3] [REG-R28]; footnote 42 [std] |
| *Mindestversicherungsleistung* level | 5,000 EUR | **not established**; **[std]** (22); the level is the task decision of 2026-11-27 (Mindestsumme), in place of 2,500 EUR |
| Insurer termination for arrears | Where the insurer terminates, the insurance is **automatically converted to *prämienfrei***, and in the § 38 Abs. 2 premium-default case the insurer owes what it would have owed had the contract been paid-up at the claim date. German lapse is therefore a **three-way decrement** — surrender, *Beitragsfreistellung* and premium-default conversion — and the implementation models the first as a decrement, the second as a scheduled election and the third **not at all**, §§ 37 and 38 VVG never having been researched (gap 20) | [REG-R28] [REG-R30]; **not modeled** |
| Not researched, and therefore not asserted | **§§ 37/38 VVG** (arrears). The 30-day *Widerruf* of **§ 152 VVG** is now modelled as a task decision (footnote 117), its statutory measure of the refund not researched. **§ 168 VVG** (the *Kündigung* right and its timing) was read in the re-verification pass with the rest of VVG Kapitel 5, but nothing here is drawn from it. What the corpus does establish is that the value is struck **at the end of the current *Versicherungsperiode*** | gap 20, narrowed; [R2] |
| Supervisory override | Guarantees sit under two write-down powers: a fund-level **5 %** cap under § 222 VAG and an uncapped reduction under § 314 VAG, which also lets the supervisor **temporarily prohibit the *Rückkauf*** | [REG-R12]; **not modeled** |

21. "Gleichmäßige Verteilung der angesetzten Abschluss- und Vertriebskosten auf die ersten fünf
    Vertragsjahre" [R2] admits two implementations: a **straight-line** amortisation of the charged
    acquisition cost in five equal instalments, and a **five-year Zillmerung** annuitising it over a
    five-year premium-paying period. The composite takes the straight-line reading, which is what the
    words literally say; the difference is quantified in `technical-notes.md`, where it is a pitfall.
22. Neither the *Mindestversicherungsleistung* itself nor any carrier's level was established. The
    5,000 EUR level is a task decision of 2026-11-27 (Mindestsumme): a *Beitragsfreistellung* is granted
    only where the *beitragsfreie Versicherungssumme* reaches 5,000 EUR, and below it the *Rückkaufswert*
    is paid. It replaces the earlier 2,500 EUR, which was the lower of the two minimum sums the fused
    consumer summary reports, used only as an order of magnitude — and footnote 3 records that those
    figures probably belong to a different product. One model point is written so the test **fails** and the paid-up election converts into a
    surrender, because that branch of § 165 is the one an implementation forgets [R3].

---


## Contractual mechanics

### Überschussbeteiligung — the entitlement, the base and the timing

§ 153 Abs. 1 VVG gives the policyholder a **right** to participate in the *Überschuss* and in the
*Bewertungsreserven*, excludable only by express agreement and only in whole; § 153 Abs. 2 requires
the insurer to operate it by a ***verursachungsorientiertes Verfahren***, or by other comparable
appropriate distribution principles [R1] [REG-R24]. The statute **names the principle and does not
prescribe the algorithm**, which is exactly why the declared rates are insurer-discretionary and why
every level in delib is **[std]** unless a *Tarifblatt* supplies one; the BGH tied that Absatz to
§ 138 Abs. 2 VAG in IV ZR 436/22 of 18 September 2024 [REG-R24] [REG-R8]. A model allocating surplus
**in proportion to each contract's own reserve** is implementing a causation-oriented procedure.

Four wordings fix the base and three fix the timing, and they no longer agree on the second.
**The base is the contract's own reserve.** The *Ertragsanteil* is "in Prozent des maßgeblichen
Deckungskapitals" [S7]; the *Zinsüberschussanteil* is the reserve "um ein Jahr mit dem Rechnungszins
abgezinste" multiplied by the declared rate [S18]; the *Zinsüberschussanteile* are declared in percent
of the reserve and booked into it [S9] [S3]. Both endowment wordings pair that interest component with
a **risk** component on a different base — ‰ of the sum insured and % of the risk premium at Gothaer,
the *Risikojahresbeitrag* at VPV — which is why the model's single reserve-proportional credit is a
[std] simplification of a two-part declaration. **The timing is the balance date**: die Bayerische
allocates at each *Bilanztermin*, being 31 December, and at the end of the accumulation phase, booking
into the *Deckungskapital* [S9] — an annuity wording, a provenance stated wherever the rule is used —
while Gothaer allocates at the policy's own *Stammtag* [S7] and VPV at the start of the policy year
[S18]. **The waiting period varies and the model takes the shortest**: none at die Bayerische ("Der
Anspruch auf Überschussbeteiligung beginnt sofort mit dem Versicherungsschutz") [S9], one year at VPV
[S18], three years for Gothaer's tariff group A [S7] and for Debeka's *Zinsüberschussanteile* [S3].
`surplus_credit_pp` running from `t_start()` is therefore a **[std]** choice among three observed
conventions, not the single sourced fact it was recorded as. For the tariff `vl` a Wartezeit of two policy years is set by the task (footnote 109); the group tariff (`tariff_tier` = `kollektiv`) has none. **The level is discretionary and may be
zero**: it cannot be guaranteed and depends on capital-market development, the insured risk and costs
[S1] [S3], and "Die Leistung aus der Überschussbeteiligung kann auch Null Euro betragen" [S9] [S1] — the cleanest
sourced justification in the corpus for treating the surplus rate as an insurer-discretionary current
assumption. Carriers and commentators decompose the surplus into four components [S16] [S15] [S17] [R28]:

| Component | Arises when | Minimum policyholder share |
|---|---|---|
| *Zinsüberschuss* | the investment return exceeds the guaranteed *Rechnungszins* | "90 Prozent der nach § 3 Absatz 1 anzurechnenden Kapitalerträge **abzüglich der rechnungsmäßigen Zinsen**", § 6 Abs. 1 MindZV [R6] [REG-R18] |
| *Risikoüberschuss* | mortality experience is better than priced | 90% of the *Risikoergebnis*, raised from 75% by the LVRG with effect from 7 August 2014 [R6] [REG-R18] [REG-R20] |
| *Kostenüberschuss* | the book is administered more cheaply than loaded | MindZV: 50% of the *übriges Ergebnis*, of which the cost result is the main part [R6] [REG-R18] |
| *Schlussüberschussanteil* | long-run results not fully allocated during the term | **no statutory minimum established** [S16] |

**What § 6 Abs. 1 deducts is the *rechnungsmäßige Zinsen* — the technical interest already owed to
the contracts — and that is how the guarantee is taken off the top before the policyholder's interest
share is struck** [R6] [REG-R18]. (The instrument was read for this pass; the *Aufwand für die
Diskontierung der Deckungsrückstellung* recorded here previously is not what § 6 Abs. 1 says.) The
framings differ and the MindZV's is the one to cite: consumer sources say "half of the
*Kostenüberschuss*" and cite it, wrongly, to § 153 Abs. 3 VVG [S16], where § 8 MindZV requires 50 % of
the wider *übriges Ergebnis*, so any statement that the cost surplus specifically carries a 50 %
minimum is [unverified] (gap 6). And **these are minimum allocations to a
provision, not to a contract**: the *Rohüberschuss* reaches the RfB first, the minimum is computed
separately for *Altbestand* and *Neubestand* [R6] [REG-R10] [REG-R11] [REG-R18], and between the RfB
and the policy sits the insurer's annual, discretionary declaration [S3] [S9]. A delib model projects
the **output** of that policy and **must not present the 90/90/50 quotas as if they determined it**.

### Überschussverwendung — how the allocated surplus is applied

Four systems are named, the system is fixed at conclusion, and the precise rules are in the
*Versicherungsbedingungen*, which must be attached to every contract [R28] [S15]:

1. ***Verzinsliche Ansammlung*** — the *Überschussanteile* accumulate with the insurer, bear interest
   at an *Ansammlungszinssatz* (0,2 points below the *Gesamtverzinsung*, never below the *Rechnungszins*, footnote 110), and are paid at termination with the guaranteed *Versicherungssumme*;
   they compound and so raise the maturity benefit [R28], which [S18] states in a wording: the
   *laufende Überschussanteile* "werden verzinslich angesammelt und zusammen mit einer garantierten
   Leistung ausbezahlt". This produces a separate, visible balance, which the GDV model
   *Standmitteilung* reports as the "Bisher erreichte einmalige Zahlung aus laufender
   Überschussbeteiligung" beside the guaranteed part [S2].
2. ***Bonussystem* (*Summenzuwachs*)** — the surplus buys **additional paid-up insurance**, so the sum
   insured itself grows. The corpus does not spell out the purchase mechanics but states the
   consequence precisely: **"compared with the *Bonussystem*, the *verzinsliche Ansammlung* leads to a
   higher payment at maturity, while the *Bonussystem* produces higher death benefits"** [R28] — the
   discriminating test between the two in a projection.
3. ***Beitragsverrechnung*** — the allocation is set off against the premium, so the policyholder pays
   only part of it [R28]. In a projection this **reduces the premium cash flow rather than raising the
   benefit**, which changes the sign of the surplus in the cash flow statement.
4. ***Anlage in Fondsanteilen*** — not established by any search result; [unverified]. Carried as a variant of this model under `surplus_use` = `fonds` at a 4 % growth rate (footnote 68), a task decision and not a carrier's system.

The corpus says that as a rule either the first or the second applies [R28] and **does not say which
is more common**. The composite runs *verzinsliche Ansammlung* as the **[std]** base case, and the
retrieved wordings support that choice from three directions: VPV accumulates the *laufende
Überschussanteile* with interest and pays them with the guaranteed benefit [S18]; Gothaer offers
*Verzinsliche Ansammlung* as the first of its four named systems and describes *Gewinnsystem BE* as
the one that "vor allem die Leistung Ihrer Versicherung im Erlebensfall verstärkt" [S7]; and die
Bayerische books its *Zinsüberschussanteile* straight into the *Deckungskapital*, calling that form
*Kapitalzuwachs* [S9]. The other two systems are carried as variants.

### The laufende Verzinsung is not a surplus rate on top of the guarantee

This is the commonest arithmetic error in describing a German contract and it is a numbered pitfall in
every affected delib product. The ***laufende Verzinsung*** is the *Garantieverzinsung* **plus** the
*laufende Zinsüberschussbeteiligung*, so a declared 2,70 % on a 1,00 % guarantee implies a **1,70 pp**
surplus credit, not 2,70 pp on top of 1,00 pp [REG-R53]. The rates the research established:

| Basis | Rate | Year | Tag |
|---|---|---|---|
| Allianz, "klassische Lebens- und Rentenversicherungen", *laufende Verzinsung*, held constant | 2.70% | **2025** | [R26] |
| Allianz *Perspektive*, *laufende Verzinsung* | 2.80% | 2025 | [R26] |
| Alte Leipziger, klassische Rentenversicherung, laufend / total | 2.25% / 2.45% | 2025 | [R26] |
| LVM, laufend / total | 2.40% / 3.10% | 2025 | [R26] |
| Market average, klassische private Rentenversicherung, laufend / total | 2.62% / 3.23% (2026); 2.53% / 3.19% (2025) | 2026 / 2025 | [R25] |
| Market average, *Neue Klassik*, laufend / total | 2.65% / 3.32% | 2026 | [R25] |
| Market average, Klassik / Neue Klassik | 2.53% / 2.58% | 2025 | [REG-R53] |
| Market average, 2026, **three incompatible figures** | 2.6–2.7% / 2.87% / 2.54% | 2026 | [REG-R53] |
| *Höchstrechnungszins* | 1.00% | from 2025-01-01 | [R7] [REG-R15] |

**The critical caveat, sharpened by retrieval: not one of these rates is an endowment rate.**
Assekurata's figures are stated by Assekurata itself to be "in der klassischen privaten
Rentenversicherung" [R25]. The 2,70 % the composite uses is **not** on any Allianz page — the three
retrieved Allianz pages state only the 1,00 % *Garantiezins* — but is procontra's report of Allianz's
declaration for "die klassischen Lebens- **und** Rentenversicherungen", i.e. a combined book, and for
**2025**, not 2026 [R26]. So the composite's `decl_rate` is anchored to a one-year-old trade-press
figure for a book that mixes the two products, and **that the endowment shares the annuity's rate is
[unverified]** (gap 2). It is still the closest thing in the corpus to a manufacturer declaration
touching an endowment book, and it sits at the top of a band running from 2,25 % to 2,65 % on the
retrieved evidence, which is why it is kept. For 2026 about **one in three** insurers raised the
*Überschussbeteiligung* [R26]; the caution in the rest is attributed by Assekurata to "weiterhin
vorhandene *stille Lasten* in den Kapitalanlagen sowie vorsichtige Prognosen zur Zinsentwicklung",
and only **eleven** of the companies it surveys still write classic private annuities as new business
at all [R25]. For orientation, § 154 VVG requires a *Modellrechnung* at three rates set by
§ 2 Abs. 3 VVG-InfoV — the *Höchstrechnungszins* × 1,67, and that rate ± one percentage point
[REG-R25] — so at 1,00 % the statutory triple is **1,67 % / 2,67 % / 0,67 %**, and the composite's
2,70 % sits a hair above the middle rate of a German insurer's own statutory illustration.

### Deckungskapital, Zillmerung and the Bewertungsreserven

The ***Deckungskapital*** is the amount that **should** be held to provide the guaranteed benefits;
the ***Deckungsrückstellung*** is the balance-sheet quantity of the amount actually held [R28], and
**delib projects the former and references the latter without specifying it**. It is computed
**prospectively**, at the *Rechnungszins*, on the ***Rechnungsgrundlagen der Prämienkalkulation*** —
the first-order basis, not a current or market basis [R2] [R28] [REG-R47] [REG-R54]. Under § 341f HGB
the *Deckungsrückstellung* is formed at the *versicherungsmathematisch berechneter Wert*, including
profit shares already allocated but **excluding *verzinslich angesammelte Überschussanteile***, and
after deducting the present value of future premiums [REG-R54] — which is exactly why the
*Überschussguthaben* is a separate balance in this model and not part of the reserve.

A **manual correction** of the opening reserve, the column `manual_adj_pp_init`, is added to the *Deckungskapital* at the
valuation date and carried in it from there on, as footnote 57 sets out. It is a reserve item that works through the surplus, not
a payment, and it does not enter the § 169 value.

***Zillmerung*** offsets a contract's one-off acquisition costs against its first premiums. The
***gezillmerte Nettoprämie*** is the annual premium whose present value equals that of the benefits
**plus** the *zillmerfähige Abschlusskosten*; the *Deckungskapital* is correspondingly **reduced by
the present value of the acquisition costs not yet recovered**, so **in the early years a negative
*Deckungskapital* arises** [R28]. The cost is incurred at once because insurers "compensate their
distribution partners with an *Abschlussprovision* as a share of the contractually agreed
*Beitragssumme* at conclusion of the contract, **regardless of whether the customer has already paid
that premium sum**" [R28-family]. And ***Zillmerung is a per-tariff choice a German insurer makes and
publishes***: die Bayerische publishes a *gezillmert* edition (B 520127) and a non-*gezillmert* one
(B 520136) of the **same** tariff [S9], so the implementation must run with *Zillmerung* off too.

The ***Bewertungsreserven*** leg sits alongside the reserve and is not projected. § 153 Abs. 3 VVG
requires the insurer to determine them anew each year, allocate them by a causation-oriented
procedure, and **on termination allocate and pay out half of the amount then determined** [R1]
[REG-R24]; § 139 VAG then cuts that back, permitting participation by **exiting** policyholders **only
to the extent the *Bewertungsreserven* exceed any *Sicherungsbedarf*** — the sum, over contracts with
an *überhöhter Rechnungszins*, of the actuarially valued interest obligation less the
*Deckungsrückstellung* [R8] [REG-R9]. The hinge is § 153 Abs. 3 Satz 3 VVG in its LVRG form [R1]
[REG-R20] and the leading decision **BGH, 20 January 2021, IV ZR 318/19**, which held the cut-back
lawful [R23] [REG-R36]. The base run sets the participation to **zero** (footnote 13) because it is
**path- and balance-sheet-dependent in a way a gross cash flow model cannot reproduce** [REG-R24].

### Rückkaufswert and Stornoabzug — § 169 VVG

The claim arises on termination, **in particular by *Kündigung*, *Rücktritt* or *Anfechtung*** [R2];
also where the insurer is *leistungsfrei* for *Selbsttötung* [R4] and where a *Beitragsfreistellung*
request fails the *Mindestversicherungsleistung* test [R3]. The calculation rule, as the search
summary reported § 169 Abs. 3 VVG, is five requirements at once: a ***Deckungskapital***; computed **by
recognised actuarial rules**; on the ***Rechnungsgrundlagen der Prämienkalkulation***; struck **at the
end of the current *Versicherungsperiode***, not at the cancellation date; and, **on *Kündigung***,
floored by the ***Mindestrückkaufswert*** — the *Deckungskapital* obtained when the *angesetzte
Abschluss- und Vertriebskosten* are spread evenly over the first five contract years [R2] [REG-R28].
For *fondsgebundene* and certain other classes the value is instead a ***Zeitwert*** [R2]; **that
branch governs delib product 3 and not this one.**

**The five-year spreading and the 25 ‰ cap are different rules and delib keeps them apart.** One
search summary conflated them, stating that "according to § 169 Abs. 3 VVG the applied acquisition and
distribution costs must be spread over at least the first five years and must not exceed 2,5 % of the
contractual *Beitragssumme*". They do not come from the same instrument: **§ 169 Abs. 3 VVG fixes *how*
the costs are spread for the surrender floor** — a floor on the **value** — while **§ 4 DeckRV fixes
*how much* may be zillmered at all** — a cap on the **charge** [R2] [R7] [REG-R16] [REG-R28] (gap 5).
A model carrying a zillmerised reserve applies both separately, the tighter binding.

The *Stornoabzug* is subject to three cumulative conditions — ***vereinbart*, *beziffert* und
*angemessen*** — and a deduction for *noch nicht getilgte Abschluss- und Vertriebskosten* is **void**,
with the burden of proof on the insurer [R2] [REG-R28]; that last limb stops an insurer recovering
through the deduction what the five-year spreading denies it. On *Bezifferung* the BGH has held that
the requirement does **not** compel a concrete euro amount at conclusion: **an unambiguous calculation
procedure suffices, provided it leaves the insurer no *Ermessensspielraum* and is free of unilateral
determination rights**, so a capital-market-dependent deduction is lawful in principle and need not be
a constant [R22]. **The citation is now established**: BGH, judgment of **18 March 2026**, Az.
**IV ZR 184/24**, holding the clause to satisfy § 169 Abs. 5 Satz 1 VVG and not to offend § 307
Abs. 1 Satz 2 BGB — "Vielmehr kann der Versicherer auch auf die Regelung eines Berechnungsverfahrens
für den Stornoabzug zurückgreifen" — and remitting the *Angemessenheit* question to the OLG Koblenz
[R22]. The rider about *Ermessensspielraum* is not in the retrieved reports and is dropped. The **older line** required the deduction to be *eindeutig erkennbar*
and struck down clauses that failed to distinguish the *Rückkaufswert* from the *Stornoabzug*, left it
to discretion, or named it only after the *Kündigung* [R24] — **the historical reason delib treats the
*Stornoabzug* as a contractual, pre-declared schedule.**

### Beitragsfreistellung — § 165 VVG

The policyholder may **at any time, with effect for the end of the current *Versicherungsperiode*,
demand conversion into a *prämienfreie Versicherung***, provided the agreed
*Mindestversicherungsleistung* is reached [R3] [REG-R28]. **If it is not reached**, the insurer must
instead pay the *Rückkaufswert* including *Überschussanteile* under § 169 — **below the minimum the
paid-up election becomes a surrender**, and a model that offers *Beitragsfreistellung* without the test
is wrong [R3]. The ***beitragsfreie Versicherungssumme*** is calculated by recognised actuarial rules,
on the *Rechnungsgrundlagen der Prämienkalkulation*, **on the basis of the *Rückkaufswert* under § 169
Abs. 3 bis 5**, and **must be stated in the contract for each *Versicherungsjahr*** [R3] [REG-R28] — so
it is a **function of the surrender value**, **inherits the five-year spreading floor**, and is
**contractual and tabulated at issue** rather than computed at the election.

Both routes are struck at period end and run off the same *Rückkaufswert* base [R2] [R3], but
*Beitragsfreistellung* **keeps the contract alive** with a reduced sum insured, keeps the policyholder
participating in surplus, and pays nothing now, while *Kündigung* **ends** the contract, pays now, and
— uniquely — attracts the *Mindestrückkaufswert* floor § 169 Abs. 3 expresses for the *Kündigung* case
[R2]. The paid-up route also **loses attached *Zusatzversicherungen*** [R3], and the reduction may be
**in whole or in part** [S7]. GDV's headline *Stornoquote* **counts conversion to *beitragsfrei* as
part of the lapse rate** [R20], so that figure is not a surrender rate.

### Selbsttötung — § 161 VVG

In an insurance for the event of death the insurer is ***leistungsfrei*** if the *versicherte Person*
**intentionally takes her own life before three years have elapsed since conclusion**, unless the act
was committed in a state excluding free determination of the will caused by a *krankhafte Störung der
Geistestätigkeit*; the period may be **extended by individual agreement**, and by implication not
shortened; and **where the insurer is *leistungsfrei* it must nevertheless pay the *Rückkaufswert*
including *Überschussanteile* under § 169** [R4] [REG-R26]. **The German rule is a benefit
substitution, not a forfeiture** — unlike art. L. 132-7 of the French Code des assurances, where the
cover is *de nul effet* in the first year and there is no surrender value to fall back on. In a
projection a suicide inside the window is a **surrender-value payment, not a nil payment**, a
duration-dependent *benefit definition* rather than a rate adjustment [REG-R26]. Whether any carrier
extends the period was not established; no carrier's suicide clause was obtained.

---

## Riders and options

**In scope (modeled or parameterized).** The three *Überschussverwendung* systems the corpus
establishes [R28], as a model-point enum with the base run on *verzinsliche Ansammlung* and one point
on each of the others; the ***abgekürzte Beitragszahlungsdauer***, as a `prem_term_m` shorter than
`policy_term_m` [S3] [R28-family]; the ***Einmalbeitrag***, as `prem_term_m = 12` [REG-R53]; the
***Beitragsfreistellung*** election of § 165 VVG, as a scheduled policy year with both branches of the
*Mindestversicherungsleistung* test exercised [R3]; the ***Stornoabzug***, as a pre-declared duration
schedule [S3] [R22] [R24] [R30]; the ***Risikozuschlag***, as a multiplier on the risk premium [R5];
the ***Zillmerung*** switch, because one carrier publishes both editions of one tariff [S9]; and the
***Beteiligung an den Bewertungsreserven***, as a parameter set to zero in the base run [R1] [R8], and cut to zero for a *Rechnungszins* above 2,0 % (footnote 72).

**Out of scope, and said so.** The ***Beitragsbefreiung*** of the disability rider is in scope (footnote 89): the waiver of premium with its own rate and incidence (footnote 89), and the disability annuity `di_rider_annuity` (footnote 91), and the care annuity `care_rider_annuity` (footnote 95), and the survivors' annuity `survivor_rider_annuity` (footnote 96). The ***Berufsunfähigkeits-Zusatzversicherung*** beyond that waiver and that annuity and every other
*Zusatzversicherung* but the care annuity (footnote 95), separate covers with their own decrements which § 165 VVG's practical note
records are **regularly lost on *Beitragsfreistellung*** [R3]; the ***Abtretung***, which no located German endowment wording describes (the ***Beleihung***
is in scope since footnote 51, the ***Unfall-Zusatzversicherung*** since footnote 92, the ***Risikozusatz*** since footnote 93); the ***Kapitalwahlrecht* / annuitisation option at the *Ablauf***, beyond the share of footnote 63, because no located
wording sets one out and no *Rentenfaktor* for an endowment was established; the annuity that the share buys is not
projected (the annuity chassis is `products/klassische_rentenversicherung/`); the ***Anlage in Fondsanteilen*** system beyond the variant of footnote 68, which no source
mentions [unverified]; ***Dynamik*** beyond the rises of footnote 119 (its end, rhythm and pause), which would reprice sum and premium together on an exogenous
index; and the ***Vorwegabzug*** of the *Bewertungsreserven* before termination, which § 153 Abs. 3
permits by agreement [R1] and no carrier document evidences.

---

## Variations across insurers

Retrieval reshaped this table more than any other part of the specification. Seven carriers now
produce a document; **three of them produce quantified terms**; and, decisively, **only two of the
documents are endowment wordings at all** — Gothaer [S7] and VPV [S18]. The three Debeka
*Bedingungswerke* turned out to be deferred annuities with fund components, and Debeka's own document
library lists no endowment AVB under its live *Kapitalbildende Lebensversicherung* heading [S6].
Nineteen of the twenty-six named carriers produced nothing at all, and **no URL was guessed for any
of them**.

| Feature | Debeka [S3] [S4] [S5] [S6] | Allianz [S11] | Gothaer [S7] | die Bayerische [S8] [S9] | VPV [S18] | ERGO [S12] | ÖSA [S10] |
|---|---|---|---|---|---|---|---|
| Endowment AVB located | **no** — the three *Bedingungswerke* are deferred annuities with fund components | no | **yes**, 12 pp., version 05.12.2011 | URL only, 404 | **yes**, 26 pp., edition 01.2019 | no | no |
| Edition dates, wording length | all three 2026-07-01; 21 / 19 / 18 pp | n/a | 2011-12-05; 12 pp | 2022 / 2025, annuity siblings, 14 pp each | 2019-01; 26 pp incl. *Verbraucherinformationen* | n/a | 3 pp (BIB) |
| Surplus base published | yes, for the annuity: % of *Deckungskapital* at the start of the month, **monthly**, from year 3 | no | **yes** — *Ertragsanteil* in % of the *Deckungskapital*, *Risikoanteil* in ‰ of the sum insured and % of the risk premium | yes, for the annuity: booked into the *Deckungskapital* | **yes** — reserve discounted one year at the *Rechnungszins* × declared rate; risk surplus on the *Risikojahresbeitrag* | no | no |
| Surplus timing published | yes — monthly, deferred to year 3 | no | **yes** — annually at the *Stammtag*; tariff group A deferred three years | **yes** — 31 December *Bilanztermin*, accruing monthly, no waiting period | **yes** — start of the policy year, one-year *Wartezeit* | no | no |
| Declared *laufende Verzinsung* | not established | 2.70% for **2025**, and only via [R26] — **not on any Allianz page** | not established | not established | not established | not established | not established |
| *Stornoabzug* published | **yes** — 5 % of the *Deckungskapital* + 0/5/10/15 % by *Kapitalmarktsituation*, both decaying to nil over the last 10 years | no | yes, qualitatively; amount in the *Garantiewerttabelle* | **yes** — 50 € + 0,15 % of premiums paid × years remaining | **yes** — 100 € + 0,2 % of (*Versicherungssumme* − *Rückkaufswert*) | no | no |
| *Zillmersatz* visible | no | no | **yes — 4 %**, the pre-LVRG 40 ‰ ceiling | yes — 2,5 %, both editions | yes — 2,5 % | no | no |
| Paid-up clause visible | yes | no | **yes** — full or partial, floor 1.500 EUR | yes — floor 25 EUR monthly annuity | yes | no | no |
| *Selbsttötung* window | n/a | no | **two years**, shorter than § 161 VVG | not established | not established | no | no |
| Product-level cost figures | no | no | no | no | no | no | **yes** — RIY 5,3 % p.a. at 20 years |
| PRIIP-BIB located | no | no | no | no | no | no | **yes** |

Parameter ranges, where more than one observation exists:

| Parameter | Observed range | Who sits where | Tag |
|---|---|---|---|
| *Höchstrechnungszins* by cohort | 0.25% – 4.00%, currently 1.00% | market-wide, by year of issue | [R7] [REG-R15] |
| Declared *laufende Verzinsung* | 2.25% – 2.80% at named carriers (2025); 2.62% annuity market average (2026) | Allianz 2.70% at the top of the named range, Alte Leipziger 2.25% at the bottom; "Neue Klassik" 2.65% | [R25] [R26] [REG-R53] |
| *Höchstzillmersatz* by cohort | 40 ‰ (4 %) before 2015, 25 ‰ (2,5 %) from 1 January 2015 | Gothaer's 2011 wording at 4 %, die Bayerische and VPV at 2,5 % | [R7] [S7] [S9] [S18] [REG-R16] |
| *Ratenzahlungszuschlag* | 2% half-yearly / 3% quarterly / 5% monthly | market convention, no carrier attribution | [R28] |
| *Stornoabzug* | **three incompatible bases**: 0–20% of the *Deckungskapital*; 50 € + 0,15 % of premiums × years remaining; 100 € + 0,2 % of (sum insured − reserve) | Debeka (sub judice), die Bayerische, VPV | [S3] [S9] [S18] [R22] [R30] |
| Surplus *Wartezeit* | none / one year / three years | die Bayerische / VPV / Gothaer tariff group A and Debeka | [S9] [S18] [S7] [S3] |
| *Verwaltungskostenquote*, 2024 | under 2% to over 4%, average 2.19% or 2.4% | whole-book ratios, market-wide | [REG-R53] |
| *Effektivkosten* | "über vier Prozent" in individual cases on 2021 new business; 5,3 % p.a. at 20 years on one BIB model case | BaFin survey; ÖSA | [R18] [S10] |
| Contract term as sold; *Stornoquote* | 12 years (tax minimum) to 40 years; 2.56% (GDV headline, count, 2023) | market-wide; the GDV measure is neither endowment-specific nor by duration | [R10] [S12] [S13]; [R20] |

Three observations follow, and each shapes a composite choice.

1. **The surplus base is now published by four carriers and they agree on it.** The interest surplus
   is a percentage of the *Deckungskapital* at Gothaer, VPV, die Bayerische and Debeka [S7] [S18]
   [S9] [S3], and VPV states the base precisely — the reserve discounted back one year at the
   *Rechnungszins*. What they differ on is **timing**: none at die Bayerische, a one-year *Wartezeit*
   at VPV, three years at Gothaer's tariff group A and at Debeka. Composite: the reserve base, annual
   period-end crediting, and **no** waiting period, the last being a [std] choice among three observed
   ones rather than the single observation it was recorded as.
2. **No carrier publishes a declared rate for an endowment book.** The 2,70 % the composite runs is
   trade-press reporting of Allianz's 2025 declaration for a combined classic life-and-annuity book
   [R26], with the endowment identity [unverified] (gap 2). Three carriers publish a *Stornoabzug*,
   on three different bases, and one of the three is sub judice [S3] [S9] [S18] [R22] [R30].
   Composite: a declining **[std]** schedule on the reserve, which is one of the three shapes and the
   only one the model's state variables can express without new columns. The vintage spread the
   Debeka triple was cited for does not exist — the three wordings share one edition date — and the
   cohort argument is carried instead by DeckRV § 2 Abs. 2 and § 4 Abs. 4, which fix both ceilings at
   conclusion for the whole term [R7], and by Gothaer's 4 % clause [S7].
3. **What does not vary is legal rather than commercial**: participation as an all-or-nothing statutory
   default [R1]; the § 169 calculation rule and its five-year floor [R2]; the § 165 paid-up right and
   its *Mindestversicherungsleistung* test [R3]; the § 161 three-year window paying the *Rückkaufswert*
   [R4]; and the 25 ‰ *Höchstzillmersatz* [R7]. Every one is a statutory fact.

---

## Regulatory context

**Contract law — the VVG.** The product sits in **Kapitel 5 (Lebensversicherung)** of the VVG 2008,
whose provisions are **halbzwingend** under § 171 [R1] [R4] [REG-R22]. Five articles do nearly all of
the work: **§ 153** (*Überschussbeteiligung*: an entitlement excludable only in whole, allocated by a
*verursachungsorientiertes Verfahren*, the *Bewertungsreserven* redetermined annually and half
allocated on termination) [R1] [REG-R24]; **§ 169** (*Rückkaufswert*: the *Deckungskapital* on the
pricing basis at the end of the current *Versicherungsperiode*, floored on *Kündigung* by the
five-year-spread *Mindestrückkaufswert*, with a *Stornoabzug* only if *vereinbart*, *beziffert* and
*angemessen*) [R2] [REG-R28]; **§ 165** (*prämienfreie Versicherung*: the conversion right, the
*Mindestversicherungsleistung* test, the paid-up sum computed on the § 169 value and tabulated per
*Versicherungsjahr*) [R3] [REG-R28]; **§ 161** (*Selbsttötung*: three years, extendable, with the
*Rückkaufswert* payable) [R4] [REG-R26]; and **§ 19** (*vorvertragliche Anzeigepflicht*, with
retrospective adjustment as the usual remedy and five- and ten-year limits) [R5] [REG-R30]. Alongside
them **§ 154** requires a *Modellrechnung* at three interest rates and **§ 155** an annual
*Standmitteilung* in *Textform* disclosing to what extent the profit participation is guaranteed
[REG-R25] — which is why a published *Standmitteilung* specimen is a legitimate primary-source class
here [S2]. **Three provisions the product depends on were never researched** — **§ 152**,
**§§ 37 and 38** and **§ 150** — the drafting pass having reached them with no retrieval channel and
an exhausted search budget, and the re-verification pass having recorded only the sections the
specification cites. **Nothing is asserted about any of the three anywhere in delib**; § 168,
the fourth on that list when it was written, has since been read with the rest of Kapitel 5 and
nothing rests on it either (gap 20, narrowed).

**Prudential — the VAG and the two ministerial regulations.** BaFin supervises German life insurers
under Solvabilität II as transposed into the **VAG**, with no second national supervisor [REG-R5]
[REG-R21]. § 138 Abs. 1 VAG is the pricing sufficiency rule and the reason a German tariff is priced
on **prudent, not best-estimate, bases**: premiums must be set high enough to meet all obligations and
in particular to form adequate *Deckungsrückstellungen*, and funds not deriving from premium payments
may not systematically and permanently support the tariff [REG-R8]. § 139 Abs. 1 VAG is the structural
fact behind the surplus chassis — amounts earmarked for the *Überschussbeteiligung* go out immediately
as *Direktgutschrift* or into the **RfB**, and nowhere else [REG-R9] — with § 140 VAG ringing the RfB
off, its second escape hatch having financed the *Zinszusatzreserve* out of the free RfB during the
low-rate decade [REG-R10] [REG-R17], and the **RfBV** governing the collective part that makes
cross-cohort smoothing possible without breaching § 138 Abs. 2 VAG [REG-R19]. § 143 VAG requires the
undertaking to notify the supervisor of the *Grundsätze für die Berechnung der Prämien und der
Deckungsrückstellungen* including the *Rechnungsgrundlagen* — **which is why a German tariff's
first-order bases exist as a documented, supervisor-visible object and equally why they are not
public** [REG-R11]. The arithmetic is delegated to the **DeckRV** (§ 2 the *Höchstrechnungszins*, § 4
the *Höchstzillmersatz*, § 5 Abs. 3 the *Referenzzins* behind the *Zinszusatzreserve*) [R7] [REG-R14]
[REG-R16] [REG-R17] and the **MindZV** (the 90 / 90 / 50 minimum allocation to the RfB, computed
separately for *Altbestand* and *Neubestand*, the *Direktgutschrift* deducted, a negative minimum
replaced by zero) [R6] [REG-R18]. The *Höchstrechnungszins* is a ministerial regulation because § 88
Abs. 3 VAG empowers the Bundesministerium der Finanzen to fix it — **which is also why the DAV's
annual recommendation is a recommendation and not a decision** [REG-R6] [REG-R14] [REG-R56]; the
1,00 % rate effective 1 January 2025 came from the **Sechste Verordnung zur Änderung von Verordnungen
nach dem Versicherungsaufsichtsgesetz of 19 July 2024**, BGBl. 2024 I Nr. 250 [REG-R15] [R7] [R15]
[R16]. The outer boundary of every guarantee is the *Sicherungsfonds* — **Protektor
Lebensversicherungs-AG**, used once, in the Mannheimer case of 2003, and then as a **portfolio
transferred and continued, not a payout** — with the § 222 VAG five-per-cent haircut and the uncapped
§ 314 VAG reduction power behind it [REG-R12].

**Conduct, disclosure and distribution.** BaFin's *Merkblatt 01/2023 (VA)* requires an appropriate
*Kundennutzen*, a *Renditeziel* achievable with sufficient probability for the defined target market,
and for retirement-provision products a real investment success — a return net of costs exceeding a
justified inflation expectation [R17] [REG-R35]; **no numerical threshold was established anywhere in
it**, and OLG Stuttgart rejected the argument that § 1a VVG obliges an insurer to redesign its own
products [REG-R31]. Cost disclosure runs on two tracks: §§ 2 und 3 VVG-InfoV require the *Abschluss-
und Vertriebskosten* included in the premium to be disclosed **as a single total amount in euro**, with
the *Verwaltungskosten* separately [R9] [REG-R31] — **which is why a German *Produktinformationsblatt*
can be read as a source of actual charge levels in a way a French *encadré* cannot**, and why the
absence of any located German PIB or IPID here is the most valuable gap in the research (gap 9) —
while PRIIPs requires a *Basisinformationsblatt* carrying a total risk indicator, the possible maximum
loss, four graded performance scenarios from a **profession-agreed standard method** for PRIIP
*Kategorie 4*, and the *Effektivkosten* of a specimen contract [R19] [R27] [REG-R32]. Distribution sits
under the IDD as transposed across the GewO, the VAG and the VVG [REG-R33], which is why a German
product's acquisition cost is structurally a commission to a § 34d GewO intermediary.

**Taxation.** The tax rules **do not enter the projected liability cash flows** — delib publishes gross
benefits — but they fix the product's design constraints and its typical term. For contracts concluded
from **1 January 2005**, the *Alterseinkünftegesetz* boundary [REG-R38], the taxable amount is the
***Unterschiedsbetrag*** between the *Versicherungsleistung* and the *Beiträge*, and premiums are not
deductible [R10] [R13] [REG-R45]. **The half-income rule**: where the benefit is paid **after
completion of the 60th year of life and at least twelve years after conclusion**, only **half** the
*Unterschiedsbetrag* is taxable, § 20 Abs. 1 Nr. 6 Satz 2 EStG, and for contracts concluded **after
31 December 2011** the required age is **62**, § **52 Abs. 28 Satz 7** EStG — the locus was an open
question before this pass and was cited to § 52 Abs. 36 Satz 9; it is now read in the statute
[R10] [REG-R45]; the flat *Abgeltungsteuer* then does
**not** apply and the personal marginal rate applies to the half amount, § 32d Abs. 2 Nr. 2 EStG [R10].
The ***Mindesttodesfallschutz*** conditions the halving for contracts concluded from **1 April 2009**
on a *Todesfallleistung* of **at least 50 % of all premiums payable over the whole term**, failing
which the earnings are taxed in full [R12] [REG-R45], the guidance being the **BMF-Schreiben of
1 October 2009, IV C 1 - S 2252/07/0001** [R11]. A German endowment book therefore carries at least
**three tax cohorts** — pre-2005, 2005–2011 and 2012 onwards, with the 1 April 2009 line cutting across
the second — and **delib's composite is a post-2011 contract**. **The pre-2005 regime's conditions were
not established and are not asserted anywhere in delib** (gap 13); what can be said is that before
1 January 2005 the *rechnungsmäßige und außerrechnungsmäßige Zinsen* were entirely free of income tax
on maturity, which is why an *Altvertrag* has an almost nil lapse rate and why the reference model does
not represent that cohort [REG-R45]. On death there is **no insurance-specific German regime**: the
*Todesfallleistung* is an *Erwerb von Todes wegen* under § 3 Abs. 1 Nr. 4 ErbStG at the beneficiary's
own *Steuerklasse* and *Freibetrag* [REG-R46].

**Accounting and professional standards.** The statutory *Deckungsrückstellung* is § 341f HGB — formed
at the *versicherungsmathematisch berechneter Wert*, including profit shares already allocated but
**excluding *verzinslich angesammelte Überschussanteile***, and after deducting the present value of
future premiums, by the **prospective method** — measured against the § 341e HGB standard of *dauernde
Erfüllbarkeit* [REG-R54] [REG-R8]. § 28 RechVersV gives the surplus system its published anatomy: a
***Schlussüberschussanteilfonds*** is formed within the RfB, and the *Anhang* must disclose the RfB's
development and, for individual *Abrechnungsverbände*, the *festgelegte Überschussanteile* and where
applicable the ***Ansammlungszinssatz*** [REG-R54] — **the single most useful published source on a
named insurer's surplus system, and the reason a delib document can cite a declared
*Überschussanteilsatz* at all**. Above the HGB accounts sit Solvabilität II, technical provisions being
a best estimate plus a risk margin with EIOPA publishing the curves monthly and § 83 VAG making their
use binding [REG-R1] [REG-R2] [REG-R4] [REG-R6], and Richtlinie (EU) 2025/2, which first applies on
30 January 2027 [REG-R3]; and IFRS 17 has applied since 1 January 2023, this product being the
archetypal direct-participating contract measured under the variable fee approach [REG-R55]. **This
library computes none of it**: no delib model produces a *Deckungsrückstellung*, a *Zinszusatzreserve*,
an RfB stock, a P&L or an SCR, and the whole accounting and capital layer is **cited, never
specified**. The *Verantwortlicher Aktuar* of § 141 VAG **makes the proposal on the
*Überschussbeteiligung*, which the undertaking must submit to the supervisor and from which it may
depart only on written notification with reasons** — the governance reason German declared rates
cluster as tightly as the market data show [REG-R11] [REG-R56].

<!-- BEGIN generated citation links -- regenerate with tools/gen_citation_links.py -->
[R1]: #delib-kapitallebensversicherung-r1
[R10]: #delib-kapitallebensversicherung-r10
[R11]: #delib-kapitallebensversicherung-r11
[R12]: #delib-kapitallebensversicherung-r12
[R13]: #delib-kapitallebensversicherung-r13
[R14]: #delib-kapitallebensversicherung-r14
[R15]: #delib-kapitallebensversicherung-r15
[R16]: #delib-kapitallebensversicherung-r16
[R17]: #delib-kapitallebensversicherung-r17
[R18]: #delib-kapitallebensversicherung-r18
[R19]: #delib-kapitallebensversicherung-r19
[R2]: #delib-kapitallebensversicherung-r2
[R20]: #delib-kapitallebensversicherung-r20
[R21]: #delib-kapitallebensversicherung-r21
[R22]: #delib-kapitallebensversicherung-r22
[R23]: #delib-kapitallebensversicherung-r23
[R24]: #delib-kapitallebensversicherung-r24
[R25]: #delib-kapitallebensversicherung-r25
[R26]: #delib-kapitallebensversicherung-r26
[R27]: #delib-kapitallebensversicherung-r27
[R28]: #delib-kapitallebensversicherung-r28
[R29]: #delib-kapitallebensversicherung-r29
[R3]: #delib-kapitallebensversicherung-r3
[R30]: #delib-kapitallebensversicherung-r30
[R4]: #delib-kapitallebensversicherung-r4
[R5]: #delib-kapitallebensversicherung-r5
[R6]: #delib-kapitallebensversicherung-r6
[R7]: #delib-kapitallebensversicherung-r7
[R8]: #delib-kapitallebensversicherung-r8
[R9]: #delib-kapitallebensversicherung-r9
[REG-R1]: #delib-reg-r1
[REG-R10]: #delib-reg-r10
[REG-R11]: #delib-reg-r11
[REG-R12]: #delib-reg-r12
[REG-R14]: #delib-reg-r14
[REG-R15]: #delib-reg-r15
[REG-R16]: #delib-reg-r16
[REG-R17]: #delib-reg-r17
[REG-R18]: #delib-reg-r18
[REG-R19]: #delib-reg-r19
[REG-R2]: #delib-reg-r2
[REG-R20]: #delib-reg-r20
[REG-R21]: #delib-reg-r21
[REG-R22]: #delib-reg-r22
[REG-R24]: #delib-reg-r24
[REG-R25]: #delib-reg-r25
[REG-R26]: #delib-reg-r26
[REG-R27]: #delib-reg-r27
[REG-R28]: #delib-reg-r28
[REG-R3]: #delib-reg-r3
[REG-R30]: #delib-reg-r30
[REG-R31]: #delib-reg-r31
[REG-R32]: #delib-reg-r32
[REG-R33]: #delib-reg-r33
[REG-R34]: #delib-reg-r34
[REG-R35]: #delib-reg-r35
[REG-R36]: #delib-reg-r36
[REG-R38]: #delib-reg-r38
[REG-R4]: #delib-reg-r4
[REG-R45]: #delib-reg-r45
[REG-R46]: #delib-reg-r46
[REG-R47]: #delib-reg-r47
[REG-R48]: #delib-reg-r48
[REG-R5]: #delib-reg-r5
[REG-R53]: #delib-reg-r53
[REG-R54]: #delib-reg-r54
[REG-R55]: #delib-reg-r55
[REG-R56]: #delib-reg-r56
[REG-R6]: #delib-reg-r6
[REG-R8]: #delib-reg-r8
[REG-R9]: #delib-reg-r9
[std]: #delib-std
[unverified]: #delib-unverified
<!-- END generated citation links -->
