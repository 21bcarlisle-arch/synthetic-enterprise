"""The company's reading of electricity losses: what one metered MWh costs it in settled energy.

Settlement grosses a supplier's metered electricity up by the DNO's Line Loss Factor and the
(zonal, since BSC P350) Transmission Loss Multiplier, so it pays for about 9-13% more energy than
its domestic meters record. A supplier knows this before it prices: LLFs and TLFs are published
ahead of the charging year, and Ofgem's cap model publishes their demand-weighted summary per cap
period (`docs/market_research/regional_supply_cost_under_one_national_price_2026-10-25.md` §3b, §3c).

WHERE THE NUMBER COMES FROM. The regulation commons artefact
`docs/domain_artefact_library/regulatory/ofgem_cap_loss_multipliers.json`: Ofgem's published record,
readable by every lane for the reason `company/crm/market_conditions.py` gives. The world reads the
same record for its settlement. What this module must never read is the WORLD's reading of it:
`simulation.policy_costs`, `simulation.hedged_settlement.SETTLEMENT_LOSSES_APPLIED`, or a world
book's `loss_cost_gbp`. The control is
`tests/company/pricing/test_the_company_prices_losses_from_the_published_record.py`.

THE COMPANY'S READING, stated so it can be disagreed with:
  * the cap period IN FORCE on the date asked, applied flat over the term. The company does not
    read a later period's column for the later months of a term it prices today. The world settles
    each half hour on its own period's column, so the two differ wherever a term crosses a cap
    period.
  * the GB median single-rate multiplier. The company does not map an address to a GSP group (GAP,
    knowledge page §5), and its pricing functions do not know the meter's register count. On the
    last published period the single-rate and multi-register medians differ by 0.0002.
  * every electricity term, whatever the segment. The published table is the domestic benchmark,
    and non-domestic losses are not published here (GAP). The world charges none to a non-domestic
    supply. That disagreement is counted in the pre-registration and not hidden.

DEFAULT ON since 2026-12-02. The pair graded none of its pre-registered off-rule's conditions,
once each was read on the book the company would have had rather than on the sample this machine's
settlement ceiling fixes. The record is in `docs/staging/records/`:
`SEAT_RESULT_THE_LOSSES_SWITCH_FLIPS_ON_THE_REPRESENTED_BOOK_2026-12-02.md`.
Off, every function here returns its input unchanged. The switch is kept only as the pair's
instrument, and goes once a book on this default has been graded.
"""
from __future__ import annotations

import json
from bisect import bisect_right
from pathlib import Path

#: Taken 2026-12-02 on the represented book. Off is the pair's other arm, nothing more.
COMPANY_PRICES_SETTLEMENT_LOSSES: bool = True

_CAP_LOSS_COMMONS = (
    Path(__file__).resolve().parents[2]
    / "docs" / "domain_artefact_library" / "regulatory"
    / "ofgem_cap_loss_multipliers.json"
)


def _load_published_multipliers() -> tuple[tuple[str, ...], str, tuple[float, ...]]:
    """`(period starts ascending, last period's end, single-rate GB median)`. Raises on a missing
    artefact, a gap or overlap between periods, or a multiplier below 1: each is a failed read."""
    periods = sorted(json.loads(_CAP_LOSS_COMMONS.read_text())["periods"], key=lambda r: r["starts"])
    if not periods:
        raise ValueError(f"{_CAP_LOSS_COMMONS} holds no cap periods")
    for prev, nxt in zip(periods, periods[1:]):
        if nxt["starts"] != prev["ends_before"]:
            raise ValueError(f"cap loss periods {prev['cap_period']!r} and {nxt['cap_period']!r} "
                             "do not abut: a gap or an overlap in the published record")
    medians = tuple(float(r["single_rate"]["gb_median"]) for r in periods)
    if min(medians) < 1.0:
        raise ValueError("a published loss multiplier below 1 would say the network makes energy")
    return tuple(r["starts"] for r in periods), periods[-1]["ends_before"], medians


_STARTS, _END, _MEDIANS = _load_published_multipliers()


def published_loss_multiplier(as_of: str) -> float:
    """Settled MWh per metered domestic MWh in the cap period in force on `as_of`.

    Raises outside the published record (before April 2015, after its last column): pricing as if
    there were no losses asserts they are zero, which is the one value known to be wrong (K2).
    """
    day = as_of[:10]
    if day < _STARTS[0] or day >= _END:
        raise ValueError(f"no published loss multiplier covers {day}: the record runs "
                         f"{_STARTS[0]} to before {_END}")
    return _MEDIANS[bisect_right(_STARTS, day) - 1]


def energy_cost_per_metered_mwh(forward_gbp_per_mwh: float, *, commodity: str | None,
                                as_of: str) -> float:
    """The forward price restated per metered MWh: what the energy behind one MWh on the meter
    costs once settlement has grossed it up for losses.

    Unchanged when the switch is off, and for gas, whose shrinkage is a different mechanism
    (Unidentified Gas, `gas_settlement`). With the switch on, a caller that does not say which
    fuel it prices is refused rather than priced as gas.
    """
    if not COMPANY_PRICES_SETTLEMENT_LOSSES:
        return forward_gbp_per_mwh
    if commodity is None:
        raise ValueError("pricing electricity losses needs the commodity: an unnamed fuel would be "
                         "priced without losses, which asserts they are zero")
    if commodity != "electricity":
        return forward_gbp_per_mwh
    return forward_gbp_per_mwh * published_loss_multiplier(as_of)
