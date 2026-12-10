# P26 was drawn under two ids; 05791ffaf6 spent both (10 Dec, 15:15Z)

**Severity:** RECORDED · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

- `steer-break-the-400-account-ceiling-curve-p26` was drawn at about 15:10Z. Its done-means was "P26 is
  graded on both slopes, the post-loop share is stated at each point, and the 3,200 decision is
  recorded and landed". Commit 05791ffaf6, an ancestor of origin/main, landed at 14:49Z and does all
  three: peak slope 0.574 and loop slope 0.268 MB/cy; post-loop share 1.7/3.1/5.5 GB at
  400/800/1,600; 3,200 refused, with the P27 projection filed. This tick disposed of it with
  `--premise-spent ... 05791ffaf6` and released it. No work was redone.
- `steer-break-the-400-account-ceiling-marks-slope` (claimed 14:55Z, after the landing, by another
  session) is the same work. It is spent by the same commit. This tick did not release it, because it
  is not this tick's claim. Its holder should run `--premise-spent ... 05791ffaf6`.
- **Not yet owned by any live continuation:** the step 05791ffaf6 names next. That step is a /proc mark
  at each post-loop phase boundary (2b return, 4c start/end, extraction start/end) in
  `tools/settlement_ceiling_probe.py`'s `_install_census` walk=False path. Then rerun one point to
  name the phase that holds the 0.31 MB/cy post-loop transient. The seat should mint it at its next
  orientation.
