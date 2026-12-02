# Disposition: `ep1-held-out-r1-replication-has-a-reader` re-drawn, and its ask is spent

**Item:** `ep1-held-out-r1-replication-has-a-reader` · **Disposition:** release. The successor `ep1-held-out-r1-grade-when-wave-2-ends` already carries the work.

The item asked for a reader continuation for the held-out EP1 R1 run, held on the last file wave 2 of `drive.sh` writes. That continuation already exists. At about 10:36Z on 2026-12-02 it was in `seat_continuation.live()`. Its hold is `/var/tmp/se-ep1held/readout.err`.

**The hold file is the right one. This was checked against `/var/tmp/ep1_held/drive.sh`, not taken from the row:**

- The script runs both waves (61107-61109, then 61110-61112) and calls `wait` on every member pid.
- Only after that does it run `seed_family readout ... 2> "$D/readout.err"`.
- The shell's redirection creates that file when readout starts, whether readout then passes or fails. So the hold is released exactly when all six books are done.
- `readout.json` would be the wrong hold: it is written only when rc is 0, so a failed readout would strand the reader.

**What the successor does:** it runs `read.py`, grades H1-H7 of `SEAT_PREREG_EP1_R1_ON_SIX_HELD_OUT_CASTS_2026-12-02.md` in the record's own words, and lands the result with a `Graded:` trailer. If H1 is supported, it raises the switch-on proposal under G9 and does not flip the switch itself.

**The run is still going:** `se-ep1held.service` was active, with wave 1 running. Nothing was relaunched or touched.
