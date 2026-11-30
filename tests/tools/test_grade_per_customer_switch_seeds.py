"""The section 14 split puts each household's money in exactly one channel, and the dice reach every roll.

Defect named: a split that files a stayer moved across the default's parity edge as a departure
(or as nothing) publishes a transfer as retention value; a dice seed that misses a by-name binding
of the renewal roll answers an offer on a different departure from the one its renewal rolled.
"""
from __future__ import annotations

import pytest

import simulation.customer_events as ce
import simulation.retention_offer as ro
import simulation.run_phase2b as rp2b
import tools.grade_per_customer_switch_seeds as g
import tools.per_customer_switch_arms as arms


def _run(events, gross, net, hh_net=None, drift=()):
    hh_net = hh_net or {}
    return g.reduce_run({
        "svt_departures": [{"customer_id": c, "event_date": d, "commodity": f} for c, d, f in drift],
        "customer_events": [
            {"customer_id": c, "event_date": d, "commodity": f, "event_type": t, "departure_occasion": o}
            for c, d, f, t, o in events],
        "per_cid_pnl": {c: {"gross": v, "net": hh_net.get(c, 0.0)} for c, v in gross.items()},
        "provisioned_net_gbp": net, "churned_billing_accounts": [], "retention_log": []})


FIX = ("renewed", "renewal")
DECLINE = ("renewed", "declined_fix")
LEFT = ("churned", "renewal")
SVT = ("renewed", "svt_conversion")


def test_every_channel_is_reachable_and_each_household_lands_in_the_right_one():
    a = _run([("D1", "2018-01-01", "electricity", *LEFT), ("P1", "2018-02-01", "gas", *FIX),
              ("O1", "2018-03-01", "electricity", *FIX), ("S1", "2018-04-01", "electricity", *FIX)],
             {"D1": 0.0, "P1g": 50.0, "O1": 10.0, "S1": 97.0}, 1000.0)
    b = _run([("D1", "2018-01-01", "electricity", *FIX), ("P1", "2018-02-01", "gas", *DECLINE),
              ("O1", "2018-03-01", "electricity", *SVT), ("S1", "2018-04-01", "electricity", *FIX)],
             {"D1": 300.0, "P1g": 80.0, "O1": 12.0, "S1": 100.0}, 1400.0)
    r = g.split(a, b)
    got = {c: (v["households"], round(v["gross_gbp"], 2)) for c, v in r["channels"].items()}
    # The whole partition at once: a split that sends everything to one channel cannot pass.
    assert got == {"departure": (1, -300.0), "parity": (1, -30.0), "other": (1, -2.0),
                   "same_choice": (1, -3.0)}
    assert round(r["gross_gbp"], 2) == -335.0 and round(r["unattributed_gbp"], 2) == -65.0


def test_each_channel_carries_its_households_own_net_and_the_book_level_rest_stays_apart():
    # Section 14 graded the departure channel by gross, which overstated one departure 2.4-3.6x.
    # Each household's net (`per_cid_pnl[...]["net"]`, gas leg folded in) goes to its own channel;
    # what the provisioned net holds beyond the household nets is book-level and in no channel.
    a = _run([("D1", "2018-01-01", "electricity", *LEFT), ("S1", "2018-04-01", "electricity", *FIX)],
             {"D1": 0.0, "D1g": 0.0, "S1": 97.0}, 1000.0, {"D1": 0.0, "D1g": 0.0, "S1": 40.0})
    b = _run([("D1", "2018-01-01", "electricity", *FIX), ("S1", "2018-04-01", "electricity", *FIX)],
             {"D1": 300.0, "D1g": 100.0, "S1": 100.0}, 1400.0, {"D1": 120.0, "D1g": 50.0, "S1": 41.0})
    r = g.split(a, b)
    got = {c: round(v["net_gbp"], 2) for c, v in r["channels"].items()}
    assert got == {"departure": -170.0, "parity": 0.0, "other": 0.0, "same_choice": -1.0}
    assert r["channels"]["departure"]["gross_gbp"] == -400.0
    assert round(r["household_net_gbp"], 2) == -171.0 and round(r["book_level_gbp"], 2) == -229.0


def test_a_stayer_whose_net_alone_moved_is_counted():
    a = _run([("S1", "2018-04-01", "electricity", *FIX)], {"S1": 100.0}, 0.0, {"S1": 40.0})
    b = _run([("S1", "2018-04-01", "electricity", *FIX)], {"S1": 100.0}, 0.0, {"S1": 30.0})
    assert g.split(a, b)["channels"]["same_choice"] == {"households": 1, "gross_gbp": 0.0, "net_gbp": 10.0}


def test_an_svt_conversion_against_a_declined_fix_is_the_parity_edge():
    # `svt_conversion` is the household taking the fix unrolled; filing it against a refusal as
    # `other` hid seed 2's whole +£2,866 parity move behind a -£25 reading.
    a = _run([("P2", "2018-02-01", "electricity", *SVT)], {"P2": 70.0}, 0.0)
    b = _run([("P2", "2018-02-01", "electricity", *DECLINE)], {"P2": 20.0}, 0.0)
    assert g.split(a, b)["channels"]["parity"] == {"households": 1, "gross_gbp": 50.0, "net_gbp": 0.0}


def test_a_run_against_itself_reads_zero_in_every_channel():
    a = _run([("P1", "2018-02-01", "gas", *FIX)], {"P1g": 50.0}, 10.0)
    r = g.split(a, a)
    assert r["net_gbp"] == 0 and all(v == {"households": 0, "gross_gbp": 0.0, "net_gbp": 0.0}
                                     for v in r["channels"].values())


def test_one_seed_has_no_interval_and_two_do():
    assert g.mean_interval([5.0]) == (5.0, None)
    m, h = g.mean_interval([1.0, 3.0])
    assert m == 2.0 and h == pytest.approx(12.706 * 1.0)


def _offer_event(p, kind):
    return {"customer_id": "A", "event_date": "2018-01-01", "event_type": kind,
            "effective_retention_probability": p, "realized_churn_probability": 1 - p,
            "company_churn_estimate": 0.3, "churn_estimate_error_pct": 0.0, "departure_cause": None}


def test_the_renewal_dice_reach_the_offer_answer_count_its_caller_and_are_restored():
    """The offer's answer reads the seeded roll and is counted as `retention_offer`'s call, which
    `dice_refusal` requires of a seeded run that made offers; on exit the real roll is back."""
    real = ce.churn_roll_for_renewal
    with arms.renewal_dice_seeded(3) as d:
        seeded = ce.churn_roll_for_renewal("A", "2018-01-01")
        assert seeded != real("A", "2018-01-01")
        ro.answer_retention_offer(_offer_event(0.5, "churned"), _offer_event(0.52, "churned"),
                                  discount_pct=0.03)
        assert d.calls.get("simulation.retention_offer") == 1, d.calls
        assert arms.dice_refusal(3, {**d.calls, "simulation.customer_events": 1}, 1, offers=1) is None
    assert ce.churn_roll_for_renewal is real
    assert not any(getattr(m, "churn_roll_for_renewal", real) is not real for m in (ro, rp2b))


def test_a_seed_that_reached_no_dice_is_refused_and_one_that_did_is_not():
    ok = {"simulation.customer_events": 9, "simulation.retention_offer": 2}
    assert arms.dice_refusal(1, ok, 5, offers=2) is None
    assert arms.dice_refusal(1, {"simulation.customer_events": 9}, 5, offers=0) is None  # flat
    assert "no renewal roll" in arms.dice_refusal(1, {}, 5, offers=0)
    assert "none read the seeded roll" in arms.dice_refusal(1, {"simulation.customer_events": 9}, 5, 2)
    assert "no payment draw" in arms.dice_refusal(1, ok, 0, offers=2)


def test_a_drift_exit_in_one_arm_only_is_a_departure_and_is_counted_apart():
    # Defect: a household that drifts off the standard variable product exists only in
    # `svt_departures`; read from `customer_events` alone it is a stayer and its lost margin is
    # graded as `same_choice`. Both sides of the partition at once: R1 drifts in one arm only,
    # R2 drifts in both and is no difference at all.
    a = _run([], {"R1": 0.0, "R2": 0.0}, 0.0, {"R1": 0.0, "R2": 0.0},
             drift=[("R1", "2019-05-01", "electricity"), ("R2", "2019-06-01", "electricity")])
    b = _run([], {"R1": 200.0, "R2": 0.0}, 0.0, {"R1": 90.0, "R2": 0.0},
             drift=[("R2", "2019-06-01", "electricity")])
    r = g.split(a, b)
    assert r["channels"]["departure"] == {"households": 1, "gross_gbp": -200.0, "net_gbp": -90.0}
    assert r["channels"]["same_choice"]["households"] == 0
    assert r["drift_departure"] == {"households": 1, "gross_gbp": -200.0, "net_gbp": -90.0}


def test_a_run_that_never_wrote_its_drift_exits_is_refused():
    with pytest.raises(SystemExit, match="svt_departures"):
        g.reduce_run({"customer_events": [], "per_cid_pnl": {}, "provisioned_net_gbp": 0.0,
                      "churned_billing_accounts": []})


def test_each_pair_carries_every_households_net_effect_and_its_spread_across_seeds(tmp_path):
    # Defect named (steer 1.4): the grade printed only channel totals, so one household's departure
    # could carry most of a seed's net with nothing saying so (SYN-2016-206 held 46% of the summed
    # household variance on the 24 Oct re-take). The column must sum to the household net, and the
    # spread must be taken over it.
    import json
    def write(name, hh_net):
        p = tmp_path / f"{name}.json"
        p.write_text(json.dumps({
            "svt_departures": [], "customer_events": [], "churned_billing_accounts": [],
            "retention_log": [], "provisioned_net_gbp": sum(hh_net.values()),
            "per_cid_pnl": {c: {"gross": v, "net": v} for c, v in hh_net.items()}}))
        return str(p)
    seeds = {}
    for k, (x, y) in enumerate(((50.0, -40.0), (-50.0, 40.0))):
        flat = write(f"f{k}", {"H1": 0.0, "H2": 0.0})
        et = write(f"e{k}", {"H1": x, "H2": y})
        seeds[f"s{k}"] = {"flat": flat, "ending_term": et, "save_odds": et}
    out = g.grade(seeds)
    for s in out["per_seed"].values():
        col = s["ending_term-flat"]["household_net_by_household"]
        assert abs(sum(col.values()) - s["ending_term-flat"]["household_net_gbp"]) < 1e-9
    e = out["summary"]["ending_term-flat"]["effect_error"]
    assert e["worst_household"] == "H1" and e["total_to_independent"] < 0.2
    assert out["summary"]["save_odds-ending_term"]["effect_error"]["worst_household"] is None
