# Kingfisher Synapse-Git (`kf` + `kf-mcp` + `S283 KFLO v2`)

**Deterministic, hot-swappable neural skill bricks (`.kfbrick`) with zero-float cross-ISA verification (`memcmp == 0` across Rust, Linux x86-64 C, NVIDIA CUDA SASS, and Apple Silicon ARM64).**

Freeze one BF16 anchor model (`Qwen/Qwen3-4B`), train compact upper-half MLP skill bricks independently on heterogeneous hardware (Linux CUDA + Mac M4 Pro Metal MPS), merge them with **zero retraining**, toggle any brick into **negative memory (`sign = -1`) in < 1 ms**, and verify exact integer-only arithmetic bit-for-bit across CPUs and GPUs.

---

## Verified Receipts (`449cc7f` / `79f9938`)

Every number below was measured live on real `Qwen/Qwen3-4B` BF16 weights and real compiler-verified Rust tasks (zero simulation, zero synthetic stubs):

| Property | Verified Measurement | Source / Audit |
|---|---|---|
| **Zero-FP Cross-ISA Determinism** | **4-way `memcmp == 0`** (`rust_native == kflo2_cpu == cuda_ongpu == mac_arm64`) on `6/6` sign modes (`+A+B`, `+A`, `+B`, `0`, `+A-B`, `-A-B`) | Live `demo.sh` (`449cc7f`), `L35_down_proj` real outliers `[-141, +251]`, `qx=23`, `L1=11,458,389,988` |
| **FP64 Precision Across All 51 Projections** | **`51/51 < 1e-5`** (global max FP64 error **`1.41e-6`**; `L35_down_proj` outlier `0.333 -> 1.41e-6` via pure-integer `clz64` dynamic `qx`) | `s283_kflo2/` (`449cc7f`), `306/306` 3-way `memcmp == 0` |
| **Zero Floating-Point Arithmetic Opcodes** | **`0` FP arithmetic ops** across Linux C (`objdump`), CUDA SASS (`cuobjdump`), Mac ARM64 C (`otool`), Linux Rust `execute_zero_fp` (`objdump`), and Mac ARM64 Rust `execute_zero_fp` (5 NEON integer `fmov xN, dN` lane moves only) | Opcode census (`449cc7f`) |
| **Header + Payload Tamper Refusal** | 1-bit header flip (`scale_shift` byte 24) & 1-bit payload flip refused (`rc=2`) on **all 4 engines**; bad `.kfbrick` SHA-256 refused at mount | `s283_kflo2/kflo2_common.h`, `kf-rs/src/kflo2.rs` |
| **Zero-Retrain Cross-OS Federation (V21 Virgin 3-Seed)** | `FED [Linux CUDA A + Mac MPS B]` beat Gen 0 (`30 -> 57/96`, clustered `p = 0.0014`) and beat both solo bricks on `3/3` seeds (`A=40`, `B=47`, `FED=57`) | Exact 6/6 convergence by two blind no-stake audits: `REVIEW_RSI_V21_CLAUDE_AUDIT.md`, `REVIEW_RSI_V21_GEMINI_AUDIT.md` (`79f9938`) |
| **Symmetric Double-Dissociation Negative Memory** | `(+A, -B)`: A kept `23/48` (`96%`), B crushed `33 -> 10/48`; `(-A, +B)`: B kept `32/48` (`97%`), A crushed `24 -> 1/48`; exact `3/3` dormant revert | V21 C4 PASS (`79f9938`) |
| **Hot Sign Toggle & Off-Domain Abstention** | **`0.01–0.33 ms`** Linux / **`0.60–1.17 ms`** Mac sign toggle; **`IMM 60/60`** + **`OFF 30/30`** (`100%` clean abstain); identical off-domain margins (`-0.1816 / -0.0612`) on Linux CUDA & Mac M4 Pro MPS | Live `kf serve` (`449cc7f`) + V21 (`79f9938`) |
| **Compiler-Verified Forged Bricks (C & D)** | **Brick C (`domain_c_concurrency`)**: `TEST 1 -> 5/8` (`fired=7/8`, `135.74s` MPS EWC); **Brick D (`domain_d_traits_lifetimes`)**: `TEST 4 -> 5/8` (`fired=8/8`, `194.36s` MPS EWC); **both `IMM 20/20` (`abs 20`) & `OFF 10/10` (`abs 10`)** | `kf_brick_forge.py` + `sandbox_v2.py` (`bricks/*.report.json`) |
| **Zero-Dependency Rust Footprint** | Pure `std` Rust (`0` external crates): `kf` CLI/daemon (serving `/`, `/studio`, REST, OpenAI `/v1/chat/completions`, Forge supervisor) + `kf-mcp` 5-tool stdio server; compiles in ~2s | `kf-rs/Cargo.toml` |

### Honest Known Limits (Pre-Registered Falsifiers)
- **Single-prompt 2-domain co-activation (`V21 C3`):** Global prompt-mean `L18` pooling dilutes orthogonal domains by `1/sqrt(2)` (`COMP_48 = 5/48, coact = 6/48`). Post-V21 windowed `L18` (`W=48, S=24`) on full-prompt-keyed bricks kept `IMM 60/60` and `OFF 30/30` clean but gave `0` co-activation lift and `-2` on `OOD_24` (`12 -> 10/24`), so `gate_mode = "mean"` remains default (`gate_mode = "window"` is opt-in for future window-keyed bricks).
- **Verifier hardening:** `sandbox_v2.py` blocks all 10 audited exploit classes (`#15–#20`, `AlwaysEq`, return-type mutation, macOS Seatbelt `sandbox-exec` + Linux `bwrap`), verified across `519/519` recompiled V21 solutions; moving from regex lexing to a full `syn` AST verifier remains future work for adversarial training loops.

---

## Architecture

```
                  kf.toml (anchor + SHA-256-pinned [[bricks]])
                                     │
         ┌───────────────────────────┴───────────────────────────┐
         ▼                                                       ▼
  kf (pure-std Rust CLI & HTTP daemon)                kf-mcp (pure-std Rust stdio MCP)
   ├─ inspect / verify (native zero-FP KFLO v2)        ├─ kf_list
   ├─ serve (:8765 REST + /v1/chat/completions)        ├─ kf_mount
   ├─ list / mount / set-sign / unmount / generate     ├─ kf_set_sign  (<1 ms +1/0/-1)
   └─ train (CLI-only, never exposed to MCP)           ├─ kf_generate
         │ NDJSON stdin/stdout IPC                     └─ kf_verify_kflo2 (4-way memcmp==0)
         ▼
  kf_backend.py ──► kfbrick_scaled.py (Frozen BF16 Anchor + ScaledMultiBrickRouter)
                    CUDA (RTX 4070 Ti SUPER)  |  Metal MPS (Apple M4 Pro)
```

---

## 60-Second Quickstart

### 1. Build & install pure-Rust `kf`, `kf-mcp`, and zero-FP `s283_kflo2` kernels
```bash
./install.sh
```
Builds `kf` + `kf-mcp` (zero external Rust crates), runs `cargo test`, builds CPU/CUDA (Linux) or ARM64 (macOS) `s283_kflo2` kernels, runs the non-vacuous 0-FP opcode audit, and installs binaries into `~/.local/bin`.

### 2. Boot daemon + Website (`/`) + Live Brick Studio (`/studio`)
```bash
kf serve --config kf.toml --port 8765
# Product site:     http://127.0.0.1:8765/
# Live Brick Studio: http://127.0.0.1:8765/studio
```
On macOS Apple Silicon, use `--config kf.mac.toml`. Production service templates live in `deploy/kf-serve.service` (systemd) and `deploy/com.kingfisher.serve.plist` (launchd).

### 3. Run the reproducible 60-second end-to-end 4-way verification demo
```bash
# Local machine (Linux: Rust + x86-64 C + CUDA; Mac: Rust + ARM64 C)
./demo.sh

# Full 4-way cross-ISA proof across Linux RTX CUDA + Mac M4 Pro ARM64 over SSH
./demo.sh --mac macbox
```

### 4. Forge a new compiler-verified `.kfbrick` (CLI or Studio `/studio` Forge tab)
```bash
python3 kf_brick_forge.py \
  --corpus concurrency \
  --brick-name domain_c_concurrency \
  --out bricks/brick_C_concurrency_mac_mps.kfbrick \
  --report bricks/brick_C_concurrency_mac_mps.report.json \
  --model-path /path/to/Qwen3-4B --device auto
```

### 5. Drop `kf.toml` in any project & manage bricks live
```toml
[anchor]
model_id = "Qwen/Qwen3-4B"
model_path = "/path/to/Qwen3-4B"
device = "auto"
gate_mode = "mean"

[[bricks]]
name = "domain_a_linux"
path = "v21_bricks/brick_A_v21_s42_linux_cuda.kfbrick"
sha256 = "57b89df25d8d9e2f898f96400fa12f7cebb9fefc7936b25d93f4fd6f1a954ed5"
sign = 1
```
```bash
kf serve --config kf.toml --port 8765
kf list
kf generate "Fix this Rust borrow bug..." --force-brick domain_a_linux
kf set-sign domain_a_linux -1     # instant negative memory
kf set-sign domain_a_linux 0      # dormant (exact base revert)
kf set-sign domain_a_linux 1      # active
```

### 6. Register `kf-mcp` in Antigravity (`agy`), Codex, or Claude Code
- **Antigravity (`~/.gemini/config/mcp_config.json`) / Claude Code (`~/.claude.json`):**
```json
{
  "mcpServers": {
    "kingfisher": {
      "command": "kf-mcp",
      "env": { "KF_URL": "http://127.0.0.1:8765" }
    }
  }
}
```
- **Codex (`~/.codex/config.toml`):**
```toml
[mcp_servers.kingfisher]
command = "kf-mcp"
env = { KF_URL = "http://127.0.0.1:8765" }
```

---

## Repository Layout (Public Harness vs Training Internals)

- **Public runtime, studio UI & verification harness:**
  - `kf-rs/` — Pure-`std` Rust CLI & HTTP daemon (`kf`), 5-tool stdio MCP server (`kf-mcp`), FIPS 180-4 SHA-256, `kf.toml` parser, loopback security guards, and zero-FP `S283 KFLO v2` cross-ISA verifier.
  - `web/` — Zero-dependency Product Website (`/`) and Live Brick Studio (`/studio`) with self-hosted WOFF2 fonts (`web/assets/fonts/`).
  - `s283_kflo2/` — Zero-float C/CUDA/ARM64 kernels (`kflo2_common.h`, `kflo2_cpu.c`, `kflo2_cuda.cu`, `pack_kfbrick_to_kflo2.py`).
  - `install.sh`, `demo.sh`, `deploy/` (systemd, launchd, `github-actions-ci.yml`), `tests/ui_e2e_chromium.mjs`, `PRODUCT.md`, `DESIGN.md`, `kf_backend.py`, `kf.toml`, `kf.mac.toml`.
- **Brick forge, corpora & audited training/eval suite:**
  - `kf_brick_forge.py`, `brick_corpora.py`, `kfbrick_scaled.py`, `sandbox_v2.py`, `bricks/*.report.json`, `rsi_v21_virgin_worker.py`, `REVIEW_RSI_V21_*_AUDIT.md`.
