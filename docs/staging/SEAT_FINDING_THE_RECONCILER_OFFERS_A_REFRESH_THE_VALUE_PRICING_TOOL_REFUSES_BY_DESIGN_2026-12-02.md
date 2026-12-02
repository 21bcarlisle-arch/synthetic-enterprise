**Severity:** RECORDED · **Lane:** A_strategy_governance · **Epoch:** unassigned · **Atom:** `unminted`

# The reconciler offers a refresh that the value-pricing tool refuses by design, so every doorbell draws a step no tick can take (2026-12-02)

**What happened.** The 2026-12-02 scheduled-tick doorbell (RUNG 4b, STALE-GAP-ROW) drew
`tools/couple_value_based_pricing.py (never_landed) -> python3 -m tools.couple_value_based_pricing
--write-ledger`. Run at `def2b9fdfc` against the tracked `docs/reports/run_output_latest.json`
(1030 accounts, world `cdba75ebb9197b33`), the tool measured and then refused to write:

> ledger NOT written: the map does not declare B10_competitor_switching_response -> B4_competitor_field
> (it says None). Writing the row would invent a coupling and publish it as the map's.

`coupled_gap_ledger.json` is byte-identical before and after. The reconciler still reads
`never_landed`.

**Why the two controls disagree.** The tool's refusal is correct (its docstring, lines ~1565–1580:
a row keyed on an undeclared pair is the MIS-SUBJECTED defect one step early). `B4_competitor_field`
is in `maturity_map_closed.yaml`, and no live row declares B10's twin. The reconciler's rule
(`REFRESHABLE_STATUSES` includes `never_landed`; `runners_for` checks only for `--write-ledger`
and `__main__`) counts the tool as invocable. So the offered command can be typed, but by
construction it can never land the row. That is exactly the wedge the comment above
`REFRESHABLE_STATUSES` says the narrower rule should exclude.

**The measurement, so it is not lost (not published; it has no row):** price-belief gap **1.020**
(company 0.2772 against no-skill 0.2718): worse than the flat rule. Fit to run: False. The value
arm sits at its grid ceiling on 195 of 1022 accounts. Its ranking, 0.482, is inside the
no-information interval 0.407–0.591 on 54 decisions.

**Proposed remedy (one of two, not both):**
1. The map owner declares B10's twin on a live atom, if one is real. B4 is closed, so that is a
   design question, not a fix. Or
2. The reconciler reads a tool-declared refusal (e.g. a module constant naming the undeclared
   pair) and reports the item as `blocked_on_map` instead of refreshable. That stops it re-drawing.

Recommendation: (2). It is the one-leg check. The control that would prove it: a `never_landed`
tool whose write refuses on an undeclared pair is absent from `refresh_work`, AND a
`never_landed` tool that does write is still present. One assertion over both.
