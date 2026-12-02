# The BSC's Settlement Day, Settlement Period and Clock Change Day

**Type:** REGULATION COMMONS artefact. This file records the TEXT and its citation, readable by
every lane. Each lane's *reading* of it stays its own.

**Why it exists.** GAP T1 on `docs/market_research/gb_time_convention_and_clock_change_days_2026-12-02.md`:
the project's time convention rested on NESO's field definitions and the measured Elexon record, not
on the Code's own words. The glossary URL first tried (`bscdocs.elexon.co.uk/bsc/bsc-section-x-annex-x-1-general-glossary`)
returned 404.

**Provenance.** Primary. Read 2026-12-02 from Elexon's BSC document pages, which carry the full text:

| # | source | version |
|---|---|---|
| P1 | BSC Section X-1: General Glossary, `https://www.elexon.co.uk/bsc/document/bsc-section-x-annex-x-1/` | v133.0, effective 2026-10-29 |
| P2 | BSC Section X-2: Technical Glossary, `https://www.elexon.co.uk/bsc/document/bsc-section-x-annex-x-2/` | v62.0, effective 2026-10-29 |

## The text

P1, Annex X-1:

- "**Settlement Day**": "means the period from 00:00 hours to 24:00 hours on each day;"
- "**Settlement Period**": "is defined in Annex X-2;"
- "**Clock Change Day**": "means the twenty four hour period commencing at 00:00 during which a
  Clock Change occurs;"
- "**Clock Change**": "means a step change in local time in accordance with the beginning and ending
  of summer time in Great Britain as defined by the Summer Time Act 1972;"

P2, Annex X-2, paragraph 4 (Timing Conventions):

- 4.2.2 "Spot times are an instant in time, and have no duration."
- 4.3.1 "Settlement Period j starts at the spot time occurring at the beginning of the half hour and
  ends at the spot time occurring exactly thirty minutes later. The spot time at the beginning of
  one period therefore coincides with the spot time at the end of the previous period."
- 4.3.2 "For the avoidance of doubt the first Settlement Period of a Settlement Day begins at the
  spot time 00:00 on the current Settlement Day (D), and ends at the spot time of 00:30 for the
  current Settlement Day D."
- 4.3.3 and 4.3.4 define a separate "UTC Period" and "UTC Day" in the same words, from 00:00 UTC.

## What the text does not say

- It never states a count of 46, 48 or 50 periods. The count follows from 4.3.1 (contiguous real
  half hours) and a Settlement Day running from local 00:00 to 24:00. Because the Code keeps a separate
  UTC Day (4.3.3-4.3.4), the plain Settlement Day must be the local one. That is a reading, not a quotation.
- "Clock Change Day" is called a "twenty four hour period" though the clock change makes it 23 or 25
  real hours long. The phrase names the calendar day; it does not assert its length.
- The Code does not number periods by clock reading. 4.3.1 numbers them by elapsed half hours, which
  is the convention `sim/settlement_clock.py` declares.
