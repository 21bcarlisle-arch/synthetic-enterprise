**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`

# Net of base share, a home's peak-to-mean explains its flat-null texture again once homes boil at HES's spread (2026-12-08)

**What the control claims.** `test_premise_two_level.py::test_the_MINTS_INFERRED_MECHANISM_was_REFUTED_by_measurement`:
H39's mint said "the p95 is set by whichever home has the peakiest mean profile". On 2026-08-10 that was refuted
(r −0.05). Since W1_29 it is read partialled on the home's base share, which is a common cause of both. The guard
is |r| < 0.4, and its message says: "if it has come back, re-open the diagnosis rather than trusting this docstring".

**What was measured** (`/tmp/kettle_b_mints.py`, drawn 60, C1 Jan–Apr 2022, trace seed 7). This is the partial r of
the flat null on peak-to-mean, given base share, at base (6bb821dc18) and after the per-home kettle factor (CV 0.55):

| population seed | base | after | move |
|---|---|---|---|
| 17 (the control's) | 0.346 | 0.440 | +0.094 |
| 18 | 0.399 | 0.518 | +0.119 |
| 19 | 0.360 | 0.414 | +0.054 |
| 23 | 0.362 | 0.478 | +0.116 |

**Prediction, refuted.** Before the seed sweep, I predicted the base would span 0.2–0.5, so that the bound
sat in draw noise. It does not: base is a steady 0.35–0.40, and the change raises it on every seed. The
first hypothesis was also refuted: that the home's kettle factor itself is the common cause. Its r with the
null is −0.07 and with peak-to-mean +0.05, and partialling on log factor as well moves 0.440 to 0.447.

**What is not known.** Whether real homes show this. No real home's L1.1n ratio has been read (the L1.1n
block says so), so whether a peaky home has a rougher mean profile in LCL is not established. A plausible
mechanism is composition, not the factor's size: what share of a home's active energy is kettle bumps. That is
not tested. The count draw also reshuffles the day's substream when a home boils more, so energy and RNG moved
together here, as in the microwave's change on 2026-10-09.

**Done in the landing commit.** The guard is a strict xfail carrying this table, so it reds if the property
comes back. The raw r stays pinned (+0.608).

**Next.** (1) Read the partial r on real LCL homes, which settles whether the world is wrong or the mint's
"refutation" was a feature of a too-alike world. (2) If it is the world, test the composition mechanism by
holding the kettle factor and varying the kettle's share. Nothing here moves a world parameter.
