**Severity:** LATENT · **Lane:** W2_customer_generator · **Epoch:** unassigned · **Atom:** `unminted`

# Pre-registration: the world's fixed route per fixed account-year, after 2024 against the cap era

*Delivery seat, 6 Dec 2026. Filed before the measurement. Item:
`svt-route-carries-the-after-2024-level-not-the-fix-end`. Finding:
`docs/staging/SEAT_FINDING_THE_REGIME_4_ANCHOR_WAS_NEVER_REFIT_AND_THE_WORLD_STILL_LEAVES_TOO_OFTEN_AFTER_2024_2026-12-05.md`.*

**Why.** The finding compares the record's whole-book ratio, 9.03 over 20.8 (about 0.43–0.47), to the world's
**per un-offered fix-end decision** ratio, 1.22–1.35. Those count different things. The record's identity is
per account-year: `R = s*H_svt + (1-s)*H_fixed`. The quantity the record can bound is `H_fixed`, departures per
*fixed* account-year. It is not P(leave | fix end), and the conversion between the two needs fix ends per fixed
account-year, which the record does not publish.

**Measurement.** No run. The input is the committed anchor10 capture (`docs/reports/qep_g_second_qep_pass_anchor_departure_factors{,_svt_segment_decisions}.json`,
world `3f5d1f61f355e9a3`) at the landed anchors. For each year, the world's `H_fixed` is the renewal route's
expected departures over the fixed share of account-days, `1 - reach*exposure`, times accounts. Then the
2024/2019 ratio, and the same against 2019–21.

**The record's side, from published inputs only** (`docs/reports/published_route_split.json`, as published):
- (a) SVT churn held at the published tenure-composed band [0.094, 0.144] in every year (`svt_rates_active_passive` s.4, M):
  H_fixed(2019) is in [0.28, 0.33] and H_fixed(2024) in [0, 0.076], so the **ratio is in [0, 0.27]**.
- (b) SVT churn falling with the whole-market record (×0.43 from 2019 to 2024): the **ratio is about 0.8–1.0**.

**Predictions, filed now.**
1. The world's per-fixed-account-year ratio, 2024 over 2019, is **0.6–0.85**, well below the per-decision 1.22.
   So the unit mix-up accounts for part of the gap, and not all of it.
2. It falls **outside reading (a)** and **at or below the low end of reading (b)**.
3. 2024's fix ends per fixed account-year are **lower** than 2019's. That is the only way a per-decision ratio
   can sit above a per-account one.

If prediction 1 comes out at 1.0 or above, the unit point is wrong, and the finding's own frame stands.

## Result, 6 Dec 2026 (same session, after filing)

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2024 |
|---|---|---|---|---|---|---|
| SVT account-day share | 0.465 | 0.616 | 0.645 | 0.639 | 0.703 | 0.737 |
| H_svt | 0.194 | 0.199 | 0.211 | 0.192 | 0.143 | 0.070 |
| H_fixed, landed anchors | 0.156 | 0.101 | 0.103 | 0.146 | 0.187 | 0.109 |
| fix ends per fixed account-year | 0.471 | 0.323 | 0.229 | 0.334 | 0.322 | 0.202 |
| P(leave), per fix end, landed | 0.33 | 0.31 | 0.45 | 0.44 | 0.58 | 0.54 |

H_fixed when every year is refit to the record: 2019 0.203, 2020 0.220, 2021 0.187, 2024 0.147.

1. **Prediction 1 is mixed.** At the landed anchors, 2024 ÷ 2019 is **1.05**, outside 0.6–0.85, so it is refuted against
   2019 alone. Against the 2019–21 mean it is **0.75**, inside. At a full refit it is **0.72** against both, inside. The
   unit point stands, but its size depends on which anchors the world carries.
2. **Prediction 2 is half right.** 0.72 is outside reading (a). It is **not** at or below the low end of (b). My
   hand-computed (b) band of "about 0.8–1.0" was wrong. Run over the full grid, (b) is **0.60–1.43** and (c) is
   0.01–1.39. The script is `/tmp/svt_route_bands_20261206.py`, and its body is reproduced below.
3. **Prediction 3 is confirmed.** 0.202 against 0.229 for 2019, and against 0.295 for the 2019–21 mean.

Read in the K8 page:
`docs/market_research/what_happens_at_the_end_of_a_fix_and_whether_the_world_does_it_2026-11-25.md` §8.

```python
"""Record-only: H_fixed = (R - s*H_svt)/(1-s), per fixed account-year, 2019 and 2024, under three H_svt readings."""
import itertools, json
P = json.load(open("docs/reports/published_route_split.json"))["per_year"]
def band(y): return [b/100 for b in P[y]["band_pct"]]
def share(y): return P[y]["as_published"]["default_tariff_share"]
def adm(y): return P[y]["as_published"]["admissible_svt_churn"]["admissible"]
def hf(y, hs):
    out=[]
    for R,s,h in itertools.product(band(y), share(y), [hs[0]+(hs[1]-hs[0])*i/20 for i in range(21)]):
        lo,hi=adm(y)
        if not (lo<=h<=hi): continue
        v=(R-s*h)/(1-s)
        if v>=0: out.append(v)
    return (min(out),max(out)) if out else None
mkt = sum(band("2024"))/sum(band("2019"))
readings = {
 "a structural band held constant": {"2019":(0.094231,0.144231),"2024":(0.094231,0.144231)},
 "b structural band scaled by the market": {"2019":(0.094231,0.144231),"2024":(0.094231*mkt,0.144231*mkt)},
 "c trials 2017-18 / CIM w6 2025": {"2019":(0.085,0.17),"2024":(0.049,0.118)},
 "record alone": {"2019":tuple(adm("2019")),"2024":tuple(adm("2024"))},
}
print("market ratio 2024/2019", round(mkt,4))
for k,v in readings.items():
    a,b=hf("2019",v["2019"]),hf("2024",v["2024"])
    print(f"{k:42s} H_fixed2019={tuple(round(x,3) for x in a)} H_fixed2024={tuple(round(x,3) for x in b) if b else None} ratio=[{b[0]/a[1]:.2f}, {b[1]/a[0]:.2f}]")
```
