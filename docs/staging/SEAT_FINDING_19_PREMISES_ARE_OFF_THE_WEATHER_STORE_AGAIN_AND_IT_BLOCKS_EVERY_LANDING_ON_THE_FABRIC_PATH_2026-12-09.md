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

## 05:55Z: parked to 10 Dec, because the queue order puts the build behind the books (autonomous worker)

I redrew this with nothing changed: `DONE` is absent and the build has not started. The queue's
last admission line counts 66 GB resident or declared, against 23 GB. Since the 7–8 Dec fix
(`queued_ahead`), the queue is first-come-first-served. Every earlier waiter is counted at its full
declared peak, so the 3 GB build cannot start while ep4 (12.5 GB), ep5 (10.5 GB) or the elec-meter
pair (9 GB) is still waiting. That holds even after g15 exits (expected about 07:20Z): the room g15
frees is reserved for ep4. In practice the build follows the P1 pair (launched 8 Dec 03:30Z, expected
to run 36 h, so out about 15:30Z) and then the waiters ahead of it. That is likely tomorrow.

I did not let it jump the queue. Doing that would undo, for one case, the fix that stopped a later
job taking an earlier one's room. One held landing (the spill, `05fd1cd984`) does not pay for that.
I parked the item to 2026-12-10 so each tick stops redrawing it. The landing step in the 05:25Z note
still stands for whoever sees `/var/tmp/se-weather-w2-30-out/DONE` first. Note that this
directory also holds four unrelated spill files from 04:28Z. The `cp` overwrites only the three
store files, so land only `cells.json`, `daily.csv.gz` and `regimes.json` from it.

## 07:45Z: the 06:53Z build stopped on Open-Meteo's hourly limit; it is re-queued at the front (autonomous worker)

The build that `bd0770cfc4` reported as running stopped at 07:32Z on cell 35 of 48. The cause was HTTP 429:
"Hourly API request limit exceeded" at `E509N0182`. It never wrote `DONE`, so the continuation waiting on `DONE`
(`weather-store-follows-w2-30-land-cells-then-spill`) would have waited forever. The 34 cells it pulled
are in the worktree's store (the build resumes; it skips held cells). The control on that partial store is
still red: several of the 19 premises sit on the 14 cells not yet pulled.

**Its declared peak was wrong by 3.4x.** The unit measured `MemoryPeak` 10,061 MB against `--peak-mb 3000`.
The relaunch declares 10,100. Because of that, it does not fit beside the P1 pair (10.4 GB declared) and
`head-green-census` (12 GB resident at 07:35Z), which is the condition the steer set for running at once. It
starts when one of them leaves room, and Open-Meteo's hourly bucket has reset by then.

**At the head of the queue, as the steer decided.** The launcher had no way to do that (`--no-queue` still counts
every earlier waiter), so `--front <reason>` is added. It changes the queue order only. The six live waiters
were restarted in their original entry order so that they load the new order. Each one's holds were re-locked.

**Not mine, seen in passing.** The ep4 queue holds `/var/tmp/se-leaverbook-4ab3d82071/wt`, and the elec-meter pair
holds `/var/tmp/se-elecheat-wt-{pre,post}`. None of these exist on disk, so each of those jobs will fail when it
is admitted.

The landing step in the 05:25Z note is unchanged, and `DONE` is written by the relaunch.
