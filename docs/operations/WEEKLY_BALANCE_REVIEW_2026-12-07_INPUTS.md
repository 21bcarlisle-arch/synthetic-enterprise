# Inputs for the 7 Dec weekly balance review

Written ahead of the review, so the review reads these rather than re-deriving them.

## The records share (director ruling 1 Dec, item 2)

**What it is.** A records commit is a non-merge commit on `origin/main` that touches only
bookkeeping: staging and finding documents, the work store, observability state, status and
hand-off notes, weekly reviews and map rows (`RECORD_PREFIXES` in `tools/product_machinery_split.py`).
A close-out folded into a commit that also changes code, world, supplier, knowledge or site is the
work, not a records commit. Folding it in is what the ruling asks for.

**How to read it:** `python3 -m tools.product_machinery_split --records 2026-11-30T00:00Z 2026-12-07T00:00Z`

**The cap and the target, and how each was chosen.**

- **Cap: under 50%.** This is the ruling's own word, "a minority".
- **Target: 34%, set by the machine.** No published benchmark exists for a bookkeeping share of
  commits. So the target comes from our own record: the median of the eight weeks before the
  23 Nov spike. Those weeks ran 32.1, 29.7, 46.3, 39.8, 30.1, 35.1, 35.5 and 33.4% (28 Sep to
  22 Nov). The median is 34.25%, rounded down to 34%.
- **The target may itself be lax.** A third of all commits as bookkeeping was never judged right.

**Readings so far (measured 1 Dec, about 13:45Z):**

| Week | n | records | share | against the cap |
|---|---|---|---|---|
| 16 to 23 Nov | 500 | 167 | 33.4% | under |
| 23 to 30 Nov | 391 | 214 | 54.7% | **over** |
| 30 Nov to 1 Dec, part week | 110 | 50 | 45.5% | under, but above target |

The 30 Nov review's rough count gave 218 of 383 (57%). Its precedence rule differed, so the two
are close but not identical.

**From now on:** close-outs (`work_items --done`, advisor `## Done` moves, continuation notes) go
in the commit that does the work, not in a commit of their own.
