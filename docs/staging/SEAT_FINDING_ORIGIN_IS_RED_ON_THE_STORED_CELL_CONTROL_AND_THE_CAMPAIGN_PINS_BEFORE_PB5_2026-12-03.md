**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** 3 · **Atom:** `W1_14_weather_cells_for_household_heat_load`

# Origin is red on the stored-cell control and on the campaign pins, and neither red is PB5's (2026-12-03)

Measured on origin/main b7305241ee, with no PB5 bytes in the tree (isolated worktree, `git status`
clean but for observability churn):

```
FAILED tests/simulation/test_net_new_acquisition.py::test_c_every_quote_the_campaign_paid_for_is_BOOKED_as_acquisition_spend
FAILED tests/simulation/test_net_new_acquisition.py::test_c_the_window_filter_excludes_nothing_at_the_shipped_configuration
FAILED tests/simulation/test_every_settling_domestic_premise_reads_a_complete_stored_cell.py::test_every_domestic_non_hh_premise_resolves_to_a_complete_stored_cell
3 failed, 61 passed
```

## 1. The campaign pins

The shipped campaign is 2,966 quotes, against a pin of 3,089 (02eacf24b). The PB5 tick measured the
same 2,966 / £64,328.76 on 749c76d497. I cannot yet say which landing moved it. The candidates
since 23 Nov are c08d6d5a57 (the losses pricing default) and c99ccf8927 / 9a2df00f95 (the
settlement clock-change reads). The re-measure rides in the PB5 landing, because the gate selects
`test_net_new_acquisition.py` for `net_new_acquisition.py`, and it is declared there with
`--drops`. That is a re-pin, not a cause found.

## 2. The stored-cell control

22 domestic premises settle on the legacy shape for want of stored weather. Examples: PROS-2016-0099
→ E504N0241, PROS-2023-0223 → E535N0170, and PROS-2018-0018 is 21.1 km from any held cell. This
is the closed W1_14 finding (`seat-finding-half-the-redrawn-book-...`, done on 2dcf6b7097) coming
back. The campaign re-size changed WHICH prospects are drawn, and the new ones occupy cells the
store does not hold.

The PB5 salvage d1fb4860a0 carries the PB5 tick's own `build_weather_world --build` on this store
(/tmp/pb5_win_leg/weather.log). **CORRECTED (same day, before landing):** I first wrote here that
it was "not this fix", because none of the failing cells is among its 26 new `cells.json` rows.
That was wrong. Several failing cells (E504N0241, E535N0170, ...) are already held on origin with
temperature only, and the build filled their ERA5 columns in `daily.csv.gz`, which a `cells.json`
diff cannot see. Measured: with those three files on origin, the control passes (2 passed).
Compared cell by cell through each version's `regime_of_cell`, there are 0 rows missing and 0
values changed, and 109,590 blanks are filled (10 cells x 3,653 days x 3 ERA5 columns). The
origin store has had no commit since the salvage's parent 749c76d497. The 79 cells that still hold
temperature only are outside the book (`validate_weather_world` names them), as they were before.

**Repair:** the salvage store lands ON ITS OWN, ahead of PB5, in this commit. PB5 re-lands after it
with no weather path.

**What it implies:** a campaign re-size silently re-opens store coverage. The control catches it,
and the import-derived gate selects it for a change to the campaign's modules. That is why every
PB5 landing since land6 was refused on a red that was not PB5's.
