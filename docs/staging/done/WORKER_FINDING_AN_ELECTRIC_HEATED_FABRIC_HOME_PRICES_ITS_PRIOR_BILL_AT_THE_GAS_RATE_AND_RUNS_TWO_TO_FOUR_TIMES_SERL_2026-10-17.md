**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** what-a-house-does-to-its-energy

# An electric-heated fabric home uses two to four times SERL's level, and its prior-year bill is priced at the gas rate (2026-10-17)

**Fate (2026-10-17):** ATOM -- a world build for `W2_30`. **Not before the 2026-10-19 publish.**
Found on draw `the-fabric-homes-summer-swing-against-published-heating-shapes`. The reading is in
`WORKER_FINDING_W2_36_THEFT_NOW_ARISES_AT_A_PREMISE_AND_AT_THE_IAS_OWN_VOLUME_IT_LOOKS_LIKE_A_VOID_2026-10-16.md`,
in the section "GAP 1 read".

## The defect

On the published run (`78f77c34e`), fabric-path storage homes with a whole calendar year use
19.6 kWh/day (2022) and 42.3 (2023) at the median. SERL's storage-radiator homes (figshare 25472560
v2, Figure_46 / Figure_13) use 12.5 and 11.9, with p75 of 17.5 and 16.7. The direct-electric homes
use 29 against SERL's 10.6. Under published heating seasons, a higher level gives a steeper
winter-to-summer swing. So these homes swing 4–15 (DJ/JJA) where SERL supports up to about 3.8, and
they carry 63% of the theft screen's occupied-home false positives.

## The candidate cause, read in the code (not yet tested)

`simulation/fabric_demand_path.build_fabric_series` prices last year's heating for the prebound
constraint as `prior_kwh × REFERENCE_UNIT_PRICE_P_PER_KWH / 100`. The constant is 4.0 p/kWh and
its docstring says "pre-crisis domestic gas unit rate". For an electric-heated home, `prior_kwh` is
its whole electricity (`electricity_total_kwh`), but it is still priced at the gas rate. A 26 MWh
storage home is therefore billed £1,040 against the £1,200 affordability reference. Its bill
pressure is zero, so it heats to full comfort. That is the SAP-theoretical demand, which is where
the prebound gap is largest.

Other explanations the evidence allows, not yet ranked by measurement:
- the fabric heat demand of electric-heated dwellings is itself too high (EPC E–F detached homes
  dominate the ten);
- storage is modelled as direct-acting (the 2026-10-15 storage-heater finding). This moves the time
  of day more than the monthly kWh;
- SERL's electric-heated sample (n 120 / 160) under-represents large all-electric homes.

## Pre-registration (written before any arm is run)

**The one-variable arm:** price an electric-heated home's prior-year bill at an electricity unit
rate, and leave everything else alone. The rate must be read from the knowledge layer at build
time. No electricity reference rate is held today, so that is a GAP the build's K8 page fills
first. Nothing else changes, including the 0.35 response and the £1,200 reference.

- **P1.** The fabric storage and direct-electric homes' 2022 median falls from 19.6 and 29 kWh/day
  to between 12 and 22. The upper bound is set by the response's 0.45 cap on comfort hours lost and
  its 3.5 °C setpoint floor.
- **P2.** Of the ten flaggers, the median DJ/JJA falls from 4.9 to between 3.0 and 4.5.
  PROS-2017-0336 stays above 8, because its excess is shape as well as level.
- **P3.** Gas-heated fabric homes do not move: their annual level and their DJ/JJA of 1.16 stay
  within ±1%.
- **P4.** The theft screen's occupied own-reads flags under 0.65
  (`tools/theft_void_screen_probe --occupied-run`) fall from 1,796 to between 900 and 1,500 per
  10,000 premise-years. The empty-period row stays at 0.

*Refutation.* If P1 fails low (under 12), the response is now too strong for electric homes. That
is a 0.35 coefficient tuned on gas, and it is filed rather than adjusted. If P1 fails high (over
22), the gas-rate price is not the main cause, and dwelling heat demand is next. If P3 fails, the
arm has touched more than one variable.

## The grade's design, and the baseline it is read against (worker, 2026-12-01, before any post-fix value)

Continuation `electric-prebound-p1-p4-graded-on-a-book`. Written while no book at or after
`89b48166d` exists, so nothing below has seen the answer.

**Why the "was" figures cannot be the comparator.** They come from `78f77c34e` (October). Graded
with the same method on the last pre-fix published book (`372beda92`, the one now on
`run_output_latest.json`), the world has moved a long way since:

| Quantity | P-ref | 78f77c34e ("was") | 372beda92 (pre-fix, now) |
|---|---|---|---|
| Fabric storage, 2022 median kWh/day (n) | P1 | 19.6 | 25.64 (9) |
| Fabric direct electric, 2022 median kWh/day (n) | P1 | 29 | 26.70 (3) |
| The named ten's median DJ/JJA | P2 | 4.9 | ungradeable: 8 of the 10 are not in this book |
| This book's own top ten by flags under 0.65, median DJ/JJA | P2' | — | 3.04 |
| Gas-heated fabric homes, DJ/JJA median (n) | P3 | 1.16 (204) | 1.443 (256) |
| Gas-heated fabric homes, 2022 median kWh/day | P3 | — | 6.72 |
| Occupied own-reads flags under 0.65 per 10,000 premise-years | P4 | 1,796 | 3,138.3 |
| Empty-period row | P4 | 0 | 0 (none) |

Also, `d04d7b2949` (income stress ends on a date) landed between `372beda92` and the fix, and
income stress feeds `build_fabric_series`. So the next published book set beside `372beda92` would
change two things at once.

**So the grade is a one-variable pair, not a before/after across publishes.** The default book and
seed run twice: once at `89b48166d^` (pre) and once at `89b48166d` (post). The only difference is
the 17.72p commit. Each arm is graded from its own worktree by `/var/tmp/se-elecprebound/grade.py`,
which uses the GAP 1 method: true electricity kWh/day over whole calendar-month billed periods,
heating from the world register at 2020-01-01 (any `gas_*` system counts as gas), and provider from
the run. P4 is the same file's call to `tools.theft_void_screen_probe`'s `occupied_screen_table`
and `structural_run_table`. The job is `longjob-elec-prebound-pair-89b48166d`, queued behind the
EP1 re-run. Its readout is `/var/tmp/se-elecprebound/readout.json`.

**How each prediction is read, fixed now:**
- **P1** is graded twice. First on the absolute band as written: the post arm's storage and direct
  2022 medians must be between 12 and 22. Second on direction: post must be lower than pre for
  both. Direct electric has n = 3, so P1 for that class can show which way it moves and no more.
  It cannot settle a band.
- **P2** cannot be graded as written: its subject (the ten named accounts) has left the book.
  **P2'** replaces it: the post arm's own top ten by own-reads flags under 0.65 has a median DJ/JJA
  lower than the pre arm's own top ten. PROS-2017-0336's "above 8" has no subject and is withdrawn.
- **P3** as written: the gas-heated fabric homes' DJ/JJA median and 2022 level stay within ±1%,
  post against pre. It is now a true one-variable test.
- **P4**: the post arm's occupied own-reads flags under 0.65 fall against the pre arm, and the
  empty-period row stays at 0. The 900–1,500 band was set from 1,796 and is graded too. The pre
  arm is expected near 3,100, so I expect it to fail even if the fix works. **That prediction is
  written here before the run.**

My own prior, recorded so it can be wrong: P1-direction and P3 pass; P1's absolute band fails high
for storage (25.6 in the pre book, and the unit test's pre-1919 home fell only 78 → 68); P4
falls, but not into its band.

## The grade (seat, 2026-12-01, read from `/var/tmp/se-elecprebound/readout.json`)

Both arms ran the default book and seed. The pre arm's stamped `producing_commit` is `6a5b5c31bc`,
which is `89b48166d^`, and the post arm's is `89b48166d1`. Both books have 578 accounts and 1,734.5
premise-years. The gas class is identical to the last digit in both, so the pair is deterministic
and every movement below comes from the one commit.

| Quantity | Pre (`89b48166d^`) | Post (`89b48166d`) | Move |
|---|---|---|---|
| Fabric storage, 2022 median kWh/day (n) | 25.64 (9) | 24.73 (9) | −3.5% |
| Fabric storage, 2023 median kWh/day (n) | 33.61 (8) | 31.35 (8) | −6.7% |
| Fabric storage, DJ/JJA median (n) | 2.769 (11) | 2.677 (11) | −3.3% |
| Fabric direct electric, 2022 median kWh/day (n) | 26.70 (3) | 26.18 (3) | −1.9% |
| Own top ten by flags under 0.65, median DJ/JJA | 3.05 | 3.03 | −0.7% |
| Own top ten, total flags under 0.65 | 321 | 339 | +18 |
| Gas fabric, DJ/JJA median (n) / 2022 kWh/day (n) | 1.442 (255) / 6.67 (92) | 1.442 (255) / 6.67 (92) | 0 / 0 |
| Occupied own-reads flags under 0.65 per 10k premise-years | 3,101.7 | 3,228.5 | **+4.1%** |
| Empty-period row | none | none | — |

**Verdicts, as the design above fixed them:**
- **P1 band: FAILS HIGH.** Post storage is 24.73, above 22. Direct electric (26.18) is also above the
  band, but with n = 3 it cannot settle a band.
- **P1 direction: PASSES** for storage, and for direct electric as direction only (n = 3). The size
  is small: 3.5% against the 25–50% fall the band asked for.
- **P2': PASSES on its letter** (3.05 → 3.03), but the move is within rounding. The same ten
  accounts lead both arms in nearly the same order, and none of them stopped being a flagger.
- **P3: PASSES exactly.** No gas figure moved, so the arm touched one variable.
- **P4 direction: FAILS.** Occupied flags ROSE, by 126.8 per 10k, which is about 22 flags. 18 of
  them are in the top ten, and every one of the top ten is an electric or unlabelled fabric home.
  **P4 band: FAILS**, as predicted before the run. **Empty-period row: PASSES** (0 in both).

**Against my prior.** P1 direction, P3 and the P1 band failing high came out as predicted. I was
wrong that P4 would fall: it rose.

**What this says.** The design's own refutation clause applies: P1 failed high, so *the gas-rate price
is not the main cause*. Pricing the prior bill at 17.72p moves an electric home's level by a few
percent, not to SERL's 12.5. The defect stands. Storage still runs at about twice SERL in 2022 and
about 2.6× in 2023. The next candidate is the one the clause names: the fabric heat demand of
electric-heated dwellings.

P4 rising is the second result, and it changes the frame. Lowering electric homes' consumption gave
MORE occupied false positives, not fewer. This fits how the screen works. Its `own_reads` expectation
(`tools/theft_void_screen_probe.occupied_windows`) is `estimate_unread_kwh` over the home's own
trailing actual reads. Once bill pressure bites in the crisis years, a home that consumes less in
those years falls further below its own trailing reads. If so, the false positives come from the year-on-year drop, not
from the level. That is a hypothesis drawn from the direction of one pair. Nobody has measured it, and
any fix for the level should be expected to move P4 the same way until the screen's expectation is
read. I have not changed the 0.35 response, the £1,200 reference or the screen.

## The next lead, measured: who the electric homes are (worker, 2026-12-08)

The 1 Dec grade named "the fabric heat demand of electric-heated dwellings" as the next lead.
First I measured which dwellings they are. I read the 1 Dec post book
(`/var/tmp/se-elecprebound/run_output_post.json`): fabric homes with at least a year of resi
electricity bills, and their household at 2020-01-01. Script: `/var/tmp/se-elecheat/mix.py`.

| Class (n) | Flats | Detached | Median kWh/day | Flats' kWh/day | Houses' kWh/day |
|---|---|---|---|---|---|
| Storage (12) | 3 | 4 | 37.7 | 9.2, 10.1, 10.8 | 19–56 |
| Direct (9) | 4 | 4 | 26.7 | 8.4, 10.0, 15.6, 19.0 | 26.7–62.4 |
| Gas (253) | 59 (23%) | 68 (27%) | 7.2 (electricity only) | — | — |

The electric homes have the gas homes' dwelling mix. Their flats already sit at SERL's level. The
excess comes from 3–5-bed houses. **The cause is the draw, not the fabric.**
`draw_premise(meter_first=True)` drew the gas meter at 86.0% for every dwelling. NEED shows 50.3% of
flats with no gas meter, against 6.6% of semis. The knowledge page always said "conditional on
property type". The stock path does this; the book's own path never did.

**The one-variable arm (built in this commit).** The meter is drawn given the dwelling type, using
NEED's structure scaled to EHS's 14.0% marginal. The no-meter share is now flat 39.3%, detached
12.0%, semi and terraced 5.2%. Nothing else changes. The same uniform decides the meter and the
heating table is unchanged, so only homes near the threshold flip. Houses in that band gain a
meter, and flats lose one. In a 6,000-home draw, 51% of the electric-heated homes are flats.

### Pre-registration (written before either book exists)

The grade uses a one-variable pair: the default book and seed at this commit's parent and at this
commit. Each arm is graded from its own worktree by `/var/tmp/se-elecheat/grade.py`. That script is
the 1 Dec `grade.py` plus a flat share per class.

- **Q1.** Among fabric electric-heated homes (storage and direct) with a full year, the share that
  are flats rises from the pre arm's share to at least 50%.
- **Q2.** The fabric storage 2022 median kWh/day falls (post < pre) and lands between 10 and 18
  (SERL 12.5, p75 17.5). n is about 10, so a single home can move the median. Direct electric is
  read for direction only.
- **Q3.** The gas fabric homes' 2022 median electricity kWh/day rises by 0–5%. Flats are leaving
  the gas class, so this is a composition effect and not a level change.
- **Q4.** Occupied own-reads flags under 0.65 per 10k premise-years fall. My confidence is low,
  about 55%: on 1 Dec, lower consumption raised the flags, against my prediction. The empty-period
  row stays at 0.

*Refutation.* If Q1 passes and Q2 fails high, the per-dwelling level of electric houses is the
cause after all: the fabric and comfort of a resistively heated house, not the mix. If Q1 fails,
the book's homes do not reach `draw_premise(meter_first=True)`, and the path must be re-read.

**GAP, not taken.** P(heating | no meter) is still one table for every dwelling. A detached home with
no meter is more often oil, and EHS AT3.5 is not split by type.

## The grade of Q1–Q4 (worker, 2026-12-10, read from `/var/tmp/se-elecheat/readout.json`)

Both arms ran the default book and seed through `run.sh`. The pre arm's stamped `producing_commit`
is `5c15aa5ad3`, which is `857de9a4e7^`; the post arm's is `857de9a4e7`. The diff between them is
`simulation/premise_population.py` plus a test and two documents, so this is a one-variable pair.

| Quantity | Pre (`857de9a4e7^`) | Post (`857de9a4e7`) | Move |
|---|---|---|---|
| Flat share, fabric storage with a 2022 year (n) | 0.583 (12) | 0.667 (12) | +8 pts |
| Flat share, fabric direct with a 2022 year (n) | 0.25 (4) | 0.333 (3) | — |
| Flat share, storage and direct together | 8 of 16 = 50% | 9 of 15 = 60% | +10 pts |
| Fabric storage, 2022 median kWh/day | 15.91 | 13.73 | −13.7% |
| Fabric storage, 2023 median kWh/day | 12.46 | 11.83 | −5.1% |
| Fabric direct, 2022 median kWh/day (n) | 21.38 (4) | 21.07 (3) | −1.4% |
| Gas fabric, 2022 median electricity kWh/day (n) | 6.52 (93) | 6.83 (94) | +4.8% |
| Gas fabric, 2023 median electricity kWh/day (n) | 7.07 (88) | 7.00 (90) | −1.0% |
| Occupied own-reads flags under 0.65 per 10k premise-years | 2,928.2 | 2,450.0 | **−16.3%** |
| Empty-period row | none | none | — |

**Verdicts, as the 8 Dec design fixed them:**
- **Q1: PASSES.** The flat share rises, to 60% (at least 50% was asked). Over n = 15, that is one
  home more than the pre arm's 50%.
- **Q2: PASSES.** Storage falls 15.91 → 13.73 and lands inside 10–18, against SERL's 12.5 (p75 17.5).
  The 2023 figure of 11.83 is SERL's 11.9. Direct electric moves down (direction only, n = 3).
- **Q3: PASSES on its letter** (+4.8%, inside 0–5%), at the edge. The 2023 figure moved −1.0%, so
  the composition effect is no bigger than year-to-year noise in a class of ~90.
- **Q4: PASSES.** The occupied flags fall 16.3%, and the empty-period row stays at 0. At about 55%
  confidence, this was my least certain call. On 1 Dec, lowering the level of the same homes RAISED
  the flags. Here, swapping houses for flats lowered them. That fits the 1 Dec hypothesis that the
  screen reacts to a year-on-year drop, not to the level: a flat's heating is small enough that a
  crisis-year drop stays small. That is consistent with the hypothesis. It is not a test of it.

**Not pre-registered, so read it as an observation only:** the top ten flaggers' median DJ/JJA rose
from 2.74 to 3.99. The ten changed membership: five of the post ten are new, including
`SYN-2016-125` at 10.3 and a `legacy_pc1_rescaled` storage home at 5.5. So this compares two
different sets of homes, and it measures no change in any one home.

**What I cannot attribute.** The pre arm is already far below the 1 Dec post arm (storage 2022:
24.73 at `89b48166d` against 15.91 at `5c15aa5ad3`). Between them sit at least thirteen world
commits that touch demand, gas, the boiler and settlement (among them `c68e5d6f01`, which settles
gas homes at their own dwelling's level, and `c99ccf8927`, the clock-change fix). I cannot yet say
which of them moved electric storage. The pair above does not depend on that.

**Fate.** The defect as filed is no longer present. Electric storage was two to four times SERL; it
is now 1.10× SERL in 2022 and 0.99× in 2023, and the gas-rate prior bill was fixed by `89b48166d`.
Closed as done on this grade. **Residual, not filed:** direct electric sits at 21 kWh/day against
SERL's 10.6, but n = 3 cannot carry a band. The 1 Dec refutation clause still names its candidate,
the per-dwelling fabric of a resistively heated house. It becomes a finding when a book has enough
direct-electric homes to grade it. The GAP on P(heating | no meter) by dwelling type stands, as
written above.
