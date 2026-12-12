**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `unminted`

**Knowledge:** how-households-choose

# The 2017–18 engagement surveys record the tariff a switcher left, and the world's pre-crisis gradient sits below them

Found 12 Dec 2026 by the seat executor (claim `b14-year-prior-engagement-survey-read`), reading §4c GAP 3 of the renewal-belief page.
The full reading is in
`docs/market_research/what_a_household_compares_a_fix_renewal_against_and_where_the_renewal_belief_learns_its_level_2026-12-06.md` §4e.

**What changed.** On 17 Oct the record said no consumer survey records the tariff a household was on *before* it switched, so the
world's pre-crisis fixed:default departure ratio could not be graded
(`docs/staging/done/SEAT_FINDING_THE_WORLDS_PAYMENT_GRADIENT_IS_LOST_ON_THE_SVT_DRIFT_ROUTE_AND_ITS_TARIFF_GRADIENT_IS_AN_ERA_2026-10-17.md`,
"Done 2026-10-17. Neither has a pre-switch split, and no consumer survey can supply one"). That is wrong for 2017–18. Ofgem's
engagement survey question **SwitTa** asks past-year switchers which tariff they switched from. The knowledge page has been
corrected beside the claim.

**The reading against the world.** Among supplier switchers, 0.62 (2017) and 0.64 (2018) left a fix. The bounds are 0.51–0.71, with
every refused or don't-know answer put on one side and then the other. Through the identity `L(1−F)/((1−L)F)`:

| F basis | fixed ÷ SVT departure ratio, point (bounds) |
|---|---|
| published contract-state share (0.26–0.415) | 2.5–4.7 (1.5–6.5) |
| the survey's own self-reported share (0.40–0.59) | 1.25–2.5 (0.75–3.4) |

The world's drawn hazard for 2016–20 is fixed 0.120 /yr against default 0.205 /yr, a ratio of **0.59**. That is below every cell,
including the floor of 0.75.

**Why this is LATENT and not a grade.**
1. **The answers are self-reported.** CMA App. 9.1 ¶47: only 44% of variable-tariff customers knew their tariff. If the
   recalled pre-switch tariff is misreported the same way, `L` is overstated, so the published-share row reads high. The
   own-share row pairs two self-reports and is the conservative one. It still sits above 0.59 in every cell.
2. **The two sides define a just-rolled leaver differently.** A household that leaves a few weeks after its fix rolls may answer
   "from a fixed term tariff". The world counts that departure in default exposure, which lifts the world's default hazard and lowers
   its ratio. This could explain part of the gap or all of it. That is unknown.
3. 2019 is asked but not tabulated in the published tables, so the reading covers two waves.

**What would settle it (the next item, not built here).** Emulate SwitTa in the world: for each 12-month window ending at
the 2017 and 2018 fieldwork dates, take the external leavers' tariff at departure, and classify a leaver within N weeks of a roll
both ways (N = 0 and N = 6, the end-of-fix-trial window). Report `L_pre` beside 0.62 / 0.64 and its bounds. **Prediction, filed
before any run:** at N = 0 the world's `L_pre` is below 0.51 in both years. At N = 6 it rises, but stays below 0.62. *Wrong if*
N = 0 already reads 0.51 or more. In that case the gap is mostly in how the stock share F is defined, not in the hazard.

**Do not touch `SVT_INERTIA_ANNUAL_RECENT` or the fixed-term hazard before that emulation** (the 17 Oct finding's own rule, still standing).

## MEASURED 12 Dec 2026: the emulation, beside the prediction (claim `w2-switta-emulation-pre-crisis-tariff-gradient`)

**DEVELOPMENT.** One book, one seed: `docs/reports/run_output_latest.json` in the shared tree, producing commit
`390df04279` (10 Dec), *not* the 17 Oct book behind the 0.59. Measurement only, and no world value changed. The probe is outside
the repo at `/var/tmp/se-switta-probe/switta.py` and `drawn.py`. The prediction above was landed in `361f2def88` before it ran.

**Definitions, fixed before the read.** These are residential households only: the roster's non-`resi` ids are dropped, and the two legs
of a dual-fuel household count as one departure. An *external leaver* is any `customer_events` churn (the route at the end of a fix) or
`svt_decisions` churn (default drift). Home moves are in neither list. The tariff at departure is **fixed** for a leaver at the end of a fix.
For a default-route leaver it is **fixed** if a fix the household held in the book ended within N weeks on or before the departure date,
and **default** otherwise. N = 0 therefore counts a departure on the day of the roll as fixed. The window is the 365 days before the
fieldwork midpoint. The start and end of fieldwork are printed as a sensitivity check.

| wave | window (to midpoint) | leavers | L_pre, N = 0 (95% Wilson) | L_pre, N = 6 | world F (fixed share of household-days) | survey L_pre (bounds) |
|---|---|---|---|---|---|---|
| 2017 | 8 Apr 2016 – 8 Apr 2017 | 16 | **0.375** (0.18–0.61) | 0.44 (0.23–0.67) | 0.66 | 0.62 (0.51–0.69) |
| 2018 | 1 May 2017 – 1 May 2018 | 56 | **0.375** (0.26–0.51) | 0.41 (0.29–0.54) | 0.41 | 0.64 (0.51–0.71) |
| pooled | | 72 | **0.375** (0.27–0.49) | 0.42 (0.31–0.53) | | |

With the window at the start or end of fieldwork, N = 0 reads 0.36–0.50 and N = 6 reads 0.40–0.50. That does not change the reading.

**Each prediction beside its result.**
- **N = 0 below 0.51 in both years: HELD.** It is 0.375 in each year. The pooled upper bound is 0.49. The *wrong-if* branch did not fire.
- **N = 6 rises but stays below 0.62: HELD.** The rise is +0.06 in 2017 and +0.04 in 2018. Only 3 of 72 leavers move, because few
  default-route leavers go within six weeks of a roll. The 2018 gaps in days run 0, 20, 22, 68, 78, 80, 91 and onwards.

**What it settles.** Reason 2 above was the different definitions of a just-rolled leaver. It is now **measured, and it is small**. Reading the
world the way the survey asks moves L_pre by 0.04–0.06, not by the 0.25 the gap needs. Of the 48 default-route leavers in the two windows,
20 never held a fix in the book: they opened on default.

**Where the gap is.** In 2018 the world's fixed stock share (0.41) sits inside the published contract-state share for that year
(0.36–0.415). The two L figures therefore compare roughly like with like. Through the identity at the world's own F:

| | fixed ÷ default departure ratio |
|---|---|
| world 2018, realised, L = 0.375–0.41 at F = 0.41 | **0.86–1.00** |
| survey 2018, published F = 0.415 | 2.5 (1.5–3.5) |
| survey 2018, own Q11 F = 0.59 | 1.25 (0.75–1.7) |
| world 2016–20, drawn on this book (reconstructed by the 17 Oct method) | 0.53 |

2018 sits below the published-share row's whole range. It sits inside the own-share row, which pairs two self-reports and is the floor
under F11. The world's 2017 F is 0.66. That is the young book's first-term fixes, not the market, so 2017's L is confounded by F. Its
implied ratio of 0.31–0.40 is printed and is not graded. The realised 2018 ratio (0.86–1.0) is above the drawn decade figure (0.53).
That is 56 leavers on one seed, and no claim is made about the difference.

**Reading, at the strength it earns.** The world's pre-crisis gradient is low *in the hazard*, not in how a leaver is classified. *(Corrected 12 Dec, K8 page `docs/market_research/the_pre_crisis_split_between_the_fix_end_and_default_drift_hazards_2026-12-12.md`: "in the hazard" overstated it. The book's default stock has no long-stayers, and that accounts for between a fifth and a third of the gap. The Q11 banner measures a misreport rate of m = 0.30–0.36, which, carried fully into recall, puts the world's 2018 ratio of 0.80 inside the survey's corrected bounds of 0.61–2.00. No world value moves.)* Against the
contract-state F it is below the survey's range in the one clean year. Against the conservative self-report pairing it sits at the
bottom of the range. Self-report bias still runs in the direction that flatters the survey (reason 1), so this stays LATENT and not
BLOCKING. It is now a fidelity question about the world's pre-crisis split between the fix-end hazard and the default-drift hazard, and it
can be put on a knowledge page.

**Next (handed on, not built):** K8 knowledge page first. Look at what the 2017–18 SwitTa rates per fixed account-year (§4e: H_fixed about
0.19–0.42, H_svt about 0.09–0.16) imply for the world's pre-crisis fix-end hazard against `SVT_INERTIA_ANNUAL_RECENT`, and decide
blind to company results. `SVT_INERTIA_ANNUAL_RECENT` stays untouched until that page exists.
