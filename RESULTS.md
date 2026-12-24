# Experiment Results — Growable Sparse Synapse Layer (GSSL) + Synapse-Git + PoM

**Hardware:** NVIDIA GeForce RTX 4070 Ti SUPER (16 GB) · **Base Model:** `Qwen/Qwen3-1.7B` (BF16, frozen)
**Pre-registered falsifiers:** `FALSIFIERS.md` · **Raw logs:** `results_v1_raw_lasttok.json`, `results_v2_isotropic.json`

## Summary Table (v1 vs v2 vs Controls)

| Arm / Check | Exact (30) | Paraphrase (30) | Immortal (20) | Pure Birth p95 | Eval Latency p50 | Notes |
|---|---:|---:|---:|---:|---:|---|
| **Base (F0)** | 0/30 | 0/30 | 19/20 (9 QA, 10 copy) | — | 20.8 ms | Non-vacuous unseen facts |
| **v1 GSSL Hebbian** (raw `h[-1]`) | 3/30 | 3/30 | 1/20 (raw prompt) | **0.715 ms** | 20.9 ms | **FAIL** — anisotropy cone (`off_max=0.901`) |
| **v1 GSSL Polish** (raw `h[-1]`) | 7/30 | 9/30 | 3/20 (raw prompt) | **6.57 ms** | 20.2 ms | **FAIL** — same anisotropy cone |
| **v2 GSSL Hebbian** (isotropic `h_mean - mu_bg`) | **30/30 (100%)** | **26/30 (86.7%)** | **19/20 (100% ret)** | **0.671 ms** | **20.2 ms** | Zero backprop, 0/10 unseen false fires |
| **v2 GSSL Polish** (isotropic `h_mean - mu_bg`) | **30/30 (100%)** | **26/30 (86.7%)** | **19/20 (100% ret @ N=100)** | **6.76 ms** | **20.5 ms** | Tied Hebbian on 1-token; F3 fired on cloned templates |
| **Ctrl: Seq-LoRA** (r=8, last 4 `down_proj`) | 2/30 | 1/30 | 20/20 | 253.6 ms | — | Catastrophic forgetting across its own 30 facts |
| **Ctrl: Fair Plain-RAG** (same isotropic key) | 18/30 | 7/30 | 19/20 | — | 39.9 ms | +17.6 context tokens, 2× latency (raw non-chat prompt) |

## Key Discovery: Anisotropy Cone Collapse (v1 -> v2)
- **v1 raw `h[-1]` cosine:** `exact = 1.000`, `paraphrase = 0.818`, `off-topic = 0.818 (max 0.901)` -> total overlap; slots smeared & corrupted base.
- **v2 isotropic `h_mean - mu_bg` cosine (8 generic background sentences, zero training):**
  - `exact = 1.000`
  - `unseen paraphrases = 0.734 med (0.539–0.870)`
  - `immortal off-topic = 0.190 med (0.282 max)`
  - `10 unseen off-topic = 0.199 med (0.215 max)` -> **`0/10` false fires** (`tau = 0.65`).

## Falsifier Scorecard (v2)

| # | Result | Measured Value |
|---|---|---|
| **F0** | **PASS** | Base unseen `0/30` exact, `0/30` para; immortal `19/20` (`10/10` S310 exact copy). |
| **F1a** | **PASS** | Context-free exact recall **`30/30` (100%)** on both Hebbian (`0.67 ms`) and Polish (`6.76 ms`). |
| **F1b** | **PASS** | Context-free unseen paraphrase recall **`26/30` (86.7%)** (ceiling `>= 50%`). |
| **F2** | **PASS** | Immortal retention at `N=100` synapses = **`19/20` (100% of base)**, `10/10` exact copy intact. *(Note: Seq-LoRA also kept 20/20 on chat immortal while forgetting 28/30 of its own stream.)* |
| **F3** | **FIRED (FAIL)** | At `N=100`: `first20 = 20/20`, `last20 = 6/20` (ratio `0.30 < 0.80`). Root cause: the 70 synthetic `scale_*` facts cloned identical template `"According to the internal syn_module_XXX specification, the primary codename is"`, differing by 2 digits -> mean-pooled keys collided (`top_k=4` smeared neighbors). Real limitation exposed! |
| **F4** | **GSSL WON (w/ caveat)** | GSSL `30/30` exact / `26/30` para at `20.2 ms` (`+0` tok) vs Plain-RAG `18/30` / `7/30` at `39.9 ms` (`+17.6` tok). Caveat: chat-formatted RAG + BM25 reranker would score much higher than raw completion RAG. |
| **F5** | **PASS** | Removing slots `#16..#30` reproduced state `#15` logits with **`max_abs_diff = 0.00000000`**. |
| **F6** | **PASS** | External `gate.py` refused missing PoM receipt, refused 1 immortal regression, admitted valid PR (`ADMIT: slots=15 lift=+1.000`). |
| **F7** | **PASS** | Independent `branch/rust` (`15/15`) + `branch/linux` (`15/15`) merged with **zero retraining**: **`15/15` + `15/15`**, `0` conflicts, PoM gate admitted. |
| **F8** | **PASS** | PoM prune of 10 obsolete slots -> **`0/10` ghost recall**, **`20/20` (100%)** kept recall. |
| **F10** | **MIXED (read FIRED)** | Birth **PASSED** easily: Hebbian **`0.671 ms` p95** (`< 2 ms`), Polish **`6.76 ms` p95** (`< 50 ms`). Eager Python read overhead **`0.441 ms` p50 / `0.590 ms` p95** (fired `< 0.50 ms` p95 ceiling by `0.09 ms`). |

## Honest Open Limits (Not Yet Proven)
1. **Single-token targets only** — multi-token answers & multi-step code fixes not yet tested.
2. **Near-duplicate key collision (`F3` fired)** — mean-pooling blurs prompts that share 95% boilerplate and differ by 1 ID (`syn_module_081` vs `syn_module_082`); needs entity-weighted/IDF pooling or top-1/margin gating.
3. **Eager Python read overhead (`0.59 ms` p95)** — trivially fusible via `torch.compile`/Triton, not yet done.
