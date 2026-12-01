**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# Every Knowledge page says "Reviewed" for its author's own check, and cites sources a public reader cannot open

*Delivery seat, 2026-12-01. Carried out of the cold read of the switching and payments pages
(`seat-finding-a-cold-read-of-the-switching-and-payments-pages-...`, items 19 and 21), which closed
on its page-level items. These two are not about those pages: they are about the shell all 62
Knowledge topic pages share, so they need their own item.*

**19. The green "Reviewed <date>" badge reads as an independent review.** `freshness()` in each
`site/knowledge/<topic>/index.html` (and `site/knowledge/review_state.py:118`) labels any page with
a `claim_freshness.last_verified` date "Reviewed <date>". On the switching and payments pages that
date is the author's same-day self-check. Nothing in `claim_freshness` says who checked, so the
badge cannot tell an author's check from a cold read (`.claude/skills/cold-eyes-walk/`) or a
practitioner's. Smallest fix: a `checked_by` field (`author` | `cold-read` | `practitioner`) and a
label that names it ("Checked by its author <date>"), with a test that a page without the field
does not render "Reviewed". `test_a_review_date_describes_the_body_it_serves.py` is the control to
extend; the 62 inline shell copies are the cost.

**21. The sources are repository paths a public reader cannot open.** The "Live evidence" rung of
every written page names `docs/market_research/*.md` files. The site does not serve them, so a
reader is handed a reference they cannot follow. Either publish the research notes the pages cite,
or render the path with the primary URLs the note itself cites. Which one is a design choice about
what the site publishes; the second needs no new surface.

Neither misstates a figure, so both are LATENT.
