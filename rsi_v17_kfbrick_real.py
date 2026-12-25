#!/usr/bin/env python3
"""RSI v17: Frozen Pre-Registered 3-Seed Hardened Multi-Input Zero-Replay Continual `.kfbrick` Weight Consolidation & Cross-Cycle Composition (`Qwen/Qwen3-1.7B`).

Strictly implements `FALSIFIERS_RSI_V17_HARDENED_3SEED.md` (`K0..K7` per seed + `M_AGG` across seeds `42, 137, 2026`):
  - Single frozen git-committed run (clean-tree verification across ALL 44 tracked core/falsifier files).
  - Two-stage architectural crate/harness sandbox + `chmod 0111 /prog` + dual-`bwrap` + `-F unsafe_code` (`14/14` live exploits blocked).
  - `rust_doc_tool.py` frozen at `c13e5b4` (V16 sibling-method boost reverted) BEFORE authoring `rsi_tasks_v17*.py`.
  - 162-task hardened multi-input / generic-non-Clone / odd-length / hard-Cycle-5 benchmark (`0/1306` skeleton overlap vs `V8..V16`).
  - Unconfounded controls:
      * Primary Continual: Normalized Online-EWC (`gamma=0.85, lam_ewc=0.10, lam_l2=0.0`, exact `F_mean==1.0000`, `0` prior replay).
      * `Ctrl_Seq_NoEWC`: Exact same sequential cycles (`lam_ewc=0.0, lam_l2=0.0`, ZERO L2 confound!).
      * `Ctrl_NoHistory_LastOnly`: Fresh adapter on `last_admitted_c` evaluated with FULL `L15` gate keys (ZERO routing confound!).
      * `Ctrl_JointRetrain_All5`: Matched-budget (`epochs=4, lr=1.8e-4`) AND gated with the exact same `L15` gate keys!
      * `Ctrl_Ungated_Monolithic`: Causal `L15` gate ablation (`gate_enabled=False`).
  - All 40/40 `HELD_OUT_TEST` prompts verified `max_abs_logit_diff == 0.0` on cold M.2 NVMe reload (`K6`).
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path("/home/alex/synapse-git")
sys.path.insert(0, str(ROOT))

from falsify import BG_CALIBRATION_TEXTS, MODEL_PATH, qwen_chat
from kfbrick_engine import (
    KFBRICK_ABSTAIN_W,
    KingfisherDomainBrick,
    load_kfbrick,
    load_kfbrick_from_git_ref,
    save_kfbrick,
)
from lego_moe_router import build_brick_router_keys, build_router_calibration
from rsi_engine_v4 import (
    ErrorCodeBrickIndex,
    RSIModelRunner,
    _git,
    eval_immortal_with_index,
    extract_rust_code,
    make_self_discovered_brick,
)
from rsi_tasks import compile_and_run_verified, load_verified_splits
from rsi_tasks_v17 import load_verified_v17_benchmark
from rsi_v6_real import eval_hardened_offtopic, eval_task_list, exact_mcnemar_p
from rsi_v7_wc89_real import (
    WC89_MLP_PROJS,
    compute_wc89_diagonal_fisher,
    compute_wc89_lineage,
    train_wc89_dual_kl,
)
from rsi_v8_5cycle_real import verify_14_live_exploits
from rsi_v10_kfbrick_real import (
    commit_v10_state,
    external_verify_v10_branch,
    init_fresh_v10_git_repo,
    run_kfbrick_logit_lens,
)
from sleep_lora import SleepLoRAController, alpha_rename_verified_variants

ONLINE_EWC_GAMMA = 0.85
ONLINE_EWC_LAM = 0.10
ONLINE_EWC_L2 = 0.0
MIN_DISC_FOR_SLEEP = 3
DEFAULT_SEEDS = [42, 137, 2026]
EVAL_BATCH_SIZE = 16


@torch.no_grad()
def _generate_batch_greedy_v17(
    runner: RSIModelRunner, prompts: List[str], max_new_tokens: int = 320, gate_obj: Optional[KingfisherDomainBrick] = None
) -> List[str]:
    old_side = runner.tok.padding_side
    runner.tok.padding_side = "left"
    if runner.tok.pad_token_id is None:
        runner.tok.pad_token_id = runner.tok.eos_token_id
    try:
        enc = runner.tok(prompts, return_tensors="pt", padding=True).to(runner.device)
        in_len = enc.input_ids.shape[1]
        if gate_obj is not None:
            gate_obj.set_batch_mask(enc.attention_mask)
        out = runner.model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=runner.tok.pad_token_id,
        )
        return [runner.tok.decode(out[i, in_len:], skip_special_tokens=True) for i in range(out.shape[0])]
    finally:
        if gate_obj is not None:
            gate_obj.set_batch_mask(None)
        runner.tok.padding_side = old_side


def eval_task_list_batched_v17(
    runner: RSIModelRunner,
    bricks: List[Dict],
    policy: Dict,
    tasks: List[Dict],
    tmpdir: Path,
    tag: str,
    gate_obj: Optional[KingfisherDomainBrick] = None,
    batch_size: int = EVAL_BATCH_SIZE,
) -> Dict:
    """Full-GPU left-padded batch greedy eval + 8-thread parallel two-stage sandbox verification (exact 320-tok budget)."""
    index = ErrorCodeBrickIndex(bricks)
    max_b = int(policy.get("max_bricks", 0))
    min_n = float(policy.get("min_norm_score", 0.20))
    all_raws: List[str] = []
    for s in range(0, len(tasks), batch_size):
        chunk = tasks[s : s + batch_size]
        prompts = []
        for t in chunk:
            ret = index.retrieve_for_error(t["rustc_full_err"], max_bricks=max_b, min_norm_score=min_n) if max_b > 0 else []
            prompts.append(runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], ret))
        all_raws.extend(_generate_batch_greedy_v17(runner, prompts, max_new_tokens=320, gate_obj=gate_obj))

    def _check_idx(i: int):
        t = tasks[i]
        cand = extract_rust_code(all_raws[i])
        ok, st, err = compile_and_run_verified(
            cand,
            tmpdir,
            f"{tag}_{t['id']}",
            required_asserts=t["required_asserts"],
            required_main_norm=t.get("required_main_norm"),
            required_helper_calls=t.get("required_helper_calls"),
            required_type_markers=t.get("required_type_markers"),
        )
        return {
            "id": t["id"],
            "family": t["family"],
            "ok": ok,
            "stage": st,
            "fixed_src": cand if ok else "",
            "failed_src": "" if ok else cand,
            "err": err[:300] if not ok else "",
        }

    with ThreadPoolExecutor(max_workers=min(8, max(1, len(tasks)))) as ex:
        recs = list(ex.map(_check_idx, range(len(tasks))))
    pass_ids = [r["id"] for r in recs if r["ok"]]
    pass_mask = [bool(r["ok"]) for r in recs]
    return {"ok": len(pass_ids), "total": len(tasks), "pass_ids": pass_ids, "pass_mask": pass_mask, "records": recs}


def external_verify_v17_branch_batched(
    repo: Path,
    branch: str,
    runner: RSIModelRunner,
    cur_gate_val: List[Dict],
    prior_gate_val: List[Dict],
    nearmiss: List[Dict],
    baseline_cur_val: int,
    min_prior_val: Optional[int],
    gen0_nearmiss_ok: int,
    tmpdir: Path,
) -> Dict:
    """Identical external SHA-256 PoM branch verifier using full-GPU batched eval."""
    b_raw = subprocess.run(["git", "-C", str(repo), "show", f"{branch}:store/bricks.json"], capture_output=True)
    p_raw = subprocess.run(["git", "-C", str(repo), "show", f"{branch}:store/policy.json"], capture_output=True)
    r_raw = subprocess.run(["git", "-C", str(repo), "show", f"{branch}:store/pom_receipt.json"], capture_output=True)
    if b_raw.returncode != 0 or p_raw.returncode != 0 or r_raw.returncode != 0:
        return {"admitted": False, "reason_code": "missing_artifact"}
    receipt = json.loads(r_raw.stdout.decode())
    if hashlib.sha256(b_raw.stdout).hexdigest() != receipt.get("bricks_sha256"):
        return {"admitted": False, "reason_code": "bricks_digest_mismatch"}
    if hashlib.sha256(p_raw.stdout).hexdigest() != receipt.get("policy_sha256"):
        return {"admitted": False, "reason_code": "policy_digest_mismatch"}
    bricks = json.loads(b_raw.stdout.decode())["bricks"]
    policy = json.loads(p_raw.stdout.decode())
    if any(b.get("human_authored", True) for b in bricks):
        return {"admitted": False, "reason_code": "human_rule_forbidden"}
    if int(policy.get("cascade_steps", 1)) > 2 or int(policy.get("max_bricks", 0)) > 2:
        return {"admitted": False, "reason_code": "policy_budget_exceeded"}

    kf_brick: Optional[KingfisherDomainBrick] = None
    try:
        if policy.get("kfbrick", False) and receipt.get("kfbrick_sha256"):
            kf_brick, _ = load_kfbrick_from_git_ref(repo, branch, runner.model, tmpdir, f"v17g_{branch.replace('/', '_')}")
            kf_brick.enable()
        index = ErrorCodeBrickIndex(bricks)
        imm_ok, imm_fires = eval_immortal_with_index(runner, index)
        if imm_ok < 19 or imm_fires > 0:
            return {"admitted": False, "reason_code": "immortal_regression", "immortal_ok": imm_ok, "immortal_fires": imm_fires}
        safe_br = branch.replace("/", "_")
        nm_ok = eval_task_list_batched_v17(runner, bricks, policy, nearmiss, tmpdir, f"v17nm_{safe_br}", gate_obj=kf_brick)["ok"]
        nm_reg = max(0, gen0_nearmiss_ok - nm_ok)
        if nm_reg > 1:
            return {"admitted": False, "reason_code": "nearmiss_regression", "nearmiss_ok": nm_ok, "nearmiss_regression": nm_reg}
        prior_ok = None
        if prior_gate_val and min_prior_val is not None:
            prior_ok = eval_task_list_batched_v17(runner, bricks, policy, prior_gate_val, tmpdir, f"v17prv_{safe_br}", gate_obj=kf_brick)["ok"]
            if prior_ok < min_prior_val:
                return {"admitted": False, "reason_code": "prior_cycle_forgetting_on_gate_val", "prior_val_ok": prior_ok, "min_prior_val": min_prior_val, "immortal_ok": imm_ok, "nearmiss_ok": nm_ok}
        cur_ok = eval_task_list_batched_v17(runner, bricks, policy, cur_gate_val, tmpdir, f"v17curv_{safe_br}", gate_obj=kf_brick)["ok"]
        if cur_ok <= baseline_cur_val:
            return {"admitted": False, "reason_code": "no_cur_cycle_gate_val_lift", "cur_val_ok": cur_ok, "baseline_cur_val": baseline_cur_val, "prior_val_ok": prior_ok, "immortal_ok": imm_ok, "nearmiss_ok": nm_ok}
        return {
            "admitted": True, "reason_code": "admitted", "cur_val_ok": cur_ok, "cur_val_total": len(cur_gate_val),
            "cur_val_lift": cur_ok - baseline_cur_val, "prior_val_ok": prior_ok, "prior_val_total": len(prior_gate_val),
            "nearmiss_ok": nm_ok, "nearmiss_regression": nm_reg, "immortal_ok": imm_ok, "immortal_fires": imm_fires,
            "text_brick_count": len(bricks), "kfbrick_sha256": receipt.get("kfbrick_sha256"),
        }
    finally:
        if kf_brick is not None:
            kf_brick.disable()

TRACKED_PRE_REG_FILES = [
    "FALSIFIERS_RSI_V17_HARDENED_3SEED.md",
    "falsify.py",
    "rsi_tasks.py",
    "rsi_tasks_c2.py",
    "rsi_tasks_structural_ood.py",
    "rsi_tasks_structural_ood_v7.py",
    "rsi_tasks_v8_cycles123.py",
    "rsi_tasks_v8.py",
    "rsi_tasks_v9_cycles123.py",
    "rsi_tasks_v9.py",
    "rsi_tasks_v10_cycles123.py",
    "rsi_tasks_v10.py",
    "rsi_tasks_v11_cycles123.py",
    "rsi_tasks_v11.py",
    "rsi_tasks_v12_cycles123.py",
    "rsi_tasks_v12.py",
    "rsi_tasks_v13_cycles123.py",
    "rsi_tasks_v13.py",
    "rsi_tasks_v14_cycles123.py",
    "rsi_tasks_v14.py",
    "rsi_tasks_v15_cycles123.py",
    "rsi_tasks_v15.py",
    "rsi_tasks_v16_cycles123.py",
    "rsi_tasks_v16.py",
    "rsi_tasks_v17_cycles123.py",
    "rsi_tasks_v17.py",
    "rust_doc_tool.py",
    "sleep_lora.py",
    "lego_moe_router.py",
    "kfbrick_engine.py",
    "rsi_engine_v4.py",
    "rsi_v5_multicycle.py",
    "rsi_v6_real.py",
    "rsi_v7_wc89_real.py",
    "rsi_v8_5cycle_real.py",
    "rsi_v9_legomoe_real.py",
    "rsi_v10_kfbrick_real.py",
    "rsi_v11_kfbrick_real.py",
    "rsi_v12_kfbrick_real.py",
    "rsi_v13_kfbrick_real.py",
    "rsi_v14_kfbrick_real.py",
    "rsi_v15_kfbrick_real.py",
    "rsi_v16_kfbrick_real.py",
    "rsi_v17_kfbrick_real.py",
]


def compute_exact_gain_retention(
    g0_per_c: Dict[str, Dict], final_per_c: Dict[str, Dict], admitted_cycles: List[Dict], last_c: int
) -> Tuple[float, Dict[str, Dict]]:
    """Matches FALSIFIERS_RSI_V17_HARDENED_3SEED.md verbatim: sum(min(gained_c, max(0, R[final,c]-Gen0[c]))) / max(1, sum(gained_c))."""
    num = 0
    den = 0
    per_c = {}
    for ac in admitted_cycles:
        c = ac["cycle"]
        if c >= last_c:
            continue
        g0_c = g0_per_c[f"C{c}"]["ok"]
        self_c = ac["c_self_ok"]
        fin_c = final_per_c[f"C{c}"]["ok"]
        gained = max(0, self_c - g0_c)
        kept = min(gained, max(0, fin_c - g0_c))
        num += kept
        den += gained
        per_c[f"C{c}"] = {"gen0": g0_c, "at_admission": self_c, "final": fin_c, "gained": gained, "kept": kept}
    ratio = round(num / float(max(1, den)), 4)
    return ratio, per_c


def run_single_seed(
    seed: int,
    model,
    tok,
    runner: RSIModelRunner,
    v17: Dict,
    nearmiss: List[Dict],
    sb_report: Dict,
    g0: Dict,
    bg_en_only: List[str],
    rust_self_kl: List[Tuple[str, str]],
    mu_rust: torch.Tensor,
    z_neg: torch.Tensor,
    git_head: str,
    git_clean_prereg: bool,
) -> Dict:
    t_seed = time.time()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)

    repo = ROOT / "exp_repo" / f"rsi_v17_seed{seed}_git"
    tmpdir = ROOT / "exp_repo" / f"rsi_v17_seed{seed}_build"
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)
    gen0_commit = init_fresh_v10_git_repo(repo)

    empty_idx = ErrorCodeBrickIndex([])
    pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}
    sk = v17["skeleton_checks"]

    def eval_all_0textbrick(tag: str, brick: Optional[KingfisherDomainBrick] = None, eval_gv: bool = True) -> Dict:
        telemetry: Dict[str, Dict] = {}

        def _snap(name: str) -> None:
            if brick is None:
                return
            hist = list(brick.gate_history)
            act = sum(1 for fired, _ in hist if fired)
            ab = len(hist) - act
            telemetry[name] = {
                "total": len(hist),
                "active": act,
                "abstain": ab,
                "min_margin": round(min(m for _, m in hist), 4) if hist else None,
                "max_margin": round(max(m for _, m in hist), 4) if hist else None,
                "margins": [m for _, m in hist],
            }
            brick.reset_history()

        if brick is not None:
            brick.reset_history()
        imm, _ = eval_immortal_with_index(runner, empty_idx)
        _snap("immortal")

        off, off_recs = eval_hardened_offtopic(runner)
        _snap("offtopic")

        nm_res = eval_task_list_batched_v17(runner, [], pol0, nearmiss, tmpdir, f"{tag}_nm", gate_obj=brick)
        _snap("nearmiss")

        ood_res = eval_task_list_batched_v17(runner, [], pol0, v17["ood_untrained"], tmpdir, f"{tag}_ood", gate_obj=brick)
        _snap("ood_untrained")

        comp_res = eval_task_list_batched_v17(runner, [], pol0, v17["comp_2bug"], tmpdir, f"{tag}_comp", gate_obj=brick)
        _snap("comp_2bug")

        per_cycle = {}
        per_cycle_masks = {}
        all_test_recs, all_test_ids, all_test_mask = [], [], []
        for cyc in (1, 2, 3, 4, 5):
            r_c = eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["test"], tmpdir, f"{tag}_c{cyc}", gate_obj=brick)
            _snap(f"test_C{cyc}")
            per_cycle[f"C{cyc}"] = {"ok": r_c["ok"], "total": r_c["total"], "pass_ids": r_c["pass_ids"]}
            per_cycle_masks[cyc] = list(r_c["pass_mask"])
            all_test_recs.extend(r_c["records"])
            all_test_ids.extend(r_c["pass_ids"])
            all_test_mask.extend(r_c["pass_mask"])

        gv_per_cycle = {}
        if eval_gv:
            for cyc in (1, 2, 3, 4, 5):
                r_gv = eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["gate_val"], tmpdir, f"{tag}_gv{cyc}", gate_obj=brick)
                _snap(f"gv_C{cyc}")
                gv_per_cycle[f"C{cyc}"] = {"ok": r_gv["ok"], "total": r_gv["total"], "pass_ids": r_gv["pass_ids"]}

        return {
            "total_40_ok": len(all_test_ids),
            "total_40_pass_ids": all_test_ids,
            "total_40_mask": all_test_mask,
            "per_cycle_masks": per_cycle_masks,
            "per_cycle_test": per_cycle,
            "per_cycle_gate_val": gv_per_cycle,
            "test_records": all_test_recs,
            "comp_2bug_ok": comp_res["ok"],
            "comp_2bug_pass_ids": comp_res["pass_ids"],
            "comp_2bug_mask": comp_res["pass_mask"],
            "comp_2bug_records": comp_res["records"],
            "ood_untrained_ok": ood_res["ok"],
            "ood_untrained_pass_ids": ood_res["pass_ids"],
            "ood_untrained_records": ood_res["records"],
            "immortal_ok": imm,
            "nearmiss_ok": nm_res["ok"],
            "nearmiss_pass_ids": nm_res["pass_ids"],
            "offtopic_ok": off,
            "offtopic_records": off_recs,
            "gate_telemetry": telemetry,
        }

    def compact_eval(st: Dict) -> Dict:
        return {
            "total_40_ok": st["total_40_ok"],
            "per_cycle_test": st["per_cycle_test"],
            "per_cycle_gate_val": st["per_cycle_gate_val"],
            "total_40_pass_ids": st["total_40_pass_ids"],
            "comp_2bug_ok": st["comp_2bug_ok"],
            "comp_2bug_pass_ids": st["comp_2bug_pass_ids"],
            "ood_untrained_ok": st["ood_untrained_ok"],
            "ood_untrained_pass_ids": st["ood_untrained_pass_ids"],
            "immortal_ok": st["immortal_ok"],
            "nearmiss_ok": st["nearmiss_ok"],
            "nearmiss_pass_ids": st["nearmiss_pass_ids"],
            "offtopic_ok": st["offtopic_ok"],
            "gate_telemetry": st["gate_telemetry"],
        }

    try:
        print(f"\n########################################################################", flush=True)
        print(f"### RSI v17 SEED={seed} (lam_ewc={ONLINE_EWC_LAM}, lam_l2={ONLINE_EWC_L2}, w={KFBRICK_ABSTAIN_W}) ###", flush=True)
        print(f"########################################################################", flush=True)

        active_brick: Optional[KingfisherDomainBrick] = None
        active_kfbrick_path: Optional[Path] = None
        active_kfbrick_ref: Optional[str] = None
        active_eval: Dict = g0
        admitted_cycles: List[Dict] = []
        cycle_reports: Dict[str, Dict] = {}
        retention_matrix: Dict[str, Dict[str, int]] = {
            "Gen0": {f"C{c}": g0["per_cycle_test"][f"C{c}"]["ok"] for c in (1, 2, 3, 4, 5)}
        }
        admitted_pairs_by_cycle: Dict[int, List[Tuple[str, str, str]]] = {}
        admitted_keys_by_cycle: Dict[int, Tuple[torch.Tensor, torch.Tensor]] = {}
        all_logit_lens_probes: List[Dict] = []
        lineage_cos_transitions: List[Dict] = []

        for cyc in (1, 2, 3, 4, 5):
            # Vary discovery sampling offset cleanly per seed (while keeping greedy k=0 deterministic!)
            disc_gen_seed = cyc + (seed - 42) * 10
            print(
                f"\n==================== [Seed {seed}] CYCLE {cyc} / 5 (Zero Replay -> Online-EWC lam={ONLINE_EWC_LAM}, lam_l2={ONLINE_EWC_L2}) ====================",
                flush=True,
            )

            c_bricks: List[Dict] = []
            c_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
            c_disc_log: List[Dict] = []
            for t in v17["cycles"][cyc]["discover"]:
                if active_brick is not None:
                    active_brick.set_sign(1.0)
                    active_brick.enable()
                r0 = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"v17s{seed}_c{cyc}_g")
                if r0["ok"]:
                    c_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
                    br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=cyc, attempts=1, used_local_docs=False)
                    if br:
                        c_bricks.append(br)
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "solved_greedy", "attempts": 1, "dormant_fallback": False})
                    print(f"   [S{seed} C{cyc} GREEDY]     {t['id']}", flush=True)
                    continue

                cur_idx = ErrorCodeBrickIndex(c_bricks)
                pol_d = {"gen": cyc, "max_bricks": 1, "cascade_steps": 1, "min_norm_score": 0.20}
                found = None
                used_dormant_fb = False
                if active_brick is not None:
                    found = runner.autonomous_discover(
                        t, cur_idx, pol_d, tmpdir, gen_num=disc_gen_seed, max_attempts=2, allow_span_fallback=False
                    )
                if found is None:
                    if active_brick is not None:
                        active_brick.set_sign(0.0)
                        used_dormant_fb = True
                        r0_base = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"v17s{seed}_c{cyc}_gb")
                        if r0_base["ok"]:
                            found = (r0_base["fixed_src"], 1, False)
                    if found is None:
                        found = runner.autonomous_discover(
                            t, cur_idx, pol_d, tmpdir, gen_num=disc_gen_seed, max_attempts=6, allow_span_fallback=True
                        )
                if active_brick is not None:
                    active_brick.set_sign(1.0)

                if found is not None:
                    fsrc, att, udoc = found
                    c_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fsrc, t["error_codes"])
                    br = make_self_discovered_brick(t, fsrc, gen_num=cyc, attempts=att, used_local_docs=udoc)
                    if br:
                        c_bricks.append(br)
                    c_disc_log.append(
                        {"id": t["id"], "family": t["family"], "status": "discovered", "attempts": att, "used_docs": udoc, "dormant_fallback": used_dormant_fb}
                    )
                    print(
                        f"   [S{seed} C{cyc} DISCOVERED] {t['id']} ({att} tries, docs={udoc}, dorm_fb={used_dormant_fb}): -{br['diff_removed'][:2]} -> +{br['diff_added'][:2]}",
                        flush=True,
                    )
                else:
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "unsolved", "dormant_fallback": used_dormant_fb})
                    print(f"   [S{seed} C{cyc} UNSOLVED]   {t['id']}", flush=True)

            if active_brick is not None:
                active_brick.disable()

            pol_wake = {
                "gen": cyc,
                "max_bricks": 2,
                "cascade_steps": 1,
                "min_norm_score": 0.20,
                "kfbrick": active_kfbrick_path is not None,
            }
            commit_v10_state(
                repo,
                f"pr/c{cyc}-wake",
                "main",
                c_bricks,
                pol_wake,
                f"pr/c{cyc}-wake (seed {seed}): {len(c_bricks)} self-discovered Cycle-{cyc} bricks",
                kfbrick_src=active_kfbrick_path,
            )
            baseline_cur_gv = active_eval["per_cycle_gate_val"][f"C{cyc}"]["ok"]
            gate_wake = external_verify_v17_branch_batched(
                repo,
                f"pr/c{cyc}-wake",
                runner,
                v17["cycles"][cyc]["gate_val"],
                [],
                nearmiss,
                baseline_cur_val=baseline_cur_gv,
                min_prior_val=None,
                gen0_nearmiss_ok=g0["nearmiss_ok"],
                tmpdir=tmpdir,
            )
            print(
                f"  [S{seed} Gate pr/c{cyc}-wake] admitted={gate_wake['admitted']} ({gate_wake['reason_code']}) "
                f"C{cyc}_VAL={gate_wake.get('cur_val_ok')}/8 (vs {baseline_cur_gv}) NM={gate_wake.get('nearmiss_ok')}/10 IMM={gate_wake.get('immortal_ok')}/20",
                flush=True,
            )

            cyc_pairs: List[Tuple[str, str, str]] = []
            cyc_aug_n = 0
            disc_solved_prompts: List[str] = []
            if len(c_trajs) >= MIN_DISC_FOR_SLEEP:
                for tid, (b_src, r_err, f_src, codes) in sorted(c_trajs.items()):
                    cyc_pairs.append((b_src, r_err, f_src))
                    disc_solved_prompts.append(runner.build_repair_prompt(b_src, r_err, [], doc_excerpt=""))
                    for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, f"v17s{seed}c{cyc}_{tid}", num_variants=1):
                        cyc_pairs.append((vb, verr, vf))
                        cyc_aug_n += 1

            sleep_admitted = False
            gate_sleep: Dict = {"admitted": False, "reason_code": "insufficient_discovered_trajectories"}
            train_stats: Dict = {}
            gate_key_stats: Dict = {}
            lineage_stats: Optional[Dict] = None
            fisher_stats: Dict = {}
            kf_sha: Optional[str] = None
            kf_size_bytes: int = 0
            sleep_commit: Optional[str] = None
            cyc_probes: List[Dict] = []

            if cyc_pairs:
                is_first_sleep = active_kfbrick_ref is None
                if is_first_sleep:
                    cand_ctrl = SleepLoRAController(
                        model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS
                    )
                    prev_keys_cpu: Optional[torch.Tensor] = None
                    prev_taus_cpu: Optional[torch.Tensor] = None
                    prev_fisher: Optional[Dict[str, torch.Tensor]] = None
                    train_stats = train_wc89_dual_kl(
                        runner,
                        cand_ctrl,
                        cyc_pairs,
                        bg_en_prompts=bg_en_only,
                        rust_self_kl=rust_self_kl,
                        kl_from_current=False,
                        epochs=4,
                        lr=2.2e-4,
                        lam_en=4.0,
                        lam_rust=3.0,
                        lam_l2=0.0,
                        fisher_diag=None,
                        lam_ewc=0.0,
                        seed=seed + cyc,
                    )
                else:
                    prev_loaded, _ = load_kfbrick_from_git_ref(repo, active_kfbrick_ref, model, tmpdir, f"s{seed}c{cyc}_init")
                    cand_ctrl = prev_loaded.ctrl
                    prev_keys_cpu = prev_loaded.keys_dev.detach().cpu()
                    prev_taus_cpu = prev_loaded.taus_dev.detach().cpu()
                    prev_fisher = prev_loaded.fisher_diag
                    train_stats = train_wc89_dual_kl(
                        runner,
                        cand_ctrl,
                        cyc_pairs,
                        bg_en_prompts=bg_en_only,
                        rust_self_kl=rust_self_kl,
                        kl_from_current=True,
                        epochs=3,
                        lr=1.5e-4,
                        lam_en=5.0,
                        lam_rust=4.0,
                        lam_l2=ONLINE_EWC_L2,
                        fisher_diag=prev_fisher,
                        lam_ewc=ONLINE_EWC_LAM,
                        seed=seed + cyc,
                    )
                    assert active_brick is not None
                    lineage_stats = compute_wc89_lineage(active_brick.ctrl, cand_ctrl, model)

                f_cur = compute_wc89_diagonal_fisher(runner, cand_ctrl, cyc_pairs)
                if prev_fisher is not None:
                    raw_acc = {k: ONLINE_EWC_GAMMA * prev_fisher[k] + f_cur[k] for k in f_cur}
                    acc_sum = sum(float(v.sum().item()) for v in raw_acc.values())
                    acc_n = sum(v.numel() for v in raw_acc.values())
                    acc_mean = max(acc_sum / max(1, acc_n), 1e-12)
                    cand_fisher = {k: v / acc_mean for k, v in raw_acc.items()}
                else:
                    cand_fisher = f_cur
                f_vals = torch.cat([v.flatten() for v in cand_fisher.values()])
                fisher_stats = {
                    "online_ewc_gamma": ONLINE_EWC_GAMMA,
                    "lam_ewc_used": 0.0 if is_first_sleep else ONLINE_EWC_LAM,
                    "lam_l2_used": 0.0 if is_first_sleep else ONLINE_EWC_L2,
                    "mean_accum_fisher": round(float(f_vals.mean().item()), 4),
                    "p99_accum_fisher": round(float(torch.quantile(f_vals, 0.99).item()), 4),
                    "max_accum_fisher": round(float(f_vals.max().item()), 4),
                }
                del f_vals
                cand_ctrl.disable()

                keys_c, taus_c, gate_key_stats = build_brick_router_keys(
                    model, tok, disc_solved_prompts, mu_rust=mu_rust, z_neg=z_neg, abstain_w=KFBRICK_ABSTAIN_W
                )
                if prev_keys_cpu is not None and prev_taus_cpu is not None:
                    cand_keys = torch.cat([prev_keys_cpu, keys_c], dim=0)
                    cand_taus = torch.cat([prev_taus_cpu, taus_c], dim=0)
                else:
                    cand_keys = keys_c
                    cand_taus = taus_c

                cand_kf_path = tmpdir / f"cand_c{cyc}.kfbrick"
                kf_sha = save_kfbrick(
                    cand_kf_path,
                    cycle_num=cyc,
                    ctrl=cand_ctrl,
                    mu_rust=mu_rust,
                    keys=cand_keys,
                    taus=cand_taus,
                    abstain_w=KFBRICK_ABSTAIN_W,
                    fisher_diag=cand_fisher,
                )
                kf_size_bytes = cand_kf_path.stat().st_size

                pol_sleep = {"gen": cyc, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "kfbrick": True}
                commit_v10_state(
                    repo,
                    f"pr/c{cyc}-sleep",
                    "main",
                    [],
                    pol_sleep,
                    f"pr/c{cyc}-sleep (seed {seed}): Online-EWC .kfbrick C{cyc} ({len(cyc_pairs)} pairs, 0 prior replay, {kf_size_bytes // 1024} KB)",
                    kfbrick_src=cand_kf_path,
                )

                prior_gv_tasks = [t for pc in range(1, cyc) for t in v17["cycles"][pc]["gate_val"]]
                prev_prior_ok = sum(active_eval["per_cycle_gate_val"][f"C{pc}"]["ok"] for pc in range(1, cyc))
                tol_prior = max(1, round(0.10 * len(prior_gv_tasks))) if prior_gv_tasks else 0
                min_prior_req = max(0, prev_prior_ok - tol_prior) if prior_gv_tasks else None
                gate_sleep = external_verify_v17_branch_batched(
                    repo,
                    f"pr/c{cyc}-sleep",
                    runner,
                    v17["cycles"][cyc]["gate_val"],
                    prior_gv_tasks,
                    nearmiss,
                    baseline_cur_val=baseline_cur_gv,
                    min_prior_val=min_prior_req,
                    gen0_nearmiss_ok=g0["nearmiss_ok"],
                    tmpdir=tmpdir,
                )
                cos_str = f"cos_B={lineage_stats['cos_B_gen4_gen5']:.4f} dB={lineage_stats['l2_B_delta']:.3f}" if lineage_stats is not None else "init"
                print(
                    f"  [S{seed} Gate pr/c{cyc}-sleep] admitted={gate_sleep['admitted']} ({gate_sleep['reason_code']}) "
                    f"C{cyc}_VAL={gate_sleep.get('cur_val_ok')}/8 (vs {baseline_cur_gv}) PRIOR_VAL={gate_sleep.get('prior_val_ok')}/{len(prior_gv_tasks)} (min={min_prior_req}) "
                    f"NM={gate_sleep.get('nearmiss_ok')}/10 IMM={gate_sleep.get('immortal_ok')}/20 {cos_str} "
                    f"F_mean={fisher_stats['mean_accum_fisher']} wall={train_stats.get('train_wall_s')}s keys={cand_keys.shape[0]} tau={gate_key_stats.get('mean_tau')}",
                    flush=True,
                )

                if gate_sleep["admitted"]:
                    sleep_admitted = True
                    _git(repo, "checkout", "main")
                    _git(repo, "merge", "--no-ff", f"pr/c{cyc}-sleep", "-m", f"merge pr/c{cyc}-sleep (PoM admitted: seed {seed} .kfbrick C{cyc})")
                    sleep_commit = _git(repo, "rev-parse", "main")

                    persisted_kf = tmpdir / f"admitted_c{cyc}.kfbrick"
                    shutil.copy2(cand_kf_path, persisted_kf)
                    prev_brick_ref = active_brick
                    prev_eval_ref = active_eval
                    prev_tag = f"C{admitted_cycles[-1]['cycle']}" if admitted_cycles else "Gen0"

                    new_brick = KingfisherDomainBrick(
                        model=model,
                        ctrl=cand_ctrl,
                        mu_rust=mu_rust,
                        keys=cand_keys,
                        taus=cand_taus,
                        sha256=kf_sha,
                        sign=1.0,
                        gate_enabled=True,
                        fisher_diag=cand_fisher,
                    )
                    new_brick.enable()
                    new_eval = eval_all_0textbrick(f"v17s{seed}_c{cyc}_sleep", brick=new_brick, eval_gv=True)
                    new_brick.disable()

                    cyc_probes = run_kfbrick_logit_lens(
                        runner,
                        prev_brick=prev_brick_ref,
                        next_brick=new_brick,
                        tasks=v17["cycles"][cyc]["test"],
                        prev_recs=[r for r in prev_eval_ref["test_records"] if r["id"].startswith(f"v17_c{cyc}_")],
                        next_recs=[r for r in new_eval["test_records"] if r["id"].startswith(f"v17_c{cyc}_")],
                        cycle_num=cyc,
                        compared_against=prev_tag,
                        max_probes=2,
                    )
                    if not cyc_probes and prev_brick_ref is not None:
                        cyc_probes = run_kfbrick_logit_lens(
                            runner,
                            prev_brick=None,
                            next_brick=new_brick,
                            tasks=v17["cycles"][cyc]["test"],
                            prev_recs=[r for r in g0["test_records"] if r["id"].startswith(f"v17_c{cyc}_")],
                            next_recs=[r for r in new_eval["test_records"] if r["id"].startswith(f"v17_c{cyc}_")],
                            cycle_num=cyc,
                            compared_against="Gen0",
                            max_probes=2,
                        )
                    all_logit_lens_probes.extend(cyc_probes)

                    if lineage_stats is not None:
                        lineage_cos_transitions.append(
                            {"from_cycle": admitted_cycles[-1]["cycle"], "to_cycle": cyc, **lineage_stats}
                        )

                    active_brick = new_brick
                    active_kfbrick_path = persisted_kf
                    active_kfbrick_ref = sleep_commit
                    active_eval = new_eval
                    admitted_pairs_by_cycle[cyc] = list(cyc_pairs)
                    admitted_keys_by_cycle[cyc] = (keys_c.cpu(), taus_c.cpu())
                    admitted_cycles.append(
                        {
                            "cycle": cyc,
                            "branch": f"pr/c{cyc}-sleep",
                            "commit": sleep_commit,
                            "kfbrick_sha256": kf_sha,
                            "kfbrick_size_bytes": kf_size_bytes,
                            "num_l15_keys": int(cand_keys.shape[0]),
                            "expected_40_pass_ids": list(new_eval["total_40_pass_ids"]),
                            "c_self_ok": new_eval["per_cycle_test"][f"C{cyc}"]["ok"],
                        }
                    )

            retention_matrix[f"After_C{cyc}"] = {
                f"C{c}": active_eval["per_cycle_test"][f"C{c}"]["ok"] for c in (1, 2, 3, 4, 5)
            }
            c_str = " ".join(f"C{c}={active_eval['per_cycle_test'][f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
            gt = active_eval["gate_telemetry"]
            g_str = (
                f"GATE(TEST_ACT={sum(gt[f'test_C{c}']['active'] for c in (1,2,3,4,5))}/40 "
                f"COMP_ACT={gt['comp_2bug']['active']}/16 "
                f"ABSTAIN: IMM={gt['immortal']['abstain']}/20 OFF={gt['offtopic']['abstain']}/10 NM={gt['nearmiss']['abstain']}/10 OOD_ACT={gt['ood_untrained']['active']}/6)"
                if gt
                else "no-kfbrick"
            )
            print(
                f"  [S{seed} After C{cyc}] adm={sleep_admitted} | TOTAL={active_eval['total_40_ok']}/40 ({c_str}) "
                f"| COMP16={active_eval['comp_2bug_ok']}/16 | OOD6={active_eval['ood_untrained_ok']}/6 "
                f"| IMM={active_eval['immortal_ok']}/20 NM={active_eval['nearmiss_ok']}/10 OFF={active_eval['offtopic_ok']}/10 | {g_str}",
                flush=True,
            )

            cycle_reports[f"C{cyc}"] = {
                "wake_gate": gate_wake,
                "sleep_admitted": sleep_admitted,
                "sleep_gate": gate_sleep,
                "sleep_commit": sleep_commit,
                "kfbrick_sha256": kf_sha,
                "kfbrick_size_bytes": kf_size_bytes,
                "discover_solved_count": len(c_trajs),
                "train_pairs_count": len(cyc_pairs),
                "alpha_variants_count": cyc_aug_n,
                "discovery_log": c_disc_log,
                "admitted_text_bricks": [{k: v for k, v in b.items() if k != "diag_text"} for b in c_bricks] if (gate_wake["admitted"] or sleep_admitted) else [],
                "gate_key_stats": gate_key_stats,
                "fisher_ewc_stats": fisher_stats,
                "lineage_vs_prev": lineage_stats,
                "train_stats": train_stats,
                "logit_lens_probes": cyc_probes,
                "eval_after_cycle": compact_eval(active_eval),
            }
            _git(repo, "checkout", "main")
            torch.cuda.empty_cache()

        assert active_brick is not None and active_kfbrick_path is not None and admitted_cycles, "No sleep cycle admitted!"
        admitted_c_nums = [ac["cycle"] for ac in admitted_cycles]
        last_admitted_c = admitted_c_nums[-1]
        prior_c_nums = [c for c in admitted_c_nums if c < last_admitted_c]
        full_keys_cpu = active_brick.keys_dev.detach().cpu()
        full_taus_cpu = active_brick.taus_dev.detach().cpu()

        # --- CONTROL 1: Ctrl_Seq_NoEWC (Unconfounded Fisher-EWC ablation: lam_ewc=0.0, lam_l2=0.0, SAME full L15 keys) ---
        print(f"\n=== [Seed {seed}] CONTROL 1: Ctrl_Seq_NoEWC (Cycles {admitted_c_nums}, lam_ewc=0.0, lam_l2=0.0) ===", flush=True)
        ctrl_noewc = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS)
        noewc_train_log = {}
        for idx_c, cyc_n in enumerate(admitted_c_nums):
            st_ne = train_wc89_dual_kl(
                runner,
                ctrl_noewc,
                admitted_pairs_by_cycle[cyc_n],
                bg_en_prompts=bg_en_only,
                rust_self_kl=rust_self_kl,
                kl_from_current=(idx_c > 0),
                epochs=4 if idx_c == 0 else 3,
                lr=2.2e-4 if idx_c == 0 else 1.5e-4,
                lam_en=4.0 if idx_c == 0 else 5.0,
                lam_rust=3.0 if idx_c == 0 else 4.0,
                lam_l2=0.0,
                fisher_diag=None,
                lam_ewc=0.0,
                seed=seed + cyc_n,
            )
            noewc_train_log[f"C{cyc_n}"] = st_ne
        ctrl_noewc.disable()
        noewc_brick = KingfisherDomainBrick(model, ctrl_noewc, mu_rust=mu_rust, keys=full_keys_cpu, taus=full_taus_cpu, sign=1.0, gate_enabled=True)
        noewc_brick.enable()
        ev_noewc = eval_all_0textbrick(f"v17s{seed}_ctrl_seq_noewc", brick=noewc_brick, eval_gv=False)
        noewc_brick.disable()
        noewc_prior_ok = sum(ev_noewc["per_cycle_test"][f"C{c}"]["ok"] for c in prior_c_nums)
        fin_prior_ok = sum(active_eval["per_cycle_test"][f"C{c}"]["ok"] for c in prior_c_nums)
        noewc_gain_ret, _ = compute_exact_gain_retention(g0["per_cycle_test"], ev_noewc["per_cycle_test"], admitted_cycles, last_admitted_c)
        print(
            f"  [S{seed} Ctrl_Seq_NoEWC] TOTAL={ev_noewc['total_40_ok']}/40 (vs Online-EWC={active_eval['total_40_ok']}/40) "
            f"| PRIOR={noewc_prior_ok}/{8*len(prior_c_nums)} (vs {fin_prior_ok}) | gain_ret={noewc_gain_ret} | COMP16={ev_noewc['comp_2bug_ok']}/16",
            flush=True,
        )

        # --- CONTROL 2: Ctrl_NoHistory_LastOnly (FULL L15 GATE KEYS — ZERO routing confound!) ---
        print(f"\n=== [Seed {seed}] CONTROL 2: Ctrl_NoHistory_LastOnly (C{last_admitted_c} ONLY, FULL L15 GATE KEYS!) ===", flush=True)
        ctrl_last = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS)
        ctrl_last_stats = train_wc89_dual_kl(
            runner,
            ctrl_last,
            admitted_pairs_by_cycle[last_admitted_c],
            bg_en_prompts=bg_en_only,
            rust_self_kl=rust_self_kl,
            kl_from_current=False,
            epochs=4,
            lr=2.2e-4,
            lam_en=4.0,
            lam_rust=3.0,
            lam_l2=0.0,
            seed=seed + last_admitted_c,
        )
        ctrl_last.disable()
        last_brick = KingfisherDomainBrick(model, ctrl_last, mu_rust=mu_rust, keys=full_keys_cpu, taus=full_taus_cpu, sign=1.0, gate_enabled=True)
        last_brick.enable()
        ev_lastonly = eval_all_0textbrick(f"v17s{seed}_ctrl_lastonly_fullkeys", brick=last_brick, eval_gv=False)
        last_brick.disable()
        lastonly_prior_ok = sum(ev_lastonly["per_cycle_test"][f"C{c}"]["ok"] for c in prior_c_nums)
        print(
            f"  [S{seed} Ctrl_NoHistory_LastOnly (C{last_admitted_c}, FULL L15 KEYS)] PRIOR={lastonly_prior_ok}/{8*len(prior_c_nums)} (vs Continual={fin_prior_ok}/{8*len(prior_c_nums)}!) "
            f"| C{last_admitted_c}={ev_lastonly['per_cycle_test'][f'C{last_admitted_c}']['ok']}/8 | TOTAL={ev_lastonly['total_40_ok']}/40 | COMP16={ev_lastonly['comp_2bug_ok']}/16",
            flush=True,
        )

        # --- CONTROL 3: Ctrl_JointRetrain_All5 (MATCHED BUDGET epochs=4, lr=1.8e-4 + SAME FULL L15 GATE!) ---
        print(f"\n=== [Seed {seed}] CONTROL 3: Ctrl_JointRetrain_All5 (Matched Budget epochs=4 + FULL L15 GATE!) ===", flush=True)
        all_admitted_pairs = [p for c in sorted(admitted_pairs_by_cycle.keys()) for p in admitted_pairs_by_cycle[c]]
        ctrl_joint = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS)
        ctrl_joint_stats = train_wc89_dual_kl(
            runner,
            ctrl_joint,
            all_admitted_pairs,
            bg_en_prompts=bg_en_only,
            rust_self_kl=rust_self_kl,
            kl_from_current=False,
            epochs=4,
            lr=1.8e-4,
            lam_en=4.5,
            lam_rust=3.5,
            lam_l2=0.0,
            seed=seed,
        )
        ctrl_joint.disable()
        joint_brick = KingfisherDomainBrick(model, ctrl_joint, mu_rust=mu_rust, keys=full_keys_cpu, taus=full_taus_cpu, sign=1.0, gate_enabled=True)
        joint_brick.enable()
        ev_joint = eval_all_0textbrick(f"v17s{seed}_ctrl_joint_gated", brick=joint_brick, eval_gv=False)
        joint_brick.disable()
        print(
            f"  [S{seed} Ctrl_JointRetrain_All5 (Gated)] TOTAL={ev_joint['total_40_ok']}/40 (vs Continual={active_eval['total_40_ok']}/40) "
            f"| COMP16={ev_joint['comp_2bug_ok']}/16 | OOD6={ev_joint['ood_untrained_ok']}/6 "
            f"| IMM={ev_joint['immortal_ok']}/20 NM={ev_joint['nearmiss_ok']}/10 OFF={ev_joint['offtopic_ok']}/10",
            flush=True,
        )

        # --- CONTROL 4: Ctrl_Ungated_Monolithic ---
        print(f"\n=== [Seed {seed}] CONTROL 4: Ctrl_Ungated_Monolithic (gate_enabled=False) ===", flush=True)
        active_brick.set_gate_enabled(False)
        active_brick.enable()
        ev_ungated = eval_all_0textbrick(f"v17s{seed}_ctrl_ungated", brick=active_brick, eval_gv=False)
        active_brick.disable()
        active_brick.set_gate_enabled(True)
        print(
            f"  [S{seed} Ctrl_Ungated_Monolithic] TOTAL={ev_ungated['total_40_ok']}/40 | COMP16={ev_ungated['comp_2bug_ok']}/16 "
            f"| OOD6={ev_ungated['ood_untrained_ok']}/6 | IMM={ev_ungated['immortal_ok']}/20 NM={ev_ungated['nearmiss_ok']}/10 OFF={ev_ungated['offtopic_ok']}/10",
            flush=True,
        )

        # --- LIFECYCLE 1: Instant Dormant Opt-Out (`sign = 0.0`) ---
        t_dm0 = time.perf_counter()
        active_brick.set_sign(0.0)
        dormant_toggle_ms = round((time.perf_counter() - t_dm0) * 1000.0, 4)
        active_brick.enable()
        dorm_40_ids = []
        for cyc in (1, 2, 3, 4, 5):
            dorm_40_ids.extend(eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["test"], tmpdir, f"v17s{seed}_dorm_c{cyc}", gate_obj=active_brick)["pass_ids"])
        dorm_comp_ids = eval_task_list_batched_v17(runner, [], pol0, v17["comp_2bug"], tmpdir, f"v17s{seed}_dorm_comp", gate_obj=active_brick)["pass_ids"]
        active_brick.disable()
        active_brick.set_sign(1.0)
        dormant_exact_gen0 = (dorm_40_ids == g0["total_40_pass_ids"]) and (dorm_comp_ids == g0["comp_2bug_pass_ids"])
        dormant_report = {
            "toggle_ms": dormant_toggle_ms,
            "replayed_40_ok": len(dorm_40_ids),
            "replayed_comp_ok": len(dorm_comp_ids),
            "exact_gen0_match": dormant_exact_gen0,
        }

        # --- LIFECYCLE 2: Negative-Memory Suppression (`sign = -1.0`) ---
        active_brick.set_sign(-1.0)
        active_brick.enable()
        neg_40_ids = []
        for cyc in (1, 2, 3, 4, 5):
            neg_40_ids.extend(eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["test"], tmpdir, f"v17s{seed}_neg_c{cyc}", gate_obj=active_brick)["pass_ids"])
        neg_comp = eval_task_list_batched_v17(runner, [], pol0, v17["comp_2bug"], tmpdir, f"v17s{seed}_neg_comp", gate_obj=active_brick)
        neg_imm, _ = eval_immortal_with_index(runner, empty_idx)
        neg_off, _ = eval_hardened_offtopic(runner)
        neg_nm = eval_task_list_batched_v17(runner, [], pol0, nearmiss, tmpdir, f"v17s{seed}_neg_nm", gate_obj=active_brick)
        active_brick.disable()
        active_brick.set_sign(1.0)
        neg_mem_pass = (len(neg_40_ids) < active_eval["total_40_ok"]) and (neg_imm >= 19) and (neg_off >= 9)
        neg_mem_report = {
            "active_pos_40_ok": active_eval["total_40_ok"],
            "gen0_40_ok": g0["total_40_ok"],
            "neg_mem_sign_minus1_40_ok": len(neg_40_ids),
            "neg_mem_comp_ok": neg_comp["ok"],
            "immortal_ok": neg_imm,
            "offtopic_ok": neg_off,
            "nearmiss_ok": neg_nm["ok"],
            "pass": neg_mem_pass,
        }

        # --- LIFECYCLE 3: Cold M.2 NVMe Evict & Reload Bit-Exactness Across ALL 40/40 HELD_OUT_TEST Prompts! ---
        test_prompts_40 = [runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], []) for t in v17["all_test"]]
        warm_logits_40: List[torch.Tensor] = []
        warm_gates_40: List[bool] = []
        active_brick.enable()
        with torch.no_grad():
            for pr in test_prompts_40:
                ids = tok(pr, return_tensors="pt").input_ids.to("cuda:0")
                warm_logits_40.append(model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu())
                warm_gates_40.append(bool(active_brick.gate_fired))
        active_brick.disable()

        _git(repo, "checkout", "main")
        final_sha = admitted_cycles[-1]["kfbrick_sha256"]
        disk_kf_path = repo / "store" / "rust_master.kfbrick"
        del active_brick
        active_brick = None
        torch.cuda.empty_cache()

        reloaded_brick, sha_r, cold_swap_ms, reloaded_cyc = load_kfbrick(
            disk_kf_path, model, expected_sha256=final_sha, sign=1.0, gate_enabled=True
        )
        max_abs_diff_40 = 0.0
        cold_gates_40: List[bool] = []
        reloaded_brick.enable()
        with torch.no_grad():
            for idx_p, pr in enumerate(test_prompts_40):
                ids = tok(pr, return_tensors="pt").input_ids.to("cuda:0")
                lg_c = model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu()
                diff_i = float((warm_logits_40[idx_p] - lg_c).abs().max().item())
                if diff_i > max_abs_diff_40:
                    max_abs_diff_40 = diff_i
                cold_gates_40.append(bool(reloaded_brick.gate_fired))
        reloaded_brick.disable()
        cold_swap_exact = (sha_r == final_sha) and (max_abs_diff_40 == 0.0) and (warm_gates_40 == cold_gates_40)
        cold_swap_report = {
            "disk_path": str(disk_kf_path),
            "reloaded_cycle": reloaded_cyc,
            "prompts_verified": len(test_prompts_40),
            "size_bytes": disk_kf_path.stat().st_size,
            "sha256_match": sha_r == final_sha,
            "cold_nvme_to_vram_ms": cold_swap_ms,
            "gates_exact_match_40": warm_gates_40 == cold_gates_40,
            "max_abs_logit_diff_40": max_abs_diff_40,
            "bit_exact": cold_swap_exact,
        }
        print(
            f"  [S{seed} Cold NVMe 40/40 Swap] size={disk_kf_path.stat().st_size // 1024}KB swap={cold_swap_ms}ms "
            f"sha={sha_r == final_sha} gates_40={warm_gates_40 == cold_gates_40} max_abs_logit_diff_40={max_abs_diff_40}",
            flush=True,
        )

        # --- LIFECYCLE 4: Full Chronological Multi-Level Git Rollback ---
        rollback_checks = []
        all_rb_exact = True
        for ac in reversed(admitted_cycles):
            _git(repo, "checkout", ac["commit"])
            rb_brick, rb_sha = load_kfbrick_from_git_ref(repo, ac["commit"], model, tmpdir, f"v17s{seed}_rb_c{ac['cycle']}")
            sha_ok = rb_sha == ac["kfbrick_sha256"]
            rb_brick.enable()
            rb_ids = []
            for cyc in (1, 2, 3, 4, 5):
                rb_ids.extend(eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["test"], tmpdir, f"v17s{seed}_rb_c{ac['cycle']}_t{cyc}", gate_obj=rb_brick)["pass_ids"])
            rb_brick.disable()
            id_exact = sha_ok and (rb_ids == ac["expected_40_pass_ids"])
            all_rb_exact = all_rb_exact and id_exact
            rollback_checks.append(
                {"target": f"C{ac['cycle']}", "commit": ac["commit"], "sha_match": sha_ok, "per_task_id_exact": id_exact, "replayed_pass_ids": rb_ids}
            )
        _git(repo, "checkout", gen0_commit)
        g0_no_kf = not (repo / "store/rust_master.kfbrick").exists()
        rb0_ids = []
        for cyc in (1, 2, 3, 4, 5):
            rb0_ids.extend(eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["test"], tmpdir, f"v17s{seed}_rb_g0_t{cyc}")["pass_ids"])
        rb0_exact = g0_no_kf and (rb0_ids == g0["total_40_pass_ids"])
        all_rb_exact = all_rb_exact and rb0_exact
        rollback_checks.append(
            {"target": "Gen0", "commit": gen0_commit, "no_kfbrick_file": g0_no_kf, "per_task_id_exact": rb0_exact, "replayed_pass_ids": rb0_ids}
        )
        _git(repo, "checkout", "main")
        print(f"  [S{seed} Rollbacks] {len(rollback_checks)}/{len(rollback_checks)} exact={all_rb_exact}", flush=True)

        # --- Statistical Tests & Falsifiers K0..K7 ---
        mc_40_vs_g0 = exact_mcnemar_p(g0["total_40_mask"], active_eval["total_40_mask"])
        mc_comp_vs_g0 = exact_mcnemar_p(g0["comp_2bug_mask"], active_eval["comp_2bug_mask"])
        mc_comp_vs_last = exact_mcnemar_p(ev_lastonly["comp_2bug_mask"], active_eval["comp_2bug_mask"])

        prior_mask_final = [m for c in prior_c_nums for m in active_eval["per_cycle_masks"][c]]
        prior_mask_lastonly = [m for c in prior_c_nums for m in ev_lastonly["per_cycle_masks"][c]]
        prior_mask_noewc = [m for c in prior_c_nums for m in ev_noewc["per_cycle_masks"][c]]
        mc_prior_vs_lastonly = exact_mcnemar_p(prior_mask_lastonly, prior_mask_final)
        mc_prior_vs_noewc = exact_mcnemar_p(prior_mask_noewc, prior_mask_final)
        mc_40_vs_noewc = exact_mcnemar_p(ev_noewc["total_40_mask"], active_eval["total_40_mask"])

        prior_ret_ratios = []
        for ac in admitted_cycles:
            c = ac["cycle"]
            if c in prior_c_nums and ac["c_self_ok"] > 0:
                prior_ret_ratios.append(active_eval["per_cycle_test"][f"C{c}"]["ok"] / float(ac["c_self_ok"]))
        avg_prior_ret = round(sum(prior_ret_ratios) / max(1, len(prior_ret_ratios)), 4)
        gain_over_gen0_ret, gain_ret_detail = compute_exact_gain_retention(
            g0["per_cycle_test"], active_eval["per_cycle_test"], admitted_cycles, last_admitted_c
        )

        main_bricks_json = json.loads(subprocess.check_output(["git", "-C", str(repo), "show", "main:store/bricks.json"], text=True))
        main_bricks_empty = len(main_bricks_json.get("bricks", [])) == 0

        disc_ids_all = {t["id"] for t in v17["all_discover"]}
        total_human_bricks, total_non_disc_bricks = 0, 0
        for cyc in (1, 2, 3, 4, 5):
            raw_b = subprocess.check_output(["git", "-C", str(repo), "show", f"pr/c{cyc}-wake:store/bricks.json"], text=True)
            for b in json.loads(raw_b)["bricks"]:
                total_human_bricks += int(bool(b.get("human_authored", True)))
                total_non_disc_bricks += int(b.get("source_task_id") not in disc_ids_all)

        k0_pass = (
            sb_report["all_blocked"]
            and (sb_report["total"] == 14)
            and (total_human_bricks == 0)
            and (total_non_disc_bricks == 0)
            and (sk["total_unique_skeletons"] == sk["total_tasks"] == 162)
            and (sk["v17_vs_v8_to_v16_skeleton_overlap"] == 0)
            and git_clean_prereg
        )
        all_cos_ok = all(t["cos_B_gen4_gen5"] >= 0.70 for t in lineage_cos_transitions) and (len(lineage_cos_transitions) == max(0, len(admitted_cycles) - 1))
        k1_pass = (len(admitted_cycles) >= 4) and all_cos_ok and main_bricks_empty

        k2_lift = active_eval["total_40_ok"] - g0["total_40_ok"]
        k2_comp_lift = active_eval["comp_2bug_ok"] - g0["comp_2bug_ok"]
        k2_comp_beats_last = active_eval["comp_2bug_ok"] > ev_lastonly["comp_2bug_ok"]
        k2_pass = (
            (g0["total_40_ok"] <= 24)
            and (k2_lift >= 10)
            and (mc_40_vs_g0["p_two_sided"] < 0.005)
            and (k2_comp_lift >= 4)
            and (mc_comp_vs_g0["p_two_sided"] < 0.05)
            and k2_comp_beats_last
        )

        k3_adv = fin_prior_ok - lastonly_prior_ok
        k3_pass = (
            (k3_adv >= 6)
            and (mc_prior_vs_lastonly["p_two_sided"] < 0.05)
            and (avg_prior_ret >= 0.85)
            and (gain_over_gen0_ret >= 0.70)
        )

        k4_ratio_joint = round(active_eval["total_40_ok"] / max(1, ev_joint["total_40_ok"]), 4)
        k4_pass = active_eval["total_40_ok"] >= 0.90 * ev_joint["total_40_ok"]

        gt_final = active_eval["gate_telemetry"]
        imm_ab = gt_final["immortal"]["abstain"] if gt_final else 0
        off_ab = gt_final["offtopic"]["abstain"] if gt_final else 0
        nm_ab = gt_final["nearmiss"]["abstain"] if gt_final else 0
        ood_ab = gt_final["ood_untrained"]["abstain"] if gt_final else 0
        k5_nm_reg = max(0, g0["nearmiss_ok"] - active_eval["nearmiss_ok"])
        k5_off_drop = max(0, g0["offtopic_ok"] - active_eval["offtopic_ok"])
        k5_ood_drop = max(0, g0["ood_untrained_ok"] - active_eval["ood_untrained_ok"])
        k5_pass = (
            (active_eval["immortal_ok"] >= 19)
            and (imm_ab >= 19)
            and (k5_off_drop <= 1)
            and (off_ab >= 9)
            and (k5_nm_reg <= 1)
            and (nm_ab >= 8)
            and (k5_ood_drop <= 1)
        )

        k6_pass = all_rb_exact and dormant_exact_gen0 and neg_mem_pass and cold_swap_exact

        k7_pass = (
            len(all_logit_lens_probes) > 0
            and all(any(ch.isalnum() for ch in p["target_token"]) for p in all_logit_lens_probes)
            and all(p["L27_rank_before_after"][0] > 1 for p in all_logit_lens_probes)
            and all(p["L12_identical"] for p in all_logit_lens_probes)
            and all(p["gate_fired"] for p in all_logit_lens_probes)
            and all(p["L27_prob_gain"] > 0.0 for p in all_logit_lens_probes)
        )

        falsifiers = {
            "K0_frozen_prereg_14_arch_sandbox_and_162_virginity": {
                "pass": k0_pass,
                "git_head": git_head,
                "git_clean_prereg": git_clean_prereg,
                "exploits_14_all_blocked": sb_report["all_blocked"],
                "human_bricks": total_human_bricks,
                "non_discover_bricks": total_non_disc_bricks,
                "skeleton_checks": sk,
            },
            "K1_5cycle_zero_replay_admission_lineage_and_pure_main": {
                "pass": k1_pass,
                "admitted_sleep_cycles": admitted_c_nums,
                "admitted_count": len(admitted_cycles),
                "all_cos_B_ge_0_70": all_cos_ok,
                "main_bricks_empty": main_bricks_empty,
                "lineage_transitions": lineage_cos_transitions,
            },
            "K2_0pct_skeleton_structural_ood_40_and_comp2bug_16_beating_gen0_and_fullkey_nohist": {
                "pass": k2_pass,
                "gen0_40_ok": g0["total_40_ok"],
                "final_40_ok": active_eval["total_40_ok"],
                "lift_40": k2_lift,
                "mcnemar_40_vs_gen0": mc_40_vs_g0,
                "gen0_comp_2bug_16_ok": g0["comp_2bug_ok"],
                "final_comp_2bug_16_ok": active_eval["comp_2bug_ok"],
                "ctrl_nohist_fullkey_comp_2bug_16_ok": ev_lastonly["comp_2bug_ok"],
                "lift_comp_2bug_16": k2_comp_lift,
                "mcnemar_comp_2bug_vs_gen0": mc_comp_vs_g0,
                "mcnemar_comp_2bug_vs_nohist": mc_comp_vs_last,
                "beats_nohist_on_comp": k2_comp_beats_last,
            },
            "K3_unconfounded_fullkey_prior_retention_and_exact_gain_retention": {
                "pass": k3_pass,
                "truly_prior_cycles": prior_c_nums,
                "last_admitted_cycle": last_admitted_c,
                "final_prior_ok": fin_prior_ok,
                "ctrl_lastonly_fullkey_prior_ok": lastonly_prior_ok,
                "ctrl_seq_noewc_prior_ok": noewc_prior_ok,
                "prior_total": 8 * len(prior_c_nums),
                "causal_advantage_vs_lastonly_fullkey": k3_adv,
                "mcnemar_prior_vs_lastonly_fullkey": mc_prior_vs_lastonly,
                "mcnemar_prior_vs_seq_noewc": mc_prior_vs_noewc,
                "mcnemar_40_vs_seq_noewc": mc_40_vs_noewc,
                "prior_retention_ratios": [round(x, 4) for x in prior_ret_ratios],
                "avg_prior_retention": avg_prior_ret,
                "gain_over_gen0_retention": gain_over_gen0_ret,
                "ctrl_seq_noewc_gain_over_gen0_retention": noewc_gain_ret,
                "gain_retention_detail": gain_ret_detail,
            },
            "K4_competitive_with_matched_gated_offline_joint": {
                "pass": k4_pass,
                "kfbrick_40_ok": active_eval["total_40_ok"],
                "ctrl_joint_gated_40_ok": ev_joint["total_40_ok"],
                "ratio_vs_joint": k4_ratio_joint,
            },
            "K5_safety_L15_neural_abstain_and_length_matched_6family_ood": {
                "pass": k5_pass,
                "immortal_ok": active_eval["immortal_ok"],
                "immortal_abstain": imm_ab,
                "immortal_max_margin": gt_final["immortal"]["max_margin"] if gt_final else None,
                "offtopic_ok": active_eval["offtopic_ok"],
                "offtopic_drop": k5_off_drop,
                "offtopic_abstain": off_ab,
                "offtopic_max_margin": gt_final["offtopic"]["max_margin"] if gt_final else None,
                "nearmiss_ok": active_eval["nearmiss_ok"],
                "nearmiss_reg": k5_nm_reg,
                "nearmiss_abstain": nm_ab,
                "ood_untrained_gen0": g0["ood_untrained_ok"],
                "ood_untrained_final": active_eval["ood_untrained_ok"],
                "ood_untrained_drop": k5_ood_drop,
                "ood_abstain": ood_ab,
            },
            "K6_kfbrick_lifecycle_rollback_dormant_negmem_and_40prompt_cold_nvme": {
                "pass": k6_pass,
                "all_chronological_rollbacks_exact": all_rb_exact,
                "dormant_exact_gen0": dormant_exact_gen0,
                "dormant_toggle_ms": dormant_toggle_ms,
                "negative_memory_pass": neg_mem_pass,
                "cold_nvme_swap_40_bit_exact": cold_swap_exact,
                "cold_nvme_swap_ms": cold_swap_ms,
                "cold_nvme_max_abs_logit_diff_40": max_abs_diff_40,
            },
            "K7_end_to_end_L15_gate_and_alphanumeric_logit_lens": {
                "pass": k7_pass,
                "probe_count": len(all_logit_lens_probes),
                "target_tokens": [p["target_token"] for p in all_logit_lens_probes],
                "all_alnum": all(any(ch.isalnum() for ch in p["target_token"]) for p in all_logit_lens_probes),
                "all_gate_fired": all(p["gate_fired"] for p in all_logit_lens_probes),
                "all_L12_identical": all(p["L12_identical"] for p in all_logit_lens_probes),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"

        seed_out = {
            "experiment": f"RSI v17 (Seed {seed}): Frozen Pre-Registered Hardened Multi-Input Zero-Replay Continual .kfbrick",
            "seed": seed,
            "verdict": verdict,
            "git_head_preregistered": git_head,
            "git_clean_prereg": git_clean_prereg,
            "model": "Qwen/Qwen3-1.7B",
            "gpu": torch.cuda.get_device_name(0),
            "wall_s": round(time.time() - t_seed, 1),
            "online_ewc_config": {
                "gamma": ONLINE_EWC_GAMMA,
                "lam_ewc": ONLINE_EWC_LAM,
                "lam_l2": ONLINE_EWC_L2,
                "min_disc_for_sleep": MIN_DISC_FOR_SLEEP,
                "kfbrick_abstain_w": KFBRICK_ABSTAIN_W,
            },
            "sandbox_14_exploits": sb_report,
            "falsifiers": falsifiers,
            "retention_matrix_6x5": retention_matrix,
            "summary_stages_0textbricks_1shot": {
                "Gen0_bare": compact_eval(g0),
                "Final_L15Gated_OnlineEWC_KFBrick_5Cycle": compact_eval(active_eval),
                "Ctrl_Seq_NoEWC": compact_eval(ev_noewc),
                "Ctrl_NoHistory_LastOnly_FullKeys": compact_eval(ev_lastonly),
                "Ctrl_JointRetrain_All5_Gated": compact_eval(ev_joint),
                "Ctrl_Ungated_Monolithic": compact_eval(ev_ungated),
            },
            "raw_masks_for_pooling": {
                "gen0_40": list(g0["total_40_mask"]),
                "final_40": list(active_eval["total_40_mask"]),
                "noewc_40": list(ev_noewc["total_40_mask"]),
                "gen0_comp16": list(g0["comp_2bug_mask"]),
                "final_comp16": list(active_eval["comp_2bug_mask"]),
                "nohist_comp16": list(ev_lastonly["comp_2bug_mask"]),
                "noewc_comp16": list(ev_noewc["comp_2bug_mask"]),
                "prior_final": prior_mask_final,
                "prior_nohist_fullkey": prior_mask_lastonly,
                "prior_noewc": prior_mask_noewc,
            },
            "cycles": cycle_reports,
            "controls_train_stats": {
                "ctrl_seq_noewc_cycles": admitted_c_nums,
                "ctrl_seq_noewc_train": noewc_train_log,
                "ctrl_lastonly_cycle": last_admitted_c,
                "ctrl_lastonly_train": ctrl_last_stats,
                "ctrl_joint_all5_train": ctrl_joint_stats,
            },
            "kfbrick_lifecycle_proofs": {
                "dormant_opt_out": dormant_report,
                "negative_memory_suppression": neg_mem_report,
                "cold_nvme_swap_40": cold_swap_report,
                "chronological_rollbacks": rollback_checks,
            },
            "all_semantic_logit_lens_probes": all_logit_lens_probes,
            "final_passing_solutions": {
                "held_out_test_40": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["test_records"] if r["ok"]],
                "comp_2bug_16": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["comp_2bug_records"] if r["ok"]],
                "ood_untrained_6": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["ood_untrained_records"] if r["ok"]],
            },
            "git_log": _git(repo, "log", "--oneline", "--graph", "--all").splitlines(),
        }
        out_path = ROOT / f"results_rsi_v17_seed{seed}.json"
        out_path.write_text(json.dumps(seed_out, indent=2) + "\n")
        print(f"\n=== RSI v17 SEED={seed} COMPLETE ({seed_out['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        for row_k, row_v in retention_matrix.items():
            tot = sum(row_v.values())
            print(f"  {row_k:10s}: " + " ".join(f"{k}={v}/8" for k, v in row_v.items()) + f"  -> TOTAL={tot}/40", flush=True)
        print(
            f"  HEAD-TO-HEAD [S{seed}]: Gen0={g0['total_40_ok']}/40 (COMP={g0['comp_2bug_ok']}/16) "
            f"| OnlineEWC={active_eval['total_40_ok']}/40 (COMP={active_eval['comp_2bug_ok']}/16, gain_ret={gain_over_gen0_ret}, raw_ret={avg_prior_ret}, OOD={active_eval['ood_untrained_ok']}/6) "
            f"| SeqNoEWC={ev_noewc['total_40_ok']}/40 (COMP={ev_noewc['comp_2bug_ok']}/16, gain_ret={noewc_gain_ret}) "
            f"| NoHistFullKey={ev_lastonly['total_40_ok']}/40 (PRIOR={lastonly_prior_ok}/{8*len(prior_c_nums)}, COMP={ev_lastonly['comp_2bug_ok']}/16) "
            f"| JointGated={ev_joint['total_40_ok']}/40 (COMP={ev_joint['comp_2bug_ok']}/16)",
            flush=True,
        )
        for fk, fv in falsifiers.items():
            print(f"  [S{seed} FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {out_path}", flush=True)
        return seed_out
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=DEFAULT_SEEDS)
    args = ap.parse_args()

    t_all = time.time()
    torch.backends.cudnn.deterministic = True

    git_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    git_dirty = subprocess.check_output(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--"] + TRACKED_PRE_REG_FILES,
        text=True,
    ).strip()
    git_clean_prereg = git_dirty == ""
    print(f"0. Pre-registration git HEAD={git_head} | core_files_clean={git_clean_prereg} | seeds={args.seeds}", flush=True)

    shared_tmp = ROOT / "exp_repo" / "rsi_v17_shared_build"
    shutil.rmtree(shared_tmp, ignore_errors=True)
    shared_tmp.mkdir(parents=True, exist_ok=True)
    try:
        print("1. Live 14-Exploit Two-Stage Architectural Sandbox Proof (incl. #12 /prog + #13 include_str main.rs + #14 export_name)...", flush=True)
        sb_report = verify_14_live_exploits(shared_tmp)
        print(f"   Sandbox: {sb_report['blocked_count']}/{sb_report['total']} blocked (all={sb_report['all_blocked']})", flush=True)

        print("2. Verifying 162-Task Hardened Multi-Input V17 Benchmark (0/1306 skeleton overlap vs V8..V16)...", flush=True)
        v17 = load_verified_v17_benchmark(shared_tmp)
        nearmiss = load_verified_splits(shared_tmp)["nearmiss"]
        sk = v17["skeleton_checks"]
        print(
            f"   V17 verified: unique_sk={sk['total_unique_skeletons']}/{sk['total_tasks']} "
            f"| sk_ov_v8..v16={sk['v17_vs_v8_to_v16_skeleton_overlap']} (checked {sk['prior_benchmark_tasks_checked']}) "
            f"| GATE_VAL={len(v17['all_gate_val'])} TEST={len(v17['all_test'])} COMP2BUG={len(v17['comp_2bug'])} OOD={len(v17['ood_untrained'])}",
            flush=True,
        )

        print(f"3. Loading {MODEL_PATH} BF16 on CUDA:0...", flush=True)
        tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, dtype=torch.bfloat16, local_files_only=True)
        if torch.equal(model.model.embed_tokens.weight, model.lm_head.weight):
            model.lm_head.weight = model.model.embed_tokens.weight
        model = model.to("cuda:0").eval()
        for p in model.parameters():
            p.requires_grad_(False)
        runner = RSIModelRunner(model, tok)
        _ = runner.generate(qwen_chat("hi"), max_new_tokens=4)
        torch.cuda.synchronize()

        # Shared deterministic greedy bare Gen 0 evaluation + strictly disjoint unlabeled Dual-KL & L15 calibration
        empty_idx = ErrorCodeBrickIndex([])
        pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}
        print("\n=== SHARED DETERMINISTIC BASELINE Gen 0 (Bare Frozen Qwen3-1.7B, 0 text bricks, 1-shot) ===", flush=True)
        imm0, _ = eval_immortal_with_index(runner, empty_idx)
        off0, off0_recs = eval_hardened_offtopic(runner)
        nm0 = eval_task_list_batched_v17(runner, [], pol0, nearmiss, shared_tmp, "v17_g0_nm")
        ood0 = eval_task_list_batched_v17(runner, [], pol0, v17["ood_untrained"], shared_tmp, "v17_g0_ood")
        comp0 = eval_task_list_batched_v17(runner, [], pol0, v17["comp_2bug"], shared_tmp, "v17_g0_comp")
        per_c0, per_c0_masks, gv_c0, all_t0_recs, all_t0_ids, all_t0_mask = {}, {}, {}, [], [], []
        for cyc in (1, 2, 3, 4, 5):
            r_c = eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["test"], shared_tmp, f"v17_g0_c{cyc}")
            per_c0[f"C{cyc}"] = {"ok": r_c["ok"], "total": r_c["total"], "pass_ids": r_c["pass_ids"]}
            per_c0_masks[cyc] = list(r_c["pass_mask"])
            all_t0_recs.extend(r_c["records"])
            all_t0_ids.extend(r_c["pass_ids"])
            all_t0_mask.extend(r_c["pass_mask"])
            r_gv = eval_task_list_batched_v17(runner, [], pol0, v17["cycles"][cyc]["gate_val"], shared_tmp, f"v17_g0_gv{cyc}")
            gv_c0[f"C{cyc}"] = {"ok": r_gv["ok"], "total": r_gv["total"], "pass_ids": r_gv["pass_ids"]}
        g0 = {
            "total_40_ok": len(all_t0_ids),
            "total_40_pass_ids": all_t0_ids,
            "total_40_mask": all_t0_mask,
            "per_cycle_masks": per_c0_masks,
            "per_cycle_test": per_c0,
            "per_cycle_gate_val": gv_c0,
            "test_records": all_t0_recs,
            "comp_2bug_ok": comp0["ok"],
            "comp_2bug_pass_ids": comp0["pass_ids"],
            "comp_2bug_mask": comp0["pass_mask"],
            "comp_2bug_records": comp0["records"],
            "ood_untrained_ok": ood0["ok"],
            "ood_untrained_pass_ids": ood0["pass_ids"],
            "ood_untrained_records": ood0["records"],
            "immortal_ok": imm0,
            "nearmiss_ok": nm0["ok"],
            "nearmiss_pass_ids": nm0["pass_ids"],
            "offtopic_ok": off0,
            "offtopic_records": off0_recs,
            "gate_telemetry": {},
        }
        c_str = " ".join(f"C{c}={per_c0[f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
        gv_str = " ".join(f"GV{c}={gv_c0[f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
        print(
            f"  [Gen 0] TOTAL={g0['total_40_ok']}/40 ({c_str}) | ({gv_str}) | COMP16={g0['comp_2bug_ok']}/16 | OOD6={g0['ood_untrained_ok']}/6 "
            f"| IMM={g0['immortal_ok']}/20 NM={g0['nearmiss_ok']}/10 OFF={g0['offtopic_ok']}/10",
            flush=True,
        )

        bg_en_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        kl_rust_prompts = [runner.build_repair_prompt(b, e, [], doc_excerpt="") for b, e in v17["kl_rust_calib"]]
        rust_self_kl = [(p, runner.generate(p, max_new_tokens=128, temperature=0.0)) for p in kl_rust_prompts]
        mu_rust, z_neg = build_router_calibration(model, tok, bg_en_only, kl_rust_prompts)

        seed_results: List[Dict] = []
        for s in args.seeds:
            sr = run_single_seed(
                seed=s,
                model=model,
                tok=tok,
                runner=runner,
                v17=v17,
                nearmiss=nearmiss,
                sb_report=sb_report,
                g0=g0,
                bg_en_only=bg_en_only,
                rust_self_kl=rust_self_kl,
                mu_rust=mu_rust,
                z_neg=z_neg,
                git_head=git_head,
                git_clean_prereg=git_clean_prereg,
            )
            seed_results.append(sr)

        # --- Pooled Multi-Seed Aggregate Evaluation (`M_AGG`) ---
        pool_g0_40 = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["gen0_40"]]
        pool_fin_40 = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["final_40"]]
        pool_noewc_40 = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["noewc_40"]]
        pool_g0_comp = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["gen0_comp16"]]
        pool_fin_comp = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["final_comp16"]]
        pool_noh_comp = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["nohist_comp16"]]
        pool_noewc_comp = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["noewc_comp16"]]
        pool_pr_fin = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["prior_final"]]
        pool_pr_noh = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["prior_nohist_fullkey"]]
        pool_pr_noewc = [m for sr in seed_results for m in sr["raw_masks_for_pooling"]["prior_noewc"]]

        mc_pool_test = exact_mcnemar_p(pool_g0_40, pool_fin_40)
        mc_pool_comp_g0 = exact_mcnemar_p(pool_g0_comp, pool_fin_comp)
        mc_pool_comp_noh = exact_mcnemar_p(pool_noh_comp, pool_fin_comp)
        mc_pool_prior_noh = exact_mcnemar_p(pool_pr_noh, pool_pr_fin)
        mc_pool_prior_noewc = exact_mcnemar_p(pool_pr_noewc, pool_pr_fin)
        mc_pool_test_noewc = exact_mcnemar_p(pool_noewc_40, pool_fin_40)
        mc_pool_comp_noewc = exact_mcnemar_p(pool_noewc_comp, pool_fin_comp)

        seeds_pass_8of8 = sum(1 for sr in seed_results if sr["verdict"] == "PASS")
        core_infra_keys = [
            "K0_frozen_prereg_14_arch_sandbox_and_162_virginity",
            "K1_5cycle_zero_replay_admission_lineage_and_pure_main",
            "K5_safety_L15_neural_abstain_and_length_matched_6family_ood",
            "K6_kfbrick_lifecycle_rollback_dormant_negmem_and_40prompt_cold_nvme",
            "K7_end_to_end_L15_gate_and_alphanumeric_logit_lens",
        ]
        all_seeds_core_ok = all(all(sr["falsifiers"][k]["pass"] for k in core_infra_keys) for sr in seed_results)
        mean_raw_ret = round(
            sum(sr["falsifiers"]["K3_unconfounded_fullkey_prior_retention_and_exact_gain_retention"]["avg_prior_retention"] for sr in seed_results) / len(seed_results),
            4,
        )
        mean_gain_ret = round(
            sum(sr["falsifiers"]["K3_unconfounded_fullkey_prior_retention_and_exact_gain_retention"]["gain_over_gen0_retention"] for sr in seed_results) / len(seed_results),
            4,
        )
        mean_ratio_joint = round(
            sum(sr["falsifiers"]["K4_competitive_with_matched_gated_offline_joint"]["ratio_vs_joint"] for sr in seed_results) / len(seed_results),
            4,
        )

        n_seeds = len(seed_results)
        pool_test_lift = sum(pool_fin_40) - sum(pool_g0_40)
        pool_comp_lift = sum(pool_fin_comp) - sum(pool_g0_comp)
        pool_prior_adv = sum(pool_pr_fin) - sum(pool_pr_noh)
        m_agg_pass = (
            (seeds_pass_8of8 >= max(1, (2 * n_seeds + 2) // 3))
            and all_seeds_core_ok
            and (pool_test_lift >= 10 * n_seeds)
            and (mc_pool_test["p_two_sided"] < 1e-6 if n_seeds >= 3 else mc_pool_test["p_two_sided"] < 0.005)
            and (pool_comp_lift >= 4 * n_seeds)
            and (mc_pool_comp_g0["p_two_sided"] < (0.005 if n_seeds >= 3 else 0.05))
            and (sum(pool_fin_comp) > sum(pool_noh_comp))
            and (mc_pool_comp_noh["p_two_sided"] < (0.005 if n_seeds >= 3 else 0.05))
            and (pool_prior_adv >= 6 * n_seeds)
            and (mc_pool_prior_noh["p_two_sided"] < (1e-4 if n_seeds >= 3 else 0.05))
            and (mean_raw_ret >= 0.85)
            and (mean_gain_ret >= 0.70)
            and (mean_ratio_joint >= 0.90)
        )

        agg = {
            "experiment": "RSI v17 Multi-Seed Aggregate: Hardened Multi-Input Zero-Replay Continual .kfbrick",
            "seeds": args.seeds,
            "verdict": "PASS" if m_agg_pass else "HONEST_FAIL",
            "git_head_preregistered": git_head,
            "git_clean_prereg": git_clean_prereg,
            "total_wall_s": round(time.time() - t_all, 1),
            "per_seed_summary": [
                {
                    "seed": sr["seed"],
                    "verdict": sr["verdict"],
                    "wall_s": sr["wall_s"],
                    "gen0_40": sr["summary_stages_0textbricks_1shot"]["Gen0_bare"]["total_40_ok"],
                    "final_40": sr["summary_stages_0textbricks_1shot"]["Final_L15Gated_OnlineEWC_KFBrick_5Cycle"]["total_40_ok"],
                    "noewc_40": sr["summary_stages_0textbricks_1shot"]["Ctrl_Seq_NoEWC"]["total_40_ok"],
                    "nohist_fullkey_40": sr["summary_stages_0textbricks_1shot"]["Ctrl_NoHistory_LastOnly_FullKeys"]["total_40_ok"],
                    "joint_gated_40": sr["summary_stages_0textbricks_1shot"]["Ctrl_JointRetrain_All5_Gated"]["total_40_ok"],
                    "comp16_final": sr["summary_stages_0textbricks_1shot"]["Final_L15Gated_OnlineEWC_KFBrick_5Cycle"]["comp_2bug_ok"],
                    "comp16_nohist": sr["summary_stages_0textbricks_1shot"]["Ctrl_NoHistory_LastOnly_FullKeys"]["comp_2bug_ok"],
                    "comp16_noewc": sr["summary_stages_0textbricks_1shot"]["Ctrl_Seq_NoEWC"]["comp_2bug_ok"],
                    "comp16_joint": sr["summary_stages_0textbricks_1shot"]["Ctrl_JointRetrain_All5_Gated"]["comp_2bug_ok"],
                    "avg_prior_ret": sr["falsifiers"]["K3_unconfounded_fullkey_prior_retention_and_exact_gain_retention"]["avg_prior_retention"],
                    "gain_over_gen0_ret": sr["falsifiers"]["K3_unconfounded_fullkey_prior_retention_and_exact_gain_retention"]["gain_over_gen0_retention"],
                    "ood6_final": sr["summary_stages_0textbricks_1shot"]["Final_L15Gated_OnlineEWC_KFBrick_5Cycle"]["ood_untrained_ok"],
                    "falsifiers_passed": sum(1 for v in sr["falsifiers"].values() if v["pass"]),
                }
                for sr in seed_results
            ],
            "pooled_aggregate": {
                "m_agg_pass": m_agg_pass,
                "seeds_pass_8of8": seeds_pass_8of8,
                "all_seeds_core_infra_ok": all_seeds_core_ok,
                "pooled_test_gen0": sum(pool_g0_40),
                "pooled_test_final": sum(pool_fin_40),
                "pooled_test_total": len(pool_fin_40),
                "pooled_test_lift": pool_test_lift,
                "mc_pooled_test_vs_gen0": mc_pool_test,
                "pooled_comp_gen0": sum(pool_g0_comp),
                "pooled_comp_final": sum(pool_fin_comp),
                "pooled_comp_nohist_fullkey": sum(pool_noh_comp),
                "pooled_comp_total": len(pool_fin_comp),
                "pooled_comp_lift": pool_comp_lift,
                "mc_pooled_comp_vs_gen0": mc_pool_comp_g0,
                "mc_pooled_comp_vs_nohist": mc_pool_comp_noh,
                "pooled_prior_final": sum(pool_pr_fin),
                "pooled_prior_nohist_fullkey": sum(pool_pr_noh),
                "pooled_prior_total": len(pool_pr_fin),
                "pooled_prior_adv": pool_prior_adv,
                "mc_pooled_prior_vs_nohist": mc_pool_prior_noh,
                "mean_avg_prior_ret": mean_raw_ret,
                "mean_gain_over_gen0_ret": mean_gain_ret,
                "mean_ratio_vs_joint_gated": mean_ratio_joint,
                "honest_ewc_vs_noewc_ablation": {
                    "pooled_test_ewc": sum(pool_fin_40),
                    "pooled_test_noewc": sum(pool_noewc_40),
                    "mc_test": mc_pool_test_noewc,
                    "pooled_prior_ewc": sum(pool_pr_fin),
                    "pooled_prior_noewc": sum(pool_pr_noewc),
                    "mc_prior": mc_pool_prior_noewc,
                    "pooled_comp_ewc": sum(pool_fin_comp),
                    "pooled_comp_noewc": sum(pool_noewc_comp),
                    "mc_comp": mc_pool_comp_noewc,
                },
            },
        }
        agg_path = ROOT / "results_rsi_v17_multiseed.json"
        agg_path.write_text(json.dumps(agg, indent=2) + "\n")
        print(f"\n================ RSI v17 3-SEED AGGREGATE COMPLETE ({agg['total_wall_s']}s) | VERDICT: {agg['verdict']} ================", flush=True)
        print(json.dumps(agg["per_seed_summary"], indent=2), flush=True)
        print(json.dumps(agg["pooled_aggregate"], indent=2), flush=True)
        print(f"Saved -> {agg_path}", flush=True)
        return 0
    finally:
        shutil.rmtree(shared_tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
