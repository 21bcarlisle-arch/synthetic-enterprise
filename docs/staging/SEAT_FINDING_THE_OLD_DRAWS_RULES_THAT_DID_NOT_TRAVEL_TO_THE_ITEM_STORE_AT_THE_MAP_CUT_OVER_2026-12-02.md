**Severity:** LATENT · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# The old draw's rules that did not travel to the item store at the map cut-over

Found on 2 Dec 2026 while deleting the retired dial draw (`supervisor._maturity_map_draw` and
`_maturity_map_draw_concurrent`, item (c) of the 1 Dec cut-over ruling). Deleting a draw means
deleting the tests that drive it. Before deleting each test I asked whether the rule it held had
moved to `work_items`. The decision map said two rules travel as `held`: the coupled triad and the
pass ceilings. The `PARKED` block_reason was added later, on 1 Dec. The tests showed the old draw
had more rules than that, and the store had dropped several of them on 1 Dec.

## What the store had dropped, measured on the live map, and what this landing does

| Rule in the old draw | In the store before | Live effect (2 Dec) | Now |
|---|---|---|---|
| Level-matched dependency (KEEP_BUILDING, 21 Jul): a dependency at `level_current + 1` is met; a parked (`idle`) dependency never blocks (ADVISOR_ANSWER_CANNOT_DRAW, 12 Jul) | any gapped dependency blocked | **21 of 94 steps** waited that the old draw would have offered, e.g. W1_23 and W1_24 on W1_14, which is already past the level they need | carried: `work_items._dependency_waits`; live comparison reads 0 differences |
| External `blocked_on` (a director act, not an atom) excludes the atom | dropped: `blocked_on` kept only when it named a gapped atom | none live today (all 5 `blocked_on` rows name atoms) | carried as `held` in `atom_holds`, through the old predicate `_is_externally_blocked` |
| A string `blocked_on`/`depends_on` | `list + str` raised and took down all of the map's steps | none live today | `_named()` normalises both forms |
| Epoch Rule 1: an `idle` atom is DISCOVER/FRAME only, "do NOT write BUILD code" | offered as an ordinary step, no instruction | **39 idle steps** open and pickable | the step's title carries the instruction and the doorbell renders a picked step's title |
| Product-only tick mode picks a product atom | called the old draw, which returned nothing for the real map after 1 Dec | product-only mode had offered no map work at all since the cut-over | `tick_mode.product_draw` picks through `next_item` over a view that holds non-product items |
| `tools/draw_follows_the_order` LIVE leg | captured the old draw, which returned nothing | every step read "no drawable atom" on Mondays | reads the store's eligible steps; the per-step share leg is gone, because the store picks by row (`work_items --window`) |

## Still open: three questions, none blocking

1. **The correctness stretch's per-atom refusal** (`correctness_stretch_refusals`, 11 atoms today,
   with `feature_share` 0.33) was applied inside the deleted draw. The store does not read it.
   The share table from the same 11 Nov ruling now gives features about a third, by row. Whether
   the per-atom hold should also travel is a question about the ruling's intent, so I have not
   decided it. `delivery_lane` still reads both functions. **Recommendation:** treat the share
   table as the ruling's successor, and retire the stretch block once the first full window (8 Dec)
   shows the supplier-feature and world-feature rows at or under their shares.
2. **The `[LEVEL HELD BEFORE ...]` warning** (`_format_atom_draw`, 3 Sep: stops a fork from
   rebuilding work a prior pass already built) does not reach a store pick. The doorbell shows the
   step's id, evidence and title, not the atom's hold note. Small to carry. Left out of this landing
   so that it stays a deletion plus the rules the tests exposed.
3. **FUT3's DRAW property** ("parked atoms are invisible to the draw") no longer holds in the form
   it was written. The store treats `idle` as "DISCOVER/FRAME only", not as "never offered". The
   module's DRAW leg is retired and its committed page says so. CLOCKS and DIAL still run.

4. **Two pass-ceiling tests were already red at HEAD.** They are
   `tests/tools/test_discovery_pass_ceiling.py::test_every_idle_discovery_entry_point_honours_the_pass_ceiling[concurrent]`
   and `test_MUTATION_every_entry_point_is_empty_when_every_offered_atom_is_saturated[single]`.
   Both run the idle lanes against the REAL map. On the real map those lanes return `[]` since
   1 Dec (`_the_map_is_in_the_store`), so the tests are vacuous. They are not caused by this
   change: I ran them on a worktree of HEAD and both failed there too. The same applies to
   `test_self_clearing_alarm_census::test_every_live_hit_is_dispositioned` (`dashboard.json`),
   which is unrelated. All three are left for the lane that owns them.

## Where the open questions stand, 8 Dec (re-landing)

The 2 Dec landing of this deletion was refused (`stale-copy`): `blocked_atom_visibility.py` and its
test delete names HEAD has, and the gate cannot tell a deliberate deletion from a stale copy. The
worktree was then reset, and the change survived only in the salvage commit `4cf99f681d`. It was
re-applied to origin on 8 Dec. Origin had moved 203 commits but only 10 lines in `supervisor.py`
(the advisor inbox tick), so the patch applied cleanly. This landing uses `--drops` for both paths,
because the probe they deleted ran the deleted draw.

1. **The stretch refusal: not decidable on the first window. Kept.** In the 1-8 Dec window
   (`35393af0f`), supplier_feature and world_feature both landed 0. That meets the letter of the
   recommendation above, but it is not evidence. An atom step cannot register a landing at all,
   because a level move is never counted
   (`SEAT_FINDING_THE_FIRST_FULL_CUT_OVER_WEEK_FAILS_BECAUSE_A_LEVEL_MOVE_IS_NOT_A_LANDING_2026-12-08.md`).
   So "at or under share" is an artefact of that counter. Retiring a control from the director's
   11 Nov ruling on that reading would err in our own favour (F11). The recommendation stands, and
   it can be graded on the first window after level moves count.
2. **`[LEVEL HELD BEFORE]`: carried.** `work_items._level_hold_suffix` appends the warning to a
   picked atom step's doorbell line, reading the same simplifications-store note. Two live gapped
   atoms carry one today: EP13 (9,914 B) and PB4 (21,096 B). The test covers both arms.
3. **`model_tier.RESERVED`: done.** The two dial-draw markers are deleted. Since this deletion,
   `test_every_reserved_and_pilot_marker_is_actually_emitted_by_supervisor` would have gone red on
   them. They are replaced by `docs/design/maturity_map.yaml#`, which every picked atom step carries
   as its evidence. The emission test now reads `work_items.py` as well as `supervisor.py`. A false
   match can only send a turn to Opus, which is the safe direction.

**Method note.** The 21-of-94 and 39-idle figures came from probes that I did not pre-register.
Neither one decided what to build. Each one checked whether a rule the deleted tests held was
still live.

## Reversal

The 1 Dec ruling's reverse route ("set `maturity_map` back to shadow") is gone along with the
deleted lane. Setting the flag to shadow now restores the SITE and DISCOVER/FRAME ladder lanes,
but not a BUILD lane. To reverse further, revert the deletion commit.
