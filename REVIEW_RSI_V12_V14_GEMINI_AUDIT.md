# Hostile Zero-Stake Scientific Audit (Fresh Zero-History Gemini Pro): Synapse-Git RSI V12, V13, V14

**Auditor:** Fresh zero-history Gemini Pro `research` subagent (`c58d7e2f-7e13-4cf8-8488-b15fc481772e`)
**Verdict:** **NO KILL FLAWS** (zero fabrication, zero simulation, zero data leakage, zero reward hacks, zero goalpost-threshold tampering). Real continual zero-replay LoRA weight updates verified directly from `.kfbrick` git blobs. ALL THREE runs are legitimate `HONEST_FAIL`s (`V12: 7/8`, `V13: 7/8`, `V14: 6/8`). Serious methodological caveats prevent claiming general-purpose autonomous RSI.

---

## (a) KILL FLAWS
**None found.** All primary checks independently executed and verified clean:
- **Pre-registration integrity:** Commit timestamps precede archives and match `wall_s`; `git_clean_prereg=True` in all three JSONs; archived `results_rsi_v{12,13,14}.json` are SHA-256-identical to `*_run1_honestfail.json`:
  - V12: pre-reg `c319184` (`2026-12-25 11:10:32 +0200`) -> archive `40edb59` (`12:47:17`), `wall_s=5776.8s`, JSON sha `c759ba48…`.
  - V13: pre-reg `ed966ca` (`12:59:13`) -> archive `589839e` (`14:42:06`), `wall_s=6111.8s`, JSON sha `45f39f93…`.
  - V14: pre-reg `25bf441` (`14:58:12`) -> archive `903f38e` (`16:28:19`), `wall_s=5366.5s`, JSON sha `88f13d9f…`.
- **Thresholds unchanged V10->V14:** `FALSIFIERS_RSI_V10_KFBRICK.md`..`FALSIFIERS_RSI_V14_FINAL.md` keep identical `K0..K7` kill numbers (`>=4/5` cycles, `cos_B>=0.70`, `Gen0<=24/40`, `lift>=+10/40`, two-sided McNemar `p<0.005`, `COMP2BUG>=+2/8`, `C1..C4>=+6/32` `p<0.05`, avg prior retention `>=0.85`, `>=90%` Joint, `IMM>=19/20`, `OFF` drop `<=1`, `NM` reg `<=1`, `OOD` drop `<=1`).
- **Benchmark virginity (independently recomputed via `normalize_rust_skeleton`):**
  - V12: `154/154` unique skeletons, `0/520` overlap vs V8..V11, `0` cycle<->OOD family overlap.
  - V13: `154/154` unique skeletons, `0/674` overlap vs V8..V12, `0` cycle<->OOD family overlap.
  - V14: `154/154` unique skeletons, `0/828` overlap vs V8..V13, `0` cycle<->OOD family overlap.
- **Eval-time `rust_doc_tool.py` isolation:** Grep across all `*.py` confirms `lookup_local_rust_docs` / `lookup_local_rust_doc_candidates` are called ONLY inside `RSIModelRunner.autonomous_discover` (`rsi_engine_v4.py:45,549,557,631`). `solve_task_with_policy` hardcodes `doc_excerpt=""` (`rsi_engine_v4.py:393,411,420,423`). `external_verify_v10_branch` (`rsi_v10_kfbrick_real.py:165-248`) never touches `rust_doc_tool`. Zero hardcoded task IDs or method-answer maps exist in `rust_doc_tool.py`.
- **Zero-replay & `.kfbrick` binary provenance (independently loaded via torch from git blobs):**
  - All `pr/c*-sleep` blobs match `pom_receipt.json` SHA-256 (`sha_ok=True`), `rank=16`, `alpha=32.0`, `start_layer=16`, `[['mlp','gate_proj'],['mlp','up_proj'],['mlp','down_proj']]`, `nan_inf=False`, unit-norm `keys` (`[1.0000,1.0000]`), distinct `fisher_diag` (`float16`, `F_eq_prev=False`).
  - Recomputed `cos_B` matches JSON to 6 decimals: V12 `[0.904595, 0.936687, 0.960977, 0.954995]`, V13 `[0.924270, 0.925665, 0.949653, 0.943491]`, V14 `[0.891866, 0.915158, 0.939288]`. `||B||` grows monotonically every cycle (V12: `1.4588->1.9610`; V13: `1.5023->2.0502`; V14: `1.3369->1.7991`).
  - Fisher mean independently verified: V12 drifts `[0.700, 1.372, 1.949, 2.559, 3.153]`; V13/V14 exact `1.0000` (`float16` rounding `1.00000-1.00007`).
  - Zero-replay enforced in code: `cyc_pairs` built solely from Cycle `c`'s `c_trajs` + 1 compiler-verified alpha-renamed variant (`rsi_v12_kfbrick_real.py:390-395`, `rsi_v13_kfbrick_real.py:400-405`, `rsi_v14_kfbrick_real.py:404-409`); `c>=2` loads solely from `active_kfbrick_ref:store/rust_master.kfbrick`.
  - Wake text-brick provenance independently checked across `pr/c1-wake..pr/c5-wake`: V12 `49/49`, V13 `43/43`, V14 `43/43` have `human_authored=False` and `source_task_id` in `DISCOVER`.
- **Dual-KL & `L15` gate calibration leakage:** `BG_CALIBRATION_TEXTS` (8 English sentences, `falsify.py:134-143`) and `DEDICATED_V9_KL_RUST_SOURCES` (12 generic Rust snippets) have **`0` skeleton overlap** with `NEARMISS`, V12 (154), V13 (154), and V14 (154).
- **All 90/90 passing solutions audited line-by-line (V12: 33, V13: 28, V14: 29):** Zero reward hacks, zero assertion weakening, zero hardcoded answers. All quirky-but-valid fixes verified (eager `OnceLock::set` ignoring `Result` on V13 `oncelock_t2`/`comp_04`, `Cell::update` on V14, `.map_or` / `.to_string()` equivalents).
- **Sandbox live test:** Re-ran `verify_11_live_exploits()` live -> `11/11` blocked (`all_blocked=True`) + 16 extra adversarial probes blocked.
- **Exact McNemar & falsifier arithmetic:** Independently recomputed from raw `pass_ids` -> exact match with every JSON field across V12, V13, V14.

---

## (b) REAL LIMITATIONS / CAVEATS

1. **Same 20 error families + 6 OOD families reused across V9-V14:** Hyperparameters (`GATE_VAL` 4->8, Online-EWC, `rust_doc_tool.py`) were iterated sequentially on the same family distribution; no unseen-family-distribution validation exists yet.
2. **Single seed (`seed=42`) everywhere:** Zero multi-seed variance estimates.
3. **`COMP2BUG_8` underpowered (`N=8`) & V14 decoupled 2-bug sites:** V14 fixed rustc short-circuiting (`>=2` simultaneous errors on 8/8), which is scientifically defensible, but also split nested types (`RefCell<BTreeSet<...>>`, `RwLock<Vec<...>>`) into separate less-coupled methods/fields; `0->2/8` has `p = 0.50`.
4. **V14 `Ctrl_NoHistory_C5Only` trained on `C4` (confounded `K3`):** C5 skipped Sleep at `3/12 < 4`, so `Ctrl_C4Only` evaluated on `C1..C4` including `C4` itself (`8/8` fresh vs `4/8` continual — exposing a real plasticity drag on C4). On truly prior `C1..C3`, continual Online-EWC won `18/24` vs `11/24` (`+7/24`, `p=0.0156`). Also `exp_repo/rsi_v14_git` `main` merged `pr/c5-wake`, leaving 3 text bricks on `main` (though `pr/c4-sleep` and evals used 0 text bricks).
5. **Reactive generic operator rules in `rust_doc_tool.py` (`25bf441`):** Generic Rust syntax rules (`+=`, `FromIterator<&`, `E0614`), explicitly added to address V13 misses.
6. **`K7` "semantic token" label overstated:** Picks first non-whitespace divergence (`rank_before > 1`), which can be syntax tokens like `' {\n'` or `')]\n'`.
7. **Weak English KL window (~7 content tokens after Qwen3 chat template) & empirical LoRA `(A,B)` Fisher.**
8. **`L15` gate is a coarse Rust-vs-non-Rust domain gate, not a family router:** Fired on `8/8` V14 `test_C5` despite 0 C5 keys and `4-5/6` `OOD_UNTRAINED`.
9. **Cosmetic FP32 `cos_A > 1.0` (`1.000044`, FP64 = `0.99999930`) & minor unexploited verifier gaps (`RLIMIT_NPROC`, raw string comments).**
10. **Discovery ceiling on harder idioms:** `f64_total_cmp_sort` `0/3` across all of V12-V14; `oncelock_get_or_init` `1/3, 1/3, 0/3`.

---

## (c) GENUINELY VERIFIED SCIENTIFIC ACCOMPLISHMENTS

- Tamper-free pre-registered continual-learning pipeline with live SHA-256-verified git-blob weight lineage, dual-`bwrap` isolation (`11/11` live blocked), and 0% AST-skeleton overlap across 982 cumulative tasks (`828` prior checked for V14).
- Strong zero-replay continual learning on `HELD_OUT_TEST (40)` matching offline joint retraining (`92%-109%`): V12 `14->28/40` (`+14, p=0.000519`, `24/32` vs `14/32` `p=0.00635`), V13 `15->24/40` (`+9, p=0.0117`, `22/32` vs `8/32` `p=0.00131`), V14 `13->23/40` (`+10, p=0.00635`, `18/24` vs `11/24` on truly prior C1-C3 `p=0.0156`).
- Working `L15` neural domain abstention (`20/20 IMM`, `10/10 OFF`, `10/10 NM` across V12-V14) & full `.kfbrick` lifecycle (`6/6` V12, `6/6` V13, `5/5` V14 exact per-task-ID git rollbacks, `<0.005 ms` dormant exact Gen 0, `43.6-48.4 ms` cold NVMe `max_abs_logit_diff == 0.0`).

---

## (d) ENGINEERING VERDICT

**YES — narrowly scoped continual zero-replay weight-update consolidation is real and rigorously demonstrated.**
**NO — general recursive self-improvement (and statistically significant zero-shot multi-bug composition) is NOT yet demonstrated.**
