---
name: kingfisher-brick-forge
description: >-
  End-to-end runbook for designing, forging, gating, mounting, and cross-ISA verifying
  new hot-swappable `.kfbrick` neural skill modules in Kingfisher Synapse-Git on Linux CUDA
  or Apple Silicon Metal MPS. Use whenever the user asks to bake, forge, train, create, or
  add a new `.kfbrick` skill brick or custom domain corpus.
---

# Kingfisher Brick Forge — Baking Verified `.kfbrick` Skill Modules

Bake self-contained, SHA-256-pinned `.kfbrick` skill modules over a frozen BF16 anchor
(`Qwen/Qwen3-4B`) with zero catastrophic forgetting, clean off-domain abstention, `<0.4 ms`
negative-memory rollback (`+1 / 0 / -1`), and 4-way zero-float cross-ISA determinism.

## Hard Invariants (Never Violate)

1. **Zero simulation / zero bigger teacher:** Every training pair MUST be self-discovered by the
   frozen anchor and verified live by a real deterministic oracle (`sandbox_v2.py` + `rustc`, or
   domain-equivalent compiler/test binary). Never inject synthetic passes or external LLM outputs.
2. **Quality gate before atomic write:** A brick is only shippable if held-out `brick_test_ok > gen0_test_ok`,
   `IMM == 20/20` (immortal pin retention + abstain), and `OFF == 10/10` (off-domain abstain).
   `kf_brick_forge.py` enforces this gate and exits `2` on failure unless `--allow-unverified` is passed.
3. **Keep `gate_mode = "mean"` as default:** Do not switch to `window` unless keys are explicitly
   window-calibrated and proven zero-regression on `IMM`, `OFF`, and `OOD`.
4. **Never expose training/forging inside `kf-mcp`:** Heavy forge jobs run strictly via CLI
   (`kf forge` / `kf_brick_forge.py`) or async HTTP (`/api/forge/start` in Brick Studio).
5. **VRAM collision rule (16 GB GPU):** Never run a live GPU forge on Linux while `kf serve` is
   holding ~8.7 GB VRAM on the same 16 GB RTX card (AdamW backward will OOM). Either stop
   `kf serve` first OR forge on Apple Silicon (`macbox`, 20 GB Metal) and `rsync` the finished
   `.kfbrick` + `.report.json` back to Linux.

---

## Step 1: Design & Validate the Task Corpus

Create a JSON corpus file (e.g., `bricks/my_skill.corpus.json`) or add a named corpus in
`brick_corpora.py`.

### Required Schema
```json
{
  "discover": [
    {
      "id": "my_f1_case_d1",
      "family": "my_family_1",
      "buggy": "pub fn f() -> ... { ... }\n\nfn main() { assert_eq!(...); }"
    }
  ],
  "test": [
    {
      "id": "my_f1_case_t1",
      "family": "my_family_1",
      "buggy": "..."
    }
  ]
}
```

### Corpus Rules
- **IDs:** Match `^[a-zA-Z0-9_-]{1,48}$` (strictly enforced by `sandbox_v2.py` & `kf_brick_forge.py`).
- **Size:** `8–16` `discover` tasks and `6–8` strictly held-out `test` tasks spanning `3–4` sub-families.
- **Non-trivial oracle:** Every task MUST fail-compile as-is, contain real behavioral assertions in
  `fn main()`, and avoid overlapping task families already owned by mounted bricks (`kf list`) so
  `L18` Voronoi keys stay orthogonal.
- **Difficulty sweet spot:** Target `Gen 0` baseline around `10–50%` on `test`. If `Gen 0` already
  scores `100%`, harden the tasks before training; if discovery solves `0/12`, simplify 2–3 seed
  tasks so the anchor can self-discover verified trajectories.

---

## Step 2: Mandatory Sandbox Dry-Run (0 GPU Seconds)

Verify all corpus tasks fail-compile cleanly and all 11 anti-cheat gates pass BEFORE touching GPU:

```bash
kf forge --corpus bricks/my_skill.corpus.json --brick-name domain_e_my_skill --dry-run
```

Confirm stdout ends with `"ok": true` and `anticheat_checks: 11`. Fix any task that unexpectedly
passes or triggers an anti-cheat error before proceeding.

---

## Step 3: Forge the Brick Live (CUDA or Apple Silicon Metal MPS)

### Option A — Forge on Apple Silicon Metal MPS
```bash
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.80 PYTORCH_MPS_LOW_WATERMARK_RATIO=0.55
python3 -u kf_brick_forge.py \
  --corpus bricks/my_skill.corpus.json \
  --brick-name domain_e_my_skill \
  --out bricks/brick_E_my_skill_mac_mps.kfbrick \
  --report bricks/brick_E_my_skill_mac_mps.report.json \
  --model-path /path/to/Qwen3-4B --device mps \
  --init-seed 4042 --epochs 4 --rename-variants 2 --batch-size 4
```

### Option B — Forge Locally on Linux NVIDIA CUDA (stop `kf serve` first if VRAM < 24 GB)
```bash
python3 -u kf_brick_forge.py \
  --corpus bricks/my_skill.corpus.json \
  --brick-name domain_e_my_skill \
  --out bricks/brick_E_my_skill_linux_cuda.kfbrick \
  --report bricks/brick_E_my_skill_linux_cuda.report.json \
  --model-path /path/to/Qwen3-4B --device cuda \
  --init-seed 4042 --epochs 4 --rename-variants 2 --batch-size 4
```

### What `kf_brick_forge.py` Executes
1. **Wake (Self-Discovery):** Runs `Gen 0` baseline (`TEST`, `IMM 20/20`, `OFF 10/10`), searches
   fixes via `doc_hyp_batch` + span-localized single-line rewrite, verifies every candidate in
   `sandbox_v2.py`, and generates `--rename-variants 2` alpha-renamed compiler-verified variants.
2. **Sleep (Online-EWC Dual-KL):** Freezes `L0..L18` and adapts upper-half MLP LoRA (`L19..L35`,
   `gate_proj`, `up_proj`, `down_proj`, `r=16`) with Dual-KL anchoring against base logits.
3. **L18 Key Calibration:** Extracts unit-sphere keys on verified discover prompts and calibrates
   per-key `tau` thresholds against `BG_CALIB_TEXTS` so off-domain prompts score `< 0`.
4. **Gate & Atomic Write:** Evaluates held-out `TEST`, `IMM`, and `OFF`; atomically moves
   `.kfbrick.tmp` -> `.kfbrick` and writes `.report.json` with exact SHA-256 and provenance.

---

## Step 4: Fingerprint, Pin, and Hot-Mount

1. **Verify SHA-256 on disk:**
   ```bash
   kf inspect bricks/brick_E_my_skill.kfbrick
   ```
2. **Register in `kf.toml`:**
   ```toml
   [[bricks]]
   name = "domain_e_my_skill"
   path = "bricks/brick_E_my_skill.kfbrick"
   sha256 = "<64-hex-sha256>"
   sign = 1
   ```
3. **Hot-mount live (zero daemon restart required):**
   ```bash
   kf mount domain_e_my_skill bricks/brick_E_my_skill.kfbrick --sha256 <64-hex-sha256> --sign 1
   ```
   Or mount in one click from Brick Studio (`http://127.0.0.1:8765/studio` -> On-Disk Brick Library).

---

## Step 5: Mandatory 3-Gate Fleet Acceptance Check

Do NOT consider a new brick shipped until ALL 3 gates pass inside the full mounted fleet:

1. **Off-Domain Clean Abstention:**
   ```bash
   kf generate "What is the capital of France?" --max-tokens 32
   ```
   Require `"active_bricks": []` and every mounted brick's L18 margin `< 0`.
2. **Held-Out Multi-Brick Fleet Check:**
   Run the new brick's held-out `test` split against `http://127.0.0.1:8765/generate` + `/api/rustc_check`
   with ALL other bricks mounted. Verify held-out pass rate matches or beats solo and existing
   bricks still pass untouched.
3. **4-Way Zero-FP Cross-ISA Determinism (`memcmp == 0`):**
   Open `http://127.0.0.1:8765/studio` -> **4-Way Verifier**, or call `kf_verify_kflo2` via MCP.
   Require `ok: true`, `6/6` modes `memcmp == 0` across available ISAs (`rust_native`, `kflo2_cpu`,
   `cuda_ongpu`, `mac_arm64`), `active_non_zero: true`, `dormant_zero: true`, `odd_symmetry: true`,
   and header/payload tamper `rc=2`.

---

## Troubleshooting

| Symptom | Root Cause | Exact Fix |
|---|---|---|
| Forge exits `2`: `IMM` or `OFF` `< 100%` | Key threshold `tau` too loose or over-trained epochs | Lower `--epochs` (`3`), increase `--rename-variants` (`2–3`), check `BG_CALIB_TEXTS` contrast. |
| Discovery solves `0/12` | Tasks too hard for frozen 4B anchor or missing compiler error context | Split multi-bug tasks into single focused compiler errors; verify `concise_rustc_diag` output. |
| New brick collides with existing brick | Shared prompt structure / overlapping Rust families | Check L18 margins via `kf generate`; keep each brick focused on distinct compiler error families. |
| CUDA OOM during forge | Live `kf serve` holding ~8.7 GB on 16 GB GPU | Stop `kf serve` before local CUDA forge, OR offload forge to Apple Silicon Metal MPS. |
| Brick passes solo but drops in fleet | Two bricks co-firing with conflicting deltas | Test `sign=0` / `sign=-1` via Studio A/B/C; inspect Voronoi cross-key similarity at mount time. |
