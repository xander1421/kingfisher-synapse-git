# Product Truth — Kingfisher Synapse-Git

## What Kingfisher Is
Kingfisher Synapse-Git (`kf`, `kf-mcp`, `.kfbrick`, `S283 KFLO v2`) is a local-first runtime and verification workbench for hot-swappable, compiler-verified neural skill modules on frozen BF16 base LLMs (`Qwen/Qwen3-4B`) across Linux NVIDIA CUDA and Apple Silicon Metal MPS.

## Core Capabilities (Verified Live)
- **Frozen Anchor + Swappable `.kfbrick` v3:** Base weights never mutate. Upper-half WC89 MLP LoRA skill bricks carry calibrated `L18` unit-sphere abstain gates and SHA-256 verification.
- **Zero-Retrain Cross-OS Federation:** Bricks forged independently on Linux CUDA and Mac M4 Pro Metal MPS plug into one router via `kf.toml`.
- **Sub-Millisecond Sign Control (`+1` / `0` / `-1`):** Instant active, dormant (exact base revert), and negative memory suppression toggles (`0.01–0.33 ms` Linux, `0.60–1.17 ms` Mac).
- **Zero-Float Cross-ISA Determinism (`S283 KFLO v2`):** Pure-integer Q24 arithmetic + `clz64` dynamic `qx` shift (`51/51 < 1e-5` vs FP64, max `1.41e-6`, `0` FP arithmetic opcodes), `4-way memcmp == 0` across Rust `std`, x86-64 C, ON-GPU CUDA, and Mac ARM64, with `rc=2` refusal on 1-bit header or payload tamper.
- **Single Pure-Rust Binary (`kf`) + 5-Tool Stdio MCP (`kf-mcp`):** Zero external Rust crates (`3.4 MB` Linux / `792 KB` Mac); serves CLI, REST API, OpenAI-compatible `/v1/chat/completions`, Product Website (`/`), Live Brick Studio (`/studio`), live `rustc` (`sandbox_v2`) verification, and Brick Forge supervision.

## Surfaces
1. **Product Website (`/` — Persuade):** Live Calibration Bench in first viewport, Verified Receipts Ledger, geometric Architecture Plate, Honest Falsifiers band, and 60-second Quickstart + MCP switcher.
2. **Live Brick Studio (`/studio` — Operate):** Rack & Disk Catalog with `L18` Margin Gauges, Playground + Live A/B/C Comparator + Live `rustc` compile check, 4-Way Cross-ISA Verifier, Compiler-Verified Brick Forge, and Live `kf.toml` / MCP Exporter.
