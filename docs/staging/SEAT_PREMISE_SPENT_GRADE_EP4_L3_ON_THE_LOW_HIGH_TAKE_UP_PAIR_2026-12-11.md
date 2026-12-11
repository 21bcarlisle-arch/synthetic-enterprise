# EP4 L3 on the low/high take-up pair was drawn after it had landed: disposition, not work (2026-12-11)

**Severity:** RECORDED · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

*Seat executor, 2026-12-11. Drawn as `grade-ep4-l3-on-the-low-high-take-up-pair`.*

Every leg of the draw is already on origin/main, in 6d85f8d4d0 (an ancestor of origin/main, checked at draw):

- **Prediction results beside the prereg.** `docs/staging/records/SEAT_PREREG_EP4_L3_ON_THE_LOW_HIGH_TAKE_UP_PAIR_2026-12-10.md`,
  "Results, written 2026-12-11 beside the predictions above, which are unedited".
- **Blind collections-head Expert Hour on both books.** `docs/design/simplifications/EP4_collections_journey.yaml`
  `expert_hour_findings`, "EXPERT HOUR 2026-12-11". Verdict: FAIL at both ends, HELD AT 2. Legs 1 and 2 pass and
  legs 3, 4 and 5 fail on both books. The walls are clean.
- **No level move**, so the site-page leg ("on a pass") does not apply. The shipped world still answers None with its reason.

What is left is already carried by the three successors this item's ticks wrote:
`ep4-a-meter-debt-leaves-the-credit-ladder` (B1), `ep4-a-plan-covers-ongoing-use-k8` (B2, K8 page first),
and `ep4-default-book-at-94462e3c5d-attributes-bad-debt` (attributing the halved bad debt). Nothing was re-run.
