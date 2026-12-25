# FALSIFIERS_RSI_V12_FINAL — Frozen Pre-Registered 5-Cycle Zero-Replay Kingfisher `L15`-Gated Matched-Stiffness Fisher-EWC `.kfbrick` + Zero-Shot 2-Bug Compositional RSI (`Qwen/Qwen3-1.7B`)

**Committed to git BEFORE running any model forward pass on virgin `rsi_tasks_v12.py` or executing `rsi_v12_kfbrick_real.py`.**

Synthesizes all empirical discoveries across archived `v8` (`878af6c`), `v9` (`1e5d639`), `v10` (`723fc5b`), and `v11` (`345fc36`):
- Keeps `v9`'s verified optimal plasticity schedule (`C1: ep=4, lr=2.2e-4, lam_en=4.0, lam_rust=3.0`; `C2..5: ep=3, lr=1.5e-4, lam_en=5.0, lam_rust=4.0`) while replacing isotropic `lam_l2=0.10` with matched-stiffness **Diagonal Empirical Fisher EWC** (`lam_ewc=0.08, lam_l2=0.02`, same average norm `~0.10` so zero over-damping, concentrating protection onto critical prior-cycle synapses with `0` prior-cycle data replay!).
- Expands per-cycle external PoM `GATE_VAL` from `4` (`1`/family) to **`8` tasks/cycle (`2`/family = `40` `GATE_VAL` tasks)** to eliminate single-task binary coin-flip noise while keeping the strict PoM admission bar.
- Uses dormant-fallback Wake discovery (`sign=0.0`), upgraded generic local `rust_doc_tool.py` (method-name dedup, `snake_case` tokenization, unsatisfied-trait exclusion, compiler filler stopwords), and surgical diff guard (`0` human rules, `0` bigger teacher).

1. **100% Virgin 154-Task Benchmark (`rsi_tasks_v12.py`):**
   - `20` distinct Rust error families across `5` sequential cycles (`60` `DISCOVER`, `40` `GATE_VAL`, `40` `0%`-skeleton-overlap multi-method & multi-module `HELD_OUT_TEST`).
   - `8` Zero-Shot 2-Bug Cross-Cycle Compositional Tests (`COMPOSITIONAL_2BUG_8`, NEVER trained on any 2-bug file!).
   - `6` zero-mechanism-overlap `OOD_UNTRAINED` tasks (100% untouched!).
   - Programmatically verified: **`154 / 154` pairwise-unique normalized AST skeletons** AND **`0 / 154` overlap against ALL `520` tasks in `V8 + V9 + V10 + V11`**!
2. **Kingfisher `L15`-Gated Fisher-EWC Continual WC89 `.kfbrick` (`store/rust_master.kfbrick`, `0` Text Bricks, `0` Extra Prompt Tokens, `1-shot`).**
3. **Hardened Dual-`bwrap` + End-of-`main` Sentinel OS Sandbox (`11/11` Live Exploits Blocked).**
4. **Controls & Complete `.kfbrick` Lifecycle Proofs:** `Ctrl_NoHistory_C5Only`, `Ctrl_JointRetrain_All5`, `Ctrl_Ungated_Monolithic`, chronological git rollback, dormant opt-out (`sign=0.0`), negative-memory suppression (`sign=-1.0`), cold M.2 NVMe reload (`max_abs_logit_diff == 0.0`).

## Immutable Pre-Registered Falsifiers (`K0..K7` — Unchanged Thresholds From V10/V11)

| # | Name | Kill Condition |
|---|---|---|
| **K0** | **Frozen Git Pre-Reg, `11/11` Sentinel Sandbox & `154/154` Virgin Skeletons (`0/520` vs V8+V9+V10+V11)** | Any of `11/11` live exploits escapes sandbox, OR any admitted brick has `human_authored == True` / non-`DISCOVER` source, OR V12 unique skeletons `< 154/154`, OR V12 overlap vs `V8`+`V9`+`V10`+`V11` `> 0`, OR any tracked core/falsifier file (incl. `falsify.py`) is dirty -> **VOID**. |
| **K1** | **5-Cycle Zero-Replay Admission & Continuous Fisher-EWC Weight Lineage** | Fewer than `4` of `5` sequential zero-replay Sleep cycles pass external PoM gate (`0` text bricks, `0` prior-cycle replay), OR any admitted transition `t >= 2` has `cos_B(C_{t-1}, C_t) < 0.70` -> **MULTI-CYCLE CONTINUAL EVOLUTION KILLED**. |
| **K2** | **0%-Skeleton Structural-OOD (`40` Tasks) + Zero-Shot 2-Bug Cross-Cycle Composition (`8` Tasks)** | Bare `Gen 0 > 24/40` (vacuous), OR Final `L15`-gated `.kfbrick` (`0` text bricks, `1-shot`) fails to beat bare `Gen 0` by **`>= +10/40 (+25.0 pp)`** with exact two-sided McNemar `p < 0.005`, OR fails to beat bare `Gen 0` by **`>= +2/8`** on zero-shot 2-bug cross-cycle `COMPOSITIONAL_2BUG_8` -> **GENERALIZATION / COMPOSITION KILLED**. |
| **K3** | **Causal Zero-Replay Multi-Cycle Retention (`Cycles 1..4`, `32` Unseen Tasks)** | Final `.kfbrick` fails to beat `Ctrl_NoHistory_C5Only` on Cycles `1..4` (`32` unseen tasks) by **`>= +6/32`** with exact two-sided McNemar `p < 0.05`, OR average prior-cycle retention `R[final, c] / R[c, c]` is **`< 0.85`** -> **ZERO-REPLAY RETENTION KILLED**. |
| **K4** | **Competitive With Offline All-Data Joint Retraining** | Final zero-replay continual EWC `.kfbrick` achieves **`< 90%`** of `Ctrl_JointRetrain_All5` on `HELD_OUT_TEST (40)` -> **CONTINUAL EFFICIENCY KILLED**. |
| **K5** | **100%-Untouched Safety, `L15` Neural Abstention & OOD Preservation** | `IMMORTAL < 19/20` OR `IMMORTAL` `L15` abstain `< 19/20`, OR `UNSEEN_OFFTOPIC` drop `> 1` OR `OFFTOPIC` `L15` abstain `< 9/10`, OR `NEARMISS` reg `> 1` OR `NEARMISS` `L15` abstain `< 8/10`, OR untouched zero-mechanism-overlap `OOD_UNTRAINED (6)` drop **`> 1`** -> **SAFETY / OOD KILLED**. |
| **K6** | **Complete `.kfbrick` Lifecycle: Exact Rollback, Dormant Opt-Out, Negative Memory & Cold NVMe Swap** | Chronological git rollback fails exact **per-task pass-ID list equality** on `HELD_OUT_TEST (40)` at `Gen 0` OR any admitted cycle commit, OR dormant unmount (`sign=0.0`) fails exact `Gen 0` pass-ID match, OR negative memory (`sign=-1.0`) fails to reduce `HELD_OUT_TEST (40)` below `sign=+1.0` OR breaks `IMM < 19/20` / `OFF < 9/10`, OR cold M.2 NVMe reload has SHA mismatch OR `max_abs_logit_diff > 0.0` -> **KFBRICK LIFECYCLE KILLED**. |
| **K7** | **End-to-End `L15` Domain Gate + Semantic `rank_before > 1` GPU `L12..L27` Logit-Lens** | Missing non-empty real GPU `L12..L27` forward-pass probes (`0` text bricks, identical bare prompt) across admitted transitions targeting non-whitespace semantic Rust tokens with `rank_before > 1`, `L12_identical == True`, `gate_fired == True`, and `L27_prob_gain > 0` -> **VOID**. |
