# Pre-Registered Confirmatory Falsifiers — RSI v21: 3-Seed Virgin-Benchmark Dual-Machine Federated `.kfbrick` + All-51-Projection 3-Way `S283 KFLO v2`

**COMMITTED TO GIT BEFORE ANY MODEL FORWARD PASS ON `rsi_tasks_v21_virgin.py`.**
Directly addresses every methodological, security, and statistical critique raised by the two independent blind hostile V20 audits (`REVIEW_RSI_V20_CLAUDE_AUDIT.md` & `REVIEW_RSI_V20_GEMINI_AUDIT.md`).

## Strict Confirmatory Protocol & Frozen Hyperparameters (ZERO Post-Registration Edits)
- **100% Virgin Benchmark (`rsi_tasks_v21_virgin.py`):**
  - **0% overlap** with V17–V20 (`f01..f20`, `ood_v17_*`). **0** oracle gold answers stored in the repo.
  - **Domain A (Linux x86-64 RTX 4070 Ti SUPER CUDA — Cycles `1..2`, 8 families):** `a01_split_at_mut`, `a02_mem_take`, `a03_hashmap_entry`, `a04_vec_retain_mut`, `a05_vec_drain`, `a06_bsearch_key`, `a07_str_split_once`, `a08_partition_point` (`16` held-out `TEST_A` tasks).
  - **Domain B (macOS ARM64 Apple M4 Pro Metal MPS — Cycles `3..4`, 8 orthogonal families):** `b01_refcell_mut`, `b02_arc_make_mut`, `b03_cow_to_mut`, `b04_oncecell_init`, `b05_fmt_write`, `b06_btreeset_take`, `b07_cell_replace`, `b08_dur_sat_sub` (`16` held-out `TEST_B` tasks).
  - **Symmetric `TEST_32`** = `16` Domain A + `16` Domain B (`3 seeds × 32 = 96` pooled test tasks).
  - **Strictly Cross-Host `COMP_2BUG_16`:** 16 virgin 2-bug tasks, EVERY task pairing 1 Domain-A bug + 1 Domain-B bug (exact 2×8 balanced pairing; `3 seeds × 16 = 48` pooled cross-host compositional tasks).
  - **Virgin `OOD_8`:** 8 untrained Rust families (`3 seeds × 8 = 24` pooled OOD checks).
- **Hardened Verifier (`sandbox_v2.py` at `32c8a99`):** Blocks Exploits #1–#20 (including Claude's multiline `r#assert_eq`, Gemini's `AlwaysEq`, API-breaking return-type mutations `extract_fn_return_types_v2`, grouped/aliased `std::{fs,process,net,env}`, `#[cfg]`/`#[path]`, raw-string quote pairing), Linux `bwrap` + `_compile_limits()`, and macOS kernel Seatbelt `sandbox-exec`.
- **Frozen Model & Identical Training Config Across Both Machines & All 3 Seeds (`42, 137, 2026`):**
  - Frozen BF16 anchor: `Qwen/Qwen3-4B` (`1cfa9a7208912126459214e8b04321603b3df60c`, 36L/2560H, identical snapshot on Linux and Mac).
  - Shared frozen anchor-preservation calibration corpus (disjoint from all V21 families): 8 generic English prompts + 12 `DEDICATED_V9_KL_RUST_SOURCES` completion-token self-KL prompts. Zero shared repair tasks between Host A and Host B; zero cross-cycle task replay; zero human fix rules; zero bigger teacher; zero joint retraining at merge.
  - **Orthogonal Independent LoRA Initializations:** Linux `brick_A` uses `init_seed = seed`; Mac `brick_B` uses `init_seed = seed + 1000`.
  - **Frozen Hyperparameters (identical on both hosts, all 3 seeds):** `rank=16`, `alpha=32.0`, `epochs=3`, `lr=1.2e-4`, `cont_lr=8.0e-5`, `cont_rust_kl=5.5`, `cont_ewc=0.25`, `abstain_w=0.84`, `min_gap=0.06`, `rename_variants=1`, `batch_size=8`.
  - **Frozen Zero-Hyperparameter Router:** `ScaledMultiBrickRouter(top_k=2, second_margin_ratio=0.0, cross_brick_guard=True)` with active-only (`sign != 0`) Voronoi guard so `A_only` and `B_only` are 100% uncoupled standalone baselines.
  - **Full Source Auditability:** Every run's JSON persists `git_commit`, `uname`, `router_config`, `evicted_a`/`evicted_b`, and 100% of `passing_solutions` source code for every split.

## Immutable Confirmatory Falsifiers (`C0..C5`)

- **`C0` (Hardened Verifier, Virgin Isolation, Orthogonal Init & 1-Shot Hygiene):**
  - Startup self-test blocks all 10 exploit classes (#15–#20 + `AlwaysEq` + return-type mutation) live on both hosts.
  - Zero code/hyperparameter edits after pre-registration commit; all 3 seeds (`42, 137, 2026`) executed once and archived verbatim.
  - Orthogonal independent initialization verified across all 3 seeds: `|cos(A_linux, A_mac)| < 0.15`.
- **`C1` (3-Seed Heterogeneous Specialist Lift):**
  - Pooled across 3 seeds (`48` Domain A, `48` Domain B):
    - Linux CUDA `brick_A` (C1..2) beats `Gen 0` on `TEST_A` by `>= +12 / 48` (exact two-sided McNemar `p < 0.001`) with `<= 3 / 48` net regression on unseen `TEST_B`.
    - Mac M4 Pro MPS `brick_B` (C3..4) beats `Gen 0` on `TEST_B` by `>= +12 / 48` (exact two-sided McNemar `p < 0.001`) with `<= 3 / 48` net regression on unseen `TEST_A`.
- **`C2` (Zero-Retrain Federated Merge Beats `Gen 0` AND Statistically Beats BOTH Single Bricks):**
  - Pooled across 3 seeds (`N = 96` virgin `TEST_32` tasks):
    - `FED [A+B]` beats `Gen 0` by `>= +24 / 96` (exact two-sided McNemar `p < 1e-5`).
    - `FED [A+B]` strictly AND statistically beats `A_only` (`p < 0.01`), `B_only` (`p < 0.01`), AND per-seed `best_single_brick` (`p < 0.05`).
- **`C3` (Zero-Retrain Cross-Host 2-Bug Compositional Emergence on `COMP_2BUG_16`):**
  - Pooled across 3 seeds (`N = 48` strictly cross-host `1 A + 1 B` tasks):
    - `FED [A+B]` beats `Gen 0` by `>= +12 / 48` (`p < 0.001`), strictly AND statistically beats BOTH `A_only` (`p < 0.05`) AND `B_only` (`p < 0.05`), with dual-brick co-activation on `>= 24 / 48` prompts.
- **`C4` (Exact Lifecycle, Symmetric Double-Dissociation Negative Memory, Abstain & True Cold NVMe Swap):**
  - Across all 3 seeds:
    - `DORMANT_0_0` matches `Gen 0` `test_pass_ids` identically (`3/3` seeds).
    - **Symmetric Double-Dissociation Negative Memory (pooled across 3 seeds):**
      - `NEGMEM_A_negB` (`+1, -1`): drops `TEST_B` by `>= 12/48` below `B_only` AND `TEST_B <= Gen0_B`, while keeping `TEST_A >= Gen0_A + 6/48`.
      - `NEGMEM_negA_B` (`-1, +1`): drops `TEST_A` by `>= 12/48` below `A_only` AND `TEST_A <= Gen0_A`, while keeping `TEST_B >= Gen0_B + 6/48`.
    - Neural abstain holds across all 3 seeds: `IMMORTAL = 60/60` (`>= 57/60` abstain), `OFFTOPIC = 30/30` (`30/30` abstain), pooled `OOD_8 >= Gen0_OOD - 3/24`.
    - True cold NVMe reload (`evicted_a == True and evicted_b == True` via `posix_fadvise` on Linux; `F_NOCACHE` on Mac) verifies SHA-256 and achieves `max_abs_logit_diff == 0.0` across 16 prompts on all 3 seeds.
- **`C5` (Full 51-Projection / All-17-Layer 3-Way Cross-ISA `S283 KFLO v2` Integer `memcmp == 0` Proof):**
  - Pack ALL 51 LoRA projections (`L19..L35 × {gate_proj, up_proj, down_proj}`) of Seed 42's REAL Linux CUDA `brick_A` + Mac M4 Pro MPS `brick_B` into `.kflo2`.
  - Verify `0` FP instructions in all 3 compiled binaries (`kflo2_cpu`, ON-GPU `kflo2_cuda`, `kflo2_arm64`).
  - Verify **306/306** (`51 projections × 6 modes`) 3-way `memcmp == 0` across Linux x86-64 == RTX 4070 Ti ON-GPU CUDA == Mac M4 Pro ARM64, non-zero active `l1_sum`, FP64 parity `max_abs_err < 1e-4`, `51/51` bit-exact odd-symmetry, `51/51` dormant zero, and BOTH 1-bit header tamper (`scale_shift`, byte 24) and 1-bit payload tamper refused (`exit 2`) on ALL 3 platforms.
