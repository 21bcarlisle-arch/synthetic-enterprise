**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `B10_competitor_switching_response`

# The value-pricing gap has no declarable twin, so the stale-row rung redraws a refusal (2026-12-01)

## What happens

`background.gap_ledger_reconciler` grades `tools/couple_value_based_pricing.py` as `never_landed`
("family gap tool whose output appears in no ledger row"). The doorbell's RUNG 4b turns that into
"run `python3 -m tools.couple_value_based_pricing --write-ledger`". The tool measures the gap and
then refuses to write it:

> ledger NOT written: the map does not declare B10_competitor_switching_response ->
> B4_competitor_field (it says None). Writing the row would invent a coupling and publish it as
> the map's. Declare the twin on the map first.

The refusal is correct. But it cannot be cleared from the map, because
`background/coupled_triad.build_coupling` derives twins only from atoms whose short id starts with
`C` (line ~232: `if not twin_short.startswith("C")`). `B4_competitor_field` is a `B` atom, so no map
edit can declare it. The same refusal has now been drawn three times today: by the seat's re-take
record (`docs/staging/records/SEAT_RESULT_W2_11_RETAKE_ON_0690162CF6_…_2026-12-01.md`), by its
later tick, and by this tick.

## The reading, each time unchanged

At 9ccb615e6c, on the tracked `docs/reports/run_output_latest.json` (1,030 accounts, a
reproducible selection): the price-belief gap is **1.020** (company 0.2772 against no-skill
0.2718). That is worse than the flat rule. The run is "not fit to run": 195 of 1,022 accounts sat at
the highest margin and 10 at the floor. The skill leg (`inference_claim`) is 0.482 against a null
interval of 0.407–0.591, so it cannot be told from chance.

## What would close it (proposal)

There are two honest routes. Choosing between them is a design call on what the twin of a pricing
rule is.

1. **Widen `build_coupling`** so a declared `coupled_twin:` on a world row is read whatever the
   twin's prefix, keeping the disagreement check. Then declare `B10 -> B4` on the closed row. Before
   that, ask whether `B4_competitor_field` really is the company side of this gap. The company's
   acted belief is `company/crm/competitive_pressure`'s posterior, which no atom row names as its
   own.
2. **Exempt the tool from `never_landed`**, with its reason ("a decisions comparison whose skill
   leg is inside the null interval; publishing it as a coupled gap would read as inference"), so the
   rung stops offering a command that is designed to refuse.

Recommendation: route 2 for now. The tool's own docstring says the honest comparison is REALISED
(two full runs, one per arm), and until that exists the ledger has nothing to say about inference
here. Route 1 belongs to whoever builds that two-run comparison.

## Disposition, 2026-12-02: route 2, keyed to the property rather than a list

Drawn a fourth time (re-run at dadc28dad6: gap 1.020, company 0.2772 against no-skill 0.2718, the
same reading as 9ccb615e6c, so nothing moved). `gap_ledger_reconciler` now reports a family tool
whose write is gated on `coupling_is_declared(` while the map couples none of its write-site atoms
as `gated_on_undeclared_pair`. That status is drift, so it stays visible, but it is not
refreshable, so RUNG 4b stops offering a command the tool will refuse. It is not an exemption
list, because an "undeclared pair" rule alone would have muted five legitimate tools (couple_clv,
cohort, contact, pb3, supply_start all land rows for pairs the map does not couple). It reverts to
`never_landed` the moment the map declares B10's twin. Route 1 still belongs to whoever builds the
REALISED two-run comparison.
