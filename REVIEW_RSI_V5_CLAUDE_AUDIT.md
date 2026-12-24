Warning: this sign-in ends between 2026-12-28 and 2026-12-31 (in 4 days at the earliest). Renewing it does not move those dates. Run claude auth login before then, or use claude setup-token for unattended jobs.
# Audit: RSI v4 + v5

## 1. OVERALL VERDICT: `FAIL`

**The numbers are real, but the headline claim isn't.** Hashes match, I found no planted answers, and every R0–R5 and M0–M5 numeric threshold is met. It fails on three points:
- Gen 5 is not a continuation of Gen 4's weights.
- The "strictly unseen" gains come almost entirely from renamed copies of training tasks.
- Cycle 2 passed only after its discovery code was changed following a failure on the same test set.

**Not run by me:** `rustc` was denied in this session, and I had no torch or GPU. Sandbox findings are static. Compile and score results come from your archived JSON, not my own rerun.

## 2. KILL FLAWS

### K1. Gen 5 is a fresh retrain, not continual learning (critical)
- `rsi_v5_multicycle.py:539` disables Gen 4. Line 580 then creates a new rank-12 adapter (Gen 4 is rank 8), trained on the frozen base model.
- **Proof from the weights:** I rebuilt the seed-42 starting values and compared them with Gen 5's saved L16 q/k/v/o `A` matrices. Cosine is **0.99995–0.99998**, against about 0.01 for seed 43.
- Gen 5 is one joint training run on all 21 Cycle-1 tasks plus 10 Cycle-2 tasks. "Zero forgetting" is therefore full replay, not retention.
- Gen 4 only helped find Cycle-2 training examples. No control shows it helped: Gen 4 scores 2/16 on Cycle-2 TEST, below Gen 0's 3/16.

### K2. The "unseen" gains are template recall (critical)
I normalised names, literals and integer types, then compared TEST with DISCOVER:
- **Cycle 1:** 27/27 tests match a DISCOVER task in all code before `main`, and 25/27 match as whole programs. All 12 two-bug pairings also appear in DISCOVER.
- **Cycle 2:** 7/16 match as whole programs.
- Training also adds renamed variants (`sleep_lora.py:58`), which is the same transformation that separates TEST from DISCOVER.

| Gen 5 passes | Same-family DISCOVER task was trained | Was not trained |
|---|---|---|
| Cycle 1 | **21/21** | 1/6 (`t1_01_pin`) |
| Cycle 2 | 7/8 | **0/8** |
| Total | **28/29** | **1/14** |

IDs and exact sources don't overlap, so this isn't literal leakage. But `rsi_tasks.py:3` claims zero overlap in variable names, which is false (`tbl`, `cb`, `val`, `xs` and others are shared).

### K3. Cycle 2 was tuned after failing its own test (high)
- 13:09:00: run1 fails M2 (+3) and M3 (+2 vs Gen 0, +3 vs Gen 4).
- 13:12:16: `rust_doc_tool.py` and `rsi_engine_v4.py` are modified. `rsi_v5_multicycle.py` follows at 13:15:10.
- 13:34:41: the rerun passes on the same 16 tests. M3's lift over Gen 0 is exactly the required +4.
- `rust_doc_tool.py:425-426` says its ranking stops "RefCell, VecDeque, OnceLock, Mutex" being drowned out. All four are Cycle-2 family types.
- Discovery of `refcell`, `oncelock` and `mem_replace` went from unsolved to solved. Gen 5 now passes the `oncelock` and `mem_replace` tests.
- Run1 is disclosed, but one pass after a failure and a code change is not a clean pre-registered confirmation.

### K4. The submitted Cycle-1 code did not produce the Cycle-1 result (medium)
- `results_rsi_v4.json` dates from 12:35:25; the engine and doc tool changed at 13:12:16.
- This looks like a real edit: line numbers cited in the 12:40 review (`REVIEW_RSI_V4_R2.md`) are now off by about 18 in the engine and 6 in the doc tool.
- Gen 4's scores were re-evaluated later. The Gen 1–3 results were not rerun with the submitted code.

## 3. NON-KILL OBSERVATIONS

**Sandbox**
- `rustc` runs outside `bwrap`, protected only by a text filter (`rsi_tasks.py:183-216`). I confirmed the filter misses `include_str/**/!(…)`, `use std::include_str as s; s!(…)` and `#[path="…"] mod m;`.
- By Rust's rules these should let generated code read host files at compile time. The M0 probes test only the plain spelling.
- There are no memory or process limits. No stored brick or solution uses any of this.

**Questionable solutions (not hardcoded cheats)**
- Six use `.clone()` where the task intends `mem::take`, so the source is never emptied and the tests don't notice:
  - Bricks: `d1_02_mem_take`, `d2_04_take_path`, `d2_12_take_fnmut`
  - Gen 5: `t1_02_mem_take`, `t2_04_take_path`, `t2_12_take_fnmut`
- Example: `fn consume_payload(env: &mut Envelope) -> String { env.payload.clone() }`
- Excluding the three Gen 5 cases gives 19/27 and 26/43, still above M3's thresholds.
- `c2_t1_05_oncelock` has a redundant `get_or_init` then `get`, which is harmless.

**Measurement**
- **Significance:** Cycle-2 gains aren't significant even in the best case (exact McNemar p = 0.125 vs Gen 0, 0.0625 vs Gen 4).
- **M1:** "zero damage" allows a drop of 1, and both measures dropped by 1. Gen 5 also says humans exhale "Oxygen".
- **M2:** compares a two-step, two-brick policy with one-shot Gen 4, with no matched control.
- **Off-topic item 10:** accepts any answer containing the letter "a".
- **Gen 3:** scores below Gen 2 (19 vs 20); R2 passes on Gen 2's lift.
- **"Independent" reproduction:** same code, same weights and hardcoded expected scores. It confirms evaluation, not training.
- **Pre-registration:** can't be proven, since the falsifier files were never committed. The v5 file and `rsi_tasks_c2.py` were written within 0.04 s of each other.

**What is proven**
- A LoRA trained on compiler-verified, self-found fixes makes this 1.7B model reliably repair renamed versions of those bugs in one shot: Cycle 1 goes from 9/27 to 22/27.

**What is not proven**
- Continual or recursive weight improvement.
- Transfer to untrained patterns, or two-bug Cycle-2 repair (**0/6**).
- Multi-file repositories, or anything beyond two cycles.

## 4. VERIFICATION TABLE

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | OS sandbox | **PARTIAL** | All listed flags and timeouts are present (`rsi_tasks.py:196-246`). Archived probes: 5/5 blocked. The compile-time filter can be bypassed (3 variants). |
| 2 | Zero human rules, neutral doc tool | **PASS on the letter, neutrality qualified** | Read all 474 lines: no answer map or task IDs. Eval always uses `doc_excerpt=""` (`rsi_engine_v4.py:420,423`). Only Qwen3-1.7B is loaded. Ranking was tuned around Cycle-2 types (K3), and slices get a hand-set boost (`:269-273`). |
| 3 | Split disjointness | **PASS on the letter, FAIL in substance** | Families 15 vs 10, overlap 0. ID and source overlap 0. Gold stripped (`rsi_tasks.py:832`, `rsi_tasks_c2.py:934`). KL uses `BG_CALIBRATION_TEXTS` only (`rsi_v5_multicycle.py:581`). Gates receive only GATE_VAL, NEARMISS and IMMORTAL. See K2. |
| 4 | Git and SHA-256 | **PASS** | All 7 branches match their receipts, and the LoRA hashes match the JSONs. Gen 4 is `6e30c302…` in both repos; Gen 5 and `main` are `4c0c003f…`. `c2-wake` has a different file hash (`528c7c72…`) but identical tensors. The JSONs store no brick or policy hashes, only pass flags. |
| 4b | Rollback | **PASS, but weak** | It checks out commits and reloads Gen 4 from git (`:665-680`). Gen 0 is just "hooks off", since base weights never change. Only total scores are compared. |
| 5 | 21 + 10 bricks, 29 solutions | **PASS with flags** | Read all 60. No hardcoded outputs or tampering; 6 clone workarounds. |
| 5b | Logit lens | **PASS with flag** | Real forward-pass hooks on identical prompts (`:124-197`). L12 is identical and L18 onward differs, as expected with LoRA starting at L16. 1 of 3 probes targets `;\n`, most likely a blank-line choice rather than a fix. |
| 6 | R0–R5 | **Thresholds met** | Gen 0 = 9; R1 +4 (exactly the minimum); R2 +7 and +9; rollback 9 = 9; 12 probes; R5 +11. This was the fourth archived v4 run, on a test set reused since v1. |
| 6b | M0–M5 | **Thresholds met, M3's title claim is false** | M0: Gen 0 = 3; M1: drops of 1 and 1; M2 +6; M3: +4, +5, 22/27, +17; M4: 19/20, 0, 1, exact; M5: 3 probes. "Continual" is contradicted by K1. |

## What would change the verdict
1. Start Gen 5 from Gen 4's weights, and include a joint-retrain control and a control without Gen 4.
2. Freeze and commit the code and falsifiers, then run once on a new test set.
3. Build that test set from structurally new programs, and report trained and untrained patterns separately.
4. Run `rustc` inside `bwrap`.

Alternatively, narrow the claim to "self-found fixes can be consolidated into weights for known bug templates". The current evidence would support a `QUALIFIED_PASS` on that.
