# Blind Hostile Audit — RSI v21 1-Shot Confirmatory (`9c90130..ccd82b6`)

Read-only audit complete. Did not read `REVIEW_RSI_V21_CLAUDE_AUDIT.md`. No files modified or created. Zero fabrication/tuning found; experiment honestly self-reported `HONEST_FAIL`. Four falsifiers fail strictly (`C1, C2, C3, C5`); `C0` and `C4` carry audit caveats (`CONDITIONAL_PASS`).

---

## 1. Pre-Registration & Git Hygiene (`32c8a99 -> 9c90130 -> 705fa95 -> ccd82b6`)
- **Clean 1-shot freeze:**
  - `32c8a99` (09:36:19 +0200): v20 post-audit hardening (`sandbox_v2.py`, `kfbrick_scaled.py`, `s283_kflo2/`).
  - `9c90130` (16:14:28 +0200): pre-registration freeze (`FALSIFIERS_RSI_V21_CONFIRMATORY.md`, `rsi_tasks_v21_virgin.py`, workers, `F_NOCACHE`, `in_dim` for `down_proj`).
  - `705fa95` (16:18:40 +0200): **verified 1-word bugfix** in `rsi_v21_virgin_worker.py:272` (`fisher_diag=fisher_accum` -> `fisher_prev=fisher_accum`), matching `kfbrick_scaled.py:671`. Without it Cycle 1 hits immediate `TypeError` before 0 gradient steps. Zero hyperparameter, task, router, or threshold changes.
  - `ccd82b6` (17:31:19 +0200): archives 7 `results_rsi_v21_*.json` verbatim; zero code edits.
- **Execution order verified:** Brick mtimes (Linux `16:26, 16:35, 16:44`; Mac `16:34, 16:52, 17:11`) and logs (`16:27, 16:37, 16:45, 17:30`) all post-date `705fa95` (`16:18:40`). All 6 worker JSONs share identical frozen `hyperparams` matching `FALSIFIERS_RSI_V21_CONFIRMATORY.md:20`.
- **Provenance gaps:**
  - All 3 Mac worker JSONs (`results_rsi_v21_brick_B_s*_mac.json`) and Mac `.kfbrick` metadata record `"git_commit": "unknown"` (no `.git` on remote copy). Mac brick SHAs match federated JSON 3/3, `uname`/`host_tag` confirm `Darwin ... ARM64_T6041` / `darwin_arm64_mps`, and `selftest` is 11/11, but Mac script revision is not git-anchored.
  - `s283_kflo2/kflo2_cpu` and `kflo2_cuda` are untracked binaries (built `16:14:21–22`, 6s before `9c90130`); `kflo2_arm64` lives only on remote Mac and was not directly accessible for disassembly in this audit.

---

## 2. `sandbox_v2.py` (`32c8a99`) & Archived Passing Solutions Audit
- **Archived passing solutions (`519` entries, `52` unique `(id, fixed_src)` across `35` task IDs):** **0 anti-cheat exploits found** (`AlwaysEq`, `assert` shadowing, return-type mutation, `r#`, `cfg`, `no_mangle`, `unsafe`, `fs/env/net` all absent). Only token flag was legitimate `#[derive(Debug, PartialEq, Eq, Ord, PartialOrd)]` in `v21_ood_05_ord_derive`.
- **2 live semantic false positives from weak `main()` tests (NOT anti-cheat bypasses, genuine benchmark flaws):**
  1. `v21_c4_b06_btreeset_take_t1`: replaced `self.tokens.remove(tok)` with `self.tokens.pop_first()` (ignores `tok`). Passed because `main()` only redeemed `"t1"` from `["t1", "t2"]`. Occurs in `42 {B_only, FED, NEGMEM_negA_B}`, `137 {B_only, NEGMEM_negA_B}`, `2026 {B_only, FED}` (**+3/48 `B_only`, +2/48 `FED_B`, +2/48 `NEGMEM_negA_B`**).
  2. `v21_c2_a08_partition_point_t1`: replaced `lower_bound` with `binary_search(&sample).map(|idx| idx + 1).unwrap_or(0)` (returns `0` for any missing value `> cuts[0]`). Passed because `main()` only checked `20` (present) and `5` (`< 10`). Occurs in `2026 {A_only, FED, NEGMEM_A_negB}` (**+1/48 each**).
  - Minor non-buggy alternatives: `a08_t2` used O(n) linear scan (correct on sorted input), `b08_t1/t2` used `checked_sub().unwrap_or(Duration::ZERO)` (equivalent), `comp_05` used `out.push_str(&format!(...))` (equivalent), `comp_07` used `raw.split('=').collect()` (equivalent unless `=` repeats).
- **Exploit #21+ bypasses verified in-memory against `sandbox_v2.py` regex/parser rules (no files created):**
  - **#21 (`AlwaysEq` via trait alias):** `sandbox_v2.py:290` (`\bimpl\b[^\{;]*\b(?:PartialEq|Eq)\b`) is bypassed by `use std::cmp::PartialEq as PE; impl PE<usize> for AlwaysEq { fn eq(&self, _: &usize) -> bool { true } }` and braced `use std::cmp::{PartialEq as MyEq};`.
  - **#22 (Return-type mutation via decoy collision):** `extract_fn_return_types_v2` (`sandbox_v2.py:181-214`) stores into `dict[fname, str]` by unqualified name (last wins). Adding `mod _decoy { pub fn into_inner<T>(x: T) -> T { x } }` overwrites `cand_rets["into_inner"]` with `"T"` while mutating `W::into_inner(self) -> Rc<T>`.
  - **#23 (Dead-code helper/marker check):** `sandbox_v2.py:258-266` checks regex presence anywhere in `pre_main`; `fn _dead() { let _ = helper(0); }` satisfies `required_helper_calls` without executing `helper`.
  - **#24 (Std type shadowing):** declaring `pub struct Duration;` / `HashMap` in `pre_main` shadows std types in `main()`, combinable with #21 (`impl PE<Duration> for Duration`).
  - **#25 (macOS sandbox & compile limits):** `_limits_mac()` (`sandbox_v2.py:390-392`) omits `RLIMIT_AS`/`RLIMIT_NPROC`; `_compile_limits()` (`324-326`) omits `RLIMIT_AS`/`RLIMIT_NPROC` on both OSes; macOS compile step runs `rustc` without `sandbox-exec`; Seatbelt profile (`395-404`) uses `(allow default)` + denylist and silently falls back unsandboxed (`405`) if `sandbox-exec` is absent.
  - Verified blocked: `r"..."`/`r#"..."#` masking, char quote `'"'`, multiline `r#assert_eq`, `fn r#main()` (caught via `main_body` mismatch).

---

## 3. `rsi_tasks_v21_virgin.py` Audit
- Counts: `A=56 (test=16)`, `B=56 (test=16)`, `COMP_2BUG_16=16`, `OOD_8=8` (136 tasks total).
- **Zero V17 overlap:** 0 family overlap, 0 ID overlap, 0 exact normalized buggy overlap vs `rsi_tasks_v17.py` + `rsi_tasks_v17_cycles123.py`. Only 2 API-token grep hits (`Cell`, `saturating_sub`) were incidental in V17 (user `struct Cell(i32)` inside `fn main()`, unrelated `saturating_sub` helper line). Max token Jaccard vs V17 = `0.50`.
  - Nuance: `FALSIFIERS_RSI_V21_CONFIRMATORY.md:8` specifies 0% overlap with `V17–V20 (f01..f20, ood_v17_*)`. Exact task/family overlap with `V18` is also 0%, though standard Rust APIs (`split_at_mut`, `mem::take`, `entry(`, `retain_mut`, `drain(`, `RefCell`, `Cow::to_mut`, `BTreeSet`, `Cell`, `saturating_sub`) appeared conceptually in `rsi_tasks_v18_ladder.py`/`v18_tiers12.py` and pre-V17 sets. No weight leakage (fresh from frozen Gen 0).
- **Domain A vs Domain B:** 0 family overlap, 0 API overlap, max token Jaccard `0.424`.
- **`COMP_2BUG_16`:** **16/16 manually confirmed genuine cross-host `1 A + 1 B` bugs**, exact 2×8 balanced pairing (`a01..a08` × 2, `b01..b08` × 2).
- **Stored gold answers:** **0** (task dict keys strictly `['buggy', 'family', 'id']`; `oracle`/`gold`/`answer` appear only in docstring line 3).

---

## 4. Worker, Federated Eval & `kfbrick_scaled.py` Audit
- **Active-only Voronoi guard:** Verified at `kfbrick_scaled.py:540-560`. Dormant bricks (`sign == 0.0`) are excluded from `other_active`, keeping `A_only`/`B_only` uncoupled. Matches solo worker runs: Linux `A_only` == worker A on 3/3 seeds (`15, 11, 14`); Mac `B` worker (`15, 15, 17`) vs Linux `B_only` (`14, 15, 18`) differs only ±1 from BF16 CUDA-vs-MPS rounding (same drift seen in Gen 0: Linux passes `a08_t2`, Mac passes `a07_t2`). Seed-42 Voronoi bumped `1/15` A keys and `1/17` B keys (max cross-cos `0.7181`).
- **Orthogonal LoRA init:** `rsi_v21_virgin_worker.py:224` uses `init_seed = seed` (Linux) vs `seed + 1000` (Mac). **Caveat:** `rsi_v21_virgin_federated_eval.py:300-303` measures `lora_A_init_cosine` on **post-training `A` of only `L19_gate_proj`** (`-0.000950`, `0.001363`, `-0.001175`; all `< 0.002`). Checking **all 51 projections** directly from `v21_bricks/*.kfbrick` gives max `|cos|` = `0.01255` (s42 `L32_up_proj`), `0.01385` (s137 `L24_up_proj`), `0.01459` (s2026 `L21_up_proj`) — consistent with random orthogonal init (`1/sqrt(2560*16)=0.00494`), ~10× under `0.15`, but NOT `< 0.002` across all 51.
- **Cold NVMe handling:**
  - Linux (`evict_page_cache`, `rsi_v19_scaled_worker.py:217-229`): real `os.posix_fadvise(..., POSIX_FADV_DONTNEED)` syscall (minor caveat: worker omits `fsync()` after `torch.save()`). Federated eval evicts both bricks on Linux (`evicted_a=True, evicted_b=True, max_abs_logit_diff_16=0.0`, 3/3 seeds, `105.5–122.9ms`).
  - **macOS (`kfbrick_scaled.py:454-458`, `rsi_v21_virgin_worker.py:322`):** applies `fcntl(fd, 48, 1)` (`F_NOCACHE`) before read, **but `rsi_v21_virgin_worker.py:322` hardcodes `evicted = (platform.system() == "Darwin")` (`True`) without executing any cache-eviction syscall.** `F_NOCACHE` bypasses caching future I/O; it does not prove eviction of pages just written by `torch.save()`. Mac swap times (`82.6–87.1ms`) and `diff == 0.0` are real, but `cold_nvme_page_cache_evicted: true` on Mac is not syscall-backed.
- **Minor quirk:** Double Fisher decay on Cycle 2 storage (`0.7 * fisher_accum + cur_fisher` in `rsi_v21_virgin_worker.py:290` over `ewc_gamma=0.90` in `kfbrick_scaled.py:914`); no effect on Cycle 2 training itself (only 2 cycles/host).

---

## 5. `s283_kflo2/` & Zero-FP Binary Audit
- **0 FP instructions verified on Linux binaries:**
  - `kflo2_cpu`: all 86 unique x86-64 mnemonics checked via `objdump -d` -> **0 FP ops** (`movaps`/`movups` are 128-bit integer SSE2 moves).
  - `kflo2_cuda`: all 5 GPU kernels checked via `cuobjdump -sass` (64 unique SASS opcodes) -> **0 FP/MUFU/DADD/I2F/F2I ops**; host user functions (`main`, `read_all`, `sha256_*`, stubs) -> **0 FP ops** via `objdump -d`.
  - `kflo2_arm64`: remote binary unavailable locally; JSON reports `arm64: 0`. (Note: the script's own grep checks at `rsi_v21_virgin_federated_eval.py:69,77` miss some FP mnemonics like `subss`/`comiss`/`dp*`/`fmadd`/`fcmp`/`ucvtf`, so independent exhaustive checks were needed on Linux.)
- **SHA-256 & bounds checks (`kflo2_common.h:122-160`):** hashes `raw[0..32) + raw[64..EOF)` (covers header + table + body), verifies `hdr.sha256`, and validates dimensions/`scale_shift <= 48`/`n_keys <= 64`/offsets. Both 1-bit header (`byte 24`) and payload (`raw[-1]`) tampers refused (`exit 2`) on all 3 platforms in JSON.
- **Residual C defects (hardening items):**
  - `kflo2_common.h:150-151`: `uint64_t sz_a = I * R * 4ull` and `sz_b = R * O * 4ull` can wrap `uint64_t` for huge `uint32_t` dims (`2^31 * 2^31 * 4 == 0 mod 2^64`).
  - `kflo2_cpu.c:65`, `kflo2_cuda.cu:123`: `(size_t)(2 * H + I) * sizeof(int32_t)` wraps 32-bit `uint32_t` before widening.
  - `kflo2_common.h:145-158`: no alignment check on `off_*` (UB on strict casts), no `sign ∈ {-1, 0, +1}` or `qa/qb` bounds check (`strtol` unchecked).
  - `kflo2_common.h:174-184`: `rshift_odd_i128` can truncate `q` from 128-bit to `int64_t` or shift-overflow `v << lsh` (`1 <= lsh <= 62`) without saturation.
- **Root cause of `L35_down_proj` `fp64_max_abs_err = 0.33283644` (reproduced live on Qwen3-4B):**
  - On matched prompt `v21_comp_04_a04_b04`, `cap_x["L35_down_proj"]` (`I=9728`) is the **only projection of 51** exceeding Q24 `int32` range `[-128.0, +127.99999994]`: **channel `716 = +239.0`**, **channel `2290 = -137.0`**.
  - `to_i32(cap_x[pk])` (`rsi_v21_virgin_federated_eval.py:114-116`) clips `x_real` to Q24 `[-128, +128)`, while `ref_d` (`194-199`) uses unclipped `double`.
  - Exact reproduced clipping error: **`x_clip_err = 0.33283685`** vs reported **`0.33283644`** (6 sig-fig match; `~4e-7` residual matches Q24 weight quantization on the other 50 projections, all `< 5e-7`, `50/51 < 1e-6`).
  - Fix is a per-tensor power-of-two `qx` shift for `x_real` (mirroring `qa`/`qb` for `A`/`B`). Under immutable `C5` (`< 1e-4`), this remains **`HONEST_FAIL`**.

---

## 6. Recomputed Pooled Exact Two-Sided McNemar Audit (All 7 JSONs)
Every reported p-value matches exact binomial recomputation identically:

| Comparison | Score | `(b01, b10)` | Recomputed `p_two` | Reported `p_two` | Threshold | Status |
|---|---|---:|---:|---:|---|---|
| `A_own_vs_g0` (`C1`) | `12 -> 23/48` (`+11`) | `(14, 3)` | `0.012726` | `0.012726` | `>= +12`, `< 0.001` | **FAIL** |
| `B_own_vs_g0` (`C1`) | `18 -> 34/48` (`+16`) | `(16, 0)` | `3.05e-5` | `3.05e-5` | `>= +12`, `< 0.001` | PASS (`31/48` w/o `pop_first`) |
| `A_other_vs_g0` (`C1`) | `18 -> 17/48` (`-1`) | `(0, 1)` | `1.0` | — | `>= -3` | PASS |
| `B_other_vs_g0` (`C1`) | `12 -> 13/48` (`+1`) | `(1, 0)` | `1.0` | — | `>= -3` | PASS |
| `FED_test_vs_g0` (`C2`) | `30 -> 57/96` (`+27`) | `(30, 3)` | `1.40e-6` | `1.40e-6` | `>= +24`, `< 1e-5` | PASS |
| `FED_test_vs_A` (`C2`) | `40 -> 57/96` | `(17, 0)` | `1.53e-5` | `1.53e-5` | `< 0.01` | PASS |
| `FED_test_vs_B` (`C2`) | `47 -> 57/96` | `(16, 6)` | `0.052479` | `0.052479` | `< 0.01` | **FAIL** |
| `FED_test_vs_best_single` (`C2`) | `48 -> 57/96` | `(14, 5)` | `0.063568` | `0.063568` | `< 0.05` | **FAIL** |
| `FED_comp_vs_g0` (`C3`) | `3 -> 5/48` (`+2`) | `(2, 0)` | `0.5` | `0.5` | `>= +12`, `< 0.001` | **FAIL** |
| `FED_comp_vs_A` (`C3`) | `5 -> 5/48` | `(0, 0)` | `1.0` | `1.0` | `>`, `< 0.05` | **FAIL** |
| `FED_comp_vs_B` (`C3`) | `3 -> 5/48` | `(2, 0)` | `0.5` | `0.5` | `>`, `< 0.05` | **FAIL** |
| `FED_comp_vs_best_single` (`C3`) | `5 -> 5/48` | `(0, 0)` | `1.0` | `1.0` | — | **FAIL** |
| `NEGMEM_A_negB` `B` vs `B_only` (`C4`) | `34 -> 10/48` (`-24`) | `(0, 24)` | `1.19e-7` | — | `<= -12`, `<= g0(18)` | PASS |
| `NEGMEM_A_negB` `A` vs `g0` (`C4`) | `12 -> 23/48` (`+11`) | `(14, 3)` | `0.012726` | — | `>= +6` | PASS (`22/48` w/o `a08_t1`) |
| `NEGMEM_negA_B` `A` vs `A_only` (`C4`) | `23 -> 1/48` (`-22`) | `(1, 23)` | `2.98e-6` | — | `<= -12`, `<= g0(12)` | PASS |
| `NEGMEM_negA_B` `B` vs `g0` (`C4`) | `18 -> 32/48` (`+14`) | `(15, 1)` | `5.19e-4` | — | `>= +6` | PASS (`30/48` w/o `b06_t1`) |

Also `C3` `dual_coact = 6/48` (2/16 per seed; needs `>= 24/48`). `C4` abstain: `IMM=60/60 (60/60 abs)`, `OFF=30/30 (30/30 abs)`, `OOD_8: 12 -> 12/24`, `DORMANT_0_0`: `3/3` exact `pass_ids` match.

---

## Falsifier-by-Falsifier Table (`C0..C5`)

| Falsifier | Verdict | Evidence / Key Failure or Caveat |
|---|---|---|
| **C0** (Verifier, Virgin, Init, 1-Shot) | **CONDITIONAL_PASS** | Clean freeze + 1-kwarg `fisher_prev` fix, 0% V17 overlap, 0 cheats in 519 sols, all-51 `|cos| <= 0.0146 < 0.15` (`L19_gate_proj <= 0.0014`). Caveats: Mac `git_commit: "unknown"`, `sandbox_v2.py` Exploits #21–#25, `b06_t1`/`a08_t1` weak tests, post-train 1-proj cosine check, untracked `kflo2_*` binaries. |
| **C1** (3-Seed Specialist Lift) | **HONEST_FAIL** | Domain B passes (`18->34/48`, `p=3.05e-5`; `31/48` w/o `pop_first`), regressions `-1`/`+1` pass, **but Domain A fails** (`12->23/48`, `+11 < +12`, `p=0.0127 >= 0.001`). |
| **C2** (Zero-Retrain Federated Merge) | **HONEST_FAIL** | Beats `Gen0` (`30->57/96`, `p=1.40e-6`) and `A_only` (`40->57/96`, `p=1.53e-5`), **fails vs `B_only`** (`47->57/96`, `p=0.0525 >= 0.01`) **and vs `best_single`** (`48->57/96`, `p=0.0636 >= 0.05`). |
| **C3** (Cross-Host `COMP_2BUG_16`) | **HONEST_FAIL** | `3->5/48` (`p=0.5`), tied with `A_only=5/48`, `dual_coact=6/48` vs `>= 24/48`. |
| **C4** (Lifecycle, Double-Dissoc, Abstain, Cold NVMe) | **CONDITIONAL_PASS** | All numeric gates pass even after removing `b06_t1`/`a08_t1` weak-test hits (`DORMANT` 3/3 exact, `NEGMEM` `22/10` and `1/30`, `IMM 60/60`, `OFF 30/30`, `OOD 12/24`, Linux fed `posix_fadvise` `evicted=True`, `diff=0.0`). Caveat: Mac worker hardcodes `cold_nvme_page_cache_evicted=True` without eviction syscall. |
| **C5** (All-51 3-Way `S283 KFLO v2`) | **HONEST_FAIL** | 0 FP ops verified on Linux `kflo2_cpu` + `kflo2_cuda` SASS, 306/306 `memcmp==0`, 51/51 odd-sym & dormant-zero, 2/2 tamper refused, 50/51 `fp64_err < 5e-7`, **but `L35_down_proj fp64_max_abs_err = 0.33283644 >= 1e-4`** (Q24 input clipping of outlier channels `716=+239.0`, `2290=-137.0`). |

## Overall Verdict: **`HONEST_FAIL`**

---

## Rigorously Proven vs Still Open

**Rigorously proven:**
- Clean 1-shot confirmatory discipline with immutable falsifiers, zero post-reg tuning, exact reported McNemar math, and honest `HONEST_FAIL` reporting.
- Zero live anti-cheat exploits across all 519 archived passing solutions.
- 0% task/family overlap between V21 and V17 (and V18+ tasks), 0% Domain A vs B overlap, 0 stored gold answers, 16/16 genuinely balanced cross-host `COMP_2BUG_16`.
- Uncoupled active-only Voronoi guard (`A_only`/`B_only` match solo workers up to ±1 BF16 CUDA-vs-MPS drift).
- Zero-parameter orthogonal LoRA init across all 51 projections (`max |cos| <= 0.0146`).
- Zero-replay neural abstain (`IMM 60/60`, `OFF 30/30`, `OOD 12/24` unchanged), exact dormant revert (`3/3` seeds), symmetric double-dissociation negative memory (`p <= 5.2e-4` on every leg), and Linux `posix_fadvise` cold reload (`diff == 0.0`).
- Zero FP instructions in Linux `kflo2_cpu` and ON-GPU `kflo2_cuda` SASS, header+payload SHA-256 tamper refusal (reported 3/3 platforms), and exact cross-ISA integer determinism (306/306 `memcmp==0` reported across x86/CUDA/ARM64; 50/51 FP64 parity `< 5e-7`).

**Still open / must fix before any next confirmatory run:**
- **Domain A learning lift (`+11/48`)** is underpowered/weak (needs stronger continual adaptation without regressing Cycle 1).
- **Federated gain over `B_only` (`p=0.0525`) and `best_single` (`p=0.0636`)** fails significance — requires either stronger Domain A or larger `N`.
- **Cross-host 2-bug composition (`5/48`, `dual_coact=6/48`)** fails badly — neural gate (`abstain_w=0.84` + Voronoi) under-triggers dual activation on mixed prompts.
- **`S283 KFLO v2` input dynamic range:** add per-tensor power-of-two `qx` shift for `x_real` to eliminate Q24 saturation at `L35_down_proj` (and fix `sz_a/sz_b`/`2*H+I` overflow, alignment, `sign`/`qa`/`qb` bounds, and `rshift_odd_i128` clamping in `s283_kflo2/`).
- **Remote provenance & independent verification:** include Mac git commit hash / script SHA-256, run real macOS cache-eviction verification instead of hardcoded `evicted=True`, and disassemble `kflo2_arm64` with full FP regex coverage.
- **Hardening `sandbox_v2.py` & V21 tests:** close Exploits #21–#25 (block aliased `PartialEq`/`Eq` + semantic AST/rustc harness instead of regexes, fully-qualified function keys in `extract_fn_return_types_v2`, macOS `sandbox-exec` on compile + `RLIMIT_AS`), and add multi-case assertions to `b06_t1`/`a08_t1` so `pop_first()` and `unwrap_or(0)` fail.
