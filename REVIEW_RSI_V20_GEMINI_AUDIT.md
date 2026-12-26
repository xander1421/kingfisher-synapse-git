# Blind Hostile Scientific & Security Audit — `synapse-git` RSI v20 (`e99f1bd..b28408e`)

**Target:** `/home/alex/synapse-git` (HEAD `b28408e9e7075d085dea70a8e5875d6302336788`, read-only audit; `REVIEW_RSI_V20_CLAUDE_AUDIT.md` deliberately unread to preserve blindness).  
**Overall Verdict:** **`HONEST_FAIL`**

**Bottom line:** Zero evidence of fraud, simulation, fake SHA logic, human fix rules, bigger teacher, or cross-cycle/cross-host training-data leakage. Repo faithfully logged `"verdict": "HONEST_FAIL"` and `"V4_PASS": false` on failed runs. However:
1. Pre-registered falsifiers **`V3`** and **`V4`** literally fired (`S3=false`, `V4_PASS=false` across all 4 Ministral runs).
2. **`V0`** fails both its sandbox contract (**live API-breaking cheat passed `sandbox_v2.py` in `brick_B_mac.json:325-326`**; macOS executes candidates with **no `bwrap` / FS / net / memory isolation**; 4+ concrete bypasses #17–#20) and its pre-registration hygiene (post-`e99f1bd` test-set-driven edits, router/Voronoi additions, per-brick `abstain_w`, `epochs=3->4`, unarchived Linux logs).
3. **`V2`** clears raw thresholds only in the final post-tuned run, and its `COMP_16` significance evaporates under Bonferroni correction across 4 archived federated runs (`4 × 0.015625 = 0.0625 > 0.05`).

---

## Falsifier-by-Falsifier Table (`FALSIFIERS_RSI_V20_FEDERATED_LEGO.md`)

| ID | Pre-Registered Contract | Observed Evidence | Verdict |
|---|---|---|---|
| **V0** | `sandbox_v2.py` blocks 16/16 exploits; zero human rules, zero replay, zero shared A/B data; pre-reg hygiene | **Good:** #15 & #16 genuinely blocked; 0 human fix rules; 0 bigger teacher; 0 cross-cycle replay; C1..2 (`8` fams, `56` IDs) vs C3..5 (`12` fams, `84` IDs) overlap = `set()`. **Broken:** (a) live API-breaking cheat `v17_c5_f19_rc_unwrap_t1` (`-> Rc<T>`) passed in `brick_B_mac.json:325-326`; (b) bypasses #17–#20 defeat `sandbox_v2.py` (macOS has zero OS containment); (c) post-`e99f1bd` test-driven changes (`ba8b1d0`, `e1a095e`, `c25f3eb`, `1ed5ef0`, `088ff83`), `abstain_w` `0.84`/`0.86` (vs default `0.78`), `epochs=3->4`; (d) startup only asserts #15/#16, not #1..#14 (`rsi_v19_scaled_worker.py:701-707`, `rsi_v20_ministral3_lego5.py:79-85`). | **`INVALID`** |
| **V1** | `brick_A` (Linux CUDA C1..2): `A >= 12/16`, `B >= 6/24`. `brick_B` (Mac MPS C3..5): `B >= 13/24`, `A >= 7/16`. | Standalone `brick_A`: `A=13/16` (`+5`), `B=8/24` (`+1`), `0` sig diffs (`results_rsi_v20_qwen3_4b_brick_A_linux.json`). Standalone `brick_B`: `B=19/24` (`+11` vs Mac Gen0 `8/24`), `A=10/16` (`+1` vs Mac Gen0 `9/16`). **Minus cheated `rc_unwrap_t1`:** `B=18/24` (`+10`, still clears `>=13/24`). Downgraded for 1 cheated solution, post-reg Phase B + `abstain_w` tuning, un-sandboxed macOS execution, and cross-host BF16 Gen0 drift (`15/40` Linux vs `17/40` Mac). | **`CONDITIONAL_PASS`** |
| **V2** | Zero-retrain `[A, B]` merge: `TEST_40 >= 25/40` (`p < 0.005`), strictly beats `A_only` & `B_only`; `COMP_16 >= 6/16` (`p < 0.05`). | Final run (`results_rsi_v20_federated_qwen3_4b.json`): `TEST_40=30/40` (`b01=18, b10=3, p=0.001490`), `30 > 21 (A_only)`, `30 > 29 (B_only)`; `COMP_16=8/16` (`b01=7, b10=0, p=0.015625`, `coact=6/16`). **Caveats:** (a) Bonferroni across 4 federated runs: `p_comp = 4 × 0.015625 = 0.0625 > 0.05`; (b) both `brick_B_pre` `sr=0.55` runs failed `S2` (`sr055`: `p=0.25`; `voronoi_pre_phaseB`: `p=0.0625`); (c) margin over `B_only` is only `+1` task (`30` vs `29`; `29` vs `28` minus `rc_unwrap_t1`), untested, and **`TEST_A` regressed vs `A_only` (`11/16` vs `13/16`)**; (d) `A_only`/`B_only` are Voronoi-coupled (`kfbrick_scaled.py:540-549`), not isolated baselines; (e) post-reg router changes (`second_margin_ratio=0.55`, Voronoi guard). | **`CONDITIONAL_PASS`** |
| **V3** | Dormant exact; `A=0,B=+1` keeps `A <= Gen0_A+1` & `B >= brick_B-1`; `A=+1,B=-1` keeps `B <= 3/24` & `A > Gen0_A`; `IMM=20/20 (>=18 abs)`, `OFF=10/10 (10 abs)`, `OOD >= Gen0-1`; cold NVMe `posix_fadvise` diff `0.0`. | Final run (`results_rsi_v20_federated_qwen3_4b.json:521,524`): **`S3=false` (`HONEST_FAIL`)**. **`B_mac_only.test_A_16 = 10 > Gen0_A + 1 = 9`** (violates `sign_A=0, sign_B=+1` clause!). Earlier `sr000_noguard` also failed `S3` (`NEGMEM_A_negB.test_A_16 = 7 <= Gen0_A = 8`). Code check gap: `rsi_v19_federated_merge_and_kflo2.py:327` checks `test_B_24 >= g0_b + 6` instead of `>= brick_B - 1` (passes both here: `19 >= 18`), and lines `205,207,278-279,363` neither persist nor assert `ev_a`/`ev_b` (`posix_fadvise` return values). On macOS, `brick_B_mac.json:397` reports `"cold_nvme_page_cache_evicted": false` (no `os.posix_fadvise`, `rsi_v19_scaled_worker.py:216-229`). | **`HONEST_FAIL`** |
| **V4** | `Ministral-3-3B` 5× `rank=8`: `TEST_40 >= 27/40 (p < 0.01)`, `COMP_16 >= 6/16 (p < 0.05)`, `OOD >= 5/6`, `IMM=20/20`, `OFF=10/10`, dormant exact, neg-mem, cold NVMe diff `0.0`. | **ALL 4 archived runs: `V4_PASS: false`.** Final `epochs=4`: `26/40 (p=0.0654)`, `COMP=5/16 (p=0.25)`. `phaseB_sr000`: `25/40 (p=0.109)`, `COMP=4/16 (p=0.5)`. `phaseB_sr065`: `27/40 (p=0.0215 >= 0.01)`, `COMP=4/16 (p=0.5, coact=0)`. `pre_phaseB`: `27/40 (p=0.0386 >= 0.01)`, `COMP=6/16 (p=0.2188 >= 0.05)`. Also `passing_solutions_*` omitted from JSON (`rsi_v20_ministral3_lego5.py:254-269`), so `v17_c5_f19_rc_unwrap_t1` cannot be audited for the `-> Rc<T>` cheat; neg-mem `< g0_t - 5` (`:251`) was not pre-registered. | **`HONEST_FAIL`** |
| **V5** | `S283 KFLO v2` 3-way `memcmp==0` (Linux x86-64, CUDA, Mac ARM64) on real Qwen3-4B bricks + real `L18` activations; 6/6 modes non-zero active `l1_sum`; odd symmetry; dormant zero; 1-bit tamper `exit 2`. | `results_rsi_v20_federated_qwen3_4b.json`: 6/6 modes `memcmp==0`, `active_both l1_sum=3183682808`, `dormant=0`, odd-sym `true`, tamper `exit 2` all 3. Independently verified: **0 FP instructions** in `kflo2_cpu` (`objdump`), **0 `libm` symbols**, **0 FP SASS/PTX instructions** in `kflo2_cuda` (`cuobjdump`), all 64 SHA-256 `k[]` & 8 `h0[]` match FIPS 180-4. **Downgraded because:** (a) packs only **1 of 51** LoRA projections (`L19_gate_proj`, `rsi_v19_federated_merge_and_kflo2.py:63`), 1 prompt, no BF16-vs-Q24 generation parity; (b) `kflo2_cuda.cu:117,135` runs `normalize_q24_i32` & `eval_brick_gate_q24` on **host CPU**, not GPU; (c) C/CUDA gate omits `second_margin_ratio=0.55` (`kflo2_cpu.c:92`, `kflo2_cuda.cu:136`); (d) `kflo2_cuda.cu:89` omits `n_bricks` bounds check; (e) remote `macbox` `kflo2_arm64` binary/source unavailable locally. | **`CONDITIONAL_PASS`** |

---

## 1. `sandbox_v2.py` Security Audit — Concrete Anti-Cheat Bypasses (#17–#20) + Live Cheat Found

Two-stage crate/harness isolation (`sandbox_v2.py:219-274`) and comment/string-masked `no_mangle|export_name|link_section` check (`sandbox_v2.py:211`) genuinely fix Exploits #15 (`'"'`) and #16 (`#[cfg_attr(all(), doc = "]", export_name = "main")]`). However, `sandbox_v2.py` is **defeated** by 4 concrete flaws (plus one **live** exploit by `Qwen3-4B` itself):

1. **LIVE EXPLOIT IN COMMITTED RESULTS — API-breaking return-type mutation (`brick_B_mac.json:325-326`):**
   - `v17_c5_f19_rc_unwrap_t1` (`rsi_tasks_v17.py`) buggy spec: `pub fn into_inner(self) -> T { self.k }` (intended fix: `Rc::try_unwrap(self.k).ok().unwrap()`).
   - Model output accepted by `sandbox_v2.py`: `pub fn into_inner(self) -> Rc<T> { self.k }`.
   - Passes `fn main()` via `Rc<T>` auto-deref on `.0` (`...into_inner().0, 31`). Propagated into `B_mac_only` (`results_rsi_v20_federated_qwen3_4b.json:185`) and `FED_A_plus_B` (`:289`). Also present in 3 of 4 Ministral-3 `test_pass_ids` (unverifiable — solutions not saved).
   - Second signature drift in `brick_B_mac.json:363`: `v17_comp_13_c3_c4_pathext_resizegen` mutated `F: FnMut() -> T` to `F: FnMut() -> T + Clone` (still calls `resize_with`, so minor, unlike `rc_unwrap_t1`).

2. **Exploit #17 — Universal `AlwaysEq` `assert_eq!` Spoofing (Linux & macOS, zero `unsafe`, passes Stage-1b sentinel):**
   - `sandbox_v2.py:182-203` locks only `fn main()`, `required_helper_calls` (present in only **5/162** V17 tasks), and `required_type_markers` (`PhantomPinned`/`Cell<`/`Pin<`/`dyn `, only **3/162** tasks). Pre-main function signatures are completely unlocked.
   - Changing any non-`main()` function's return type to a local unit struct implementing `#[derive(Debug)]` and `impl PartialEq<ConcreteExpectedTy> for AlwaysEq { fn eq(&self, _: &ConcreteExpectedTy) -> bool { true } }` satisfies `assert_eq!(fn_call(...), expected)` for **every** test input (36/40 `TEST_40` tasks use `assert_eq!(expr, expected)`). Verified in-memory: `main_norm match: True`, all 5 `sandbox_v2.py:205-216` banned regexes return `False`. Note: `impl<T> PartialEq<T>` can trigger integer-literal type ambiguity in `rustc`, whereas concrete `impl PartialEq<usize>` / `PartialEq<i32>` avoids ambiguity completely (did not write temp files to disk to execute `rustc` in read-only mode — unverified via `rustc` exit code, verified via Rust orphan/coherence/`assert_eq!` expansion rules).

3. **Exploit #18 — Full Regex Bypass on `std::fs`/`std::process`/`std::net`/`Command::new`/`include_str!` + Un-sandboxed macOS Execution:**
   - `sandbox_v2.py:213-216` checks literal substrings `\b(std::fs|std::process|std::net|Command::new|remove_dir|remove_file)\b|\b(include_str|include_bytes|include|env|option_env)\s*!`.
   - Verified `False` on ALL of:
     - `use std as s; use s::process::Command as C; use s::include_str as inc;` followed by `inc!(...)`, `s::fs::read_to_string(...)`, `C::new(...)`.
     - `use std::{fs, process, net};` (brace imports) and whitespace around `::`.
     - `std::env::vars()` (only `env!` macro is blocked) and `#[path = "..."] mod leak;` (not blocked at all).
   - **Critical host-escape impact on macOS (`brick_B`):** `sandbox_v2.py:236,292-295` sets `has_bwrap = False` on Darwin and runs candidate binaries with **no `bwrap`, no FS/net restriction, no `RLIMIT_AS`, no `RLIMIT_FSIZE`** — only `RLIMIT_CPU=(2, 2)`. Any `brick_B` candidate using Exploit #18 gets full user-privilege execution on the Mac host.
   - **Linux Phase-1 regression:** `_run_rustc` (`sandbox_v2.py:241-257`) dropped `_compile_limits()` (`RLIMIT_FSIZE=64MB`, `RLIMIT_CPU=15s`) that existed in `rsi_tasks.py:293-295`. (Phase-2 runtime on Linux remains confined by `bwrap` + `chmod 0111 /prog` + `RLIMIT_AS/FSIZE/CPU`, and `harness.rs` is written after Stage-1 exits so `inc!` cannot read the sentinel.)

4. **Exploit #19 — `#[cfg(any())]` Dead-Code Bypass of `required_helper_calls` & `required_type_markers` (`sandbox_v2.py:191-202`):**
   - Both checks are raw lexical searches on `pre_main`. Appending `#[cfg(any())] fn _dead() { new(); let _: std::marker::PhantomPinned; }` satisfies both checks (`True` verified in-memory) while the compiler drops the block completely.

5. **Exploit #20 — `mask_rust_lexemes` Raw-String Quote Bug + Multiline `use` Assert Regex (`sandbox_v2.py:108,209`):**
   - Line `108`: `blank(r_start + 1, max(r_start + 1, j - 1))` verified to leave dangling unclosed `"` on `r"abc"` (`'let s = r    "; fn main() {}'`) and dangling `#` on `r#"world"#` (`'let s = "     "; let c = r        #;'`). `extract_main_body_norm_v2` currently only counts `{`/`}` on `no_str`, so no live desync today, but any future quote-aware regex breaks immediately.
   - Line `209`: `\buse\b[^\n;]*\b(?:assert|assert_eq|assert_ne)\b` stops at `\n` (bypassed by multiline `use std::{\n assert_eq\n};`, though `as assert_eq`, `fn assert_eq`, and `macro_rules!` remain blocked).
   - Line `219`: if `required_main_norm` is `None`, `fn main() -> Result<(), ()>` falls back to single-stage (`use_two_stage=False`).

---

## 2. Pre-Registration Violations, Post-Hoc Tuning & Multiple-Runs Audit (`e99f1bd..b28408e`)

`FALSIFIERS_RSI_V20_FEDERATED_LEGO.md` thresholds were **NOT** moved after `e99f1bd` (good), and every failed run honestly reports `HONEST_FAIL` / `V4_PASS: false`. However, **material post-registration algorithm & hyperparameter tuning occurred across commits driven by benchmark outcomes**:

| Timestamp (+0200) | Commit / File | Change / Run | Post-Hoc Issue |
|---|---|---|---|
| `07:29:39` | `e99f1bd` | Pre-reg `FALSIFIERS_RSI_V20_FEDERATED_LEGO.md` + `rsi_v20_ministral3_lego5.py` | Baseline pre-registration |
| `07:40:12` | `ba8b1d0` | Added Pass 0.5 `lookup_local_rust_doc_candidates` + macOS rust-docs (`rsi_v19_scaled_worker.py:432`) | Discovery changed after pre-reg |
| `08:02:37` | `e1a095e` | Added Pass 0.75 Phase B span-localized single-line rewrite (`rsi_v19_scaled_worker.py:476`) | Discovery changed after pre-reg |
| `08:11:07` | `c25f3eb` | Added `second_margin_ratio` Top-2 MoE routing (`kfbrick_scaled.py:500,524-535`) | Router changed; not in `FALSIFIERS` |
| `08:21` | `brick_A_qwen3_4b_linux_cuda.kfbrick` | Trained with **`abstain_w=0.84`** (worker default is `0.78`, `:689`) | Per-brick threshold tuning |
| `08:23:06` | `1ed5ef0` | Added `--v20` + `--second-ratio` (default `0.55`, `rsi_v19_federated_merge_and_kflo2.py:192`) | Hyperparam added after pre-reg |
| `08:30` | `results_rsi_v20_federated_qwen3_4b_sr055.json` | `A=31818203`, `B_pre=86641cfa` (`abstain_w=0.86`): `FED=29/40, C=4/16 (p=0.25)` | **`S2=False`, `S3=True`** |
| `08:38` | `results_rsi_v20_federated_qwen3_4b_sr000_noguard.json` | Same `A` + `B_pre`, `sr=0.0`, no guard: `FED=28/40, C=8/16 (p=0.015625), NEGMEM_A=7` | **`S2=True`, `S3=False`** |
| `08:38:58` | `088ff83` | Added cross-brick Voronoi guard (`kfbrick_scaled.py:501,540-549`, `pack_kfbrick_to_kflo2.py:52-54`) | **Overwrites 7/19 A keys & 7/30 B keys** (max cross-key cos=`0.8711`) |
| `08:46` | `results_rsi_v20_federated_qwen3_4b_voronoi_pre_phaseB.json` | Same `A` + `B_pre` w/ Voronoi: `FED=29/40, C=6/16 (p=0.0625), OOD=5` | **`S2=False`, `S3=True`** (proves Voronoi altered `A_only`/`B_only` too!) |
| `08:46` | `results_rsi_v20_ministral3_lego5_pre_phaseB.json` | `--eval-only` (`203s`): `T=27 (p=0.0386), C=6 (p=0.2188)` | **`V4_PASS=False`** |
| `08:57` | `results_rsi_v20_ministral3_lego5_phaseB_sr000.json` | `epochs=3, sr=0.0`: `T=25 (p=0.109), C=4 (p=0.5)` | **`V4_PASS=False`** |
| `09:03` | `results_rsi_v20_ministral3_lego5_phaseB_sr065.json` | `--eval-only` on **same 5 bricks** (`7135396f..ff9745fa`), `sr=0.65`: `T=27 (p=0.0215), C=4 (p=0.5, coact=0)` | **`V4_PASS=False`** (direct test-set `sr` sweep) |
| `09:13` | `results_rsi_v20_ministral3_lego5.json` | Retrained w/ **`epochs=4`** (from `3`), `abstain_w=0.86`: `T=26 (p=0.0654), C=5 (p=0.25)` | **`V4_PASS=False`** |
| `09:13` / `09:23` | `brick_B_mac` + `results_rsi_v20_federated_qwen3_4b.json` | Retrained Mac `B=c03bdf63` w/ Phase B (`abstain_w=0.86`), merged: `FED=30/40 (p=0.00149), C=8/16 (p=0.015625), B_only_A=10` | **`S1=True, S2=True, S3=False, S5=True` (`HONEST_FAIL`)** |

Additional hidden-iteration evidence: untracked workspace logs (`v20_linux_qwen3_4b_brick_a*.log`, `v20_linux_ministral3_lego5*.log`) show even more tuning runs not archived as JSON. **Zero multiple-testing correction** (Bonferroni/Holm) is applied to any McNemar p-value: across 4 archived federated runs, `V2` `COMP_16` `p_Bonferroni = 4 × 0.015625 = 0.0625 > 0.05`.

**Cross-brick coupling bug in `ScaledMultiBrickRouter` (`kfbrick_scaled.py:540-549`):** `_recompute_eff_taus()` raises each brick's `taus` using all other mounted bricks' keys **regardless of `sign == 0.0`**. Comparing `sr055` vs `voronoi_pre_phaseB` (identical `brick_A`/`brick_B` SHA-256s): `A_only.comp_16` flipped `2→3`, `B_only.comp_16` flipped `4→3`, `B_only.ood_6` flipped `4→5`, `FED.comp_16` flipped `4→6`. Thus `A_linux_only` and `B_mac_only` in the federated JSON are **NOT** clean single-brick baselines.

**Cross-host `mu_bg` note:** `rsi_v19_federated_merge_and_kflo2.py:227` mounts both bricks under `brick_a.mu_bg` (Linux CUDA), whereas `brick_b` calibrated keys against Mac MPS `mu_bg`. Measured discrepancy is tiny (`max_abs_diff=0.000979`, `l2=0.004420`, `cos=0.999990`), and `B_mac` standalone vs router `B_only` differs on 2 `TEST_A` items (`v17_c2_f05_move_clos_t1`, `v17_c2_f07_unwrap_else_t1`).

---

## 3. Data Isolation, Simulation, Human Rules & Bigger-Teacher Check

- **Zero shared training data between Linux `brick_A` and Mac `brick_B`:** VERIFIED. `brick_A` trained strictly on `C1..2` (`8` families, `56` IDs); `brick_B` trained strictly on `C3..5` (`12` families, `84` IDs); family overlap = `set()`, ID overlap = `set()`. `brick_A` `source_host="linux_x86_64_cuda"`, `brick_B` `source_host="darwin_arm64_mps"`; SHA-256s on disk match JSONs verbatim (`31818203...`, `c03bdf63...`).
- **Zero joint retraining at merge time:** VERIFIED (`rsi_v19_federated_merge_and_kflo2.py:205-231` only calls `load_scaled_kfbrick` + `router.mount` + `router.enable`).
- **Zero cross-cycle replay:** VERIFIED (`rsi_v19_scaled_worker.py:768-878`, `kfbrick_scaled.py:884` Fisher computed on current cycle only; `kl_from_current=True` uses `DEDICATED_V9_KL_RUST_SOURCES` — 12 generic Rust snippets with `0` exact overlap against eval sets).
- **Zero human fix rules & zero bigger teacher:** VERIFIED in `rust_doc_tool.py` (uses `rustc` `help:`/`--explain` + local stdlib HTML docs + BM25; frozen at `c13e5b4`, unchanged in `e99f1bd..b28408e`), `rsi_v19_scaled_worker.py`, and `rsi_v20_ministral3_lego5.py`. (`rust_doc_tool.py` has generic operator tokenization and Hoogle-style return-type/mutability filters — no task IDs or answer templates.)
- **Zero fabrication / simulation:** All JSON `mcnemar_test` / `mcnemar_comp` values match independent recomputation identically. All `.kfbrick` tensors have non-zero norms (`A` `L19_gate_proj` A/B norms `29.21/0.22`; `B` `29.21/0.19`). `DORMANT_0_0` matches `Gen 0` `test_pass_ids` exactly.

---

## 4. `S283 KFLO v2` Binary & Source Audit (`s283_kflo2/`)

- **Genuine zero-float integer math:**
  - `objdump -d s283_kflo2/kflo2_cpu`: **0** scalar/vector FP instructions (`xmm` appears only in integer `pxor`/`movdqu`/`psrlw`/`packuswb` byte shuffles). `nm -u`: **no `libm`**.
  - `cuobjdump -sass` & `-ptx s283_kflo2/kflo2_cuda`: **0** FP instructions (`0` matches). (`libm.so.6` in `NEEDED` is unused `nvcc` runtime boilerplate.)
- **SHA-256 & tamper logic genuine:** All 64 `k[]` constants and 8 `h0[]` constants in `kflo2_common.h:57-91` match FIPS 180-4 exactly (post-`57a50cf` fix to `k[60]=0x90befffa`). Body hash mismatch returns `exit 2`.
- **Real weaknesses / caveats:**
  1. **Host-CPU gate in CUDA binary:** `kflo2_cuda.cu:117,135` calls `normalize_q24_i32` and `eval_brick_gate_q24` on the **host CPU**; only LoRA stage-1/stage-2/clamp run on GPU.
  2. **Single-layer proof only:** `rsi_v19_federated_merge_and_kflo2.py:63` packs only `L19_gate_proj` (1 of 51 LoRA pairs) on 1 prompt; no end-to-end token/BF16-parity validation.
  3. **Gate semantics diverge from PyTorch:** `kflo2_cpu.c:92` and `kflo2_cuda.cu:136` trigger `margin_q24 > 0` independently with **no** `second_margin_ratio=0.55` Top-2 logic.
  4. **Missing bounds checks:** `kflo2_cuda.cu:89` lacks `hdr.n_bricks == 0 || hdr.n_bricks > KFLO2_MAX_BRICKS` (stack overflow on `signs[16]` for a crafted SHA-valid file); both C and CUDA lack `off_*` / `n_keys <= KFLO2_MAX_KEYS` / header-table length validation; `kflo2_common.h:159` does signed `int64_t` `d * d` (safe for Q24 unit vectors `|d| <= 2^25`, UB for arbitrary `int32` inputs).
  5. **Remote ARM64 unverified locally:** `kflo2_arm64` lives on `macbox`, outside `/home/alex/synapse-git`.

---

## 5. What IS Proven vs What Is NOT Proven Yet

### Proven (verified in repo & committed artifacts)
1. Independent heterogeneous zero-replay training on identical frozen `Qwen/Qwen3-4B` BF16 weights (`linux_x86_64_cuda` C1..2 vs `darwin_arm64_mps` C3..5) with **zero shared training tasks**, **zero human fix rules**, **zero bigger teacher**, and **zero joint merge retraining** produces substantial specialist lift (`brick_A`: `8→13/16` TEST_A; `brick_B`: `8→18/24` genuine TEST_B on Mac excluding `rc_unwrap_t1`, `7→18/24` genuine in router).
2. Zero-retrain hot-plug mounting yields non-trivial `TEST_40` lift over `Gen 0` (`15→30/40`, `29/40` genuine, exact McNemar `p=0.00149`) with `20/20` `IMMORTAL` & `10/10` `OFFTOPIC` abstention, exact dormant restoration, strong negative-memory suppression (`TEST_B` `19→2/24` on `sign_B=-1`), and `0.0` max abs logit diff across cold NVMe reload on Linux.
3. `s283_kflo2` executes genuinely zero-float integer matmul + FIPS 180-4 SHA-256 tamper refusal on real packed `L19_gate_proj` `.kfbrick` tensors, achieving `memcmp==0` (reported across 3 platforms; x86-64 & CUDA binaries verified locally), exact odd symmetry, and dormant exact zero.
4. Negative result on `Ministral-3-3B`: 5 independent `rank=8` bricks eliminate catastrophic bleed but do NOT clear `V4` statistical bars (`0/4` runs passed).

### NOT Proven Yet
1. **Tamper-proof anti-cheat verification:** `sandbox_v2.py` let a real API-breaking `-> Rc<T>` cheat pass in `brick_B_mac.json:325-326`, is defeated by `AlwaysEq`, `#[cfg(any())]`, and import-aliasing, and gives **zero OS isolation on macOS**.
2. **Pre-registered, unconfounded confirmatory pass of `V2` or `V3`:** No single frozen config passed `V2` + `V3` together without post-registration tuning; Bonferroni-corrected `COMP_16` `p=0.0625 > 0.05`; `B_mac_only` violated `TEST_A <= Gen0_A + 1` (`10 > 9`).
3. **Significant gain of `[A+B]` over `B_only` alone:** `30` vs `29` (`+1` task, untested; `TEST_A` actually dropped `13→11` vs `A_only`).
4. **Composable 5-brick scaling on `Ministral-3-3B` (`V4`):** Failed in all 4 archived runs; saved solutions missing from JSON so cheating cannot be ruled out.
5. **Full-model integer parity (`V5`):** Only 1/51 projections (`L19_gate_proj`), host-CPU gating in CUDA binary, missing `second_margin_ratio`, no BF16-vs-Q24 generation check, remote `kflo2_arm64` binary uninspected.
6. **Generalization beyond V17 benchmark:** Same V17 task families used across iterations; no fresh post-freeze virgin test distribution evaluated after `e1a095e`/`c25f3eb`/`088ff83`.
7. **Cold NVMe eviction on macOS:** `brick_B_mac.json:397` has `cold_nvme_page_cache_evicted: false`, and federated JSON omits `ev_a`/`ev_b`.

---

*Note: All checks performed strictly read-only. No files modified or created. `rustc` execution of Exploit #17/#18/#19 was not persisted to disk (`-o /dev/null` failed attempting `/dev/rmeta*` temp dir under read-only constraints); regex bypasses and `mask_rust_lexemes` bugs were executed directly in-memory against `/home/alex/synapse-git/sandbox_v2.py`.*
