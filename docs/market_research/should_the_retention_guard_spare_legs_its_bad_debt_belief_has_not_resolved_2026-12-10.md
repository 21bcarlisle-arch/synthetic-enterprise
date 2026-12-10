# Should the retention guard net bad debt only on legs the company has resolved out of the prior?

**Knowledge:** bad-debt-provisioning

**Written 2026-12-10** (K8) for the delivery-lane item
`decide-whether-retention-netting-should-spare-prior-only-legs`. The item follows from
`docs/staging/records/SEAT_RESULT_THE_RETENTION_GUARD_NETS_BAD_DEBT_ON_THE_VINTAGE_BELIEF_2026-12-10.md`.
That result found that `retention_nets_bad_debt` withdraws all 12 `worsening`-arrears verdicts, and also
18 `no_debt` verdicts. It asked whether to spare the legs where the belief is still the 2% prior.

## 0. The answer

1. **This is not a G9 question.** The director has made no ruling on `retention_nets_bad_debt`. It is a
   default-off field in `company/policy/decision_policy.py`, with no row in `decisions.jsonl` and none
   in canon. His one ruling nearby (2026-09-23) keeps payment method out of the renewal price. The
   variant does not touch that. Whatever is built here stays default-off, and the default stays
   decided on P5 as the 14 Nov prereg fixed.
2. **The design as phrased is rejected, on K2.** Netting "only on resolved legs" values an unresolved leg
   at zero bad debt. Zero is the one value we know is wrong: the published provision matrix charges
   every live receivable from its first day (§1). The measurement in §2 also shows the exemption
   would do the wrong thing in one case: it would re-offer to a `worsening`-arrears leg, because the
   company had not yet resolved that cell.
3. **The defect the 18 withdrawals point at is the prior's level, not the netting.** The 2% prior is a
   whole-book figure, and it is applied to every arrears state alike. Published practice prices a
   receivable that is not yet past due far below the whole book. The right next step is a prior per
   arrears state, sourced (§3, GAP). Seven of the 18 are not at the prior at all. Their belief is resolved, at
   1.1–2.1%, and that is the open (a)-versus-(b) question in the result. No exemption reaches them.

## 1. What the rules and published practice say

- **The provision matrix charges a live receivable from day one, and charges more as it ages.**
  Centrica's ARA 2025 Note 17 is the one published supplier cross-tab, and the company already holds
  its rows in `company/pricing/value_based_renewal.py`. A live balance in its first 30 days is
  provisioned at 0.0% if it is paid by direct debit, and 4.5% if it is pay-on-receipt. The rate rises
  with age, to 7.4% and 50.3% past 90 days. *"The rate of default increases once the balance is 30
  days past due and subsequently in 30-day increments"* (Note 17, 2018; read in
  `bad_debt_provisioning.md` §2.2). The rate for a household that is not past due is small. It is
  not zero across a book, and it is not the whole-book 2%.
- **IFRS 9 B5.5.17 and B5.5.35** (read in `bad_debt_provisioning.md` §2.1): a lifetime-loss estimate
  rests on historical loss rates adjusted for current conditions. No reading of it lets a lender
  value an exposure at zero expected loss because its own history is thin. The lender falls back on
  an external or portfolio rate.
- **The director's ruling of 2026-09-23** keeps payment method out of the renewal price. So a
  per-household DD or PoR row cannot be the prior. A book-level blend is a different matter: one rate
  for the `no_debt` state, the same for every household in it. A per-household row is ruled out; a
  book-level blend is not.

## 2. What our code does, measured on the graded pair

Read at `e24a5725d2`'s arms (`/var/tmp/retnet1114/off.json`, `net.json`). For each of the 32 verdicts
withdrawn by netting, *r\** is the bad-debt rate at which the guard's test flips:
(value − cost) / billed. The test is `retention_value_protected`, with `retention_weighs_engagement`
off in both arms. *r\** is below the leg's belief on all 32, so this reading reproduces every
withdrawal.

| Leg's belief | Arrears state | Withdrawn verdicts | *r\** of each |
|---|---|---:|---|
| exactly the 2% prior | `no_debt` | 11 | 0.0004, 0.0023, 0.0024, 0.0024, 0.0050, 0.0094, 0.0155, 0.0171, 0.0172, 0.0188, 0.0189 |
| exactly the 2% prior | `worsening` | 1 | 0.0074 (SYN-2016-529, 2017-11-21) |
| resolved, 0.26–2.06% | `no_debt` | 7 | 0.0007, 0.0022, 0.0024, 0.0032, 0.0070, 0.0108, 0.0170 |
| resolved, 1.6–3.7% | `in_arrears_steady` | 2 | 0.0064, 0.0126 |
| resolved, 10.6–23.6% | `worsening` | 11 | 0.025–0.113 |

What follows from this:
- **The exemption would spare 12 verdicts.** These are the 11 prior-only `no_debt` legs, and the one
  `worsening` leg that sits at the prior because the company had not yet resolved a `worsening` cell in
  2017. Valuing that household at zero expected loss is the error the netting exists to prevent.
- **Five of the 11 prior-only `no_debt` legs are break-even at any credible rate.** Their *r\** is 0.5%
  or less, so their headroom is under £2.10 on bills of £326–£785. Four of the five are under £1. Any nonzero
  prior withdraws them, and none of them is a decision worth defending in either direction.
- **The seven resolved `no_debt` withdrawals are the larger lever, and the exemption does not touch
  them.** They read 0.26–2.06%, and the 22 Oct vintage table read 0.1–0.4% for this cell. Why the belief
  sits there is the result's open question: (a) posterior mass, or (b) a different book.

## 3. What is unknown (GAP)

- **GAP: a sourced bad-debt prior for a household not in arrears, as a share of a year's bill, that
  does not depend on payment method.** The candidate source is Centrica's live first-band rows (0.0%
  DD, 4.5% PoR, of the *balance*), blended at the book's method mix and converted from the balance to
  a year's bill. The conversion needs the in-course balance as a share of annual billing, and that is
  not held. The vintage table's 0.1–0.4% is our own book's measurement, not a published figure. It can
  check a sourced prior but cannot stand in for one.
- **GAP: the prior's weight.** `PRIOR_ACCOUNT_YEARS = 1.0` is a named simplification in
  `company/pricing/default_belief.py`. That is what explanation (a) depends on.

## 4. Which choices the design makes, and why

- **No exemption is built.** The item's question is answered no. Its reason is K2, and §2 measures it.
- **The successor is a prior per arrears state**, keyed on the arrears state the belief is already
  keyed on, and never on payment method. It waits on the first GAP in §3. Under K8 it is
  knowledge before build, so no constant is picked here.
- **The pre-registration for that arm is fixed now, before any rate is chosen**, because §2 makes it
  mechanical. Let *p₀* be the `no_debt` prior the source yields and *p_w* the `worsening` prior.
  Change only those, and run the same book and seed:
  - **Q1.** Of the 11 prior-only `no_debt` withdrawals, exactly those with *r\** < *p₀* stay
    withdrawn. That is a count fixed by the table above, ±1 for path divergence: for example, 4 at
    *p₀* = 0.3%, and 5 at *p₀* = 0.6%.
  - **Q2.** The prior-only `worsening` leg stays withdrawn if and only if *p_w* > 0.74%.
  - **Q3.** None of the 7 resolved `no_debt` withdrawals moves by more than path divergence. The
    prior's level enters a resolved cell only through one account-year of weight.
  - **Q4.** `total_net` is read at the 14 Nov prereg's P5 bar, and the default is decided only there.
  - *Refutation.* If Q3 fails, the prior's weight is carrying the resolved cells. Then (a) is the
    explanation, and `PRIOR_ACCOUNT_YEARS` is the next item ahead of the prior's level.
