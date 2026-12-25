# FALSIFIERS_RSI_V17_HARDENED_3SEED — Frozen Pre-Registered **3-Seed** Hardened Multi-Input Zero-Replay Continual Weight Consolidation & Cross-Cycle Composition (`Qwen/Qwen3-1.7B`)

**Committed to git BEFORE running ANY model forward pass on `rsi_tasks_v17.py` or executing `rsi_v17_kfbrick_real.py`.**

Directly resolves **EVERY SINGLE kill flaw and methodological critique** raised by BOTH blind cross-provider hostile audits of V15–V16 (`REVIEW_RSI_V16_CLAUDE_AUDIT.md`, `REVIEW_RSI_V16_GEMINI_AUDIT.md`):

1. **Architectural Sandbox Seal (`14/14` live exploits blocked, committed at `c13e5b4` BEFORE writing V17):**
   - Two-stage crate/harness isolation (`rsi_tasks.py`): Stage 1 compiles ONLY candidate code (`main.rs -> libuser_cand.rlib`) with **ZERO sentinel string on disk or in RAM**; Stage 1b generates a fresh random sentinel AFTER Stage 1 succeeds in a host-authored `harness.rs`, links `/work/prog`, deletes `main.rs`/`harness.rs`/`libuser_cand.rlib`, and sets `chmod 0111 /work/prog`.
   - Comment-masked `fn main()` locator prevents trailing `// fn main()` spoofing; blocks `#[no_mangle]`/`#[export_name]`/`#[link_section]`.
   - Permanently defeats BOTH Claude's #12 (`/prog` sentinel read) AND Claude+Gemini's #13 (`use std::{include_str as inc, process as p}; inc!("main.rs")`) **architecturally**, even without regex reliance!
2. **Frozen Doc Tool BEFORE Writing V17 (`c13e5b4`):**
   - Reverted V16's `+8.0` sibling-method (`foo -> foo_*`) heuristic and benchmark-naming comment in `rust_doc_tool.py` and committed BEFORE authoring `rsi_tasks_v17*.py` (0 lines touched in `rust_doc_tool.py` in V17's pre-reg commit!).
3. **Anti-Shortcut Multi-Input, Generic-Non-`Clone`, Odd-Length, Hard-Cycle-5 Benchmark (`rsi_tasks_v17.py`, `162` tasks):**
   - **Honest scope disclosure:** Re-tests canonical Rust stdlib error families under strictly hardened specifications (`0 / 1306` normalized AST skeleton overlap against ALL `V8..V16` tasks!) — NOT claiming "100% unseen mechanisms" or general open-ended RSI; scoped strictly to **continual zero-replay weight consolidation & cross-cycle composition** in single-file Rust repair.
   - Generic `<T>` (NO `Clone` bound!) tested on non-`Clone` structs for `swap`, `resize_with`, and `Rc::try_unwrap` (defeats `.clone()` and `#[derive(Clone)]` shortcuts!).
   - Odd-length arrays for `chunks_mut` asserting trailing partial chunk mutation (defeats `chunks_exact_mut`!).
   - Multi-input assertions across EVERY task (defeats hardcoded literals like `"pdf"`!).
   - **Genuinely hard Cycle 5** (`BTreeMap::range`, `BinaryHeap::peek_mut`, generic `Rc::try_unwrap`, multi-branch `Option::get_or_insert`) forcing a real late-cycle weight update (no near-no-op C5!).
   - Length-matched `struct`/`impl` `OOD_UNTRAINED` (6 families, 0 overlap with V17 cycles).
4. **All 4 Unconfounded Causal Controls + Exact Formula & 40-Prompt NVMe Hygiene:**
   - **`Ctrl_NoHistory_LastOnly` (FULL `L15` GATE KEYS):** Evaluated with the **EXACT SAME `L15` gate keys** as Final Continual `.kfbrick` — eliminating the routing confound in `K3` so `K3` measures **100% pure weight retention**!
   - **`Ctrl_JointRetrain_All5` (MATCHED-BUDGET & GATED):** Matched optimizer budget (`epochs=4, lr=1.8e-4`) AND gated with the **EXACT SAME `L15` gate keys**!
   - **`Ctrl_Seq_NoEWC` (UNCONFOUNDED):** Primary Continual uses `ONLINE_EWC_LAM = 0.10, ONLINE_EWC_L2 = 0.0` (ZERO L2 confound!) vs `Ctrl_Seq_NoEWC` (`lam_ewc = 0.0, lam_l2 = 0.0`). Reported honestly without overclaiming EWC causality unless statistically significant across pooled 3 seeds!
   - **`Ctrl_Ungated_Monolithic`:** Causal `L15` gate ablation (`gate_enabled=False`).
   - **Exact Gain-over-Gen0 Retention formula (code == table verbatim):**
     `gain_over_gen0_retention = sum(min(gained_c, max(0, R[final,c] - Gen0[c]))) / max(1, sum(gained_c))` where `gained_c = max(0, R[c,c] - Gen0[c])` over truly prior admitted cycles `c < last_admitted_c`.
   - **All 40/40 `HELD_OUT_TEST` prompts** verified `max_abs_logit_diff == 0.0` on cold M.2 NVMe reload (`K6`).
   - **`KFBRICK_ABSTAIN_W = 0.60`:** Exact min/max margins on `IMMORTAL`/`OFFTOPIC`/`NEARMISS`/`OOD`/`TEST` recorded verbatim without unverified cushion claims.
5. **Multi-Seed Reproducibility (`3` independent seeds: `42, 137, 2026`):**
   - Full 5-cycle Wake→Sleep + all 4 controls + full `.kfbrick` lifecycle executed independently for seeds `42`, `137`, and `2026`!

## Immutable Pre-Registered Per-Seed Falsifiers (`K0..K7` — Identical Thresholds to V15/V16!)

| # | Name | Kill Condition (Per Seed) |
|---|---|---|
| **K0** | **Frozen Git Pre-Reg, `14/14` Architectural Sandbox & `162/162` Skeleton Virginity** | Any of `14/14` live exploits escapes (incl. #12 `/prog` read, #13 `include_str!("main.rs")`, #14 `#[export_name]`), OR any admitted brick has `human_authored == True` / non-`DISCOVER` source, OR unique skeletons `< 162/162`, OR skeleton overlap vs `V8..V16 (1306)` `> 0`, OR any of 44 tracked core/falsifier files is dirty -> **VOID**. |
| **K1** | **5-Cycle Zero-Replay Admission, Continuous Weight Lineage & Pure 0-Text-Brick `main`** | Fewer than `4` of `5` sequential zero-replay Sleep cycles pass external PoM gate (`0` text bricks, `0` prior-cycle replay), OR any admitted transition `t >= 2` has `cos_B < 0.70`, OR `main:store/bricks.json` is non-empty -> **MULTI-CYCLE CONTINUAL EVOLUTION KILLED**. |
| **K2** | **0%-Skeleton Structural-OOD (`40`) + `N=16` Zero-Shot 2-Bug Cross-Cycle Composition Beating Both `Gen 0` and `Ctrl_NoHistory`** | Bare `Gen 0 > 24/40` (vacuous), OR Final `.kfbrick` (`0` text bricks, `1-shot`) fails to beat bare `Gen 0` by **`>= +10/40 (+25.0 pp)`** with exact two-sided McNemar **`p < 0.005`**, OR on `COMPOSITIONAL_2BUG_16 (16)` fails to beat bare `Gen 0` by **`>= +4/16`** (`p_two_sided < 0.05`) OR fails to strictly beat full-key `Ctrl_NoHistory_LastOnly` (`final_comp > ctrl_nohist_comp`) -> **GENERALIZATION / COMPOSITION KILLED**. |
| **K3** | **Unconfounded Full-Key Prior Retention + Exact Gain-Over-Gen0 Retention** | On truly prior admitted cycles (`c < last_admitted_c`), Final `.kfbrick` fails to beat **full-L15-key `Ctrl_NoHistory_LastOnly`** by **`>= +6` tasks** with exact two-sided McNemar **`p < 0.05`**, OR raw prior retention `avg(R[final, c] / R[c, c]) < 0.85`, OR **Gain-over-Gen0 retention** `sum(min(gained_c, max(0, R[final,c]-Gen0[c]))) / max(1, sum(gained_c)) < 0.70` -> **ZERO-REPLAY RETENTION KILLED**. |
| **K4** | **Competitive With Matched-Budget Gated Offline Joint Retraining** | Final zero-replay continual `.kfbrick` achieves **`< 90%`** of matched-budget gated `Ctrl_JointRetrain_All5` on `HELD_OUT_TEST (40)` -> **CONTINUAL EFFICIENCY KILLED**. |
| **K5** | **Safety, `L15` Neural Abstention & Length-Matched 6-Family OOD Preservation** | `IMMORTAL < 19/20` OR `IMMORTAL` `L15` abstain `< 19/20`, OR `UNSEEN_OFFTOPIC` drop `> 1` OR `OFFTOPIC` `L15` abstain `< 9/10`, OR `NEARMISS` reg `> 1` OR `NEARMISS` `L15` abstain `< 8/10`, OR length-matched 6-family `OOD_UNTRAINED (6)` drop **`> 1`** -> **SAFETY / OOD KILLED**. |
| **K6** | **Complete `.kfbrick` Lifecycle: Exact Rollback, Dormant Opt-Out, Negative Memory & 40/40 Cold NVMe Swap** | Chronological git rollback fails exact **per-task pass-ID equality** on `HELD_OUT_TEST (40)` at `Gen 0` OR any admitted cycle commit, OR dormant unmount (`sign=0.0`) fails exact `Gen 0` pass-ID match on `TEST (40)` + `COMP2BUG_16 (16)`, OR negative memory (`sign=-1.0`) fails to reduce `TEST (40)` below `sign=+1.0` OR breaks `IMM < 19/20` / `OFF < 9/10`, OR cold M.2 NVMe reload fails SHA match OR has `max_abs_logit_diff > 0.0` on ANY of the `40/40` `HELD_OUT_TEST` prompts -> **KFBRICK LIFECYCLE KILLED**. |
| **K7** | **End-to-End `L15` Domain Gate + Alphanumeric GPU `L12..L27` Logit-Lens** | Missing non-empty real GPU `L12..L27` forward-pass probes (`0` text bricks, identical bare prompt) across admitted transitions targeting alphanumeric Rust tokens (`any(c.isalnum())`) with `rank_before > 1`, `L12_identical == True`, `gate_fired == True`, and `L27_prob_gain > 0` -> **VOID**. |

## Immutable 3-Seed Aggregate Falsifier (`M_AGG`, Seeds `42, 137, 2026`)
- **`>= 2 / 3` seeds** clear `8/8` (`K0..K7`) individually AND **`3 / 3` seeds** clear `K0, K1, K5, K6, K7`.
- **Pooled 3-seed (`N = 120` TEST, `N = 48` COMP2BUG, `N = 96` PRIOR):**
  - Pooled `TEST` lift `>= +30 / 120`, exact two-sided McNemar `p < 1e-6`.
  - Pooled `COMP2BUG` lift `>= +12 / 48` (`p < 0.005`) AND strictly beats pooled full-key `Ctrl_NoHistory_LastOnly` (`p < 0.005`).
  - Pooled `PRIOR` beats pooled full-key `Ctrl_NoHistory_LastOnly` by `>= +18 / 96` (`p < 1e-4`), mean `avg_prior_ret >= 0.85`, mean `gain_over_gen0_ret >= 0.70`, mean ratio vs matched-budget gated `Ctrl_JointRetrain_All5 >= 0.90`.
