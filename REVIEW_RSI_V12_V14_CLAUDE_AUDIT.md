Warning: this sign-in ends between 2026-12-28 and 2026-12-31 (in 3 days at the earliest). Renewing it does not move those dates. Run claude auth login before then, or use claude setup-token for unattended jobs.
# Hostile audit: RSI V12, V13, V14

**Bottom line:** I found no evidence of cheating, fabricated numbers, moved thresholds or reward-hacked solutions. All three `HONEST_FAIL` verdicts are correct. However, several headline interpretations don't survive the runs' own controls: EWC retention, cross-cycle composition, "beats Joint", and the L15 gate protecting OOD.

## 0. What I could not execute

This session's permission mode denied Python and compound shell commands. I had read-only git, `sha256sum`, file reads and search, so parts of your spec are **not done**:

| Requested check | Status |
|---|---|
| Commit order, thresholds, file hygiene | **Done** via git |
| SHA-256 of committed `.kfbrick` blobs | **Done**, 14/14 match |
| McNemar, retention, K1–K4 arithmetic | **Done by hand** from raw pass IDs |
| K0, K5–K7 | Logic read and recorded values checked; **not re-measured** |
| Read every final passing solution | **Done**; not recompiled |
| Recompute skeletons and overlap | **Not run**; code reviewed only |
| `cos_B` and Fisher mean from stored tensors | **Not run**; indirect evidence only |
| Live `verify_11_live_exploits()` | **Not run**; archived results and source only |

## 1. Pre-registration and git: clean, but only locally anchored

| Run | Pre-reg commit | Experiment repo Gen0 | Archive commit | Recorded wall time |
|---|---|---|---|---|
| V12 | `c319184` 11:10:32 | 11:10:42 | `40edb59` 12:47:17 | 5776.8 s |
| V13 | `ed966ca` 12:59:13 | 12:59:29 | `589839e` 14:42:06 | 6111.8 s |
| V14 | `25bf441` 14:58:12 | 14:58:30 | `903f38e` 16:28:19 | 5366.5 s |

- **Timing:** wall times fit the commit gaps to within a minute. Each run log records the matching pre-reg HEAD with `core_files_clean=True`.
- **Thresholds:** K1–K7 thresholds are identical from V10 to V14, and each falsifier file has exactly one commit. K0 only updates benchmark sizes and overlap counts.
- **Archives:** each `results_rsi_vN.json` is byte-identical to its archived copy.
- **Limitation:** there is no git remote, so all timestamps come from a local clock. "Before any forward pass" can't be proven.
- **Limitation:** V14 was pre-registered 16 minutes after V13 was archived. This is an adaptive series, with no correction for repeated attempts.

## 2. Virginity and leakage

**No direct leakage of TEST, COMP2BUG or OOD tasks found**
- Evaluation always passes `doc_excerpt=""` (`rsi_engine_v4.py:411-423`).
- L15 keys come only from solved DISCOVER prompts (`rsi_v14_kfbrick_real.py:406,492-494`).
- Calibration uses 8 English sentences plus 12 fixed Rust snippets (`rsi_v14_kfbrick_real.py:268-273`).

**Problems**
1. **"Virgin" only means "not string-identical".**
   - The "AST skeleton" is a regex token normaliser that drops `main` (`rsi_tasks_structural_ood.py:56-78`). One extra field makes a task "unique".
   - The same 20 families, f01–f20, recur in every version from V9 to V14. The same six OOD mechanisms recur too.
   - Example: V14 `cell_set_t1` is V13's with renamed identifiers, `*` for `+`, and an `active` flag (`rsi_tasks_v13_cycles123.py:531-543`, `rsi_tasks_v14_cycles123.py:539-551`).
2. **The doc tool was tuned to known misses.**
   - V13 discovery failed 3/3 on both `atomic_fetch_add` and `iter_copied_collect`.
   - V14 then added `+=` → "add add assign", `FromIterator<&` → "copies copy elements", and `E0614` → "set init initializing" (`rust_doc_tool.py:276-284`).
   - V14 disclosed this, and the tool is only used offline. But the docstring's "zero… task-specific keyword expansions" (`rust_doc_tool.py:3`) is no longer credible.
3. **NEARMISS is not independent of calibration.** Its missing-`Some` and `&str`→`String` bugs also appear in the gate's negative examples (`rsi_tasks_v9.py:1299,1302`; `rsi_tasks.py:698,704`). That weakens the 10/10 abstain result.
4. **"100% untouched" is wrong for K5.** IMMORTAL and NEARMISS are admission criteria in every cycle (`rsi_v10_kfbrick_real.py:201-210`), and both sets are fixed across versions.

## 3. Weight provenance

- **Hashes:** all 14 admitted blobs (V12: 5, V13: 5, V14: 4) match the JSON. V14's final blob is `9aaf281b…1234`.
- **Fisher:** every final blob contains a `fisher_diag` entry. File sizes fit 4,718,592 FP32 weights plus an FP16 Fisher.
- **Fisher mean:** V13 and V14 log 1.0 every cycle. V12 logs 0.70 rising to 3.15. I did not verify this from the tensors.
- **`cos_B`:** recorded values run from 0.892 to 0.961. I re-derived five from the logged norms and they agree to about 0.0005. That shows consistency, not independent proof.
- **Zero replay:** true for training pairs. However, each brick stores one 2048-d L15 key per solved DISCOVER prompt, so per-example memory grows (49 keys by V12 C5).

## 4. Solutions and sandbox

- **Solutions:** I read all 90: 28+1+4 (V12), 24+1+3 (V13) and 23+2+4 (V14). I found no hardcoded answers, weakened assertions, `exit` calls or macro tricks.
- **Unidiomatic but valid:** V13 `oncelock_t2` and `comp_04` use eager `slot.set(...)` with the result ignored. The tests can't detect the lost laziness.
- **Exploits:** the archives show 11/11 blocked in each run.
- **Probable 12th exploit (from source, not tested):**
  - The sentinel is a string literal inside the binary (`rsi_tasks.py:205-209`), and that binary is mounted readable at `/prog` (`:314-316`).
  - The filter misses grouped imports such as `use std::{fs as f}`, as the suite's own probes show (`rsi_v8_5cycle_real.py:89-90`).
  - A program could read `/prog`, print the sentinel and exit before the assertions. No archived passing solution does this.

## 5. Recomputed statistics

| | V12 | V13 | V14 |
|---|---|---|---|
| Gen0 → final | 14 → 28 | 15 → 24 | 13 → 23 |
| Gained / lost, p | 15/1, 0.000519 | 10/1, 0.01172 | 11/1, 0.00635 |
| COMP2BUG lift | +1 | +1 | +2 (p = 0.5) |
| **K2** | **FAIL** (COMP) | **FAIL** (lift, p, COMP) | **FAIL** (p ≥ 0.005) |
| Final vs no-history control, C1–C4 | 24 vs 14 | 22 vs 8 | 22 vs 19 |
| Gained / lost, p | 11/1, 0.00635 | 16/2, 0.00131 | 7/4, 0.549 |
| Average retention | 0.902 | 0.917 | 0.944 |
| **K3** | PASS | PASS | **FAIL** |
| K4 vs Joint | 28/27 PASS | 24/22 PASS | 23/25 PASS |
| K1 admitted cycles | 5 PASS | 5 PASS | 4 PASS |
| K0, K5, K6, K7 (as recorded) | PASS | PASS | PASS |

The totals of 7/8, 7/8 and 6/8 are correct. V14's commit message advertises "+10/40 & +2/8 COMP achieved" without saying that K2 failed on its p-value.

**Weak or vacuous gates**
- **K7:** the probe collector keeps only probes that already meet K7's conditions (`rsi_v10_kfbrick_real.py:381`). The gate then re-checks them, so it only tests that one probe exists. "Semantic" tokens include `" {\n"` and `")]\n"`.
- **K6 dormant:** `sign=0` returns the unmodified output (`kfbrick_engine.py:92-94,119`), so matching Gen0 is guaranteed by construction.
- **K6 negative memory:** the inverted brick scores 0–1/40, far below Gen0. That shows broken outputs, not targeted suppression.
- **K0 human check:** `human_authored: False` is a hardcoded literal (`rsi_engine_v4.py:732`).

## 6. Classification

### (a) Verified accomplishments
- Small zero-replay adapters raised one-shot repair by 9–14 tasks out of 40 on recurring bug families. V12's result is strong (p = 0.0005).
- Weight provenance is good, and failures were archived as failures.

### (b) Honest failures
- K2 failed in all three runs, and K3 failed in V14.
- V14's C5 solved 3/12 discovery tasks, below the minimum of 4, so it never trained. `f64_total_cmp_sort` went 0/9 across the three runs.

### (c) Methodological flaws, most serious first
1. **There is no EWC ablation.** No control trains sequentially with EWC off, so retention can't be credited to EWC. V13's stiffer penalty targeted C1 forgetting, yet C1 fell from 6 to 4 after C2 in all three runs.
2. **The retention metric hides forgetting.**
   - It counts tasks Gen0 already solved. In V12 and V13, the final C1 passes are exactly Gen0's four, so **all of C1's learned gain was lost** while the metric reports 0.67.
   - Measured on gains over Gen0, capped at 1, average retention is about 0.67, 0.75 and 0.83. This is my metric, not a pre-registered one.
3. **Composition is not shown.** The no-history control matches the final brick's COMP2BUG count every time: 1=1, 1=1, 2=2. In V12 it solves the same task.
4. **The K3 control is unstable.**
   - It scores 14, 8 and 19 out of 32. V13's control is worse than Gen0 (14), which inflates the margin.
   - In V14, "C5Only" was actually trained on C4 (`rsi_v14_kfbrick_real.py:670-678`), so it was tested partly on its own cycle. On C1–C3 alone the final brick wins 7/0 (p = 0.016, post hoc).
5. **V14 shows lost plasticity.** The fresh C4-only adapter gets 8/8 on C4, while the continual brick gets 4/8. The C4 sleep added nothing to the TEST total (23 → 23).
6. **"Beats Joint" is noise.** Discordant pairs are 3/2, 3/1 and 1/3, none significant. Joint is also ungated, with one configuration and one seed.
7. **The gate shows no TEST benefit.** Gated and ungated TEST passes are identical in every run. V14's pre-registration cites V13's OOD result (3 vs 2) as causal but omits V12's opposite result (4 vs 5). The gate fires on 4–5 of 6 OOD tasks.
8. **V14 changed COMP2BUG** to show both compiler errors at once. This was disclosed, but its +2 can't be compared with V12 or V13.

### (d) Kill flaws
- **For data integrity:** none found, subject to the unexecuted checks in section 0.
- **For claims:** "EWC causes retention" and "cross-cycle composition" should be withdrawn until tested. "Beats Joint" should become "not distinguishable from Joint".

**Minimum next experiment:** add an EWC-off sequential control, no-history controls for every cycle, at least 3 seeds, new bug families, and a gain-based retention metric.

---
**Skipped:** skeleton recomputation, tensor-level `cos_B` and Fisher checks, and the live exploit run. Allow Python in this session and I can finish them.
**Main risk:** the `/prog` sentinel bypass is unproven but plausible, so test it before the next run.
