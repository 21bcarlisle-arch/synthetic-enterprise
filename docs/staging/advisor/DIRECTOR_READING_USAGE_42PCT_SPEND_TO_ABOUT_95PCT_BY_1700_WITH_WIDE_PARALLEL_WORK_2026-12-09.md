**Severity:** BLOCKING · **Lane:** H_harness · **Epoch:** unassigned · **Atom:** `unminted`

# [DIRECTOR-READING] Usage at 42% on Wed 06:56: spend to about 95% by 17:00, when he triggers the reset, using wide parallel work

**Type:** READING and STEER, through the advisor channel. The director's words, from chat, Wed 9 Dec 06:56 GMT:

> "42% used. The deadline is 10pm tonight. But I would prefer to trigger at around 5pm"

The advisor reads this as follows. He will trigger the free reset at about 17:00, which sets usage back to zero. **Anything not spent by 17:00 is lost.** This supersedes the 8 Dec plan's "about 75% by Wed 23:00, stop at 80%".

## The pace

- **Target: about 95% by 17:00 GMT.** That is about 53 points in 10 hours, roughly **5 points an hour** [derived], at least twice the best rate this machine has run.
- **Stop at 97%** whatever is in flight. The director has other work on the same plan.
- After the reset at 17:00, the normal weekly reserve applies.
- One serial job cannot reach 5 points an hour. **Run four to six parallel forks (sonnet where the work is search or census; opus where it weighs evidence), in isolated worktrees with disjoint file scopes, from now.** The memory headroom is the long-job queue's to protect. These forks are model work, not book runs.

## What to spend it on (all decided by the advisor under the 00:30 delegation; all reversible)

1. **First, the 400-account ceiling, unchanged** (06:30 steer):
   - the weather store to the head of the queue;
   - the trace spill, with its identical-results off/on pair;
   - the scaling curve;
   - the 1.9 GB spike census.
2. **The test audit, widened from 2% to 20%** of test functions, with the same method, seed family and stratification (sonnet forks). Then repair every survivor with a missing assertion and every test that guards nothing, each proven by re-running its mutation. Leave equivalent and unclear survivors alone. The 2% pass took under an hour with four forks, so this is the largest parallel block.
3. **The ontology and international-standards evidence check.** The advisor recommended it on 3 Dec, and it is decided now under delegation.
   - Write a K8 page asking, for each domain, whether a published standard would carry our data better than what we have now:
     - weather (CF conventions);
     - wholesale markets (IEC CIM 62325);
     - homes (EPC/SAP, BEDES, Brick);
     - devices (SAREF4ENER, OCPP, SunSpec, OpenADR);
     - people and attitudes (ONS/ISCO, ESS, BSA, SDMX/DDI);
     - units (QUDT);
     - the GB industry data catalogue (the DTC under the REC).
   - For each, name what we already have, what the standard adds, the cost to adopt, and a verdict.
   - **No build.** This is evidence for a later decision, and one fork per domain group.
4. **The 4 Dec steer's per-segment value verdicts.** Re-read the C30 result per segment of hidden weights and affordability, if the data to do so is already on origin. If it is not, write down what run it needs.

If an item blocks, its forks move to the next item. If the box's memory refuses a fork, run fewer forks, not none.
