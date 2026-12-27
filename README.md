# Kingfisher Synapse-Git (`kf` + `kf-mcp` + `S283 KFLO v2`)

**Deterministic, hot-swappable neural skill bricks (`.kfbrick`) with zero-float cross-ISA verification (`memcmp == 0` across Rust, Linux x86-64 C, native NVIDIA Ada `sm_89` CUDA SASS, and Apple Silicon ARM64).**

- **Technical Paper (PDF):** [paper/kingfisher_synapse_git.pdf](paper/kingfisher_synapse_git.pdf) (arXiv LaTeX source & reproducible data in [`paper/`](paper/))
- **Verified `.kfbrick` Binaries & Release Assets:** Download all 4 verified bricks (`A, B, C, D`), `SHA256SUMS.txt`, and the paper tarball from GitHub Release [`v1.0.1-paper`](https://github.com/xander1421/kingfisher-synapse-git/releases/tag/v1.0.1-paper)
- **Blind-Audited Receipts:** Pre-registered confirmatory logs, dual blind V21 audits, strict-contract benchmarks, and reproducible scripts (`paper/scripts/`)

Freeze one BF16 anchor model (`Qwen/Qwen3-4B`), train compact upper-half MLP skill bricks independently on heterogeneous hardware (Linux CUDA + Mac M4 Pro Metal MPS), merge them with **zero retraining**, toggle any brick into **negative memory (`sign = -1`) in 0.21 ms median GPU-synced (0.70 ms HTTP)**, and verify exact integer-only adapter arithmetic bit-for-bit across CPUs and GPUs.

---

## Verified Receipts (`paper/data/*.json`, `v1.0.1-paper`)

Every number below was measured live on real `Qwen/Qwen3-4B` BF16 weights and real compiler-verified Rust tasks (zero simulation, zero synthetic stubs):

| Property | Verified Measurement | Source / Audit |
|---|---|---|
| **Zero-FP Cross-ISA Determinism (Dual-Firing)** | **306/306 4-way `memcmp == 0`** (`rust_native == kflo2_cpu == cuda_ongpu [sm_89] == mac_arm64`) on `51 projections × 6 sign modes` with **both** Brick A & Brick B non-vacuously firing (`v21_comp_04_a04_b04`, `[-138, +247]`, `qx=22`) | `paper/data/kflo2_all51_4way_verified.json` |
| **FP64 Precision Across All 51 Projections** | **`51/51 < 1e-5`** (global max FP64 error **`1.462e-6`** vs legacy `0.3574`, **`245,000×`** reduction via pure-integer `clz64` dynamic `qx` & overflow-free 192-bit `mul_rshift_odd_i128`) | `paper/scripts/bench_all51_4way.py`, `s283_kflo2/` |
| **Zero Floating-Point Arithmetic Opcodes (Strict Allowlist)** | **`0` disallowed / `0` FP arithmetic ops** across Linux `kf`/`kf-mcp` (`1,545` insns; all 31 `kflo2+sha256` symbols `8,215` insns), Linux `kflo2_cpu` (`1,980` insns), native NVIDIA Ada **`sm_89`** CUDA SASS (**6 kernels**, `3,704` insns / `73` unique ops), Mac `kflo2_arm64` (`2,176` insns, `7` operand-verified GPR↔SIMD `fmov`), Mac Rust (`1,158` insns, `1` `fmov`) | `paper/data/opcode_audit_verified.json` |
| **4-Way Header + Payload Tamper Refusal** | 1-bit header flip (`scale_shift` byte 24) & 1-bit payload flip refused (`rc=2`) on **all 4 engines** across **`51/51`** projections; bad `.kfbrick` SHA-256 refused at mount | `s283_kflo2/kflo2_common.h`, `kf-rs/src/kflo2.rs` |
| **Zero-Retrain Cross-OS Federation (V21 Virgin 3-Seed)** | `FED [Linux CUDA A + Mac MPS B]` beat Gen 0 (`30 -> 57/96`, task-clustered paired sign-flip permutation `p = 0.0014`) and beat both solo bricks on `3/3` seeds (`A=40`, `B=47`, `FED=57`); strict V21 verdict honestly archived as `HONEST_FAIL` | `paper/data/v21_stats_recomputed.json`, `REVIEW_RSI_V21_CLAUDE_AUDIT.md`, `REVIEW_RSI_V21_GEMINI_AUDIT.md` |
| **Symmetric Double-Dissociation Negative Memory** | `(+A, -B)`: A kept `23/48` (`95.8%` of FED), B crushed `34 -> 10/48` (reg `p=1.2e-7`, clustered `p=0.0010`); `(-A, +B)`: B kept `32/48` (`97.0%` of FED), A crushed `23 -> 1/48` (reg `p=3.0e-6`, clustered `p=0.0024`); exact `3/3` dormant revert | V21 C4 (`paper/data/v21_stats_recomputed.json`) |
| **Hot Sign Toggle & Full Fixed-Probe Abstention** | **`0.213 ms` median** GPU-synced internal (`p95=0.302 ms`), **`0.701 ms` median** HTTP `/bricks/sign` (`p95=0.807 ms`, `N=50` steady-state Linux CUDA); **`IMM 20/20` + `OFF 10/10`** (`100%` abstain inside 4-brick fleet; V21 `IMM 60/60`, `OFF 30/30`) | `paper/data/fleet_4brick_verified.json` |
| **Live 4-Brick Cross-OS Fleet (Strict All-4-Domain Controls)** | Under identical hardened `sandbox_v2` all-4-contracts across **all 48 held-out tasks** (`A /16, B /16, C /8, D /8`): Gen 0 CUDA **`18/48`** (`4, 6, 3, 5`) $\to$ Solo CUDA **`33/48`** (`11, 11, 5, 6`) $\to$ 4-Brick Fleet **`33/48`** (`10, 11, 5, 7`); **4/4 non-vacuous per-brick 4-way KFLO v2 proofs** (`32/32` modes `memcmp==0`, `8,198 MiB` VRAM) | `paper/data/fleet_4brick_verified.json`, `bricks/*.report.json` |
| **Zero-Dependency Hardened Rust Footprint** | Pure `std` Rust (`0` external crates, `0` `unsafe`): `kf` CLI/daemon (`/`, `/studio`, REST, OpenAI `/v1/chat/completions`, Forge supervisor) + threaded 5-tool `kf-mcp` stdio server; `6/6` unit tests pass on Linux & Mac | `kf-rs/Cargo.toml`, `kf-rs/src/lib.rs` |

### Honest Known Limits
- **Single-prompt 2-domain co-activation (`V21 C3`):** Global prompt-mean `L18` pooling failed to co-activate orthogonal domains in compound prompts (`COMP_48 = 5/48`, tied `A_only`, `coact = 6/48` = `2/16` unique prompts $\times$ 3 seeds). Post-V21 windowed `L18` (`W=48, S=24`) on full-prompt-keyed bricks kept `IMM 60/60` and `OFF 30/30` clean but gave `0` co-activation lift and `-2` on `OOD_24` (`12 -> 10/24`), so `gate_mode = "mean"` remains default (`gate_mode = "window"` is opt-in for future window-keyed bricks).
- **Verifier hardening:** `sandbox_v2.py` enforces fail-closed Linux `bwrap` (`RLIMIT_AS=2 GiB`, `RLIMIT_CPU=15 s`, `128 MiB` `/tmp` tmpfs), default-deny parameterized macOS `sandbox-exec` binary execution, lifetime-normalized return-type contracts, and blocks against `#![feature]`, nightly `macro`, tool-attribute lexer desyncs, and prelude shadowing. Replacing regex scanning with a full `syn` Rust AST parser + hidden external test crate and sandboxing macOS `rustc` remain future work.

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
   ├─ list / mount / set-sign / unmount / generate     ├─ kf_set_sign  (0.21 ms sync)
   └─ train (CLI-only, never exposed to MCP)           ├─ kf_generate
         │ NDJSON stdin/stdout IPC (180s timeout)      └─ kf_verify_kflo2 (4-way memcmp==0)
         ▼
  kf_backend.py ──► kfbrick_scaled.py (Frozen BF16 Anchor + ScaledMultiBrickRouter)
                    CUDA (RTX 4070 Ti SUPER)  |  Metal MPS (Apple M4 Pro)
```

---

## 60-Second Quickstart (Clean-Room Clone)

### 1. Install Python dependencies & download verified `.kfbrick` release assets
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Fetch all 4 verified .kfbrick binaries + SHA256SUMS from Release v1.0.1-paper
mkdir -p v21_bricks bricks
gh release download v1.0.1-paper --pattern '*.kfbrick' --pattern 'SHA256SUMS.txt' -D /tmp/kf_release
mv /tmp/kf_release/brick_A_*.kfbrick /tmp/kf_release/brick_B_*.kfbrick v21_bricks/
mv /tmp/kf_release/brick_C_*.kfbrick /tmp/kf_release/brick_D_*.kfbrick bricks/
```
(`kf.toml` and `kf.mac.toml` auto-resolve `Qwen/Qwen3-4B` from your Hugging Face cache or `KF_MODEL_PATH`.)

### 2. Build & install pure-Rust `kf`, `kf-mcp`, and zero-FP `s283_kflo2` kernels
```bash
./install.sh
```
Builds `kf` + `kf-mcp` (zero external Rust crates), runs `cargo test --release` (`6/6`), builds native CPU + CUDA (`sm_89`, override via `CUDA_ARCH=sm_XX`) or Apple ARM64 `s283_kflo2` kernels, runs the strict-allowlist 0-FP opcode audit, and installs binaries into `~/.local/bin`.

### 3. Boot daemon + Website (`/`) + Live Brick Studio (`/studio`)
```bash
KF_PYTHON=.venv/bin/python3 kf serve --config kf.toml --port 8765
# Product site:     http://127.0.0.1:8765/
# Live Brick Studio: http://127.0.0.1:8765/studio
```
On macOS Apple Silicon, use `--config kf.mac.toml`. Production service templates live in `deploy/kf-serve.service` (systemd) and `deploy/com.kingfisher.serve.plist` (launchd).

### 4. Run the reproducible 60-second end-to-end 4-way verification demo
```bash
# Local machine (Linux: Rust + x86-64 C + CUDA; Mac: Rust + ARM64 C)
KF_PYTHON=.venv/bin/python3 ./demo.sh

# Full 4-way cross-ISA proof across Linux RTX CUDA + Mac M4 Pro ARM64 over SSH
KF_PYTHON=.venv/bin/python3 ./demo.sh --mac macbox
```

### 5. Forge a new compiler-verified `.kfbrick` (CLI or Studio `/studio` Forge tab)
```bash
python3 kf_brick_forge.py \
  --corpus concurrency \
  --brick-name domain_c_concurrency \
  --out bricks/brick_C_concurrency_mac_mps.kfbrick \
  --report bricks/brick_C_concurrency_mac_mps.report.json \
  --model-path Qwen/Qwen3-4B --device auto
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

## Repository Layout

- **Public runtime, studio UI & verification harness:**
  - `kf-rs/` — Pure-`std` Rust CLI & HTTP daemon (`kf`), threaded 5-tool stdio MCP server (`kf-mcp`), FIPS 180-4 SHA-256, `kf.toml` parser, loopback/Origin security guards, and zero-FP `S283 KFLO v2` cross-ISA verifier.
  - `web/` — Zero-dependency Product Website (`/`) and Live Brick Studio (`/studio`) with self-hosted WOFF2 fonts (`web/assets/fonts/`).
  - `s283_kflo2/` — Zero-float C11/CUDA/ARM64 kernels (`kflo2_common.h`, `kflo2_cpu.c`, `kflo2_cuda.cu`, `pack_kfbrick_to_kflo2.py`).
  - `install.sh`, `demo.sh`, `requirements.txt`, `deploy/` (systemd, launchd, `github-actions-ci.yml`), `tests/ui_e2e_chromium.mjs`, `PRODUCT.md`, `DESIGN.md`, `kf_backend.py`, `kf.toml`, `kf.mac.toml`.
- **Paper, reproducible benchmarks & audited training/eval suite:**
  - `paper/` — LaTeX source (`kingfisher_synapse_git.tex`), BibTeX (`references.bib`), vector figures (`figures/*.pdf`), arXiv bundle (`arxiv_submission.tar.gz`), verified receipts (`data/*.json`), and scripts (`scripts/audit_opcodes.py`, `scripts/bench_all51_4way.py`, `scripts/bench_4brick_fleet.py`, `scripts/recompute_v21_stats.py`, `scripts/make_figures.py`).
  - `kf_brick_forge.py`, `brick_corpora.py`, `kfbrick_scaled.py`, `sandbox_v2.py`, `bricks/*.report.json`, `rsi_v21_virgin_worker.py`, `REVIEW_RSI_V21_*_AUDIT.md`.
