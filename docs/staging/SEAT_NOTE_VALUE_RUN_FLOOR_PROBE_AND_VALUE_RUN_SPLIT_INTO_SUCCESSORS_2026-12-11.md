# value-run-floor-probe-and-value-run was drawn after its own part landed and three successors held the rest (11 Dec)

**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

- **(3) The K8 page on the heating leg.** Landed in 25f8d67110 (11 Dec, 06:34), an ancestor of origin/main. The build waits for the director (G9). That raise is the live continuation `floor-heating-leg-g9-raise`.
- **(1) The 2017-06 probe table.** Carried by `value-run-need-records-probe-read`, which waits on `/var/tmp/seat-exec-probe2/side.json`. That file does not exist yet. `probe.out` there gets as far as pricing (23 short-lookback first terms) and prints no payment or basket table.
- **(2) The three-arm value run scored against P5-P15.** Carried by `value-run-three-arm-need-scoring`. Its wait file, `/var/tmp/se-landed-value-run-floor-probe-and-value-run.sha`, exists, so it can be drawn now. It was not re-run here, to avoid launching a second copy over the same seeds.
- **(4) C31 minutes.** Nothing is owed: level 0, blocked_on PB4, and time stays None.
- This tick released the item and dropped its continuation. No work was redone.
