# RSI v21 confirmatory run: hostile audit (`32c8a99 → ccd82b6`)

## Verdict: HONEST_FAIL
The archived `HONEST_FAIL` is correct. C1, C2, C3 and C5 miss their pre-registered thresholds, and every reported number reproduces. Three claims around the run are overstated:
- **"Zero post-reg edits" is false.** There was one code fix, made after an aborted run.
- **"Virgin" holds only against V17**, not against V11–V16.
- **`sandbox_v2.py` is still breakable.** I bypassed it live, and four archived passing solutions are semantically wrong.

No repo files were changed. Scratch work was in `/tmp` and has been removed.

## 1. Pre-registration hygiene
- **After the freeze:** the only code change is one keyword, `fisher_diag=` → `fisher_prev=` (`rsi_v21_virgin_worker.py:272`). No task, threshold or hyperparameter changed. The audited sources match HEAD.
- **Not strictly 1-shot:** the pre-registration says "zero code/hyperparameter edits".
  - An aborted seed-42 run left a temp directory that existed from 16:14:48 to 16:18:20.
  - By code order, Gen 0 evaluation on the test, COMP and OOD sets, plus C1 discovery, ran before the crashing call (lines 212–266).
  - "0 gradient steps" fits the code, but "0 LLM passes before the fix" would be false. The crash is not disclosed in the results, and I found no log of it.
  - The bug would crash any run, so I see no sign of outcome-driven editing.
- **No sign of hidden reruns:** file times and `wall_s` chain back-to-back on both hosts. That is circumstantial: commits are unsigned and there is no git remote or external timestamp.
- **Mac provenance gap:** all three Mac JSONs have `git_commit: "unknown"`, although the pre-registration requires it. No Mac logs are in the repo, so the Mac code version is unproven.

## 2. Sandbox: broken

| Exploit | Result |
|---|---|
| **#21: lexer desync.** `stringify!('r"\"");` is a lifetime plus a normal string to rustc, but a raw string to `mask_rust_lexemes`. The code after it is hidden from every check, including `macro_rules! assert_eq {…=>{}}` | **Passes** with wrong answers on 2 tasks |
| **#22: aliased trait.** `use std::cmp::PartialEq as P;` plus a shadowed `Duration` that always compares equal | **Passes** |
| **#23: hardcoding** the expected values visible in `main` | **Passes** |
| **#24: `std::fs` and `std::env`** hidden using #21 | **Passes** the filter; still inside `bwrap` |
| **#25: `Path::new("/").read_dir()`**, no hiding needed | **Passes** the filter; still inside `bwrap` |

`bwrap` containment was not escaped. What fails is the correctness check.

**Archived solutions:** 519 entries, 52 unique, and all 52 recompile and pass.
- None uses #21, #22 or #25, and there is no V20-style `Rc<T>` cheat.
- I ran hidden tests on 29 of the 52 and read the other 23 as diffs. **Four are false passes** (14 of 519 entries):
  - **`b06_btreeset_take_t1` (3 variants):** `redeem(tok)` calls `pop_first()` and ignores `tok`. This is Brick B's only way of passing `t1`, in all 3 seeds.
  - **`a08_partition_point_t1` (1 variant):** `binary_search(..).unwrap_or(0)` returns 0 for any value not in the list.
- Brick B may have learned `pop_first()` in training, since it also satisfies discover tasks such as `b06_d1` and `d3`. I can't confirm this because training solutions are not archived.

## 3. Benchmark

| Claim | Finding |
|---|---|
| 0% overlap with `rsi_tasks_v17.py` | **True** for ids, families and source; highest skeleton similarity 0.82 |
| "100% virgin" | **Overstated.** 32 of 136 tasks are ≥0.85 similar to earlier task files, and 5 are ≥0.95 |
| Domains A and B disjoint | **True**, 8 and 8 families |
| COMP_2BUG_16 all cross-host | **True**, 16/16, each family used exactly twice |
| 0 stored gold answers | **True** for code, but comments and family names state the fixing API |

- **Near-clones:** `a01_d1` matches a V15 `swap_halves_add` (0.993), `b03_d1` a V11 `ensure_slash` (0.992) and `b05_d1` a V15 `fmt_pair` (0.991).
- **Easy families:** for `a01`, `b04` and `b05`, the compiler error in the prompt already names the fix. Gen 0 passes all of `b04` and `b05`.
- **Narrow generalization:** test tasks share templates with their discover tasks (similarity 0.63–1.00). This measures transfer within a family, not to new problems.

## 4. Baselines, initialization and cold reads
- **Voronoi guard: correct.** With the other brick at sign 0, each brick's thresholds equal its native ones exactly. On Linux, router-solo A matches the worker's result on every task for all 3 seeds.
- **Brick B is host-sensitive:** 2–3 of 32 outcomes flip per seed between the Mac and Linux.
- **|cos| < 0.002: true only for the one matrix checked**, `L19_gate_proj` (−0.00095, 0.00136, −0.00118). Across all 51, the maximum is 0.0146 and about 30 per seed exceed 0.002. All pass the registered 0.15 limit. These are trained weights, so "independent" is fair and "orthogonal init" is not.
- **Cold reads:**
  - **Linux:** real. On two bricks, resident pages went from 14,745 to 0.
  - **Mac:** unproven. `evicted` is hardcoded `True` on Darwin. `F_NOCACHE` should not purge pages already cached, and the save step had just read the file; I did not test this on the Mac.

## 5. S283 KFLO v2
- **Zero FP arithmetic: confirmed** by a full opcode census of the x86 binary and all 5 on-GPU CUDA kernels. x86 uses SSE registers only for moves and integer operations. Rebuilding from source gives identical x86 code and identical GPU code.
- **Gate weakness:** the repo's x86 regex would miss packed or AVX floating point (`mulps`, `vaddss`). None is present.
- **Bit-exactness:** I recaptured real activations and got x86 == CUDA in all 306 cases. All 51 `active_both` hashes match the archive. I did not rerun ARM64.
- **Tamper:** flips in byte 24, the payload, the hash field and a descriptor all exit 2 on both binaries. The SHA is unkeyed, so **changing byte 24 and recomputing the hash is accepted**. It detects corruption, not forgery.
- **`L35_down_proj` root cause: confirmed.** Q24 in int32 can only hold ±128. Two of the 9,728 inputs exceed that (peak 239.0) and are clipped.
  - Clipping the FP64 reference the same way cuts the error from 0.3328 to 1.0e-6.
  - The clipping is silent and identical on every platform, so `memcmp` cannot detect it.

## 6. Statistics
All 10 pooled McNemar results match the archive exactly, as do the workers' own.

| Comparison | Pooled score | Registered p | p, clustered by task | Pooled score and p without false passes |
|---|---|---|---|---|
| A vs Gen 0, own domain | 12→23 | 0.0127 | 0.10 | 12→22, 0.021 |
| B vs Gen 0, own domain | 18→34 | 3.1e-5 | 0.0078 | 18→31, 2.4e-4 |
| FED vs Gen 0 | 30→57 | 1.4e-6 | 0.0014 | 30→54, 8.4e-6 |
| FED vs A | 40→57 | 1.5e-5 | 0.0039 | 39→54, 6.1e-5 |
| FED vs B | 47→57 | 0.052 | 0.16 | 44→54, 0.041 |
| FED vs best single | 48→57 | 0.064 | 0.063 | 46→54, 0.077 |
| COMP: FED vs Gen 0 | 3→5 | 0.50 | 0.50 | not rescored |
| COMP: FED vs A | 5→5 | 1.0 | 1.0 | not rescored |
| COMP: FED vs B | 3→5 | 0.50 | 0.50 | not rescored |
| COMP: FED vs best single | 5→5 | 1.0 | 1.0 | not rescored |

**The pooled p-values are too optimistic.** The three seeds reuse the same 32 tasks and one Gen 0 run, so N=96 is not 96 independent samples. The last two columns are my post-hoc checks, not registered tests, and they change no verdict.

## Falsifier table

| | Verdict | Basis |
|---|---|---|
| **C0** | **CONDITIONAL_PASS** | Known exploits blocked and cosine < 0.15. The literal "zero code edits" clause was broken, and the script's C0 never checks it. |
| **C1** | **HONEST_FAIL** | Brick B passes (+16). Brick A misses both limits: +11 (needs 12), p=0.0127 (needs <0.001). |
| **C2** | **HONEST_FAIL** | Beats Gen 0 and A. Fails against B (0.052, needs <0.01) and best single (0.064, needs <0.05). |
| **C3** | **HONEST_FAIL** | +2 (needs 12), no gain over A, and both bricks active on 6/48 (needs 24). |
| **C4** | **CONDITIONAL_PASS** | Every numeric clause passes, also without the false passes. The Mac cold read is asserted, not measured. |
| **C5** | **HONEST_FAIL** | FP64 error 0.333 (needs <1e-4). The other clauses hold, with ARM64 taken from the archive. |

**Overall: HONEST_FAIL**

## Now rigorously supported
1. The merged bricks beat Gen 0 and A-only on within-family repairs, even with task clustering and false passes removed.
2. Brick B improves its own domain. This is weaker at family level (p=0.0625).
3. Sign flipping works as a double dissociation: negating A takes domain A from 23 to 1, and negating B takes domain B from 34 to 10.
4. Setting both signs to 0 restores Gen 0's pass set, and abstention is 60/60 and 30/30 on these fixed prompts.
5. The solo baselines are uncoupled.
6. The x86 and CUDA kernels are float-free and bit-identical on real activations.

## Still open
1. **Merge better than the best single brick:** not shown.
2. **Cross-host compositional repair:** no evidence. The router rarely fires both bricks.
3. **Brick A's lift** at the registered level. `a04` and `a05` were never solved in discovery, in any seed.
4. **Generalization** beyond near-template tasks, or on a benchmark that is new against all of V1–V20.
5. **A sound verifier:** it needs hidden tests and a real Rust parser instead of regex masking.
6. **KFLO fidelity** for inputs above 128: needs a wider format or per-tensor scaling, plus a saturation check that refuses to run.
7. **Provenance:** Mac commit hash and logs, archived training solutions, disclosed aborted runs, signed or externally timestamped commits.

**Not checked:** anything on the Mac itself (ARM64 binary, Seatbelt, `F_NOCACHE`), and I did not retrain bricks or regenerate model outputs. The `v21_bricks/` weights, Linux logs and compiled binaries are untracked in git, so another auditor could not repeat this from the commits alone.
