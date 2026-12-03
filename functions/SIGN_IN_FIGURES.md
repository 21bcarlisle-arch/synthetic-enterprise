# The sign-in page's figures, and where each one comes from

The public sign-in page is the `signIn` function in `_middleware.js` (the director's steer of 1 Dec,
`docs/staging/advisor/done/DIRECTOR_STEER_BUILD_THE_PUBLIC_LOGIN_PAGE_AS_AN_ENGAGING_SUMMARY_OF_POESYS_2026-12-01.md`).
The figures are fixed, not live. The weekly balance review recounts them with these commands, run on
an up-to-date `origin/main`. The page changes only when a figure has moved materially. **Round down:
the page never states a figure above what origin shows.**

| page says | counted 1 Dec 2026 at a31dfe9e75 | command |
|---|---|---|
| 10 years | 2016 to 2025 | the historical record's span, fixed by canon |
| 16,500 commits since June 2026 | 16,673, first commit 2026-06-07 | `git rev-list --count origin/main`; `git log origin/main --reverse --format=%ad --date=short \| head -1` |
| 35,000 tests | 35,887 | `python3 -m pytest --collect-only -q \| tail -1` |
| 50 money and customer rules | 50 | `python3 -c "from company.compliance.domain_invariants import ALL_INVARIANTS as A; print(len(A))"` |
| 270 research notes | 276 | `git ls-tree -r --name-only origin/main docs/market_research \| grep -c '\.md$'` |
| more than 20 checks | 24 pre-commit, 4 commit-msg | `grep -cE '\|\| (exit 1\|\{)' tools/git-hooks/pre-commit` (and `commit-msg`) |
| over a thousand modules | 1,028 | the caption on `site/code/index.html` (`mg-caption`) |

Three of the advisor's v0.1 figures stood above origin and were cut to it: 40,000 tests (35,887),
90 domain invariants (50), and 289 research notes (276 Markdown notes; 306 files counting data).

## The "Built from nothing" chips (director's steer, 3 Dec)

The chips are the Capabilities page's own names for every function it marks **Live**
(`site/data/capabilities_door.json`, `world` and `supplier` entries with `status == "Live"`), and
nothing else. Refresh them with the figures. A chip that is no longer Live reds
`tests/tools/test_the_password_gate_refuses_a_stranger.py::test_every_built_chip_is_a_capability_the_capabilities_page_marks_live`.
At 3 Dec, the advisor's v0.3 design named five functions that are not Live, and they were left off:
the price cap and the 2022 crisis (Building), supplier failures (not on the page), quotes built
like the cap (the pricing engine is Planned), and debt decisions (the collections journey is
Building). Three Live functions the design omitted were added: business customers that fail like
businesses, money matched to the right account, and weather-normalised demand.
