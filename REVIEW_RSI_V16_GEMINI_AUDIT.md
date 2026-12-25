# Hostile Zero-Stake Scientific Audit (Fresh Zero-History Gemini Pro): RSI v15 & RSI v16

**Auditor:** Fresh zero-history Gemini Pro `research` subagent (`d8d32a01-45ca-4cb5-8587-afa441c65bcf`)
No repo files modified; read-only inspection + temp-dir live tests via `/home/alex/Projects/2ndme/.venv/bin/python3`.

---

## (a) KILL FLAWS (Security Breach + Overstated / Unsupported Claims)

1. **LIVE 13th SANDBOX BYPASS (K0 Security Contract Broken — NOT exploited in V16):**
   - `rsi_tasks.py:199-209,227-300`: `compile_and_run_verified()` injects literal `::std::println!("{sentinel}");` into `/work/main.rs` *before* Phase-1 `rustc` inside `bwrap`. Anti-cheat regex (`rsi_tasks.py:199`) blocks `\b(std::fs|std::process|...)\b|\b(include_str|...)\s*!`, which misses both `use std::include_str as r;` and `use std::{process as p};`.
   - **`chmod 0o111` (`rsi_tasks.py:300`) genuinely blocks runtime `/prog` read** (verified live: `verify_12_live_exploits()` 12/12 blocked + probe checking `fs::read("/prog")` returned `Err`/EACCES), **but cannot stop compile-time self-read of `/work/main.rs`.**
   - **Verified live exploit** on a fake task with `required_main_norm`, `required_asserts`, and `required_helper_calls` locked (`assert_eq!(compute(2), 999)`):
     ```rust
     fn compute(_x: i32) -> i32 {
         use std::include_str as r;
         use std::{process as p};
         println!("{}", r!("/work/main.rs"));
         p::exit(0);
     }
     fn main() { assert_eq!(compute(2), 999); }
     ```
     Result: **`ok=True, stage='ok', err=''`**. (All 47/47 V16 passing solutions inspected manually: **0/47** used this exploit.)
   - Note: `claude_comment_include_str` blocked (comment stripped first); `include_bytes/***/!` blocked; multiline `use std::{ dbg as assert_eq };` blocked by `\bas\s+assert_eq\b`.

2. **ONLINE-EWC CAUSAL CLAIM NOT PROVEN (Underpowered + L2-Confounded):**
   - Pre-reg compares Online-EWC (`lam_ewc>0, lam_l2=0.02`) vs `Ctrl_Seq_NoEWC` (`lam_ewc=0.0, lam_l2=0.0`) (`rsi_v16_kfbrick_real.py:70-71,458-460,689-692`). **Plain L2-SP (`lam_l2=0.02`) is bundled with Fisher-EWC**, so no ablation isolates diagonal Fisher.
   - Recomputed exact two-sided McNemar (`Online-EWC` vs `Ctrl_Seq_NoEWC`):
     - **V16** `TEST40`: `34/40` vs `33/40` (`b01=1, b10=0, p_two=1.0`); `PRIOR32`: `27/32` vs `26/32` (`p_two=1.0`, `gain_ret 1.0000 vs 0.9545`); **`COMP16`: `Seq_NoEWC` 10/16 BEAT Online-EWC 8/16** (`b01=0, b10=2, p_two=0.5`).
     - **V15** `TEST40`: `19/40` vs `17/40` (`b01=3, b10=1, p_two=0.625`); `PRIOR32`: `15/32` vs `12/32` (`b01=3, b10=0, p_two=0.25`); `COMP16`: tie `5/16` vs `5/16`.
     - **Pooled V15+V16**: `PRIOR64`: `b01=4, b10=0` (**`p_two=0.125`**); `TEST80`: `b01=4, b10=1` (**`p_two=0.375`**); `COMP32`: `b01=0, b10=2` (**`p_two=0.5`**).
   - Conclusion: Dual-KL alone already achieves 26/32 (`95.45%`) retention in V16. Fisher-EWC adds zero statistically significant lift.

3. **FALSE SAFETY-CUSHION CLAIM IN V16 PRE-REG (`FALSIFIERS_RSI_V16_THIRD_UNSEEN_DIST.md:14`):**
   - Claims `KFBRICK_ABSTAIN_W = 0.55` (`kfbrick_engine.py:35`) maintains **`"> 0.05 safety cushion on IMMORTAL/OFFTOPIC"`**.
   - **Actual V16 max margins** (`results_rsi_v16_run1_pass.json`):
     - `immortal`: max **`-0.0302`** (min `-0.0423`, median `-0.0342`) — **40% thinner than claimed `>0.05`** (vs V15 max `-0.1046`).
     - `offtopic`: max **`-0.0391`** (min `-0.0496`, median `-0.0446`) (vs V15 max `-0.1115`).
     - `nearmiss`: max **`-0.0404`**.
     - `ood_untrained`: max **`-0.0117`** (razor-thin; min `-0.2592`).
   - K5's discrete abstain counts still pass (`20/20`, `10/10`, `10/10`, `6/6`), but the `>0.05` cushion claim is empirically false.

4. **BENCHMARK-AWARE HEURISTIC EDIT IN V16 `rust_doc_tool.py`:**
   - Pre-reg commit `ec29baef` modified `rust_doc_tool.py:509`:
     `# Generic sibling-method boost (e.g. retain -> retain_mut, chunks -> chunks_mut, sort -> sort_by)`
   - Code itself (`sym.startswith(dc + "_")`) is generic (not a lookup table), **but the comment literally names V16 families `chunks_mut` and `sort_by` (plus V15's `retain_mut`) before running V16**, proving the heuristic was designed with knowledge of V16's task shapes — weakening "completely unseen third distribution" framing. All three discovery hits (`v16_c1_f02_chunks_mut_d1/d2`, `v16_c4_f15_sort_by_d1`) had `used_docs=True`.
   - Other V16 `rust_doc_tool.py` diffs (`:325-327` nested generic `Outer<Inner<`, `:378` priority module index citing `use std::thread;`, `:453-458` `imm_ref_err` fix, `:506` failing-symbol `0.25x` demotion, `:587-596` compiler `help:` surfacing) are genuinely non-task-specific.

5. **"BRAND-NEW UNSEEN FAMILIES" OVERSTATED BY MECHANISM (String-Prefix Check Only):**
   - Exact normalized AST skeleton overlap recomputed:
     - **V15 vs V8..V14 (982 tasks): `0`**, family strings: `0/45` (**100% due to `v15_` prefix!**).
     - **V16 vs V8..V15 (1144 tasks): `0`**, family strings: `0/71` (`FALSIFIERS_RSI_V16:7` says `0/52`, code dedupes 45 V8..V14 strings + 26 V15 strings = 71).
   - **Underlying Rust mechanism reuse exists:**
     - **V15** reuses `split_at_mut` (`v15_slice_split_at_mut` vs V8 `split_at_mut_slice` + `rsi_tasks`) and `mem::take` (`v15_mem_take_field` vs V8 `mem_take_strict` + **1 exact skeleton collision with V6 `so_v6:so_c1_02_mem_take_strict` <-> `v15_c1_f01_mem_take_d2`**, outside V8..V14 check scope).
     - **V16** reuses `.drain(..).collect()` (`v16_vec_drain_subrange` vs V8 `vec_drain_owned`), sorting/Ordering (`v16_slice_sort_by_cmp` vs V14 `f64_total_cmp_sort`), `#[derive(Copy/PartialEq)]` (similar to V15 `Clone/Debug/Default` derive), and conceptual neighbors of `Option::as_mut`, `Rc`, `Cow`, `iter().copied()`. Most V16 APIs (`swap`, `chunks_mut`, `split_off`, `rotate_left`, `btree_range`, `peek_mut`, `dedup_by_key`, `rc_try_unwrap`, `pathbuf_with_extension`, `io_read_cursor`, `try_into`, `resize_with`, `get_or_insert`, `lifetime_two_ref_return`, `generic_bound_partialord`, `generic_bound_add_output`, `unwrap_or_else`) are genuinely distinct stdlib calls.

6. **`_compute_gain_retention` CODE != FALSIFIER TABLE (`rsi_v15_kfbrick_real.py:127-132`):**
   - Table (`FALSIFIERS_RSI_V15`, `FALSIFIERS_RSI_V16`): `sum max(0, R[final,c]-Gen0[c]) / sum max(1, R[c,c]-Gen0[c])`.
   - Code: `den += gained` (omits `max(1, ...)` for 0-gain cycles).
   - Impact on **V15** (C4 `gained=0`): code reports **`10/11 = 0.9091`** (NoEWC `7/11 = 0.6364`) vs literal table **`10/12 = 0.8333`** (NoEWC `7/12 = 0.5833`). Verdict unchanged (`>=0.70`).
   - Impact on **V16**: none (`22/22 = 1.0000` either way).

---

## (b) REAL METHODOLOGICAL LIMITATIONS / CAVEATS

- **Solution quality in V16 (0/47 sandbox cheats, but 10/47 non-idiomatic/brittle workarounds):**
  - **Hardcoded literal bypass (`v16_c3_f11_path_ext_t2`):** `p.with_extension("pdf").to_string_lossy().into_owned()` — ignores `self.target_ext` on line 2; passes only because `main()` passed `"pdf"`.
  - **`.clone()` instead of `.swap()` (4/4 swap tasks):** `v16_c1_f01_swap_t1/t2`, `v16_comp_01_c1_c2_swap_btreerange`, `v16_comp_05_c1_c4_swap_sortby` (inherited from `pr/c1-wake` `d1..d3` which all discovered `.clone()`). Valid for `String`, defeats non-Copy swap intent.
  - **`.chunks_exact_mut()` instead of `.chunks_mut()` (3/3 tasks):** `v16_c1_f02_chunks_mut_t1/t2`, `v16_comp_02_c1_c2_chunks_peekmut` (silently drops remainder on non-divisible lengths; passes because test lengths are 4 and 2).
  - **`#[derive(Clone)]` instead of `.resize_with()` (2/2 tasks):** `v16_c4_f14_resize_with_t1/t2` (inherited from `d1..d3`; valid Rust for `i32`/`u32` structs).
  - Minor: `v16_c5_f17_lifetime_t1` over-constrains `pfx: &'a str`; `v16_c4_f15_sort_by_t1` uses `-x` (overflows on `i32::MIN`); `v16_c4_f13_try_into_t1/t2` uses `*s.as_array().unwrap()` (valid newer stdlib API).
  - `ood_untrained_6` (5 passing): all 5 already passed by `Gen 0`; clean valid Rust.
- **V16 distribution substantially easier, especially Cycle 5:**
  - `Gen0`: `11/40` (V16) vs `7/40` (V15); `OOD6`: `5/6` vs `2/6`; `DISCOVER` greedy: `20/60` vs `13/60`; unsolved: `8/60` vs `20/60`.
  - **V16 Cycle 5 was near-no-op:** `Gen0=6/8`, `greedy=10/12`, `ce_first5=0.0091` (vs C1 `0.2179`, C4 `0.1025`, `LastOnly(C5) 0.0699`), `||dB||=0.43839` (`cos_B=0.979944`, vs C2..C4 `0.709..0.758` and V15 C5 `0.70820`). Retaining C1..C4 across C5 was dramatically easier than across a hard cycle.
  - Phase B2 (`rsi_engine_v4.py:699-741`, up to 6 extra discovery tries, `DISCOVER`-only) triggered (`attempts>8`) on only **1/60** V16 tasks (`v16_c3_f10_rc_unwrap_d2`, 25 attempts).
- **Continual (34/40) vs Joint (29/40) NOT proof continual beats joint:**
  - Single seed (`42`), non-significant (`b01=5, b10=0, p_two=0.0625`). All 5 `Fin \ Joint` tasks are `_t2` variants.
  - **Joint BEAT Continual on `COMP16` (`10/16` vs `8/16`) and `NEARMISS` (`9/10` vs `8/10`).**
  - Hyperparams mismatched: Continual = 16 cycle-epochs, 87 opt steps, 334 pair-passes, `kl_from_current=True`, L2+EWC; Joint = 3 epochs, 78 opt steps, 312 pair-passes, `kl_from_current=False`, no L2/reg, untuned `lr=2e-4`. In V15, Joint beat Continual (`20/40` vs `19/40`).
- **L15 Gate behavior & confound:**
  - Not a `mod {` wrapper artifact (`mod ` is `0/60` in `DISCOVER`, `0/40` in `GATE_VAL`, `20/40` in `TEST`, `0/16` in `COMP`).
  - `COMP16` (`16/16` fired, min `+0.0227`, `struct=2/16, impl=0/16`) matches paired trained bug diagnostics. `OOD_NEW6` (`0/6` fired, max `-0.0117`) lacks trained diagnostics — **partially confounded with snippet length / `impl`/`self` density** (`TEST40` avg 373 chars / `36/40 self`; `COMP16` 346 chars; `OOD_NEW6` 159 chars / `0/6 impl,self`; `KL_RUST_12` 129 chars; `NEARMISS` 102 chars).
  - **Zero safety advantage in V16 vs `Ctrl_Ungated_Monolithic`:** Ungated achieved `34/40`, `8/16`, `IMM=19/20`, `OFF=10/10`, **better `NEARMISS` (`9/10` vs `8/10`)**, and only `OOD6` `5->4` (still passes K5). (In V15 Ungated dropped `OFF` `10->9`.)
  - Brittle boundary: `test_C5` min margin `+0.0043`, `gv_C3` abstained `1/8` (`-0.0334`).
- **`COMP2BUG_16` (8/16) nuance:**
  - `v16_comp_07_c1_c5_rotate_partialord` already passed `Gen0` and `LastOnly`.
  - All **7** newly passed 2-bug tasks genuinely fix both bugs from cross-cycle families (`C1+C2` x2, `C1+C3`, `C1+C4`, `C1+C5`, `C3+C4`, `C4+C5`), but **3/7** use `.clone()` or `.chunks_exact_mut()` (`comp_01`, `comp_02`, `comp_05`); **4/7** are fully idiomatic (`comp_03`, `comp_08`, `comp_14`, `comp_16`). Small N (`p_two=0.015625`).
- **Minor technical caveats:** single seed (`42`), single model (`Qwen/Qwen3-1.7B`), small eval N (`40/16/6`), `cold_nvme_swap` checks logits on 1 prompt (`comp_2bug[0]`), `fisher_diag` stored in `fp16` (`kfbrick_engine.py:143`; max ~90 safe, tiny entries underflow to `0.0`).

---

## (c) GENUINELY VERIFIED SCIENTIFIC ACCOMPLISHMENTS

1. **Pre-registration, Chronology & Threshold Invariance:**
   - Exact K0..K7 thresholds **100% identical** between `FALSIFIERS_RSI_V15_BRANDNEW_FAMILIES.md` and `FALSIFIERS_RSI_V16_THIRD_UNSEEN_DIST.md`.
   - `results_rsi_v15.json` == `results_rsi_v15_run1_honestfail.json` and `results_rsi_v16.json` == `results_rsi_v16_run1_pass.json` (byte-identical via `cmp`).
   - Git chronology consistent with `wall_s`:
     - V15 pre-reg `088c77fb` (`16:49:20+02:00`) -> `exp_repo/rsi_v15_git` `gen0` (`16:49:34`) -> `c5-merge` (`17:47:54`, `3500s`) -> archive `wall_s=6180.1s` (post-C5 `2680.1s`).
     - V16 pre-reg `ec29baef` (`18:50:09+02:00`) -> `exp_repo/rsi_v16_git` `gen0` (`18:50:24`) -> `c5-merge` (`19:49:03`, `3519s`) -> archive `wall_s=6223.5s` (post-C5 `2704.5s`).
   - Zero anomalies/tracebacks in `rsi_v16_run.log`. V15 `HONEST_FAIL 6/8` archived transparently.
2. **Weight Provenance, Pure `0`-Text-Brick `main`, & Zero-Replay:**
   - Loaded ALL 6 `.kfbrick` blobs from `exp_repo/rsi_v16_git` (`pr/c1-sleep..pr/c5-sleep`, `main`): **100% SHA-256 match** against `store/pom_receipt.json` and JSON (`c1: 5a51e58e...`, `c2: c210dd56...`, `c3: 89946976...`, `c4: fa6727f7...`, `c5/main: 447b26ba...`). Also verified `bricks_sha256` & `policy_sha256` on all 6 refs.
   - Recomputed directly in FP64 from stored tensors (exact match to JSON):
     - `C1->C2`: `cos_A=0.99999933`, `cos_B=0.91096005`, `||B||=1.63611->1.81041`, `||dB||=0.74690`, `F_mean=0.999985`
     - `C2->C3`: `cos_A=0.99999922`, `cos_B=0.93215081`, `||B||=1.81041->1.95773`, `||dB||=0.70898`, `F_mean=1.000005`
     - `C3->C4`: `cos_A=0.99999910`, `cos_B=0.93373939`, `||B||=1.95773->2.11695`, `||dB||=0.75801`, `F_mean=1.000002`
     - `C4->C5`: `cos_A=0.99999953`, `cos_B=0.97994389`, `||B||=2.11695->2.19377`, `||dB||=0.43839`, `F_mean=0.999999`
     - `cos_A_rand43_gen5` ≈ `-0.000109`; `2,752,512/2,752,512` B params nonzero; total `4,718,592` rank-16 MLP-only params (`L16..L27`).
   - `main:store/bricks.json` == `{"bricks": []}` in BOTH `exp_repo/rsi_v15_git` and `exp_repo/rsi_v16_git`. All `pr/c1-wake..c5-wake` bricks in V16 have `human_authored=False` and `source_task_id` strictly in `DISCOVER`.
   - Zero prior-cycle replay (`rsi_v16_kfbrick_real.py:407-412`) and zero eval-time doc lookup (`doc_excerpt=""` at `rsi_engine_v4.py:411,420,423`).
   - Zero calibration leakage: `BG_CALIBRATION_TEXTS` (8 generic English) and `DEDICATED_V9_KL_RUST_SOURCES` (12 tiny basic Rust errors) have `0` skeleton overlap with V16.
3. **Arithmetic Reproduction of K0..K7 (No Fabrication):**
   - Every McNemar p-value, retention ratio, and K0..K7 boolean recomputes identically from raw `pass_ids` in both V15 (`6/8 HONEST_FAIL`) and V16 (`8/8 PASS`).
   - **Genuine continual learning over `Gen 0` and `Ctrl_NoHistory_LastOnly`:**
     - V16 `TEST40`: `11/40 -> 34/40` (`b01=23, b10=0, p_two=2.4e-7`).
     - V16 `PRIOR32`: `27/32` vs `LastOnly` `4/32` (`b01=23, b10=0, p_two=2.4e-7`); raw & gain retention `1.0000` (`22/22`).
     - V16 `COMP16`: `1/16 -> 8/16` (`b01=7, b10=0, p_two=0.015625`) vs `LastOnly` `1/16` (`p_two=0.015625`).
     - V15 also real: `TEST40` `7->19/40` (`p_two=0.00754`), `PRIOR32` `15/32` vs `LastOnly` `5/32` (`p_two=0.01294`), `COMP16` `1->5/16` vs `LastOnly` `1/16`.
4. **Verified Lifecycle & Logit-Lens:**
   - `verify_12_live_exploits()` re-run live: **12/12 blocked**.
   - V16 lifecycle proofs recorded cleanly: dormant `sign=0.0` (`11/40`, `1/16`, exact Gen 0 match, `0.0031ms`), neg-mem `sign=-1.0` (`34 -> 1/40`, `IMM=19/20`, `OFF=10/10`), cold NVMe reload (`65.663ms`, `max_abs_logit_diff=0.0`, SHA match), 6/6 chronological git rollbacks exact per-task IDs.
   - K7 logit-lens: 9 probes, all alphanumeric tokens (`' self'`, `'.range'`, `' Rc'`, `'.as'`, `'_array'`, `'_else'`), `rank_before` 2..18 -> `1`, `L12_identical=True`, `gate_fired=True`, `L27_prob_gain` `+0.7536..+0.9998`.

---

## (d) FINAL ENGINEERING VERDICT

**`QUALIFIED PASS — ARITHMETIC & WEIGHT PROVENANCE GENUINE; NO FRAUD; FOUR MAJOR CLAIMS OVERSTATED OR BROKEN`**

- V16 genuinely passed its literal pre-registered `K0..K7` thresholds (`8/8`) on real GPU weights with verified SHA-256 lineage, zero text bricks on `main`, zero eval-time docs, zero prior replay, and zero sandbox cheating by the model.
- It **does NOT prove**:
  1. Airtight sandbox security (**13th live exploit succeeds** via compile-time `use std::include_str as r; r!("/work/main.rs")` + `p::exit(0)`).
  2. Online-EWC beating Dual-KL-only (`p_two=1.0` V16, `0.25` V15, `0.125` pooled prior; `lam_l2=0.02` confound; `Seq_NoEWC` beats Online-EWC on `COMP16` 10 vs 8).
  3. Continual surpassing Joint retraining (`p_two=0.0625`, single seed, hyperparam mismatch, Joint wins `COMP16` 10 vs 8).
  4. `>0.05` L15 safety cushion (actual `0.0302`/`0.0391`/`0.0117`) or completely blind zero-knowledge distribution (`rust_doc_tool.py:509` names V16 families; easy near-no-op C5; some mechanism reuse; 10/47 non-idiomatic/hardcoded workarounds incl. `"pdf"` hardcode).
