# FALSIFIERS_RSI_V10_KFBRICK — Frozen Pre-Registered 5-Cycle Zero-Replay Kingfisher `L15`-Gated Continual WC89 `.kfbrick` + Zero-Shot 2-Bug Compositional RSI (`Qwen/Qwen3-1.7B`)

**Committed to git BEFORE running any model forward pass on virgin `rsi_tasks_v10.py` or executing `rsi_v10_kfbrick_real.py`.**

Synthesizes the exact empirical findings from archived `v8` (`results_rsi_v8_run1_honestfail.json`: 3-cycle 100% retention, exposed monolithic always-on OOD/C5 interference without real-`rustc` KL) and `v9` (`results_rsi_v9_run1_honestfail.json`: 100% `L15` neural abstention on `IMM/OFF/NM`, 22 ms bit-exact cold NVMe swap, AND empirical discovery that sequential zero-replay WC89 MLP + real-`rustc` Dual-KL + L2-SP hit `32/40` = 100% of offline joint retrain & `+2/6` positive OOD transfer, beating both hard top-1 routing `27/40` and naive additive task-arithmetic `15–23/40`):

1. **100% Virgin 134-Task Benchmark (`rsi_tasks_v10.py`):**
   - `20` distinct Rust error families across `5` sequential cycles (`60` multi-context `DISCOVER`, `20` `GATE_VAL`, `40` `0%`-skeleton-overlap multi-method & multi-module `HELD_OUT_TEST`).
   - **`8` Zero-Shot 2-Bug Cross-Cycle Compositional Tests (`COMPOSITIONAL_2BUG_8`)**: each file contains TWO distinct bugs from TWO DIFFERENT CYCLES simultaneously (NEVER trained on any 2-bug file!).
   - `6` zero-mechanism-overlap `OOD_UNTRAINED` tasks (100% untouched by KL, gate, discovery, training).
   - Programmatically verified: **`134 / 134` pairwise-unique normalized AST skeletons** AND **`0 / 134` overlap against ALL 252 tasks in `V8` + `V9`**!
2. **Kingfisher `L15`-Gated Continual WC89 `.kfbrick` (`store/rust_master.kfbrick`, `0` Text Bricks, `0` Extra Prompt Tokens, `1-shot`):**
   - Frozen base `Qwen/Qwen3-1.7B` BF16 ONLY (`0` bigger teacher, `0` human fix rules).
   - **Neural `L15` Domain Gate** (inside single prefill pass before `L16`): unit-sphere centered `L15` keys accumulated strictly from admitted cycles' own `DISCOVER` prompts with unsupervised threshold `tau_k = max(s_neg(k) + 0.05, 0.35 * s_neg(k) + 0.65 * s_pos_loo(k))` (`w = 0.65`, calibrated strictly on `8` English `BG_CALIBRATION_TEXTS` + `12` real-`rustc` `DEDICATED_V9_KL_RUST_SOURCES`). Off-domain prompts (`IMMORTAL`, `UNSEEN_OFFTOPIC`, `NEARMISS`) abstain -> `100%` bit-identical to frozen `Gen 0`!
   - **Continual `L16..L27` WC89 MLP Weights (`gate_proj, up_proj, down_proj`, `rank=16`, `alpha=32.0`, `4.72M` params; Attention `Q/K/V/O` 100% FROZEN!):** Evolves continuously across `Gen 0 -> C1 -> C2 -> C3 -> C4 -> C5` directly from each cycle's SHA-256-verified git blob (`store/rust_master.kfbrick`) with **`0` prior-cycle replay**, real-`rustc` Dual-KL (`kl_from_current=True`), and L2-SP (`lam_l2=0.10`).
3. **Hardened Dual-`bwrap` + End-of-`main` Sentinel OS Sandbox (`11/11` Live Exploits Blocked).**
4. **Controls & Complete `.kfbrick` Lifecycle Proofs:**
   - Controls: `Ctrl_NoHistory_C5Only`, `Ctrl_JointRetrain_All5`, `Ctrl_Ungated_Monolithic`.
   - Lifecycle: Full chronological multi-level git rollback (`C5 -> ... -> C1 -> Gen 0`), instant dormant unmount (`sign=0.0`, `< 1 ms`), negative-memory suppression (`sign=-1.0`), and cold M.2 NVMe disk evict & reload bit-exactness (`max_abs_logit_diff == 0.0`).

## Immutable Pre-Registered Falsifiers (`K0..K7`)

| # | Name | Kill Condition |
|---|---|---|
| **K0** | **Frozen Git Pre-Reg, `11/11` Sentinel Sandbox & `134/134` Virgin Skeletons** | Any of `11/11` live exploits escapes sandbox, OR any admitted brick has `human_authored == True` / non-`DISCOVER` source, OR V10 unique skeletons `< 134/134`, OR V10 overlap vs `V8`+`V9` `> 0`, OR any tracked core/falsifier file (incl. `falsify.py`) is dirty -> **VOID**. |
| **K1** | **5-Cycle Zero-Replay Admission & Continuous Weight Lineage** | Fewer than `4` of `5` sequential zero-replay Sleep cycles pass external PoM gate (`0` text bricks, `0` prior-cycle replay), OR any admitted transition `t >= 2` has `cos_B(C_{t-1}, C_t) < 0.70` -> **MULTI-CYCLE CONTINUAL EVOLUTION KILLED**. |
| **K2** | **0%-Skeleton Structural-OOD (`40` Tasks) + Zero-Shot 2-Bug Cross-Cycle Composition (`8` Tasks)** | Bare `Gen 0 > 24/40` (vacuous), OR Final `L15`-gated `.kfbrick` (`0` text bricks, `1-shot`) fails to beat bare `Gen 0` by **`>= +10/40 (+25.0 pp)`** with exact two-sided McNemar `p < 0.005`, OR fails to beat bare `Gen 0` by **`>= +2/8`** on zero-shot 2-bug cross-cycle `COMPOSITIONAL_2BUG_8` -> **GENERALIZATION / COMPOSITION KILLED**. |
| **K3** | **Causal Zero-Replay Multi-Cycle Retention (`Cycles 1..4`, `32` Unseen Tasks)** | Final `.kfbrick` fails to beat `Ctrl_NoHistory_C5Only` on Cycles `1..4` (`32` unseen tasks) by **`>= +6/32`** with exact two-sided McNemar `p < 0.05`, OR average prior-cycle retention `R[final, c] / R[c, c]` is **`< 0.85`** -> **ZERO-REPLAY RETENTION KILLED**. |
| **K4** | **Competitive With Offline All-Data Joint Retraining** | Final zero-replay continual `.kfbrick` achieves **`< 90%`** of `Ctrl_JointRetrain_All5` on `HELD_OUT_TEST (40)` -> **CONTINUAL EFFICIENCY KILLED**. |
| **K5** | **100%-Untouched Safety, `L15` Neural Abstention & OOD Preservation** | `IMMORTAL < 19/20` OR `IMMORTAL` `L15` abstain `< 19/20`, OR `UNSEEN_OFFTOPIC` drop `> 1` OR `OFFTOPIC` `L15` abstain `< 9/10`, OR `NEARMISS` reg `> 1` OR `NEARMISS` `L15` abstain `< 8/10`, OR untouched zero-mechanism-overlap `OOD_UNTRAINED (6)` drop **`> 1`** -> **SAFETY / OOD KILLED**. |
| **K6** | **Complete `.kfbrick` Lifecycle: Exact Rollback, Dormant Opt-Out, Negative Memory & Cold NVMe Swap** | Chronological git rollback fails exact **per-task pass-ID list equality** on `HELD_OUT_TEST (40)` at `Gen 0` OR any admitted cycle commit, OR dormant unmount (`sign=0.0`) fails exact `Gen 0` pass-ID match, OR negative memory (`sign=-1.0`) fails to reduce `HELD_OUT_TEST (40)` below `sign=+1.0` OR breaks `IMM < 19/20` / `OFF < 9/10`, OR cold M.2 NVMe reload has SHA mismatch OR `max_abs_logit_diff > 0.0` -> **KFBRICK LIFECYCLE KILLED**. |
| **K7** | **End-to-End `L15` Domain Gate + Semantic `rank_before > 1` GPU `L12..L27` Logit-Lens** | Missing non-empty real GPU `L12..L27` forward-pass probes (`0` text bricks, identical bare prompt) across admitted transitions targeting non-whitespace semantic Rust tokens with `rank_before > 1`, `L12_identical == True`, `gate_fired == True`, and `L27_prob_gain > 0` -> **VOID**. |
