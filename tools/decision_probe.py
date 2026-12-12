"""Compare pricing RULES decision by decision: same customer, same moment, two rules.

REUSE: tools/decision_probe.py
CLASS: CUSTOM
INDEX: searched "decision probe", "counterfactual", "per decision" -- no existing row covers this.
       `tools/run_value_cycle_ab.py` is the book-level A/B this complements, not replaces: it
       runs each rule as its own arm, so the arms' books diverge the moment one keeps a customer
       the other loses, and by year ten they compare different populations.
       `company/analytics/counterfactual_retention.py` scores retention OFFERS, not price rules.

WHY (director, 2026-10-03). "The arms start with the same customers, but once one arm loses a
customer the other keeps, they hold different books." On the 2025 seeds, split survival paths
carried mean -4,753 and sd 3,677 per seed of the selection residual: the coin on whole remaining
lives, not decision quality. PROS-2016-0098 is that shape exactly.

WHAT THIS DOES. One engine run on the CONTROL path is the reference book. At every renewal the
probe:
  1. asks each rule what it would offer THIS customer NOW, from the same company observables (the
     pricing door is called again under the value arm's policy; the chain only appends to its own
     result object, so the reference run is unchanged);
  2. asks the WORLD its true P(stay) at each offer, re-asking `roll_lifecycle_event` with only
     the new rate changed, so the roll, the market, the household and its history are held fixed.
The row says what each rule would have earned on that customer at that moment, in expectation, with
no coin. Scoring is offline and microseconds per decision, so any number of rules can be compared
on one run.

THE HARNESS MAY READ THE WORLD'S TRUTH; THE COMPANY NEVER SEES IT. Both bindings are wrapped on
`simulation.run_phase2b`, the runner's own names, from here, so `simulation/` gains no import of
`company/` and the company decides exactly as it does in a live run.

WHAT IT DOES NOT YET COUNT, said so it is not read as counted: bad debt (a household's true
non-payment scales with the bill and is not in these rows), and continuation value (a customer kept
renews again). The first is a column to add. The second is the honest limit of a one-term,
per-decision score, and it is the price of holding the book fixed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
from collections.abc import Mapping
from pathlib import Path

RULES = ("flat", "value", "value_blind", "value_learned", "value_capped", "value_capped_learned")
#: The value arm with the company's payment history taken away -- arrears state, unpaid bills and
#: payment method stripped from the door, exactly what it saw before e0370bf94. Scored against
#: "value" on the same decision, it is the payment-history fix measured rule against rule.
PAYMENT_HISTORY_ARGS = ("arrears_state", "receivable", "payment_method")
#: The flat-at-level margins each decision is also priced at, GBP/MWh. The book-level A/B holds its
#: third arm at the value arm's own MEDIAN margin, which is only known after the value arm has
#: chosen; recording a grid lets `score` take the level the value rule actually produced, after
#: the run, without a second pass. A 5 GBP step keeps the chosen level within 2.5 of the median.
LEVEL_GRID = tuple(range(5, 155, 5))

#: The reference run's own renewal outcomes from the last `probe()`, as (customer, date, outcome):
#: what the control proves equals a plain run's, i.e. that probing moved nothing.
LAST_REFERENCE_EVENTS: list = []


def learned_arm_policies(price_response_in_pounds: bool = True):
    """(reference, learned, capped learned) for one keying of B8's learned correction.

    THE KEYING IS SET ON THE REFERENCE RUN TOO, because the churn desk books the slope under the
    policy active WHILE THE RUN IS RUNNING, and the reference run is the only run. Probing the
    pounds arm over a percent-booked ledger would apply a slope learned per percent to a move in
    pounds: the very mismatch the switch exists to remove. CURRENT_POLICY never applies the
    correction (`learn_price_response` off), so its keying changes only what is booked, never a
    decision, and the reference book is the same in both arms of the pair
    (SEAT_PREREG_B8_CORRECTION_IN_POUNDS_2026-12-02.md).

    Pounds is the standing keying since the pair graded (SEAT_RESULT_B8_CORRECTION_IN_POUNDS_
    GRADED_2026-12-03.md): the named policies are pound-keyed, and percent is the control.
    """
    from dataclasses import replace

    from company.policy.decision_policy import (
        CURRENT_POLICY,
        VALUE_ARM_CAPPED_LEARNED_IN_PERCENT_POLICY,
        VALUE_ARM_CAPPED_LEARNED_POLICY,
        VALUE_ARM_LEARNED_IN_PERCENT_POLICY,
        VALUE_ARM_LEARNED_POLICY,
    )
    if price_response_in_pounds:
        return CURRENT_POLICY, VALUE_ARM_LEARNED_POLICY, VALUE_ARM_CAPPED_LEARNED_POLICY
    return (replace(CURRENT_POLICY, learn_price_response_in_pounds=False),
            VALUE_ARM_LEARNED_IN_PERCENT_POLICY, VALUE_ARM_CAPPED_LEARNED_IN_PERCENT_POLICY)


def probed_policies(price_response_in_pounds: bool = True,
                    renewal_belief_against_cheapest_fix: bool = False,
                    renewal_belief_slope_centred: bool = False,
                    renewal_belief_regime_window: bool = False,
                    renewal_belief_own_payment_method: bool = False,
                    renewal_belief_slope_against_cheapest_fix: bool = False):
    """(reference, level base, value, capped, learned, capped learned) for one probe's switches.

    P1-P3 reach the probed arms only: the reference RUN keeps its own policy, so the book is the
    same in both halves of a pair. Q4 and B14's slope reference reach the reference run too (see
    `probe`), because they move what the desk BOOKS; each is refused there if the reference policy
    would ever apply it.
    """
    from dataclasses import replace

    from company.policy.decision_policy import VALUE_ARM_CAPPED_POLICY, VALUE_ARM_POLICY

    reference, learned, capped_learned = learned_arm_policies(price_response_in_pounds)
    arms = [reference, VALUE_ARM_POLICY, VALUE_ARM_CAPPED_POLICY, learned, capped_learned]
    for switch, on in (("renewal_belief_against_cheapest_fix", renewal_belief_against_cheapest_fix),
                       ("renewal_belief_slope_centred", renewal_belief_slope_centred),
                       ("renewal_belief_regime_window", renewal_belief_regime_window)):
        if on:
            arms = [replace(p, **{switch: True}) for p in arms]
    for switch, on in (("renewal_belief_own_payment_method", renewal_belief_own_payment_method),
                       ("renewal_belief_slope_against_cheapest_fix",
                        renewal_belief_slope_against_cheapest_fix)):
        if not on:
            continue
        if reference.learn_price_response:
            raise ValueError(f"{switch} on the reference run is decision-free only while the "
                             "reference policy never applies the learned correction; this one does")
        reference = replace(reference, **{switch: True})
        arms = [replace(p, **{switch: True}) for p in arms]
    # The level grid prices under the reference policy's other fields, switches included.
    return (reference, *arms)


def _annual_mwh(records, customer_id: str, commodity: str, term_start: str) -> float | None:
    start = (dt.date.fromisoformat(term_start[:10]) - dt.timedelta(days=365)).isoformat()
    kwh = [r.get("consumption_kwh") for r in records
           if isinstance(r, Mapping) and r.get("customer_id") == customer_id
           and r.get("commodity", commodity) == commodity
           and start <= str(r.get("settlement_date", ""))[:10] < term_start[:10]
           and isinstance(r.get("consumption_kwh"), (int, float))]
    return sum(kwh) / 1000.0 if kwh else None


def stayer_pays(offer: float | None, term_start_str: str, commodity: str,
                declinable: bool) -> float | None:
    """The rate a STAYER pays on `offer`, by the world's own rule: a household that stays never
    contracts a fix above the default it would otherwise be on, and is billed the default
    (`renewal_outcome`'s dominance rule, live while `DECLINE_A_FIX_ABOVE_THE_DEFAULT`). The
    default is read at the term start; the SVT segment it rolls onto reprices at each cap
    period, which this one-term score does not follow."""
    import simulation.customer_events as events
    import simulation.run_phase2b as runner
    from simulation.svt_product import _ex_vat as _svt_ex_vat

    if not declinable or offer is None:
        return offer
    outcome = events.renewal_outcome(
        event_type="renewed",
        position_vs_default=events.position_vs_default(offer, term_start_str,
                                                       commodity=commodity))
    if outcome != events.RENEWAL_DECLINED_FIX:
        return offer
    default = runner._account_state_svt_rate(commodity, term_start_str)
    return _svt_ex_vat(default) if default else offer


def applied_slope(commodity: str | None, renewal_year: int | None
                  ) -> tuple[float, float | None]:
    """(delta, mean exposure) of the learned slope THE PRICE APPLIED: pooled over every channel,
    because the renewal price reads the channel-blind belief (`value_based_renewal`'s
    `channel_blind=True` -> `EVERY_CHANNEL`). Read at the household's own payment method instead,
    a leg whose own channel had no slope shows delta 0 although the arm moved its price by the
    pooled one, and P3's -delta x x-bar reads a slope the arm never used. Call inside the learned
    arm's `policy_scope`: outside it no slope applies and this returns (0.0, None)."""
    from company.pricing.discovered_price_sensitivity import EVERY_CHANNEL, learned_reading
    reading = learned_reading(EVERY_CHANNEL, commodity, renewal_year)
    if reading is None:
        return 0.0, None
    return reading.delta, reading.mean_exposure


def _believed(chain) -> float | None:
    """The company's own P(stay) at the offer a priced chain struck, or None where the arm did
    not price (declined, or no decision)."""
    return next((e.get("believed_p_retain") for e in reversed(chain.value_arm_entries)
                 if e.get("believed_p_retain") is not None), None)


def probe(report_end: str | None = None, roll_seed: int | None = None,
          price_response_in_pounds: bool = True,
          renewal_belief_against_cheapest_fix: bool = False,
          renewal_belief_slope_centred: bool = False,
          renewal_belief_regime_window: bool = False,
          renewal_belief_own_payment_method: bool = False,
          renewal_belief_slope_against_cheapest_fix: bool = False) -> list[dict]:
    """Run the control path once and return one row per probed renewal.

    `roll_seed` re-draws every account's renewal dice (`churn_roll_for_renewal`) at that seed, as
    the A/B's churn-roll noise floor does: the same book and world, a different reference PATH. It
    never touches a rule's offer or the world's P(stay); it changes which renewals happen.

    `price_response_in_pounds` keys B8's learned correction in pounds on the reference run's
    booking and on both learned arms (`learned_arm_policies`), the standing keying; off, all
    three are keyed per percent, the graded pair's left arm kept as a control.

    `renewal_belief_against_cheapest_fix` sets P1's switch on every PROBED arm (value, blind,
    learned, capped, level grid) and on nothing else. The reference run's own policy is untouched,
    so the book, the path and every flat offer are the same in both halves of the pair, and only
    the belief the arms price on moves (SEAT_FINDING_THE_RENEWAL_BELIEF_MEASURES_A_FIX_AGAINST_THE_
    CAP_AND_APPLIES_ITS_CENTRED_SLOPE_THROUGH_ZERO_2026-12-06.md, P1).

    `renewal_belief_slope_centred` sets P2's switch the same way. It moves only the arms that apply
    a learned slope (learned, capped learned); every other arm, and the book, must be identical.

    `renewal_belief_regime_window` sets P3's switch on every probed arm the same way: the level and
    the slope read only closed years inside the current published regime. The reference run is
    untouched, so the book and every flat offer are identical across the pair.

    `renewal_belief_own_payment_method` sets Q4's switch on the probed arms AND on the reference
    run, for the reason the keying is (`learned_arm_policies`): the desk BOOKS B8's own move while
    the reference run runs, so a switch on the arms alone would apply a slope learned against the
    DD level to a move measured against the household's own method. The reference policy never
    applies the correction, so the switch there changes only what is booked, never a decision.

    `renewal_belief_slope_against_cheapest_fix` (B14) is set the same way as Q4, for the same
    reason: it moves B8's own move on both the booking and the applying side.
    """
    import random
    from dataclasses import replace

    import simulation.customer_events as events
    import simulation.run_phase2b as runner
    from company.policy.decision_policy import policy_scope
    from company.pricing.value_based_renewal import FLAT_AT_LEVEL
    from saas.tariff_pricing import TARGET_MARGIN_GBP_PER_MWH

    (reference_policy, level_base, value_policy, capped_policy, learned_policy,
     capped_learned_policy) = probed_policies(
        price_response_in_pounds, renewal_belief_against_cheapest_fix,
        renewal_belief_slope_centred, renewal_belief_regime_window,
        renewal_belief_own_payment_method, renewal_belief_slope_against_cheapest_fix)
    offers: dict[tuple, dict] = {}
    rows: list[dict] = []
    # (billing account, term start) -> the electricity row just written and the household's own
    # records, for the leg that rides on that roll. A household that left at the roll never prices
    # its other leg, so its entry is never taken: per household is read over households that stayed.
    rolled_legs: dict[tuple, tuple] = {}
    # The run loop asks through the typed record since 2026-10-12 (`decide_renewal`), so the probe
    # wraps that door and varies the record, not a keyword dict.
    real_price, real_roll = runner.decide_renewal, runner.roll_lifecycle_event

    def priced(inputs):
        result = real_price(inputs)
        if inputs.term_index >= 1 and inputs.struck_unit_rate_per_mwh:
            with policy_scope(value_policy):
                value = real_price(inputs)
                blind = real_price(replace(inputs, **dict.fromkeys(PAYMENT_HISTORY_ARGS)))
            # B8: the value arm pricing with the price response it learned from its own renewals.
            with policy_scope(learned_policy):
                learned = real_price(inputs)
                learned_delta, learned_mean_exposure = applied_slope(
                    inputs.commodity, int(inputs.term_start[:4]))
            # The value arm that knows a stayer is billed at most the default.
            with policy_scope(capped_policy):
                capped = real_price(inputs)
            with policy_scope(capped_learned_policy):
                capped_learned = real_price(inputs)
            levels, believed_at_level = {}, {}
            for level in LEVEL_GRID:
                with policy_scope(replace(level_base, name="level_arm",
                                          renewal_margin_arm=FLAT_AT_LEVEL,
                                          renewal_margin_flat_level_gbp_per_mwh=float(level))):
                    at_level = real_price(inputs)
                levels[level] = at_level.unit_rate_gbp_per_mwh
                believed_at_level[level] = _believed(at_level)
            held = {
                "billing_account": inputs.billing_account,
                "base_gbp_per_mwh": float(inputs.struck_unit_rate_per_mwh)
                - TARGET_MARGIN_GBP_PER_MWH,
                "offer": {"flat": result.unit_rate_gbp_per_mwh,
                          "value": value.unit_rate_gbp_per_mwh,
                          "value_blind": blind.unit_rate_gbp_per_mwh,
                          "value_learned": learned.unit_rate_gbp_per_mwh,
                          "value_capped": capped.unit_rate_gbp_per_mwh,
                          "value_capped_learned": capped_learned.unit_rate_gbp_per_mwh},
                "learned_delta": learned_delta,
                "learned_mean_exposure": learned_mean_exposure,
                "levels": levels,
                "believed_at_level": believed_at_level,
                "believed_p_retain_learned": _believed(learned),
                "believed_p_retain_capped": _believed(capped),
                "believed_p_retain_capped_learned": _believed(capped_learned),
                # Whether the world's decline-and-stay rule can reach this decision: the run loop's
                # own conditions, less the splice (a mid-term join is not a renewal this probes).
                "declinable": bool(runner.DECLINE_A_FIX_ABOVE_THE_DEFAULT
                                   and inputs.tariff_type == "fixed"
                                   and (inputs.segment or "resi") == "resi"),
                # WHAT THE COMPANY BELIEVED about this customer staying, at its own offer: the
                # value arm's churn belief, set beside the world's truth so the belief error is
                # measured per decision. None where the arm declined or did not price.
                "believed_p_retain": _believed(value),
            }
            key = (inputs.billing_account, inputs.term_start[:10])
            if inputs.commodity != "electricity" and key in rolled_legs:
                # A LEG THAT RIDES ON ITS HOUSEHOLD'S ELECTRICITY ROLL. The world draws a dual
                # household's renewal once, on electricity, which sorts first at one term start,
                # so this leg is priced AFTER that roll and is never rolled itself. Written here,
                # beside the row it rides on, so C34/C35 per household has the pair to merge.
                elec_row, household_records = rolled_legs.pop(key)
                rows.append(riding_leg_row(
                    elec_row, held, inputs.customer_id, inputs.term_start[:10], inputs.commodity,
                    _annual_mwh(household_records, inputs.customer_id, inputs.commodity,
                                inputs.term_start)))
            else:
                offers[(inputs.customer_id, inputs.term_start[:10], inputs.commodity)] = held
        return result

    def rolled(cid, term_start_str, commodity, records=None, customers=None, **kw):
        # The run loop passes these by keyword since `_roll_kwargs` (records_so_far=, customers=);
        # read them either way, so the probe follows the loop rather than its old call shape.
        records = kw.pop("records_so_far", records)
        customers = kw.pop("customers", customers)
        event = real_roll(cid, term_start_str, commodity, records, customers, **kw)
        held = offers.pop((cid, term_start_str[:10], commodity), None)
        if held is None:
            return event
        p = {}
        for rule in RULES:
            asked = {**kw, "new_rate_gbp_per_mwh": held["offer"][rule], "retention_modifier": None}
            p[rule] = real_roll(cid, term_start_str, commodity, records, customers,
                                **asked)["effective_retention_probability"]
        level_p = {}
        for level, offer in held["levels"].items():
            asked = {**kw, "new_rate_gbp_per_mwh": offer, "retention_modifier": None}
            level_p[level] = real_roll(cid, term_start_str, commodity, records, customers,
                                       **asked)["effective_retention_probability"]
        rows.append({
            "customer_id": cid, "billing_account": held["billing_account"],
            "term_start": term_start_str[:10], "commodity": commodity,
            "annual_mwh": _annual_mwh(records, cid, commodity, term_start_str),
            "base_gbp_per_mwh": round(held["base_gbp_per_mwh"], 4),
            "offer_gbp_per_mwh": {k: round(v, 4) for k, v in held["offer"].items()},
            # What a household that STAYS is billed under each rule's offer: the offer, or the
            # default where the world's decline rule refuses a fix above it.
            "stayer_pays_gbp_per_mwh": {
                k: round(stayer_pays(v, term_start_str, commodity, held["declinable"]), 4)
                for k, v in held["offer"].items()},
            "true_p_retain": p,
            # The household's price before this renewal, as the roll was told it: with each rule's
            # offer it gives the company's OWN move, which is what a price slope is learned from.
            "old_rate_gbp_per_mwh": kw.get("old_rate_gbp_per_mwh"),
            "learned_delta": held["learned_delta"],
            "learned_mean_exposure": held["learned_mean_exposure"],
            "believed_p_retain_value": held["believed_p_retain"],
            "believed_p_retain_learned": held["believed_p_retain_learned"],
            "believed_p_retain_capped": held["believed_p_retain_capped"],
            "believed_p_retain_capped_learned": held["believed_p_retain_capped_learned"],
            # The company's own P(stay) at each grid offer beside the world's: the belief curve
            # against the truth curve, per decision.
            "level_grid": {str(lv): {"offer": round(o, 4), "p": level_p[lv],
                                     "believed": held["believed_at_level"][lv],
                                     "paid": round(stayer_pays(o, term_start_str, commodity,
                                                        held["declinable"]), 4)}
                           for lv, o in held["levels"].items()},
        })
        if commodity == "electricity":
            rolled_legs[(held["billing_account"], term_start_str[:10])] = (rows[-1], records)
        return event

    runner.decide_renewal, runner.roll_lifecycle_event = priced, rolled
    real_dice = events.churn_roll_for_renewal
    if roll_seed is not None:
        events.churn_roll_for_renewal = lambda account, term_start: random.Random(
            f"probe_roll:{roll_seed}:{account}:{term_start}").random()
    try:
        with policy_scope(reference_policy):
            # THROUGH PHASE 4C, because that is where the world's EMERGENT bad debt is booked. The
            # settlement pass's own `bad_debt_gbp` is a flat placeholder (1-6% by segment) and
            # read alone it showed every household as an ordinary payer.
            from simulation.run_phase4c_on_phase2b import main as run_phase4c
            out = run_phase4c(report_end=report_end, policy=reference_policy)
            phase2b = out["phase2b"]
    finally:
        runner.decide_renewal, runner.roll_lifecycle_event = real_price, real_roll
        events.churn_roll_for_renewal = real_dice
    LAST_REFERENCE_EVENTS[:] = sorted(
        (e["customer_id"], e["event_date"], e["event_type"])
        for e in phase2b.get("customer_events") or [] if isinstance(e, dict))
    # THE WORLD'S OWN VERDICT ON EACH HOUSEHOLD'S PAYING, from the reference run: what the arrears
    # engine wrote off or provisioned for it, over the revenue it was billed. A truth the company
    # never sees; the harness may.
    revenue: dict[str, float] = {}
    for rec in phase2b.get("all_records") or []:
        if isinstance(rec, Mapping) and rec.get("customer_id"):
            revenue[rec["customer_id"]] = revenue.get(rec["customer_id"], 0.0) + float(
                rec.get("revenue_gbp") or 0.0)
    billed: dict[str, tuple[float, float]] = {}
    for cid, lines in (phase2b.get("arrears_lines_by_customer") or {}).items():
        lost = (float(lines["write_off_at_close_gbp"]) + float(lines["write_off_statute_barred_gbp"])
                + float(lines["stayer_provision_gbp"]) - float(lines["unbooked_bad_debt_gbp"])
                - (float(lines["dca_recovery_gbp"]) - float(lines["unbooked_recovery_gbp"])))
        billed[cid] = (max(0.0, lost), revenue.get(cid, 0.0))
    # THE TERM'S OWN BAD DEBT (2026-10-04). A lifetime share charges a decision with debt that
    # accrues after the next renewal -- PROS-2016-0098's 2017 renewal was scored with arrears it ran
    # up years later, which no rule could have priced. Each decision is charged only the write-offs
    # on bills dated inside the term it priced.
    from simulation.arrears_engine import balance_write_offs
    from simulation.household import households_whose_account_closed, supply_points_that_left
    bills = out.get("bills") or []
    churned = supply_points_that_left(
        households_whose_account_closed(phase2b),
        {r["customer_id"] for r in phase2b.get("all_records") or [] if isinstance(r, Mapping)})
    term_bad_debt_shares(rows, bills, balance_write_offs(
        bills, phase2b.get("per_customer_behavioral", {}), churned))
    later: dict[tuple, int] = {}
    for r in rows:
        later[(r["customer_id"], r["commodity"])] = later.get((r["customer_id"], r["commodity"]), 0) + 1
    seen: dict[tuple, int] = {}
    for r in rows:
        bd, rev = billed.get(r["customer_id"], (0.0, 0.0))
        r["true_bad_debt_share"] = round(bd / rev, 5) if rev > 0 else None
        k = (r["customer_id"], r["commodity"])
        seen[k] = seen.get(k, 0) + 1
        # How many MORE renewals this customer had on the reference path: a stand-in for what
        # keeping them is worth beyond this term. An estimate, scored as a range, never alone.
        r["reference_renewals_after"] = later[k] - seen[k]
    return rows


def riding_leg_row(elec_row: dict, held: dict, cid: str, term_start: str, commodity: str,
                   annual_mwh: float | None) -> dict:
    """The row of a leg priced at its household's renewal but never rolled: its own offers, base,
    volume and stayer's bill, with the world's P(stay) taken from the electricity row it rides on.
    That is the world's own rule, not a stand-in for one: the household's departure is drawn on the
    electricity leg at that leg's offer, so under each rule this leg is kept exactly when the
    household is. The world's decline-a-fix rule does reach this leg, so its stayer's bill is
    its own."""
    return {
        "customer_id": cid, "billing_account": held["billing_account"],
        "term_start": term_start, "commodity": commodity, "annual_mwh": annual_mwh,
        "rides_on": elec_row["customer_id"],
        "base_gbp_per_mwh": round(held["base_gbp_per_mwh"], 4),
        "offer_gbp_per_mwh": {k: round(v, 4) for k, v in held["offer"].items()},
        "stayer_pays_gbp_per_mwh": {
            k: round(stayer_pays(v, term_start, commodity, held["declinable"]), 4)
            for k, v in held["offer"].items()},
        "true_p_retain": dict(elec_row["true_p_retain"]),
        "old_rate_gbp_per_mwh": None,
        "learned_delta": held["learned_delta"],
        "learned_mean_exposure": held.get("learned_mean_exposure"),
        "believed_p_retain_value": held["believed_p_retain"],
        "believed_p_retain_learned": held.get("believed_p_retain_learned"),
        "believed_p_retain_capped": held["believed_p_retain_capped"],
        "believed_p_retain_capped_learned": held["believed_p_retain_capped_learned"],
        "level_grid": {str(lv): {"offer": round(o, 4),
                                 "p": elec_row["level_grid"][str(lv)]["p"],
                                 "believed": held["believed_at_level"][lv],
                                 "paid": round(stayer_pays(o, term_start, commodity,
                                                           held["declinable"]), 4)}
                       for lv, o in held["levels"].items()},
    }


def term_bad_debt_shares(rows: list[dict], bills: list[dict], write_offs: dict) -> None:
    """Set each row's `term_bad_debt_share`: GBP written off on this leg's bills whose period ends
    inside the term the decision priced, over the GBP billed on those bills. The term runs from
    the decision for ONE YEAR -- the fixed term it priced -- or to the leg's next probed decision if
    that comes sooner. Ending it at the next probed decision alone was wrong: a leg with no decision
    for years (on the SVT, or unrolled) swept every later year's arrears into one fix's score, which
    put PROS-2016-0098's 2017 term at 0.49 when that term is one year. `write_offs` is
    `arrears_engine.balance_write_offs`, keyed (customer, period_end, commodity). Each row also
    keeps its term's bills and write-offs (`term_bills`), so a run can be re-scored offline."""
    import datetime as _dt
    starts: dict[tuple, list[str]] = {}
    for r in rows:
        starts.setdefault((r["customer_id"], r["commodity"]), []).append(r["term_start"][:10])
    for v in starts.values():
        v.sort()
    by_leg: dict[tuple, list[dict]] = {}
    for b in bills:
        by_leg.setdefault((b.get("customer_id"), b.get("commodity", "electricity")), []).append(b)
    for r in rows:
        key = (r["customer_id"], r["commodity"])
        begin = r["term_start"][:10]
        later = [d for d in starts[key] if d > begin]
        year_on = (_dt.date.fromisoformat(begin) + _dt.timedelta(days=365)).isoformat()
        end = min(later[0], year_on) if later else year_on
        billed = lost = 0.0
        kept = []
        for b in by_leg.get(key, []):
            pe = str(b.get("period_end", ""))[:10]
            if begin <= pe < end:
                amount = float(b.get("total_amount_gbp") or 0.0)
                wo = write_offs.get((r["customer_id"], b.get("period_end"), b.get("commodity")))
                gone = float((wo or {}).get("amount_gbp") or 0.0)
                billed += amount
                lost += gone
                kept.append([pe, round(amount, 2), round(gone, 2)])
        r["term_bad_debt_share"] = round(lost / billed, 5) if billed > 0 else None
        r["term_bills"] = kept


def expected_term_margin_gbp(row: dict, rule: str, bad_debt: bool = True,
                             continuation: bool = False,
                             bad_debt_basis: str = "term") -> float | None:
    """What `rule` would have earned on this customer, in expectation, from this decision.

    Stay: the term's margin over the shared base x annual volume, less the household's TRUE
    bad-debt share of the bill it is charged (a higher price is a bigger unpaid bill). With
    `continuation`, keeping them is also worth their remaining reference-path renewals at the flat
    rule's margin, the same for both rules, so the only thing a rule moves is the chance of
    keeping it. Leave: nothing. No coin is rolled; the world's P(stay) weights both branches.
    """
    vol = row.get("annual_mwh")
    if not vol:
        return None
    # A stayer is billed what the world's decline rule leaves them on, not what was offered.
    # Rows written before 2026-10-03 carry no such column and are scored on the offer.
    offer = (row.get("stayer_pays_gbp_per_mwh") or row["offer_gbp_per_mwh"])[rule]
    stay = (offer - row["base_gbp_per_mwh"]) * vol
    # The term's own write-offs by default; the lifetime share where the row predates the column
    # or the caller asks for it (`bad_debt_basis="lifetime"`), so old runs still score.
    share = row.get("term_bad_debt_share") if bad_debt_basis == "term" else None
    if share is None:
        share = row.get("true_bad_debt_share")
    if bad_debt and share is not None:
        stay -= share * offer * vol
    if continuation:
        flat_margin = ((row.get("stayer_pays_gbp_per_mwh") or row["offer_gbp_per_mwh"])["flat"]
                       - row["base_gbp_per_mwh"]) * vol
        stay += row.get("reference_renewals_after", 0) * flat_margin
    return row["true_p_retain"][rule] * stay


def value_median_margin(rows: list[dict], rule: str = "value") -> float | None:
    """A value rule's median chosen margin over the decisions it priced: the level the book-level
    A/B holds its third arm at, taken from THIS book."""
    m = [r["offer_gbp_per_mwh"][rule] - r["base_gbp_per_mwh"] for r in rows
         if r["offer_gbp_per_mwh"].get(rule) is not None
         and r["offer_gbp_per_mwh"][rule] != r["offer_gbp_per_mwh"]["flat"]]
    return statistics.median(m) if m else None


def with_level(rows: list[dict], level: float, p_key: str = "p") -> list[dict]:
    """Rows with a `level` rule added at the grid point nearest `level`, kept with the grid's
    `p_key` chance: the world's P(stay), or `believed` for the company's own belief."""
    out = []
    for r in rows:
        grid = r.get("level_grid") or {}
        if not grid:
            continue
        key = min(grid, key=lambda k: abs(float(k) - level))
        extra = {}
        if r.get("stayer_pays_gbp_per_mwh") is not None:
            extra["stayer_pays_gbp_per_mwh"] = {
                **r["stayer_pays_gbp_per_mwh"],
                "level": grid[key].get("paid", grid[key]["offer"])}
        out.append({**r, **extra,
                    "offer_gbp_per_mwh": {**r["offer_gbp_per_mwh"], "level": grid[key]["offer"]},
                    "true_p_retain": {**r["true_p_retain"], "level": grid[key][p_key]}})
    return out


def _closes_on(row: dict) -> str:
    """The day a decision's one-year term ends: the first day the company has seen whether the
    household stayed and what that term wrote off."""
    import datetime as _dt
    return (_dt.date.fromisoformat(row["term_start"][:10]) + _dt.timedelta(days=365)).isoformat()


def best_level(rows: list[dict], p_key: str = "p") -> float | None:
    """The grid level with the highest summed term-basis margin over `rows`, the lower on a tie.
    `p_key="believed"` scores each level on the company's own churn belief instead of the
    world's P(stay): what a flat-rule supplier could actually compute from its book. A decision
    with no `p_key` chance at some level (the arm formed no belief there) teaches it nothing."""
    rows = [r for r in rows
            if all(g.get(p_key) is not None for g in (r.get("level_grid") or {}).values())]
    grid = sorted({float(k) for r in rows for k in (r.get("level_grid") or {})})
    if not grid:
        return None
    def total(level):
        return sum(expected_term_margin_gbp(r, "level") or 0.0
                   for r in with_level(rows, level, p_key=p_key))
    return max(grid, key=lambda level: (total(level), -level))


def ex_ante_levels(rows: list[dict], p_key: str = "p") -> dict[int, float | None]:
    """For each decision year, the flat level `best_level` picks from the decisions CLOSED before
    that year began -- no look-ahead in time. None where nothing had closed yet."""
    out = {}
    for year in sorted({int(r["term_start"][:4]) for r in rows}):
        book = [r for r in rows if _closes_on(r) < f"{year}-01-01"]
        out[year] = best_level(book, p_key) if book else None
    return out


def ex_ante_scores(rows: list[dict], a: str = "value_capped", p_key: str = "p") -> dict:
    """`a` against a flat level set in advance each year from the company's closed book, scored
    out of sample on the years that HAD a closed book, beside the hindsight level chosen on those
    same rows. The book-less years are reported, not filled."""
    levels = ex_ante_levels(rows, p_key)
    scored, unscored = [], 0
    for r in rows:
        level = levels[int(r["term_start"][:4])]
        if level is None:
            unscored += 1
            continue
        scored.extend(with_level([r], level))
    hindsight = best_level(scored)
    both = []
    for e, h in zip(scored, with_level(scored, hindsight) if hindsight is not None else []):
        # One row, two flat rules: `level` at the hindsight level, `ex_ante` at the year's own.
        row = dict(h)
        for col in ("offer_gbp_per_mwh", "true_p_retain", "stayer_pays_gbp_per_mwh"):
            if h.get(col) is not None:
                row[col] = {**h[col], "ex_ante": e[col]["level"]}
        both.append(row)
    return {"levels_by_year": levels, "hindsight_level": hindsight,
            "decisions_unscored_no_book": unscored,
            "vs_ex_ante": score(both, a=a, b="ex_ante"),
            "vs_hindsight": score(both, a=a, b="level"),
            "hindsight_vs_ex_ante": score(both, a="level", b="ex_ante")}


def score(rows: list[dict], a: str = "value", b: str = "flat", resamples: int = 2000,
          seed: int = 7, **terms) -> dict:
    """Per-decision difference a - b, summed, with a bootstrap over ACCOUNTS (an account's
    renewals are resampled together, so one customer's decisions are never treated as
    independent of each other)."""
    import random
    by_account: dict[str, float] = {}
    n = 0
    for r in rows:
        ea, eb = expected_term_margin_gbp(r, a, **terms), expected_term_margin_gbp(r, b, **terms)
        if ea is None or eb is None:
            continue
        by_account[r["billing_account"]] = by_account.get(r["billing_account"], 0.0) + ea - eb
        n += 1
    accounts = list(by_account.values())
    total = sum(accounts)
    rng = random.Random(seed)
    boots = [sum(rng.choice(accounts) for _ in accounts) for _ in range(resamples)] if accounts else []
    sd = statistics.stdev(boots) if len(boots) > 1 else None
    return {"decisions": n, "accounts": len(accounts), "total_gbp": round(total, 2),
            "bootstrap_sd_gbp": round(sd, 2) if sd else None,
            "snr": round(abs(total) / sd, 2) if sd else None}


def capped_scores(rows: list[dict]) -> dict:
    """The value rule that knows a stayer pays at most the default, against the value rule and
    against a flat price at ITS OWN median margin."""
    level = value_median_margin(rows, "value_capped")
    levelled = with_level(rows, level) if level is not None else []
    return {"capped_median_margin_gbp_per_mwh": level,
            "capped_vs_value": score(rows, a="value_capped", b="value"),
            "capped_vs_level": score(levelled, a="value_capped", b="level")}


#: The size bands the pound-keying pair is graded in, kWh a year of the company's own metered
#: electricity, exactly as its pre-registration fixed them before the run (low <=1,800, high
#: >=3,600, above the 4x cap >=10,000): SEAT_PREREG_B8_CORRECTION_IN_POUNDS_2026-12-02.md.
#: A grading frame, not a domain figure; moving it after the run would void the grade.
SIZE_BANDS_KWH = (("low", 0.0, 1800.0), ("medium", 1800.0, 3600.0),
                  ("high", 3600.0, 10000.0), ("above_cap", 10000.0, float("inf")))


def learned_residual_by_size_band(rows: list[dict]) -> dict:
    """The learned belief's error per size band: the world's P(leave) at the learned offer minus
    the company's believed P(leave) there. The world's P is the expectation of the realised
    departure at that offer (a counterfactual offer has no realised coin), so the residual carries
    no roll noise of its own; the roll seeds supply that. Electricity legs the world rolls only.
    `brier` is the expected Brier score of the belief, p(1-p) + (p-b)^2, over the same rows."""
    bands: dict = {name: {"n": 0, "true": 0.0, "believed": 0.0} for name, _lo, _hi in SIZE_BANDS_KWH}
    brier, n_all = 0.0, 0
    for r in rows:
        b, p = r.get("believed_p_retain_learned"), (r.get("true_p_retain") or {}).get(
            "value_learned")
        if (r.get("commodity") != "electricity" or r.get("rides_on") or b is None or p is None
                or not r.get("annual_mwh")):
            continue
        kwh = float(r["annual_mwh"]) * 1000.0
        name = next(n for n, lo, hi in SIZE_BANDS_KWH if lo <= kwh < hi)
        band = bands[name]
        band["n"] += 1
        band["true"] += 1.0 - p
        band["believed"] += 1.0 - b
        brier += p * (1.0 - p) + (p - b) ** 2
        n_all += 1
    out = {}
    for name, band in bands.items():
        n = band["n"]
        out[name] = {"n": n,
                     "true_p_leave": round(band["true"] / n, 5) if n else None,
                     "believed_p_leave": round(band["believed"] / n, 5) if n else None,
                     "residual": round((band["true"] - band["believed"]) / n, 5) if n else None}
    hi, lo = out["high"]["residual"], out["low"]["residual"]
    out["high_minus_low"] = round(hi - lo, 5) if hi is not None and lo is not None else None
    out["expected_brier"] = round(brier / n_all, 6) if n_all else None
    return out


def book_seed_refusal(seed: int | None) -> str | None:
    """Why `--book-seed` may not run, or None after rebinding the book to it.

    A non-default book is `EP17_varied_population_draw`, the director's, so it takes the A/B's
    own check, asked from `tools.book_seed_authorisation` because that module assembles no book.
    `simulation.run_phase2b` draws the book at import; this module imports it only inside
    `probe()`, so the rebind here lands first. If something has already imported it, the book
    is fixed and the seed would be silently ignored, so that refuses too.
    """
    if seed is None:
        return None
    import sys

    from tools.book_seed_authorisation import book_seed_authorisation_refusal, default_book_seed
    refusal = book_seed_authorisation_refusal([seed])
    if refusal:
        return refusal
    if seed != default_book_seed() and "simulation.run_phase2b" in sys.modules:
        return ("book seed {}: simulation.run_phase2b is already imported in this process, so "
                "its book is drawn and a rebind now would be ignored".format(seed))
    import simulation.live_population as lp
    lp._DEFAULT_BASE_SEED = seed
    return None


def book_seed_drawn_refusal(seed: int | None) -> str | None:
    """Why the run did not draw the book it was asked for, or None. Read the RECORDED seed:
    after the rebind, `run_base_seed()` would fall back to the rebound default and agree."""
    if seed is None:
        return None
    import simulation.live_population as lp
    if lp._RUN_BASE_SEED != seed:
        return "book seed {}: the run recorded _RUN_BASE_SEED = {!r}".format(
            seed, lp._RUN_BASE_SEED)
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--end-year")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--world", default=None,
                    help="the SPINE_1 world a run past the record lives through, e.g. neso_central")
    ap.add_argument("--roll-seed", type=int, default=None,
                    help="re-draw every renewal's dice at this seed (same book, different path)")
    ap.add_argument("--book-seed", type=int, default=None,
                    help="draw the book at this base seed (EP17; refused without his record)")
    ap.add_argument("--price-response-in-percent", action="store_true",
                    help="key B8's learned correction per percent (the graded pair's left arm,"
                         " a control); pounds is the standing keying")
    ap.add_argument("--price-response-in-pounds", action="store_true",
                    help="the standing keying; accepted so the pair's scripts still run")
    ap.add_argument("--renewal-belief-against-cheapest-fix", action="store_true",
                    help="P1: the probed arms' churn belief reads the offer against the published"
                         " cheapest fix, not the default; the reference run is unchanged")
    ap.add_argument("--renewal-belief-slope-centred", action="store_true",
                    help="P2: the probed arms apply B8's learned slope centred at its window's"
                         " mean exposure, not through zero; the reference run is unchanged")
    ap.add_argument("--renewal-belief-regime-window", action="store_true",
                    help="P3: the probed arms' level and slope learn only from closed years in the"
                         " current published regime; the reference run is unchanged")
    ap.add_argument("--renewal-belief-own-payment-method", action="store_true",
                    help="Q4: B8's own move is booked and applied against the default the"
                         " household's own payment method is capped at; set on the reference run"
                         " too, where it changes only what is booked")
    ap.add_argument("--renewal-belief-slope-against-cheapest-fix", action="store_true",
                    help="B14: B8's own move is booked and applied against the market's published"
                         " cheapest fix (default x (1 - best-deal gap)); set on the reference run"
                         " too, where it changes only what is booked")
    args = ap.parse_args(argv)
    report_end = f"{args.end_year}-12-31" if args.end_year else None
    refusal = book_seed_refusal(args.book_seed)
    if refusal:
        print(f"REFUSED: {refusal}")
        return 2
    if args.price_response_in_percent and args.price_response_in_pounds:
        print("REFUSED: --price-response-in-percent and --price-response-in-pounds name opposite keyings.")
        return 2
    in_pounds = not args.price_response_in_percent
    keying = {"price_response_in_pounds": in_pounds,
              "renewal_belief_against_cheapest_fix": args.renewal_belief_against_cheapest_fix,
              "renewal_belief_slope_centred": args.renewal_belief_slope_centred,
              "renewal_belief_regime_window": args.renewal_belief_regime_window,
              "renewal_belief_own_payment_method": args.renewal_belief_own_payment_method,
              "renewal_belief_slope_against_cheapest_fix":
                  args.renewal_belief_slope_against_cheapest_fix}
    if args.world:
        # PAST THE RECORD, inside one named world, as the A/B does with --world: every rule and
        # every re-asked roll reads the same forward prices and analogue-year weather.
        from simulation.run_scenario import forward_world
        if not report_end:
            print("REFUSED: --world names a forward world; give --end-year past 2025.")
            return 2
        with forward_world(args.world, report_end):
            rows = probe(report_end, roll_seed=args.roll_seed, **keying)
    else:
        rows = probe(report_end, roll_seed=args.roll_seed, **keying)
    refusal = book_seed_drawn_refusal(args.book_seed)
    if refusal:
        print(f"REFUSED: {refusal}")
        return 2
    # The scores below stay over the legs the world rolls, as they were before a riding leg was a
    # row, so a run's score is comparable across that change. The riding legs are in `rows`.
    rows, all_rows = [r for r in rows if not r.get("rides_on")], rows
    level = value_median_margin(rows)
    levelled = with_level(rows, level) if level is not None else []
    result = {"rows": all_rows, "riding_legs": len(all_rows) - len(rows),
              "book_seed": args.book_seed,
              "price_response_keying": "pounds" if in_pounds else "percent",
              "renewal_belief_against_cheapest_fix": args.renewal_belief_against_cheapest_fix,
              "renewal_belief_slope_centred": args.renewal_belief_slope_centred,
              "renewal_belief_regime_window": args.renewal_belief_regime_window,
              "renewal_belief_own_payment_method": args.renewal_belief_own_payment_method,
              "renewal_belief_slope_against_cheapest_fix":
                  args.renewal_belief_slope_against_cheapest_fix,
              "learned_residual_by_size_band": learned_residual_by_size_band(rows),
              "value_median_margin_gbp_per_mwh": level,
              "score_value_vs_flat": {
                  "margin_only": score(rows, bad_debt=False),
                  "with_bad_debt": score(rows),
                  "with_bad_debt_and_continuation": score(rows, continuation=True)},
              "score_payment_history": {
                  "with_bad_debt": score(rows, a="value", b="value_blind"),
                  "with_bad_debt_and_continuation": score(rows, a="value", b="value_blind",
                                                          continuation=True)},
              "score_learned": {
                  "learned_vs_value": score(rows, a="value_learned", b="value"),
                  "learned_vs_flat": score(rows, a="value_learned", b="flat")},
              "score_capped": capped_scores(rows),
              "score_value_vs_level": {
                  "margin_only": score(levelled, b="level", bad_debt=False),
                  "with_bad_debt": score(levelled, b="level"),
                  "with_bad_debt_and_continuation": score(levelled, b="level", continuation=True)},
              }
    args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("value_median_margin_gbp_per_mwh",
                                              "score_value_vs_flat", "score_value_vs_level",
                                              "score_payment_history", "score_learned",
                                              "score_capped")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
