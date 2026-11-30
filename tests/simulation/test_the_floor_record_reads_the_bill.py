"""B8 P5.2's floor record: what each household went without to meet its energy bill, per year.

THE DEFECT (SEAT_FINDING_B8_..._THE_FLOOR_OFF_RULE_HAS_NO_RECORD_2026-11-30.md). P5.2 turns the blind
holdout off if a held household breaches the comfort or health floor where its treated twin did not.
The book had no per-household floor record, so the rule could not fire. The world's budget already
worked out, every month, how much of the core (ex-energy, ex-housing) basket a household short of
money went without to meet its bill, then dropped it. `BudgetPaymentBook.essentials_gone_without`
keeps it.

The partition first: a household under water records some, a comfortable one none. Then the property
P5.2 needs: the record reads the bill, so a dearer tariff (a held household's lost discount) can
deepen it. A record blind to the bill would be a control that cannot fail.

NAMED MUTATIONS. Drop the `row[0] += gone` accumulation: the under-water leg fires. Record `core`
instead of `core - basket_kept`: the dearer-bill leg fires, because the record no longer moves with
the bill.
"""
import simulation.household_budget as hb
from simulation.household import household_of
from tests.simulation.test_the_budget_decides_how_much_of_the_bill_is_paid import _ids_by_margin


def _year_of(cid, bill, year=2022):
    book = hb.BudgetPaymentBook()
    for m in range(12):
        book.settle_month(supply_point=cid, household=household_of(cid), year=year,
                          amount_gbp=bill, legs=1, ref=m)
    return book.essentials_gone_without().get(household_of(cid), {}).get(str(year))


def test_a_household_under_water_goes_without_and_a_comfortable_one_never_does():
    under, _, comfortable = _ids_by_margin(2022)
    assert under and comfortable
    short = _year_of(under[0], 150.0)
    assert short and short["basket_gone_without_gbp"] > 0 and short["leg_months_short"] >= 1, short
    assert _year_of(comfortable[0], 150.0) is None


def test_a_dearer_bill_deepens_what_is_gone_without_defect_a_floor_record_blind_to_the_tariff():
    under, short, _ = _ids_by_margin(2022)
    moved = 0
    for cid in (under + short)[:10]:
        cheap, dear = _year_of(cid, 120.0), _year_of(cid, 132.0)
        cheap_gbp = cheap["basket_gone_without_gbp"] if cheap else 0.0
        dear_gbp = dear["basket_gone_without_gbp"] if dear else 0.0
        assert dear_gbp >= cheap_gbp, (cid, cheap, dear)
        moved += dear_gbp > cheap_gbp
    assert moved, "no household's record moved with a 10% dearer bill"
