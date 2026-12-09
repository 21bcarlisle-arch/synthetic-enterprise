"""The value A/B grades on the settled clock, which omits account-6100 read visits; it must publish
them per arm, and say whether they could flip the settled verdict.

Mutation each test names: drop the `bills` read -> every arm's `visits` is None and the first test
reds; compare against the charged figure instead of the upper bound, or invert the sign test ->
`test_the_verdict_flag_can_go_both_ways` reds on one leg.
"""
from tools.run_value_cycle_ab import operating_cost_off_the_clock


def _arm(net_gbp: float, visits: int, *, stamped: bool = True) -> dict:
    bills = [{"customer_id": f"C{i}", "period_end": "2020-03-31",
              "read_instruction_raised": "2020-02-29", "read_instruction_outcome": "no_read",
              **({"read_instruction_visit_sent": True} if stamped else {})}
             for i in range(visits)]
    return {"bills": bills,
            "phase2b": {"all_records": [{"net_margin_gbp": net_gbp, "margin_gbp": net_gbp}]}}


def test_the_verdict_flag_can_go_both_ways():
    # 100 more visits at the GBP 17.50 bound is GBP 1,750: it flips a GBP 1,000 settled win ...
    flipped = operating_cost_off_the_clock(_arm(0.0, 10), _arm(1_000.0, 110))
    assert flipped["delta_visits"] == 100
    assert flipped["delta_upper_bound_gbp"] == 1_750.0
    assert flipped["moves_the_verdict"] is True
    # ... and does not flip a GBP 5,000 one.
    held = operating_cost_off_the_clock(_arm(0.0, 10), _arm(5_000.0, 110))
    assert held["moves_the_verdict"] is False


def test_bills_that_do_not_say_whether_a_visit_went_out_give_none_not_zero():
    out = operating_cost_off_the_clock(_arm(0.0, 3, stamped=False), _arm(0.0, 3))
    assert out["delta_visits"] is None and out["moves_the_verdict"] is None
    assert out["cost_to_serve"]["available"] is False
