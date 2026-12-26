# Pre-Registered Falsifiers — RSI v19: Scaled Cross-Hardware Federated `.kfbrick` + Cross-Family Mistral-3 + Cross-ISA S283 `KFLO v2`

Committed to git BEFORE any `RSI v19` model forward pass or brick training.

## Scope & Strict Invariants
- **Hardened Verifier (`sandbox_v2.py`):** Lexically sound Rust comment/string/char scanner blocking **16/16 exploits** (including V17 blind-audit catches #15 `const Q: char = '"'; // ...` and #16 `#[cfg_attr(all(), doc="]", export_name="main")]`), two-stage crate/harness 96-bit sentinel isolation.
- **Zero Human Fix Rules, Zero Bigger Teacher, Zero Replay:** All weight updates come strictly from each model's own `rustc`-verified self-discoveries (temperature search + frozen `c13e5b4` `rust_doc_tool.py` / `rustc --explain` only).
- **Scaled 2026 Base Models (Full BF16, Zero Quantization):**
  1. **`Qwen/Qwen3.5-4B`** (`qwen3_5`, 32L/2560H Gated DeltaNet hybrid, `9.32 GB` BF16) — split across **two heterogeneous physical machines** on the IDENTICAL frozen anchor:
     - **Linux RTX 4070 Ti SUPER (16 GB VRAM, `x86_64 CUDA`):** trains **`brick_A_linux_cuda.kfbrick`** strictly on Cycles 1–2 (`8` families, `0` exposure to Cycles 3–5).
     - **MacBook Pro Apple M4 Pro (24 GB Unified / 20 GB Metal wired, `arm64 MPS`):** trains **`brick_B_mac_mps.kfbrick`** strictly on Cycles 3–5 (`12` families, `0` exposure to Cycles 1–2).
  2. **`mistralai/Ministral-3-3B-Instruct-2512-BF16`** (`mistral3`, 26L/3072H Tekken tokenizer, `7.70 GB` BF16) on Linux CUDA — proves architecture-agnostic `.kfbrick` continual consolidation outside the Qwen family.

## Immutable Falsifiers (`S0..S5`)

- **`S0` (Sandbox v2 & Pre-Registration Hygiene):**
  - Exploit #15 & Exploit #16 live-blocked (`False, "anti_cheat"`).
  - Zero human rules, zero replay across cycles, zero shared training data between `brick_A` (Linux CUDA) and `brick_B` (Mac MPS).
- **`S1` (Independent Cross-Hardware Continual Lift on `Qwen3.5-4B`):**
  - `brick_A` (Linux CUDA, Cycles 1–2) beats `Gen 0` on `TEST_A` (`16` tasks) by `>= +3` with `<= 1` regression on `TEST_B` (`24` tasks).
  - `brick_B` (Mac M4 Pro MPS, Cycles 3–5) beats `Gen 0` on `TEST_B` (`24` tasks) by `>= +4` with `<= 1` regression on `TEST_A` (`16` tasks).
- **`S2` (Zero-Retrain Federated Hot-Plug Merge + Cross-Brick 2-Bug Composition):**
  - Transferring `brick_B_mac_mps.kfbrick` from Mac -> Linux and mounting `[brick_A_linux_cuda, brick_B_mac_mps]` simultaneously into `ScaledMultiBrickRouter` (ZERO joint training!):
    - Beats `Gen 0` on full `TEST_40` by `>= +8` with exact two-sided McNemar `p < 0.01`, AND strictly beats BOTH `brick_A`-alone AND `brick_B`-alone on `TEST_40`.
    - Beats `Gen 0` on `COMP_2BUG_16` (12/16 are cross-brick A+B 2-bug tasks!) by `>= +4` (`p < 0.05`).
- **`S3` (Independent Multi-Brick Lifecycle, Negative Memory, L16 Abstain & True Cold NVMe Swap):**
  - `sign_A=0, sign_B=0` (Dormant) == `Gen 0` (`exact_pass_ids == True`).
  - `sign_A=0, sign_B=+1` suppresses `TEST_A` back to `Gen 0` while keeping `TEST_B` lifted (`>= brick_B - 1`).
  - `sign_A=+1, sign_B=-1` (Negative Memory on Mac brick) drops `TEST_B` below `Gen 0` (`<= Gen0_B - 4`) while keeping `TEST_A` above `Gen 0`.
  - `L16` neural abstain holds `IMMORTAL` (`0` drop, `>= 18/20` abstain) and `OFFTOPIC` (`0` drop, `10/10` abstain).
  - True cold NVMe reload (`posix_fadvise(DONTNEED)` before read) of BOTH bricks verifies SHA-256 and achieves `max_abs_logit_diff == 0.0`.
- **`S4` (Cross-Family Architecture Generalization on `mistralai/Ministral-3-3B-Instruct-2512-BF16`):**
  - 5-cycle zero-replay continual `.kfbrick` on `Ministral-3-3B` beats `Gen 0` on `TEST_40` by `>= +6` (exact McNemar `p < 0.01`), beats `Gen 0` on `COMP_2BUG_16` by `>= +3`, holds `IMMORTAL` + `OFFTOPIC` `0` drop via `L13` neural abstain, and achieves `max_abs_logit_diff == 0.0` on cold NVMe reload.
- **`S5` (Kingfisher `S283 KFLO v2` 3-Way Cross-ISA Integer `memcmp == 0` Proof on REAL Federated Bricks):**
  - Pack the REAL trained `brick_A_linux_cuda.kfbrick` + `brick_B_mac_mps.kfbrick` + REAL `Qwen3.5-4B` `L16` activations into `.kflo2`.
  - Execute zero-float C/CUDA kernels on **Linux x86-64 CPU (`kflo2_cpu`)**, **Linux RTX 4070 Ti SUPER CUDA (`kflo2_cuda`)**, and **macOS Apple M4 Pro ARM64 (`kflo2_arm64`)**:
    - `memcmp == 0` (identical SHA-256 output bytes) across ALL THREE platforms for: Active `[+1, +1]`, Dormant `[0, 0]` (all zeros), Negative Memory `[+1, -1]`, and Single-Brick `[+1, 0]` / `[0, +1]`.
    - Exact odd-symmetry: `delta([-1, -1]) == -delta([+1, +1])` bit-for-bit.
    - 1-bit tampered `.kflo2` file REFUSED (`exit 2`, SHA-256 mismatch) on ALL THREE platforms.
