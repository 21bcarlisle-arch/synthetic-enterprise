**Severity:** BLOCKING · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** `W1_14_weather_cells_for_household_heat_load`

# Nine gas legs settle an exact repeating season while reading their own cell, and the publish is refused

Filed by the worker tick, 30 Nov 2026, while clearing the publish wedge.

## How the wedge moved

The publish wedge (8 failures, ~12 h, `commit_did_not_land`) was `behind_origin`: the shared tree
was 15 behind origin, 0 ahead. `origin_reconcile` refused because 8 dirty paths were "live work".
All 8 were OLDER drafts of what origin had since landed: the B8 switch-on (`61c00eeb50`), the
OCC/SVT notify fix in `simulation/run_phase2b.py`, the toggle wording, the retention page's ¶7
correction, and three advisor `done/` moves origin had already made. Their bytes are preserved at
`refs/preserved/origin-reconcile-superseded/2026-11-30-worker` (`25d6c4cf2e`). They were then
cleared to HEAD, and the reconciler fast-forwarded (15, then 1 more). To restore one:
`git show 25d6c4cf2e:<path>`.

The re-run publisher (`run_complete_20261130T034743Z`, book `4456eac706`) then reached a real gate:

> Domain-invariant gate REFUSED the publish: INV_GAS_MONTHLY_USE_DOES_NOT_REPEAT_LAST_YEAR 9
> (9 breaches exceed the exception's max_breached 4)

The book's share is 118 repeats in 2,476 pairs (4.77%, bound 1%). On the 2100f84f85 book, when
the exception was re-filed, it was 1.39%. The site now shows the last verified run
(`601887d76a`), and the provenance banner says so.

## What the breaches are

From `docs/reports/domain_invariants.json` and the ledger raw export:

| leg | meter | repeats | shape |
|---|---|---|---|
| SYN-2016-135g | M1929674433 | 40 | winter run from 2018-12 |
| OCC-6d64d30c0993g | M1140690776 | 22 | repeats |
| OCC-141c6d62ec12g | M6309787434 | 19 | winter run from 2020-11 |
| OCC-3050f851c623g | M6309787434 | 9 | winter run from 2024-12 |
| SYN-2016-068g | M6309787434 | 6 | repeats |
| (4 more, not in the runner's 5 examples) | | | |

**It is not the excepted heat-pump class.** That class settles flat at about 4.5 kWh a day all
year. These legs follow a full seasonal shape that repeats to 0.1 kWh. SYN-2016-068g reads
1,409.5 kWh every December, 1,169.8–1,169.9 every February, 888.8–888.9 every April, and 204.4–204.5
every August, in 2016, 2017 and 2018. M6309787434 keeps the same shape under three successive
occupants (2016–2025). SYN-2016-135g reads 768.4 every November and 144.6 every July from 2016 to 2024.

## Hypotheses refuted (measured, not argued)

1. **The drawn item's coverage hole** (`seat-finding-half-the-redrawn-book-left-the-weather-store-...`).
   `python3 -m tools.build_weather_world --list` reports 480 book cells, "0 book cell(s) the store
   has never held", and 0 incomplete. `tests/simulation/test_every_settling_domestic_premise_reads_a_complete_stored_cell.py`
   passes (2 passed).
2. **HDD falls back to the 1991–2020 normal.** With the runner's own `adopt_book(ELEC_CUSTOMERS +
   GAS_CUSTOMERS + SUCCESSOR_ELEC_CUSTOMERS)` at HEAD `897e15ec7`, `sim.weather_hdd.hdd_reading` has
   `from_normal=False` for 0 of 378 `GAS_CUSTOMERS` on normal and 0 of the successor gas legs.
   SYN-2016-068g reads cell E242N0055, and SYN-2016-135g reads E443N0112.
   (Without `adopt_book`, every id falls to the normal, including the control SYN-2016-001. A probe
   that skips adoption cannot tell anything apart.)

So these legs settle through a gas path that **never consults HDD**, or that consults it at a premise
other than the one the probe resolves. A fixed AQ times a fixed seasonal profile repeats month for
month (the invariant's own source: Xoserve's ALP). Candidates for the next trace, unranked because
none has been measured: `simulation/run_phase2b.py` ~L749 (the `sum(ALP x (1 + DAF x WCF))`
inversion); the `SeasonalGasSplit` trace path in `simulation/gas_settlement.py::resi_daily_gas_kwh`;
a per-premise trace that is replayed, not driven. Also untested: whether the 03:47 run read a
working tree carrying the uncommitted `run_phase2b.py` draft (last written ~03:50 UTC; the
publisher's ledger-provenance check passed the run).

## The control that should have caught it

The coverage control asks whether a premise HAS a cell. Nothing asks whether the settled gas
MOVES with that cell's weather. This invariant is the only thing that noticed, and only at publish.
A one-leg check is to settle one founder's gas leg for two Decembers with different cell HDD and
assert the kWh differ. That keys the check to the property, not to coverage.

## What done means

The trace names the path these legs settle through. The fix makes that path read the premise's
cell. A fresh book's breach count is at or under the exception's ceiling, and the publish lands.
If the path is a legitimate one the exception should cover, the exception is re-filed with the
route named, never with its ceiling raised to the count.

## Traced, 30 Nov 18:10Z: hypothesis 1 was right, and it was refuted against the wrong store

**Correction to "Hypotheses refuted" above.** Hypothesis 1 was measured against TODAY's store. The
refused book was settled at 03:47 against the store at `4456eac706`, and that store held 1,091 cells,
**neither E242N0055 (SYN-2016-068g) nor E443N0112 (SYN-2016-135g)**. HEAD's store holds 1,166 cells,
both of them included. The 75 cells came in `2dcf6b7097` at 12:29, nine hours after the run. So those legs fell to the
1991–2020 normal. The book matches `resi_daily_gas_kwh` on `REFERENCE_MONTHLY_HDD[m]/30` to 0.1 kWh
(AQ 9,443.6: Dec 1,409.44, Feb 1,169.80, Apr 888.79, Aug 204.43, against the ledger's 1,409.5,
1,169.8–1,169.9, 888.8–888.9 and 204.4–204.5). The world's own output repeats too: Jan 2017 and Jan
2018 both settle 1,441.6984 kWh. Hypothesis 2's probe was also run on the extended store, so both
probes were blind to the cause.

**The newer book is clean.** Run `372beda92f` (13:18Z) carries `2dcf6b7097`. Proxy: same-month
year-on-year repeats within 0.05 kWh in the world's monthly gas (`per_customer_monthly`, a superset of
the ledger's measured months):

| run | pairs | repeats | share | legs with 3+ repeats |
|---|---|---|---|---|
| 4456eac706 (03:47, refused) | 10,930 | 589 | 5.39% | 17 |
| 372beda92f (13:18) | 10,771 | 47 | 0.44% | 3 |

SYN-2016-068g's January moves with its cell (1,222.4, then 1,138.5).

**So no world fix is owed. What held the wedge was the publisher.** The 13:18 run's publish was
refused only as `behind_origin`. Re-arming a done/ marker required `citation_at_head == 'dead'`, and a
`behind_origin` refusal cites no test, so it reads `not_established` for good. The clean run was never
re-attempted, and the sweep kept retrying the 03:47 run, which the store fix cannot rescue. The fix
(`background/background_worker.py::refused_marker_to_rearm`): a `behind_origin` refusal counts as answered when
`git merge-base --is-ancestor origin/main HEAD` holds. The control is in
`tests/background/test_a_refused_publish_is_re_attempted_once_its_red_is_dead.py`: both legs, plus a
leg showing another cause is not re-armed by git's answer. Mutation-checked.

**Still open, not done here:** the publisher reads this invariant only at publish. The one-leg
control proposed above (two Decembers, different cell HDD, settled kWh differ) would have caught it
in the run. The run also records no per-leg `from_normal` count, so a store gap still settles silently.

## Correction, 30 Nov ~22:45Z: the re-arm fix was not enough on its own

The claim above, that the clean run is re-attempted once git answers `behind_origin`, did not hold.
Three more things kept it out:

- At 21:50Z the 372beda92f publish lost to origin again. The strand guard refused it, and the
  failure was filed `non_test_gate_refusal`, not `behind_origin`.
- Then the 4456eac706 book failed again at 22:10Z. The re-arm read only `failures[-1]`.
- The 18:07Z re-arm tag blocked the marker "once" for good.

All three are fixed in the landing that carries this note. See `docs/design/PUBLISH_DECOUPLING.md`,
"Amended 30 Nov 2026".

## Desk trace, 1 Dec 2026: the line, the cause, and the record that already named it

**The line.** `sim/weather_hdd.py::hdd_reading`, the final `return` (L227): when the premise's cell
holds no temperature for the day, it returns `REFERENCE_MONTHLY_HDD[month] / 30.0` with
`from_normal=True`. `simulation/gas_settlement.py::resi_daily_gas_kwh` turns that HDD into kWh, so a
fixed AQ times a fixed normal repeats to the 0.1 kWh in every year, under every occupant of the meter.

**It is not N17's missing year-to-year term, and it is not a cache.** The two books for SYN-2016-068g,
beside its cell's monthly HDD (the store at HEAD, `adopt_book` applied) and the DESNZ normal:

| month | cell HDD | normal HDD | 4456eac706 (03:47, refused) kWh | 372beda92f (13:18) kWh |
|---|---|---|---|---|
| 2016-12 | 230.4 | 320.3 | 1,409.5 | 1,020.4 |
| 2017-12 | 261.0 | 320.3 | 1,409.5 | 1,141.2 |
| 2017-01 | 281.6 | 328.3 | 1,441.7 | 1,222.4 |
| 2018-01 | 260.3 | 328.3 | 1,441.7 | 1,138.5 |
| 2017-02 | 219.7 | 291.9 | 1,169.9 | 967.4 |
| 2018-02 | 309.3 | 291.9 | 1,169.9 | 1,320.9 |

The refused book follows the normal: identical in each calendar month, and in each its ratio follows the
normal's. The newer book follows the cell: Feb 2018 rises with the Beast from the East, and Dec 2016
sits below Dec 2017. The gas path has its year-to-year term, and it is the weather. The cause was the
store gap traced above (the 03:47 store lacked E242N0055), reaching the normal through L227. **No W2_30
build is owed by this finding.**

**Why it looked silent: the run named it and the book dropped it.** `run_phase2b` returns
`weather_refusal_by_customer` (`weather_refusals_for_book`, the premises the store cannot give a
temperature, with the reason). `saas/reporting/annual_report.py` listed it in
`PHASE2B_KEYS_NOT_PUBLISHED` as `_NO_READER`, so neither run output carries it. That makes five
instances of the whitelist silent-drop class. The control written for that class
(`tests/saas/reporting/test_a_run_level_record_the_runner_returns_is_actually_published.py`) keys on
the record's name shape, `(provider_by_customer|_eligibility|_refusals)$`, and a singular
`_refusal_by_customer` slipped past it.

**Fixed in the landing that carries this section.** The pattern is widened to
`refusals?_by_customer` and `_refusals?`, and it went red on the tree before the fix (1 failed,
naming `weather_refusal_by_customer` and nothing else). The reducer now forwards the key and its
`_NO_READER` entry is removed. The next run output names every premise that settled on the normal, with
its cell.

**Observed, not chased:** this cell's HDD runs well under the DESNZ GB normal (Dec 2016: 230 against
320). That is plausible for a mild south-western cell, but it has not been measured against that
region's published HDD here.

## Done, 1 Dec 10:20Z (delivery seat)

The cause is spent. `hdd_reading`'s fallback normal was reached only because the 03:47 store lacked
cell E242N0055, and the store has that cell now (the 372beda92f book follows the cell). The record
that should have named it reaches the book from bab2a1e6f. The store item was closed `done`
(e7d3c1def) at 30 Nov 18:10Z. This file moved to `done/` only now, which is why the brief went on
counting it as BLOCKING. Still owed, and not by this finding: the south-western cell's HDD against
that region's published HDD (Observed, above).
