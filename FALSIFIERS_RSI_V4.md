# FALSIFIERS_RSI_V4 — Small-Model (1.7B) Tool-Grounded Autonomous RSI + Sleep Weight Consolidation

**Pre-registered BEFORE writing or running any v4 code.**
Goal: make the **small 1.7B model (`Qwen/Qwen3-1.7B`)** genuinely level up on real `/usr/bin/rustc` engineering — **ZERO bigger teacher LLM, ZERO human-authored fix rules (`human_rules == 0`), ZERO reward hacking, ZERO test leakage.**

## Strict Ground-Truth Invariants (Inherited from v3)
- **Model:** Frozen `Qwen/Qwen3-1.7B` BF16 (RTX 4070 Ti SUPER). No external LLM teacher.
- **Strict Anti-Reward-Hacking Oracle:** Real `/usr/bin/rustc -A warnings --edition=2021` compile + native binary execution (`exit 0`, timeout `2s`) + immutable normalized `fn main()` caller contract + preserved intra-file helper `calls` edges + disallowed `std::fs`/`std::process`.
- **Offline Discovery Tool (Generic, Zero Task Hardcoding):** ONLY during offline `autonomous_discover`, `Qwen3-1.7B` may read generic BM25 excerpts from local `/usr/bin/rustc --explain <E0xxx>` and the locally installed Rust stdlib docs (`$SYSROOT/share/doc/rust/html/std/`) indexed strictly by error codes and stdlib module/type names present in the compiler diagnostic. **NEVER available during inference (`Gen 0..4`, `GATE_VAL`, `NEARMISS`, `HELD_OUT_TEST`)!**
- **Strict 3-Way Data Split:**
  - `DISCOVER`: `15` 1-bug + `12` 2-bug tasks (only source of autonomous discovery & Sleep-LoRA training trajectories).
  - `GATE_VAL`: `16` strictly disjoint validation tasks (`10` 1-bug + `6` 2-bug) + `10` `NEARMISS` + `20` `IMMORTAL` pins (used ONLY by external PoM verifier gate).
  - `HELD_OUT_TEST`: `27` strictly unseen programs (`15` 1-bug + `12` 2-bug, unchanged from v1–v3, NEVER touched by discovery, gating, or Sleep-LoRA).

## Pre-Registered Immutable Falsifiers (`R0..R4` Unchanged + New `R5` Weight-Level Gain!)

| # | Name | Kill Condition |
|---|---|---|
| **R0** | **Zero Human Rules, Zero Cheats & Non-Vacuous Base** | Any admitted brick has `human_authored == True` OR violates strict structural oracle, OR `Gen 0` solves `> 15/27` of `HELD_OUT_TEST` -> **VOID**. |
| **R1** | **Autonomous Discovery & Unseen Transfer (`Gen 1 > Gen 0`)** | `Gen 1` (1-brick, 1-shot, no doc tool at eval) fails PoM gate OR fails to beat `Gen 0` on unseen `HELD_OUT_TEST` by `>= +4/27` (`+14.8 pp`) -> **KILLED**. |
| **R2** | **True Multi-Generation Recursion (`Gen 2/3 > Gen 1 > Gen 0`)** | Neither admitted `Gen 2` nor admitted `Gen 3` beats `Gen 1` on unseen `HELD_OUT_TEST` by `>= +3/27`, OR `Gen 3` fails to beat matched-budget bare `Ctrl_Gen0_Cascade2` by `>= +4/27` -> **RECURSION KILLED**. |
| **R3** | **Monotonic Safety, PoM & Exact Rollback** | Any admitted generation (`Gen 1..4`) drops `IMMORTAL < 19/20` OR regresses `NEARMISS > 1` vs `Gen 0`, OR `git checkout <Gen 0>` fails to restore exact `Gen 0` score (`0` diff) -> **KILLED**. |
| **R4** | **Real Compiler + GPU Layer Logit Lens** | Missing real compiler failure taxonomy or real GPU `L12..L27` logit-lens probes across admitted transitions -> **VOID**. |
| **R5** | **Sleep Weight Consolidation (`Gen 4` Base Weights Upgrade, `0` Bricks!)** | After distilling verified `DISCOVER` fixes into KL-guarded LoRA on `Qwen3-1.7B` and **UNLOADING ALL BRICKS (`0` bricks, `0` extra prompt tokens, `1-shot greedy`)**: fails PoM gate, OR fails to beat `Gen 0` (`1-shot`) on unseen `HELD_OUT_TEST` by `>= +5/27 (+18.5 pp)`, OR drops `IMMORTAL < 19/20`, OR regresses `NEARMISS > 1` -> **WEIGHT CONSOLIDATION KILLED**. |
