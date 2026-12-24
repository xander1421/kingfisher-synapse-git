# FALSIFIERS — Growable Sparse Synapse Layer (GSSL) + Synapse-Git + PoM Experiment

**Pre-registered BEFORE any code execution or measurement.**
Immutable contract: if any falsifier fires, that hypothesis is an **HONEST FAIL / KILLED** (no moving goalposts, no threshold tuning after seeing results).

## Setup
- **Base model:** `Qwen/Qwen3-1.7B` (frozen BF16 weights on RTX 4070 Ti SUPER, greedy deterministic decoding `do_sample=False`).
- **Synapse layer (`GSSL`):** attached via PyTorch forward hooks on late layers `[L-4, L-2]` with frozen orthogonal projection `P_q` (`d_k = 256`) and hard cosine threshold `tau`.
- **Arms compared head-to-head:**
  1. `base` — frozen `Qwen3-1.7B` (null control; must score ~0% on synthetic unseen facts).
  2. `gssl_hebbian` — closed-form zero-backprop Hebbian/unembedding birth.
  3. `gssl_polish` — local 4-layer micro-gradient polish on ONLY `(v_new, g_new)`.
  4. `seq_lora` — sequential rank-8 LoRA on `down_proj` trained on the exact same stream.
  5. `plain_rag` — cosine retrieval injecting the exact fact text into prompt context (YAGNI baseline).

## Pre-Registered Falsifiers

| # | Name | Falsifier / Kill Condition |
|---|---|---|
| **F0** | **Non-Vacuous Unseen Facts** | Base model scores `> 5%` on the 30 synthetic unseen facts before any learning -> dataset leaked / vacuous -> **VOID**. |
| **F1a** | **Context-Free Exact Recall** | After birthing 30 unseen facts and **completely clearing prompt context**, exact-trigger recall is `< 80%` -> **KILLED** for that arm. |
| **F1b** | **Context-Free Paraphrase Generalization** | On unseen paraphrased phrasings of the same 30 facts (context cleared), recall is `< 50%` -> **F1b FIRES** (single-key cosine fails paraphrase generalization). |
| **F2** | **Zero Catastrophic Forgetting** | After 100 sequential live synapse births, held-out general QA + S310-style exact multi-digit copy/readback drops below `95%` of bare base, OR fails to beat `seq_lora` -> **KILLED**. |
| **F3** | **Sustained Plasticity** | Recall on slots `#81..#100` is `< 80%` of recall on slots `#1..#20` -> plasticity saturation -> **KILLED**. |
| **F4** | **Honest Plain-RAG Yardstick** | Record accuracy (exact + paraphrase), GPU latency (`ms`), and added context tokens (`0` vs `+N`) for GSSL vs `plain_rag`. If `plain_rag` beats GSSL on accuracy AND matches latency -> explicitly report RAG win (no spin). |
| **F5** | **Exact Reversible Rollback** | Unloading slots `#16..#30` fails to reproduce state `#15` logits with `max_abs_diff == 0.0` (exact tensor equality on same GPU/seed) -> **KILLED**. |
| **F6** | **PoM Gate Bites (Negative Control)** | Submitting a valid growth PR **missing** a PoM receipt OR breaking an immortal pin is accepted by `gate.py` -> vacuous gate -> **VOID**. |
| **F7** | **Zero-Retrain Parallel Branch Merge** | Independently birthing `branch/rust` (15 facts) and `branch/linux` (15 facts) from `main` and merging via `synapse_git.py` with zero retraining drops either domain below `90%` of its solo-branch recall -> **KILLED**. |
| **F8** | **PoM Pruning / Exact Unlearning** | Retiring 10 obsolete slots leaves `> 0%` ghost recall on retired facts (above base) OR drops remaining 20 facts below `95%` of pre-prune recall -> **KILLED**. |
| **F10** | **Real-Time CUDA Latency Ceiling** | Measured via real `torch.cuda.Event` (sync before/after): `gssl_hebbian` p95 birth `>= 2.0 ms`, OR `gssl_polish` p95 birth `>= 50.0 ms`, OR per-token GSSL read overhead `>= 0.5 ms` -> **LATENCY FALSIFIER FIRES**. |

---

## Run v1 Verdict (Recorded Verbatim, Untouched: `results_v1_raw_lasttok.json`)
- **PASSED:** `F0` (`0/30`), `F5` exact rollback (`max_abs_diff = 0.0`), `F10` birth latency (**`0.715 ms` p95 Hebbian**, **`6.57 ms` p95 Polish**, both far under `2 ms`/`50 ms` ceilings).
- **FAILED / KILLED on v1:** `F1a` (`7/30` Polish, `3/30` Hebbian), `F1b` (`9/30`), `F2` (immortal `4 -> 1/20`), `F3` (`6 -> 3/20`), `F6`/`F7`/`F8` (8 false merge conflicts, gate correctly refused collateral damage).
- **Root cause measured directly:** Transformer final-layer anisotropy cone (`offtopic_med = 0.818`, `offtopic_max = 0.901` overlapping `para_med = 0.818`), plus last-token syntax key (`"is"` vs `":"`), plus raw non-chat prompts breaking Qwen3-1.7B's own immortal baseline (`4/20`).

## Run v2 Pre-Registered Hypothesis (`results_v2_isotropic.json`)
Keeping all falsifier thresholds F0–F10 **strictly unchanged**, change ONLY:
1. **Isotropic Mean-Pooled Prompt Key:** `key = normalize(h_prompt.mean(dim=0) - mu_bg)` (8 generic background sentences, zero overlap with eval), `tau = 0.65`, sharp temperature weighting `softmax(30 * (sim - tau))` over slots strictly above `tau` (still exact `0` when `max_sim <= tau`).
2. **Fairness invariant:** Upgrade `plain_rag` to use the **exact same isotropic mean-pooled key** (no sandbagging the RAG control).
3. **Non-vacuous immortal eval + unseen off-topic negative set:** Use Qwen3's proper non-thinking chat wrapper on immortal QA + copy + add **10 brand-new unseen off-topic prompts** never inspected during diagnostic to test false-trigger rate out-of-sample.
