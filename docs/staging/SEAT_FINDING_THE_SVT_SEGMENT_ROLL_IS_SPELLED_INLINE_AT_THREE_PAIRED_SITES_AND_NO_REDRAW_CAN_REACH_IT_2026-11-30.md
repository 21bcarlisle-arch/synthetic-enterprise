**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# The SVT segment roll is spelled inline at three paired sites, and no redraw can reach it

Found while taking the paired-comparison inventory
(`docs/staging/records/SEAT_RECORD_PAIRED_COMPARISON_SITES_AND_THE_SHARED_DISTURBANCE_REQUIREMENT_2026-11-30.md`).

## What is wrong

The default-tariff household's segment roll is the disturbance behind every SVT departure. It is built
inline, `random.Random(f"svt_inertia_{account}_{date}").random()`, in three places:

- `simulation/run_phase2b.py` ~4271: the segment's own departure;
- `simulation/move_with_us_answer.py` 56: a mover on the default tariff answers on its next segment's roll;
- `simulation/coin_drawn_decision_set.py` 422: the B8 holdout's SVT leg.

These are two branches of paired comparisons (move-with-us vs none; holdout vs treated), and they
share the disturbance only because the string happens to be typed identically. Two consequences:

1. **No floor can re-draw it.** `REDRAW_KEYS` covers the elasticity and the renewal roll. A floor
   over an SVT-heavy book therefore under-reports its spread, and nobody can see that from its output.
2. **The spellings can drift.** A change to one f-string (for example `start.isoformat()` against a
   stored `term_start_str` in another format) silently puts the pair on independent dice. That is the
   rankq shape, and the class control cannot see it, because there is no named function to check.

## Done means

One named function in `simulation/customer_events.py` (beside `churn_roll_for_renewal`), the three
sites calling it through the module attribute, the world byte-identical (same string, same
`Random`, so R13 holds), and `svt_roll` added to `REDRAW_KEYS` so the class control in
`tests/simulation/test_every_redraw_key_reaches_both_branches_of_every_paired_site.py` covers it.
