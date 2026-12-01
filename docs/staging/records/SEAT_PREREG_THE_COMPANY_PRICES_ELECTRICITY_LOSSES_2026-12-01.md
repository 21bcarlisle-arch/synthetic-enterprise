# Pre-registration: the company prices the electricity losses it is settled for (2026-12-01)

**Filed before either arm exists.** Knowledge: `docs/market_research/regional_supply_cost_under_one_national_price_2026-10-25.md` §3c.

## The question

Since S3 (802a18f42e, 27 Nov) the world charges the supplier for T&D losses on domestic electricity,
about 10.6% of electricity energy cost: −£78,079 on S1's £733k book
(`SEAT_GRADE_S3_THE_LOSSES_ARM_AGAINST_S1S_BOOK.md`). The company prices none of it. How much of that
does the company win back once its fixed strike and its floors carry the published multiplier, and
what does the world's answer cost it in customers?

## The variable, and only it

`company.pricing.settlement_losses.COMPANY_PRICES_SETTLEMENT_LOSSES`: False (off arm) against True
(on arm). Everything else is identical: the same landed commit, default book, world digest and seeds.
On, the company's electricity forward is restated per metered MWh before the strike and the floor
are built: `forward × the GB-median single-rate multiplier in force on the term start`. That lifts:

- the fixed strike, for first terms (`quote_first_term`) and renewals (`quote_renewal`);
- the competitive ceiling's own cost floor (`_apply_competitive_ceiling`);
- writer 1's discount floor and the value arm's base (`pre_margin_unit_rate` in `renewal_rate_chain`);
- the save's floor (`term_cost_floor`) and the advice desk's term contribution.

Gas does not move. The world is not touched.

Printed at real inputs before this was filed: the pre-margin floor rises by £3.84/MWh at a £40
forward in Jun 2016 (×1.0949), £25.33 at £250 in Apr 2022, £36.25 at £350 in Jan 2023, and £10.05 at
£80 in Jun 2025 (×1.1212).

## Predictions

- **P1 (mechanism).** On electricity fixed terms present in both arms with the same account, term
  start and company forward, where the ceiling does not bind, the struck rate moves by
  `forward × (m − 1) × (1 + capital share)`. The median ratio of observed to predicted move is
  0.98–1.02. Outside this means the switch does not reach the strike as built.
- **P2 (writer 1).** The share of writer-1 discounts that are `floored_at_cost` rises. I give no band:
  that share has never been printed on a book carrying losses.
- **P3 (net).** Published net rises by **£15k–£55k** on this book, which is less than the world's loss
  charge on it. The rest goes in the world's answer: fewer wins at the higher quote, and more leavers
  at renewal.
- **P4 (customers).** Electricity accounts live at the run's end fall by 0–8%.
- **P5 (ratio).** Electricity wholesale-plus-loss cost as a share of electricity revenue falls from
  the 372beda92f book's 41.3% to 38–40%.
- **P6 (the wall's disagreement).** Non-domestic electricity terms are priced with losses the world
  never charges them. Their count and revenue move are printed. I make no prediction of size.

**M2, said before the answer.** A rise in net from higher rates is cost recovery, not value created
for any household. Value created per household (`value_ledger`) is printed beside net in the grade.
A net gain bought by lower household value is reported as a transfer.

## Off-rule

Keep the default **off**, and record the reason, if any of these holds:

- P1 is outside its band, because then the switch is not wired as described;
- net falls;
- electricity accounts at end fall by more than 10%.

Otherwise flip the default in a commit citing this file and the grade, and delete the switch once
that grade stands.

## The rows of 228db81cc it would move

`SEAT_RESULT_THE_272K_PROFIT_FALL_601887D76A_TO_372BEDA92F_ATTRIBUTED_2026-12-01.md`:

- **§2, "Electricity losses … £53k–£74k".** The world's charge stays. The on arm adds the company's
  recovery against it, so the net effect of losses becomes the charge less P3.
- **"electricity wholesale cost rose from 36.8% to 41.3% of electricity revenue".** P5 says the on arm
  moves this back toward 38–40%.
- **"Per bill, net fell in every year … in 2022 from −£11.07 to −£16.28".** The crisis years carry the
  largest losses in pounds, so they gain most per bill. I give no band per year.
- §1 (scale), §3 (the four corrections) and §4 (the unattributed £11k) are not moved.

## The pair, and when

- Queued only after the B12 grading book (`longjob-b12-default-book-b28fff8358`, artefact
  `/var/tmp/se-b12book/run_output_b28fff8358_b12.json`) exists. B12 grades writer 1's floor with the
  switch off, and this pair must not compete with it for memory or move its floor.
- Off arm: `/var/tmp/se-losspricing/off/run_output.json`, awaiting the B12 artefact.
- On arm: `/var/tmp/se-losspricing/on/run_output.json`, awaiting the off arm's artefact. It runs in its
  own worktree at the same commit, with the switch's one line set to True before the run.
- Both arms use `python3 -m tools.run_annual_report`, the default book that B12 uses.

**Queued 2026-12-01 at 4734b6fb2** (on origin): `longjob-losspricing-off-4734b6fb2-queued`, awaiting the
B12 artefact, and `longjob-losspricing-on-4734b6fb2-queued`, awaiting the off arm's. Worktrees are
`/var/tmp/se-losspricing/wt-{off,on}`. The two differ only in line 40 of `company/pricing/settlement_losses.py`,
checked with `diff -r` over `company/`.
