# EP4 default-setting book: the successor carries the remainder

**Released:** `ep4-default-book-at-94462e3c5d-attributes-bad-debt` (drawn 2026-12-11 ~14:19).

**Done already, by an earlier tick on this item:** commit 3ab3e49ad0 queued the shipped default setting
at the pair's code 94462e3c5d (one variable) as `longjob-ep4-l3-pair-default-at-94462e3c5`. The prediction
(bad debt between 6,218 and 11,867) and the sanity leg (0 answered offers, else void) were filed before launch.

**State at release (read 2026-12-11):** `longjob-ep4-l3-pair-default-at-94462e3c5-queued.service` active;
`/var/tmp/ep4-l3-pair/default/` empty, so the artefact `payment_behaviour_counts.json` does not exist yet.

**Remainder:** continuation `ep4-default-book-at-94462e3c5d-read`, held on that artefact. It reads the book
against the prediction. Do not re-launch: a second copy would run over the same seeds.

**Open from the direction:** "best after B1 lands; if so, re-run low too". Whoever takes the read decides
this. If B1 has landed since 94462e3c5d, this book attributes the setting at the pair's code only, and a
low re-run at post-B1 code is separate work.
