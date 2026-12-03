**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** unassigned · **Atom:** `C30_advice_reaches_a_household`

# Pre-registration: C30, the SVT letter sent to all against sent by uplift, on the refit fix-0 world (1 Dec 2026)

**Filed before any run exists.** At filing time `/var/tmp/se-fix0-anchor-refit-landed.sha` did not exist, so no
arm below can have launched. The prior comes from the three-seed arms at `9bb30c4de5`
(`/var/tmp/c30-seeds-out/at-9bb30c4de5/`). Those are evidence only, from another world, and are never graded.
The reader is `/var/tmp/c30-uplift/prior.py`, run with `-I` from `/tmp`.

## For the director, in plain English

Sending the default-tariff letter to everyone helps the households who re-fix (+£0.9k to +£1.4k a book). It costs
the company £4.9k to £9.9k, mostly because it reminds some customers to leave. This run lets the company choose
who gets the letter, using what it learned from holding a letter back on a twin book. My prediction is that
the company loses less and households gain less, both by roughly half, **because the choice sends about half
as many letters, not because it picks the right households.** On a book this size, about 7 letters in 800 make
someone leave, and that is too few for a twin of 400 accounts per arm to tell one kind of household from another.
If the choice turns out better than a random half, I am wrong, and the thesis gets its first win here.

## The question

Is choosing who gets the once-per-stint letter by its predicted effect (uplift) better than sending to all?
Better here means what it does to the company and to households, and, separately, whether it selects
better than a random cut of the same size would.

## Arms

All three run at the sha in `/var/tmp/se-fix0-anchor-refit-landed.sha` (or a descendant that carries
`contact_programme.UpliftEvidence`, named at launch), with the re-fix on and `cmoc_letter` once per stint. Driver:
`/var/tmp/c30-uplift/arm.py`, run from the worktree root.

| Arm | Book | What differs |
|---|---|---|
| **TWIN** | `SE_POPULATION_SEED=61101` | `--holdout 0.5`: the company's coin keeps half of the accounts out. This arm is the evidence, and it is not graded |
| **ALL** | the default book (no seed set) | sends to every first segment |
| **UPLIFT** | the default book | `--evidence TWIN.json`: sends only where the twin says the letter does not lower the stay share |

ALL and UPLIFT form the one-variable pair: same book, same dice, same commit, and only
`svt_contact_uplift_evidence` differs. TWIN must finish before UPLIFT starts. ALL may run beside TWIN if
`resource_headroom` shows room. Rule and features: `how_households_respond_to_supplier_contact.md` §7.5c.

## Measures (`/var/tmp/c30-uplift/grade.py ALL.json UPLIFT.json`)

- **M1, household:** H(UPLIFT) − H(ALL). H is the default-book pair's rule: Σ over re-fixes of (withdrawn default
  rate − fix rate) × EAC × days, ex VAT, energy only.
- **M2, company:** `total_net`(UPLIFT) − `total_net`(ALL).
- **M3, volume:** the share of ALL's letters that UPLIFT withheld.
- **M4, selection:** (ALL's woken leavers, `price_position`, that UPLIFT withheld, as a share of all of them) − M3.
  It is 0 if the rule cuts like a random draw of its size, and positive if it withholds leavers preferentially.
  It reads the world's departure cause, so it is a grading instrument and is never shown to the company.

## Predictions

The prior applies the same rule, with payment band only and year-before rather than window-closed, fitting on one seed
and applying to another. Across four fit/apply pairs it withheld 49–59% of letters, 14–50% of woken leavers and
52–57% of re-fix rows. Point in time cuts deeper here: every 2016 letter, and most 2017 ones, see no closed
window, so they go as in ALL.

| | Measure | Predicted | Sign | Wrong if |
|---|---|---|---|---|
| **P1** | M3, letters withheld | **0.40 (0.25 to 0.55)** | — | Under 0.10 (the rule is the flat rule) or over 0.75 |
| **P2** | M4, selection | **0.00 (−0.20 to +0.20)** | none | **Above +0.20: the rule selects, and the thesis has a win at this book size.** Below −0.20: it selects backwards |
| **P3** | M2, company | **+£2.5k (+£0.5k to +£6.0k)** | positive | Not positive: withholding letters did not save the company the leavers it woke |
| **P4** | M1, household | **−£0.6k (−£1.0k to −£0.2k)** | negative | Not negative: fewer letters did not mean fewer re-fixes |
| **P5** | M2 / ALL's own loss against no letter | not predicted: there is no no-letter arm in this pair | — | — |

**Why P3 and P4 have these sizes.** On the old world, the letter cost the company £4.9k to £9.9k through 7–8
woken leavers per book, and gave households £0.9k to £1.4k. If UPLIFT is a random 40% cut, it removes about
40% of both. The 61102 knife-edge customer (£1.6k from one roll at 0.0006) sets how wide the band must be. The
refit has fewer leavers after 2024, which shrinks both sides a little and moves neither sign.

**The reading each outcome earns (M2's rule: transfer is not creation).** If P2 holds, the company saves money by
writing fewer letters, and households lose re-fixes in proportion. The company's gain is then a transfer back from
households, not value created by targeting, and the thesis's claim is **not shown** at this book size. The next
question then becomes the twin's size, not the rule. If P2 is refuted upward, the rule withholds leavers ahead of
re-fixers, and the company's gain stands with households losing less than in proportion. Either way, the leavers'
gain at a rival is unrecorded (GAP, §7.5a), so H is not a total.

## What the reader does

1. Check that all three outputs carry the same `producing_commit` (the sha in the signal file or a named
   descendant) and that TWIN's mtime precedes UPLIFT's start.
2. Run `grade.py`. Publish M1 to M4 and the level counts (`cell`, `payment band`, `whole twin`, `no evidence by this date`).
3. Grade P1 to P4 here, one line each, `held` or `missed`, and quote each miss. Do not edit the table above.

**If a launch came first.** If any arm started before this record's commit on origin, the pair is **void, filed late**,
and that is written here.

**Reverse:** nothing to reverse. This is a record. The switch it reads is default off.

## Launch (2 Dec 2026; written after the predictions above, which are unedited)

- **Base:** `030f1838c1f36d205bd856b876165a60e5c26e6d`, the sha in `/var/tmp/se-fix0-anchor-refit-landed.sha`
  (Fix-0's 2021 anchor refit). Worktree `/var/tmp/c30-uplift-wt-030f1838c1`; it carries
  `UpliftEvidence` and `DecisionPolicy.svt_contact_uplift_evidence` (grep, 2 Dec). Also in `/var/tmp/c30-uplift-out/BASE_SHA`.
- **The first launch (22:47 to 23:05 GMT) ran nothing.** TWIN and ALL exited in about 0.1 s with
  `ModuleNotFoundError: No module named 'simulation'`. The cause: `arm.py` lives in `/var/tmp/c30-uplift/`, so
  Python put that directory on `sys.path`, not the unit's working directory. No book was drawn and no output
  was written. The launch note for that attempt was refused at the message gate and never landed.
- **Relaunch (23:18 GMT)** of the same three units with `PYTHONPATH=<worktree>` added. Before relaunching, the
  imports and all four policy fields were checked in that worktree. TWIN (`SE_POPULATION_SEED=61101`,
  `--holdout 0.5`) and ALL (no seed) are queued for memory headroom behind `longjob-s6-tilt-pair`. UPLIFT
  (no seed, `--evidence TWIN.json`) waits on `TWIN.json`. Logs: `/var/tmp/longjob-c30-uplift-{twin,all,uplift}.log`.
- **Order check:** this record's predictions are on origin at `0599ce9d9a`, before any arm started, so the pair
  is not void under "If a launch came first". `arm.py`'s output does not carry `producing_commit`. Step 1 of the
  reader therefore checks the base sha in `BASE_SHA` and the unit's `WorkingDirectory`.

## Readout (3 Dec 2026; written after the runs, and the predictions above are unedited)

**For the director:** choosing who gets the letter by uplift sent about a third as many letters (it held back 68%).
The company came out £506 better and households £542 worse, so the money moved from households to the company
and none was created. This book woke no leavers in either arm, so whether the rule picks the right households
cannot be tested here. The thesis is **not shown**, and it is not refuted either.

**Step 1 (provenance).** `BASE_SHA` reads `030f1838c1f36d205bd856b876165a60e5c26e6d`, which is an ancestor of origin/main.
By the time this turn drew, the worktree `/var/tmp/c30-uplift-wt-030f1838c1` had already been removed, so its HEAD
could not be re-read here. An earlier reading turn (whose landing was refused at the message gate, so it never
reached origin) recorded that the arms ran 030f1838c1's code, and that the only commits in the run worktree
touched files the runs write. That claim is quoted, not re-verified. Order: `TWIN.json` mtime is 00:31 GMT. The
journal stamps the end of `longjob-c30-uplift-twin` at 00:31:23 and the start of `longjob-c30-uplift-uplift` at
02:19:12, so TWIN finished before UPLIFT started. ALL ran 01:07 to 02:18.

**grade.py** (`python3 -I /var/tmp/c30-uplift/grade.py ALL.json UPLIFT.json`, from `/tmp`):

| Measure | Value |
|---|---|
| M1, household H(UPLIFT) − H(ALL) | **−£542.1** (H_all £667.0, H_uplift £124.9) |
| M2, company total_net(UPLIFT) − total_net(ALL) | **+£505.5** |
| M3, share of ALL's letters withheld | **0.678** (403 of 594) |
| M4, selection | **None**: 0 of 0 woken `price_position` leavers |
| Evidence levels (UPLIFT's decisions) | cell 401 · whole twin 101 · no evidence by this date 86 · payment band 3 |

- **P1 missed:** "0.40 (0.25 to 0.55)". The result was 0.678, outside the band. The wrong-if ("over 0.75") did
  not fire, so the rule cut deeper than predicted but is still not the flat rule.
- **P2 cannot be graded (neither held nor missed):** "0.00 (−0.20 to +0.20)". ALL woke 0 leavers on this book (the
  same as the 3 Dec default-book count, 0 in 594), so M4 has no denominator. The selection question passes, unanswered,
  to `c30-uplift-on-a-book-with-woken-leavers`.
- **P3 held:** +£505.5 sits within +£0.5k to +£6.0k, just above the lower edge. It did not hold for the predicted
  reason. With no woken leavers, the company did not save leavers it would otherwise have woken. Its gain is the
  re-fixes it withheld, which kept households on the higher default rate.
- **P4 held:** −£542.1 sits within −£1.0k to −£0.2k.

**Reading (M2: transfer is not creation).** The company's +£506 almost exactly mirrors the households' −£542.
This is value transferred, not created by targeting. Gradable selection needs a book where the letter wakes leavers.
