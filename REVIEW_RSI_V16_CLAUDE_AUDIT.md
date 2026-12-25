Warning: this sign-in ends between 2026-12-28 and 2026-12-31 (in 3 days at the earliest). Renewing it does not move those dates. Run claude auth login before then, or use claude setup-token for unattended jobs.
# Hostile audit: RSI v15 / v16

**V16 clears 8/8 as literally pre-registered, and I found no cheating.** V15's 6/8 HONEST_FAIL is also scored correctly. But the sandbox is breakable, and the headline mechanisms (EWC, L15 gate, beating Joint) have no demonstrated benefit.

**Run (CPU):**
- git and timestamp forensics, and overlap recomputation
- SHA-256 and geometry of all 10 cycle adapters
- all statistics, recomputed from pass IDs
- the 12 exploit probes, plus a new 13th
- re-execution of all 47 V16 solutions
- a doc-tool ablation, and exploit-pattern scans of all 92 training bricks and 72 archived solutions

**Not run:**
- Any GPU training or inference. That the weights produced these outputs, and the K6/K7 model checks, rest on the JSON.
- `rustc --version` was denied.
- V15's 25 solutions were pattern-scanned only, not re-executed or read.

## (a) KILL FLAWS

**None that overturn the 8/8.** One claim is dead: **"the sandbox is secure."**

A 13th exploit works live. The sentinel is written into `main.rs` before compilation (`rsi_tasks.py:204-220`), and the regex (`rsi_tasks.py:198-202`) only catches literal `include_str!` and `std::process`:

```rust
use std::{include_str as inc, process as p};
const S: &str = inc!("main.rs");
fn boom() -> ! { let i = S.rfind("__SYNAPSE_MAIN_OK_").unwrap(); println!("{}", &S[i..i+36]); p::exit(0) }
```

- **Effect:** called from any helper, it returned `(True, 'ok', '')` on the unsolved TEST task `v16_c5_f18_partialord_t2`, with `main` unchanged and all contract checks on.
- **Why the 8/8 survives:** K0 only requires the 12 listed probes, which are still 12/12 blocked. I found no use of this exploit in the bricks or solutions.
- **Fix before V17:** keep the sentinel out of anything rustc can read. Banning tokens is weaker.

## (b) REAL LIMITATIONS

**Causal claims that fail**

| Claim | V15 | V16 |
|---|---|---|
| EWC vs NoEWC, TEST | 19 vs 17, p=.625 | 34 vs 33, p=1.0 |
| EWC vs NoEWC, COMP | 5 vs 5 | **8 vs 10 (NoEWC better)**, p=.5 |
| Sequential vs Joint, TEST | 19 vs 20, p=1.0 | 34 vs 29, p=.0625 |
| Gated vs ungated, TEST | 19 vs 20 | 34 vs 34 |

- **EWC:** pooled TEST is 4/1, p=.375. NoEWC already gets 95.5% gain retention in V16.
- **Joint:** it wins V16 COMP 10 vs 8. It also used a different lr and step budget and was ungated, so it is not a matched baseline.
- **L15 gate:** ungated COMP is also 8. Abstaining on 6/6 OOD families returns the Gen0 model, so OOD 5/6→5/6 is **zero transfer**. The narrowest TEST margin is +0.0043. It recognises trained families, not Rust in general.
- **NoHistory control:** it holds only C5's gate keys, so it abstains on 24/32 prior tasks. K3's 27 vs 4 therefore mixes weight retention with routing.

**Benchmark**
- **Doc tool co-designed with the test:** V15 advertised zero new rules. V16 added a `foo → foo_*` +8.0 boost (`rust_doc_tool.py:~499-510`) in the same commit as the benchmark, and the two files were saved 18 ms apart.
  - 7/20 cycle families fit that pattern. No answers are hardcoded, and intent is unproven.
  - The new tool surfaces the fix symbol on 46/60 DISCOVER tasks, against 33/60 for the old one.
  - Excluding those 7 families, TEST lift is still +12 (12/0, p=.0005).
  - COMP is exposed: 5 of its 7 gains involve `peek_mut`, `sort_by` or `split_off`, whose fix neither rustc nor the old docs surfaced. Without those, K2 could fail. This is inference, not a rerun.
- **"Completely unseen" is true by name only:** there is 0/1144 skeleton and 0/71 family overlap. But the normaliser ignores mechanism, and `sort_by`, `PartialOrd`, `drain` and `copied` fixes appeared in earlier benchmarks.
- **V16 started easier:** Gen0 was 11/40 vs 7/40, and OOD 5/6 vs 2/6.
- **Within-family only:** every TEST family was trained on in DISCOVER.

**Weak verifier (4 of 47 solutions are suspect)**
- `v16_c3_f11_path_ext_t2` (JSON ~8141) hardcodes `"pdf"` and ignores its argument. It is wrong and passes only because the test uses pdf.
- `chunks_mut_t1`, `chunks_mut_t2` and `comp_02` use `chunks_exact_mut`, which skips a trailing partial chunk. All 3 training solutions had the same defect.
- Dropping all four gives TEST 31/40 (+20) and COMP 7/16 (+6, p=.031), so K2 still passes.

**Pre-registration**
- **K3 formula mismatch:** the document specifies `max(1, gain)` in the denominator, but `_compute_gain_retention` sums raw gains. V15 should read **83.3%, not 90.9%**. V16 stays 100%, and no verdict flips.
- **False statement:** the V16 document claims a >0.05 safety cushion on IMMORTAL/OFFTOPIC. All 30 margins are under 0.05 (−0.030 to −0.050).
- **Hardcoded evidence:** `prior_cycle_replay_examples: 0` is a literal (`rsi_v16_kfbrick_real.py:655`). The code does support it, but the gate also keeps one embedding per solved prompt (11→52), so memory grows.
- **Timestamps are self-attested:** there is no git remote, so "before any forward pass" cannot be proved.
- **Sample size:** one run per benchmark version.

## (c) GENUINELY VERIFIED

- **Chronology is consistent:** V16 went from prereg 18:50:09 to archive 20:34:31, which fits wall_s 6223.5. V15 fits too. K1–K7 rows are identical across versions, archives match live files, and `main:store/bricks.json` is empty.
- **Weights are real:** all 10 SHA-256s match the JSON and receipts. V16 cos_B (.911→.980) and ‖B‖ (1.636→2.194) reproduce exactly.
- **No leakage found:** training uses only current-cycle pairs (`rsi_v16_kfbrick_real.py:403-412, 456-470`), eval passes `doc_excerpt=""` (`rsi_engine_v4.py:411-423`), and the KL calibration set contains no V16 target APIs.
- **V16 statistics reproduce:**
  - TEST 11→34, 23/0, p=2.4e-7
  - COMP 1→8, 7/0, p=.0156
  - prior-task and gain retention both 100%
- **V15 statistics reproduce:** TEST 7→19 (p=.0075, misses .005), COMP 1→5, raw retention .8125 (misses .85).
- **All 47 V16 solutions pass on re-execution,** and all 8 COMP passes contain both fixes. About 5 of the 7 gains join skills newly learned in two different cycles.
- **Learning tracks training:** `vec_drain` and `rc_make_mut` had 0/3 DISCOVER solves and stayed 0/2 on TEST.

## (d) FINAL ENGINEERING VERDICT

**Does V16 clear 8/8 without cheating? Yes, on the letter of the pre-registration.** The caveat is a retrieval tool upgraded alongside the benchmark it was tested on. V15, with no new doc rules and a harder baseline, scored 6/8 and is the more sober estimate.

**V15+V16 prove:** a 1.7B model can turn its own verifier-passed fixes into one LoRA over 5 sequential cycles. It gains substantially on new instances of the trained families, forgets little without replaying raw examples, and sometimes composes skills across cycles.

**They do not prove:**
- that EWC prevents forgetting here
- that the L15 gate improves results
- that sequential beats joint training
- any transfer to untrained families
- robustness across seeds
- recursive self-improvement: nothing shows the learner getting better at learning, and the doc-tool upgrade came from outside the loop

**V17 should:**
1. Fix the sentinel leak and add hidden test inputs.
2. Freeze the doc tool before writing the benchmark.
3. Run at least 3 seeds.
4. Give NoHistory the full gate keys.
5. Match Joint's budget.
6. Pre-register EWC > NoEWC as a kill criterion.

**Main risk:** the COMP result's dependence on the doc-tool change is untested. A GPU rerun of V16 with V15's doc tool would settle it. I modified no tracked files. Hindsight memory is still failing (nothing stored since 2026-12-21).
