# Premise spent: ep4-l3-graded-on-the-low-high-take-up-pair

**Severity:** RECORDED · **Lane:** C_customer_ops · **Epoch:** 2 · **Atom:** `EP4_collections_journey`

Re-drawn 2026-12-10 after the work had landed. Re-measured against origin/main (e2f2ee2596):

- ff8d0e3f2e moved both advisor files to `docs/staging/advisor/done/`. The ruling's Done section reads
  `Decision: curriculum yes`, corrected from "strategy yes" in e2f2ee2596.
- e2f2ee2596 lands the prereg (`docs/staging/records/SEAT_PREREG_EP4_L3_ON_THE_LOW_HIGH_TAKE_UP_PAIR_2026-12-10.md`),
  `tools/payment_behaviour_setting_book.py` and its test.
- Both books are queued: `longjob-ep4-l3-pair-{low,high}-queued` with `--peak-mb 7000 --expect-minutes 100`,
  artefacts `/var/tmp/ep4-l3-pair/{low,high}/payment_behaviour_counts.json`. Their `--awaits` signal
  `/var/tmp/se-landed-ep4-l3-graded-on-the-low-high-take-up-pair.sha` exists and holds e2f2ee2596, so they
  are no longer waiting on the landing. When this was written, neither artefact existed yet.
- The grading continuation `grade-ep4-l3-on-the-low-high-take-up-pair` is live and held on both artefacts.
  **DO NOT relaunch the books**: they are in flight over the same seeds.
- The MAJORs from fb6f558251: the PSR-hold item is closed (b4435cb97c), and the leaver-hold book is graded (93ef0419cd).
  The small-balance finding and the closed account's world-case finding are still open in `docs/staging/`.
  The pick reads them as derived items (`work_items.all_items`), so they are queued without a fork.
- The salvage continuation `...-lands-from-be6176a9e1` is spent (its landing is e2f2ee2596), so it is dropped.

Nothing left to build. Released without re-running anything.
