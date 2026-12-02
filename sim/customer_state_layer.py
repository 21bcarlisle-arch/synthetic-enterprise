"""The customer state layer, slice 1: a HOME MOVE as a first-class world transition.

Map atom B7 (`docs/design/B7_CUSTOMER_STATE_MOVES_AND_SHOCKS_FRAME.md`). The life-event stream
(`simulation/life_events.py`) emits job loss, illness, divorce, retirement and a new child; nothing in
the world emits a move. This module does — and only that. Income-shock depth and composition change
are the atom's later slices and are not started here.

WHAT A MOVE IS, SAID BEFORE IT IS DRAWN
---------------------------------------
For a supplier a move is a change in who is liable at a metering point while the meter stays put
(`docs/market_research/home_moves.md` §1). So the world needs two identities the old `customer_id`
conflated:

  - a PREMISE — the metering point. It never moves.
  - an OCCUPANCY — the liable household at that premise, for a window. It ends.

A move at premise P is therefore THREE transitions, not one:

  1. `OccupancyEnded` at P — the credit exit. It opens a final-bill exposure through
     `simulation/final_bill_outcome.open_final_bill_exposure`, the machinery that already resolves
     paid / late / partial / unpaid / gone away behind the wall.
  2. `OccupancyStarted` at P — a stranger moves in and is supplied on a DEEMED contract without
     agreeing anything (Ofgem, *Guidance on Deemed Contracts*, 2023, ¶2.10).
  3. `OccupancyStarted` at the mover's NEW premise — also deemed, until they choose terms.

The "credit exit plus two deemed entries" is not asserted; it falls out of the identity split.

A premise that never moves keeps `occupancy_id == customer_id`, so this layer is byte-identical to
today for every household whose occupancy outlives the run.

THE RATE, AND WHY IT IS A PREMISE-TURNOVER RATE
-----------------------------------------------
The hazard is `simulation.arrival_route.home_move_rate_per_household_year(tenure)`: EHS 2024-25
move-ins into a tenure over households in it. A move-in at a dwelling is the end of the previous
occupancy there, so per dwelling the move-in rate IS the occupancy turnover rate. It is imported,
not restated: one source, one number. It is a LOWER bound (that function's reconciliation carries
the 0.18m of the 1.8m headline that EHS does not break out by tenure).

GAPS CARRIED, NOT FILLED (each would be a number picked because a number was needed)
-------------------------------------------------------------------------------------
  - VOID LENGTH. `draw_home_move` still leaves the incoming occupancy's `start_date` `None`, with
    the reason on the object. Since B7 slice 6 the RUN applies a void per tenure (`void_end`),
    read from the register (`q1_void_months_social`, `q1_void_months_private_rent`; social from
    MHCLG CORE re-let times, private from Goodlord re-lets, back_billing_and_liability.md s.11).
    The owner-occupied row is a GAP, so an owner-occupier's home has no void and the move record
    says why. The void is the register's central value, fixed per tenure, not a drawn spread.
  - SEASONALITY. No official monthly series of moves (§2.2). The move date is drawn uniformly over
    the year — the no-information case, named as a simplification, not a finding.
  - ENDED AND NEW HOUSEHOLDS. 17% of EHS moves are new households (no vacated dwelling behind
    them), and the count of ended households is unpublished (§2.1). This slice always pairs the
    vacated leg with a mover leg, so it neither creates new households nor ends any.

RNG DISCIPLINE (C-S2)
---------------------
Every draw is on a NAMED substream under the `customer_state` namespace, keyed on the premise and
occupancy it concerns — never sequential, never the bare `f"{seed}:{name}"` key `life_events.py`
uses. Onset (`move_hazard`) and the date (`move_date`) are separate streams, so changing how the date
is drawn cannot change WHICH occupancies move. `SUBSTREAMS` is the registry; a draw from an
unregistered name raises rather than falling back to a shared generator.

THE RUN (slice 2)
----------------
`run_phase2b` asks `first_move_out` once per domestic household, at its first term, over the
household's own supply window, and `term_window_under_move` then cuts the term the move falls in at
the move date and drops every later term. The move goes on the churn journey as
`HOME_MOVE_CHURNED`, which is the only state `is_catchable()` excludes and which nothing set until
now. It is NOT a registration loss: the supplier keeps the premise on deemed terms. That incoming
leg is not yet supplied in the run, so with the layer on the premise simply stops — which is why
`moves_active()` reads a curriculum file that defaults OFF (whether this world has moves is the
director's), and why it should stay off until the incoming deemed leg exists.

THE CHANGE-OF-TENANCY GAP (W2_36 slice 3)
-----------------------------------------
Unbilled-energy kind K4's "unknown occupier" part
(`docs/market_research/unbilled_energy_and_revenue_assurance.md` §2 K4). From the move date the
meter goes on recording, and the supplier stays registered and settles what it records, but nobody
named is liable until the incoming occupier is identified. `unnamed_kwh_after_move` is that energy.
It is the energy itself. Whether "the occupier" is later billed for it and pays is the debt side's
question, not this one's.

Two quantities are unpublished, and neither is typed here:
  - HOW LONG the premise stays unnamed. Only the expected product, P(not named by move day) times
    mean months to name, is bounded by evidence. It is the register's `q1_unnamed_months_per_cot`
    (derived from Energy UK's CoT-debt figure), so the window is that EXPECTATION and is not drawn
    per move. The total is right in expectation, and the per-move spread is not modelled.
  - WHAT THE PREMISE USES while unnamed. The void-or-occupied split and void consumption are a gap
    (`home_moves.md` §2.4). The rate is the meter point's own annual quantity (gas AQ, electricity
    EAC). In the industry those attach to the meter point and survive a change of tenancy, and the
    toggle was derived as months of an average-year bill. The leaving household's final term is
    the wrong basis: it reads one season, and at 2016 inputs a January-April gas term put 5,036 kWh
    on an April-July window.
Since B7 slice 3 the incoming deemed leg is supplied from the move date, so this energy is settled
and billed. Since slice 4 the part of it inside the window (`unnamed_until`) is booked as occupier
debt on the incoming leg rather than as paid.

THE VOID (B7 slice 6, director 2026-10-08: "Rare-event order: approved. Voids first")
-----------------------------------------------------------------------------------
Between the outgoing tenant's contract ending and the incoming occupier arriving, an electricity
supply is deemed to the OWNER ("the occupier (or the owner if the premises are unoccupied)",
Electricity Act 1989 Sch 6 para 3(1)); SLC 21BA covers deemed contracts. For gas, whether the owner
is "the consumer" (Gas Act 1986 Sch 2B para 8(1)) is a GAP, and gas voids are treated as
electricity's: a named simplification. The meter point's account opens on the move date, as the
supplier stays registered. Its rows before `void_end` are the owner's (`as_void_row`): standing
charge, 0 kWh, booked as `void_owner_charge_gbp`. The incoming occupier's supply, and its unnamed
window, start at `void_end`. The void starts on the move date, so the SLC 24.1 tail of a tenant who
gave no notice is not modelled. No cash arrives for the void charge: the supplier has no landlord
record to bill (back_billing_and_liability.md s.9.5). It is not collected as a named payer's bill.

A SOLE OCCUPANT'S DEATH (B7 slice (e)1, `household_composition_change_b7.md` §5-§6)
--------------------------------------------------------------------------------
The other credit exit. It is not a move: the counterparty is not gone away but named (the estate),
so the move-out's gone-away leg does not apply, and the exit is ONE credit exit plus ONE deemed
entry (whoever lives there next), not two. `draw_sole_occupant_death` draws it, on its own
`sole_occupant_death` and `death_date` substreams, only for a home the world holds as one person
with a pensioner present. The hazard is ONS mortality at 65-74 and 75+, weighted by the age mix of
people who live alone (`SOLE_OCCUPANT_DEATH_HAZARD_BY_YEAR`). Two things stay GAPs and are carried,
not filled: the share of estates that leave the final bill unpaid (`insolvent_share` is None with
its reason, and the move-out's 0.12 is not borrowed), and when the next occupant arrives (the
incoming start is None, as a move's is). NOT YET IN THE RUN: nothing calls this, so it is
FAIL-SILENT until the wiring slice, which needs the estate's final bill and the empty home billed
to a named payer, not booked as occupier debt (§5, choices 1(b)-(c)).

WALL. Everything here is ground truth. The move date, the occupancy ids and the void are exactly
what a supplier cannot see; the seam that will let the company see the shadows (a final read, a
cancelled DD, settled volume at a premise with nobody contracted) is a later slice.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from sim.risk_engine import compute_net_margin
from sim.settlement_clock import periods_on
from simulation.arrival_route import (
    ARRIVAL_DEFAULT_TARIFF_TYPE,
    home_move_rate_per_household_year,
)
from simulation.final_bill_outcome import FinalBillExposure, open_final_bill_exposure
from simulation.household import GAS_LEG_ID_SUFFIX
from simulation.household_segments import TenureType, tenure_for_customer
from simulation.meter_reads import assumption_toggle, assumption_toggle_or_gap
from simulation.policy_costs import (
    get_electricity_standing_charge_per_day,
    get_gas_standing_charge_per_day,
)

NAMESPACE = "customer_state"

#: Every substream this layer may draw from. Adding a name must leave every other stream's draws
#: byte-identical — the key includes the name, so it does.
SUBSTREAMS: tuple[str, ...] = ("move_hazard", "move_date", "move_destination", "incoming_occupant",
                               "sole_occupant_death", "death_date")

#: The legal relationship both entries start on. Not a product label: the PRODUCT a deemed arrival
#: is priced on is `ARRIVAL_DEFAULT_TARIFF_TYPE` (see `simulation/arrival_route.py` on why that
#: is the default tariff and not this world's spot-plus `deemed` product).
DEEMED_TERMS = "deemed_contract"

VOID_GAP_UNKNOWN_REASON = (
    "no published domestic void-period length (docs/market_research/home_moves.md §2.4); the "
    "incoming occupancy starts no earlier than the move-out date and its start is not drawn"
)


def _substream(base_seed: int, stream: str, *key: str) -> random.Random:
    if stream not in SUBSTREAMS:
        raise KeyError(f"{stream!r} is not a registered {NAMESPACE} substream: {SUBSTREAMS}")
    material = ":".join((NAMESPACE, stream, str(base_seed), *key))
    digest = hashlib.sha256(material.encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _derived_id(prefix: str, base_seed: int, stream: str, *key: str) -> str:
    return f"{prefix}-{_substream(base_seed, stream, *key).getrandbits(48):012x}"


@dataclass(frozen=True)
class Occupancy:
    """A liable household at a premise. The default occupancy of a drawn customer is the customer."""

    premise_id: str
    occupancy_id: str
    tenure: TenureType

    @classmethod
    def of_customer(cls, customer_id: str, tenure: TenureType,
                    premise_id: Optional[str] = None) -> "Occupancy":
        return cls(premise_id=premise_id or customer_id, occupancy_id=customer_id, tenure=tenure)


@dataclass(frozen=True)
class OccupancyEnded:
    """The credit exit: liability for `occupancy_id` at `premise_id` ends on `end_date`."""

    premise_id: str
    occupancy_id: str
    end_date: dt.date

    def final_bill_exposure(self, account_id: str, fuel: str,
                            net_balance_gbp: float) -> FinalBillExposure:
        return open_final_bill_exposure(
            account_id=account_id, supply_point_id=self.premise_id, fuel=fuel,
            closure_date=self.end_date, net_balance_gbp=net_balance_gbp,
            customer_id=self.occupancy_id,
        )


@dataclass(frozen=True)
class OccupancyStarted:
    """A deemed entry. `start_date` is None when it is a GAP; `starts_no_earlier_than` always holds."""

    premise_id: str
    occupancy_id: str
    starts_no_earlier_than: dt.date
    start_date: Optional[dt.date]
    start_date_unknown_reason: Optional[str]
    terms: str = DEEMED_TERMS
    tariff_type: str = ARRIVAL_DEFAULT_TARIFF_TYPE


@dataclass(frozen=True)
class HomeMove:
    move_date: dt.date
    vacated: OccupancyEnded
    incoming: OccupancyStarted
    mover_arrives: OccupancyStarted
    data_regime: str = "synthetic"

    @property
    def transitions(self) -> tuple:
        return (self.vacated, self.incoming, self.mover_arrives)


def move_hazard_per_year(tenure: TenureType) -> float:
    if not isinstance(tenure, TenureType):
        raise TypeError(f"tenure must be a TenureType, got {tenure!r}")
    rate = home_move_rate_per_household_year(tenure)
    if not (isinstance(rate, float) and math.isfinite(rate) and 0.0 < rate < 1.0):
        raise ValueError(f"move hazard for {tenure.value} is not a probability: {rate!r}")
    return rate


def draw_home_move(occupancy: Occupancy, year: int, base_seed: int) -> Optional[HomeMove]:
    """Whether `occupancy` moves out during `year`, and the three transitions if it does."""
    hazard = move_hazard_per_year(occupancy.tenure)
    key = (occupancy.premise_id, occupancy.occupancy_id, str(year))
    if _substream(base_seed, "move_hazard", *key).random() >= hazard:
        return None

    first = dt.date(year, 1, 1)
    days_in_year = (dt.date(year + 1, 1, 1) - first).days
    move_date = first + dt.timedelta(days=_substream(base_seed, "move_date", *key).randrange(days_in_year))

    new_premise = _derived_id("PREM", base_seed, "move_destination", *key)
    incoming_id = _derived_id("OCC", base_seed, "incoming_occupant", *key)
    return HomeMove(
        move_date=move_date,
        vacated=OccupancyEnded(occupancy.premise_id, occupancy.occupancy_id, move_date),
        incoming=OccupancyStarted(
            premise_id=occupancy.premise_id, occupancy_id=incoming_id,
            starts_no_earlier_than=move_date, start_date=None,
            start_date_unknown_reason=VOID_GAP_UNKNOWN_REASON,
        ),
        mover_arrives=OccupancyStarted(
            premise_id=new_premise, occupancy_id=occupancy.occupancy_id,
            starts_no_earlier_than=move_date, start_date=move_date,
            start_date_unknown_reason=None,
        ),
    )


ACTIVATION_PATH = (Path(__file__).resolve().parents[1]
                   / "docs" / "design" / "curriculum" / "home_moves_activation.json")


def moves_active(path: Path = ACTIVATION_PATH) -> bool:
    """Whether the run draws home moves. A missing file or a non-bool value raises: on or off is
    the director's, and neither may be inferred from a file that does not say."""
    value = json.loads(Path(path).read_text())["activated"]["value"]
    if not isinstance(value, bool):
        raise ValueError(f"{path}: activated.value must be true or false, got {value!r}")
    return value


def first_move_out(occupancy: Occupancy, supply_start: dt.date, supply_end: dt.date,
                   base_seed: int) -> Optional[HomeMove]:
    """The first move strictly inside (supply_start, supply_end), or None.

    Each year's draw is the slice-1 draw unchanged, so a household's moves do not depend on the
    window it is asked over. A move drawn on or before `supply_start` happened before this
    supplier held the account and is not a departure from the book.
    """
    if supply_end <= supply_start:
        raise ValueError(f"empty supply window {supply_start} .. {supply_end}")
    for year in range(supply_start.year, supply_end.year + 1):
        move = draw_home_move(occupancy, year, base_seed)
        if move is not None and supply_start < move.move_date < supply_end:
            return move
    return None


def term_window_under_move(term_start: dt.date, term_end: dt.date,
                           move_out: Optional[dt.date]) -> tuple[Optional[dt.date], bool]:
    """(the term's end once the move is applied, whether the move falls inside this term).

    `term_end` and `move_out` are both EXCLUSIVE: the move date is the first day the mover is not
    liable, the same day the incoming occupancy may start. A term starting on or after the move
    is not supplied to this occupancy at all, which returns (None, False).

    A MOVE ON `term_end` BELONGS TO THIS TERM: the term runs whole and the move falls at its close,
    so this returns (term_end, True). With `>=` here the move was in no term at all -- this one
    passed it by and the next, starting on the move date, returned None -- so the vacated meter was
    never admitted. Quarterly SVT terms put that on every move dated a cap-quarter start: seed 61102
    gave `SYN-2016-572` a 2017-07-01 move, its gas leg (mid-term) passed an incoming occupant on and
    its electricity leg (quarter boundary) did not, and the C30 contact then priced a household
    whose only registered point was a gas leg.
    """
    if move_out is None or move_out > term_end:
        return term_end, False
    if move_out <= term_start:
        return None, False
    return move_out, True


def account_move_out(customer: Optional[dict], supply_start: dt.date, supply_end: dt.date,
                     base_seed: int) -> Optional[HomeMove]:
    """The run's question for one account record. Domestic only: a business site does not move
    home, and an account with no record has no tenure to draw a hazard from."""
    if customer is None or customer.get("segment", "resi") != "resi":
        return None
    cid = customer["customer_id"]
    return first_move_out(Occupancy.of_customer(cid, tenure_for_customer(cid)),
                          supply_start, supply_end, base_seed)



#: Annual probability that a sole occupant aged 65 or over dies, by registration year.
#: DERIVED, not typed: ONS *Deaths registered in England and Wales: 2025* (annual reference tables,
#: Table 10 age-specific rates and Table 3 deaths by single year of age). Each band's population is
#: its deaths over its rate, giving q(65-74) and q(75+); the two are weighted by the people living
#: alone at 65-74 and 75+ in that year (ONS *Families and households in the UK: 2025*, Table 6).
#: The derivation and its checks are in `docs/market_research/household_composition_change_b7.md`
#: §6. A FLOOR, two ways: inside each band, people living alone are older than the band, and the
#: rates are for everyone, not for those living alone (deaths by living arrangement are a GAP).
#: 2020 is the record's COVID year, and it is kept.
SOLE_OCCUPANT_DEATH_HAZARD_BY_YEAR: dict[int, float] = {
    2016: 0.0492, 2017: 0.0507, 2018: 0.0496, 2019: 0.0487, 2020: 0.0544,
    2021: 0.0508, 2022: 0.0485, 2023: 0.0479, 2024: 0.0452, 2025: 0.0454,
}

ESTATE_PAYER = "estate"

ESTATE_INSOLVENT_SHARE_UNKNOWN_REASON = (
    "no published share of estates that leave an energy final bill unpaid "
    "(household_composition_change_b7.md §5; debt_and_collections.md P6); the move-out's "
    "gone-away rate does not apply, because the debtor is named and has not gone away"
)

REOCCUPATION_UNKNOWN_REASON = (
    "how long a home stands empty after its sole occupant dies is not established for a rented "
    "home, and the owner-occupier probate-sale figure is secondary (household_composition_change_b7.md §5)"
)


@dataclass(frozen=True)
class SoleOccupantDeath:
    """A credit exit with a named payer, then one deemed entry when someone next lives there."""

    death_date: dt.date
    ended: OccupancyEnded
    incoming: OccupancyStarted
    payer: str = ESTATE_PAYER
    insolvent_share: Optional[float] = None
    insolvent_share_unknown_reason: str = ESTATE_INSOLVENT_SHARE_UNKNOWN_REASON
    data_regime: str = "synthetic"

    @property
    def transitions(self) -> tuple:
        return (self.ended, self.incoming)


def sole_occupant_death_hazard(year: int) -> float:
    """The year's hazard. A year outside the record raises: extrapolating mortality is a choice."""
    if year not in SOLE_OCCUPANT_DEATH_HAZARD_BY_YEAR:
        raise ValueError(
            f"no sole-occupant death hazard for {year}: the ONS series read covers "
            f"{min(SOLE_OCCUPANT_DEATH_HAZARD_BY_YEAR)}-{max(SOLE_OCCUPANT_DEATH_HAZARD_BY_YEAR)}"
        )
    return SOLE_OCCUPANT_DEATH_HAZARD_BY_YEAR[year]


def is_sole_pensioner_home(people_count: int, pensioner_present: bool) -> bool:
    """One person, and a pensioner present: the only home whose death ends the occupancy.

    A death in a larger home is a change of account holder, not a credit exit, and is out of scope.
    """
    if isinstance(people_count, bool) or not isinstance(people_count, int) or people_count < 1:
        raise ValueError(f"people_count must be a positive int, got {people_count!r}")
    if not isinstance(pensioner_present, bool):
        raise TypeError(f"pensioner_present must be a bool, got {pensioner_present!r}")
    return people_count == 1 and pensioner_present


def draw_sole_occupant_death(occupancy: Occupancy, year: int, base_seed: int, *,
                             people_count: int, pensioner_present: bool
                             ) -> Optional[SoleOccupantDeath]:
    """Whether the sole occupant of `occupancy` dies during `year`, and the two transitions if so."""
    if not is_sole_pensioner_home(people_count, pensioner_present):
        return None
    hazard = sole_occupant_death_hazard(year)
    key = (occupancy.premise_id, occupancy.occupancy_id, str(year))
    if _substream(base_seed, "sole_occupant_death", *key).random() >= hazard:
        return None
    first = dt.date(year, 1, 1)
    days_in_year = (dt.date(year + 1, 1, 1) - first).days
    death_date = first + dt.timedelta(
        days=_substream(base_seed, "death_date", *key).randrange(days_in_year))
    # The next occupant's id comes off the same stream a move's incoming occupant does, so a
    # premise's successor is one identity whichever exit vacated it.
    return SoleOccupantDeath(
        death_date=death_date,
        ended=OccupancyEnded(occupancy.premise_id, occupancy.occupancy_id, death_date),
        incoming=OccupancyStarted(
            premise_id=occupancy.premise_id,
            occupancy_id=_derived_id("OCC", base_seed, "incoming_occupant", *key),
            starts_no_earlier_than=death_date, start_date=None,
            start_date_unknown_reason=REOCCUPATION_UNKNOWN_REASON,
        ),
    )


def first_sole_occupant_death(occupancy: Occupancy, supply_start: dt.date, supply_end: dt.date,
                              base_seed: int, *, people_count: int, pensioner_present: bool
                              ) -> Optional[SoleOccupantDeath]:
    """The death strictly inside (supply_start, supply_end), or None. Same window rule as a move."""
    if supply_end <= supply_start:
        raise ValueError(f"empty supply window {supply_start} .. {supply_end}")
    # `supply_end` is exclusive, so a window ending on 1 January asks nothing of that year, and
    # must not: the year may lie past the record, where the hazard refuses.
    last_year = (supply_end - dt.timedelta(days=1)).year
    for year in range(supply_start.year, last_year + 1):
        death = draw_sole_occupant_death(occupancy, year, base_seed, people_count=people_count,
                                         pensioner_present=pensioner_present)
        if death is not None and supply_start < death.death_date < supply_end:
            return death
    return None


def unnamed_months_per_move(setting: str = "default") -> float:
    """Expected months a vacated premise is supplied with nobody named liable: the register's
    `q1_unnamed_months_per_cot`, read at `setting` (`default`, `low` or `high`)."""
    months = assumption_toggle("q1_unnamed_months_per_cot", setting)
    if not (math.isfinite(months) and months >= 0.0):
        raise ValueError(f"q1_unnamed_months_per_cot[{setting}] is not a duration: {months!r}")
    return months


def unnamed_kwh_after_move(annual_kwh: Optional[float],
                           setting: str = "default") -> Optional[float]:
    """Expected kWh used at the vacated premise from the move date until someone is named.

    `annual_kwh` is the meter point's annual quantity. With no annual quantity there is no rate,
    so the answer is None rather than zero: a zero would read as "no gap".
    """
    if annual_kwh is None or not math.isfinite(annual_kwh) or annual_kwh <= 0.0:
        return None
    return annual_kwh / 12.0 * unnamed_months_per_move(setting)


def unnamed_until(move_date: dt.date, setting: str = "default") -> dt.date:
    """B7 slice 4: the first day the vacated premise's energy is the named occupant's to pay.

    Energy settled from the move date up to the day before this is billed to "the occupier" and
    is not collected. The window is the register's expectation, the same one
    `unnamed_kwh_after_move` prices, and it is not drawn per move. The toggle was derived as CoT
    debt accrued per move, so it measures energy that went unpaid, not energy that was merely
    billed late. Any later recovery of that debt is not established, and nothing here books one.
    """
    return move_date + dt.timedelta(days=round(unnamed_months_per_move(setting) * 365.25 / 12.0))


#: The register row holding the void length for a home of each tenure (director, 2026-10-08:
#: "Rare-event order: approved. Voids first"). Read through the register, never typed here.
VOID_TOGGLE_BY_TENURE: dict[TenureType, str] = {
    TenureType.SOCIAL_RENTER: "q1_void_months_social",
    TenureType.PRIVATE_RENTER: "q1_void_months_private_rent",
    TenureType.OWNER_OCCUPIER: "q1_void_months_owner",
}

#: Why a void row carries no energy. The owner's deemed customer is billed standing charges only.
VOID_CONSUMPTION_GAP_REASON = (
    "energy used in an empty home is not published (back_billing_and_liability.md s.9.1, s.11); "
    "the void is billed at 0 kWh, so the owner's charge is standing charges only and is a floor"
)


def void_months(tenure: TenureType,
                setting: str = "default") -> tuple[Optional[float], Optional[str]]:
    """(months the vacated home stands empty, None), or (None, the GAP reason).

    NAMED SIMPLIFICATION: every void in a tenure is that tenure's register value. It is a fixed
    length, not a draw: the register gives a central value and a range, not a distribution, and a
    spread typed here would be a shape nothing establishes.
    """
    if not isinstance(tenure, TenureType):
        raise TypeError(f"tenure must be a TenureType, got {tenure!r}")
    months, gap = assumption_toggle_or_gap(VOID_TOGGLE_BY_TENURE[tenure], setting)
    if months is not None and not (math.isfinite(months) and months >= 0.0):
        raise ValueError(f"{VOID_TOGGLE_BY_TENURE[tenure]}[{setting}] is not a duration: {months!r}")
    return months, gap


def void_end(move_date: dt.date, tenure: TenureType,
             setting: str = "default") -> tuple[dt.date, Optional[str]]:
    """(the day the incoming occupier takes supply, the GAP reason if no void could be applied).

    The void runs from the move date: the outgoing tenant is taken to have given notice, so their
    SLC 24.1 tail is empty. With the tenure's void a GAP, the incoming occupier starts on the move
    date as before slice 6, and the reason says why that is not a finding that voids are zero.
    """
    months, gap = void_months(tenure, setting)
    if months is None:
        return move_date, gap
    return move_date + dt.timedelta(days=round(months * 365.25 / 12.0)), None


#: Every field of a settled row (either fuel) that scales with energy. A void row zeroes them.
_VOLUME_FIELDS = (
    "consumption_kwh", "daily_kwh", "hedged_volume_kwh", "unhedged_volume_kwh", "hedged_mwh",
    "unhedged_mwh", "wholesale_cost_gbp", "ro_levy_gbp", "cfd_levy_gbp", "ccl_gbp", "cm_levy_gbp",
    "fit_levy_gbp", "mutualization_levy_gbp", "policy_cost_gbp", "network_cost_gbp",
    "gas_ccl_gbp", "ggl_gbp", "gas_policy_cost_gbp", "gas_network_cost_gbp",
)


def as_void_row(rec: dict, commodity: str, segment: str = "resi") -> None:
    """Turn one settled row at a vacated meter point into the owner's void row, in place.

    The meter stays registered to this supplier through the void (GB keeps supply on), so the
    period is settled. Its energy is 0 kWh (`VOID_CONSUMPTION_GAP_REASON`); what is left is the
    standing charge, which is the owner's (Electricity Act 1989 Sch 6 para 3(1)). The row keeps
    its capital cost, which is the term's and not the energy's.
    """
    for field in _VOLUME_FIELDS:
        if field in rec:
            rec[field] = 0.0
    # A two-rate meter's band fields are volume too. Left at the occupied day's values, a void day
    # settled 0 kWh with its Day and Night still full, the bands stopped reconciling with the bill,
    # and two occupier accounts' first bills printed one Anytime register (cd4fc5b8d8 book).
    for field in [f for f in rec if f.startswith("tou_") and f.endswith(("_kwh", "_unit_charge_gbp"))]:
        rec[field] = 0.0
    day = rec["settlement_date"][:10]
    if commodity == "gas":
        charge = get_gas_standing_charge_per_day(day, segment)
        rec["gas_standing_charge_gbp"] = round(charge, 8)
    else:
        # One half-hour's share, as `hedged_settlement.run_hedged_term` prorates it.
        charge = get_electricity_standing_charge_per_day(day, segment) / periods_on(day)
        rec["standing_charge_gbp"] = charge
    rec["revenue_gbp"] = charge
    rec["margin_gbp"] = charge
    rec["net_margin_gbp"] = compute_net_margin(charge, rec.get("capital_cost_gbp", 0.0))
    rec["void_owner_charge_gbp"] = charge


def incoming_leg_id(incoming_occupancy_id: str, vacated_supply_point_id: str) -> str:
    """The incoming occupant's account id for one fuel leg at the vacated premise. The gas leg
    keeps the gas suffix, so `household_of` groups the incoming household's two legs as one."""
    if vacated_supply_point_id.endswith(GAS_LEG_ID_SUFFIX):
        return incoming_occupancy_id + GAS_LEG_ID_SUFFIX
    return incoming_occupancy_id


def incoming_occupant_record(vacated_leg: dict, move: HomeMove) -> dict:
    """B7 slice 3: the account the vacated leg is supplied under from the move date.

    The meter point, its annual quantity and the dwelling are the premise's and are copied. The
    account, the occupancy and the terms are new: a deemed contract on the default tariff.

    SUPPLY starts on the move date, while the OCCUPANCY start stays unknown. The supplier stays
    registered and the meter keeps recording through any void. In a void the owner is the
    deemed customer, so there is no day on which the premise is unsupplied. Who is liable, and
    when they are named, is the change-of-tenancy gap (`unnamed_kwh_after_move`). It is not a
    gap in supply.

    The record goes on the supplier's book, so it carries only what registration tells a
    supplier: the meter point, the date and the terms. The mover's identity, the void and the
    unknown occupancy start are not on it.
    """
    record = dict(vacated_leg)
    record.pop("successor_of", None)
    record.update(
        customer_id=incoming_leg_id(move.incoming.occupancy_id, vacated_leg["customer_id"]),
        occupancy_id=move.incoming.occupancy_id,
        incoming_occupant_of=vacated_leg["customer_id"],
        acquisition_date=move.move_date.isoformat(),
        acquisition_type="change_of_tenancy",
        terms=move.incoming.terms,
        tariff_type=move.incoming.tariff_type,
        data_regime=move.data_regime,
    )
    return record
