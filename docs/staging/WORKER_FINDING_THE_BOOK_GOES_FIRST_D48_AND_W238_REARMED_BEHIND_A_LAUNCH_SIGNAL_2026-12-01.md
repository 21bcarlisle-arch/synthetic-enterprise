**Severity:** RECORDED · **Lane:** B_commercial · **Epoch:** 3 · **Atom:** `B8_discovered_price_sensitivity_holdout`

# The book goes first: D48 and W2_38 re-armed behind a book-launch signal (2026-12-01)

Direction: `the-book-and-the-publish-go-first-when-the-anchor15-arms-exit`.

## What I found, at 03:00Z

- **The publish half is spent.** A newer run published first: `c8a455f9d1` put the 372beda92f book
  on origin at 02:11Z, and `2f9e3c4751` closed the clean-book re-arm finding. The 13:18 marker was
  not re-driven, because the direction said not to if a newer run had published.
- **The book half is still owed.** 372beda92f carries c4117de700 but **not** 6403750a49 (B8), so
  B8 P3/P5.2, N17 and the gas-leg check still need a book.
- `sim_runner.queued_long_jobs` yields to any `longjob-*-queued` unit whose `--awaits` are met.
  When anchor15-arms wrote its noise-floor artefact, the D48 (12,500 MB) and W2_38 (7,100 MB) queues
  would both have started waiting for room, and the runner would have deferred the book to them.

## What I did

1. `longjob-book-signal-b8` (script `/var/tmp/se-book-signal/signal.sh`, log `signal.log`).
   It uses `tools.wait_for --pattern 'tools.run_annual_report --save-json'` in 300 s windows to
   catch the book's own process. It then reads sim-runner's journal launch line
   (`Starting run — git=<sha>`) and writes `/var/tmp/se-book-signal/book_launched.json` only if
   that sha carries both 6403750a49 and c4117de700. The wait is bounded at 12 h, and the script
   says so in its log when the deadline passes.
2. I stopped the three queue units and re-armed them through `background.launch_long_job` with
   their original argv (saved in `/var/tmp/se-book-signal/original_argv.json`). Only the awaits and
   deadlines changed (`rearm_argv.json`):
   - D48 flip pair now awaits `book_launched.json`, with a 12 h deadline (it was 30 h).
   - W2_38 HEAD shape now awaits `/var/tmp/se-d48-flip/run_output_on.json`, with a 12 h deadline.
   - The seed-2 follower still awaits `shape.txt`, with a 12 h deadline.
   Afterwards `queued_long_jobs()` returns `[]`: the runner yields to none of them.
3. I did not touch longjob-anchor15-arms or heap-holders-200-e2017b.

## The one thing still keeping the book off the box

**longjob-anchor15-arms.** It is in leg 2 (the 3-seed noise floor, started 20:10Z) at 660+ min,
against 480 declared. heap-holders-200-e2017b is also over its time (3.7x of 45 min). The runner
deferred every cycle overnight against both. Neither job was mine to stop.

## The deadlines will probably bite

Each queue's 12 h deadline counts from the moment it was re-armed (03:08Z). W2_38 needs the
signal, then D48's 5.3 h, then 105 min, so W2_38, and its seed-2 follower even more so, will
probably time out before it fires unless anchor15 exits soon. **Re-arm it from `rearm_argv.json`
once D48 is running.** A timeout costs a re-arm. It does not lose any work.
