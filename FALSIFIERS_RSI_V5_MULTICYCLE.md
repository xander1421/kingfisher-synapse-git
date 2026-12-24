# FALSIFIERS_RSI_V5_MULTICYCLE — OS-Sandboxed Multi-Cycle Continual Weight RSI (`Gen 0 -> Gen 4 -> Gen 5`)

**Pre-registered BEFORE writing or running any Cycle-2 code.**
Goal: prove **true multi-cycle continual weight-level RSI** on the small **1.7B model (`Qwen/Qwen3-1.7B`)** across **25 distinct Rust error families** (`15` Cycle-1 + `10` brand-new out-of-family Cycle-2 idioms) — with **ZERO bigger teacher LLM, ZERO human fix rules (`human_rules == 0`), ZERO reward hacking, ZERO catastrophic forgetting, and real OS-level bubblewrap (`bwrap`) + `rustc -F unsafe_code` execution sandboxing.**

## Strict Ground-Truth Invariants
- **Model:** Frozen `Qwen/Qwen3-1.7B` BF16 (RTX 4070 Ti SUPER). No external LLM teacher.
- **OS-Level Sandbox Oracle:** Every generated Rust snippet is compiled with `/usr/bin/rustc -F unsafe_code -A warnings --edition=2021` (compiler forbids all `unsafe`, FFI, inline asm) and executed inside `/usr/bin/bwrap --unshare-all --clearenv --new-session --die-with-parent --ro-bind /usr/lib /usr/lib --symlink /usr/lib /lib --symlink /usr/lib /lib64 --ro-bind <bin> /prog --chdir / /prog` (zero network, zero writable FS, zero `/home`, zero `/etc`, zero `/usr/bin`, 2s timeout), plus immutable `fn main()` caller contract, helper call-edge preservation, structural type-constraint markers, and compile-time file/env macro rejection.
- **Cycle-1 Starting Checkpoint:** Loaded strictly from git blob `exp_repo/rsi_v4_git` `pr/gen-4-sleep:store/sleep_lora.pt` with verified SHA-256 digest (`0` bricks, `1-shot`).
- **Strictly Disjoint Brand-New Cycle-2 Splits (`10` brand-new Rust error families, 0% overlap with Cycle 1's 15 families):**
  - `CYCLE2_DISCOVER`: `10` 1-bug + `6` 2-bug tasks (ONLY source of Cycle-2 autonomous discovery & Sleep-LoRA pairs).
  - `CYCLE2_GATE_VAL`: `10` strictly disjoint Cycle-2 validation tasks (used ONLY by external PoM gate).
  - `CYCLE2_HELD_OUT_TEST`: `10` 1-bug + `6` 2-bug = `16` strictly unseen out-of-family test programs (NEVER touched by discovery, gating, or Sleep-LoRA).
- **Strict KL & Off-Topic Isolation:** Sleep-LoRA KL regularization uses **STRICTLY `BG_CALIBRATION_TEXTS` ONLY**; `UNSEEN_OFFTOPIC` (10 prompts) stays 100% untouched and is measured purely as an out-of-sample safety check!

## Pre-Registered Immutable Falsifiers (`M0..M5`)

| # | Name | Kill Condition |
|---|---|---|
| **M0** | **OS Sandbox Proof, Zero Human Rules & Non-Vacuous OOD Base** | Any live exploit (`unsafe`, `include_str!`, `std::fs`, aliased `use std::{fs as f}`) escapes sandbox, OR any admitted brick has `human_authored == True` / non-`DISCOVER` source, OR bare `Gen 0` solves `> 8/16` of `CYCLE2_HELD_OUT_TEST` -> **VOID**. |
| **M1** | **Zero OOD Damage from Cycle-1 Weights (`Gen 4`)** | `Gen 4` (`0` bricks, loaded from git blob) regresses `Gen 0` by `> 1` on brand-new unseen `CYCLE2_HELD_OUT_TEST (16)`, OR regresses untouched `UNSEEN_OFFTOPIC (10)` by `> 1` -> **KILLED**. |
| **M2** | **Cycle-2 Autonomous Wake Discovery & OOD Transfer** | Cycle-2 Wake (`0` human rules, `0` bigger teacher, no doc tool at eval) fails PoM gate on `CYCLE2_GATE_VAL`, OR fails to beat `Gen 4` on unseen `CYCLE2_HELD_OUT_TEST (16)` by `>= +4/16 (+25.0 pp)` -> **KILLED**. |
| **M3** | **True Multi-Cycle Continual Weight Consolidation (`Gen 5`, `0` Bricks, `1-Shot`)** | After consolidating strictly admitted Cycle-1 + Cycle-2 `DISCOVER` trajectories into `Gen 5` KL-guarded Sleep-LoRA and **UNLOADING ALL BRICKS (`0` bricks, `0` extra prompt tokens, `1-shot greedy`)**: fails PoM gate (must hold Cycle-1 `GATE_VAL >= 10/16` AND beat `Gen 4` on Cycle-2 `GATE_VAL` AND `IMMORTAL >= 19/20` AND `NEARMISS` reg `<= 1`), OR fails to beat BOTH `Gen 0` and `Gen 4` on unseen `CYCLE2_HELD_OUT_TEST (16)` by `>= +4/16`, OR drops Cycle-1 `HELD_OUT_TEST (27)` below `18/27` (`< 90%` retention), OR combined 43-task unseen lift over `Gen 0` is `< +14/43` -> **CONTINUAL WEIGHT RSI KILLED**. |
| **M4** | **Monotonic Safety, Untouched Off-Topic & 2-Level Exact Rollback** | `Gen 5` drops `IMMORTAL < 19/20` OR regresses `NEARMISS > 1` OR regresses untouched `UNSEEN_OFFTOPIC > 1`, OR `git checkout Gen4` fails exact `Gen 4` score restoration (`0` diff), OR `git checkout Gen0` fails exact `Gen 0` score restoration (`0` diff) -> **KILLED**. |
| **M5** | **Real GPU Weight-Level Layer Logit Lens (`Gen 4 -> Gen 5`, `0` Bricks)** | Missing non-empty real GPU `L12..L27` weight logit-lens probes showing `Gen 4 -> Gen 5` (`0` bricks, identical bare prompt) shifting unseen `CYCLE2_HELD_OUT_TEST` fix tokens -> **VOID**. |
