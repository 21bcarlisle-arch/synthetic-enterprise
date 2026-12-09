**Severity:** LATENT · **Lane:** D_billing_metering · **Epoch:** 4 · **Atom:** `D48_billing_accuracy_the_company_measures_what_it_billed_against_what_was_used`

# The two read-duty invariants still refusing the 10% sample: one is a stale panel, the other a book too small to read

*Delivery seat, 9 Dec 2026, under `two-read-duty-invariants-still-refuse-the-head-publish` (claimed ahead of
`headbook-relaunch-after-the-two-invariants`, which waits on it). Follows
`SEAT_FINDING_THE_HEADBOOK_TEN_PERCENT_SAMPLE_READS_THE_FOUR_INVARIANTS_2026-12-09.md`. No new book was run for this
finding. Everything is re-graded from the sample's existing `run_output.json` and `ledger.json`
(`/var/tmp/se-headbook10-9e6de12398`), in a detached worktree at 9e6de12398. Scratch: `/var/tmp/se-twoinv-out/`.*

## INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT: the publisher harness, not the world or the company

The breaches all fall on leg 1, where every panel must print one value. Leg 2 (the header against the latest bill's
own `meter_type`) found nothing. The disagreeing panel is `sample`, which `load_printed` reads from
`site/data/customer_sample.json`. Neither the sample's driver nor its first re-grade (`regrade_printed.py`)
regenerated that file. They rebuilt the customer pages and invoices, but `customer_sample.json` was left as the
committed file from the 1 Dec book (`meta` and 1,028 customers). Customer ids such as PROS-2020-0299 and SYN-2016-031
are reused across books for different households. In that committed file, all five named ids carry
`smart_meter: false`. The sample's own pages print `Smart` for them.

**Evidence.** The same ledger and pages were re-graded with `customer_sample.json`, `explore_carbon.json` and
`explore_cast.json` also rebuilt from the sample's run (`grade_tail.py`):

| Invariant | First own-ledger grade (stale sample/cast/carbon) | All panels fresh |
|---|---|---|
| INV_METER_TYPE_ONE_VALUE_PER_SUPPLY_POINT | 6 of 118 BREACHED | **0 of 118, CLEAN** |
| INV_SMART_METER_BILLED_ON_ITS_OWN_READS | 11 of 20 | 11 of 20 (unchanged, as expected: it reads no side panel) |
| INV_CARBON_PANEL_KWH_MATCHES_USAGE_PANEL | 0 of 104 | 0 of 102 (the 104 included stale carbon rows) |
| INV_E7_METER_BILLED_ON_TWO_REGISTERS | 0 of 1,857 | 0 of 1,857 |
| INV_ESTIMATED_RUN_CONSISTENT_WITH_THE_METER | 0 breached, 3 flagged | 0 breached, 3 flagged of 248 |

**Owner and fix.** The fix is in the delivery seat's book driver, and it is in place: the new full book's driver
(`/var/tmp/se-headbook-f371a8c924/grade_tail.py`) passes its own ledger and rebuilds every file that `load_printed`
reads. On the real publish path (`process_run_complete`) all of these files are regenerated together, so this
defect is in the hand-rolled drivers only. **Correction to the 9 Dec finding:** its METER_TYPE row ("STILL FIRING")
and its CARBON row's denominator (104) were both read on stale side panels. METER_TYPE is cleared on the sample.

## INV_SMART_METER_BILLED_ON_ITS_OWN_READS: the grader's unit, at a 10% book's size

Per account, over the breached fuel-years (Smart bills read from a smart meter, first bill excluded; estimated of total):

| Fuel-year | Book share | What carries it |
|---|---|---|
| gas 2016 (14/28) | 0.50 | C2g 7/8 and OCC-6387bf64272ag 7/8. The other 3 accounts have 0 |
| gas 2017 (23/41) | 0.56 | C2g 12/12 and OCC-6387bf64272ag 11/12. The other 3 accounts have 0 |
| electricity 2017 (12/77) | 0.156 | C2 12/12. The other 7 accounts have 0 |
| electricity 2020 (12/69) | 0.174 | PROS-2019-0308 10/12, plus one estimate on each of two others |
| electricity 2021 (13/80) | 0.163 | PROS-2019-0308 10/12, plus one estimate on each of three others |

Each breach comes from one or two meters that sit in traditional mode for a whole year. Each fuel-year has only
5 to 9 Smart accounts. The row's own severity note says "a single meter may lawfully sit in traditional mode for a year".
DESNZ puts the share of smart meters not in smart mode at 6.8% for electricity and 14.2% for gas, so with 5 gas
accounts, one such meter is an expected draw. Estimates cluster by account (a meter loses communications for months),
but the book leg pools bills as if they were independent and applies no sampling bound. The lower band says it was
"set far below the 6% so a small book cannot breach by sampling". The upper band has no such allowance.

**What this does not establish.** It does not show the world's traditional-mode incidence is right, and it does not
show the company's read use is right. Two accounts out of 5 is 40% against a 14.2% stock. On 5 accounts that cannot be told
apart from the stock (a 95% interval on 2/5 covers about 5% to 85%). The 9d5c556d2b per-bill typing was predicted to
clear the a2e997fff2 full book's 14 breaches (all on exchanged points). That prediction has never been graded on a
full book.

**Owner and next step.** D_billing_metering grader. Only the full book can read this row, so I re-launched the full
book rather than change the band on a 10% reading (see below). If the full book still breaches, the choice is
between (a) grading the book leg per account-year with a bound on the number of Smart accounts, the way
`ev_dual_fuel_reads_together` widens by `_binomial_upper`, and (b) the world's traditional-mode incidence being too high.
Separate them by reading the full book's per-account estimate shares against the 6.8% and 14.2% stocks. I did **not**
widen the band. Widening it on a sample where one account decides the row would loosen a control because it is
inconvenient, before the reading that could show it is wrong. *Printed for the record:* `_binomial_upper(n, 0.25)` is
0.85 at n=5, 0.55 at n=20 and 0.40 at n=80. A bound on the account count would make the row nearly blind below about
20 accounts per fuel-year.

## The relaunch

- **Not relaunched at 9e6de12398.** A full book at **f371a8c924** (origin/main, 9 Dec) is queued as
  `longjob-headbook-f371a8c924` (queue unit `longjob-headbook-f371a8c924-queued`, live, follow deadline 72h, past
  P1's end). Artefact: `/var/tmp/se-headbook-f371a8c924/book_done.txt`. It carries every fix the 9e6de12398 book
  would have carried, plus 112 later commits. It waits for memory behind the P1 pair, the ep4 leaver book and the elec-meter pair.
- Its driver grades the publisher path on **its own ledger with every panel fresh** (`grade_tail.py`, which was
  smoke-tested on the sample above). The 9e6de12398 drivers' stale `--ledger docs/state/billing_ledger.json` line is
  gone, so `inv_printed.json` is a reading of this book.
- **Prediction (filed before launch):** METER_TYPE 0. E7 0. ESTIMATED_RUN at most 9 breached (inside the exception).
  CARBON 0. SMART: **I cannot yet say.** With about 10 times the Smart accounts, a fuel-year breaches only if the
  traditional-mode incidence is really above about twice the DESNZ stock. My weak expectation is that gas 2016–2017
  still breach (few smart gas meters existed then, so n stays small) and electricity is clean.
