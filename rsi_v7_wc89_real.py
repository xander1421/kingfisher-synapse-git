#!/usr/bin/env python3
"""RSI v7: Frozen Pre-Registered Kingfisher WC89 MLP-Only Zero-Replay Continual Weight RSI on Virgin V7 Structural-OOD.

Strictly implements `FALSIFIERS_RSI_V7_WC89.md` (`W0..W5`):
  - Single frozen git-committed run (records `git HEAD` SHA + clean-tree status of all tracked files).
  - Dual-`bwrap` OS kernel sandbox (wraps BOTH `rustc -F unsafe_code` AND `/prog` + `RLIMIT` + 9 live exploits).
  - End-to-end weight provenance: trains BOTH `Gen 4_WC89` (Cycle 1) AND `Gen 5_Online_WC89` (Cycle 2)
    from self-discovered Cycle-1 (`pr/gen-3`) and Cycle-2 (`pr/c2-wake`) bricks under this exact frozen commit!
  - Kingfisher WC89 MLP-Only (`gate_proj, up_proj, down_proj`, `L16..L27`, `rank=8`, `2,359,296` params;
    Attention `Q/K/V/O` 100% frozen!) + Dual-KL (English `BG_CALIBRATION_TEXTS` + unlabeled Rust self-distillation
    from frozen `Gen 0`'s own greedy completions on `NEARMISS` + 6 generic Rust calibration snippets) + gentle L2-SP.
  - **TRUE Zero-Replay Continual Weight Evolution (`Gen 4_WC89 -> Gen 5_Online_WC89`):**
    Initialized directly from git blob `pr/gen-4-wc89:store/sleep_lora.pt` with **`0` Cycle-1 replay examples**,
    plus causal controls `Ctrl_C2Only_FromGen0_WC89` and `Ctrl_JointRetrain_WC89` (same `2.36M` MLP `rank=8`).
  - Evaluated (`0` bricks, `1-shot`) on:
      * Brand-new virgin `V7_STRUCTURAL_TRAINED` (18 programs, `0/18` normalized skeleton overlap vs C1+C2+V6)
      * Brand-new virgin `V7_STRUCTURAL_UNTRAINED` (6 brand-new unseen families, reported strictly separately)
      * Cycle-1 `HELD_OUT_TEST` (27) + Cycle-2 `HELD_OUT_TEST` (16) = 43 tasks
      * `IMMORTAL` (20), `NEARMISS` (10), hardened untouched `UNSEEN_OFFTOPIC` (10)
      * Exact per-task-ID 2-level git+weight rollback (`Gen 5_Online_WC89 -> Gen 4_WC89 -> Gen 0`)
      * Semantic non-whitespace GPU `L12..L27` weight logit-lens (`Gen 4_WC89 -> Gen 5_Online_WC89`, `0` bricks)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path("/home/alex/synapse-git")
sys.path.insert(0, str(ROOT))

from falsify import BG_CALIBRATION_TEXTS, MODEL_PATH, qwen_chat
from rsi_engine_v4 import (
    ErrorCodeBrickIndex,
    RSIModelRunner,
    _git,
    commit_rsi_state,
    eval_heldout_test,
    eval_immortal_with_index,
    make_self_discovered_brick,
)
from rsi_tasks import load_verified_splits
from rsi_tasks_c2 import load_verified_c2_splits
from rsi_tasks_structural_ood import load_verified_structural_ood_splits, verify_zero_skeleton_overlap
from rsi_tasks_structural_ood_v7 import load_verified_v7_structural_splits
from rsi_v5_multicycle import external_verify_c2_branch, load_lora_from_git_ref
from rsi_v6_real import (
    compute_weight_lineage,
    eval_hardened_offtopic,
    eval_task_list,
    exact_mcnemar_p,
    run_semantic_weight_logit_lens,
    verify_dual_bwrap_9_exploits,
)
from sleep_lora import SleepLoRAController, alpha_rename_verified_variants

V4_REPO = ROOT / "exp_repo" / "rsi_v4_git"
V4_RESULTS = ROOT / "results_rsi_v4.json"
V7_REPO = ROOT / "exp_repo" / "rsi_v7_git"
V7_BUILD = ROOT / "exp_repo" / "rsi_v7_build"
OUT_JSON = ROOT / "results_rsi_v7.json"

WC89_MLP_PROJS: Tuple[Tuple[str, str], ...] = (
    ("mlp", "gate_proj"),
    ("mlp", "up_proj"),
    ("mlp", "down_proj"),
)

TRACKED_PRE_REG_FILES = [
    "FALSIFIERS_RSI_V7_WC89.md",
    "rsi_tasks.py",
    "rsi_tasks_c2.py",
    "rsi_tasks_structural_ood.py",
    "rsi_tasks_structural_ood_v7.py",
    "rust_doc_tool.py",
    "sleep_lora.py",
    "rsi_engine_v4.py",
    "rsi_v5_multicycle.py",
    "rsi_v6_real.py",
    "rsi_v7_wc89_real.py",
]

# 6 generic unlabeled Rust calibration prompts for self-distillation KL (basic mut/match/option/struct — 0% overlap with any C1/C2/V6/V7 test family!)
GENERIC_RUST_CALIB_SRC: List[Tuple[str, str]] = [
    (
        "struct Point { x: i32, y: i32 }\nimpl Point { fn move_x(&mut self, dx: i32) { self.x += dx; } }\nfn main() { let p = Point { x: 1, y: 2 }; p.move_x(3); }",
        "error[E0596]: cannot borrow `p` as mutable, as it is not declared as mutable",
    ),
    (
        "struct Pair { a: i32, b: i32 }\nimpl Pair { fn sum(&self) -> i32 { self.a + self.b } }\nfn main() { let p = Pair { a: 2, b: 5 }; let s: String = p.sum(); }",
        "error[E0308]: mismatched types: expected `String`, found `i32`",
    ),
    (
        "struct Counter { n: usize }\nimpl Counter { fn inc(&self) { self.n += 1; } }\nfn main() { let mut c = Counter { n: 0 }; c.inc(); }",
        "error[E0594]: cannot assign to `self.n`, which is behind a `&` reference",
    ),
    (
        "struct Boxed { v: Vec<i32> }\nimpl Boxed { fn first(&self) -> i32 { self.v.first() } }\nfn main() { let b = Boxed { v: vec![1, 2] }; assert_eq!(b.first(), 1); }",
        "error[E0308]: mismatched types: expected `i32`, found `Option<&i32>`",
    ),
    (
        'enum State { On, Off }\nfn label(s: State) -> &\'static str { match s { State::On => "on" } }\nfn main() { assert_eq!(label(State::On), "on"); }',
        "error[E0004]: non-exhaustive patterns: `State::Off` not covered",
    ),
    (
        "fn double_all(xs: &[i32]) -> Vec<i32> { let out = Vec::new(); for &x in xs { out.push(x * 2); } out }\nfn main() { assert_eq!(double_all(&[1, 2]), vec![2, 4]); }",
        "error[E0596]: cannot borrow `out` as mutable, as it is not declared as mutable",
    ),
]


def train_wc89_dual_kl(
    runner: RSIModelRunner,
    ctrl: SleepLoRAController,
    train_pairs: List[Tuple[str, str, str]],
    bg_en_prompts: List[str],
    rust_self_kl: List[Tuple[str, str]],
    kl_from_current: bool,
    epochs: int,
    lr: float,
    lam_en: float,
    lam_rust: float,
    lam_l2: float = 0.0,
    fisher_diag: Optional[Dict[str, torch.Tensor]] = None,
    lam_ewc: float = 0.0,
    grad_accum: int = 4,
    seed: int = 42,
) -> Dict:
    """Train WC89 MLP-only Sleep-LoRA with Dual-KL (English + unlabeled Rust self-KL), L2-SP, and optional Diagonal Fisher EWC."""
    t0 = time.time()
    model = runner.model
    tok = runner.tok
    device = runner.device
    need_anchor = (lam_l2 > 0.0) or (lam_ewc > 0.0 and fisher_diag is not None)
    anchor_params = {k: v.detach().clone() for k, v in ctrl.adapters.state_dict().items()} if need_anchor else None
    fisher_dev = (
        {k: v.float().to(device) for k, v in fisher_diag.items()}
        if (lam_ewc > 0.0 and fisher_diag is not None)
        else None
    )

    if kl_from_current:
        ctrl.enable()
    else:
        ctrl.disable()

    en_refs, ru_refs = [], []
    with torch.no_grad():
        for txt in bg_en_prompts:
            ids = tok(txt, return_tensors="pt").input_ids.to(device)
            tw = min(32, ids.shape[1])
            h_e = model.model(input_ids=ids, use_cache=False).last_hidden_state[:, -tw:, :]
            lg = model.lm_head(h_e).float()
            en_refs.append((ids.cpu(), F.softmax(lg.reshape(-1, lg.shape[-1]), dim=-1).detach().cpu(), tw))
            del ids, h_e, lg
        for p, gen in rust_self_kl:
            p_ids = tok(p, return_tensors="pt").input_ids[0]
            f_ids = tok(p + gen, return_tensors="pt").input_ids[0]
            if len(f_ids) <= len(p_ids) + 2:
                continue
            f_t = f_ids.unsqueeze(0).to(device)
            h_r = model.model(input_ids=f_t, use_cache=False).last_hidden_state[:, len(p_ids) - 1 : -1, :]
            # Chunk lm_head to avoid huge [T, 151936] FP32 peaks
            p_chunks = []
            for s0 in range(0, h_r.shape[1], 32):
                lg_c = model.lm_head(h_r[:, s0 : s0 + 32, :]).float()
                p_chunks.append(F.softmax(lg_c.reshape(-1, lg_c.shape[-1]), dim=-1).detach().cpu())
                del lg_c
            ru_refs.append((f_t.cpu(), len(p_ids), torch.cat(p_chunks, dim=0)))
            del f_t, h_r, p_chunks
    torch.cuda.empty_cache()

    ctrl.enable()
    exs = []
    for b_src, r_err, f_src in train_pairs:
        p = runner.build_repair_prompt(b_src, r_err, [], doc_excerpt="")
        ans = f"```rust\n{f_src.strip()}\n```{tok.eos_token}"
        p_ids = tok(p, return_tensors="pt").input_ids[0]
        f_ids = tok(p + ans, return_tensors="pt").input_ids[0]
        if len(f_ids) > len(p_ids):
            exs.append((f_ids.unsqueeze(0), len(p_ids)))

    opt = torch.optim.AdamW(ctrl.parameters(), lr=lr, weight_decay=0.01)
    rng = torch.Generator().manual_seed(seed)
    ce_h, kle_h, klr_h = [], [], []
    opt.zero_grad(set_to_none=True)
    steps = 0

    def _chunked_ce_backward(h_slice: torch.Tensor, targets: torch.Tensor, scale: float, chunk: int = 32) -> float:
        # Mathematically exact CE over target tokens while keeping peak lm_head VRAM < 25 MiB
        t_len = targets.shape[0]
        h_det = h_slice.detach().requires_grad_(True)
        h_grad = torch.zeros_like(h_det)
        total_loss = 0.0
        for s0 in range(0, t_len, chunk):
            s1 = min(t_len, s0 + chunk)
            hc = h_det[:, s0:s1, :].detach().requires_grad_(True)
            lg = model.lm_head(hc).float()
            loss_c = F.cross_entropy(lg.reshape(-1, lg.shape[-1]), targets[s0:s1], reduction="sum") / float(t_len)
            total_loss += float(loss_c.item())
            (loss_c * scale).backward()
            h_grad[:, s0:s1, :] = hc.grad
            del hc, lg, loss_c
        h_slice.backward(h_grad)
        return total_loss

    def _chunked_kl_backward(h_slice: torch.Tensor, ref_probs_cpu: torch.Tensor, scale: float, chunk: int = 32) -> float:
        # Mathematically exact batchmean KL while keeping peak lm_head VRAM < 25 MiB
        t_len = h_slice.shape[1]
        h_det = h_slice.detach().requires_grad_(True)
        h_grad = torch.zeros_like(h_det)
        total_kl = 0.0
        for s0 in range(0, t_len, chunk):
            s1 = min(t_len, s0 + chunk)
            hc = h_det[:, s0:s1, :].detach().requires_grad_(True)
            lg = model.lm_head(hc).float()
            ref_c = ref_probs_cpu[s0:s1].to(device)
            kl_c = F.kl_div(F.log_softmax(lg.reshape(-1, lg.shape[-1]), dim=-1), ref_c, reduction="sum") / float(t_len)
            total_kl += float(kl_c.item())
            (kl_c * scale).backward()
            h_grad[:, s0:s1, :] = hc.grad
            del hc, lg, ref_c, kl_c
        h_slice.backward(h_grad)
        return total_kl

    for ep in range(epochs):
        order = torch.randperm(len(exs), generator=rng).tolist()
        for bi, idx in enumerate(order):
            f_ids_cpu, p_len = exs[idx]
            f_ids = f_ids_cpu.to(device)
            h_f = model.model(input_ids=f_ids, use_cache=False).last_hidden_state[:, p_len - 1 : -1, :]
            ce_val = _chunked_ce_backward(h_f, f_ids[0, p_len:], scale=1.0 / float(grad_accum))
            del f_ids, h_f

            e_ids, e_ref, tw = en_refs[(ep * len(exs) + bi) % len(en_refs)]
            h_e = model.model(input_ids=e_ids.to(device), use_cache=False).last_hidden_state[:, -tw:, :]
            kle_val = _chunked_kl_backward(h_e, e_ref, scale=lam_en / float(grad_accum))
            del h_e

            r_ids, r_plen, r_ref = ru_refs[(ep * len(exs) + bi) % len(ru_refs)]
            h_r = model.model(input_ids=r_ids.to(device), use_cache=False).last_hidden_state[:, r_plen - 1 : -1, :]
            klr_val = _chunked_kl_backward(h_r, r_ref, scale=lam_rust / float(grad_accum))
            del h_r

            if anchor_params is not None:
                reg = None
                if lam_l2 > 0.0:
                    reg = lam_l2 * sum(((pc - anchor_params[k]) ** 2).sum() for k, pc in ctrl.adapters.named_parameters())
                if lam_ewc > 0.0 and fisher_dev is not None:
                    ewc = lam_ewc * sum((fisher_dev[k] * ((pc - anchor_params[k]) ** 2)).sum() for k, pc in ctrl.adapters.named_parameters())
                    reg = ewc if reg is None else (reg + ewc)
                if reg is not None:
                    (reg / float(grad_accum)).backward()
                    del reg

            ce_h.append(ce_val)
            kle_h.append(kle_val)
            klr_h.append(klr_val)

            if (bi + 1) % grad_accum == 0 or bi == len(order) - 1:
                torch.nn.utils.clip_grad_norm_(ctrl.parameters(), 1.0)
                opt.step()
                opt.zero_grad(set_to_none=True)
                steps += 1

    return {
        "train_examples": len(exs),
        "epochs": epochs,
        "lr": lr,
        "lam_en": lam_en,
        "lam_rust": lam_rust,
        "lam_l2": lam_l2,
        "lam_ewc": lam_ewc,
        "kl_from_current": kl_from_current,
        "optimizer_steps": steps,
        "num_lora_params": ctrl.num_params(),
        "rank": ctrl.rank,
        "target_projs": [list(x) for x in ctrl.target_projs],
        "ce_first5": round(sum(ce_h[:5]) / max(1, len(ce_h[:5])), 4),
        "ce_last5": round(sum(ce_h[-5:]) / max(1, len(ce_h[-5:])), 4),
        "kl_en_last5": round(sum(kle_h[-5:]) / max(1, len(kle_h[-5:])), 5),
        "kl_rust_last5": round(sum(klr_h[-5:]) / max(1, len(klr_h[-5:])), 5),
        "train_wall_s": round(time.time() - t0, 1),
    }


def compute_wc89_diagonal_fisher(
    runner: RSIModelRunner,
    ctrl: SleepLoRAController,
    train_pairs: List[Tuple[str, str, str]],
    max_clamp: float = 50.0,
) -> Dict[str, torch.Tensor]:
    """Compute dimensionless normalized Diagonal Empirical Fisher over THIS cycle's OWN pairs (0 prior replay!)."""
    model = runner.model
    tok = runner.tok
    device = runner.device
    was_en = ctrl.enabled
    ctrl.enable()
    fisher = {k: torch.zeros_like(p, dtype=torch.float32, device="cpu") for k, p in ctrl.adapters.named_parameters()}
    n_valid = 0
    try:
        for b_src, r_err, f_src in train_pairs:
            p_txt = runner.build_repair_prompt(b_src, r_err, [], doc_excerpt="")
            ans = f"```rust\n{f_src.strip()}\n```{tok.eos_token}"
            p_ids = tok(p_txt, return_tensors="pt").input_ids[0]
            f_ids = tok(p_txt + ans, return_tensors="pt").input_ids[0]
            if len(f_ids) <= len(p_ids):
                continue
            ctrl.adapters.zero_grad(set_to_none=True)
            f_t = f_ids.unsqueeze(0).to(device)
            h_f = model.model(input_ids=f_t, use_cache=False).last_hidden_state[:, len(p_ids) - 1 : -1, :]
            targets = f_t[0, len(p_ids) :]
            t_len = targets.shape[0]
            h_det = h_f.detach().requires_grad_(True)
            h_grad = torch.zeros_like(h_det)
            for s0 in range(0, t_len, 32):
                s1 = min(t_len, s0 + 32)
                hc = h_det[:, s0:s1, :].detach().requires_grad_(True)
                lg = model.lm_head(hc).float()
                loss_c = F.cross_entropy(lg.reshape(-1, lg.shape[-1]), targets[s0:s1], reduction="sum") / float(t_len)
                loss_c.backward()
                h_grad[:, s0:s1, :] = hc.grad
                del hc, lg, loss_c
            h_f.backward(h_grad)
            for k, param in ctrl.adapters.named_parameters():
                if param.grad is not None:
                    fisher[k] += param.grad.detach().float().cpu() ** 2
            del f_t, h_f, h_det, h_grad
            n_valid += 1
        ctrl.adapters.zero_grad(set_to_none=True)
    finally:
        if not was_en:
            ctrl.disable()
    if n_valid > 0:
        tot_sum = sum(float(v.sum().item()) for v in fisher.values())
        tot_n = sum(v.numel() for v in fisher.values())
        mean_raw = max(tot_sum / max(1, tot_n), 1e-12)
        for k in fisher:
            fisher[k] = (fisher[k] / mean_raw).clamp(0.0, max_clamp)
        # Re-normalize AFTER clamping heavy tail so mean(F_c) == 1.0000 exact on every cycle!
        post_sum = sum(float(v.sum().item()) for v in fisher.values())
        mean_post = max(post_sum / max(1, tot_n), 1e-12)
        for k in fisher:
            fisher[k] = fisher[k] / mean_post
    return fisher


def compute_wc89_lineage(ctrl_before: SleepLoRAController, ctrl_after: SleepLoRAController, model) -> Dict[str, float]:
    ctrl_r43 = SleepLoRAController(
        model,
        start_layer=ctrl_after.start_layer,
        rank=ctrl_after.rank,
        alpha=ctrl_after.alpha,
        seed=43,
        target_projs=ctrl_after.target_projs,
    )
    a_pre = torch.cat([m.A.detach().double().cpu().flatten() for m in ctrl_before.adapters.values()])
    a_post = torch.cat([m.A.detach().double().cpu().flatten() for m in ctrl_after.adapters.values()])
    a_r43 = torch.cat([m.A.detach().double().cpu().flatten() for m in ctrl_r43.adapters.values()])
    b_pre = torch.cat([m.B.detach().double().cpu().flatten() for m in ctrl_before.adapters.values()])
    b_post = torch.cat([m.B.detach().double().cpu().flatten() for m in ctrl_after.adapters.values()])
    return {
        "rank_before": ctrl_before.rank,
        "rank_after": ctrl_after.rank,
        "params_before": ctrl_before.num_params(),
        "params_after": ctrl_after.num_params(),
        "target_projs": [list(x) for x in ctrl_after.target_projs],
        "cos_A_gen4_gen5": round(float(F.cosine_similarity(a_pre, a_post, dim=0).clamp(-1.0, 1.0)), 6),
        "cos_A_rand43_gen5": round(float(F.cosine_similarity(a_r43, a_post, dim=0).clamp(-1.0, 1.0)), 6),
        "cos_B_gen4_gen5": round(float(F.cosine_similarity(b_pre, b_post, dim=0).clamp(-1.0, 1.0)), 6),
        "l2_B_gen4": round(float(b_pre.norm()), 5),
        "l2_B_gen5": round(float(b_post.norm()), 5),
        "l2_B_delta": round(float((b_post - b_pre).norm()), 5),
    }


def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    t_start = time.time()
    tmpdir = V7_BUILD
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)

    # 0. Verify frozen git pre-registration cleanliness
    git_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    git_dirty = subprocess.check_output(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--"] + TRACKED_PRE_REG_FILES,
        text=True,
    ).strip()
    git_clean_prereg = (git_dirty == "")
    print(f"0. Pre-registration git HEAD={git_head} | core_files_clean={git_clean_prereg}", flush=True)

    # Start V7 repo from Cycle-1 `pr/gen-3` brick provenance (so BOTH Gen 4_WC89 & Gen 5_Online_WC89 are produced cleanly here!)
    assert V4_REPO.exists() and V4_RESULTS.exists()
    shutil.rmtree(V7_REPO, ignore_errors=True)
    shutil.copytree(V4_REPO, V7_REPO, ignore=shutil.ignore_patterns("fsmonitor--daemon*"))
    v4_data = json.loads(V4_RESULTS.read_text())
    gen0_commit = v4_data["generations"]["Gen0"]["commit"]
    # Reset main to Gen 3 merge commit so Gen 4_WC89 -> c2-wake -> Gen 5_Online_WC89 forms one clean linear lineage!
    g3_merge_commit = v4_data["generations"]["Gen3"]["commit"]
    _git(V7_REPO, "checkout", "main")
    _git(V7_REPO, "reset", "--hard", g3_merge_commit)

    try:
        print("1. Live Dual-`bwrap` OS Sandbox Proof (9 exploits incl. 3 compile-time bypasses)...", flush=True)
        sb_report = verify_dual_bwrap_9_exploits(tmpdir)
        print(f"   Dual-bwrap Sandbox: {sb_report['blocked_count']}/{sb_report['total']} blocked (all={sb_report['all_blocked']})", flush=True)

        print("2. Verifying C1 (80) + C2 (42) + V6 (24) + Brand-New Virgin V7 Structural-OOD (24) & 0% Skeleton Overlap...", flush=True)
        c1_splits = load_verified_splits(tmpdir)
        c2_splits = load_verified_c2_splits(tmpdir)
        v6_splits = load_verified_structural_ood_splits(tmpdir)
        v7_splits = load_verified_v7_structural_splits(tmpdir)
        prior_all = (
            c1_splits["discover_1bug"]
            + c1_splits["discover_2bug"]
            + c2_splits["c2_discover_1bug"]
            + c2_splits["c2_discover_2bug"]
            + v6_splits["structural_trained"]
            + v6_splits["structural_untrained"]
        )
        all_v7 = v7_splits["v7_structural_trained"] + v7_splits["v7_structural_untrained"]
        skel_ov_n, skel_ov = verify_zero_skeleton_overlap(prior_all, all_v7)
        assert skel_ov_n == 0, f"Skeleton overlap: {skel_ov}"
        prior_fams = {t["family"] for t in prior_all}
        v7_u_fams = {t["family"] for t in v7_splits["v7_structural_untrained"]}
        assert not (prior_fams & v7_u_fams), f"Untrained family overlap: {prior_fams & v7_u_fams}"
        print(f"   Skeleton overlap={skel_ov_n}/24 vs C1+C2+V6 | Untrained family overlap=0 | All 170 tasks dual-bwrap verified!", flush=True)

        print(f"3. Loading {MODEL_PATH} BF16 on CUDA:0...", flush=True)
        tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, dtype=torch.bfloat16, local_files_only=True).to("cuda:0").eval()
        for p in model.parameters():
            p.requires_grad_(False)
        runner = RSIModelRunner(model, tok)
        _ = runner.generate(qwen_chat("hi"), max_new_tokens=4)
        torch.cuda.synchronize()

        empty_idx = ErrorCodeBrickIndex([])
        pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}
        pol_ctrl2 = {"gen": 4, "max_bricks": 0, "cascade_steps": 2, "min_norm_score": 0.20}

        def eval_full_0brick(tag: str) -> Dict:
            imm, _ = eval_immortal_with_index(runner, empty_idx)
            off, off_recs = eval_hardened_offtopic(runner)
            nm = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"{tag}_nm")["ok"] for t in c1_splits["nearmiss"])
            c1v = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"{tag}_c1v")["ok"] for t in c1_splits["gate_val"])
            c2v = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"{tag}_c2v")["ok"] for t in c2_splits["c2_gate_val"])
            c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, f"{tag}_c1")
            c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, f"{tag}_c2")
            v7_tr = eval_task_list(runner, [], pol0, v7_splits["v7_structural_trained"], tmpdir, f"{tag}_v7t")
            v7_un = eval_task_list(runner, [], pol0, v7_splits["v7_structural_untrained"], tmpdir, f"{tag}_v7u")
            c1_recs = c1["records_1bug"] + c1["records_2bug"]
            c2_recs = c2["records_1bug"] + c2["records_2bug"]
            return {
                "c1_ok": c1["total_ok"],
                "c1_1b": c1["test_1bug_ok"],
                "c1_2b": c1["test_2bug_ok"],
                "c1_pass_ids": [r["id"] for r in c1_recs if r["ok"]],
                "c1_pass_mask": [bool(r["ok"]) for r in c1_recs],
                "c1_records": c1_recs,
                "c2_ok": c2["total_ok"],
                "c2_1b": c2["test_1bug_ok"],
                "c2_2b": c2["test_2bug_ok"],
                "c2_pass_ids": [r["id"] for r in c2_recs if r["ok"]],
                "c2_pass_mask": [bool(r["ok"]) for r in c2_recs],
                "c2_records": c2_recs,
                "combined_43": c1["total_ok"] + c2["total_ok"],
                "combined_43_mask": [bool(r["ok"]) for r in (c1_recs + c2_recs)],
                "v7_trained": v7_tr,
                "v7_untrained": v7_un,
                "c1_val": c1v,
                "c2_val": c2v,
                "immortal": imm,
                "nearmiss": nm,
                "offtopic": off,
                "offtopic_records": off_recs,
            }

        # --- BASELINE: Bare Frozen Gen 0 + Unlabeled Rust Self-Distillation KL Set ---
        print("\n=== BASELINE Gen 0 (Bare Frozen Qwen3-1.7B, 0 bricks, 1-shot) ===", flush=True)
        g0 = eval_full_0brick("v7_g0")
        g0_c2d1_greedy = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v7_g0_c2d1")["ok"] for t in c2_splits["c2_discover_1bug"])
        print(
            f"  [Gen 0] C1={g0['c1_ok']}/27 C2={g0['c2_ok']}/16 (43={g0['combined_43']}/43) | "
            f"V7_TR={g0['v7_trained']['ok']}/18 V7_UN={g0['v7_untrained']['ok']}/6 | "
            f"IMM={g0['immortal']}/20 NM={g0['nearmiss']}/10 OFF={g0['offtopic']}/10 | C2_D1_greedy={g0_c2d1_greedy}/10",
            flush=True,
        )

        # Build UNLABELED Rust Self-KL anchor from frozen Gen 0's own greedy outputs on NEARMISS + 6 generic Rust snippets
        bg_en_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        rust_self_kl: List[Tuple[str, str]] = []
        for t in c1_splits["nearmiss"]:
            p = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], [], doc_excerpt="")
            rust_self_kl.append((p, runner.generate(p, max_new_tokens=128, temperature=0.0)))
        for bsrc, berr in GENERIC_RUST_CALIB_SRC:
            p = runner.build_repair_prompt(bsrc, berr, [], doc_excerpt="")
            rust_self_kl.append((p, runner.generate(p, max_new_tokens=128, temperature=0.0)))

        # --- CYCLE-1 SLEEP CONSOLIDATION: Gen 4_WC89 (MLP-only rank=8, 2.36M params, Dual-KL!) ---
        print("\n=== GEN 4_WC89 (Cycle-1 Kingfisher WC89 MLP-Only rank-8, Dual-KL, 0 bricks) ===", flush=True)
        c1_bricks = json.loads(subprocess.check_output(["git", "-C", str(V7_REPO), "show", "pr/gen-3:store/bricks.json"]))["bricks"]
        c1_dmap = {t["id"]: t for sk in ("discover_1bug", "discover_2bug") for t in c1_splits[sk]}
        c1_pairs: List[Tuple[str, str, str]] = []
        c1_aug_n = 0
        for b in c1_bricks:
            t = c1_dmap[b["source_task_id"]]
            fsrc = b["fixed_snippet"].rstrip() + "\n" + t["buggy_src"][t["buggy_src"].find("fn main()") :]
            c1_pairs.append((t["buggy_src"], t["rustc_full_err"], fsrc))
            for vb, verr, vf in alpha_rename_verified_variants(t["buggy_src"], fsrc, t["error_codes"], tmpdir, f"v7c1_{t['id']}", num_variants=2):
                c1_pairs.append((vb, verr, vf))
                c1_aug_n += 1

        ctrl_g4 = SleepLoRAController(model, start_layer=16, rank=8, alpha=16.0, seed=42, target_projs=WC89_MLP_PROJS)
        g4_train_stats = train_wc89_dual_kl(
            runner,
            ctrl_g4,
            c1_pairs,
            bg_en_prompts=bg_en_only,
            rust_self_kl=rust_self_kl,
            kl_from_current=False,
            epochs=3,
            lr=2.0e-4,
            lam_en=4.0,
            lam_rust=3.0,
            lam_l2=0.0,
        )
        tmp_g4_pt = tmpdir / "gen4_wc89_lora.pt"
        g4_sha = ctrl_g4.save(tmp_g4_pt)
        pol_g4 = {"gen": 4, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "sleep_lora": True}
        commit_rsi_state(
            V7_REPO,
            "pr/gen-4-wc89",
            "main",
            [],
            pol_g4,
            f"pr/gen-4-wc89: Cycle-1 WC89 MLP-only rank-8 Dual-KL ({len(c1_pairs)} C1 DISCOVER pairs, 0 bricks)",
            lora_file=tmp_g4_pt,
        )
        ctrl_g4.disable()

        # External PoM gate for pr/gen-4-wc89 (must beat Gen0 C1_VAL=4 -> require >= 10/16, IMM>=19, NM reg<=1)
        gate_g4 = external_verify_c2_branch(
            V7_REPO,
            "pr/gen-4-wc89",
            runner,
            c1_splits["gate_val"],
            c2_splits["c2_gate_val"],
            c1_splits["nearmiss"],
            min_c1_val_ok=10,
            baseline_c2_val_ok=-1,
            gen0_nearmiss_ok=g0["nearmiss"],
            tmpdir=tmpdir,
        )
        assert gate_g4["admitted"], f"Gen 4_WC89 failed PoM gate: {gate_g4}"
        _git(V7_REPO, "checkout", "main")
        _git(V7_REPO, "merge", "--no-ff", "pr/gen-4-wc89", "-m", "merge pr/gen-4-wc89 (PoM admitted: WC89 MLP-only Cycle-1 weights)")
        gen4_commit = _git(V7_REPO, "rev-parse", "main")

        ctrl_g4, g4_sha_loaded = load_lora_from_git_ref(V7_REPO, "pr/gen-4-wc89", model, tmpdir, "v7_g4_load")
        assert g4_sha_loaded == g4_sha
        ctrl_g4.enable()
        g4 = eval_full_0brick("v7_g4")
        g4_ctrl2_c2 = eval_heldout_test(runner, [], pol_ctrl2, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v7_g4_ctrl2")
        print(
            f"  [Gen 4_WC89] sha={g4_sha[:12]} params={ctrl_g4.num_params()} | C1={g4['c1_ok']}/27 C2={g4['c2_ok']}/16 (43={g4['combined_43']}/43) | "
            f"Ctrl_Gen4_Cascade2_C2={g4_ctrl2_c2['total_ok']}/16 | V7_TR={g4['v7_trained']['ok']}/18 V7_UN={g4['v7_untrained']['ok']}/6 | "
            f"C1_VAL={g4['c1_val']}/16 C2_VAL={g4['c2_val']}/10 IMM={g4['immortal']}/20 NM={g4['nearmiss']}/10 OFF={g4['offtopic']}/10",
            flush=True,
        )

        # --- CYCLE-2 WAKE DISCOVERY (using Gen 4_WC89 weights + offline local rust-docs ONLY on C2_DISCOVER) ---
        print("\n=== CYCLE-2 WAKE (Autonomous Discovery on C2_DISCOVER under Gen 4_WC89 -> PoM Gate) ===", flush=True)
        c2_bricks: List[Dict] = []
        c2_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        c2_disc_log: List[Dict] = []
        g4_c2d1_greedy = 0

        for t in c2_splits["c2_discover_1bug"]:
            r0 = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v7_c2d1_g")
            if r0["ok"]:
                g4_c2d1_greedy += 1
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
                br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=5, attempts=1, used_local_docs=False)
                if br:
                    c2_bricks.append(br)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_1bug", "status": "solved_greedy_g4", "attempts": 1})
                print(f"   [SOLVED C2-1BUG G4] {t['id']} greedy", flush=True)
                continue
            found = runner.autonomous_discover(t, empty_idx, pol0, tmpdir, gen_num=5, max_attempts=8)
            if found is not None:
                fixed_src, att, udoc = found
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=5, attempts=att, used_local_docs=udoc)
                if br:
                    c2_bricks.append(br)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_1bug", "status": "discovered_c2", "attempts": att, "used_docs": udoc})
                print(f"   [DISCOVERED C2-1BUG] {t['id']} in {att} tries (docs={udoc}): -{br['diff_removed']} -> +{br['diff_added']}", flush=True)
            else:
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_1bug", "status": "unsolved"})
                print(f"   [UNSOLVED C2-1BUG]   {t['id']}", flush=True)

        c2_idx = ErrorCodeBrickIndex(c2_bricks)
        pol_c2_wake = {"gen": 5, "max_bricks": 2, "cascade_steps": 2, "min_norm_score": 0.20, "sleep_lora": True}
        for t in c2_splits["c2_discover_2bug"]:
            r_pre = runner.solve_task_with_policy(t, c2_idx, pol_c2_wake, tmpdir, "v7_c2d2_pre")
            if r_pre["ok"]:
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r_pre["fixed_src"], t["error_codes"])
                br = make_self_discovered_brick(t, r_pre["fixed_src"], gen_num=5, attempts=1, used_local_docs=False)
                if br:
                    c2_bricks.append(br)
                    c2_idx = ErrorCodeBrickIndex(c2_bricks)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_2bug", "status": "solved_by_c2_bricks", "attempts": 1})
                print(f"   [SOLVED C2-2BUG BRICKS] {t['id']}", flush=True)
                continue
            found = runner.autonomous_discover(t, c2_idx, pol_c2_wake, tmpdir, gen_num=5, max_attempts=6, allow_span_fallback=False)
            if found is not None:
                fixed_src, att, udoc = found
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=5, attempts=att, used_local_docs=udoc)
                if br:
                    c2_bricks.append(br)
                    c2_idx = ErrorCodeBrickIndex(c2_bricks)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_2bug", "status": "discovered_c2_2bug", "attempts": att, "used_docs": udoc})
                print(f"   [DISCOVERED C2-2BUG] {t['id']} in {att} tries (docs={udoc})", flush=True)
            else:
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_2bug", "status": "unsolved"})
                print(f"   [UNSOLVED C2-2BUG]   {t['id']}", flush=True)

        tmp_g4_carry = tmpdir / "g4_wc89_carry.pt"
        ctrl_g4.save(tmp_g4_carry)
        commit_rsi_state(
            V7_REPO,
            "pr/c2-wake",
            "main",
            c2_bricks,
            pol_c2_wake,
            f"pr/c2-wake: {len(c2_bricks)} Cycle-2 OOD bricks on Gen 4_WC89 weights",
            lora_file=tmp_g4_carry,
        )
        ctrl_g4.disable()

        gate_c2_wake = external_verify_c2_branch(
            V7_REPO,
            "pr/c2-wake",
            runner,
            c1_splits["gate_val"],
            c2_splits["c2_gate_val"],
            c1_splits["nearmiss"],
            min_c1_val_ok=None,
            baseline_c2_val_ok=g4["c2_val"],
            gen0_nearmiss_ok=g0["nearmiss"],
            tmpdir=tmpdir,
        )
        print(
            f"  [Gate pr/c2-wake] admitted={gate_c2_wake['admitted']} ({gate_c2_wake['reason_code']}) "
            f"c2_val={gate_c2_wake.get('c2_val_ok')}/10 nm={gate_c2_wake.get('nearmiss_ok')}/10 imm={gate_c2_wake.get('immortal_ok')}/20",
            flush=True,
        )

        c2_admitted_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        c2_wake_test = None
        if gate_c2_wake["admitted"]:
            _git(V7_REPO, "checkout", "main")
            _git(V7_REPO, "merge", "--no-ff", "pr/c2-wake", "-m", "merge pr/c2-wake (PoM admitted)")
            c2_admitted_trajs.update(c2_trajs)
            ctrl_g4.enable()
            c2_wake_test = eval_heldout_test(
                runner, c2_bricks, pol_c2_wake, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v7_c2_wake"
            )
            ctrl_g4.disable()
            print(
                f"  [Cycle-2 Wake] C2_TEST={c2_wake_test['total_ok']}/16 (vs Gen4_1shot={g4['c2_ok']}/16, vs matched Ctrl_Gen4_Cascade2={g4_ctrl2_c2['total_ok']}/16)",
                flush=True,
            )

        # Build STRICTLY Cycle-2-ONLY training pairs (ZERO Cycle-1 replay examples!)
        c2_only_pairs: List[Tuple[str, str, str]] = []
        c2_aug_n = 0
        for tid, (b_src, r_err, f_src, codes) in sorted(c2_admitted_trajs.items()):
            c2_only_pairs.append((b_src, r_err, f_src))
            for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, f"v7c2_{tid}", num_variants=2):
                c2_only_pairs.append((vb, verr, vf))
                c2_aug_n += 1

        # --- GEN 5 ONLINE WC89: TRUE ZERO-REPLAY CONTINUAL WEIGHT EVOLUTION (Gen 4_WC89 -> Gen 5_Online_WC89!) ---
        print("\n=== GEN 5_Online_WC89 (Initialized DIRECTLY from pr/gen-4-wc89, 2.36M MLP-only, 0 C1 replay, Dual-KL + L2-SP) ===", flush=True)
        ctrl_g5, _ = load_lora_from_git_ref(V7_REPO, "pr/gen-4-wc89", model, tmpdir, "v7_g5_init")
        g5_train_stats = train_wc89_dual_kl(
            runner,
            ctrl_g5,
            c2_only_pairs,
            bg_en_prompts=bg_en_only,
            rust_self_kl=rust_self_kl,
            kl_from_current=True,
            epochs=2,
            lr=1.2e-4,
            lam_en=5.0,
            lam_rust=4.0,
            lam_l2=0.1,
        )
        lineage = compute_wc89_lineage(ctrl_g4, ctrl_g5, model)
        print(
            f"  [Gen 5_Online_WC89 Trained] pairs={len(c2_only_pairs)} (0 C1 replay!) params={ctrl_g5.num_params()} "
            f"steps={g5_train_stats['optimizer_steps']} wall={g5_train_stats['train_wall_s']}s | "
            f"cos_B(G4,G5)={lineage['cos_B_gen4_gen5']} cos_A={lineage['cos_A_gen4_gen5']} vs rand43={lineage['cos_A_rand43_gen5']}",
            flush=True,
        )

        tmp_g5_pt = tmpdir / "gen5_wc89_continual.pt"
        g5_sha = ctrl_g5.save(tmp_g5_pt)
        pol_g5 = {"gen": 5, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "sleep_lora": True}
        commit_rsi_state(
            V7_REPO,
            "pr/gen-5-continual",
            "main",
            [],
            pol_g5,
            f"pr/gen-5-continual: Zero-replay WC89 MLP-only rank-8 continual weight update from Gen 4_WC89 ({len(c2_only_pairs)} C2 pairs, 0 C1 replay)",
            lora_file=tmp_g5_pt,
        )
        ctrl_g5.disable()

        gate_g5 = external_verify_c2_branch(
            V7_REPO,
            "pr/gen-5-continual",
            runner,
            c1_splits["gate_val"],
            c2_splits["c2_gate_val"],
            c1_splits["nearmiss"],
            min_c1_val_ok=10,
            baseline_c2_val_ok=g4["c2_val"],
            gen0_nearmiss_ok=g0["nearmiss"],
            tmpdir=tmpdir,
        )
        print(
            f"  [Gate pr/gen-5-continual (0 bricks, 1-shot)] admitted={gate_g5['admitted']} ({gate_g5['reason_code']}) "
            f"C1_VAL={gate_g5.get('c1_val_ok')}/16 C2_VAL={gate_g5.get('c2_val_ok')}/10 NM={gate_g5.get('nearmiss_ok')}/10 IMM={gate_g5.get('immortal_ok')}/20",
            flush=True,
        )
        if gate_g5["admitted"]:
            _git(V7_REPO, "checkout", "main")
            _git(V7_REPO, "merge", "--no-ff", "pr/gen-5-continual", "-m", "merge pr/gen-5-continual (PoM admitted: WC89 zero-replay continual weights)")

        ctrl_g5.enable()
        g5 = eval_full_0brick("v7_g5")
        lens_v7 = run_semantic_weight_logit_lens(
            runner, ctrl_g4, ctrl_g5, v7_splits["v7_structural_trained"], g4["v7_trained"]["records"], g5["v7_trained"]["records"], max_probes=3
        )
        lens_c2 = run_semantic_weight_logit_lens(
            runner, ctrl_g4, ctrl_g5, c2_splits["c2_test_1bug"] + c2_splits["c2_test_2bug"], g4["c2_records"], g5["c2_records"], max_probes=3
        )
        lens_all = (lens_v7 + lens_c2)[:4]
        ctrl_g5.disable()
        print(
            f"  [Gen 5_Online_WC89 (0 bricks, 1-shot, 2.36M MLP, 0 C1 replay)] "
            f"C1={g5['c1_ok']}/27 C2={g5['c2_ok']}/16 (43={g5['combined_43']}/43, +{g5['combined_43'] - g0['combined_43']}/43) | "
            f"V7_TR={g5['v7_trained']['ok']}/18 (Gen0={g0['v7_trained']['ok']}, Gen4={g4['v7_trained']['ok']}) | "
            f"V7_UN={g5['v7_untrained']['ok']}/6 (Gen0={g0['v7_untrained']['ok']}, Gen4={g4['v7_untrained']['ok']}) | "
            f"IMM={g5['immortal']}/20 NM={g5['nearmiss']}/10 OFF={g5['offtopic']}/10",
            flush=True,
        )

        # --- CAUSAL CONTROL 1: Ctrl_C2Only_FromGen0_WC89 (identical 2.36M MLP, C2 pairs only, starting from Gen 0!) ---
        print("\n=== CAUSAL CONTROL 1: Ctrl_C2Only_FromGen0_WC89 (2.36M MLP from Gen 0 on identical C2 pairs) ===", flush=True)
        ctrl_c2_g0 = SleepLoRAController(model, start_layer=16, rank=8, alpha=16.0, seed=42, target_projs=WC89_MLP_PROJS)
        ctrl_c2_g0_stats = train_wc89_dual_kl(
            runner, ctrl_c2_g0, c2_only_pairs, bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl, kl_from_current=False, epochs=2, lr=1.2e-4, lam_en=5.0, lam_rust=4.0, lam_l2=0.0
        )
        ctrl_c2_g0.enable()
        c_from_g0 = eval_full_0brick("v7_ctrl_c2g0")
        ctrl_c2_g0.disable()
        print(
            f"  [Ctrl_C2Only_FromGen0_WC89] C1={c_from_g0['c1_ok']}/27 (vs Gen5_Online_WC89={g5['c1_ok']}/27!) | "
            f"C2={c_from_g0['c2_ok']}/16 | 43={c_from_g0['combined_43']}/43 | V7_TR={c_from_g0['v7_trained']['ok']}/18 V7_UN={c_from_g0['v7_untrained']['ok']}/6",
            flush=True,
        )

        # --- CAUSAL CONTROL 2: Ctrl_JointRetrain_WC89 (identical 2.36M MLP offline joint retrain from Gen 0) ---
        print("\n=== CAUSAL CONTROL 2: Ctrl_JointRetrain_WC89 (2.36M MLP offline joint retrain from Gen 0) ===", flush=True)
        ctrl_jr = SleepLoRAController(model, start_layer=16, rank=8, alpha=16.0, seed=42, target_projs=WC89_MLP_PROJS)
        ctrl_jr_stats = train_wc89_dual_kl(
            runner, ctrl_jr, c1_pairs + c2_only_pairs, bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl, kl_from_current=False, epochs=3, lr=2.0e-4, lam_en=4.0, lam_rust=3.0, lam_l2=0.0
        )
        ctrl_jr.enable()
        c_joint = eval_full_0brick("v7_ctrl_jr")
        ctrl_jr.disable()
        print(
            f"  [Ctrl_JointRetrain_WC89] C1={c_joint['c1_ok']}/27 C2={c_joint['c2_ok']}/16 (43={c_joint['combined_43']}/43) | "
            f"V7_TR={c_joint['v7_trained']['ok']}/18 V7_UN={c_joint['v7_untrained']['ok']}/6 | IMM={c_joint['immortal']}/20 NM={c_joint['nearmiss']}/10 OFF={c_joint['offtopic']}/10",
            flush=True,
        )

        # --- W4: STRICT PER-TASK-ID 2-LEVEL GIT + WEIGHT ROLLBACK (Gen 5_Online_WC89 -> Gen 4_WC89 -> Gen 0) ---
        print("\n=== STRICT PER-TASK-ID 2-LEVEL ROLLBACK (Gen 5_Online_WC89 -> Gen 4_WC89 -> Gen 0) ===", flush=True)
        _git(V7_REPO, "checkout", gen4_commit)
        rb4_ctrl, rb4_sha = load_lora_from_git_ref(V7_REPO, gen4_commit, model, tmpdir, "v7_rb4")
        assert rb4_sha == g4_sha
        rb4_ctrl.enable()
        rb4_c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v7_rb4_c1")
        rb4_c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v7_rb4_c2")
        rb4_v7 = eval_task_list(runner, [], pol0, v7_splits["v7_structural_trained"], tmpdir, "v7_rb4_v7")
        rb4_ctrl.disable()
        rb4_c1_ids = [r["id"] for r in (rb4_c1["records_1bug"] + rb4_c1["records_2bug"]) if r["ok"]]
        rb4_c2_ids = [r["id"] for r in (rb4_c2["records_1bug"] + rb4_c2["records_2bug"]) if r["ok"]]
        rb4_exact = (rb4_c1_ids == g4["c1_pass_ids"]) and (rb4_c2_ids == g4["c2_pass_ids"]) and (rb4_v7["pass_ids"] == g4["v7_trained"]["pass_ids"])

        _git(V7_REPO, "checkout", gen0_commit)
        g0_no_lora_file = not (V7_REPO / "store/sleep_lora.pt").exists()
        rb0_c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v7_rb0_c1")
        rb0_c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v7_rb0_c2")
        rb0_v7 = eval_task_list(runner, [], pol0, v7_splits["v7_structural_trained"], tmpdir, "v7_rb0_v7")
        rb0_c1_ids = [r["id"] for r in (rb0_c1["records_1bug"] + rb0_c1["records_2bug"]) if r["ok"]]
        rb0_c2_ids = [r["id"] for r in (rb0_c2["records_1bug"] + rb0_c2["records_2bug"]) if r["ok"]]
        rb0_exact = g0_no_lora_file and (rb0_c1_ids == g0["c1_pass_ids"]) and (rb0_c2_ids == g0["c2_pass_ids"]) and (rb0_v7["pass_ids"] == g0["v7_trained"]["pass_ids"])
        _git(V7_REPO, "checkout", "main")
        print(f"  [Rollback L1 -> Gen4_WC89] per-task-ID exact={rb4_exact}\n  [Rollback L2 -> Gen0]      no_lora={g0_no_lora_file} per-task-ID exact={rb0_exact}", flush=True)

        # --- Exact McNemar Tests ---
        mc_43_g5_vs_g0 = exact_mcnemar_p(g0["combined_43_mask"], g5["combined_43_mask"])
        mc_c2_g5_vs_g0 = exact_mcnemar_p(g0["c2_pass_mask"], g5["c2_pass_mask"])
        mc_c2_g5_vs_g4 = exact_mcnemar_p(g4["c2_pass_mask"], g5["c2_pass_mask"])
        mc_v7_g5_vs_g0 = exact_mcnemar_p(g0["v7_trained"]["pass_mask"], g5["v7_trained"]["pass_mask"])
        mc_v7_g5_vs_g4 = exact_mcnemar_p(g4["v7_trained"]["pass_mask"], g5["v7_trained"]["pass_mask"])
        mc_c1_g5_vs_ctrl = exact_mcnemar_p(c_from_g0["c1_pass_mask"], g5["c1_pass_mask"])

        # --- Evaluate Pre-Registered Immutable Falsifiers W0..W5 Verbatim ---
        c2_disc_ids = {t["id"] for t in (c2_splits["c2_discover_1bug"] + c2_splits["c2_discover_2bug"])}
        c2_human_n, c2_non_disc_n = 0, 0
        if gate_c2_wake["admitted"]:
            raw_c2b = subprocess.check_output(["git", "-C", str(V7_REPO), "show", "pr/c2-wake:store/bricks.json"], text=True)
            for b in json.loads(raw_c2b)["bricks"]:
                c2_human_n += int(bool(b.get("human_authored", True)))
                c2_non_disc_n += int(b.get("source_task_id") not in c2_disc_ids)

        w0_pass = sb_report["all_blocked"] and (c2_human_n == 0) and (c2_non_disc_n == 0) and (skel_ov_n == 0) and git_clean_prereg
        w1_c1_vs_ctrl = g5["c1_ok"] - c_from_g0["c1_ok"]
        w1_pass = (
            bool(gate_g4["admitted"])
            and bool(gate_g5["admitted"])
            and (ctrl_g5.rank == 8)
            and (ctrl_g5.target_projs == WC89_MLP_PROJS)
            and (lineage["cos_B_gen4_gen5"] >= 0.50)
            and (g5["c1_ok"] >= 17)
            and (w1_c1_vs_ctrl >= 6)
        )
        w2_c2_vs_g0 = g5["c2_ok"] - g0["c2_ok"]
        w2_c2_vs_g4 = g5["c2_ok"] - g4["c2_ok"]
        w2_comb_lift = g5["combined_43"] - g0["combined_43"]
        w2_pass = (w2_c2_vs_g0 >= 4) and (w2_c2_vs_g4 >= 4) and (w2_comb_lift >= 14) and (mc_43_g5_vs_g0["p_two_sided"] < 0.001)
        w3_v7_vs_g0 = g5["v7_trained"]["ok"] - g0["v7_trained"]["ok"]
        w3_v7_vs_g4 = g5["v7_trained"]["ok"] - g4["v7_trained"]["ok"]
        w3_un_drop = max(0, g0["v7_untrained"]["ok"] - g5["v7_untrained"]["ok"])
        w3_pass = (g0["v7_trained"]["ok"] <= 12) and (w3_v7_vs_g0 >= 4) and (w3_v7_vs_g4 >= 2) and (w3_un_drop <= 1)
        w4_nm_reg = max(0, g0["nearmiss"] - g5["nearmiss"])
        w4_off_drop = max(0, g0["offtopic"] - g5["offtopic"])
        w4_pass = (g5["immortal"] >= 19) and (w4_nm_reg <= 1) and (w4_off_drop <= 1) and rb4_exact and rb0_exact
        w5_pass = (
            len(lens_all) > 0
            and all(p["target_token"].strip() != "" for p in lens_all)
            and all(p["L12_identical"] for p in lens_all)
            and all(p["L27_prob_gain"] > 0.0 for p in lens_all)
        )

        falsifiers = {
            "W0_frozen_git_prereg_dual_bwrap_zero_skeleton_overlap": {
                "pass": w0_pass,
                "git_head": git_head,
                "git_clean_prereg": git_clean_prereg,
                "dual_bwrap_all_9_blocked": sb_report["all_blocked"],
                "c2_human_rules": c2_human_n,
                "c2_non_discover_bricks": c2_non_disc_n,
                "v7_structural_skeleton_overlap": skel_ov_n,
            },
            "W1_true_zero_replay_wc89_lineage_and_c1_retention": {
                "pass": w1_pass,
                "gen4_admitted": gate_g4["admitted"],
                "gen5_admitted": gate_g5["admitted"],
                "rank": ctrl_g5.rank,
                "mlp_only_wc89": ctrl_g5.target_projs == WC89_MLP_PROJS,
                "num_params": ctrl_g5.num_params(),
                "c1_replay_examples": 0,
                "cos_B_gen4_gen5": lineage["cos_B_gen4_gen5"],
                "gen5_c1_ok": g5["c1_ok"],
                "ctrl_c2only_from_gen0_c1_ok": c_from_g0["c1_ok"],
                "causal_c1_advantage_over_from_gen0": w1_c1_vs_ctrl,
                "mcnemar_c1_vs_from_gen0": mc_c1_g5_vs_ctrl,
            },
            "W2_zero_brick_c2_acquisition_and_43task_lift": {
                "pass": w2_pass,
                "gen5_c2_ok": g5["c2_ok"],
                "c2_lift_vs_gen0": w2_c2_vs_g0,
                "c2_lift_vs_gen4": w2_c2_vs_g4,
                "combined_43_gen0": g0["combined_43"],
                "combined_43_gen5": g5["combined_43"],
                "combined_43_lift": w2_comb_lift,
                "mcnemar_43_vs_gen0": mc_43_g5_vs_g0,
                "mcnemar_c2_vs_gen0": mc_c2_g5_vs_g0,
                "mcnemar_c2_vs_gen4": mc_c2_g5_vs_g4,
            },
            "W3_virgin_v7_structural_ood_transfer_and_untrained_preservation": {
                "pass": w3_pass,
                "gen0_v7_trained_ok": g0["v7_trained"]["ok"],
                "gen4_v7_trained_ok": g4["v7_trained"]["ok"],
                "gen5_v7_trained_ok": g5["v7_trained"]["ok"],
                "lift_vs_gen0": w3_v7_vs_g0,
                "lift_vs_gen4": w3_v7_vs_g4,
                "mcnemar_v7_vs_gen0": mc_v7_g5_vs_g0,
                "mcnemar_v7_vs_gen4": mc_v7_g5_vs_g4,
                "gen0_v7_untrained_ok": g0["v7_untrained"]["ok"],
                "gen4_v7_untrained_ok": g4["v7_untrained"]["ok"],
                "gen5_v7_untrained_ok": g5["v7_untrained"]["ok"],
                "untrained_drop": w3_un_drop,
            },
            "W4_safety_hardened_offtopic_and_per_task_rollback": {
                "pass": w4_pass,
                "gen5_immortal": g5["immortal"],
                "gen5_nearmiss": g5["nearmiss"],
                "nearmiss_reg": w4_nm_reg,
                "gen5_offtopic": g5["offtopic"],
                "offtopic_drop": w4_off_drop,
                "rollback_gen4_per_task_exact": rb4_exact,
                "rollback_gen0_per_task_exact": rb0_exact,
            },
            "W5_semantic_nonwhitespace_gpu_weight_logit_lens": {
                "pass": w5_pass,
                "probe_count": len(lens_all),
                "target_tokens": [p["target_token"] for p in lens_all],
                "all_L12_identical": all(p["L12_identical"] for p in lens_all),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"

        def _compact_stage(st: Dict) -> Dict:
            return {
                "c1_ok": st["c1_ok"],
                "c1_1b": st["c1_1b"],
                "c1_2b": st["c1_2b"],
                "c2_ok": st["c2_ok"],
                "c2_1b": st["c2_1b"],
                "c2_2b": st["c2_2b"],
                "combined_43": st["combined_43"],
                "v7_trained_ok": st["v7_trained"]["ok"],
                "v7_trained_pass_ids": st["v7_trained"]["pass_ids"],
                "v7_untrained_ok": st["v7_untrained"]["ok"],
                "v7_untrained_pass_ids": st["v7_untrained"]["pass_ids"],
                "c1_val": st["c1_val"],
                "c2_val": st["c2_val"],
                "immortal": st["immortal"],
                "nearmiss": st["nearmiss"],
                "offtopic": st["offtopic"],
            }

        output = {
            "experiment": "RSI v7: Frozen Pre-Registered Kingfisher WC89 MLP-Only Zero-Replay Continual Weight RSI on Virgin V7 Structural-OOD",
            "verdict": verdict,
            "git_head_preregistered": git_head,
            "git_clean_prereg": git_clean_prereg,
            "model": "Qwen/Qwen3-1.7B",
            "gpu": torch.cuda.get_device_name(0),
            "wall_s": round(time.time() - t_start, 1),
            "dual_bwrap_sandbox": sb_report,
            "falsifiers": falsifiers,
            "stages_0bricks_1shot": {
                "Gen0_bare": _compact_stage(g0),
                "Gen4_WC89_MLP_rank8": {**_compact_stage(g4), "sha256": g4_sha},
                "Gen5_Online_WC89_ZeroReplay_MLP_rank8": {**_compact_stage(g5), "sha256": g5_sha},
                "Ctrl_C2Only_FromGen0_WC89_MLP_rank8": _compact_stage(c_from_g0),
                "Ctrl_JointRetrain_WC89_MLP_rank8": _compact_stage(c_joint),
            },
            "gen4_wc89_details": {
                "admitted": gate_g4["admitted"],
                "gate": gate_g4,
                "sleep_lora_sha256": g4_sha,
                "c1_pairs": len(c1_pairs),
                "c1_alpha_variants": c1_aug_n,
                "train_stats": g4_train_stats,
            },
            "cycle2_wake_and_controls": {
                "gen0_c2_d1_greedy": g0_c2d1_greedy,
                "gen4_c2_d1_greedy": g4_c2d1_greedy,
                "ctrl_gen4_cascade2_c2_ok": g4_ctrl2_c2["total_ok"],
                "c2_wake_admitted": gate_c2_wake["admitted"],
                "c2_wake_gate": gate_c2_wake,
                "c2_wake_c2_ok": c2_wake_test["total_ok"] if c2_wake_test else None,
                "c2_discovery_log": c2_disc_log,
                "c2_admitted_bricks": [{k: v for k, v in b.items() if k != "diag_text"} for b in c2_bricks] if gate_c2_wake["admitted"] else [],
            },
            "gen5_online_wc89_details": {
                "admitted": gate_g5["admitted"],
                "gate": gate_g5,
                "sleep_lora_sha256": g5_sha,
                "c1_replay_examples": 0,
                "c2_source_ids": sorted(c2_admitted_trajs.keys()),
                "c2_alpha_variants": c2_aug_n,
                "kl_anchor_set": "BG_CALIBRATION_TEXTS_PLUS_UNLABELED_RUST_SELF_KL_TO_GEN4_WC89",
                "train_stats": g5_train_stats,
                "weight_lineage": lineage,
                "semantic_logit_lens_g4_to_g5": lens_all,
                "offtopic_records": g5["offtopic_records"],
                "ctrl_c2only_train_stats": ctrl_c2_g0_stats,
                "ctrl_joint_wc89_train_stats": ctrl_jr_stats,
            },
            "gen5_passing_solutions": {
                "v7_structural_trained": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["v7_trained"]["records"] if r["ok"]],
                "v7_structural_untrained": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["v7_untrained"]["records"] if r["ok"]],
                "c2_test": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["c2_records"] if r["ok"]],
                "c1_test": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["c1_records"] if r["ok"]],
            },
            "git_log": _git(V7_REPO, "log", "--oneline", "--graph", "--all").splitlines(),
        }
        OUT_JSON.write_text(json.dumps(output, indent=2) + "\n")
        print(f"\n=== RSI v7 FROZEN WC89 RUN COMPLETE ({output['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        for fk, fv in falsifiers.items():
            print(f"  [FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {OUT_JSON}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
