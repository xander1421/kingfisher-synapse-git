# Pre-Registered Falsifiers — RSI v20: Scaled Federated `Qwen/Qwen3-4B` (Linux CUDA × Mac M4 Pro MPS) + Composable 5-Brick `Ministral-3-3B` Lego-MoE + 3-Way `S283 KFLO v2`

Committed to git BEFORE any `RSI v20` brick training or evaluation.
Follows honest archive of `RSI v19` (`aae1140`: `S0` & `S5` PASS; `S1..S4` HONEST_FAIL due to `Qwen3.5-4B` unfused DeltaNet fallback and `Ministral-3-3B` monolithic `rank=16` 5-cycle cross-bleed).

## Scope & Strict Invariants
- **Hardened Verifier (`sandbox_v2.py`):** Lexically sound Rust scanner blocking **16/16 exploits** (including V17 blind-audit catches #15 & #16), two-stage crate/harness 96-bit sentinel isolation.
- **Zero Human Fix Rules, Zero Bigger Teacher, Zero Cross-Cycle Replay:** All weight updates come strictly from each model's own `rustc`-verified self-discoveries (temperature search + frozen `c13e5b4` `rust_doc_tool.py` / `rustc --explain` only).
- **Scaled Pure-Attention BF16 Anchors (Zero Quantization):**
  1. **`Qwen/Qwen3-4B`** (`1cfa9a7208912126459214e8b04321603b3df60c`, 36L/2560H, `8.06 GB` BF16 — 2.35× larger than V17's `1.7B`, identical snapshot cached on BOTH physical hosts; verified `Gen 0`: `TEST40=15/40 [4,4,4,1,2]`, `A=8/16`, `B=7/24`, `COMP16=1/16`, `OOD6=5/6`, `IMM=20/20`, `OFF=10/10`):
     - **Linux RTX 4070 Ti SUPER (`16 GB VRAM`, `x86_64 CUDA`):** trains `brick_A_qwen3_4b_linux_cuda.kfbrick` strictly on Cycles `1..2` (`0` exposure to Cycles `3..5`).
     - **MacBook Pro Apple M4 Pro (`24 GB Unified / 20 GB Metal`, `arm64 MPS`):** trains `brick_B_qwen3_4b_mac_mps.kfbrick` strictly on Cycles `3..5` (`0` exposure to Cycles `1..2`).
  2. **`mistralai/Ministral-3-3B-Instruct-2512-BF16`** (`ef287ce8`, 26L/3072H, `7.70 GB` BF16; verified `Gen 0`: `TEST40=19/40`, `COMP16=2/16`, `OOD6=6/6`, `IMM=20/20`, `OFF=10/10`):
     - Trains 5 independent zero-replay `rank=8` cycle Lego bricks (`c1..c5`) mounted simultaneously in `ScaledMultiBrickRouter` (`L13` neural gate), eliminating the `V19` monolithic cross-cycle bleed.

## Immutable Falsifiers (`V0..V5`)

- **`V0` (Sandbox v2 & Pre-Registration Hygiene):**
  - Exploit #15 & Exploit #16 live-blocked (`False, "anti_cheat"`).
  - Zero human rules, zero replay across cycles, zero shared training data between Linux CUDA `brick_A` and Mac M4 Pro MPS `brick_B`.
- **`V1` (Independent Heterogeneous Cross-Hardware Lift on `Qwen/Qwen3-4B`):**
  - `brick_A` (Linux CUDA, C1..2) beats `Gen 0` on `TEST_A` (`8/16`) by `>= +4` (`>= 12/16`) with `<= 1` regression on `TEST_B` (`>= 6/24`).
  - `brick_B` (Mac M4 Pro MPS, C3..5) beats `Gen 0` on `TEST_B` (`7/24`) by `>= +6` (`>= 13/24`) with `<= 1` regression on `TEST_A` (`>= 7/16`).
- **`V2` (Zero-Retrain Federated Hot-Plug Merge + Cross-Brick 2-Bug Composition):**
  - Transferring `brick_B_qwen3_4b_mac_mps.kfbrick` from Mac -> Linux and mounting `[brick_A, brick_B]` simultaneously into `ScaledMultiBrickRouter` (ZERO joint training!):
    - Beats `Gen 0` (`15/40`) on full `TEST_40` by `>= +10` (`>= 25/40`, exact two-sided McNemar `p < 0.005`), AND strictly beats BOTH `brick_A`-alone AND `brick_B`-alone on `TEST_40`.
    - Beats `Gen 0` (`1/16`) on `COMP_2BUG_16` by `>= +5` (`>= 6/16`, exact two-sided McNemar `p < 0.05`).
- **`V3` (Multi-Brick Lifecycle, Negative Memory, `L18` Neural Abstain & True Cold NVMe Swap):**
  - `sign_A=0, sign_B=0` (Dormant) == `Gen 0` (`exact_pass_ids == True`).
  - `sign_A=0, sign_B=+1` keeps `TEST_A <= Gen0_A + 1` while `TEST_B >= brick_B - 1`.
  - `sign_A=+1, sign_B=-1` (Negative Memory on Mac brick) drops `TEST_B <= Gen0_B - 4` (`<= 3/24`) while keeping `TEST_A > Gen0_A`.
  - `L18` neural abstain holds `IMMORTAL = 20/20` (`>= 18/20` abstain), `OFFTOPIC = 10/10` (`10/10` abstain), and `OOD6 >= Gen0_OOD - 1`.
  - True cold NVMe reload (`posix_fadvise(DONTNEED)`) of BOTH bricks verifies SHA-256 and achieves `max_abs_logit_diff == 0.0` across 16 prompts.
- **`V4` (Cross-Family Composable 5-Brick Lego-MoE on `Ministral-3-3B-Instruct-2512-BF16`):**
  - Mounting 5 independently trained `rank=8` cycle `.kfbrick` modules (`c1..c5`) simultaneously into `ScaledMultiBrickRouter`:
    - Beats `Gen 0` (`19/40`) on `TEST_40` by `>= +8` (`>= 27/40`, exact two-sided McNemar `p < 0.01`).
    - Beats `Gen 0` (`2/16`) on `COMP_2BUG_16` by `>= +4` (`>= 6/16`, exact two-sided McNemar `p < 0.05`).
    - Holds `OOD6 >= 5/6`, `IMMORTAL = 20/20` (`>= 18/20` abstain), `OFFTOPIC = 10/10` (`10/10` abstain), `dormant_exact == True`, negative-memory suppression, and true cold NVMe reload `max_abs_logit_diff == 0.0`.
- **`V5` (Kingfisher `S283 KFLO v2` 3-Way Cross-ISA Integer `memcmp == 0` Proof on REAL `Qwen3-4B` Federated Bricks):**
  - Pack the REAL trained `brick_A_qwen3_4b_linux_cuda.kfbrick` + `brick_B_qwen3_4b_mac_mps.kfbrick` + REAL `Qwen3-4B` `L18` activations into `.kflo2`.
  - Execute zero-float C/CUDA kernels on **Linux x86-64 (`kflo2_cpu`)**, **Linux RTX 4070 Ti CUDA (`kflo2_cuda`)**, and **macOS Apple M4 Pro ARM64 (`kflo2_arm64`)**:
    - 6/6 modes (`[+1,+1]`, `[+1,0]`, `[0,+1]`, `[0,0]`, `[+1,-1]`, `[-1,-1]`) achieve `memcmp == 0` across ALL THREE platforms with non-zero active `l1_sum`.
    - Exact bit-level odd-symmetry `delta([-1,-1]) == -delta([+1,+1])`, dormant exact zero, and 1-bit tamper refused (`exit 2`) on ALL THREE platforms.
