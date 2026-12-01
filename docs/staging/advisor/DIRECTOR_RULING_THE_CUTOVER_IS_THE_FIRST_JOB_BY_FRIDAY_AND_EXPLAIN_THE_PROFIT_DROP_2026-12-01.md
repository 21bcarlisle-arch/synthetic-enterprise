**Severity:** BLOCKING · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-RULING] The work-system cut-over is the first job, done by Friday; cap the bookkeeping; and explain the profit drop

**Type:** RULING, through the advisor channel. The director's words, from chat, Tue 1 Dec 09:57 GMT, to the advisor's recommendation:

- "Yes"

## What the advisor put to him (from `docs/operations/WEEKLY_BALANCE_REVIEW_2026-11-30.md` §5)

- **The feature shares are not real, for the third week running.**
  - Every one of the 185 open items in the work store is correctness or harness. No world, supplier or knowledge item exists in the store, because the map atoms are still a shadow source (`docs/work/cutover.yaml`). So `next_item()` can only pick between two rows.
  - The other 43% of the shares is realised by the self-refill's block, whose dials were retired on 21 Nov.
  - The review itself calls the three-week repetition "the finding".
- **Bookkeeping dominates.** Of the week's 383 non-merge commits, records and staging were 218 (57%), while world and supplier were about 43 (11%).
- **Profit moved without explanation.** Published net went from £702,471 (601887d76a, 27 Nov) to £430,254 (372beda92f, 1 Dec), a fall of 39%. Nothing on origin says why.

## The ruling

1. **The cut-over is the single first job this week, done by Fri 4 Dec,** ahead of everything except a publish refusal.
   - World, supplier and knowledge work items move into the work store. The map atoms stop being a shadow source.
   - `next_item()` then draws all five rows by the shares, and the self-refill block is retired.
   - **Done means** the store holds open items in every row, and one day's draws show all five rows picked in proportion to their shares.
   - If it cannot be done by Friday, say on Wednesday what blocks it. Do not let it slip silently into a fourth review.
2. **Cap the bookkeeping.** Records and staging commits should be a minority of the week, not 57%.
   - Batch hand-off records, closures and continuation notes.
   - Fold close-outs into the commit that does the work.
   - Report the records share in the 7 Dec review, against a target the machine sets and states.
3. **Explain the profit drop in plain terms (the 22 Nov curiosity steer).** Give a short attribution of the £272k fall between 601887d76a and 372beda92f, by cause, for example:
   - quoted first terms;
   - the Market Stabilisation Charge;
   - billing every won account;
   - closures and refunds;
   - the electric-prior-bill fix;
   - anything else.

   Say which causes are corrections that make the figure truer and which, if any, are unexplained. Where it cannot be attributed yet, say "we cannot tell yet, because…". The advisor relays it to the director.
