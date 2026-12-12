**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`
**Knowledge:** who-lives-where (`docs/market_research/the_postcode_explains_nine_percent_of_who_lives_there.md`, the 2026-12-12 gas-spread section)

# The world's gas level is too sorted by built form against NEED 2022 (2026-12-12)

The world's gas level is the one the live run settles (`GAS_LEVEL_FROM_THE_FABRIC_TRACE`, the trace at
reference HDD). It was read in NEED's `PROP_TYPE` x floor-band cells: 3 seeds of
`premise_population`, n 219-451, a full 2022 trace on C1, gas-heated, no PV. Within a cell the spread
matches NEED (log-sd 0.54-0.56 against 0.563). Between cells it does not:

| Cell | World / NEED 2022 median |
|---|---|
| Detached, 101-150 m² | 1.42-1.86 |
| Semi, 51-100 m² | 1.15-1.44 |
| Terraced, 51-100 m² | 1.06-1.27 |
| Flat, ≤50 m² | 0.75-0.83 |
| Flat, 51-100 m² | 0.67-0.71 |

Type x area explain 47-53% of the world's log-variance, against NEED's 19.8%. The world puts every
detached home in one floor band.

**Why it matters.** A supplier's tariff and direct-debit errors by built form are scored against
this level. A world whose detached homes use 1.4-1.9x what real ones do makes "know the house" worth
more than it is. That is exactly the property the people ruling's two-layer structure exists to test.

**It disagrees with the 2 Dec SERL grading** (book, 90 homes: detached −10%, semi +8%, flat −39%). The
population, the comparator and the weather all differ between the two reads, so **I cannot yet say**
which one moves it. The next step is one variable: this probe's homes against SERL Fig 45, or the
book's homes against these NEED cells. Probe: `/var/tmp/se-w219g/world_gas.py`. NEED:
`~/.cache/synthetic-enterprise/need_2026/anon2026_50k.csv`.

No world value changed.
