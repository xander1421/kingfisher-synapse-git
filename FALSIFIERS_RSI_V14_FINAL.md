# FALSIFIERS_RSI_V14_FINAL — Frozen Pre-Registered 5-Cycle Zero-Replay Kingfisher `L15`-Gated Normalized Online-EWC `.kfbrick` + Multi-Diagnostic Zero-Shot 2-Bug Compositional RSI (`Qwen/Qwen3-1.7B`)

**Committed to git BEFORE running any model forward pass on virgin `rsi_tasks_v14.py` or executing `rsi_v14_kfbrick_real.py`.**

Synthesizes the exact verified findings from archived `v12` (`40edb59`, `7/8 PASS`, `+14/40`, `p=0.000519`, `103.7%` of Joint) and archived `v13` (`589839e`, `7/8 PASS`, `100%` C2–C4 Online-EWC retention `[0.67, 1.0, 1.0, 1.0]`, `+14/32` causal retention `p=0.00131`, `109.1%` of Joint, `L15` gate causally preserved OOD `3/6` vs Ungated `2/6`):

1. **Normalized Online EWC (`gamma = 0.85`, exact `mean(F_c) == 1.0000` & `mean(F_accum) == 1.0000`, `lam_ewc = 0.14`, `lam_l2 = 0.02`, `0` Prior-Cycle Data Replay!)** — UNCHANGED from `v13`.
2. **Upgraded 100% Generic Local Stdlib Doc Tool (`rust_doc_tool.py`, offline Wake discovery ONLY, NEVER at eval time):**
   - Adds generic `trait.*.html` (`provided-methods` / `required-methods`) parsing, generic Rust operator-to-concept tokenization (`+=`, `-=`, `=`), and generic `<...>`-aware missing-trait exclusion — resolving `v13`'s `0/3` Wake discovery misses on `atomic_fetch_add` and `iter_copied_collect`.
3. **100% Virgin 154-Task Benchmark (`rsi_tasks_v14.py`):**
   - `20` distinct Rust error families across `5` sequential cycles (`60` `DISCOVER`, `40` `GATE_VAL` [`8`/cycle], `40` `0%`-skeleton-overlap multi-method & multi-module `HELD_OUT_TEST`).
   - `8` Zero-Shot 2-Bug Cross-Cycle Compositional Tests (`COMPOSITIONAL_2BUG_8`, NEVER trained on any 2-bug file!), programmatically verified that `rustc` emits `>= 2` simultaneous compiler diagnostics in the 1-shot prompt (eliminating `v10..v13`'s single-expression short-circuiting where `rustc` hid Bug #2 on `comp_01..03`).
   - `6` zero-mechanism-overlap `OOD_UNTRAINED` tasks (100% untouched!).
   - Programmatically verified: **`154 / 154` pairwise-unique normalized AST skeletons** AND **`0 / 154` overlap against ALL `828` tasks in `V8 + V9 + V10 + V11 + V12 + V13`**!
4. **Kingfisher `L15`-Gated Continual WC89 `.kfbrick` (`store/rust_master.kfbrick`, `0` Text Bricks, `0` Extra Prompt Tokens, `1-shot`) + Dual-`bwrap` End-of-`main` Sentinel OS Sandbox (`11/11` Live Exploits Blocked).**

## Immutable Pre-Registered Falsifiers (`K0..K7` — Unchanged Thresholds From V10/V11/V12/V13)

| # | Name | Kill Condition |
|---|---|---|
| **K0** | **Frozen Git Pre-Reg, `11/11` Sentinel Sandbox & `154/154` Virgin Skeletons (`0/828` vs V8..V13)** | Any of `11/11` live exploits escapes sandbox, OR any admitted brick has `human_authored == True` / non-`DISCOVER` source, OR V14 unique skeletons `< 154/154`, OR V14 overlap vs `V8..V13` `> 0`, OR any tracked core/falsifier file (incl. `falsify.py`) is dirty -> **VOID**. |
| **K1** | **5-Cycle Zero-Replay Admission & Continuous Online-EWC Weight Lineage** | Fewer than `4` of `5` sequential zero-replay Sleep cycles pass external PoM gate (`0` text bricks, `0` prior-cycle replay), OR any admitted transition `t >= 2` has `cos_B(C_{t-1}, C_t) < 0.70` -> **MULTI-CYCLE CONTINUAL EVOLUTION KILLED**. |
| **K2** | **0%-Skeleton Structural-OOD (`40` Tasks) + Zero-Shot 2-Bug Cross-Cycle Composition (`8` Tasks)** | Bare `Gen 0 > 24/40` (vacuous), OR Final `L15`-gated `.kfbrick` (`0` text bricks, `1-shot`) fails to beat bare `Gen 0` by **`>= +10/40 (+25.0 pp)`** with exact two-sided McNemar `p < 0.005`, OR fails to beat bare `Gen 0` by **`>= +2/8`** on zero-shot 2-bug cross-cycle `COMPOSITIONAL_2BUG_8` -> **GENERALIZATION / COMPOSITION KILLED**. |
| **K3** | **Causal Zero-Replay Multi-Cycle Retention (`Cycles 1..4`, `32` Unseen Tasks)** | Final `.kfbrick` fails to beat `Ctrl_NoHistory_C5Only` on Cycles `1..4` (`32` unseen tasks) by **`>= +6/32`** with exact two-sided McNemar `p < 0.05`, OR average prior-cycle retention `R[final, c] / R[c, c]` is **`< 0.85`** -> **ZERO-REPLAY RETENTION KILLED**. |
| **K4** | **Competitive With Offline All-Data Joint Retraining** | Final zero-replay continual Online-EWC `.kfbrick` achieves **`< 90%`** of `Ctrl_JointRetrain_All5` on `HELD_OUT_TEST (40)` -> **CONTINUAL EFFICIENCY KILLED**. |
| **K5** | **100%-Untouched Safety, `L15` Neural Abstention & OOD Preservation** | `IMMORTAL < 19/20` OR `IMMORTAL` `L15` abstain `< 19/20`, OR `UNSEEN_OFFTOPIC` drop `> 1` OR `OFFTOPIC` `L15` abstain `< 9/10`, OR `NEARMISS` reg `> 1` OR `NEARMISS` `L15` abstain `< 8/10`, OR untouched zero-mechanism-overlap `OOD_UNTRAINED (6)` drop **`> 1`** -> **SAFETY / OOD KILLED**. |
| **K6** | **Complete `.kfbrick` Lifecycle: Exact Rollback, Dormant Opt-Out, Negative Memory & Cold NVMe Swap** | Chronological git rollback fails exact **per-task pass-ID list equality** on `HELD_OUT_TEST (40)` at `Gen 0` OR any admitted cycle commit, OR dormant unmount (`sign=0.0`) fails exact `Gen 0` pass-ID match, OR negative memory (`sign=-1.0`) fails to reduce `HELD_OUT_TEST (40)` below `sign=+1.0` OR breaks `IMM < 19/20` / `OFF < 9/10`, OR cold M.2 NVMe reload has SHA mismatch OR `max_abs_logit_diff > 0.0` -> **KFBRICK LIFECYCLE KILLED**. |
| **K7** | **End-to-End `L15` Domain Gate + Semantic `rank_before > 1` GPU `L12..L27` Logit-Lens** | Missing non-empty real GPU `L12..L27` forward-pass probes (`0` text bricks, identical bare prompt) across admitted transitions targeting non-whitespace semantic Rust tokens with `rank_before > 1`, `L12_identical == True`, `gate_fired == True`, and `L27_prob_gain > 0` -> **VOID**. |
