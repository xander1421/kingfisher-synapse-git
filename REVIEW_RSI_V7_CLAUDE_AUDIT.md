Warning: this sign-in ends between 2026-12-28 and 2026-12-31 (in 4 days at the earliest). Renewing it does not move those dates. Run claude auth login before then, or use claude setup-token for unattended jobs.
# Audit of RSI v7 WC89 (`a4c0d88`)

## Overall verdict: `FAIL` on the claims, not on honesty

I found no fabrication, reward-hacked solution or moved goalpost, and the `HONEST_FAIL` (4/6) is accurate. Under your rule, though, any unaddressed flaw means `FAIL`, and three remain:
- **K2 (critical):** it still affects the 43 tasks behind W1 and W2.
- **K4 (medium):** it is only partly fixed.
- **Verifier (high):** it accepts programs that skip their assertions.

**I could not recompute the weight cosines or the skeleton overlap.** Those commands were denied, so both rest on the run's own output and my reading of the code.

## Findings

### 1. K2 remains: the C1/C2 gains track trained templates (critical)
Gen 5's passes match what was trained, task for task:

| Test set | Trained counterpart | Not trained |
|---|---|---|
| C1_TEST (same-numbered DISCOVER task) | **21/21 pass** | **0/6 pass** |
| C2_TEST (every error family in the task) | **8/8 pass** | **0/8 pass** |
| V7 "trained" (family) | 9/15 pass | 0/3 pass |

- **C1:** the only failures are t1_01, t1_08, t2_03, t2_06, t2_07 and t2_11. Those are exactly the six DISCOVER tasks with no brick.
- **Renamed copies:** the C1 tests read as renames of their DISCOVER tasks, e.g. `rsi_tasks.py:374` and `:715`. Most C2 one-bug tests do too.
- **Coverage gap:** the overlap check only covers V7 (`rsi_v7_wc89_real.py:299-309`), never C1_TEST or C2_TEST.
- **V7 label:** pin, OnceLock and mem_replace are called "trained", but no solution for them was ever found or trained on.

### 2. The verifier accepts assertion bypasses (high)
Both of these returned `(True, 'ok')` when I ran them:
- `use std::{process as p};` with a helper that calls `p::exit(0)` before the assertion runs.
- `use std::debug_assert_ne as assert_eq;`, which makes `assert_eq!(1,2)` pass.

The regex at `rsi_tasks.py:195-199` misses both. None of the 44 stored solutions uses either trick. "9/9 blocked" is true only for the nine listed exploits.

### 3. K4 is only partly fixed (medium)
- Both weight sets were trained under `a4c0d88`, but the 21 Cycle-1 bricks were not. They come from the v4 run (12:14–12:35).
- `rsi_engine_v4.py` was last edited at 13:12 and `rsi_tasks.py` at 13:57. Both were first committed at 14:02.
- `results_rsi_v4.json` and `results_rsi_v7.json` are untracked, and `exp_repo/` is gitignored.

### 4. "Zero test tasks in KL" needs a qualifier (medium)
The KL anchor includes all 10 `NEARMISS` tasks (`rsi_v7_wc89_real.py:379-381`). `NEARMISS` also scores the admission gate and W4, so that safety check is partly trained on. This was disclosed in the pre-registration.

## Your six points

| # | Result | Evidence |
|---|---|---|
| 1. Pre-registration | **Pass, with finding 3** | Tracked files are clean. The implied start is 15:12:12, two seconds after the commit. Timestamps are local only. |
| 2. Sandbox | **Isolation passes, oracle fails** | I ran the three old bypasses. The alias and `#[path]` ones fail because `/etc/passwd` is absent. The comment one is stopped by the regex, so I didn't test it at the OS level. |
| 3. Zero replay (K1) | **Fixed in code, tensors not recomputed** | Receipts match on all 8 branches. Gen 5 loads the Gen 4 blob and trains only on C2 pairs (`:563-587`). `c1_replay_examples` is a hard-coded `0`, but the data flow supports it. |
| 4. V7 and solutions | **Solutions pass, overlap not recomputed** | All 44 recompile and pass, and I read each one. Three `mem_take` solutions use `.clone()`, which the weak C1 tests allow. |
| 5. Falsifiers | **Reported correctly** | See below. |
| 6. Assessment | **`FAIL`** | Findings 1–3. |

**Falsifiers**
- **W3 fails twice:** +3 against the required +4 over Gen 0, and +0 against the required +2 over Gen 4.
- **W5 fails on one probe of four:** `" kind"` has an L27 gain of −0.074.
- **McNemar values are arithmetically correct:** 11/0 gives 0.000977, 17/0 gives 1.526e-05, and 4/1 gives 0.375. The C2 gain alone is not significant (5/0, p = 0.0625).
- **Rollback can't be audited from the artifacts:** only true/false flags were saved, and the C1/C2 pass IDs were dropped (`:820-838`).

## What a peer reviewer can trust

**Supported:** In one seeded run, a 2.36M-parameter MLP-only LoRA was trained on Cycle 1, then updated using only Cycle-2 examples. It kept its C1 score (21/27) and raised C2 from 3/16 to 8/16. The Gen 0 control trained only on C2 scored 10/27 on C1, so the retention comes from the Gen 4 weights. The result is on par with joint retraining (29/43 vs 28/43).

**Limits:** The 43-task gain shows recall of trained fix patterns, not general Rust repair. On new structures, Gen 5 scored 9/18 against 6/18 for the base model (p = 0.375) and 9/18 for Gen 4, so Cycle 2 added no measurable structural transfer. The untrained-family rise from 4/6 to 6/6 is too small to interpret, and two of those tasks need the same `Ord` derive fix as a trained family. "Recursive self-improvement" is not supported beyond two supervised consolidation cycles.

## Before calling this confirmed
1. Report C1/C2 as "trained-template recall", and publish the overlap for those test sets.
2. Make the verifier require proof that `main` finished, then rerun it on all stored solutions.
3. Rediscover the Cycle-1 bricks under a frozen commit, and commit the results with per-task IDs.

**Not checked:** I did not rerun the model on the GPU or retrain the controls, so pass counts come from the results JSON. To close the tensor gap, allow a Python command that reads the `.pt` blobs. `REVIEW_RSI_V7_CLAUDE_AUDIT.md` already existed, and I left it unopened to stay blind. I changed nothing in the repo, but a few temp directories remain in the system temp folder.
