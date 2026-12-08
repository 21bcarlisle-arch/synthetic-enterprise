"""The supplier's own customer-value view of its book — serve, retain, value, post.

WHY THIS LIVES COMPANY-SIDE (KNIFE pass 3, `A_composition_lift`, step 15,
2026-08-11, disposition register §3j). Four builders sat inlined in
`simulation/run_phase4c_on_phase2b.py`'s `main()`, and not one of them is world
physics:

  1. `saas.cost_to_serve.build_cost_to_serve` — what it costs this supplier to
     serve each account, and the net margin that leaves.
  2. `saas.churn_model.build_churn_risk` — the supplier's ESTIMATE of the
     probability each account walks at its next renewal.
  3. `saas.home_move_win_rate.build_home_move_win_rates` — the supplier's
     estimate of how often it wins the property when the occupant moves, and the
     effective retention that implies.
  4. `saas.enterprise_value.build_enterprise_value` — the CLV roll-up of the
     book those three produce.

A fifth call, `build_cost_to_serve_ledger_events`, is the same cost-to-serve
schedule shaped into monthly account-6100 postings. It is here for the reason
§3i gave for the close itself: a supplier's chart of accounts is its own.

EVERY ONE OF THESE IS A BELIEF, NOT A FACT, and that is the whole argument for
the cut. The world knows who actually churned; this module never asks it. It
reads the supplier's own settled records and its own customer book and produces
the supplier's OPINION about value and retention — an opinion a real supplier is
free to be wrong about, and frequently is. Leaving the composition world-side
made the world the thing that decides how the supplier values its customers.

THE READ DIRECTION IS THE TEST OF THE CUT, the same one §3f and §3i applied.
This module imports nothing from `simulation/` or `sim/`: the settled records
and the customer list arrive as plain dicts through `build_customer_value_view`'s
signature. Had the composition moved with a `simulation.*` import intact it would
have traded class-(b) crossings for class-(a) ones — the strictly forbidden
direction, which is at zero and stays there.

BEHAVIOUR IS UNCHANGED BY CONSTRUCTION. Nothing is reimplemented: the same five
functions are called with the same arguments in the same relative order,
including `build_enterprise_value`'s defaulted `n_draws`/`random_seed`, which the
inlined code also left defaulted. `price_differential_pct` is a RUN parameter and
stays one — it arrives through the signature rather than being read from a world
module, so no constant crosses.

THE ONE THING THAT DID MOVE, STATED RATHER THAN BURIED. In the pre-cut file
`build_cost_to_serve_ledger_events` was called ~50 lines LATER than the other
four, just above the accounting close. It is a pure function of
`(settlement_records, customers)`, and between the two pre-cut call sites `main()`
only reads `bills`/`payment_behaviour` and prints — it neither rebinds nor
mutates `all_records`. That is not left as an assertion: the seam test carries an
AST control over `main()` that fails if any statement between the view call and
the close mutates or rebinds the record list, and its mutation (an injected
`all_records.append(...)`) reds it. Without that control the identity claim would
rest on a reading of the file, which is exactly the shape R15 calls a tautology.

POINT-IN-TIME NOTE, because this module takes a whole run's records and that is
the shape of the 2026-07-10 hedge-volatility foresight bug. There is deliberately
no `as_of` bound and its absence is not an oversight: the customer-value view is
an after-the-fact aggregation over records that have ALREADY settled, and it is
the same full-record input `build_cost_to_serve` and `build_churn_risk` have
always taken. `enterprise_value` is forward-LOOKING in what it projects but not
in what it reads — it consumes only the two aggregates above. If a future caller
ever routes a point-in-time DECISION (a price, a hedge, a renewal offer) through
this output, that caller needs the bound; this module does not.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from company.analytics.clv_three_horizon import (
    AccountObservables,
    BookCLV,
    BookExitRecord,
    BookRenewalRecord,
    Horizon,
    RenewalPoint,
    TenureYearHazard,
    discount_rate_at,
    estimate_book,
)
from company.regulatory.settlement_reconciliation import records_at_booked_cost
from saas.churn_model import (
    CONTRACT_LENGTH_DAYS,
    _renewal_periods,
    _shift_month,
    build_churn_risk,
)
from saas.clv_model import CLV_MARGIN_BASIS
from saas.cost_to_serve import build_cost_to_serve, build_cost_to_serve_ledger_events
from saas.customer_reaction import _billing_account_id
from saas.enterprise_value import build_enterprise_value, ceased_billing_accounts
from saas.home_move_win_rate import build_home_move_win_rates

__all__ = [
    "CustomerValueView",
    "build_customer_value_view",
    "build_three_horizon_clv_snapshots",
    "observed_book_exits",
    "observed_book_renewals",
    "observed_tenure_positions",
    "settled_year_margins",
    "settled_year_margins_outside_shock",
]

#: Contract term in years, by the roster's own `contract_type`. Anything unmapped
#: takes 365 days — NOT as a silent default but as the assumption
#: `saas.churn_model` already makes for every account in the book: its renewal
#: points are annual anniversaries of `acquisition_date` and nothing else. Using a
#: different term here would value a contract over a horizon the company's own
#: churn model does not believe it has.
_CONTRACT_TERM_YEARS = {"fixed_1yr": 1.0, "fixed_2yr": 2.0, "fixed_3yr": 3.0}
_DEFAULT_TERM_YEARS = CONTRACT_LENGTH_DAYS / 365.0

#: THE WHOLESALE SHOCK'S SETTLEMENT MONTHS, inclusive: a stated belief, not a measurement, used by
#: R1 (`settled_year_margins_outside_shock`). Design note
#: docs/design/EP1_A_CRISIS_ROBUST_RATE_DESIGN_NOTE_2026-12-02.md §3. Start: the supplier-failure
#: wave, public as it happened (docs/market_research/gb_supplier_failures_and_solr_transfers_2021_22.md,
#: Oxera for Ofgem Table 3.1). End: a supplier's judgement that the shock was over, the month before
#: the cap fell; a valuation dated inside the window has no record past its own date, so it never
#: reads the end. GAP: no source read says real suppliers set crisis margins aside when valuing a
#: customer. `tools/seed_family.py` graded it with this one definition.
EP1_SHOCK_MONTHS = ("2021-09", "2023-03")

#: (2026-12-02, EP1) Whether EP1 values an account by its margin per settled year OUTSIDE the shock
#: window (R1, falling back to every month where it has none outside) rather than over every month
#: (R0). ON since 2026-12-07, the director's yes
#: (docs/staging/advisor/done/DIRECTOR_RULING_R1_IS_THE_PUBLISHED_VALUATION_BASIS_AND_ROW_70_STAYS_LOADED_2026-12-07.md):
#: R1 beat R0 at the 2022 cut by +0.168 [+0.138, +0.197] on six held-out casts, and it reaches no
#: price or bill (docs/staging/records/SEAT_RESULT_EP1_R1_REACHES_NO_PRICE_OR_BILL_ON_ANY_ARM_2026-12-07.md).
#: If any decision comes to read `three_horizon_clv`, it is a pricing input and goes back to the
#: paired R1-on/R1-off run before it stays on. To reverse: set False. Both rates are published on
#: every snapshot either way, and `margin_rate_in_use` names the one valued.
EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION: bool = True


@dataclass(frozen=True)
class CustomerValueView:
    """What the supplier believes its book is worth, and what that costs to post.

    Field-for-field the same four objects `main()` used to build inline, plus the
    account-6100 schedule. Frozen because it is a VIEW: recomputing it is cheap
    and mutating one field while the others stay stale is the defect this shape
    removes.
    """

    cost_to_serve: dict
    churn_risk: dict
    home_move_win_rates: dict
    enterprise_value: dict
    cost_to_serve_ledger_events: list[dict]
    #: EP1 — the same book on three valuation bases, each carrying its time model
    #: and its population. It sits BESIDE `enterprise_value` rather than replacing
    #: it: `enterprise_value` is the figure the board and the live site are
    #: published from today, and swapping the number under a published surface is
    #: a VERIFY-stage act needing evidence on the rendered value (R11), not a
    #: side effect of building the estimator. What this field buys now is that
    #: EP1 is EXERCISED on the real book on every run — against the live
    #: population's blanks and ceased accounts, not only against a fixture —
    #: which is the difference between built and dark.
    three_horizon_clv: BookCLV
    #: Both of EP1's margins per settled year, by billing account: `all_months` (R0) and
    #: `outside_shock` (R1, absent where the account settled no month outside the window), with
    #: `in_use` naming the one `three_horizon_clv` was valued on.
    settled_year_margin_rates: dict
    #: EP5 step 3: each account's share of the electricity true-ups the close books, GBP, positive
    #: where the booked run costs more than the records. Empty without a settlement feed.
    settlement_true_up_by_customer: dict[str, float] = field(default_factory=dict)


def build_customer_value_view(
    settlement_records: list[dict],
    customers: list[dict],
    price_differential_pct: float,
    settlement_runs=None,
) -> CustomerValueView:
    """Build the supplier's customer-value view over its own settled records.

    `settlement_records` and `customers` are DATA the world hands over — what
    physically flowed, and who the supplier's customers are. Everything derived
    from them here is the supplier's own belief.

    `price_differential_pct` is the run's market-position parameter (how this
    supplier's price sits against the market it competes in), which both the
    home-move and enterprise-value models need. It is passed rather than read so
    that no world constant crosses the wall to set it.

    `settlement_runs` (`sim_interface.SettlementRunFeed`, EP5 step 3): with it, every builder here
    reads each month's electricity cost at the run the close books, spread pro rata to cost
    (`settlement_reconciliation.records_at_booked_cost`), so the view does not hold the final (RF)
    cost before Elexon publishes it. Without it, the records' own cost.
    """
    true_up_by_customer: dict[str, float] = {}
    if settlement_runs is not None:
        booked = records_at_booked_cost(settlement_records, settlement_runs)
        for record, at_booked in zip(settlement_records, booked):
            if at_booked is not record:
                cid = record["customer_id"]
                true_up_by_customer[cid] = true_up_by_customer.get(cid, 0.0) + (
                    at_booked["wholesale_cost_gbp"] - float(record.get("wholesale_cost_gbp") or 0.0))
        settlement_records = booked
    cost_to_serve = build_cost_to_serve(settlement_records, customers)
    churn_risk = build_churn_risk(settlement_records, customers)
    home_move_win_rates = build_home_move_win_rates(
        churn_risk, customers, price_differential_pct
    )
    # The supplied book, read off the supplier's OWN settled records. Note what
    # this does NOT do: the world's `churned_billing_accounts` sits in the same
    # run output and is not consulted, so the note at the top of this file
    # ("The world knows who actually churned; this module never asks it") still
    # holds. What changed is that the supplier now notices its own meters have
    # stopped settling, which it always could have.
    ceased = ceased_billing_accounts(settlement_records)
    enterprise_value = build_enterprise_value(
        churn_risk, cost_to_serve, customers, price_differential_pct,
        ceased_accounts=ceased,
    )
    cost_to_serve_ledger_events = build_cost_to_serve_ledger_events(
        settlement_records, customers
    )
    # THE RATE IN FORCE ON THE DAY THE BOOK IS VALUED, which is the newest settlement the
    # supplier has observed: its own records, never the run's clock.
    valued_on = (
        max(r["settlement_date"] for r in settlement_records) if settlement_records else None
    )
    all_months = settled_year_margins(cost_to_serve, settlement_records)
    outside_shock = settled_year_margins_outside_shock(settlement_records, customers)
    margins = (
        {a: outside_shock.get(a, m) for a, m in all_months.items()}
        if EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION else all_months
    )
    three_horizon_clv = estimate_book(
        _clv_observables(
            churn_risk, enterprise_value, customers, ceased,
            observed_tenure_positions(settlement_records, customers),
            margins,
        ),
        book_exits=observed_book_exits(settlement_records, ceased, customers),
        book_renewals=observed_book_renewals(settlement_records, customers, ceased),
        discount_rate=discount_rate_at(valued_on),
    )
    return CustomerValueView(
        cost_to_serve=cost_to_serve,
        churn_risk=churn_risk,
        home_move_win_rates=home_move_win_rates,
        enterprise_value=enterprise_value,
        cost_to_serve_ledger_events=cost_to_serve_ledger_events,
        three_horizon_clv=three_horizon_clv,
        settled_year_margin_rates={
            "all_months": all_months,
            "outside_shock": outside_shock,
            "in_use": (
                "outside_shock" if EP1_SHOCK_MONTHS_SET_ASIDE_IN_THE_VALUATION else "all_months"
            ),
            "window": list(EP1_SHOCK_MONTHS),
        },
        settlement_true_up_by_customer=true_up_by_customer,
    )


def _month_index(month: str) -> int:
    return int(month[:4]) * 12 + int(month[5:7]) - 1


def _tenure_year(month_since_acquisition: int) -> int:
    """Year 1 is months 0-12, year k >= 2 is months 12(k-1)+1 .. 12k.

    The anniversary month belongs to the year it CLOSES. A term starting on the 1st last
    settles the month before its anniversary and a mid-month term the anniversary month
    itself; `observed_book_renewals` counts both as a departure AT the anniversary, and
    a boundary between them would split the renewal spike across two years.
    """
    return max(1, (month_since_acquisition + 11) // 12)


def _settled_spans(settlement_records: list[dict]) -> dict[str, tuple[str, str]]:
    span: dict[str, tuple[str, str]] = {}
    for record in settlement_records:
        account_id = _billing_account_id(record["customer_id"])
        month = record["settlement_date"][:7]
        first, last = span.get(account_id, (month, month))
        span[account_id] = (min(first, month), max(last, month))
    return span


def _acquisition_months(customers: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in customers:
        acquired = str(c.get("acquisition_date") or "")[:7]
        if len(acquired) == 7 and acquired[:4].isdigit() and acquired[5:7].isdigit():
            out[c["customer_id"]] = _month_index(acquired)
    return out


def observed_tenure_positions(
    settlement_records: list[dict], customers: list[dict]
) -> dict[str, int]:
    """The tenure year each billing account enters next, from its OWN last settled month.

    Absent for an account with no acquisition date on the roster: its place in its
    tenure is unknown, and H2 says so rather than guessing year 1.
    """
    acquired = _acquisition_months(customers)
    return {
        account_id: _tenure_year(_month_index(last) + 1 - acquired[account_id])
        for account_id, (_, last) in _settled_spans(settlement_records).items()
        if account_id in acquired
    }


def _life_table(
    span: dict[str, tuple[str, str]], ceased: set[str], customers: list[dict]
) -> tuple[TenureYearHazard, ...]:
    """The book's exit hazard by tenure year, COMPLETE years only.

    Monthly product-limit, not exits over exposure. At tenure month i, `at_risk` is the
    accounts whose settled span covers i and an exit is a ceased account whose last settled
    month is i. Exits-over-exposure was printed on the real book first and rejected: an
    account the snapshot censors mid-year adds its quiet in-term months to a year's
    denominator without ever reaching that year's anniversary, which is the young-book
    defect of the constant hazard moved one year along.

    A year is complete when every one of its months has an account at risk. The last year a
    snapshot reaches is censored before its anniversary in almost every snapshot (2017's
    year 2 read 0.046 on months that never include a second anniversary), so it is left out
    and the valuation carries the last complete year on instead.
    """
    acquired = _acquisition_months(customers)
    at_risk: Counter[int] = Counter()
    exits_at: Counter[int] = Counter()
    for account_id, (first, last) in span.items():
        if account_id not in acquired:
            continue
        start = max(0, _month_index(first) - acquired[account_id])
        end = max(0, _month_index(last) - acquired[account_id])
        for month in range(start, end + 1):
            at_risk[month] += 1
        if account_id in ceased:
            exits_at[end] += 1

    table: list[TenureYearHazard] = []
    year = 1
    while True:
        # The months are whatever `_tenure_year` says, so the table and each account's
        # position cannot disagree about where a year ends.
        months = [m for m in range(12 * year + 1) if _tenure_year(m) == year]
        if not all(at_risk[m] for m in months):
            return tuple(table)
        survival = 1.0
        for m in months:
            survival *= 1.0 - exits_at[m] / at_risk[m]
        table.append(
            TenureYearHazard(
                tenure_year=year,
                at_risk=at_risk[months[0]],
                exits=sum(exits_at[m] for m in months),
                hazard=1.0 - survival,
            )
        )
        year += 1


def observed_book_exits(
    settlement_records: list[dict],
    ceased: set[str],
    customers: list[dict] | None = None,
) -> BookExitRecord:
    """The settled time this supplier's book has observed, and the accounts that left it.

    Per billing account, exposure runs from its first settled month to its last, inclusive
    -- a whole month for the month an account arrived or left, because settlement is read
    by month and anything finer would be a precision the records do not carry. An exit is
    an account in `ceased`, WHENEVER it ceased: H2 is a tenure, and a home move or a
    mid-term switch ends one exactly as a renewal departure does. Truncation is the
    caller's, as for `observed_book_renewals`.

    With `customers` the record also carries the life table by tenure year, which is what
    H2 then values on; without it, `tenure_years` is None and H2 keeps the constant hazard.
    """
    span = _settled_spans(settlement_records)

    months = 0
    for first, last in span.values():
        months += (
            (int(last[:4]) - int(first[:4])) * 12 + int(last[5:7]) - int(first[5:7]) + 1
        )
    return BookExitRecord(
        account_years=months / 12.0,
        exits=len(ceased & span.keys()),
        tenure_years=(
            None if customers is None else _life_table(span, ceased, customers)
        ),
    )


def observed_book_renewals(
    settlement_records: list[dict],
    customers: list[dict],
    ceased: set[str],
) -> BookRenewalRecord:
    """The renewals this supplier's book has decided, read off its OWN settled records.

    Per billing account, at each annual anniversary of `acquisition_date` (the same
    anniversaries `saas.churn_model` prices -- `_renewal_periods` is reused rather than
    restated, so the two cannot disagree about when a renewal is):

    - settled in a month AFTER the anniversary -> a decision, and a stay;
    - ceased, with its last settled month the anniversary month or the month before
      it -> a decision, and a departure. The month before counts because a term
      starting on the 1st ends on the last day of the previous month, so its final
      settlement precedes the anniversary month -- the boundary that once silenced six
      of nine seed accounts in `build_churn_risk`;
    - the anniversary is the last settled month and the account is still supplied ->
      undecided, counted nowhere;
    - a cessation away from any anniversary is a departure but not a RENEWAL decision,
      and is counted nowhere.

    Nothing from the world is read. The world's `customer_events` names the same
    outcomes and also carries its dice, which is why it does not cross.
    """
    acquisition = {c["customer_id"]: c.get("acquisition_date") for c in customers}
    last_month: dict[str, str] = {}
    for record in settlement_records:
        account_id = _billing_account_id(record["customer_id"])
        month = record["settlement_date"][:7]
        if month > last_month.get(account_id, ""):
            last_month[account_id] = month

    decisions = departures = 0
    for account_id, last in last_month.items():
        acquired = acquisition.get(account_id)
        if not acquired:
            continue
        has_left = account_id in ceased
        for anniversary in _renewal_periods(str(acquired)[:10], _shift_month(last, 1)):
            if anniversary < last:
                decisions += 1
            elif has_left:
                decisions += 1
                departures += 1
                break
    return BookRenewalRecord(decisions=decisions, departures=departures)


def settled_year_margins(
    cost_to_serve: dict, settlement_records: list[dict]
) -> dict[str, float]:
    """Each billing account's margin per SETTLED YEAR: what it has earned, over how long.

    The cumulative `CLV_MARGIN_BASIS` margin across its legs, divided by the distinct
    months its own records settle, over twelve. EP1 multiplies this by a count of forward
    YEARS, so the margin has to be per year. `build_clv`'s `avg_annual_net_margin_gbp` is
    the same total divided by the account's renewal POINTS: right for its own sBG lifetime,
    which counts renewal periods, and ~70% high under EP1 on a young book, where every
    graded account had one renewal point against 1.67 settled years
    (SEAT_FINDING_EP1_REMAINING_OVERVALUATION_IS_THE_MARGIN_DIVIDED_BY_RENEWAL_POINTS_AND_
    H2_COUNTS_SURVIVAL_TWICE_2026-10-01). Whether `build_clv` should keep its own unit is
    a separate question and is not answered here.
    """
    net: dict[str, float] = {}
    for customer_id, entry in cost_to_serve["by_customer"].items():
        account_id = _billing_account_id(customer_id)
        net[account_id] = net.get(account_id, 0.0) + entry[CLV_MARGIN_BASIS]
    months: dict[str, set[str]] = {}
    for record in settlement_records:
        months.setdefault(_billing_account_id(record["customer_id"]), set()).add(
            record["settlement_date"][:7]
        )
    return {
        account_id: total / (len(months[account_id]) / 12.0)
        for account_id, total in net.items()
        if months.get(account_id)
    }


def settled_year_margins_outside_shock(
    settlement_records: list[dict],
    customers: list[dict],
    window: tuple[str, str] = EP1_SHOCK_MONTHS,
) -> dict[str, float]:
    """R1: `settled_year_margins` over only the records whose settlement month is outside `window`.

    Cost to serve is rebuilt on the same records, so the margin and its months come from one
    population. An account with no month outside the window is absent; the caller falls back to
    R0 for it and says so. No `as_of` here for the module's own reason: the caller bounds the
    records, and a bounded window never contains a month after the end it would need to read.
    """
    lo, hi = window
    outside = [r for r in settlement_records if not lo <= r["settlement_date"][:7] <= hi]
    if not outside:
        return {}
    return settled_year_margins(build_cost_to_serve(outside, customers), outside)


def _clv_observables(
    churn_risk: dict,
    enterprise_value: dict,
    customers: list[dict],
    ceased: set[str],
    tenure_positions: dict[str, int] | None = None,
    margins_per_settled_year: dict[str, float] | None = None,
) -> list[AccountObservables]:
    """Assemble EP1's inputs from beliefs this view has ALREADY formed.

    Nothing new is read and nothing new crosses the wall: the renewal
    trajectories are the supplier's own churn estimate, the margins are its own
    cost-to-serve over its own settled months, and the roster is the
    customer list handed in through the signature. EP1 is a re-reading of what
    the company already believes, not a new observation of the world.

    THE BLANKS ARE CARRIED, NOT DROPPED, and that is the whole point of routing
    through this function rather than iterating `enterprise_value["by_customer"]`.
    That dict excludes ceased accounts and accounts with no renewal history — on
    the live book, 5 of 13 — so an estimator fed from it would see a population
    with no blanks in it and every population control over that population would
    be degenerate. Here an account absent from it arrives with
    `annual_margin_gbp=None`, which EP1 excludes under a NAMED reason instead of
    counting as the number zero.
    """
    by_account = enterprise_value["by_customer"]
    roster = {c["customer_id"]: c for c in customers}
    observables: list[AccountObservables] = []
    for account_id, renewals in churn_risk.items():
        # The roster is keyed per commodity ("C1g"), the book per billing account
        # ("C1"); an account with no roster row is a real possibility and takes
        # the empty dict, so every field below falls to a stated default rather
        # than raising inside a run.
        row = roster.get(account_id, {})
        margin = by_account.get(account_id, {}).get("avg_annual_net_margin_gbp")
        if margins_per_settled_year is not None and account_id not in ceased:
            # Every SUPPLIED account with a settled month is valued, renewal point or not.
            # The enterprise value drops accounts with no renewal point, a gate EP1 kept
            # from when H2 needed the account's own latest renewal. H2 now reads the
            # book's life table, whose tenure-year-1 row covers exactly these accounts, so
            # the gate blanked 41 of 190 supplied accounts at the 2020 snapshot as
            # `no_margin_observed` while their margin sat beside them (and they realise
            # less than the ones scored: 1bc7e11650). H1 still blanks them, under its own
            # reason, `no_renewal_observed`.
            margin = margins_per_settled_year.get(account_id)
        acquisition_date = str(row.get("acquisition_date", ""))
        observables.append(
            AccountObservables(
                account_id=account_id,
                segment=str(row.get("segment", "unsegmented")),
                # The roster carries no acquisition channel. Naming that absence
                # is the honest move: inventing a channel here would put a
                # fabricated observable into a valuation.
                channel=str(row.get("acquisition_type", "unobserved")),
                acquisition_year=(
                    int(acquisition_date[:4]) if acquisition_date[:4].isdigit() else 0
                ),
                contract_term_years=_CONTRACT_TERM_YEARS.get(
                    row.get("contract_type"), _DEFAULT_TERM_YEARS
                ),
                renewal_history=tuple(
                    RenewalPoint(
                        renewal_period=r["renewal_period"],
                        churn_probability=r["churn_probability"],
                    )
                    for r in renewals
                ),
                annual_margin_gbp=(
                    None if margin is None else float(margin)
                ),
                still_supplied=account_id not in ceased,
                next_tenure_year=(tenure_positions or {}).get(account_id),
            )
        )
    return observables


#: How a blank travels into the snapshot series. `HorizonValue.value_gbp is None`
#: means THE COMPANY CANNOT VALUE THIS ACCOUNT ON THIS HORIZON and the reason is in
#: the population; a series that dropped the reason would republish constraint 3's
#: defect ("a structural blank is not the number zero") one layer out. Emitted when
#: a horizon is blank and its population recorded no reason at all — which the
#: estimator does not do today, so this string appearing in an artefact is a
#: FINDING, not a state to design around. It is never `None`: a blank whose reason
#: field is also blank is indistinguishable from a value that was simply not written.
BLANK_WITHOUT_REASON = "blank_reason_not_recorded"


def _blank_reason(horizon_value) -> str | None:
    """The named reason a horizon is blank, or `None` when it is not blank.

    Joined with "|" on the (today impossible) chance an account-level population
    records more than one reason, rather than picking the first and discarding the
    rest — a silently-dropped reason is the thing this field exists to prevent.
    """
    if horizon_value.value_gbp is not None:
        return None
    reasons = sorted(horizon_value.population.reasons)
    return "|".join(reasons) if reasons else BLANK_WITHOUT_REASON


def build_three_horizon_clv_snapshots(
    settlement_records: list[dict],
    customers: list[dict],
    price_differential_pct: float,
    *,
    years: list[str] | None = None,
) -> dict:
    """EP1's own estimate, recorded at each year end from what was observable THEN.

    WHY THIS EXISTS, AND IT IS THE BINDING L3 BLOCKER RATHER THAN A NICETY. Under
    the COUPLED TRIAD rule the gap between the company's belief and realised truth
    IS this atom's score, and a gap needs a belief recorded BEFORE the outcome.
    `three_horizon_clv` is one END-OF-RUN table: every number in it was formed after
    everything that could refute it had already happened, so it can be reported and
    never GRADED. Pass 17 measured what filled the vacuum -- the ledger row keyed
    `EP1_clv_three_horizon` was grading `saas.clv_model.build_clv`, a different
    estimator entirely, and stayed bit-identical when EP1's whole published table was
    deleted from the artefact. This function is the belief series that makes the row
    able to be about EP1 at all.

    THE POINT-IN-TIME BOUND LIVES HERE, IN THE CALLER, EXACTLY AS THIS MODULE'S
    DOCSTRING SAID IT WOULD. That docstring states that `build_customer_value_view`
    deliberately takes no `as_of` -- it is an after-the-fact aggregation over records
    that have already settled -- and that "if a future caller ever routes a
    point-in-time DECISION through this output, that caller needs the bound". A
    backtest is precisely that caller: each year's view is built from the records
    truncated at `{year}-12-31` and nothing else, so year Y's belief cannot contain
    a fact from year Y+1. Note this is the shape of the 2026-07-10 hedge-volatility
    foresight bug, which is why the bound is applied to the INPUT rather than
    filtered out of the output afterwards.

    NOTHING IS RE-DERIVED. Each snapshot is a real `build_customer_value_view` call
    on the truncated window, so cost-to-serve, churn risk, cessation and EP1's
    observables are formed by the same code the end-of-run table uses. A snapshot
    builder that assembled EP1's inputs itself would be the seventh fork of one
    quantity this atom's own reconciliation register was built to stop. Measured
    cost of the whole ten-year series on a 258-account, 18,684-record book: 0.2s,
    against 0.08s for the single full build it sits beside.

    THE ROSTER IS PASSED WHOLE AND THAT IS NOT A LEAK. `_clv_observables` iterates
    the TRUNCATED `churn_risk`, so an account with no settlement at or before the
    cutoff never reaches the roster lookup; a customer acquired in 2024 is absent
    from the 2021 snapshot rather than valued at zero in it. The fields then read
    (`segment`, `acquisition_date`, `contract_type`, `acquisition_type`) are facts
    known when the customer was signed, never outcomes. This is asserted by a test
    that adds a future-acquired customer and requires the earlier snapshots to be
    byte-identical, not by this paragraph.

    `years` defaults to every calendar year the records themselves touch, derived
    from the settlement dates rather than from a constant or a clock -- a run that
    stops in June publishes no snapshot for a year it never reached.

    Returns::

        {"discount_rate": float,
         "aggregate_horizon": str,
         "years": {"2021": {"cutoff": "2021-12-31",
                            "observation_edge": "2021-06-07" | None,
                            "covers_full_year": bool,
                            "accounts": {"C1": {"tenure_expected": {"value_gbp": float | None,
                                                                    "reason": str | None},
                                                ...}}}}}

    `observation_edge` is the newest settlement the supplier had actually observed at
    the cutoff, and `covers_full_year` says whether the run reached the year's final
    day. Both are carried because a PARTIAL year is a real reading of a shorter
    period and not a low reading of a full one -- ranking the two against each other
    is what published a £3,255,946 "fall" that never happened, and a grader that
    took the last snapshot as a full year would repeat it one artefact away.
    """
    if years is None:
        years = sorted({r["settlement_date"][:4] for r in settlement_records})

    out: dict[str, dict] = {}
    basis: BookCLV | None = None
    for year in years:
        cutoff = year + "-12-31"
        records_to_year = [
            r for r in settlement_records if r["settlement_date"] <= cutoff
        ]
        # The edge of what the supplier had observed. Derived from the ALREADY
        # truncated window, so it can never be later than the cutoff and consults
        # nothing unobserved. It is the same quantity `ceased_billing_accounts`
        # takes as its own default, which is why cessation is left to that default
        # below rather than being passed an override -- passing one is what emptied
        # the 2025 snapshot in the sibling series.
        edge = (
            max(r["settlement_date"] for r in records_to_year)
            if records_to_year
            else None
        )
        view = build_customer_value_view(records_to_year, customers, price_differential_pct)
        book = view.three_horizon_clv
        rates = view.settled_year_margin_rates
        positions = observed_tenure_positions(records_to_year, customers)
        basis = book
        out[year] = {
            "cutoff": cutoff,
            "observation_edge": edge,
            "covers_full_year": edge is not None and edge >= cutoff,
            # The rate this year's belief was discounted at: the one in force at its edge.
            "discount_rate": book.discount_rate,
            "margin_rate_in_use": rates["in_use"],
            "shock_window": rates["window"],
            "at_reported_rates": book.as_published_dict()["at_reported_rates"],
            # The n behind H2's hazard at this cutoff, so a reader can see a year
            # valued on three account-years apart from one valued on ninety.
            "book_exits": (
                None
                if book.book_exits is None
                else book.book_exits.as_published_dict()
            ),
            # The per-anniversary diagnostic. NOT what H2 used -- `book_exits` is.
            "book_renewals": (
                None
                if book.book_renewals is None
                else book.book_renewals.as_published_dict()
            ),
            "accounts": {
                account.account_id: {
                    **{
                        horizon.value: {
                            "value_gbp": account.horizon(horizon).value_gbp,
                            "reason": _blank_reason(account.horizon(horizon)),
                        }
                        for horizon in Horizon
                    },
                    # Where in the book's life table H2 started reading this account.
                    "next_tenure_year": positions.get(account.account_id),
                    # R0 and R1 beside each other; `in_use` at the year says which was valued.
                    "margin_per_settled_year": {
                        "all_months": rates["all_months"].get(account.account_id),
                        "outside_shock": rates["outside_shock"].get(account.account_id),
                    },
                }
                for account in sorted(book.accounts, key=lambda a: a.account_id)
            },
        }

    # The basis travels with the series for the reason `BookCLV` requires it: a
    # valuation number without its horizon and its discount rate is R14's defect in
    # a different currency, and a grader that had to guess which horizon it was
    # comparing would be guessing about the thing it grades. Read off a REAL book
    # rather than restated from the module constants, so a change to either cannot
    # leave the label behind.
    #
    # With no years there is no book, so there is no basis -- and `null` here says
    # exactly that rather than naming a horizon nothing was computed on. This is the
    # empty branch, so it is where a fail-open would hide: a consumer must refuse an
    # unlabelled series, and `tools/couple_clv.py` does.
    # The top-level rate is the LAST year's. Since the rate was dated (EP1, 24 Nov) the years
    # can differ, and each year carries its own `discount_rate`.
    return {
        "discount_rate": basis.discount_rate if basis is not None else None,
        "aggregate_horizon": (
            basis.aggregate_horizon.value if basis is not None else None
        ),
        "years": out,
    }
