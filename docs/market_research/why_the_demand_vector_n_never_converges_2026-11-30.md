**Knowledge:** how-many-synthetic-households

# Why the demand-vector N never converges: it is the yardstick (2026-11-30)

*Delivery seat, 30 Nov 2026. This answers the director's ruling of 29 Nov 19:08
(`docs/staging/advisor/done/DIRECTOR_RULING_KEEP_THE_N_RUN_PARKED_BUT_WORK_OUT_WHY_IT_NEVER_CONVERGES_2026-11-29.md`).
It was worked out by reading the code and re-reading the saved curves (`/var/tmp/dvn/*.json`,
`/var/tmp/dvn480/s*.json`), plus one synthetic probe of the weight fit that took seconds on random
data. No population was generated for it, and no N run was made.*

## The answer

**Most likely cause: the yardstick.** It is not the generator, and it is not the reference. The
number reported as N counts the k-means candidates offered to a weight fit. It does not count the
cases that carry the distribution. Two properties of the instrument make that count drift upward
as the reference grows, and the drift has no limit.

1. **The fit can give weight to at most 2,281 cases per stratum, whatever k is.**
   `fit_weights` solves non-negative least squares (NNLS) with 60 quantile cuts on each of 6 axes
   and 32 fit directions, plus a sum-to-one row: 60 × 38 + 1 = **2,281 rows per stratum**. An NNLS
   solution has at most as many positive weights as its rows. So across the four strata (fuel ×
   DD), **at most about 9,100 cases ever carry weight**. The 480k Ns are 15,030 to 25,028. So at
   least 6,000 to 16,000 of the "households" in N carry zero weight. Past the cap, raising k adds
   no cases to the sample. It only changes which candidates the fit chooses from.
2. **The design is drawn from the same reference it is scored against.** That in-sample help
   fades as the reference grows, and it fades in the **smallest stratum** (gas code 2, not DD,
   5.35%), not in the total. The 25 Oct account computed it on the total and predicted the rise
   would be "over by 120k". At 20k that stratum holds 1,053 households, so a 6,800-case design
   nearly re-lists it. At 480k it holds about 25,700, and the same design is genuinely out of
   sample. The worst KS is the maximum over strata, so the smallest stratum sets it.

Together these mean that at large P the sample behaves like a random sample of capped effective
size. Its worst KS over about 280 tests (4 strata × (6 marginals + 64 directions)) then sits at
about the tolerance itself. Whether a rung passes becomes a lottery on the k-means draw. A larger
reference keeps more of the lottery's misses, so the first rung that passes keeps rising.

## The evidence

**From the saved curves.** These are the grades' own outputs, re-read, not re-run.

| Reference | Fitted slope of log worst-KS on log k (k ≥ 2,300) | Steps where worst-KS ROSE as k grew (k ≥ 2,000) |
|---|---|---|
| 20,000 | −0.90 | 1 of 18 |
| 120,000 | −0.60 | 5 of 22 |
| 480,000 | −0.47 | 6 of 40 |

- **The slope flattens toward −0.5 as P grows.** −0.5 is a random sample's rate (KS ∝ 1/√n).
  At 20k the design improves almost as 1/k, which is a quantiser re-listing its own reference. At
  480k it improves at a random sample's rate. That is the in-sample help fading, exactly as (2)
  predicts.
- **On a −0.5 slope, N goes as (C/tolerance)².** The worst KS on the fixed 6.8k rung rose from
  0.0599 to 0.0639 to 0.0722 (120k, 240k, 480k). That alone predicts a ratio of
  (0.0722/0.0599)² ≈ 1.45. The observed ratio of median rungs, 19,500 over 11,500, is 1.70.
- **Near the bar the curve is a noisy plateau, not a descent.** Seed 0 at 480k reads 0.0595,
  0.0579, 0.0573 at 8.8k, 11.5k and 15k, then 0.0492. Seed 4 reads 0.0572 at 6.8k, then 0.0725 at
  8.8k. The design is re-clustered from scratch at every rung (`KMeans(n_init=1)`), so the first
  rung under 0.05 is a first-passage time, not a size. That is the 15k-to-25k spread at 480k.

**From the synthetic probe** (the script is in the appendix: the same fit and test on 6-D random
data, random candidates in place of medoids). The predictions were written before it returned
(11:43:13Z, after the probe started and before any of its output was read):

| P (stratum reference) | k offered | Carrying weight | Effective size | Worst KS |
|---|---|---|---|---|
| 2,000 | 1,000 | 891 | 665 | 0.0251 |
| 8,000 | 1,000 | 808 | 570 | 0.0336 |
| 8,000 | 2,000 | 1,453 | 981 | 0.0243 |
| 8,000 | 4,000 | 2,275 | 1,421 | 0.0195 |
| 8,000 | 7,000 | 2,254 | 1,212 | 0.0232 |
| 25,000 | 1,000 | 772 | 549 | 0.0427 |
| 25,000 | 2,000 | 1,404 | 944 | 0.0283 |
| 25,000 | 4,000 | 2,180 | 1,443 | 0.0251 |
| 25,000 | 7,000 | 2,254 | 1,209 | 0.0251 |

- **P1, carrying weight equals the 2,281 rows for every k above 2,281 (~95%): MISSED as worded,
  and the bound held.** Every row past the cap carried 2,180 to 2,275 weights, at or below 2,281
  and never above. The bound is the property. "Equals" was the wrong prediction.
- **P2, at P = 25,000 the worst KS at k = 4,000 and 7,000 is no more than 0.005 below k = 2,000
  (~70%): HELD.** It was 0.0283, then 0.0251 and 0.0251. Offering 3,000 more candidates bought
  nothing.
- **P3, at k = 1,000 the worst KS rises with P from 2,000 to 25,000 (~80%): HELD.** It was
  0.0251, then 0.0336, then 0.0427. This is the in-sample help fading at a fixed design size.

**Where it lands:** past the cap, more candidates do not lower the worst KS (P = 8,000 even rose, from 0.0195
to 0.0232, as the effective size fell from 1,421 to 1,212). A fixed design scores worse as its own
reference grows. **Limit of the probe:** its candidates are random, not k-means medoids, and its
data are Gaussian-like, not the generator's. It shows the mechanism exists and has the right sign
and size. It does not measure the real instrument's carrying count, which the saved curves did not
keep.

## The other two causes the ruling asked about

- **The generator missing structure is real, but it cannot cause growth with P.** The vector is
  blind to `half_hourly_electricity_shape` and `seasonal_gas_shape`, and `peak_window_share` is
  close to an elderly/not-elderly switch. That makes today's N a floor for the full vector. But the
  generator is fixed across the four references: a finite joint of stock combinations × weather
  cells × NEED meter pools. A bigger draw of a fixed distribution brings no new structure, and its
  empirical CDF moves by about 1.36/√P (0.010 at 20k, 0.002 at 480k), far inside a 0.05 bar. Added
  shape axes will raise N; they do not explain why N rises with P.
- **The reference is not inflating distinctness.** Duplicates exist: households share a NEED
  meter reading within a combination's pool. But ties do not raise a KS distance. The four strata
  are the "mixed populations", and they matter only through (2): the smallest one sets the worst
  KS. The real confound is that each size is a fresh generation. That is the 27 Nov record's cause
  (ii), and it adds noise, not drift.

## Against the literature

Published load-profile clustering settles on tens of archetypes. Elexon's settlement uses 8
profile classes. Smart-meter clustering studies of Irish and UK households commonly report about
10 clusters (McLoughlin, Duffy and Conlon 2015; Haben, Singleton and Grindrod 2016; both recalled,
**not re-fetched this turn**). Those counts answer a different question: shape archetypes chosen
by a cluster-validity index. Ours asks for a sup-norm 0.05 match on every one of about 280
projections in every stratum. The gap of two to three orders of magnitude is the clue the ruling
anticipated. Our number measures how hard the yardstick is, not how many kinds of household there
are. Even so, a random proportional sample sized to pass about 280 KS tests at 5% family-wise
error needs about (2.16/0.05)² ≈ 1,900 households in the smallest stratum, so about 35,000 in
total. A design that "needs" 19,500 is doing less than a factor of two better than random. That is
the director's own tell from the 7 Sep canon: the weighting is doing little work.

## What would make N converge

Each change is one variable, and only the first needs no machine time:

1. **Report the carrying count and the effective sample size (1/Σw²) next to N, and call it the
   N.** Every ladder already computes `carrying_weight`. The saved curves dropped it. This is a
   change to what is published, and it does not touch the director's tolerance.
2. **Fit on what is tested.** Either make the fit's constraints cover the test (more cuts, or the
   test directions with a separate held-out set to score on), or replace NNLS with a fit whose
   support is not capped by its row count, such as entropy-balancing or raking weights. With the
   cap gone, ESS grows with k and the curve can keep falling.
3. **Choose out of sample.** Draw the candidates from a second population draw, not from the
   reference itself. That removes the in-sample help that makes small-P N look small, so the
   ladder measures one thing at every P.
4. **Make the ladder nested and deterministic.** Use one k-means run with the cases added in
   order, or `n_init` > 1, so the worst KS is monotone in k and N is a size, not a first-passage
   time.

**Prediction, filed before any of these is run:** with (1) to (4), N against 120k and against 480k
agree within one rung, and the carrying count lands near or below 9,000 (about 60%). If they do
not agree, the generator's tails are the next suspect, because a fixed distribution then still
demands more at larger P.

**No run is launched.** W2_29 stays parked, as ruled. Its block reason was the two missing shape
axes, and it now also names this: the instrument must be corrected before any N is worth measuring.

## Appendix: the probe, as run

```python
import numpy as np, time
from scipy.optimize import nnls
def wks(x,w,ref_sorted):
    o=np.argsort(x); x=x[o]; c=np.cumsum(w[o])/w.sum()
    g=np.concatenate([x,ref_sorted]); i=np.searchsorted(x,g,'right')-1
    s=np.where(i>=0,c[np.clip(i,0,len(x)-1)],0.); r=np.searchsorted(ref_sorted,g,'right')/len(ref_sorted)
    return np.abs(s-r).max()
def run(P,k,seed=0,grid=60,fit=32,test=64):
    rng=np.random.default_rng(seed)
    X=np.column_stack([rng.lognormal(0,.6,P),rng.normal(size=P),rng.gamma(2,1,P),rng.normal(size=P),rng.lognormal(0,.3,P),rng.normal(size=P)])
    X=(X-X.mean(0))/X.std(0)
    ch=rng.choice(P,k,replace=False)
    fd=rng.normal(size=(fit,6)); fd/=np.linalg.norm(fd,axis=1,keepdims=True)
    td=np.random.default_rng(12345).normal(size=(test,6)); td/=np.linalg.norm(td,axis=1,keepdims=True)
    rows=[];t=[]
    for v in [X[:,j] for j in range(6)]+[X@u for u in fd]:
        for cut in np.quantile(v,np.linspace(.02,.98,grid)):
            rows.append((v[ch]<=cut).astype(float)); t.append((v<=cut).mean())
    A=np.vstack(rows+[np.ones(k)*100]); b=np.append(t,100)
    w,_=nnls(A,b,maxiter=20*k)
    nz=int((w>1e-9).sum()); ess=w.sum()**2/(w**2).sum()
    worst=max(wks(v[ch],w,np.sort(v)) for v in [X[:,j] for j in range(6)]+[X@u for u in td])
    return A.shape[0],nz,round(ess),round(worst,4)
import sys
for P in (2000,8000,25000):
    for k in (1000,2000,4000,7000):
        if k>=P: continue
        t0=time.time(); r=run(P,k)
        print(f"P={P} k={k} rows={r[0]} carrying={r[1]} ESS={r[2]} worstKS={r[3]} ({time.time()-t0:.0f}s)",flush=True)
```
