**Severity:** RECORDED · **Lane:** W2_customer_generator · **Epoch:** 3 · **Atom:** `W2_30_per_household_half_hourly_electricity_and_seasonal_gas_shape`

# N17: the flat year-on-year electricity use is the world's, not the bill's (2026-12-01)

Direction: `n17-is-the-flat-year-on-year-use-the-worlds-or-the-bills`. Triage row:
`metered-electricity-barely-moves-year-to-year` (`docs/direction/wrong_triage.yaml`).

## What each leg counts

Book `docs/reports/run_output_372beda92f_20261130T131841Z.json` (published in c8a455f9d).
Electricity only (gas `…g` ids excluded); accounts with at least 24 monthly rows in
`meter_read_log`: **325**. A "change" is |kWh(month) / kWh(same month a year earlier) − 1|.

- (a) **world**: `meter_read_log.true_consumption_kwh`, every month.
- (b) **reads received**: the same field on rows with `status == "actual"` only (an actual read
  reports the true period use, so this is the world leg seen through the read cadence).
- (c) **billed**: `bills.total_consumption_kwh` on electricity bills, split by `billing_basis`.

NEED's 14.7% (and the practitioner doc's "median |Δ| 14%") is a change in a household's
**annual** consumption, so the last column — calendar-year sums over complete years — is the
like-for-like comparison. Same-month changes carry month-shape noise and are reported beside it.

## The table

| leg | same-month, pooled median (n changes) | same-month, per-account median (accounts) | full calendar-year sums (n year-pairs) |
|---|---|---|---|
| (a) world true consumption | 5.0% (15,189) | 4.6% (325) | **1.6% (959)** |
| (b) actual reads received | 5.4% (3,087) | 5.0% (249) | 2.8% (89) |
| (c) billed kWh, all bills | 4.8% (12,903) | 4.5% (278) | 2.7% (813) |
| (c1) billed, actual basis | 5.0% (2,601) | 4.8% (210) | 2.4% (71) |
| (c2) billed, estimated basis | 2.8% (6,756) | 2.7% (221) | 0.0% (7 — too few to read) |
| **NEED** | | | **14.7%** |

Side reads: an estimated bill's kWh against the world's true kWh for the same month, median
|error| 11.9% (n 10,651) — the estimate is not a copy of the truth. Estimated bill against the
same month last year on any basis: 3.7% (n 8,505).

## Which leg collapses first

**(a).** The world's own annual consumption moves 1.6% a year at the median, against NEED's
14.7% — within a factor of ~1.5 of the published 1.1%, and an order of magnitude below NEED. The
read leg (b) and the billed leg (c) are no flatter than the world on the annual comparison (2.4–2.8%,
small n); they are slightly *more* variable, because they inherit estimation error on top.

The estimated-basis bills are flatter month-on-month (2.8% vs the world's 5.0%), which is the
expected shape of a profile-based estimate, not a defect hiding the headline: it cannot produce a
flat *world* leg, and the world leg is where the flatness already is.

## Verdict

The defect is the world's. Nothing company-side is owed: no D_billing_metering finding is filed.
The triage row is re-stated as world-held under W2_30. What the world lacks is a per-household
year-to-year term (occupancy, appliance and behaviour drift, not only weather): a household's
annual electricity today is near-deterministic once drawn.

## What I could not reproduce

The published "1.1% median same-month change" is not reproduced on this book: same-month I read
5.0%, annual 1.6%. The class was first named by the eighth cold read
(8a721383b6) on an earlier book, b3ce2a4e73, not on this one; no code in the tree regenerates it,
so I cannot say whether the gap to 5.0% is the book or a different denominator. The verdict does not depend on it — every reading of (a) is far below 14.7% — but the
headline figure's definition is unowned and should be re-stated as the annual 1.6% when next
published.

## The read, to re-run on the next book

`python3 -I legs.py <book.json>` from the repo root:

```python
import json, statistics as st, sys
from collections import defaultdict
d=json.load(open(sys.argv[1]))
bills={(b['customer_id'],b['period_end']):b for b in d['bills'] if b.get('commodity')=='electricity' and b.get('document','bill')=='bill'}
reads=[r for r in d['meter_read_log'] if not r['customer_id'].endswith('g')]
# series per customer keyed by YYYY-MM of period_end
true_s=defaultdict(dict); act_s=defaultdict(dict); bill_a=defaultdict(dict); bill_e=defaultdict(dict); bill_all=defaultdict(dict); status=defaultdict(dict)
for r in reads:
    c=r['customer_id']; ym=r['period_end'][:7]
    if r['true_consumption_kwh'] is not None: true_s[c][ym]=r['true_consumption_kwh']
    status[c][ym]=r['status']
    if r['status']=='actual' and r['true_consumption_kwh'] is not None: act_s[c][ym]=r['true_consumption_kwh']
for (c,pe),b in bills.items():
    ym=pe[:7]; k=b['total_consumption_kwh']; bill_all[c][ym]=k
    (bill_a if b.get('billing_basis')=='actual' else bill_e)[c][ym]=k
elig={c for c,s in true_s.items() if len(s)>=24}
def prev(ym):
    y,m=ym.split('-'); return f"{int(y)-1}-{m}"
def leg(series, cur_filter=None):
    pooled=[]; per_acct=[]
    for c in elig:
        s=series.get(c,{}); ch=[]
        for ym,v in s.items():
            p=prev(ym)
            if p in s and s[p]>0:
                ch.append(abs(v/s[p]-1))
        if ch: per_acct.append(st.median(ch)); pooled+=ch
    return (st.median(pooled) if pooled else None,len(pooled),st.median(per_acct) if per_acct else None,len(per_acct))
def leg_pair(sa, sb):  # change where current month in sa, prior month in sb (any basis)
    pooled=[]
    for c in elig:
        a=sa.get(c,{}); b=sb.get(c,{})
        for ym,v in a.items():
            p=prev(ym)
            if p in b and b[p]>0: pooled.append(abs(v/b[p]-1))
    return (st.median(pooled) if pooled else None,len(pooled))
def annual(series):
    ch=[]
    for c in elig:
        s=series.get(c,{}); yrs=defaultdict(list)
        for ym,v in s.items(): yrs[ym[:4]].append(v)
        full={y:sum(v) for y,v in yrs.items() if len(v)==12}
        for y in full:
            p=str(int(y)-1)
            if p in full and full[p]>0: ch.append(abs(full[y]/full[p]-1))
    return (st.median(ch) if ch else None,len(ch))
f=lambda x: f"{100*x:.1f}%" if x is not None else "n/a"
print("eligible electricity accounts (>=24 months of reads):",len(elig))
rows=[("(a) world true consumption, all months",true_s),("(b) meter reads received, actual only",act_s),("(c) billed kWh, all bills",bill_all),("(c1) billed kWh, actual-basis bills",bill_a),("(c2) billed kWh, estimated-basis bills",bill_e)]
for name,s in rows:
    p,n,pa,na=leg(s); ap,an=annual(s)
    print(f"{name:45s} pooled median {f(p):>6} n={n:6d} | per-account median {f(pa):>6} accts={na:4d} | full-calendar-year sums {f(ap):>6} n={an}")
p,n=leg_pair(bill_e,bill_all); print(f"{'(c2x) estimated bill vs same month LY any basis':45s} pooled median {f(p):>6} n={n}")
# estimated bills: how close to true?
errs=[abs(bill_e[c][ym]/true_s[c][ym]-1) for c in elig for ym in bill_e.get(c,{}) if ym in true_s[c] and true_s[c][ym]>0]
print("estimated bill vs true kWh same month: median |err|",f(st.median(errs)),"n",len(errs))
from collections import Counter
print("basis counts", Counter(b.get('billing_basis') for b in bills.values()))
```
