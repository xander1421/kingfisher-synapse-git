# Kingfisher Synapse-Git (`kf` + `kf-mcp` + `S283 KFLO v2`)

**Deterministic, hot-swappable neural skill bricks (`.kfbrick`) with zero-float cross-ISA verification (`memcmp == 0` across Rust, Linux x86-64 C, NVIDIA CUDA SASS, and Apple Silicon ARM64).**

- **Technical Paper (PDF):** [paper/kingfisher_synapse_git.pdf](paper/kingfisher_synapse_git.pdf) (arXiv LaTeX source & reproducible data in [`paper/`](paper/))
- **Blind-Audited Receipts:** Pre-registered confirmatory logs, dual blind V21 audits, and reproducible benchmark scripts (`paper/scripts/`)

Freeze one BF16 anchor model (`Qwen/Qwen3-4B`), train compact upper-half MLP skill bricks independently on heterogeneous hardware (Linux CUDA + Mac M4 Pro Metal MPS), merge them with **zero retraining**, toggle any brick into **negative memory (`sign = -1`) in 0.20 ms median**, and verify exact integer-only adapter arithmetic bit-for-bit across CPUs and GPUs.

---

## Verified Receipts (`paper/data/*.json`, `79f9938`, `df41ceb`)

Every number below was measured live on real `Qwen/Qwen3-4B` BF16 weights and real compiler-verified Rust tasks (zero simulation, zero synthetic stubs):

| Property | Verified Measurement | Source / Audit |
|---|---|---|
| **Zero-FP Cross-ISA Determinism (Dual-Firing)** | **306/306 4-way `memcmp == 0`** (`rust_native == kflo2_cpu == cuda_ongpu == kflo2_arm64`) on `51 projections × 6 sign modes` with **both** Brick A & Brick B non-vacuously firing (`v21_comp_04_a04_b04`, `[-138, +247]`, `qx=22`) | `paper/data/kflo2_all51_4way_verified.json` |
| **FP64 Precision Across All 51 Projections** | **`51/51 < 1e-5`** (global max FP64 error **`1.462e-6`** vs legacy `0.3574`, **`245,000×`** reduction via overflow-safe pure-integer `clz64` dynamic `qx`) | `paper/scripts/bench_all51_4way.py`, `s283_kflo2/` |
| **Zero Floating-Point Arithmetic Opcodes** | **`0` FP arithmetic ops** across Linux `kf`/`kf-mcp` (`1,460` insns), Linux `kflo2_cpu` (`1,765` insns), NVIDIA CUDA SASS (**all 6 kernels**, `3,424` insns / `71` unique ops), Mac `kflo2_arm64` (`2,009` insns, `7` non-arith `fmov`), Mac Rust (`1,083` insns, `1` non-arith `fmov`) | `paper/data/opcode_audit_verified.json` |
| **Header + Payload Tamper Refusal** | 1-bit header flip (`scale_shift` byte 24) & 1-bit payload flip refused (`rc=2`) on **all 4 engines** (`51/51`); bad `.kfbrick` SHA-256 refused at mount | `s283_kflo2/kflo2_common.h`, `kf-rs/src/kflo2.rs` |
| **Zero-Retrain Cross-OS Federation (V21 Virgin 3-Seed)** | `FED [Linux CUDA A + Mac MPS B]` beat Gen 0 (`30 -> 57/96`, task-clustered `p = 0.0014`) and beat both solo bricks on `3/3` seeds (`A=40`, `B=47`, `FED=57`); strict V21 verdict honestly archived as `HONEST_FAIL` | Exact 6/6 convergence by two blind no-stake audits: `REVIEW_RSI_V21_CLAUDE_AUDIT.md`, `REVIEW_RSI_V21_GEMINI_AUDIT.md` (`79f9938`) |
| **Symmetric Double-Dissociation Negative Memory** | `(+A, -B)`: A kept `23/48` (`95.8%` of FED), B crushed `34 -> 10/48` (`p=1.2e-7`); `(-A, +B)`: B kept `32/48` (`97.0%` of FED), A crushed `23 -> 1/48` (`p=3.0e-6`); exact `3/3` dormant revert | V21 C4 CONDITIONAL_PASS (`79f9938`) |
| **Hot Sign Toggle & Off-Domain Abstention** | **`0.199 ms` median** (`min=0.177`, `p95=0.336`, `N=50` steady-state Linux CUDA); **`IMM 60/60`** + **`OFF 30/30`** (`100%` clean fixed-probe abstain) | `paper/data/fleet_4brick_verified.json` |
| **Live 4-Brick Cross-OS Fleet (A+B+C+D)** | **Brick C (`domain_c_concurrency`)**: `1 -> 5/8` solo Mac, **`5/8`** solo CUDA, **`5/8`** 4-brick CUDA fleet; **Brick D (`domain_d_traits_lifetimes`)**: `4 -> 5/8` solo Mac, **`6/8`** solo CUDA, **`7/8`** 4-brick CUDA fleet; `0/4` off-domain fires; 4-brick 4-way `memcmp == 0` | `paper/data/fleet_4brick_verified.json`, `bricks/*.report.json` |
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
