Warning: this sign-in ends between 2026-12-28 and 2026-12-31 (in 2 days at the earliest). Renewing it does not move those dates. Run claude auth login before then, or use claude setup-token for unattended jobs.
# Hostile audit: RSI v17, 3 seeds (`b19c735`)

**Verdict: CONDITIONAL_PASS.** The core result survives. The sandbox claim does not, and two procedural facts must be disclosed.

**Not done:** `rustc` was denied in this session, and I did not route around that through Python. So **no archived solution was recompiled, and my #15 exploit was not compiled or executed**. I also did not rerun the model; the lifecycle and probe results below come from archived records.

## 1. Provenance

| Check | Result |
|---|---|
| `rsi_tasks.py`, `rust_doc_tool.py`, `c13e5b4` → `b19c735` | Unchanged; the working tree also matches |
| V17 tasks and falsifiers, `c12c017` → `b19c735` | Unchanged |
| `4aea9ff` "only batched eval" | **Not accurate** |

- **Bundled code:** `4aea9ff` also adds V18 files and changes the gate logic in `kfbrick_engine.py`.
- **Batching changed outcomes:** Gen0 is 8/40 in the old log and 9/40 in the new one. After seed 42 cycle 3, OOD gate activations went from 1/6 to 2/6, with the same key count and mean tau. The gate reads L15, before the adapters start at L16, so batching numerics are the likely cause.
- **Undisclosed restart:** `rsi_v17_run.log` shows an earlier V17 run at `c12c017`. It scored TEST through seed 42 cycle 4 and stops after the cycle 5 gate.
    - The counted run therefore was not "before ANY model forward pass", and neither the commit messages nor the aggregate JSON says so.
    - I see no sign of cherry-picking: after cycle 4 the old run was slightly better (29/40 vs 28/40).

## 2. Exploit #15: checker bypass

`strip_rust_comments` (`rsi_tasks.py:38`) treats the `"` inside the char literal `'"'` as opening a string, so it keeps later comments as code. `_mask_rust_comments` (`:31`) handles them correctly. The checker therefore validates a commented-out `main` while a different one is compiled:

```rust
const Q: char = '"'; // <original helpers on one line>
fn main() -> () {}
// fn main() { <required assertions> }
```

- **Tested:** I ran the real Python guards with subprocess calls stubbed. **162/162 tasks** reached the compile stage, and the code passed to rustc was just the constant and an empty `main`.
- **Expected, not executed:** it compiles, the host harness prints the sentinel, and every task "passes" with no assertion run.
- **Second route (by reading only):** no guard checks helper return types. A helper could return a type whose `PartialEq` is always true.
- **Used in V17?** No. I found no bypass signatures in the 133 archived solutions or 149 training diffs.

"14/14 blocked" is true of those 14 probes. "Permanently defeats… architecturally" is not a valid claim about the verifier.

## 3. Generated solutions

I diffed all 133 passing solutions (63 unique) against their buggy sources. All 133 pass the static guards again. I found no hardcoded answers and no `Clone` cheats, but some fixes are wrong beyond the tested inputs:

| Fix | Where | Problem |
|---|---|---|
| `sort_by_key(reverse_bits)` as a descending sort | Seed 137, C4 discovery | Passes both test inputs, but leaves `[1,2]` as `[1,2]`. That Sleep was rejected, so it **never reached the final weights** |
| `read_exact` → `read` | Seed 137, C3 training and `io_read_t1` | Silently accepts short reads; **learned and then reproduced on TEST** |
| `chars().nth(n-1)` with a byte length | Seeds 137 and 2026, training and `as_bytes_t2` | Breaks on non-ASCII text; also reproduced on TEST |
| `with_extension` applied twice | Seed 137, `path_ext_t2` | Wrong for extensions like `tar.gz` |

Removing the four affected TEST passes gives 93/120, so the headline survives. "Multi-input assertions across EVERY task" is false: `swap_gen_t1` makes one `switch` call.

## 4. Statistics, recomputed from raw masks

| Comparison | Counts | Gained / lost | Two-sided p |
|---|---|---|---|
| TEST vs Gen0 | 27 → 97 of 120 | 70 / 0 | 1.7e-21 |
| COMP vs Gen0 | 0 → 27 of 48 | 27 / 0 | 1.5e-8 |
| COMP vs NoHistory | 6 → 27 of 48 | 21 / 0 | 9.5e-7 |
| PRIOR vs NoHistory | 22 → 77 of **88** | 55 / 0 | 5.6e-17 |
| **TEST, EWC vs NoEWC** | 93 → 97 of 120 | 5 / 1 | **0.219** |
| **PRIOR, EWC vs NoEWC** | 74 → 77 of 88 | 4 / 1 | **0.375** |
| **COMP, EWC vs NoEWC** | 25 → 27 of 48 | 2 / 0 | **0.5** |

- **Reported numbers match.** Gain retention is 0.95 / 1.0 / 1.0. By task identity, 73 of 74 prior passes were kept.
- **Pooled p-values are inflated.** The same 40 tasks and one shared Gen0 are counted three times. Counting each task once, with a pass in at least 2 of 3 seeds:
    - TEST vs Gen0: 9 → 34 of 40, p = 6e-8.
    - COMP vs NoHistory: 2 → 10 of 16, p = 0.008, which misses the pooled 0.005 bar.
- **Seeds are only partly independent.** All 9 C1 fixes and 8 of 9 C5 fixes are identical across seeds. The fallback search uses a fixed seed (`rsi_engine_v4.py:651`).
- **M_AGG passes as coded.** The falsifier says N = 96 for PRIOR; the actual N is 88 because seed 137 rejected C4.
- **Seed 42 COMP vs NoHistory** is not significant alone (p = 0.0625). The per-seed rule only required a higher count.

## 5. Lifecycle, gate and probes

- **Rollbacks and dormant mode:** all 17 rollback pass lists match when I compare them again. Dormant equals Gen0 in all three seeds, per the recorded flag.
- **NVMe swap:** 40/40 prompts per seed are recorded with zero logit difference, on last-token logits only. "Cold" is unproven: `kfbrick_engine.py` has no page-cache eviction, and load times were 50, 55 and 1203 ms.
- **Gate margins are thin:**

| Set | Margin | Gate behaviour |
|---|---|---|
| IMMORTAL | max −0.039 | 0/20 fired |
| OFFTOPIC | max −0.035 | 0/10 fired |
| NEARMISS | max **+0.011** | 1/10 fired in seed 137 |
| OOD | max +0.039 | 2/6 fired in every seed |
| COMP | min +0.034 | 16/16 fired; overlaps OOD |

- **The gate adds little.** Ungated scores 98/120 on TEST vs 97 gated, and 27/48 on COMP for both. Its only visible benefit is in seed 2026: OFFTOPIC 10 vs 8 and OOD 3 vs 2.
- **K7 is circular.** `rsi_v10_kfbrick_real.py:381` keeps only probes that already meet K7's rank, gain, gate and L12 conditions. K7 can fail only if no probe is found.

## 6. Scope

**Supported, assuming the archived verifier results are genuine:**
- Sequential LoRA updates from self-found, compiler-checked fixes greatly improve one-shot repair on new programs **from the trained error families**.
- Earlier gains persist without replaying earlier training pairs.
- Results match joint retraining (97 vs 96 of 120), and two learned fixes can combine in one program.

**Not supported:**
- **EWC as the cause of retention.** Plain sequential training does about as well.
- **Transfer to new error types.** OOD_UNTRAINED stays at 3/6 in every seed. "Structural-OOD" here means new skeletons for known API fixes.
- **Recursive or open-ended self-improvement.** The learning procedure itself never improves.
- **Strictly memory-free learning.** Router keys and Fisher statistics from past cycles are retained.
- **Semantic correctness** beyond the few asserted inputs.

## 7. Verdict: CONDITIONAL_PASS

**Kill flaws in the measured result:** none found.

**Claim killed:** the sandbox as a sound, architecturally sealed verifier.

**Conditions for a full PASS:**
1. Recompile all 133 solutions with live `rustc`, and run exploit #15.
2. Fix the comment-stripper mismatch with a real Rust lexer, and add #15 as a probe. Do this before trusting V18, which uses the same sandbox.
3. Disclose the earlier run and that batching changes outcomes.
4. Report the once-per-task statistics and PRIOR N = 88.

**Non-blocking caveats:** circular K7, little gate benefit, thin margins, unproven "cold" swap, partly shared seeds, and weak test inputs that let wrong fixes into training.

---
I wrote no files. `REVIEW_RSI_V17_CLAUDE_AUDIT.md` already exists in the repo; I left it unread to keep this audit independent. The main remaining risk is condition 1: "passing" still rests on the archived run. If you allow `rustc` and `bwrap`, I can close it.
