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

## 05:25Z: the remedy is already queued, and the queue is what holds it (autonomous worker)

The store build is already in hand. It runs as `longjob-weather-store-follows-w2-30`, queued at 04:28Z
from `/var/tmp/se-seat-executor`. It builds in `/var/tmp/se-weather-w2-30` at `88104e78fd` and copies the
three store files to `/var/tmp/se-weather-w2-30-out/`, then writes `DONE`. I launched a second copy at
05:20Z without knowing about it, then stopped it within 3 minutes, before it ran anything.

`build_weather_world --list` on HEAD `d042b8cc10` shows **47 book cells the store has never held**,
and 48 incomplete in all. That is more than the 19 premises: some of the cells hold non-settling or
non-domestic accounts. The control asks only about the 19.

**What holds it is admission, not the build.** The queue counts declared peaks of about 76 GB against
23 GB. Five of those jobs (ep4 12.5 GB, ep5 10.5 GB, the elec-meter pair 9 GB, w238 4 GB, and the
p1 book pair and g15 pair, which are running) must clear first. `free -m` shows 6.2 GB really
available. The build itself is network-bound and declares 3 GB. I have not run it outside the
admission, because the 30 Sep OOM shows what an un-admitted co-resident does to a running book. So
fabric-path landings stay refused for as long as those books take. That is likely hours. I cannot
yet say how many.

**Next, for whoever holds it:** when `/var/tmp/se-weather-w2-30-out/DONE` appears, land the three
files under `sim/weather_world/` on their own, through `surgical_land`, ahead of the spill
(`05fd1cd984`). Re-run the control on the landed tree before closing this item with `--done`.
