**Severity:** LATENT · **Lane:** W1_market_weather · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] One declared GB time convention, and clock-change days checked as a class (2026-12-02)

**Type:** STEER, through the advisor channel. The director's words, from chat on Wed 2 Dec:

- 11:20 GMT: "Should we have mcp for UK? https://gabrielziembicki.com/mcp/"
- 11:21 GMT, on the advisor's recommendation below: "Yes"

## What the advisor found (check it)

- **The source** is one person's MCP server for Poland's power market (PSE and ENTSO-E data): "Independent project, not affiliated with PSE. No guarantee of accuracy." Its value is not the MCP but the documented data model: "groups the data into tables with descriptive names and documents the columns, units, and time conventions."
- **No MCP for Poesys.**
  - The company may not open a socket (the wall), and a live market feed would also leak the future into historical runs.
  - The machine already holds Elexon, NESO and Open-Meteo locally.
  - Unofficial UK servers exist (Elexon, NESO, Carbon Intensity, Luminus), but an unvetted intermediary between us and primary data adds risk and no knowledge.
- **What matters for us is the time convention.** In GB half-hourly data:
  - a day has 48 settlement periods, but 46 on the spring clock change and 50 on the autumn one;
  - streams mix UTC and UK local time;
  - MW and MWh are confused when converting half-hours;
  - some BMRS streams are revised after first publication.
- **Several places handle these separately.** `git grep` finds clock-change, DST or 46/50-period handling in at least:
  - `sim/elexon_fuel_outturn.py`, `sim/system_prices_history.py`, `sim/grid_carbon_history.py`, `sim/grid_carbon_future.py`;
  - `sim/profile_class_1.py`, `sim/profile_class_3.py`;
  - `simulation/hedged_settlement.py`;
  - and many files under `company/` (billing, carbon footprint, collections, working days).

  That is the VAT shape (one rule, many implementations), and the advisor has not checked whether they agree. No single document states the convention (only `docs/observability/PHASE_1b_SUMMARY.md` mentions it).

## The outcome wanted

1. **One declared convention, in one place.** A short knowledge page, or a section of an existing data page, stating:
   - the canonical time base (UTC or local, and where each is used);
   - settlement periods per day, including 46 and 50;
   - how a settlement period maps to a UTC instant;
   - MW against MWh per half-hour;
   - which source streams are revised, and which version the world uses.

   Cite Elexon's BSC definitions and the NESO data portal's field definitions.
2. **Inventory every implementation** that converts time, settlement periods or half-hour energy. Say whether each follows the declared convention, by reference or by its own code.
3. **One control over the class.** A test that runs the spring and autumn clock-change days of at least two years through each inventoried path. It asserts the period counts (46, 50), the energy totals (no half-hour lost or double-counted), and that UTC instants agree across paths. Mutation-prove it: drop one period on a short day, and it must fail.
4. **Where implementations disagree,** fix towards the declared convention, one at a time, stating any result that moves (re-baselining is fidelity, blind to company results).
5. **Prefer one shared helper over many copies** where the inventory shows duplication. That is a proposal with a REUSE block, not a sweeping refactor.

## Reading-log entry to append

| Date | Source | Shared by | What we took | Verdict |
|---|---|---|---|---|
| 2026-12-02 | Gabriel Ziembicki, Polish power market data model via MCP (PSE, ENTSO-E; independent, no accuracy guarantee) | Director | No MCP for us (the wall; data already local; unvetted intermediaries). Take the documented time conventions: declare GB's once and check clock-change days across every implementation as a class. | ADAPT (time convention) |

## Risk

Touches: one knowledge page or section; a cross-path test; then targeted fixes.
Blast radius: any half-hourly figure, if a path is found wrong. Fixes are stated and re-baselined.
Probable failure mode: **a test that only exercises the paths already known to be right.** Mitigated by the inventory, and by treating any path the test cannot reach as a finding.

Proportionality: correctness, class-level. Knowledge first, then implement.

— Director steer, 2 Dec 2026, his words above; the reading and drafting are the advisor's.
