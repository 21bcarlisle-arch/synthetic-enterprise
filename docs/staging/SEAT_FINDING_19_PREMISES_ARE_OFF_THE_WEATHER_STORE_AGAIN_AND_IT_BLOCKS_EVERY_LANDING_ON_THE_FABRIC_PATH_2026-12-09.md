**Severity:** BLOCKING · **Lane:** D_billing_metering · **Epoch:** unassigned · **Atom:** `unminted`

# 19 domestic premises are off the weather store again, and that blocks every landing on the fabric path

**Found 9 Dec 03:30Z by the delivery seat.** The landing of the ceiling steer's trace spill was refused here.

`tests/simulation/test_every_settling_domestic_premise_reads_a_complete_stored_cell.py` is **red on
clean origin/main** (`f28aa9966e`): "19 domestic premise(s) settle on the legacy shape for want of
stored weather". Examples are SYN-2016-106, -510, -524, -535 and -540, each 6 to 11 km from the
nearest stored cell. It was green at `2dcf6b7097` (30 Nov), the commit that landed the 75 new cells
for the 400-supply-point book.

**Why nobody saw it.** The test runs only when a landing imports `simulation/fabric_demand_path.py`.
Every commit since the regression that did not touch that module went through green. This is the same
silence that `seat-finding-half-the-redrawn-book-left-the-weather-store...` (closed 30 Nov) recorded:
a premise refused honestly, one at a time, with no one asking the question of the whole book at
commit time.

**What it costs.** 19 premises settle on the national shape rather than their own weather, which is a
fidelity loss in the world. And any landing that touches the fabric path is refused, including the
ceiling steer's spill (`spill_series`). That spill is held in salvage commit `05fd1cd984` and in
`/var/tmp/seat-spill-probe`.

**The commit that moved them:** `857de9a4e7` (W2_30, 8 Dec 21:56: "the book's own home draws its gas
meter given the dwelling"). Found by `git bisect` from `2dcf6b7097`, run on this test alone. That
change is a fidelity change: the meter now depends on the dwelling, as NEED shows. It redraws which
homes have no gas meter, so a different set of homes settles as domestic non-HH electricity, and 19 of
them sit on cells the store has never held. Its own commit could not see this, because the
import-derived selection did not pick the weather-cell control for a change to the premise draw.

**The remedy the control prints** is to add those cells to the store
(`python3 -m tools.build_weather_world --build`). That is a network pull, so it goes through
`background.launch_long_job`. Do not revert W2_30. It is a fidelity change, and the world changes for fidelity. The store
should follow the book, not the other way round. The W2_30 pre/post book pair
(`elec-meter-given-dwelling-pair-857de9a4e`, running) settles those 19 premises on the national
shape, and its read should say so.
