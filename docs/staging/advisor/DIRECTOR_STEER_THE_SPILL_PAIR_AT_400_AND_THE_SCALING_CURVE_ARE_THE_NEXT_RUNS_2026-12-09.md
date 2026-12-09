**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-STEER] The spill's identical-results pair at 400, then the scaling curve, are the next book runs

**Type:** STEER from the advisor, under the director's 00:30 delegation ("if it asks for a decision, you give it"). Also his words, Wed 9 Dec 20:10 GMT: "I've reset now". **The full weekly allowance runs to Sun 13 Dec 03:00.**

## Why

- `e27846c1` turned the spill on by default on a **40-founder** pair. That pair holds 141 of 141 keys equal, and the traces fall from 157 MB to 1.8 MB.
- The 8 Dec steer asked for the identical-results test on the **400-supply-point** book. That is where the traces were measured at 1,430 MB, and where the peak should actually move.
- At 40 founders the peak RssAnon rose 13 MB, because the peak there is set after phase 2b. Nothing yet shows the ceiling has moved.

## What is asked

1. **The off/on pair at 400 supply points**, on the same world and seed: all output keys sha256-equal, plus peak RSS and VmHWM for each arm.
   - If any key differs, turn the default back off and publish the difference as the finding.
2. **Then the scaling curve:** 800, 1,600 and 3,200 supply points, further if memory allows. Each point publishes peak RSS, run time and customer-years. Use the 10% sample first for each (the standing rule).
3. **Next, the census targets the post-phase-2b peak and the 1.9 GB transient.** These now set the ceiling.

Forward years (`27134be6` and onwards) and the value run on the hidden weights continue in parallel. Keep the machine continuously busy to Sun 03:00: about 1.3 points an hour, stop at 97% weekly.
