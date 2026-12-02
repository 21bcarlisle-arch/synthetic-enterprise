# Startup anchors -- computed freshness

Generated: 2026-12-02 by `tools/startup_anchor_freshness.py`.

Every age below is computed from this repository's history at HEAD. **Do not use the HTTP
`last-modified` header of any of these URLs to judge freshness**: the GitHub Pages mirror
uploads the whole `docs/` tree as one artefact, so any publish restamps every file in it,
and a document untouched for a month is served with today's date.

**If you are orienting, read this table first.** It is the whole set of surfaces the
machine keeps current, and what each one is for. Anything not here is either static or
not maintained -- so it tells you what the project IS, not what it is currently doing.

| Anchor | What it is for | Last really changed | Age (days) | Verdict |
|---|---|---|---|---|
| `docs/PROJECT_OVERVIEW.md` | This document | 2026-12-01 | 1 | FRESH |
| `docs/design/DIRECTOR_CANON.md` | The director's canon in one home, every ruling quoted with its id and date | 2026-11-25 | 7 | UNDATED |
| `docs/design/THE_MODEL_ON_A_PAGE.md` | The model on a page — the mission, the three currencies and the two timeframes, in the director's frame | 2026-11-15 | 17 | UNDATED |
| `docs/operations/OPERATING_MODEL.md` | How the seat operates — what it gets on with, what it escalates to the director with a proposal, what is reserved, and the end-to-end check it owns | 2026-10-19 | 44 | UNDATED |
| `docs/operations/MONDAY_NOTE_FOR_THE_DIRECTOR.md` | The director's Monday note — what he decided this week and whether it landed, what waits on him, what the seat closed on its own recommendation, and what the machine owes overdue; rewritten when Monday's step opens (`background/weekly_rhythm.py`) | 2026-10-28 | 35 | UNDATED |
| `docs/direction/priority_order.yaml` | The director's priority order as the map expresses it, and whether the draw follows it (`tools/draw_follows_the_order.py`) | 2026-11-30 | 2 | UNDATED |
| `docs/reports/ANNUAL_REPORT.md` | The book's own annual report, regenerated each publish | 2026-12-01 | 1 | UNDATED |
| `docs/market_research/ASSUMPTIONS.md` | Every sourced assumption the world is built on, with its anchor and its gaps | 2026-11-19 | 13 | FRESH |
| `docs/status/LATEST.md` | What just happened and what the machine is working on now | 2026-12-01 | 1 | FRESH |
| `docs/status/STARTUP_ANCHORS.md` | The computed age of every anchor on this page, and what each is for | 2026-12-02 | 0 | FRESH |
| `docs/status/SEAT_STRETCH_LOG.md` | Why each stretch of work went the way it did — the corrections, what was stopped short of, the reasoning behind a call | 2026-12-02 | 0 | UNDATED |
| `docs/direction/DIRECTION.yaml` | What the delivery seat is currently steering by, and what it has recorded as wrong | 2026-12-02 | 0 | UNDATED |
| `docs/direction/decisions.jsonl` | The append-only record of decisions taken, oldest to newest | 2026-12-02 | 0 | UNDATED |
| `docs/status/PROJECT_STATE.txt` | Build state — current phase and test count, generated each publish | 2026-12-01 | 1 | FRESH |
| `docs/institutional/knowledge_map.md` | What we know and what we have NOT established, with the gaps named | 2026-11-24 | 8 | UNDATED |
| `docs/institutional/reading_log_against_the_gaps.md` | The knowledge gaps as work, since each gap this reading log lists is a `knowledge` item the draw picks (`background/work_items.items_from_knowledge_gaps`), so editing the log edits the knowledge row's queue | 2026-11-19 | 13 | UNDATED |
| `docs/operations/MAINTENANCE.md` | The monthly maintenance runbook this machine operates under | 2026-11-14 | 18 | UNDATED |

`FRESH` recent · `OLD` genuinely old and honest about it (not a defect) · `UNDATED` states
no date of its own, so this table is the only age a reader gets · `LIES` its own date is more than 3 days from its real one · `MISSING` not in HEAD.

## The header's stated figures

The sentence under the title states four quantities. Each is graded against the range its
own named source took over the 3 days either side of the
date that sentence declares -- so a figure computed when the header was written agrees, and
one typed from memory does not.

| Figure | Stated | Its source could have said | Verdict |
|---|---|---|---|
| commits | 16,667 | 16,541 – 16,708 (`git rev-list --count`) | AGREES |
| lines | 1,257,889 | 1,253,814 – 1,258,993 (newlines across every `*.py` in the git index) | AGREES |
| modules | 3,939 | 3,924 – 3,943 (the count of `*.py` in the git index) | AGREES |
| tests | 35,885 | 35,885 – 39,465 (CLAUDE.md's Build line, floored by the test functions in the git index) | AGREES on the floor only on this run -- too large was ruled out at the commit that wrote this sentence |

`AGREES` inside the band · `OVERSTATES` / `UNDERSTATES` a number its own source never carried in that window · `UNGRADED` the source did not exist that far back, so this figure is unchecked and the reader is told so rather than reassured · `SOURCE_GONE` the source existed and stopped being readable inside this window, which is a refusal rather than an unchecked figure -- nobody chooses for a source not to have existed yet, and somebody chose this · `BELOW_THE_INDEX_FLOOR` the figure is smaller than the number of test functions the repository actually contains, which no collection can be.

**These four verdicts are not all worth the same, and the reader is owed that.** `commits`, `lines` and `modules` are graded against git, which nobody can type into. `tests` is graded against another hand-typed line -- CLAUDE.md's Build stamp -- so its band is only as independent as that line is. It is floored by the index on every run. It is CAPPED by a real collection only at the commit that writes the figure (`ABOVE_A_REAL_COLLECTION` refuses there), because that collection costs most of a minute and the figure cannot change anywhere else. So on this published table an `AGREES` on `tests` rules out a count that is too small, and the row itself says whether, and when, too large was ruled out.
