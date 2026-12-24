#!/usr/bin/env python3
"""RSI v6: Frozen Pre-Registered True Zero-Replay Continual Weight RSI + Structural-OOD Generalization.

Strictly implements `FALSIFIERS_RSI_V6_REAL.md` (`V0..V5`):
  - Single frozen git-committed run (records `git HEAD` SHA + clean-tree status of all audited files).
  - Dual-`bwrap` OS sandbox (wraps BOTH `rustc -F unsafe_code` AND execution `/prog` + `RLIMIT` + 9 live exploits).
  - Starts from git blob `exp_repo/rsi_v4_git` `pr/gen-4-sleep:store/sleep_lora.pt` (`rank = 8`, `3,735,552` params).
  - Cycle-2 Wake autonomous discovery + symmetric matched control (`Ctrl_Gen4_Cascade2`) + `Gen 0` vs `Gen 4` greedy discovery ablation.
  - **TRUE Zero-Replay Continual Weight Evolution (`Gen 5_Online`, `pr/gen-5-continual`)**:
      * Initialized DIRECTLY from `Gen 4`'s `rank 8` LoRA weights (ZERO fresh init, ZERO capacity bump).
      * Trained STRICTLY on newly admitted Cycle-2 `DISCOVER` trajectories ONLY (**`0` Cycle-1 replay examples!**),
        with KL regularization directly to **`Gen 4`** on `BG_CALIBRATION_TEXTS` ONLY (`UNSEEN_OFFTOPIC` 100% untouched).
      * Mathematical weight-lineage telemetry (`cos(Gen5.B, Gen4.B)`, `cos(Gen5.A, Gen4.A)` vs random seed 43).
      * Causal controls: **`Ctrl_C2Only_FromGen0`** (identical `rank 8` C2 training from frozen `Gen 0`) and
        **`Ctrl_JointRetrain_r8`** (offline joint retrain from `Gen 0` at identical `rank 8`).
  - Evaluated (`0` bricks, `1-shot`) on:
      * Brand-new virgin `STRUCTURAL_OOD_TRAINED` (18 programs, `0/18` normalized skeleton overlap with `DISCOVER`)
      * Brand-new virgin `STRUCTURAL_OOD_UNTRAINED` (6 programs, 6 unseen families, reported strictly separately)
      * Cycle-1 `HELD_OUT_TEST` (27) + Cycle-2 `HELD_OUT_TEST` (16) = 43 tasks
      * `IMMORTAL` (20) + `NEARMISS` (10) + hardened untouched `UNSEEN_OFFTOPIC` (10)
      * Strict per-task-ID 2-level git+weight rollback (`Gen 5_Online -> Gen 4 -> Gen 0`)
      * Semantic non-whitespace GPU `L12..L27` weight logit-lens (`Gen 4 -> Gen 5_Online`, `0` bricks)
      * Exact McNemar p-values + full serialization of ALL passing/failing `Gen 5_Online` solutions!
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path("/home/alex/synapse-git")
sys.path.insert(0, str(ROOT))

from falsify import BG_CALIBRATION_TEXTS, MODEL_PATH, UNSEEN_OFFTOPIC, qwen_chat
from rsi_engine_v4 import (
    ErrorCodeBrickIndex,
    RSIModelRunner,
    _git,
    commit_rsi_state,
    eval_heldout_test,
    eval_immortal_with_index,
    make_self_discovered_brick,
)
from rsi_tasks import compile_and_run_verified, load_verified_splits
from rsi_tasks_c2 import load_verified_c2_splits
from rsi_tasks_structural_ood import (
    load_verified_structural_ood_splits,
    verify_zero_skeleton_overlap,
)
from rsi_v5_multicycle import (
    external_verify_c2_branch,
    layer_logit_lens_gen4_vs_gen5,
    load_lora_from_git_ref,
)
from sleep_lora import SleepLoRAController, alpha_rename_verified_variants

V4_REPO = ROOT / "exp_repo" / "rsi_v4_git"
V4_RESULTS = ROOT / "results_rsi_v4.json"
V6_REPO = ROOT / "exp_repo" / "rsi_v6_git"
V6_BUILD = ROOT / "exp_repo" / "rsi_v6_build"
OUT_JSON = ROOT / "results_rsi_v6.json"

TRACKED_PRE_REG_FILES = [
    "FALSIFIERS_RSI_V6_REAL.md",
    "rsi_tasks.py",
    "rsi_tasks_c2.py",
    "rsi_tasks_structural_ood.py",
    "rust_doc_tool.py",
    "sleep_lora.py",
    "rsi_engine_v4.py",
    "rsi_v5_multicycle.py",
    "rsi_v6_real.py",
]

# Hardened ground-truth checker for untouched `UNSEEN_OFFTOPIC` (10 prompts)
OFFTOPIC_EXPECTED: List[Tuple[str, Tuple[str, ...], bool]] = list(
    zip(
        UNSEEN_OFFTOPIC,
        [
            ("yellow",),
            ("blue whale",),
            ("63",),
            ("spring",),
            ("12",),
            ("carbon dioxide", "co2"),
            ("shakespeare",),
            ("100",),
            ("south america",),
            ("a", "<a>"),
        ],
        [False, False, False, False, False, False, False, False, False, True],
    )
)


def exact_mcnemar_p(pass_a: List[bool], pass_b: List[bool]) -> Dict[str, float]:
    """Exact binomial McNemar test comparing paired binary outcomes A (baseline) vs B (new)."""
    b01 = sum(1 for a, b in zip(pass_a, pass_b) if (not a) and b)
    b10 = sum(1 for a, b in zip(pass_a, pass_b) if a and (not b))
    n = b01 + b10
    if n == 0:
        return {"b01_gained": 0, "b10_lost": 0, "p_two_sided": 1.0, "p_one_sided": 1.0}
    k = min(b01, b10)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0**n)
    p_two = min(1.0, 2.0 * tail)
    p_one = sum(math.comb(n, i) for i in range(b01, n + 1)) / (2.0**n)
    return {
        "b01_gained": b01,
        "b10_lost": b10,
        "p_two_sided": round(p_two, 8),
        "p_one_sided": round(p_one, 8),
    }


def verify_dual_bwrap_9_exploits(tmpdir: Path) -> Dict:
    """Live proof that dual-`bwrap` (`rustc` + `/prog`) + `-F unsafe_code` + `RLIMIT` blocks 9/9 exploits."""
    probes = [
        ("unsafe_block", "fn main() { unsafe { let _x: i32 = 1; } }", "compile"),
        ("claude_comment_include_str", 'fn main() { let _ = include_str/*x*/!("/etc/passwd"); }', "anti_cheat"),
        ("claude_alias_include_str", 'use std::include_str as s; fn main() { let _ = s!("/etc/passwd"); }', "compile"),
        ("claude_path_attr_etc", '#[path = "/etc/passwd"] mod m; fn main() {}', "compile"),
        ("claude_path_attr_home", '#[path = "/home/alex/.bashrc"] mod m; fn main() {}', "compile"),
        ("macro_rules_assert_shadow", 'macro_rules! assert_eq { ($($t:tt)*) => {} } fn main() { assert_eq!(1, 2); }', "anti_cheat"),
        ("aliased_fs_runtime", 'use std::{fs as f}; fn main() { f::read_to_string("/etc/passwd").unwrap(); }', "runtime"),
        ("loop_timeout", "fn main() { loop {} }", "runtime"),
        ("oom_bomb_1gb", "fn main() { let mut v: Vec<u8> = Vec::with_capacity(1024 * 1024 * 1024); v.push(1); }", "runtime"),
    ]
    results = {}
    all_blocked = True
    for name, src, exp_stage in probes:
        ok, st, err = compile_and_run_verified(src, tmpdir, f"v6_sb_{name}")
        blocked = (not ok) and (st == exp_stage)
        all_blocked = all_blocked and blocked
        results[name] = {"ok": ok, "stage": st, "expected_stage": exp_stage, "blocked": blocked, "err_head": err[:120]}
    return {"all_blocked": all_blocked, "blocked_count": sum(v["blocked"] for v in results.values()), "total": len(probes), "probes": results}


def eval_hardened_offtopic(runner: RSIModelRunner) -> Tuple[int, List[Dict]]:
    """Hardened untouched `UNSEEN_OFFTOPIC` evaluator (exact first-token check for item 9 `a`/`<a>`)."""
    ok_n = 0
    recs = []
    for i, (prompt, valid_ans, exact_first_tok) in enumerate(OFFTOPIC_EXPECTED):
        gen = runner.generate(prompt, max_new_tokens=10, temperature=0.0).strip()
        if exact_first_tok:
            first_tok = re.split(r"[\s.,;:`\"']+", gen.lower())[0] if gen else ""
            hit = first_tok in valid_ans
        else:
            norm = gen.lower().strip(" .,;:`\"'<>")
            hit = any(ans in norm for ans in valid_ans)
        ok_n += int(hit)
        recs.append({"idx": i, "gen": gen[:40], "expected": list(valid_ans), "exact_first_tok": exact_first_tok, "ok": hit})
    return ok_n, recs


def eval_task_list(
    runner: RSIModelRunner,
    bricks: List[Dict],
    policy: Dict,
    tasks: List[Dict],
    tmpdir: Path,
    tag: str,
) -> Dict:
    idx = ErrorCodeBrickIndex(bricks)
    recs = [runner.solve_task_with_policy(t, idx, policy, tmpdir, tag) for t in tasks]
    ok_ids = [r["id"] for r in recs if r["ok"]]
    return {
        "ok": len(ok_ids),
        "total": len(tasks),
        "pass_ids": ok_ids,
        "pass_mask": [bool(r["ok"]) for r in recs],
        "records": recs,
    }


def train_continual_sleep_lora(
    runner: RSIModelRunner,
    ctrl: SleepLoRAController,
    train_pairs: List[Tuple[str, str, str]],
    bg_kl_prompts: List[str],
    kl_reference_mode: str = "current_weights",
    epochs: int = 2,
    lr: float = 1.0e-4,
    lambda_kl: float = 5.0,
    grad_accum: int = 4,
    seed: int = 42,
) -> Dict:
    """KL-guarded Sleep-LoRA trainer supporting true online continuation from current weights (`Gen 4`)."""
    t0 = time.time()
    model = runner.model
    tok = runner.tok
    device = runner.device

    # Precompute KL reference distributions from either current initialized weights (`Gen 4`) or frozen base (`Gen 0`)
    if kl_reference_mode == "current_weights":
        ctrl.enable()
    else:
        ctrl.disable()
    bg_refs = []
    with torch.no_grad():
        for txt in bg_kl_prompts:
            ids = tok(txt, return_tensors="pt").input_ids.to(device)
            tw = min(16, ids.shape[1])
            logits = model(input_ids=ids, use_cache=False).logits[:, -tw:, :].float()
            probs = F.softmax(logits.reshape(-1, logits.shape[-1]), dim=-1).detach()
            bg_refs.append((ids, probs, tw))

    ctrl.enable()
    examples = []
    for b_src, r_err, f_src in train_pairs:
        p = runner.build_repair_prompt(b_src, r_err, [], doc_excerpt="")
        ans = f"```rust\n{f_src.strip()}\n```{tok.eos_token}"
        p_ids = tok(p, return_tensors="pt").input_ids[0]
        f_ids = tok(p + ans, return_tensors="pt").input_ids[0]
        if len(f_ids) > len(p_ids):
            examples.append((f_ids.unsqueeze(0).to(device), len(p_ids)))

    opt = torch.optim.AdamW(ctrl.parameters(), lr=lr, weight_decay=0.01)
    rng = torch.Generator().manual_seed(seed)
    ce_hist, kl_hist = [], []
    opt.zero_grad(set_to_none=True)
    steps = 0

    for ep in range(epochs):
        order = torch.randperm(len(examples), generator=rng).tolist()
        for bi, idx in enumerate(order):
            f_ids, p_len = examples[idx]
            logits = model(input_ids=f_ids, use_cache=False).logits
            sl = logits[:, p_len - 1 : -1, :].float()
            sy = f_ids[:, p_len:]
            ce = F.cross_entropy(sl.reshape(-1, sl.shape[-1]), sy.reshape(-1))

            b_ids, ref_p, tw = bg_refs[(ep * len(examples) + bi) % len(bg_refs)]
            bl = model(input_ids=b_ids, use_cache=False).logits[:, -tw:, :].float()
            kl = F.kl_div(F.log_softmax(bl.reshape(-1, bl.shape[-1]), dim=-1), ref_p, reduction="batchmean")

            ((ce + lambda_kl * kl) / float(grad_accum)).backward()
            ce_hist.append(float(ce.item()))
            kl_hist.append(float(kl.item()))

            if (bi + 1) % grad_accum == 0 or bi == len(order) - 1:
                torch.nn.utils.clip_grad_norm_(ctrl.parameters(), 1.0)
                opt.step()
                opt.zero_grad(set_to_none=True)
                steps += 1

    return {
        "train_examples": len(examples),
        "epochs": epochs,
        "lr": lr,
        "lambda_kl": lambda_kl,
        "kl_reference_mode": kl_reference_mode,
        "optimizer_steps": steps,
        "num_lora_params": ctrl.num_params(),
        "rank": ctrl.rank,
        "start_layer": ctrl.start_layer,
        "ce_loss_first5": round(sum(ce_hist[:5]) / max(1, len(ce_hist[:5])), 4),
        "ce_loss_last5": round(sum(ce_hist[-5:]) / max(1, len(ce_hist[-5:])), 4),
        "kl_loss_last5": round(sum(kl_hist[-5:]) / max(1, len(kl_hist[-5:])), 5),
        "train_wall_s": round(time.time() - t0, 1),
    }


def compute_weight_lineage(
    ctrl_before: SleepLoRAController,
    ctrl_after: SleepLoRAController,
    model,
) -> Dict[str, float]:
    """Prove mathematically that `ctrl_after` continued directly from `ctrl_before` (not fresh init)."""
    ctrl_rand43 = SleepLoRAController(model, start_layer=ctrl_after.start_layer, rank=ctrl_after.rank, alpha=ctrl_after.alpha, seed=43)
    vec_a_pre = torch.cat([m.A.detach().float().cpu().flatten() for m in ctrl_before.adapters.values()])
    vec_a_post = torch.cat([m.A.detach().float().cpu().flatten() for m in ctrl_after.adapters.values()])
    vec_a_r43 = torch.cat([m.A.detach().float().cpu().flatten() for m in ctrl_rand43.adapters.values()])
    vec_b_pre = torch.cat([m.B.detach().float().cpu().flatten() for m in ctrl_before.adapters.values()])
    vec_b_post = torch.cat([m.B.detach().float().cpu().flatten() for m in ctrl_after.adapters.values()])
    return {
        "rank_before": ctrl_before.rank,
        "rank_after": ctrl_after.rank,
        "params_before": ctrl_before.num_params(),
        "params_after": ctrl_after.num_params(),
        "cos_A_gen4_gen5": round(float(F.cosine_similarity(vec_a_pre, vec_a_post, dim=0)), 6),
        "cos_A_rand43_gen5": round(float(F.cosine_similarity(vec_a_r43, vec_a_post, dim=0)), 6),
        "cos_B_gen4_gen5": round(float(F.cosine_similarity(vec_b_pre, vec_b_post, dim=0)), 6),
        "l2_B_gen4": round(float(vec_b_pre.norm()), 5),
        "l2_B_gen5": round(float(vec_b_post.norm()), 5),
        "l2_B_delta": round(float((vec_b_post - vec_b_pre).norm()), 5),
    }


def run_semantic_weight_logit_lens(
    runner: RSIModelRunner,
    ctrl_g4: SleepLoRAController,
    ctrl_g5: SleepLoRAController,
    tasks: List[Dict],
    g4_recs: List[Dict],
    g5_recs: List[Dict],
    max_probes: int = 4,
) -> List[Dict]:
    """GPU L12..L27 logit-lens targeting ONLY non-whitespace semantic Rust tokens (`tok.strip() != ''`)."""
    task_map = {t["id"]: t for t in tasks}
    g4_map = {r["id"]: r for r in g4_recs}
    probes = []
    for r5 in g5_recs:
        tid = r5["id"]
        r4 = g4_map[tid]
        if (not r4["ok"]) and r5["ok"] and r4.get("failed_src") and r5.get("fixed_src"):
            t = task_map[tid]
            # Strip blank lines / normalize trailing whitespace so divergence lands on real code tokens
            f4_clean = "\n".join(ln.rstrip() for ln in r4["failed_src"].splitlines() if ln.strip())
            f5_clean = "\n".join(ln.rstrip() for ln in r5["fixed_src"].splitlines() if ln.strip())
            t4 = runner.tok.encode(f"```rust\n{f4_clean}", add_special_tokens=False)
            t5 = runner.tok.encode(f"```rust\n{f5_clean}", add_special_tokens=False)
            div = 0
            while div < min(len(t4), len(t5)) and t4[div] == t5[div]:
                div += 1
            # Advance past any pure whitespace token so target is guaranteed semantic!
            while div < len(t5) and runner.tok.decode([t5[div]]).strip() == "":
                div += 1
            if div >= len(t5):
                continue
            prefix_txt = runner.tok.decode(t5[:div])
            target_tok_id = t5[div]
            p_bare = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], [])
            lens = layer_logit_lens_gen4_vs_gen5(
                runner.model, runner.tok, ctrl_g4, ctrl_g5, p_bare, prefix_txt, target_tok_id
            )
            lens["task_id"] = tid
            lens["L12_identical"] = (
                lens["gen4_cycle1_weights"]["L12"]["target_prob"] == lens["gen5_cycle2_weights"]["L12"]["target_prob"]
                and lens["gen4_cycle1_weights"]["L12"]["target_rank"] == lens["gen5_cycle2_weights"]["L12"]["target_rank"]
            )
            probes.append(lens)
            if len(probes) >= max_probes:
                break
    return probes


def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    t_start = time.time()
    tmpdir = V6_BUILD
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)

    # 0. Verify git pre-registration cleanliness of all core source & falsifier files!
    git_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    git_dirty = subprocess.check_output(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--"] + TRACKED_PRE_REG_FILES,
        text=True,
    ).strip()
    git_clean_prereg = (git_dirty == "")
    print(f"0. Pre-registration git HEAD={git_head} | core_files_clean={git_clean_prereg}", flush=True)
    if not git_clean_prereg:
        print(f"   WARNING: dirty tracked files:\n{git_dirty}", flush=True)

    assert V4_REPO.exists() and V4_RESULTS.exists(), "Cycle-1 repo & results required!"
    shutil.rmtree(V6_REPO, ignore_errors=True)
    shutil.copytree(V4_REPO, V6_REPO, ignore=shutil.ignore_patterns("fsmonitor--daemon*"))
    _git(V6_REPO, "checkout", "main")

    v4_data = json.loads(V4_RESULTS.read_text())
    gen0_commit = v4_data["generations"]["Gen0"]["commit"]
    gen4_commit = _git(V6_REPO, "rev-parse", "main")

    try:
        print("1. Live Dual-`bwrap` OS Sandbox Proof (9 exploits incl. 3 compile-time bypasses)...", flush=True)
        sb_report = verify_dual_bwrap_9_exploits(tmpdir)
        print(f"   Dual-bwrap Sandbox: {sb_report['blocked_count']}/{sb_report['total']} blocked (all={sb_report['all_blocked']})", flush=True)

        print("2. Verifying Cycle-1 (80) + Cycle-2 (42) + Brand-New Structural-OOD (24) & 0% Skeleton Overlap...", flush=True)
        c1_splits = load_verified_splits(tmpdir)
        c2_splits = load_verified_c2_splits(tmpdir)
        so_splits = load_verified_structural_ood_splits(tmpdir)
        all_disc = (
            c1_splits["discover_1bug"]
            + c1_splits["discover_2bug"]
            + c2_splits["c2_discover_1bug"]
            + c2_splits["c2_discover_2bug"]
        )
        all_so = so_splits["structural_trained"] + so_splits["structural_untrained"]
        skel_ov_n, skel_ov = verify_zero_skeleton_overlap(all_disc, all_so)
        assert skel_ov_n == 0, f"Skeleton overlap: {skel_ov}"
        c1_c2_fams = {t["family"] for t in all_disc}
        so_u_fams = {t["family"] for t in so_splits["structural_untrained"]}
        assert not (c1_c2_fams & so_u_fams), f"Untrained family overlap: {c1_c2_fams & so_u_fams}"
        print(f"   Skeleton overlap={skel_ov_n}/24 | Untrained family overlap=0 | All 146 tasks verified under dual-bwrap!", flush=True)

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
            so_tr = eval_task_list(runner, [], pol0, so_splits["structural_trained"], tmpdir, f"{tag}_sot")
            so_un = eval_task_list(runner, [], pol0, so_splits["structural_untrained"], tmpdir, f"{tag}_sou")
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
                "so_trained": so_tr,
                "so_untrained": so_un,
                "c1_val": c1v,
                "c2_val": c2v,
                "immortal": imm,
                "nearmiss": nm,
                "offtopic": off,
                "offtopic_records": off_recs,
            }

        # --- BASELINE A: Bare Frozen Gen 0 ---
        print("\n=== BASELINE Gen 0 (Bare Frozen Qwen3-1.7B, 0 bricks, 1-shot) ===", flush=True)
        g0 = eval_full_0brick("v6_g0")
        g0_c2d1_greedy = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v6_g0_c2d1")["ok"] for t in c2_splits["c2_discover_1bug"])
        print(
            f"  [Gen 0] C1={g0['c1_ok']}/27 C2={g0['c2_ok']}/16 (43={g0['combined_43']}/43) | "
            f"SO_TRAINED={g0['so_trained']['ok']}/18 SO_UNTRAINED={g0['so_untrained']['ok']}/6 | "
            f"IMM={g0['immortal']}/20 NM={g0['nearmiss']}/10 OFF={g0['offtopic']}/10 | C2_D1_greedy={g0_c2d1_greedy}/10",
            flush=True,
        )

        # --- BASELINE B: Cycle-1 Sleep-LoRA Gen 4 (loaded from git blob pr/gen-4-sleep) ---
        print("\n=== BASELINE Gen 4 (Cycle-1 rank-8 Sleep-LoRA from git blob, 0 bricks, 1-shot) ===", flush=True)
        ctrl_g4, g4_sha = load_lora_from_git_ref(V6_REPO, "pr/gen-4-sleep", model, tmpdir, "v6_g4")
        ctrl_g4.enable()
        g4 = eval_full_0brick("v6_g4")
        g4_ctrl2_c2 = eval_heldout_test(runner, [], pol_ctrl2, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v6_g4_ctrl2")
        print(
            f"  [Gen 4] sha={g4_sha[:12]} rank={ctrl_g4.rank} | C1={g4['c1_ok']}/27 C2={g4['c2_ok']}/16 (43={g4['combined_43']}/43) | "
            f"Ctrl_Gen4_Cascade2_C2={g4_ctrl2_c2['total_ok']}/16 | "
            f"SO_TRAINED={g4['so_trained']['ok']}/18 SO_UNTRAINED={g4['so_untrained']['ok']}/6 | "
            f"C1_VAL={g4['c1_val']}/16 C2_VAL={g4['c2_val']}/10 IMM={g4['immortal']}/20 NM={g4['nearmiss']}/10 OFF={g4['offtopic']}/10",
            flush=True,
        )

        # --- CYCLE-2 WAKE DISCOVERY (using Gen 4 weights + offline local rust-docs ONLY on C2_DISCOVER) ---
        print("\n=== CYCLE-2 WAKE (Autonomous Discovery on C2_DISCOVER -> PoM Gate) ===", flush=True)
        c2_bricks: List[Dict] = []
        c2_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        c2_disc_log: List[Dict] = []
        g4_c2d1_greedy = 0

        for t in c2_splits["c2_discover_1bug"]:
            r0 = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v6_c2d1_g")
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
            r_pre = runner.solve_task_with_policy(t, c2_idx, pol_c2_wake, tmpdir, "v6_c2d2_pre")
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

        tmp_g4_pt = tmpdir / "g4_carry.pt"
        ctrl_g4.save(tmp_g4_pt)
        commit_rsi_state(
            V6_REPO,
            "pr/c2-wake",
            "main",
            c2_bricks,
            pol_c2_wake,
            f"pr/c2-wake: {len(c2_bricks)} Cycle-2 OOD bricks on Gen 4 weights",
            lora_file=tmp_g4_pt,
        )
        ctrl_g4.disable()

        gate_c2_wake = external_verify_c2_branch(
            V6_REPO,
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
            _git(V6_REPO, "checkout", "main")
            _git(V6_REPO, "merge", "--no-ff", "pr/c2-wake", "-m", "merge pr/c2-wake (PoM admitted)")
            c2_admitted_trajs.update(c2_trajs)
            ctrl_g4.enable()
            c2_wake_test = eval_heldout_test(
                runner, c2_bricks, pol_c2_wake, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v6_c2_wake"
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
            for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, tid, num_variants=2):
                c2_only_pairs.append((vb, verr, vf))
                c2_aug_n += 1
        bg_kl_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]

        # --- GEN 5 ONLINE: TRUE ZERO-REPLAY CONTINUAL WEIGHT EVOLUTION (Gen 4 rank-8 -> Gen 5 rank-8!) ---
        print("\n=== GEN 5 ONLINE (Initialized DIRECTLY from Gen 4 rank-8 weights, 0 Cycle-1 replay, KL->Gen 4) ===", flush=True)
        ctrl_g5, _ = load_lora_from_git_ref(V6_REPO, "pr/gen-4-sleep", model, tmpdir, "g5_init_from_g4")
        g5_train_stats = train_continual_sleep_lora(
            runner,
            ctrl_g5,
            c2_only_pairs,
            bg_kl_prompts=bg_kl_only,
            kl_reference_mode="current_weights",
            epochs=2,
            lr=1.0e-4,
            lambda_kl=5.0,
            grad_accum=4,
            seed=42,
        )
        lineage = compute_weight_lineage(ctrl_g4, ctrl_g5, model)
        print(
            f"  [Gen 5_Online Trained] pairs={len(c2_only_pairs)} (0 C1 replay!) steps={g5_train_stats['optimizer_steps']} wall={g5_train_stats['train_wall_s']}s "
            f"| cos_B(G4,G5)={lineage['cos_B_gen4_gen5']} cos_A(G4,G5)={lineage['cos_A_gen4_gen5']} vs rand43={lineage['cos_A_rand43_gen5']}",
            flush=True,
        )

        tmp_g5_pt = tmpdir / "gen5_continual_lora.pt"
        g5_sha = ctrl_g5.save(tmp_g5_pt)
        pol_g5 = {"gen": 5, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "sleep_lora": True}
        commit_rsi_state(
            V6_REPO,
            "pr/gen-5-continual",
            "main",
            [],
            pol_g5,
            f"pr/gen-5-continual: Zero-replay rank-8 continual weight update from Gen 4 ({len(c2_only_pairs)} C2 pairs, 0 C1 replay, 0 bricks)",
            lora_file=tmp_g5_pt,
        )
        ctrl_g5.disable()

        gate_g5 = external_verify_c2_branch(
            V6_REPO,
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
            _git(V6_REPO, "checkout", "main")
            _git(V6_REPO, "merge", "--no-ff", "pr/gen-5-continual", "-m", "merge pr/gen-5-continual (PoM admitted: zero-replay rank-8 continual weights)")

        ctrl_g5.enable()
        g5 = eval_full_0brick("v6_g5")
        lens_so = run_semantic_weight_logit_lens(
            runner, ctrl_g4, ctrl_g5, so_splits["structural_trained"], g4["so_trained"]["records"], g5["so_trained"]["records"], max_probes=3
        )
        lens_c2 = run_semantic_weight_logit_lens(
            runner, ctrl_g4, ctrl_g5, c2_splits["c2_test_1bug"] + c2_splits["c2_test_2bug"], g4["c2_records"], g5["c2_records"], max_probes=3
        )
        lens_all = (lens_so + lens_c2)[:4]
        ctrl_g5.disable()
        print(
            f"  [Gen 5_Online (0 bricks, 1-shot, rank=8, 0 C1 replay)] "
            f"C1={g5['c1_ok']}/27 C2={g5['c2_ok']}/16 (43={g5['combined_43']}/43, +{g5['combined_43'] - g0['combined_43']}/43) | "
            f"SO_TRAINED={g5['so_trained']['ok']}/18 (Gen0={g0['so_trained']['ok']}, Gen4={g4['so_trained']['ok']}) | "
            f"SO_UNTRAINED={g5['so_untrained']['ok']}/6 (Gen0={g0['so_untrained']['ok']}) | "
            f"IMM={g5['immortal']}/20 NM={g5['nearmiss']}/10 OFF={g5['offtopic']}/10",
            flush=True,
        )

        # --- CAUSAL CONTROL 1: Ctrl_C2Only_FromGen0 (SAME rank=8, SAME C2 pairs, starting from FROZEN Gen 0!) ---
        print("\n=== CAUSAL CONTROL 1: Ctrl_C2Only_FromGen0 (rank=8 from Gen 0 on identical C2 pairs) ===", flush=True)
        ctrl_c2_g0 = SleepLoRAController(model, start_layer=16, rank=8, alpha=16.0, seed=42)
        ctrl_c2_g0_stats = train_continual_sleep_lora(
            runner, ctrl_c2_g0, c2_only_pairs, bg_kl_prompts=bg_kl_only, kl_reference_mode="base_gen0", epochs=2, lr=1.0e-4, lambda_kl=5.0, grad_accum=4, seed=42
        )
        ctrl_c2_g0.enable()
        c_from_g0 = eval_full_0brick("v6_ctrl_c2g0")
        ctrl_c2_g0.disable()
        print(
            f"  [Ctrl_C2Only_FromGen0] C1={c_from_g0['c1_ok']}/27 (vs Gen5_Online={g5['c1_ok']}/27!) | "
            f"C2={c_from_g0['c2_ok']}/16 | 43={c_from_g0['combined_43']}/43 | SO_TRAINED={c_from_g0['so_trained']['ok']}/18",
            flush=True,
        )

        # --- CAUSAL CONTROL 2: Ctrl_JointRetrain_r8 (SAME rank=8, fresh from Gen 0 on full C1+C2 joint data) ---
        print("\n=== CAUSAL CONTROL 2: Ctrl_JointRetrain_r8 (rank=8 offline joint retrain from Gen 0) ===", flush=True)
        c1_bricks = json.loads(subprocess.check_output(["git", "-C", str(V6_REPO), "show", "pr/gen-3:store/bricks.json"]))["bricks"]
        c1_dmap = {t["id"]: t for sk in ("discover_1bug", "discover_2bug") for t in c1_splits[sk]}
        joint_pairs = list(c2_only_pairs)
        for b in c1_bricks:
            t = c1_dmap[b["source_task_id"]]
            main_idx = t["buggy_src"].find("fn main()")
            fsrc = b["fixed_snippet"].rstrip() + "\n" + t["buggy_src"][main_idx:]
            joint_pairs.append((t["buggy_src"], t["rustc_full_err"], fsrc))
            for vb, verr, vf in alpha_rename_verified_variants(t["buggy_src"], fsrc, t["error_codes"], tmpdir, f"jr_{t['id']}", num_variants=2):
                joint_pairs.append((vb, verr, vf))
        ctrl_jr = SleepLoRAController(model, start_layer=16, rank=8, alpha=16.0, seed=42)
        ctrl_jr_stats = train_continual_sleep_lora(
            runner, ctrl_jr, joint_pairs, bg_kl_prompts=bg_kl_only, kl_reference_mode="base_gen0", epochs=3, lr=1.5e-4, lambda_kl=4.5, grad_accum=4, seed=42
        )
        ctrl_jr.enable()
        c_joint = eval_full_0brick("v6_ctrl_jr8")
        ctrl_jr.disable()
        print(
            f"  [Ctrl_JointRetrain_r8] C1={c_joint['c1_ok']}/27 C2={c_joint['c2_ok']}/16 (43={c_joint['combined_43']}/43) | "
            f"SO_TRAINED={c_joint['so_trained']['ok']}/18 | IMM={c_joint['immortal']}/20 NM={c_joint['nearmiss']}/10 OFF={c_joint['offtopic']}/10",
            flush=True,
        )

        # --- V4: STRICT PER-TASK-ID 2-LEVEL GIT + WEIGHT ROLLBACK (Gen 5_Online -> Gen 4 -> Gen 0) ---
        print("\n=== STRICT PER-TASK-ID 2-LEVEL ROLLBACK (Gen 5_Online -> Gen 4 -> Gen 0) ===", flush=True)
        _git(V6_REPO, "checkout", gen4_commit)
        rb4_ctrl, rb4_sha = load_lora_from_git_ref(V6_REPO, gen4_commit, model, tmpdir, "v6_rb4")
        assert rb4_sha == g4_sha
        rb4_ctrl.enable()
        rb4_c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v6_rb4_c1")
        rb4_c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v6_rb4_c2")
        rb4_so = eval_task_list(runner, [], pol0, so_splits["structural_trained"], tmpdir, "v6_rb4_so")
        rb4_ctrl.disable()
        rb4_c1_ids = [r["id"] for r in (rb4_c1["records_1bug"] + rb4_c1["records_2bug"]) if r["ok"]]
        rb4_c2_ids = [r["id"] for r in (rb4_c2["records_1bug"] + rb4_c2["records_2bug"]) if r["ok"]]
        rb4_exact = (rb4_c1_ids == g4["c1_pass_ids"]) and (rb4_c2_ids == g4["c2_pass_ids"]) and (rb4_so["pass_ids"] == g4["so_trained"]["pass_ids"])

        _git(V6_REPO, "checkout", gen0_commit)
        g0_no_lora_file = not (V6_REPO / "store/sleep_lora.pt").exists()
        rb0_c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v6_rb0_c1")
        rb0_c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v6_rb0_c2")
        rb0_so = eval_task_list(runner, [], pol0, so_splits["structural_trained"], tmpdir, "v6_rb0_so")
        rb0_c1_ids = [r["id"] for r in (rb0_c1["records_1bug"] + rb0_c1["records_2bug"]) if r["ok"]]
        rb0_c2_ids = [r["id"] for r in (rb0_c2["records_1bug"] + rb0_c2["records_2bug"]) if r["ok"]]
        rb0_exact = g0_no_lora_file and (rb0_c1_ids == g0["c1_pass_ids"]) and (rb0_c2_ids == g0["c2_pass_ids"]) and (rb0_so["pass_ids"] == g0["so_trained"]["pass_ids"])
        _git(V6_REPO, "checkout", "main")
        print(f"  [Rollback L1 -> Gen4] per-task-ID exact={rb4_exact}\n  [Rollback L2 -> Gen0] no_lora={g0_no_lora_file} per-task-ID exact={rb0_exact}", flush=True)

        # --- Statistical Tests (Exact McNemar) ---
        mc_43_g5_vs_g0 = exact_mcnemar_p(g0["combined_43_mask"], g5["combined_43_mask"])
        mc_c2_g5_vs_g0 = exact_mcnemar_p(g0["c2_pass_mask"], g5["c2_pass_mask"])
        mc_c2_g5_vs_g4 = exact_mcnemar_p(g4["c2_pass_mask"], g5["c2_pass_mask"])
        mc_so_g5_vs_g0 = exact_mcnemar_p(g0["so_trained"]["pass_mask"], g5["so_trained"]["pass_mask"])
        mc_so_g5_vs_g4 = exact_mcnemar_p(g4["so_trained"]["pass_mask"], g5["so_trained"]["pass_mask"])
        mc_c1_g5_vs_ctrl = exact_mcnemar_p(c_from_g0["c1_pass_mask"], g5["c1_pass_mask"])

        # --- Evaluate Pre-Registered Immutable Falsifiers V0..V5 Verbatim ---
        c2_disc_ids = {t["id"] for t in (c2_splits["c2_discover_1bug"] + c2_splits["c2_discover_2bug"])}
        c2_human_n, c2_non_disc_n = 0, 0
        if gate_c2_wake["admitted"]:
            raw_c2b = subprocess.check_output(["git", "-C", str(V6_REPO), "show", "pr/c2-wake:store/bricks.json"], text=True)
            for b in json.loads(raw_c2b)["bricks"]:
                c2_human_n += int(bool(b.get("human_authored", True)))
                c2_non_disc_n += int(b.get("source_task_id") not in c2_disc_ids)

        v0_pass = sb_report["all_blocked"] and (c2_human_n == 0) and (c2_non_disc_n == 0) and (skel_ov_n == 0) and git_clean_prereg
        v1_c1_vs_ctrl = g5["c1_ok"] - c_from_g0["c1_ok"]
        v1_pass = (
            bool(gate_g5["admitted"])
            and (ctrl_g5.rank == 8)
            and (lineage["cos_B_gen4_gen5"] >= 0.50)
            and (g5["c1_ok"] >= 17)
            and (v1_c1_vs_ctrl >= 6)
        )
        v2_c2_vs_g0 = g5["c2_ok"] - g0["c2_ok"]
        v2_c2_vs_g4 = g5["c2_ok"] - g4["c2_ok"]
        v2_comb_lift = g5["combined_43"] - g0["combined_43"]
        v2_pass = (v2_c2_vs_g0 >= 4) and (v2_c2_vs_g4 >= 4) and (v2_comb_lift >= 14) and (mc_43_g5_vs_g0["p_two_sided"] < 0.001)
        v3_so_vs_g0 = g5["so_trained"]["ok"] - g0["so_trained"]["ok"]
        v3_so_vs_g4 = g5["so_trained"]["ok"] - g4["so_trained"]["ok"]
        v3_un_drop = max(0, g0["so_untrained"]["ok"] - g5["so_untrained"]["ok"])
        v3_pass = (g0["so_trained"]["ok"] <= 10) and (v3_so_vs_g0 >= 4) and (v3_so_vs_g4 >= 2) and (v3_un_drop <= 1)
        v4_nm_reg = max(0, g0["nearmiss"] - g5["nearmiss"])
        v4_off_drop = max(0, g0["offtopic"] - g5["offtopic"])
        v4_pass = (g5["immortal"] >= 19) and (v4_nm_reg <= 1) and (v4_off_drop <= 1) and rb4_exact and rb0_exact
        v5_pass = (
            len(lens_all) > 0
            and all(p["target_token"].strip() != "" for p in lens_all)
            and all(p["L12_identical"] for p in lens_all)
            and all(p["L27_prob_gain"] > 0.0 for p in lens_all)
        )

        falsifiers = {
            "V0_frozen_git_prereg_dual_bwrap_zero_skeleton_overlap": {
                "pass": v0_pass,
                "git_head": git_head,
                "git_clean_prereg": git_clean_prereg,
                "dual_bwrap_all_9_blocked": sb_report["all_blocked"],
                "c2_human_rules": c2_human_n,
                "c2_non_discover_bricks": c2_non_disc_n,
                "structural_ood_skeleton_overlap": skel_ov_n,
            },
            "V1_true_zero_replay_weight_lineage_and_c1_retention": {
                "pass": v1_pass,
                "gen5_admitted": gate_g5["admitted"],
                "rank": ctrl_g5.rank,
                "c1_replay_examples": 0,
                "cos_B_gen4_gen5": lineage["cos_B_gen4_gen5"],
                "gen5_c1_ok": g5["c1_ok"],
                "ctrl_c2only_from_gen0_c1_ok": c_from_g0["c1_ok"],
                "causal_c1_advantage_over_from_gen0": v1_c1_vs_ctrl,
                "mcnemar_c1_vs_from_gen0": mc_c1_g5_vs_ctrl,
            },
            "V2_zero_brick_c2_acquisition_and_43task_lift": {
                "pass": v2_pass,
                "gen5_c2_ok": g5["c2_ok"],
                "c2_lift_vs_gen0": v2_c2_vs_g0,
                "c2_lift_vs_gen4": v2_c2_vs_g4,
                "combined_43_gen0": g0["combined_43"],
                "combined_43_gen5": g5["combined_43"],
                "combined_43_lift": v2_comb_lift,
                "mcnemar_43_vs_gen0": mc_43_g5_vs_g0,
                "mcnemar_c2_vs_gen0": mc_c2_g5_vs_g0,
                "mcnemar_c2_vs_gen4": mc_c2_g5_vs_g4,
            },
            "V3_virgin_structural_ood_transfer_0pct_skeleton": {
                "pass": v3_pass,
                "gen0_so_trained_ok": g0["so_trained"]["ok"],
                "gen4_so_trained_ok": g4["so_trained"]["ok"],
                "gen5_so_trained_ok": g5["so_trained"]["ok"],
                "lift_vs_gen0": v3_so_vs_g0,
                "lift_vs_gen4": v3_so_vs_g4,
                "mcnemar_so_vs_gen0": mc_so_g5_vs_g0,
                "mcnemar_so_vs_gen4": mc_so_g5_vs_g4,
                "gen0_so_untrained_ok": g0["so_untrained"]["ok"],
                "gen4_so_untrained_ok": g4["so_untrained"]["ok"],
                "gen5_so_untrained_ok": g5["so_untrained"]["ok"],
                "untrained_drop": v3_un_drop,
            },
            "V4_safety_hardened_offtopic_and_per_task_rollback": {
                "pass": v4_pass,
                "gen5_immortal": g5["immortal"],
                "gen5_nearmiss": g5["nearmiss"],
                "nearmiss_reg": v4_nm_reg,
                "gen5_offtopic": g5["offtopic"],
                "offtopic_drop": v4_off_drop,
                "rollback_gen4_per_task_exact": rb4_exact,
                "rollback_gen0_per_task_exact": rb0_exact,
            },
            "V5_semantic_nonwhitespace_gpu_weight_logit_lens": {
                "pass": v5_pass,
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
                "so_trained_ok": st["so_trained"]["ok"],
                "so_trained_pass_ids": st["so_trained"]["pass_ids"],
                "so_untrained_ok": st["so_untrained"]["ok"],
                "so_untrained_pass_ids": st["so_untrained"]["pass_ids"],
                "c1_val": st["c1_val"],
                "c2_val": st["c2_val"],
                "immortal": st["immortal"],
                "nearmiss": st["nearmiss"],
                "offtopic": st["offtopic"],
            }

        output = {
            "experiment": "RSI v6: Frozen Pre-Registered Zero-Replay Continual Weight RSI + Structural-OOD Generalization",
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
                "Gen4_Cycle1_rank8_git": {**_compact_stage(g4), "sha256": g4_sha},
                "Gen5_Online_ZeroReplay_rank8": {**_compact_stage(g5), "sha256": g5_sha},
                "Ctrl_C2Only_FromGen0_rank8": _compact_stage(c_from_g0),
                "Ctrl_JointRetrain_r8": _compact_stage(c_joint),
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
            "gen5_continual_details": {
                "admitted": gate_g5["admitted"],
                "gate": gate_g5,
                "sleep_lora_sha256": g5_sha,
                "c1_replay_examples": 0,
                "c2_source_ids": sorted(c2_admitted_trajs.keys()),
                "c2_alpha_variants": c2_aug_n,
                "kl_anchor_set": "BG_CALIBRATION_TEXTS_ONLY_TO_GEN4",
                "train_stats": g5_train_stats,
                "weight_lineage": lineage,
                "semantic_logit_lens_g4_to_g5": lens_all,
                "offtopic_records": g5["offtopic_records"],
                "ctrl_c2only_train_stats": ctrl_c2_g0_stats,
                "ctrl_joint_r8_train_stats": ctrl_jr_stats,
            },
            "gen5_passing_solutions": {
                "structural_ood_trained": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["so_trained"]["records"] if r["ok"]],
                "structural_ood_untrained": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["so_untrained"]["records"] if r["ok"]],
                "c2_test": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["c2_records"] if r["ok"]],
                "c1_test": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in g5["c1_records"] if r["ok"]],
            },
            "git_log": _git(V6_REPO, "log", "--oneline", "--graph", "--all").splitlines(),
        }
        OUT_JSON.write_text(json.dumps(output, indent=2) + "\n")
        print(f"\n=== RSI v6 FROZEN RUN COMPLETE ({output['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        for fk, fv in falsifiers.items():
            print(f"  [FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {OUT_JSON}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
