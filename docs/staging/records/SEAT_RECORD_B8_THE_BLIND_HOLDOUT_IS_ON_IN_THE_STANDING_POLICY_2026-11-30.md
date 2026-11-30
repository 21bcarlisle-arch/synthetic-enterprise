**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 4 · **Atom:** `B8_discovered_price_sensitivity_holdout` · **Claim:** `b8-flip-the-blind-holdout-on-after-the-five-grades`

# B8's blind retention holdout is ON in the standing policy: both preconditions were checked first

*Delivery seat (executor worktree), 2026-11-30. This record lands in the same commit as the flip,
`B8_BLIND_HOLDOUT_ON_IN_THE_STANDING_POLICY = True` (`company/policy/decision_policy.py`). The
predictions it will be graded against were filed on 23 Nov, before any book carried it:
`SEAT_PREREG_B8_THE_HOLDOUT_SWITCHED_ON_IN_THE_STANDING_POLICY_2026-11-23.md`. Nothing in that record
is amended here.*

## The preconditions, each checked against the record rather than the item's word

**P4: the five grades are read on a book that does not carry the flag. HELD.** All five were read
on `run_output_f2c6979d01_20261124T215935Z.json` (S0). The flag was False at f2c6979d01.

| grade | commit |
|---|---|
| ending-term belief, Q1–Q6 | 9c1b757134 |
| KNIFE3 I1–I5 | e5ae50719c |
| won-switch P2–P5 | c2e2b551a8 |
| D48 at SPAR 0.5 | d6e2edbc8a |
| dual household's answers | `docs/staging/done/SEAT_FINDING_THE_DUAL_ANSWER_FIX_HALVES_THE_HOUSEHOLDS_APART_BUT_THE_NAMED_RESIDUE_IS_OVER_A_THIRD_2026-11-25.md` |

**STEP 0 of the switch order: #1 and #3 are on origin, and S3's book is read. HELD.**
- `CONTRACT_THE_FIRST_TERM_AT_THE_QUOTED_STRIKE = True` (`simulation/live_population.py`).
- `SETTLEMENT_LOSSES_APPLIED = True` (802a18f42).
- S3 was graded in 831ef765f1. S2's G1 held on 30 Nov.

B8 is step S4 in `SEAT_RECORD_THE_DEFAULT_OFF_SWITCHES_AND_THE_ORDER_THEY_FLIP_IN_2026-11-24.md`.

**P5 step 1: Directions ¶7 is read before the flip. HELD: ¶7 does not turn it off.** Ofgem's
Market-wide Derogation Directions (7 Apr 2022) were read in full on 30 Nov. ¶7 has two conditions,
and both are reporting duties to the Authority:
- (a) report any change of circumstances without delay;
- (b) notify the Authority in writing within 5 days of relying on the Direction.

No paragraph requires a Fixed Retention Tariff to reach every Existing Customer. ¶3(a) limits who an
FRT may be available *to*. It does not set who it must reach. The Nov 2025 renewal leaves the
Directions unchanged to 31 Mar 2027 (¶3.14), and treats "eligibility" as an open design question
(¶3.7). The verbatim text is in
`docs/domain_artefact_library/regulatory/slc_22b_fixed_retention_tariff_derogation.md`. The
knowledge page `retention_slope_per_pound_of_renewal_cut.md` §3 is corrected beside its old "not
read this pass" claim (K8).

The holdout as built withholds only the proactive approach. It never withholds the re-fix tariff,
the SLC 22C end-of-fix statement, or the reactive save from a customer who asks.

**GAP, not resolved here.** SLC 0 (Standards of Conduct, fair treatment) has not been read against
a randomised approach. It is not a P5 condition. If it is read and bars a randomised approach, that
falls under P5's "regulation" rule, and the flag goes back off.

## What the flip moves

- `CURRENT_POLICY` and every arm built from it with `replace`: VALUE_ARM, its learned, capped and
  capped-learned variants, and FLAT_SUPPLIER. FLAT_SUPPLIER has no tiers, so it makes no offers to
  hold.
- `NAIVE_POLICY` is written out field by field, not built from CURRENT, and stays off.
- The field's dataclass default stays False.

Two test legs are re-keyed, from "off" to the property:
- every standing policy's switch is the flag, except NAIVE's, which is False;
- CURRENT's switch is the named flag, whatever its value.

The mutations, run on the new legs:
- **Flag replaced by a literal `True` in CURRENT:** the AST leg goes red.
- **Dataclass default flipped to True:** the off-by-default test goes red. Each mutation was run
  in memory and reverted (`/var/tmp/se-b8-mut.py`).

## What comes next

The first standing book whose producing commit descends from this one is graded on P1–P5 of the
23 Nov record. P5's off-rule binds that book, and every book after it.

This flip is a decision change. Per the order record, it re-bases every arm that follows it, and
S5 (the smart-meter exchange) waits behind it.
