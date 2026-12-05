**Knowledge:** the-bus-matrix

# The bus matrix: events, conformed dimensions, and metrics defined once (v1: billing and payments)

*K8 knowledge page, delivery seat, 3 Dec 2026, for the director's steer of the same day
(`docs/staging/advisor/DIRECTOR_STEER_A_CONFORMED_EVENT_MODEL_THE_BUS_MATRIX_AS_A_FEATURE_OF_OUR_APPROACH_V1_BILLING_AND_PAYMENTS_2026-12-03.md`,
with its amendment). His words: "code is cheap. Understand and context matters… It's not just what
but why. I also want events to be understood", and "plan for expansion not just code what weve asked
for so far". This page comes before the model file and the check (K8). It changes no world or
company value.*

Sources are graded **[P]** published, **[D]** discovery (our own code, read and not run), **[GAP]**
not established.

---

## 1. What it is, in plain words

Everything that happens in a supplier's life can be written down as an **event**: a half hour of
use, a bill issued, a direct debit changed, a payment taken or missed. Every event is described by
the same small set of **dimensions**: *who* (the household), *where* (the premise and its meter),
*on what terms* (the tariff), and *when* (time).

The **bus matrix** is one table. Its rows are the events and its columns are the dimensions. A tick
says that event is described by that dimension. **The columns are defined once and shared by every
row** — that sharing is what "conformed" means. If "when" means one thing for a half hour of use and
a slightly different thing for a bill, the two cannot be laid side by side, and a figure built from
both is wrong in a way no single figure shows.

**Each row also declares its grain**: the sentence "one row per …". *One row per meter per
settlement period* and *one row per account per billing period* are different events, even if both
are called "consumption".

**A metric is defined once, over one event, at its grain.** The average unit rate is the total cost
of the energy divided by the total energy, over the half-hour consumption event. It is not the
average of each bill's own rate, which weights a small summer bill the same as a large winter one.

## 2. Where it comes from [P]

- **Kimball and Ross, *The Data Warehouse Toolkit*, 3rd ed. (Wiley, 2013).** Chapter 1 sets out the
  bus architecture; chapter 4 introduces the four-step design (choose the business process, **declare
  the grain**, identify the dimensions, identify the facts) and the **enterprise data warehouse bus
  matrix**, rows as business processes and columns as conformed dimensions. "Conformed dimensions"
  is their term for a dimension that means the same thing, with the same keys and attributes, in
  every fact table that uses it. **[P]**
- **Slowly changing dimensions (type 2)**, same book, chapter 5: when an attribute changes (a
  household moves, a tariff is renewed), a new row is added with its effective dates rather than
  overwriting the old one, so a fact can be read "as it was then" or "as it is now". That is the
  point-in-time view our wall already requires (`company/interfaces/point_in_time_view.py`). **[P]**
- **Why it suits this project.** Kimball's argument for the bus is incremental: build one business
  process at a time, and each new one plugs into the columns that already exist. That is the
  director's extensibility ask, and the reason v1 is one domain. **[P]**

**What we take and what we do not.** We take the *idea*: rows, columns, grain, conformed
dimensions, metrics defined once, history kept. We do **not** build a data warehouse, a star schema
or a new store. The model is a declaration that existing code conforms to, checked by one test. No
rewrite (the steer's first rule).

## 3. The four layers (the diagram)

The diagram on the published page has four layers, top to bottom, as the amendment asks:

1. **Knowledge** — what is true and why: the regulation commons, published evidence, the
   practitioner (K4), and the GAPs. Every event, dimension and metric links to the knowledge page that
   defines it and says why it matters.
2. **The data bus** — events × conformed dimensions, with metrics defined once and three views per
   event (§4).
3. **Code and data** — the world, the wall and the supplier, each conforming to the bus, with one
   home per definition. The concept register (`docs/design/the_map/concepts.yaml`) already declares
   one home per concept per layer; the bus builds on it rather than beside it (REUSE).
4. **Checks, tests and observability** — the conformance check (a second definition is refused),
   mutation-proven tests, the harness's grades, and lineage: every published figure names its event
   and metric.

## 4. Three views of each event: truth, observed, inferred

The amendment replaces one "does the supplier see it?" column with three.

- **World truth** — what actually happened, with its hidden causes. Only the harness sees it.
- **Supplier observes** — what a real supplier receives, from which source, after what lag. **The
  epistemic wall sits between these two.**
- **Supplier infers** — what it estimates from what it observed, with uncertainty, naming the
  evidence.

The harness may grade each inference against the truth. **The grade never goes back to the
company**: a score the company could read or be tuned on is truth leaking through grading. This is
the existing rule that outputs are diagnostics, not targets (`build.not_a_target`), applied to
inference.

### v1 rows, billing and payments (the steer's draft, checked here)

| Event (grain) | Household | Premise and meter | Tariff | Time | World truth | Supplier observes (source, lag) | Supplier infers |
|---|---|---|---|---|---|---|---|
| Half-hour consumption (meter × settlement period) | ✓ | ✓ | ✓ | ✓ | exact use, with its causes (EV, occupancy, heating) | smart HH data, or periodic reads plus a profile; see the lag rows below | EV or PV likely, occupancy, shiftable load |
| Bill issued (account × billing period) | ✓ | ✓ | ✓ | ✓ | — (the supplier makes it) | its own record, at once | — |
| DD changed (account × review) | ✓ | | ✓ | ✓ | — (the supplier makes it) | its own record, at once | — |
| Payment taken or missed (account × collection) | ✓ | | | ✓ | cash position and the cause | a returned DD through Bacs ARUDD; its own ledger | ability to pay, arrears risk, vulnerability |
| Circumstance changed (household × change) | ✓ | ✓ | | ✓ | the change and its date | partly: a move notified, a PSR registration; often late or never | that something changed, from use and payment |

Two corrections to the steer's draft, beside it: **market state and weather are not ticked here**.
They describe the world's physics and wholesale market, which the steer puts out of scope, and a
bill or a DD change is not described by them; the cost of a half hour is, but through the tariff and
the settlement price, which are attributes of that row's measures, not separate dimensions in v1. A
bill and a DD change have **no hidden truth**: the supplier makes them, so truth and observation are
the same record. The interesting rows for the wall are consumption, payment and circumstance.

A third correction, added 5 Dec 2026: **half-hour use is not simply "seen after the read lag"**. A
supplier sees it only from a smart meter that is communicating, and only at the granularity the
access rules allow, and those rules changed inside our 2016–2025 record: Ofgem's 2012 Data Access and
Privacy Framework gave the supplier monthly data without consent, daily data unless the household
opted out, and half-hourly data only with its opt-in; SLC 47 as modified in 2022 made
settlement-purpose half-hourly access the default, with an opt-out
(`smart_meters_and_half_hourly_settlement_2026-10-25.md`, lines 157–172). **[P]** The visibility of
this row is therefore a dated rule, not one answer. A traditional meter, or a smart meter in
traditional mode, is seen only at a read (D0010), and between reads through an estimate. The
simulated household chooses no data granularity yet (`meter.hh_data_consent`, a gap in the concept
register). The declaration `docs/design/the_map/bus_matrix.yaml` carries this as the row's
`visibility.rule`.

### The lags, from the industry's own flows (K2: cited, not chosen)

| What | Standard | Status |
|---|---|---|
| Meter reads (non-half-hourly) | DTC flow **D0010** "Meter Readings" | **[P]** confirmed (Elexon P300 requirements; already cited in `what_a_supplier_holds_to_size_a_direct_debit.md`) |
| Half-hourly data to the supplier | DTC flows **D0036** and **D0275** (validated HH advances) | **[P]** confirmed: Elexon P300 requirements say suppliers "will continue to receive the D0036 and D0275 data flows" |
| Change-of-supplier read | DTC flow **D0086** | **[P]** that it is a settlement read flow used at change of supplier (`a_new_accounts_first_months_2026-10-30.md`, Elexon training material); its exact catalogue title **[GAP]** — not confirmed against the DTC catalogue |
| When settlement volumes are final | BSC runs SF (1 month) to RF (14 months) | **[P]** `elexon_settlement_run_timetable_verified.md` |
| The timetable changes | Market-wide half-hourly settlement (MHHS), migrating now; RF shortens to four months | **[P]** same note. A dated change in the time dimension, not one constant |
| A direct debit that fails | Bacs **ARUDD**, with reason codes 0–8 | **[P]** `payments_and_direct_debit_2026-10-25.md` |
| How many days after collection an ARUDD arrives | | **[GAP]** not stated in the sources we hold |

### Other standards, and what we do with each

| Standard | What it is | Verdict |
|---|---|---|
| IEC CIM (61968/61970) | the utility industry's common information model | borrow names where they fit; do not adopt the schema |
| SAREF / SAREF4ENER (ETSI) | an ontology for smart appliances and energy | borrow names where they fit; do not adopt |
| SKOS (W3C) | a vocabulary of concepts, labels and definitions | **already adopted** by the concept register (prefLabel, altLabel, definition) |
| Semantic-layer practice (e.g. dbt MetricFlow) | each metric defined once, over a named source, at its grain | follow the idea; no new tool |
| OpenLineage, OpenTelemetry | lineage of a figure back to its inputs; traces | follow the idea (every published figure names its event and metric); no new dependency |

Strong prior, from the steer: follow the idea, not the tool. No new dependency without its own case.

## 5. What our code does today [D]

Read, not run, on 3 Dec 2026 (HEAD 45fd32ae29):

- **Time** has one declared home since 2 Dec: `sim/settlement_clock.py` and
  `gb_time_convention_and_clock_change_days_2026-12-02.md`. That work is the time dimension's
  settlement-period level; the v1 model absorbs it rather than repeating it. Its higher levels (day,
  month, season, billing period) have no declared home. **[D]**
- **Average unit rate** is computed in one place, per bill, as unit charge ÷ kWh
  (`saas/bill_generator.py`, `average_unit_rate_gbp_per_mwh`). `company/billing/dd_review.py` reads it
  from one bill; `tools/generate_customers_json.py` re-weights it by kWh across bills, which equals
  Σcost ÷ ΣkWh. That looks conformed; the check will say so or not. **[D]**
- **Bill shock** is the known define-twice case. `what_bill_shock_is.md` (1 Sep) defines two
  experiences in two populations: a DD change for DD payers, the bill itself for others. In code, the
  term is read or computed in about twenty modules across `company/`, `saas/`, `simulation/` and
  `tools/`, and `saas/customer_reaction.py` computes a bill-difference percentage two ways in one
  function (against last year, lines ~99, and against a rolling average, ~131). Whether each of these
  is a second definition or a legitimate reader of one is what the check is for. **[D]**
- **Arrears** has a declared world home (`simulation.arrears_engine`) in the concept register. **[D]**

## 6. Adding something new (the extensibility path)

1. **Say what it is and why** — the event's grain sentence, which need it informs (M3), and its
   three views — on its knowledge page, before code.
2. **A new event is a new row.** Tick the existing columns it uses. If it needs a column that does
   not exist, that is a new dimension (step 3), not a private field.
3. **A new dimension is a new column**, checked across every row that should carry it.
4. **Its metrics are defined once**, over that event, and every published figure names them.
5. **Record the cost**: time to add and errors found after, against the last comparable addition.

The first real use is the prepayment top-up and self-disconnection row (19 Nov steer; its knowledge
page is `prepayment-and-self-disconnection`). Planned rows, each needing its own page first: EV
charge or battery cycle; offer made and answered; switch in or out; complaint or contact.

## 7. What is not known [GAP]

- Whether bill shock's twenty mentions hide one, two or more live definitions: the check answers it.
- Whether a conformed model makes an addition cheaper here: measured on the prepayment row, against a
  baseline that must be written before that addition starts.
- The ARUDD return lag in days, and D0086's catalogue title.

## 8. Design choices, and why

- **A declaration plus one check, not a store.** The failure is "one meaning, two homes"; a check
  that refuses the second home attacks it directly. A warehouse would be a rewrite.
- **Build on the concept register.** It already holds one home per concept per layer in SKOS terms. The
  bus adds grain, events and the dimension ticks; it is not a second vocabulary.
- **v1 is billing and payments only.** It holds the known define-twice cases (bill shock, unit rate),
  and Kimball's method is one process at a time.
- **The inferred column is graded only by the harness** (§4).

## Sources

- Ralph Kimball and Margy Ross, *The Data Warehouse Toolkit: The Definitive Guide to Dimensional
  Modeling*, 3rd ed., Wiley, 2013: ch. 1 (bus architecture), ch. 4 (four-step design, bus matrix,
  conformed dimensions), ch. 5 (slowly changing dimensions).
- Elexon, P300 Final Requirements 2.0 (D0010, D0036, D0275 recipients):
  https://assets.elexon.co.uk/wp-content/uploads/2014/03/28163318/P300-Final-Requirements_2.0.pdf
- Elexon, CP0805, BSCP502 and the D0275 flow:
  https://www.elexon.co.uk/change-proposal/cp0805-amendment-to-bscp502-inclusion-of-the-d0275-dataflow/
- Elexon settlement run timetable, and MHHS: `docs/market_research/elexon_settlement_run_timetable_verified.md`.
- Bacs ARUDD reason codes: `docs/market_research/payments_and_direct_debit_2026-10-25.md`.
- W3C SKOS Reference (2009); IEC 61968/61970 CIM; ETSI SAREF4ENER; dbt MetricFlow; OpenLineage;
  OpenTelemetry: named for their idea, none adopted as a dependency.
