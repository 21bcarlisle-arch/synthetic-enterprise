# The site copy pack's cold read finds a Live futures row that says "come next" and a jargon line in New this week

**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

*Delivery seat, 2026-10-25, the publish and cold read that section C of the site copy pack asks for
(`docs/staging/advisor/done/DIRECTOR_STEER_THE_SITE_COPY_PACK_FOR_A_NEWCOMER_2026-10-25.md`).*

## What was published

The generators were re-run from the landed code, not from Monday's run (there is no run newer than
19 Oct; the next is Monday 26 Oct). The explore cast and its static block, the capabilities feed,
the Knowledge index claim count (already current, 6 of 6 at 25 Oct, no change) and Home's build strip
now carry the A-section copy. The Monday publish will redraw them from the new run; the copy is
already in the generators, so that redraw changes figures, not wording.

## Cold read, by what a newcomer meets

1. **Capabilities, "Futures beyond the real record" computes Live while its text says the forward
   years "come next".** The pack predicted this. It is a status derived from `W1_2_generate_futures`,
   which is at target; the honest status needs an atom for the forward years to cite. File as a
   minted atom, not hand-typed copy. Until then the badge overstates the row.
2. **Home, "New this week", first bullet** ("The map: the register's design, and the Collect and
   Testing pilot's generated findings") is internal vocabulary. The other two read as plain
   English. The reader takes the first sentence of the stretch log's plain-English line, so the
   cause is the log entry, not the reader: that entry's line needs rewriting for a newcomer.
3. **550 against 548.** Explore says the run's book is 550 customer groups; Home says 548 households
   served. Different populations, both correct. Recommendation: keep both only if Home's line names
   its denominator ("548 households served over the run"); it does, and Explore says "accounts".
   Not a defect now; revisit if either label drifts.
4. **Explore's cast** reads as the drafted intro, renewal story in plain words with the 99.9%
   printed as stored, and both empty slots end on what closes them. No change.
5. **The household-figure check** (founding book of about 400 on both fuels) waits for Monday's run.
6. **The five sheets** were cold-read when A3 landed (chips as words on the score sheet and its SVG).
   Not re-opened here: nothing under them changed since.

## Not done

Rendered-browser check of the pages was not run in this worktree; the reads above are of the
generated JSON and HTML.

## Disposition, items 1 and 2

*Autonomous worker, 2026-10-25.*

1. **Futures row.** No new atom was minted: the 24 Oct ruling
   (`advisor/done/DIRECTOR_RULING_FORWARD_YEARS_COME_RIGHT_AFTER_THE_BASICS_2026-10-24.md`) already
   names `EP16_anchored_generators` (L0 of 3) as the forward years' atom. The row now cites it beside
   `W1_2_generate_futures`, so it computes Building (Live 9 to 8, Building 1 to 2) and goes Live only
   when EP16 reaches target.
2. **New this week.** The 24 Oct map entry in `docs/status/SEAT_STRETCH_LOG.md` now carries an
   `**In plain English:**` line, which `tools/harness_page_figures.week_highlights` shows in place of
   the title from the next publish on.

Item 5 (founding book of about 400 on both fuels on Home, and an explore redraw that changes only
figures) still waits for Monday 26 Oct's run. This finding stays open until then.

## Item 5, closed

*Autonomous worker, 2026-12-11, read off the 10 Dec publish (c43e7d34dc, `site/data/customer_sample.json`).*
The founding book (accounts `SYN-2016-*` plus `C1`..`C9`) is 238 households on 402 supply points,
against `founder_accounts: 400` in `docs/design/FOUNDER_BOOK.yaml` (unit: supply points). Of those
households, 164 (69%) take both fuels, 63 take electricity only and 11 take gas only. That makes it a
dual-fuel book, as Home's story says. The sample's 995 rows hold every founder, so this is a count and
not an estimate. Nothing on Home needed changing. Closed.
