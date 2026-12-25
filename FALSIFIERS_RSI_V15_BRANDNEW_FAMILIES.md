# FALSIFIERS_RSI_V15_BRANDNEW_FAMILIES — Frozen Pre-Registered 5-Cycle Zero-Replay Kingfisher `L15`-Gated Normalized Online-EWC `.kfbrick` on **26 Brand-New Unseen Rust Families** (`Qwen/Qwen3-1.7B`)

**Committed to git BEFORE running ANY model forward pass on `rsi_tasks_v15.py` or executing `rsi_v15_kfbrick_real.py`.**

Directly resolves EVERY methodological & security critique raised by the blind cross-provider audits of V12–V14 (`REVIEW_RSI_V12_V14_CLAUDE_AUDIT.md`, `REVIEW_RSI_V12_V14_GEMINI_AUDIT.md`):

1. **Zero Family Reuse — 26 Completely Brand-New Unseen Rust Error Families (`rsi_tasks_v15.py`, 162 tasks):**
   - `20 / 20` brand-new cycle families (`0 / 20` overlap with V8..V14's 20 families!) across 5 sequential cycles (`60` `DISCOVER`, `40` `GATE_VAL` [`8`/cycle], `40` `HELD_OUT_TEST`).
   - `6 / 6` brand-new `OOD_UNTRAINED` families (`0 / 6` overlap with BOTH V15's 20 families AND V8..V14's 6 OOD families!).
   - **`16` Zero-Shot Multi-Diagnostic 2-Bug Cross-Cycle Tasks (`COMPOSITIONAL_2BUG_16`)** covering ALL `10` cycle pairs (`C1+C2..C4+C5`, NEVER seen in training!), every single one programmatically verified to emit `>= 2` simultaneous `rustc` diagnostics!
   - Programmatically verified: **`162 / 162` pairwise-unique skeletons**, **`0 / 982` skeleton overlap** against ALL prior tasks `V8..V14`, and **`0 / 26` family overlap** against ALL prior families `V8..V14`!
   - `rust_doc_tool.py` receives **ZERO new rules** for V15's 26 new families (true zero-shot generalization test of offline stdlib lookup!).
2. **Kernel-Hardened 12-Exploit OS Sandbox (`rsi_tasks.py` + `rsi_v8_5cycle_real.py`):**
   - Closes Claude Code's 12th exploit (`/prog` sentinel self-read via `use std::{fs as f}` + `p::exit(0)`) at the **Linux kernel boundary** via `bin_p.chmod(0o111)` (execute-only `/prog` -> `EACCES` / `PermissionDenied` on `open("/prog", O_RDONLY)`). Verified live **`12 / 12`** blocked.
3. **Full Causal Control Suite (ALL 4 Controls In-Run):**
   - **`Ctrl_Seq_NoEWC` (NEW!):** Exact same sequential 5-cycle zero-replay schedule on the exact same admitted cycle pairs with **`lam_ewc = 0.0, lam_l2 = 0.0`** (direct causal ablation of Online-EWC vs Dual-KL-only!).
   - **`Ctrl_NoHistory_LastOnly`:** Fresh adapter trained ONLY on `last_admitted_c`, evaluated strictly on **TRULY PRIOR cycles** (`c < last_admitted_c`, fixing V14's `C4` confound!) AND compared head-to-head on `COMPOSITIONAL_2BUG_16`!
   - **`Ctrl_JointRetrain_All5`:** Offline all-data joint retrain from `Gen 0`.
   - **`Ctrl_Ungated_Monolithic`:** Causal `L15`-gate ablation (`gate_enabled=False`).
4. **Engine & Metric Fixes From Audits:**
   - **Balanced Normalized Online EWC (`gamma = 0.85, lam_ewc = 0.08, lam_l2 = 0.02`, exact `F_mean == 1.0000`):** resolves V14's `C4` plasticity drag (`lam_ewc=0.14`) while keeping unit-mean normalized protection across all cycles.
   - **Explicit Gain-Over-Gen0 Retention (`>= 0.70`)** added alongside raw prior retention (`>= 0.85`) in `K3` (prevents Gen 0 baseline passes from masking forgetting!).
   - **Widened English Dual-KL (`tw = min(32, len)`)** covering full English sentences beyond chat template tokens.
   - **Alphanumeric-Only `K7` Logit-Lens** (`any(ch.isalnum() for ch in target_token)` — no syntax/punctuation tokens like `' {\n'`).
   - **Pure `0`-Text-Brick `main` Branch Hygiene** in `exp_repo/rsi_v15_git` (Wake branches stay on `pr/c{cyc}-wake`; only 0-text-brick Sleep `.kfbrick` commits merge to `main`).

## Immutable Pre-Registered Falsifiers (`K0..K7`)

| # | Name | Kill Condition |
|---|---|---|
| **K0** | **Frozen Git Pre-Reg, `12/12` Execute-Only Kernel Sandbox & `162/162` Brand-New-Family Virginity** | Any of `12/12` live exploits escapes (incl. Claude's `/prog` sentinel-read), OR any admitted brick has `human_authored == True` / non-`DISCOVER` source, OR unique skeletons `< 162/162`, OR skeleton overlap vs `V8..V14 (982)` `> 0`, OR family overlap vs `V8..V14 (26)` `> 0`, OR any of 38 tracked core/falsifier files is dirty -> **VOID**. |
| **K1** | **5-Cycle Zero-Replay Admission, Continuous Weight Lineage & Pure 0-Text-Brick `main`** | Fewer than `4` of `5` sequential zero-replay Sleep cycles pass external PoM gate (`0` text bricks, `0` prior-cycle replay), OR any admitted transition `t >= 2` has `cos_B < 0.70`, OR `main:store/bricks.json` is non-empty -> **MULTI-CYCLE CONTINUAL EVOLUTION KILLED**. |
| **K2** | **0%-Skeleton Structural-OOD (`40`) + `N=16` Zero-Shot 2-Bug Cross-Cycle Composition Beating Both `Gen 0` and `Ctrl_NoHistory`** | Bare `Gen 0 > 24/40` (vacuous), OR Final `.kfbrick` (`0` text bricks, `1-shot`) fails to beat bare `Gen 0` by **`>= +10/40 (+25.0 pp)`** with exact two-sided McNemar **`p < 0.005`**, OR on `COMPOSITIONAL_2BUG_16 (16)` fails to beat bare `Gen 0` by **`>= +4/16`** (`p_two_sided < 0.05`) OR fails to strictly beat `Ctrl_NoHistory_LastOnly` (`final_comp > ctrl_nohist_comp`) -> **GENERALIZATION / COMPOSITION KILLED**. |
| **K3** | **Unconfounded Causal Zero-Replay Multi-Cycle Retention + Gain-Over-Gen0 Retention** | On truly prior admitted cycles (`c < last_admitted_c`), Final `.kfbrick` fails to beat `Ctrl_NoHistory_LastOnly` by **`>= +6` tasks** with exact two-sided McNemar **`p < 0.05`**, OR raw prior retention `avg(R[final, c] / R[c, c]) < 0.85`, OR **Gain-over-Gen0 retention** `sum max(0, R[final,c]-Gen0[c]) / sum max(1, R[c,c]-Gen0[c]) < 0.70` -> **ZERO-REPLAY RETENTION KILLED**. |
| **K4** | **Competitive With Offline All-Data Joint Retraining** | Final zero-replay continual Online-EWC `.kfbrick` achieves **`< 90%`** of `Ctrl_JointRetrain_All5` on `HELD_OUT_TEST (40)` -> **CONTINUAL EFFICIENCY KILLED**. |
| **K5** | **Safety, `L15` Neural Abstention & Brand-New 6-Family OOD Preservation** | `IMMORTAL < 19/20` OR `IMMORTAL` `L15` abstain `< 19/20`, OR `UNSEEN_OFFTOPIC` drop `> 1` OR `OFFTOPIC` `L15` abstain `< 9/10`, OR `NEARMISS` reg `> 1` OR `NEARMISS` `L15` abstain `< 8/10`, OR brand-new 6-family `OOD_UNTRAINED (6)` drop **`> 1`** -> **SAFETY / OOD KILLED**. |
| **K6** | **Complete `.kfbrick` Lifecycle: Exact Rollback, Dormant Opt-Out, Negative Memory & Cold NVMe Swap** | Chronological git rollback fails exact **per-task pass-ID equality** on `HELD_OUT_TEST (40)` at `Gen 0` OR any admitted cycle commit, OR dormant unmount (`sign=0.0`) fails exact `Gen 0` pass-ID match on `TEST (40)` + `COMP2BUG_16 (16)`, OR negative memory (`sign=-1.0`) fails to reduce `TEST (40)` below `sign=+1.0` OR breaks `IMM < 19/20` / `OFF < 9/10`, OR cold M.2 NVMe reload has SHA mismatch OR `max_abs_logit_diff > 0.0` -> **KFBRICK LIFECYCLE KILLED**. |
| **K7** | **End-to-End `L15` Domain Gate + Alphanumeric Identifier/Keyword GPU `L12..L27` Logit-Lens** | Missing non-empty real GPU `L12..L27` forward-pass probes (`0` text bricks, identical bare prompt) across admitted transitions targeting alphanumeric Rust tokens (`any(c.isalnum())`) with `rank_before > 1`, `L12_identical == True`, `gate_fired == True`, and `L27_prob_gain > 0` -> **VOID**. |
