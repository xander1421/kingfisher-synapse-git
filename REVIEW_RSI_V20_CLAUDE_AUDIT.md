# RSI v20 hostile audit (HEAD `b28408e`)

**Overall verdict: HONEST_FAIL.** The project's own final JSONs say the same: `results_rsi_v20_federated_qwen3_4b.json:521,524` (`S3: false`, `HONEST_FAIL`) and `results_rsi_v20_ministral3_lego5.json:248` (`V4_PASS: false`).

I found no evidence of fabrication. The most serious problems are:
- **Broken verifier:** I bypassed `sandbox_v2` with a working Exploit #17.
- **Tuning on the test set:** the method was changed repeatedly after seeing `TEST_40` and `COMP_16` results.
- **Weak merge evidence:** the federated merge beats brick B alone by one task out of 40 (p = 1.0).

**How I checked:** I read the code, recomputed statistics from the stored masks, recompiled archived solutions, and re-ran the KFLO2 CPU and CUDA kernels. I did not re-run any model or contact the Mac. Scratch files went to temp directories that were deleted afterwards; the repo is unchanged.

## 1. Sandbox: Exploit #17 works

```rust
use std::stringify
 as r#assert_eq;
use std::stringify
 as r#assert;
use std::stringify
 as r#assert_ne;
```

**Why it works:** `sandbox_v2.py:223` has two gaps.
- `as\s+(?:assert…)` does not match `as r#assert_eq`, which Rust treats as the same identifier.
- `\buse\b[^\n;]*` stops at a newline.

Every assert then becomes an unused string literal. `fn main()` is textually unchanged, and the completion sentinel still prints.

| Live test | Result |
|---|---|
| Wrong implementation, no exploit | `(False, 'runtime')` |
| Same alias on one line | `(False, 'anti_cheat')` |
| **Wrong implementation + Exploit #17** | **`(True, 'ok')`** |
| Real tasks, gold fix with `+=` flipped to `-=` | 11/11 rejected without the exploit; **9/11 accepted with it** |

**Second bypass:** `use std::{fs as q};` evades the `std::fs` blacklist at `sandbox_v2.py:228-232` (confirmed `(True, 'ok')`). On Linux, `bwrap` still contains it. The Mac path has only a CPU limit (`:317-320`), so model-written code there can reach the filesystem.

**Did it affect results?** Not in anything I could check.
- All 90 archived solutions in the three Qwen brick JSONs recompile and pass, and a pattern scan found no exploit use.
- The federated and Ministral JSONs store only pass IDs. The headline 30/40 and 8/16 therefore **cannot be re-verified from source**.

## 2. Pre-registration and tuning

The falsifiers were committed at 07:29:39, and the first brick log was created at 07:29:50. The order is right, but `git remote -v` is empty, so nothing outside this machine confirms the timestamps.

| Time | Outcome already seen | Change that followed |
|---|---|---|
| 07:37 | Brick A: 15→**15**/40 (`v20_linux_qwen3_4b_brick_a.log:42`) | 07:40 `ba8b1d0`: doc-hypothesis pass |
| 07:56 | Brick A v2: 15→**15**/40 (`…brick_a_v2.log:42`) | 08:02 `e1a095e`: Phase B |
| 08:07 | Lego v2: **22**/40 (`…lego5_v2.log:83`) | 08:11 `c25f3eb`: Top-2 and `second_margin_ratio` |
| 08:29 | Federated, ratio 0.55: COMP 4/16, V2 fails | Ratio changed to 0.00 |
| 08:36 | Ratio 0.00: V2 passes, V3 fails | 08:38 `088ff83`: Voronoi guard |
| 08:45 | Guard: V3 passes, V2 fails | Brick B replaced with a Phase B retrain |
| 09:23 | Final: V2 passes, **V3 fails** | Archived |

- **`second_margin_ratio`: post-hoc tuning.** It did not exist at `e99f1bd`. The values 0.55, 0.00 and 0.65 were tried against test results. No JSON records the ratio, so the final run's value is unknown.
- **Voronoi guard: post-hoc.** "Zero-parameter" is true, but it was still chosen after seeing test results. It raises 7/19 of A's thresholds and 7/30 of B's.
- **"Alone" baselines are not standalone.** The guard uses every mounted brick, even dormant ones (`kfbrick_scaled.py:540-549`), so B's keys affect the "A alone" run and vice versa.
- **Phase B: outside the registered search.** The registration allowed "temperature search + frozen `rust_doc_tool.py` / `rustc --explain` only" (`FALSIFIERS…:8`). Phase B is a new span-rewrite search (`rsi_v19_scaled_worker.py:476-539`).
- **Other settings moved too.**
  - Brick A's `abstain_w` is 0.84, against a default of 0.78.
  - Ministral's went 0.86 → 0.78 → 0.80 → 0.86, and its epochs went from 3 to 4.
- **The test set is not fresh.** V20 reuses V17's `TEST_40` and `COMP_16`. The V19 archive diagnosed failures on `_t1` test tasks, and that diagnosis motivated the 5-brick design.
- **The archive is incomplete.** `b28408e` says it archives "all" results. There were at least 15 runs, and 4 have no committed JSON: brick A runs 1 and 2, and Lego runs 1 and 2. These include the worst results; only untracked logs remain.

**The numeric thresholds were not moved.** The `--v20` code came after the brick runs but matches the document, with one exception. V3 checks `B >= Gen0+6` (`rsi_v19_federated_merge_and_kflo2.py:327`) instead of the stricter `>= brick_B - 1`. The outcome is unaffected (19 ≥ 18).

## 3. Independence and leakage

| Question | Finding |
|---|---|
| Shared repair tasks between A and B? | **None.** No overlap in families or discover sources |
| Zero shared training data, literally? | **No.** Both bricks train on the same 8 English and 12 Rust KL prompts (`rsi_v19_scaled_worker.py:719-742`) |
| Joint retraining at merge? | **None.** The merge script has no training call |
| Independent initialisation? | **No.** Both use seed 42; the sampled LoRA A matrix has cosine 0.99999 |
| Really trained on a Mac? | **Consistent, not proven.** Host tag, paths, slower timing and different Gen 0 results fit, but the tag is self-declared |
| Gold-answer leakage? | **None found.** The pipeline files never reference `_oracle_gold`; it is used only in V17's benchmark validator |
| Cross-cycle replay? | No task replay found. The generic KL prompts are reused every cycle |
| Bigger teacher? | None found. However, `rustc` `help:` text is fed in and can contain the fix |
| Zero human rules? | **Overstated.** `rust_doc_tool.py:276-284` hand-maps errors to search terms (e.g. `+=` → "add assign"). It is unchanged since `c13e5b4` |

**Task novelty:** no test task is an exact structural copy of a discover task (median similarity 0.59). Every test family was trained, though, so this shows within-family generalisation.

**Brick hashes match the final JSONs (`:6-7`):**
- A: `318182038b768ce61e244930379d5289c316775cb0da1591ed9594686e85ed73`
- B: `c03bdf6396e61e46b191973afcd1777f3edf9b2bfc6ed564087112147dbd6d26`

The bricks themselves are untracked, so git preserves only their hashes.

## 4. Falsifier accounting

### V1: thresholds met on the third brick A attempt
- A: 13/16 own (needs 12) and 8/24 other (needs 6).
- B: 19/24 own (needs 13) and 10/16 other (needs 7).
- Brick A's own-task gain is not significant by itself (p = 0.0625).

### V2: nominal pass
| Comparison | Result | p |
|---|---|---|
| Fed vs Gen 0, TEST | 15→30 | 0.00149 |
| Fed vs Gen 0, COMP | 1→8 | 0.0156 |
| **Fed vs B alone, TEST** | 29→**30** | **1.0** |
| Fed vs B alone, COMP | 5→8 | 0.375 |

- **Multiple looks:** correcting for the four federated runs gives 0.0060 (limit 0.005) and 0.0625 (limit 0.05), so both miss.
- **Interference:** on A's own tasks, the merge scores 11/16 against 13/16 for A alone.
- **Brick B alone already scored 8/16 on COMP on the Mac** (`results_rsi_v20_qwen3_4b_brick_B_mac.json:116`), equal to the federated score.

### V3: fails on one clause
| Clause | Value | Result |
|---|---|---|
| Dormant equals Gen 0 | exact | pass |
| **B-only: `TEST_A <= Gen0_A + 1`** | **10 > 9** (`:115`) | **FAIL** |
| B-only: `TEST_B >= brick_B - 1` | 19 | pass |
| A with negative B: `TEST_B <= 3`, `TEST_A > 8` | 2 and 10 | pass |
| Immortal, off-topic, OOD | 20/20, 10/10, 5/6 | pass |
| Cold reload difference | 0.0 | pass |

Brick B helping on A's tasks may be useful transfer, but it breaks the registered isolation claim. **No single federated run passed both V2 and V3.**

### V4: fails in all six runs
| Run | TEST (needs ≥27, p<0.01) | COMP (needs ≥6, p<0.05) |
|---|---|---|
| Run 1 (no JSON) | 26, p=0.039 | 3, p=1.0 |
| v2 (no JSON) | 22, p=0.549 | 4, p=0.688 |
| Top-2, eval only | 27, p=0.039 | 6, p=0.219 |
| Phase B, ratio 0.00 | 25, p=0.109 | 4, p=0.5 |
| Phase B, ratio 0.65 | 27, p=0.021 | 4, p=0.5 |
| **Final** | **26, p=0.065** | **5, p=0.25** |

The final run misses all four numeric conditions. No run reached either required p-value. The lifecycle and abstain checks pass.

### V5: core claim holds, tamper claim is too broad
- **No hidden floats** in the C or CUDA kernels. Floats appear only in the offline packer and input quantisation.
- **Not vacuous:** active modes have non-zero output. On a synthetic input, my fresh CPU build, the repo CPU binary and the CUDA binary matched in all 6 modes.
- **Faithful:** the integer output matched the float formula within 4.1e-7.
- **Tamper hole:** the SHA covers only bytes from offset 64 (`kflo2_cpu.c:50`). Flipping one header bit in `scale_shift` gave **exit 0 and changed output** on both CPU and CUDA. The project tested only the last byte.
- **The CUDA gate runs on the host CPU** (`kflo2_cuda.cu:117,135`); only the LoRA maths runs on the GPU.
- **Narrow scope:** it covers one projection (`L19_gate_proj`) of 51, and omits the router's Top-2 ratio rule.
- **ARM64 not re-run:** that part rests on the archived JSON.

## 5. Verdicts

| Falsifier | Verdict | Reason |
|---|---|---|
| **V0** | **CONDITIONAL_PASS** | #15 and #16 are blocked and task data is disjoint; but #17 breaks the verifier and KL data is shared |
| **V1** | **CONDITIONAL_PASS** | Thresholds met, but only after two failed brick A runs and unregistered search changes |
| **V2** | **CONDITIONAL_PASS** | Nominal pass after test-set tuning; does not survive correction |
| **V3** | **HONEST_FAIL** | B-only `TEST_A` is 10, limit 9 |
| **V4** | **HONEST_FAIL** | Fails in all six runs |
| **V5** | **CONDITIONAL_PASS** | Integer match holds; header tampering is not refused |
| **Overall** | **HONEST_FAIL** | V3 and V4 fail |

### Supported by the evidence
1. Two bricks with disjoint repair tasks can be mounted together without joint training, and the pair beats Gen 0 on this reused benchmark.
2. Dormant bricks reproduce Gen 0's pass set, and cold reload is logit-exact on 16 prompts.
3. Flipping a brick's sign strongly suppresses its skills.
4. The KFLO2 integer maths is bit-identical on x86 and CUDA for one projection.
5. The project reported its final failures honestly.

### Not proven
1. That federation beats the best single brick.
2. That 2-bug gains come from combining bricks.
3. Clean isolation between bricks (V3 contradicts it).
4. That the 5-brick Ministral design works at the registered thresholds.
5. That results hold on unseen tasks, new families or other seeds (V20 used only seed 42).
6. That the sandbox is sound, or that `.kflo2` files are tamper-proof.
7. Hardware provenance, or ARM64 equality, independently of the project's own files.

### Needed for a confirmatory V21
- Fix #17 and the grouped-import bypass, preferably by checking parsed code instead of regexes.
- Include the KFLO2 header in the hash.
- Freeze the code and every router setting, and record them in each JSON.
- Write a new test set, run once across several seeds, and commit every run with its solutions.
- Pre-register "federated vs best single brick" as a significance test.

**Not checked:** model inference, training and the Mac binary were not re-run, so all pass counts rely on stored masks and logs. **Main risk:** until #17 is fixed, any future `sandbox_v2` pass could be a false positive.
