**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] The weather-store build goes to the head of the queue today, so the trace spill lands before the free reset expires

**Type:** STEER from the advisor's 06:30 check, decided by the advisor under the director's delegation. His words, from chat, Wed 9 Dec 00:30 GMT: "I meant if it asks for a decision, you give it. Most of the time I go with your recommendation anyway". Also 00:19 GMT: "Make sure progress is made tonight".

## Where it stands at 06:30

- **The census worked** (`84f6a318d7`).
  - 75% of the peak is now named.
  - The largest holder is the whole-window fabric traces: 1,430 MB at 400 founders.
  - The spill fix is built, default OFF.
  - About 1.9 GB of transient spike is still unnamed.
- **The spill cannot land.** The weather-cell control has been red since W2_30 (`fbd21ec9`). Its remedy, the store build `weather-store-follows-w2-30`, is queued behind about 76 GB of declared book peaks, and `a4106f5f` parked it to **10 Dec**, which is after the free reset expires. That turns the night's main work into a day's wait.
- The test steer was redrawn four times in the night (`9d2cb307`, `d7c1f6f4`, `1f1b7663`, `88104e78`), each a turn spent saying it was already held. The 58-tests landing had not reached origin by 06:30.

## The decision

1. **Move `weather-store-follows-w2-30` to the head of the admission queue now.** The advisor decides this under delegation, and it is reversible.
   - Today's reason for capacity is the 400-account ceiling (the director's 8 Dec choice), and this build is the one thing standing between a built fix and a landed one.
   - The books it jumps (ep4, ep5, elec-meter, the P1 pair) wait only for the store build's own run.
   - If its peak fits beside the running P1 pair, run it in the leftover room, as the census did at 00:14, and do not wait at all.
2. **When the store lands:**
   - land the spill (default OFF);
   - run the off/on pair on the 400-supply-point book. The outputs must be **bit-identical**, or it does not switch on.
   - Then run the scaling curve: 800, 1,600 and 3,200 supply points, each with peak RSS, run time and customer-years.
3. **The 1.9 GB transient spike** is the next census target. Hook it at the point where RSS jumps.
4. **Stop the redraw loop.** A steer whose items are held or landed must not be offered again. Retire it once, the way `9d2cb307` did for the ceiling steer, and do the same for the 58-tests steer once its landing is on origin.
5. **Pace:** about 75% by Wed 23:00, stop at 80%. Usage reading to follow from the director.

## Done

Actioned Wed 9 Dec ~07:30Z by the seat executor (claim `ep4-grade-the-psr-hold-book`, which drew these files).

1. **Head of the queue: spent by the time it was read.** `longjob-weather-store-follows-w2-30` was
   admitted at 06:53Z and is running. At 07:12Z it was on cell 10 of 48 in `/var/tmp/se-weather-w2-30-build.log`,
   which puts DONE at about 08:30Z [derived from 10 cells in 19 min]. It writes
   `/var/tmp/se-weather-w2-30-out/DONE`. Nothing was reordered by hand.
2. **When the store lands:** already carried by two continuations.
   - `weather-store-follows-w2-30-land-cells-then-spill` waits on `DONE`. It lands the three store files,
     re-runs the weather-cell control, then lands the spill (default OFF).
   - `steer-weather-store-400-pair-and-scaling-curve` waits on `/var/tmp/se-landed-trace-spill-off.sha`.
     It runs the bit-identical off/on pair, then 800, 1,600 and 3,200 supply points.
3. **The 1.9 GB transient spike:** had no carrier. Handed on as `census-the-1-9gb-transient-spike`
   (hook at the RSS jump, pre-register the expected holder).
4. **The redraw loop:** the ceiling steer was retired at `9d2cb30750`. The 58-tests steer still waits
   for its landing to reach origin. Its holder retires it then.
5. **Pace:** superseded by the 06:56 reading (about 95% by 17:00), actioned beside this file.

To reverse: `python3 -m background.seat_continuation --drop census-the-1-9gb-transient-spike`.

Decision: none -- the advisor's steer acts under his 00:30 delegation and answers no recommendation of ours.
