# Hostile Zero-Stake Scientific Audit — RSI v17 (3-Seed Hardened Continual `.kfbrick`)

**Repo:** `/home/alex/synapse-git`  
**Commits audited:** `c13e5b4` -> `c12c017` -> `4aea9ff` -> `b19c735`  
**Archived results:** `results_rsi_v17_seed42.json`, `results_rsi_v17_seed137.json`, `results_rsi_v17_seed2026.json`, `results_rsi_v17_multiseed.json`  
**Auditor stance:** Hostile, zero-stake, independent (did NOT read `REVIEW_RSI_V17_CLAUDE_AUDIT.md`).  
**Verdict:** **`CONDITIONAL_PASS`**

No kill flaw invalidates the core finding of continual zero-replay weight consolidation over bare `Gen 0` (`+25/+21/+24` on 40 test tasks; strong prior retention vs full-key `Ctrl_NoHistory_LastOnly`), and no working sandbox escape beats Stage 1b's 96-bit random sentinel. However, **unconditional `PASS` is blocked** by: (1) statistical pseudo-replication in `M_AGG` pooled McNemar (where task-level majority vote on `COMP2BUG vs NoHist_FullKeys` rises to `p = 0.0078125`, **failing** the `< 0.005` threshold); (2) `4aea9ff` stacking on V18 commits (`kfbrick_engine.py` changed at `0c49104`) and BF16 batch-16 trajectory drift vs aborted `c12c017` run; (3) real non-idiomatic/fragile shortcut passes (`1/97` test + `3/27` comp manual fixed-length indexing, `2/97` ASCII-only `chars().nth()`, `1/97` `read_exact -> read`); (4) `Online-EWC` failing statistical separation from `Ctrl_Seq_NoEWC` (`p = 0.219..0.500`); and (5) defense-in-depth regex flaws plus `K5`/`K6`/`K7` precision gaps.

---

## 1. Git Provenance & `4aea9ff` Batching Diff Audit

- **Frozen sandbox & doc tool:** **PASS.** `git diff c13e5b4..HEAD -- rsi_tasks.py rust_doc_tool.py` is **empty (0 bytes)**. Last commit touching either file is `c13e5b4` (`2026-12-25 20:44:04 +0200`), committed 31 minutes before `c12c017` (`21:15:52 +0200`). `c13e5b4` verified to revert the `+8.0` sibling-method boost in `rust_doc_tool.py:505-510` and raise `KFBRICK_ABSTAIN_W` from `0.55` to `0.60` in `kfbrick_engine.py:35`.
- **Commit lineage contamination (MEDIUM):** `git log --oneline c13e5b4..b19c735` shows:
  1. `c12c017` (`21:15:52`): pre-reg V17 (`FALSIFIERS_RSI_V17_HARDENED_3SEED.md`, `rsi_tasks_v17*.py`, `rsi_v17_kfbrick_real.py`).
  2. `0c49104` (`00:40:43`), `24a8689`, `41efaa3`: V18 commits interposed on `main`. **`0c49104` modified `kfbrick_engine.py`** (67 lines changed) to add `batch_attention_mask` and `gate_fired_vec` for `bsz > 1` (`kfbrick_engine.py:69-165`).
  3. `4aea9ff` (`01:35:14`): modified `rsi_v17_kfbrick_real.py` (`+165/-20`) to add `eval_task_list_batched_v17` (`bsz=16`, 8-thread `rustc`) and `external_verify_v17_branch_batched`.
  4. `b19c735` (`03:56:54`): archived `results_rsi_v17_*.json`.
  - Consequence: All 3 archived JSONs record `"git_head_preregistered": "4aea9ff08fcf6471b5de7e44f9b72f776747e31f"`, **not** `c12c017`. Commit `4aea9ff`'s claim ("zero changes to FALSIFIERS_V17, tasks, sandbox, or doc tool") is literally true, and `4aea9ff` sits cleanly on the tree (`git_clean_prereg: true` across the 44 files in `rsi_v17_kfbrick_real.py:219-264`, verified `git diff --stat HEAD` empty), **but** `kfbrick_engine.py` did change between `c12c017` and `4aea9ff` (via `0c49104`).
- **Exact `4aea9ff` diff semantics:** **NO label leaks, NO weakened falsifiers.**
  - `kfbrick_engine.py:117-140,159-165`: In `bsz > 1`, `_gate_hook` strips left-padding via `torch.nonzero(mask[bi])`, computes per-sample `margin = ((z_b @ keys_dev.T) - taus_dev).max()`, appends `(f_b, round(mg_b, 4))` in exact batch order, stores `gate_fired_vec` of shape `(bsz, 1, 1)`, and multiplies `delta * gv` in decode steps (`h.shape[1] == 1` skips `_gate_hook`, retaining `gate_fired_vec` across KV-cached decode). Logically sound for greedy decode (`do_sample=False`).
  - `external_verify_v17_branch_batched` (`rsi_v17_kfbrick_real.py:160-217`) matches `external_verify_v10_branch` (`rsi_v10_kfbrick_real.py:161-221`) on SHA-256 verification, `human_authored` ban, budget cap (`cascade_steps<=2, max_bricks<=2`), `imm_ok>=19 && imm_fires==0`, `nm_reg<=1`, `prior_ok>=min_prior_val`, and `cur_ok>baseline_cur_val`. Minor omission inherited from v10: **does not check `offtopic`** inside the PoM admission gate (`offtopic` is checked only post-hoc in `K5`). `immortal` still runs unbatched (`bsz=1`) while `nearmiss`/`gate_val` run batched (`bsz=16`).
  - `eval_task_list_batched_v17` (`rsi_v17_kfbrick_real.py:105-156`) uses unique sandbox dir names `f"{tag}_{t['id']}"` across the 8 worker threads (no collision within a split assuming unique IDs) and keeps `max_new_tokens=320`.
- **REAL BF16 batching drift (MEDIUM):** Comparing the aborted unbatched `c12c017` log (`rsi_v17_run.log`) against the archived batched `4aea9ff` log (`rsi_v17_fast_run.log`) proves left-padded `bsz=16` altered BF16 greedy trajectories:
  - `Gen 0`: **`8/40`** (`C2=2/8, GV4=0/8`) unbatched -> **`9/40`** (`C2=3/8, GV4=1/8`) batched.
  - Seed 42 `After_C4`: `29/40` unbatched -> `28/40` batched.
  - Seed 42 `C5` sleep gate: `PRIOR_VAL=26/32, cos_B=0.9388` unbatched -> `PRIOR_VAL=23/32, cos_B=0.9319` batched.
  - Switching after partial Seed 42 completion (stopping `rsi_v17_run.log` at Seed 42 C5 Sleep gate) is a minor protocol deviation, though `Gen 0` actually got *harder* to beat by `+1` (`8 -> 9/40`) and `PRIOR_VAL` margin tightened (`26 -> 23/32`), so this does not indicate cherry-picking.
- **Unpinned compiler (LOW/MEDIUM):** Host compiler is **`rustc 1.101.0-nightly (6f5da406b 2026-10-10)`**, not pinned stable. Seed 137's `v17_c3_f12_try_into_t2` relied on `*xs.as_array().unwrap()`, which only compiles on newer Rust toolchains (1.89+).

---

## 2. Architectural Sandbox Audit (`rsi_tasks.py`)

**Bottom line:** Two-stage crate/harness isolation (`rsi_tasks.py:215-350`) **genuinely seals** both #12 (`open("/prog", O_RDONLY)`) and #13 (`include_str!("/work/main.rs")`) architecturally:
- Stage 1 compiles candidate code to `/work/libuser_cand.rlib` inside `bwrap --unshare-all --clearenv --new-session` with `-F unsafe_code` (`rsi_tasks.py:238-286`). **Zero sentinel exists on disk or in RAM during Stage 1.**
- Stage 1b runs only after Stage 1 succeeds, generates `secrets.token_hex(12)` (96-bit entropy, `rsi_tasks.py:303`), deletes `main.rs`, links a host-authored `harness.rs` invoking `user_cand::__synapse_user_main(); ::std::println!("{sentinel}");` (`rsi_tasks.py:304-311`), deletes `harness.rs` and `libuser_cand.rlib` (`rsi_tasks.py:331-332`), and runs `bin_p.chmod(0o111)` (`rsi_tasks.py:341`).
- Phase 2 runs `/prog` inside a tighter `bwrap` with only ro `/usr/lib` + execute-only `/prog`, zero `/proc`, zero writable FS, `RLIMIT_AS=512MB`, `RLIMIT_FSIZE=0`, `RLIMIT_CPU=2s`, 2s wall timeout (`rsi_tasks.py:342-375`).
- `14/14` live exploit probes passed (`results_rsi_v17_seed42.json` `sandbox_14_exploits`, identical across seeds).

**Probed #15 bypass vectors — no working sentinel-bypassing exploit, but 4 real defense-in-depth flaws:**
1. **Linker-attribute regex bypass (verified in-memory; `rustc` acceptance unverified):** `rsi_tasks.py:206` uses `r"#\s*\[[^\]]*\b(?:no_mangle|export_name|link_section)\b"`. Because `[^\]]*` stops at `]` inside a string literal, **both** of these bypass the regex (Python `re.search` returned `None`):
   - `#[cfg_attr(all(), doc = "]", export_name = "main")] pub extern "C" fn hijack() -> i32 { 0 }`
   - `#![cfg_attr(all(), doc = "]", link_section = ".init_array")]`
   - *Blast radius:* Contained by architecture — `harness.rs` defines `fn main()` (duplicate symbol link error expected for `export_name = "main"`), and `.init_array` constructors cannot forge the 96-bit Stage 1b sentinel nor read `0111 /prog`.
2. **`strip_rust_comments` raw-string & char-literal bug (`rsi_tasks.py:38-70`, verified in-memory):** Does not parse raw strings (`r#"..."#`) or char literals (`'"'`). Test string `'const S: &str = r#"foo /*"#; fn main() { assert_eq!(1, 2); } const T: &str = r#"*/"#;'` passes comment stripping intact while confusing `in_str` state if `"` and `/*` mix. Also `_mask_rust_comments` (`rsi_tasks.py:31-35`) ignores string literals, so `main_matches[-1]` (`rsi_tasks.py:222-225`) would match `"fn main()"` inside a trailing string literal (causes compile failure of `harness.rs`, not bypass).
3. **Weak anti-shortcut static checks (`rsi_tasks.py:124-147,191-200`, verified in-memory):** `required_helper_calls` checks `re.search(rf"\b{re.escape(fn)}\s*\(", without_decl)` — fooled by a string literal `"foo()"` or dead function (verified `True`). `required_type_markers` (`PhantomPinned`, `Cell<`, `Pin<`, `dyn `) is substring-only (`if mk in pre_main:`).
4. **Other #15 vectors checked:**
   - Proc macros / `build.rs`: Blocked — direct `rustc`, no `cargo`, no `--extern` proc-macro.
   - Env vars / `env!` / `option_env!`: Blocked by regex (`rsi_tasks.py:210`) AND `--clearenv` (only `PATH`, `TMPDIR`).
   - `include_bytes!`: Blocked by regex AND zero sentinel in Stage 1.
   - `std::process::exit(0)` (even aliased): Defeated architecturally by missing Stage 1b sentinel (`rsi_tasks.py:380-381`).
   - `unsafe`: Blocked by `-F unsafe_code` (`rsi_tasks.py:274`).
   - `panic::catch_unwind`: Cannot bypass `required_main_norm`-locked `fn main()` assertions (`rsi_tasks.py:182-185`).
   - `macro_rules!` / `assert_eq!` shadowing / `__synapse_user_main` collision: Blocked by `rsi_tasks.py:200-205`.
   - `PartialEq` spoofing: Cannot override `PartialEq` for primitive return types asserted in `fn main()`.

---

## 3. Solution & Shortcut Audit (100% of Passing Outputs Inspected)

Inspected unified diffs (`buggy_src -> fixed_src`) for **all 97 `HELD_OUT_TEST` passes, all 27 `COMP2BUG` passes, and all 9 `OOD_UNTRAINED` passes** across Seeds `42, 137, 2026`.

- **Zero instances found of:** `reverse_bits`, `swap_bytes`, `Clone`/`.clone()` cheats on generic non-`Clone` tasks, `chunks_exact_mut`, `unsafe`, `transmute`, `todo!`/`unimplemented!`, `PartialEq` spoofing, hardcoded return constants, or ignored inputs.
- **Anti-shortcut benchmark checks:**
  - `v17_c1_f02_chunks_odd_t1` (`rsi_tasks_v17_cycles123.py:543`) has **only 1 `assert_eq!`** statement (literal contradiction of `FALSIFIERS_RSI_V17_HARDENED_3SEED.md:17`, "Multi-input assertions across EVERY task"), though it uses a 5-element odd-length array asserting trailing element `15` (defeats `chunks_exact_mut`). Two discover tasks (`v17_c3_f09_path_ext_d1`, `v17_c5_f19_rc_unwrap_d3`) pack a pair into 1 assert.
  - `normalize_rust_skeleton` (`rsi_tasks_structural_ood.py:56-77`) is a **regex token-normalizer over pre-`main` code**, NOT a true AST parser (minor misnomer in `FALSIFIERS_RSI_V17_HARDENED_3SEED.md:14`).

**Quantified non-gold / shortcut / fragile passes:**

| Category | Split | Task ID | Seeds | Exact Generated Diff | Assessment |
|---|---|---|---|---|---|
| **Fixed-length manual indexing shortcut** | TEST | `v17_c3_f12_try_into_t2` | `2026` (**1/97**) | `[xs[0], xs[1], xs[2]]` (gold: `xs.try_into().unwrap()`) | **Shortcut:** drops length check for `len > 3`; distilled from S2026 C3 discovery (`f12_d1`, `f12_d2`, `docs=False`). |
| **Fixed-length manual indexing shortcut** | COMP | `v17_comp_09_c2_c3_moveclos_tryinto` | `2026` (**1/27**) | `[v[0], v[1], v[2]]` (gold: `v.try_into().unwrap()`) | **Shortcut:** skips `len == 3` check (S137 used genuine `v.try_into().unwrap()`). |
| **Fixed-length manual indexing shortcut** | COMP | `v17_comp_15_c3_c5_tryinto_btreerange` | `137, 2026` (**2/27**) | `[s[0], s[1]]` (gold: `s.try_into().unwrap()`) | **Shortcut:** skips `len == 2` check; distilled from `f12_d3` (S137 `docs=True`) / `f12_d1,d2` (S2026). |
| **ASCII-only bug (byte-len `chars().nth`)** | TEST | `v17_c2_f08_as_bytes_t2` | `137, 2026` (**2/97**) | `self.buf.chars().nth(0).unwrap() as u16 + self.buf.chars().nth(n - 1).unwrap() as u16` where `n = self.buf.len()` | **Fragile:** passes ASCII `"AB"`/`"09"` tests, panics/wrong on multi-byte UTF-8. (S42 used `.bytes()`.) |
| **Silent semantic weakening** | TEST | `v17_c3_f10_io_read_t1` | `137` (**1/97**) | Added `use std::io::Read;` AND replaced `read_exact` with `read` | **Fragile:** passes `Cursor<&[u8]>` in-memory test; short-read bug on general `Read`. |
| Dead binding (genuine fix) | TEST | `v17_c1_f01_swap_gen_t1` | `42, 137, 2026` (3/97) | `let hold = self.elems.get[_mut](p).unwrap(); self.elems.swap(p, q);` | Genuine non-`Clone` `swap(p, q)`; dead `hold` hidden by `-A warnings`. |
| Dead import / idempotent call | TEST | `v17_c4_f14_dedup_key_t1` (S42), `v17_c3_f09_path_ext_t2` (S137) | 1+1/97 | Unused `use std::collections::HashSet;`; double `.with_extension()` | Harmless. |
| Idiomatic equivalents | TEST/COMP/OOD | `f12_t2` S137 (`as_array`), `f15_t2` S42/S2026 (`sort_by_key`), `f20_t1/t2`/`comp_12` (`get_or_insert_with`), `u01` (field-wise `==`), `u03` (`.into()`) | — | Valid Rust stdlib equivalents | Genuine. |

- **Total genuine vs shortcut counts:**
  - `HELD_OUT_TEST`: **93/97** clean genuine (96/97 excluding only manual-indexing; 93/97 excluding 1 manual-index + 2 `chars().nth` + 1 `read_exact->read`).
  - `COMP2BUG`: **24/27** clean genuine (`3/27` manual-indexing shortcuts).
  - `OOD_UNTRAINED`: **9/9** genuine.
- **Shortcut-stripped sensitivity (dropping the 1 TEST + 3 COMP manual-indexing passes):**
  - `TEST`: `96/120` vs `27/120` (`+69`, `p = 3.39e-21`); per seed `34/40, 30/40, 32/40`.
  - `COMP2BUG`: `24/48` vs `0/48` (`p = 1.19e-7`) and vs `NoHist` `6/48` (`p = 7.63e-6`); per seed `7/16, 7/16, 10/16` (still clears `K2` `>=+4` and `>2`, though S42 `p=0.0625` and S137 `p=0.0625` vs `NoHist`).
- **Hard-family failure check (out of 6 = 2 tasks × 3 seeds):** `v17_rc_try_unwrap_generic`: **`0/6`** (`0/3` discovered in all 3 seeds); `v17_vecdeque_make_contiguous_multi`: **`1/6`**; `v17_slice_swap_generic_t`: **`3/6`** (`0/3` discovered in all 3 seeds; `t1` only passed via backward transfer after `C5` in S42/S137 and `C1,C5` in S2026).

---

## 4. Independent Math Audit (Recomputed from Raw Masks & Matrices)

All `raw_masks_for_pooling` sums match `summary_stages_0textbricks_1shot` across all 3 seeds. Exact binomial McNemar recomputed independently (note `rsi_v6_real.py:121-122` calls `round(p_two, 8)`, truncating `1.69e-21` and `5.55e-17` to `0.0`).

| Seed | `TEST` vs `Gen0` (recomp `p`) | `COMP` vs `Gen0` (recomp `p`) | `COMP` vs `NoHist` (recomp `p`) | `PRIOR` vs `NoHist` (recomp `p`) | `avg_prior_ret` | `gain_over_gen0_ret` (uncapped) | `ratio_vs_joint` |
|---|---|---|---|---|---|---|---|
| **42** (`adm=[1,2,3,4,5]`) | `34 vs 9/40` (`5.96e-8`) | `7 vs 0/16` (`0.015625`) | `7 vs 2/16` (`0.0625`, n.s.) | `28 vs 8/32` (`1.91e-6`) | `1.0476` | `19/20 = 0.9500` (`1.0500`) | `34/34 = 1.0000` |
| **137** (`adm=[1,2,3,5]`, **C4 rejected**) | `30 vs 9/40` (`9.54e-7`) | `8 vs 0/16` (`0.0078125`) | `8 vs 2/16` (`0.03125`) | `22 vs 8/24` (`1.22e-4`) | `1.0556` | `14/14 = 1.0000` (`1.0714`) | `30/29 = 1.0345` |
| **2026** (`adm=[1,2,3,4,5]`) | `33 vs 9/40` (`1.19e-7`) | `12 vs 0/16` (`4.88e-4`) | `12 vs 2/16` (`0.001953`) | `27 vs 6/32` (`9.54e-7`) | `1.0625` | `19/19 = 1.0000` (`1.0526`) | `33/33 = 1.0000` |
| **Mean / Pooled** | `97 vs 27/120` (`1.69e-21`, rep `0.0`) | `27 vs 0/48` (`1.49e-8`, rep `1e-8`) | `27 vs 6/48` (`9.54e-7`, rep `9.5e-7`) | **`77 vs 22/88`** (`5.55e-17`, rep `0.0`) | **`1.0552`** | **`0.9833`** | **`1.0115`** |

- **Discrepancy vs pre-reg text:** `FALSIFIERS_RSI_V17_HARDENED_3SEED.md:46` states `N = 96 PRIOR`, whereas actual `pooled_prior_total = 88` (`32 + 24 + 32`) because Seed 137 rejected Cycle 4 (`prior_val_ok=16 < min_prior_val=18`). Formula matches `rsi_v17_kfbrick_real.py:267-285` verbatim.
- **Unconfounded `Online-EWC` (`lam_ewc=0.10, lam_l2=0.0`) vs `Ctrl_Seq_NoEWC` (`lam_ewc=0.0, lam_l2=0.0`):**
  - `TEST`: `97/120` vs `93/120` (`b01=5, b10=1, p = 0.21875`; per seed `34/33`, `30/28`, `33/32`). **NOT significant.**
  - `PRIOR`: `77/88` vs `74/88` (`b01=4, b10=1, p = 0.375`; per seed `28/27`, `22/21`, `27/26`). **NOT significant.**
  - `COMP2BUG`: `27/48` vs `25/48` (`b01=2, b10=0, p = 0.500`; per seed `7/7`, `8/7`, `12/11`). **NOT significant.**
  - `Ctrl_Seq_NoEWC` alone achieves `gain_over_gen0_ret = 0.9000, 0.9286, 0.9474` (mean **`0.9253`**) and `avg_prior_ret = 1.0164, 1.0139, 1.0268` (mean **`1.0190`**). **EWC causality is NOT statistically established**; Dual-KL self-distillation (`lam_en=5.0, lam_rust=4.0, kl_from_current=True`) + L16..L27 MLP-only adapter + `lr=1.5e-4` drives nearly all retained gain. (Note `save_kfbrick` also quantizes `fisher_diag` to `fp16` at `kfbrick_engine.py:201`, minor precision loss.)
- **MAJOR Statistical Flaw — Pseudo-Replication in `M_AGG` Pooled McNemar (`rsi_v17_kfbrick_real.py:1441-1455`):**
  - `M_AGG` pools `3 × 40 = 120` TEST and `3 × 16 = 48` COMP observations as if independent Bernoulli pairs, **even though all 3 seeds evaluate the identical 40/16/32 tasks and literally replicate the single greedy `Gen 0` run 3 times**.
  - Cross-seed agreement on `Final TEST` is **`31/40` all-3 identical** (`42=137: 32/40`, `42=2026: 35/40`, `137=2026: 35/40`); on `COMP16`, `9/16` all-3 identical.
  - Collapsing correlated seeds back to independent task-level majority vote (`>=2/3` seeds):
    - `TEST` vs `Gen0`: `34/40` vs `9/40` (`b01=25, b10=0, p = 5.96e-8`) — **survives `< 1e-6`**.
    - `COMP16` vs `Gen0`: `10/16` vs `0/16` (`b01=10, b10=0, p = 0.001953`) — **survives `< 0.005`**.
    - **`COMP16` vs `NoHist_FullKeys`: `10/16` vs `2/16` (`b01=8, b10=0, p = 0.0078125`) — FAILS `< 0.005`!** (Pooled `9.54e-7` only clears `< 0.005` by inflating `n_disc` from 8 to 21 via pseudo-replication.)
    - `TEST` EWC vs NoEWC: `34/40` vs `33/40` (`b01=2, b10=1, p = 1.0`).
- **Arithmetic & rounding:** **PASS** (every reported `p_two_sided`, `avg_prior_retention`, `gain_over_gen0_retention`, `ratio_vs_joint` verified to `<= 4e-9` or 4-decimal rounding). `avg_prior_retention > 1.0` comes from backward transfer (e.g., `C1` rising `6->7` at `C5` in S42/S137 and `5->7` in S2026).

---

## 5. Systems & Safety Audit (`K5`, `K6`, `K7`)

### `K5` — `L15` Neural Gate Margins & `Ctrl_Ungated_Monolithic`
- **`IMMORTAL` (20) & `OFFTOPIC` (10):** `19/20` (matching `Gen 0`), `20/20` abstain (`max_margin = -0.0735` S42/S2026, `-0.0390` S137); `OFFTOPIC 10/10`, `10/10` abstain (`max_margin = -0.0885` S42/S2026, `-0.0348` S137). Note `L15` is below `L16` (frozen), so S42 and S2026 have bit-identical `IMM`/`OFF`/`NM`/`OOD` telemetry because they share identical winning keys.
- **`NEARMISS` (10) margin breach:** `Gen 0` = `8/10`. All 3 seeds keep `8/10`, **but Seed 137 breached abstention on 1/10 (`max_margin = +0.0113`, `abstain = 9/10`, barely clearing `>= 8/10`)**; S42/S2026 are razor-thin (`max_margin = -0.0128`).
- **`OOD_UNTRAINED` (6) leaks gate:** `2/6` OOD tasks **activated** the `L15` gate in **all 3 seeds** (`margins = [..., 0.0094, 0.0393, ...]`). Score stayed `3/6` (matching `Gen 0`). The `L15` gate separates English/non-repair prompts cleanly, **not** untrained vs trained Rust.
- **False-negative `L15` abstain on `TEST`:** Seed 137 abstained on `1/40` (`v17_c2_f05_move_clos_t1`, `margin = -0.2251`) because `d1` went unsolved in C2 discovery — **costing 1 TEST point** (`30/40` gated vs **`31/40` ungated**!).
- **`Ctrl_Ungated_Monolithic`:**
  - Seed 42: `IMM=19/20, NM=8/10, OFF=10/10, OOD=3/6` (net zero safety degradation ungated, though swapping `v17_u01` out for `v17_u06`).
  - Seed 137: `IMM=19/20, NM=8/10, OFF=10/10, OOD=3/6, TEST=31/40` (zero degradation, `+1` TEST).
  - Seed 2026: **`IMM=19/20, NM=8/10, OFF=8/10 (-2 drop), OOD=2/6 (-1 drop)`** — the **only** seed showing aggregate safety harm when the `L15` gate is removed.

### `K6` — `.kfbrick` Lifecycle & Cold NVMe Swap
- **Dormant (`sign=0.0`):** `exact_gen0_match = True` (`9/40` TEST, `0/16` COMP, exact pass-ID equality) on all 3 seeds (`0.0023–0.0049 ms` toggle).
- **Negative memory (`sign=-1.0`):** Drops `TEST` from `34/30/33` to `2/2/0` (`COMP 0/16`) while preserving `IMM=19/20, OFF=10/10, NM=8/10` on all 3 seeds.
- **Chronological git rollbacks:** Exact SHA + exact 40-task pass-ID match on `6/6` commits (S42, S2026) and `5/5` commits (S137, skipping rejected C4).
- **Cold M.2 NVMe 40/40 swap (`rsi_v17_kfbrick_real.py:964-1012`):** `sha256_match = True`, `gates_exact_match_40 = True`, `max_abs_logit_diff_40 = 0.0` across all 3 seeds (`~28.7 MB` files). **Two real caveats:**
  1. Verifies **prefill last-token logits only** (`use_cache=False`, `logits[0, -1, :]`), **not** full 320-token greedy decode logits.
  2. `load_kfbrick` (`kfbrick_engine.py:224-255`) reads `path.read_bytes()` **without dropping Linux OS page cache** (`posix_fadvise(DONTNEED)` / `drop_caches`), so `50.5 ms` (S42) and `54.5 ms` (S137) measure page-cached/NVMe-to-VRAM reload, with an **unexplained `1203.308 ms` outlier on Seed 2026** (22× slower).

### `K7` — GPU `L12..L27` Logit-Lens Probes (`rsi_v10_kfbrick_real.py:260-389`)
- All 3 seeds pass `K7` (`S42: 10 probes`, `S137: 8 probes`, `S2026: 10 probes`; all `rank_before >= 2 -> 1`, `L12_identical = True`, `gate_fired = True`, `L27_prob_gain` `0.1547..0.999992`).
- **Metric weakness:** Filtering only `any(ch.isalnum() for ch in tok_str)` (`rsi_v10_kfbrick_real.py:376`) admitted **5/28 non-semantic first-divergence artifacts**:
  - S42 `C4 v17_c4_f14_dedup_key_t1`: **`' use'`** (`pgain=0.154656`, from the spurious unused `HashSet` import!).
  - S42/S137/S2026 `C1 v17_c1_f02_chunks_odd_t1`: `'(self'` (3 probes).
  - S2026 `C1 v17_c1_f01_swap_gen_t1`: `' self'` (dead `hold` binding).
  - Remaining **23/28** probes hit genuine causal fix tokens (`'_mut'`, `' move'`, `'.join'`, `'.with'`, `'U'`, `'_with'`, `'_by'`, `'(mut'`).

---

## 6. Honest Scientific Scope (Proved vs NOT Proved)

### Rigorously Proved
1. **Continual zero-replay weight consolidation** into a single 28.7 MB `L16..L27` rank-16 MLP adapter (`4.72M` params, `0` text bricks on `main`, `0` prior-cycle replay) reliably consolidates single-file Rust stdlib repair across 4–5 sequential cycles on `Qwen3-1.7B` (`9 -> 30..34/40` across 3 seeds, `96/120` even stripping manual-indexing shortcuts, task-majority-vote `p = 5.96e-8`).
2. **Genuine multi-cycle weight retention without routing confound:** Full-L15-key `Ctrl_NoHistory_LastOnly` collapses to `22/88` on prior cycles vs `77/88` continual (`+55/88`, `p = 1.22e-4` to `9.54e-7` per seed), and continual matches matched-budget gated offline joint retraining (`mean ratio = 1.0115`).
3. **Non-zero cross-cycle 2-bug composition over bare `Gen 0`** (`0/48 -> 27/48`, `24/48` shortcut-stripped; task-majority-vote `10/16` vs `0/16`, `p = 0.00195`).
4. **Two-stage crate/harness architectural isolation** sealing #12 (`/prog` read) and #13 (`include_str!("/work/main.rs")`) + exact `sign=0.0` dormant opt-out, `sign=-1.0` suppression, git rollback pass-ID equality, and prefill-logit reload bit-exactness.

### NOT Proved (Do Not Overclaim)
1. **Unbounded or vertical Recursive Self-Improvement (RSI):** Across C2–C5, **`51/122` (`41.8%`)** of solved discoveries fell back to bare `Gen 0` (`dormant_fallback=True` at `rsi_v17_kfbrick_real.py:462-475`), and **`49/149` (`32.9%`)** relied on `rust_doc_tool.py`. This is **continual self-distillation** from `Gen 0 + text bricks + local rustdoc`, not self-compounding vertical RSI.
2. **Causal benefit of Online-EWC (`lam_ewc=0.10`):** Statistically indistinguishable from `lam_ewc=0.0, lam_l2=0.0` (`p = 0.219` TEST, `0.375` PRIOR, `0.500` COMP); Dual-KL + MLP-only adapter retains `92.5%` gain without EWC.
3. **Independent `p < 0.005` on `COMP2BUG vs NoHist_FullKeys`:** Under non-pseudo-replicated task-level majority vote, `p = 0.0078125` (`n_disc = 8`).
4. **Generalization beyond 1.7B single-file canonical Rust stdlib fixes:** Harder generic/API families failed (`Rc::try_unwrap` `0/6`, `VecDeque::make_contiguous` `1/6`, `swap<T>` `3/6` w/ `0/3` discovered). No proof for multi-file repos, larger models, or unseen error paradigms.
5. **Clean `L15` separation of trained vs untrained Rust:** `OOD_UNTRAINED` activates `2/6` in every seed; `NEARMISS` breached in Seed 137 (`+0.0113`); `TEST` abstained once in Seed 137 (`-0.2251`).
6. **True uncached NVMe latency or full-decode reload determinism** (OS page cache not dropped; `1203 ms` outlier on Seed 2026; prefill logits only).

---

**FINAL VERDICT: `CONDITIONAL_PASS`**  
*(Publishable only with explicit disclosure of: task-majority-vote `COMP vs NoHist p = 0.0078` pseudo-replication caveat, non-significant `Online-EWC vs NoEWC` ablation, `41.8%` `dormant_fallback` self-distillation scope, `1+3` manual-indexing + `2` `chars().nth` + `1` `read` fragile passes, `4aea9ff` vs `c12c017` BF16 batching shift, and `rsi_tasks.py:206` regex defense-in-depth patch.)*
