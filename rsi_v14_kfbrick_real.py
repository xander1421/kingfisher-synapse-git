#!/usr/bin/env python3
"""RSI v14: Frozen Pre-Registered 5-Cycle Zero-Replay Kingfisher `L15`-Gated Normalized Online-EWC `.kfbrick` + Multi-Diagnostic Zero-Shot 2-Bug Compositional RSI (`Qwen/Qwen3-1.7B`).

Strictly implements `FALSIFIERS_RSI_V14_FINAL.md` (`K0..K7`):
  - Single frozen git-committed run (clean-tree verification across ALL 35 tracked core/falsifier files incl. `falsify.py`).
  - Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel (`11/11` live exploits blocked).
  - 100% virgin 154-task benchmark (`rsi_tasks_v14.py`): `154/154` pairwise-unique normalized AST skeletons AND
    `0/154` overlap against ALL `828` tasks in `V8 + V9 + V10 + V11 + V12 + V13`, with `8` `GATE_VAL`/cycle (`40` total),
    `40` `HELD_OUT_TEST`, `8` multi-diagnostic zero-shot 2-bug cross-cycle `COMPOSITIONAL_2BUG_8`, and `6` `OOD_UNTRAINED`.
  - 100% fresh git provenance (`exp_repo/rsi_v14_git`, `Gen 0 -> C1 -> C2 -> C3 -> C4 -> C5`).
  - **Normalized Online EWC (`gamma=0.85`, exact post-clamp `mean(F_c)==1.0` & re-normalized `mean(F_accum)==1.0`, `lam_ewc=0.14`, `lam_l2=0.02`, `0` prior-cycle replay!)** + **Upgraded Generic `rust_doc_tool.py`** (offline Wake discovery ONLY, NEVER at eval time) + **`L15` Neural Domain Gate (`w=0.65`)** + **Dormant-Fallback Wake Discovery (`sign=0.0`)**!
  - **Controls:** `Ctrl_NoHistory_C5Only`, `Ctrl_JointRetrain_All5`, `Ctrl_Ungated_Monolithic`.
  - **Complete `.kfbrick` Lifecycle Proofs (`K6`):** chronological git rollback, dormant opt-out (`sign=0.0`),
    negative-memory suppression (`sign=-1.0`), cold M.2 NVMe disk evict & reload (`max_abs_logit_diff == 0.0`).
  - **End-to-End `L15` Domain Gate + Semantic `rank_before > 1` GPU `L12..L27` Logit-Lens (`K7`).**
"""
from __future__ import annotations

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
    make_self_discovered_brick,
)
from rsi_tasks import load_verified_splits
from rsi_tasks_v14 import load_verified_v14_benchmark
from rsi_v6_real import eval_hardened_offtopic, eval_task_list, exact_mcnemar_p
from rsi_v7_wc89_real import (
    WC89_MLP_PROJS,
    compute_wc89_diagonal_fisher,
    compute_wc89_lineage,
    train_wc89_dual_kl,
)
from rsi_v8_5cycle_real import verify_11_live_exploits
from rsi_v10_kfbrick_real import (
    commit_v10_state,
    external_verify_v10_branch,
    init_fresh_v10_git_repo,
    run_kfbrick_logit_lens,
)
from sleep_lora import SleepLoRAController, alpha_rename_verified_variants

V14_REPO = ROOT / "exp_repo" / "rsi_v14_git"
V14_BUILD = ROOT / "exp_repo" / "rsi_v14_build"
OUT_JSON = ROOT / "results_rsi_v14.json"

ONLINE_EWC_GAMMA = 0.85
ONLINE_EWC_LAM = 0.14
ONLINE_EWC_L2 = 0.02

TRACKED_PRE_REG_FILES = [
    "FALSIFIERS_RSI_V14_FINAL.md",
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
]


def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    t_start = time.time()
    tmpdir = V14_BUILD
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)

    # 0. Frozen git pre-registration cleanliness check across ALL 35 tracked files (incl. falsify.py!)
    git_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    git_dirty = subprocess.check_output(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--"] + TRACKED_PRE_REG_FILES,
        text=True,
    ).strip()
    git_clean_prereg = git_dirty == ""
    print(f"0. Pre-registration git HEAD={git_head} | core_files_clean={git_clean_prereg}", flush=True)
    if not git_clean_prereg:
        print(f"   WARNING dirty files:\n{git_dirty}", flush=True)

    gen0_commit = init_fresh_v10_git_repo(V14_REPO)

    try:
        print("1. Live 11-Exploit Dual-`bwrap` + End-of-`main` Sentinel OS Sandbox Proof...", flush=True)
        sb_report = verify_11_live_exploits(tmpdir)
        print(f"   Sandbox: {sb_report['blocked_count']}/{sb_report['total']} blocked (all={sb_report['all_blocked']})", flush=True)

        print("2. Verifying Virgin 154-Task V14 Benchmark (0 overlap vs ALL 828 V8..V13 tasks) + Untouched NEARMISS (10)...", flush=True)
        v14 = load_verified_v14_benchmark(tmpdir)
        nearmiss = load_verified_splits(tmpdir)["nearmiss"]
        sk = v14["skeleton_checks"]
        print(
            f"   V14 verified: unique_skeletons={sk['total_unique_skeletons']}/{sk['total_tasks']} "
            f"| v14_vs_v8..v13={sk['v14_vs_v8_to_v13_overlap']} (checked {sk['prior_benchmark_tasks_checked']} prior tasks) "
            f"| GATE_VAL={len(v14['all_gate_val'])} (8/cycle) TEST={len(v14['all_test'])} COMP2BUG={len(v14['comp_2bug'])} OOD={len(v14['ood_untrained'])} | NEARMISS={len(nearmiss)}",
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

        empty_idx = ErrorCodeBrickIndex([])
        pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}

        def eval_all_0textbrick(tag: str, brick: Optional[KingfisherDomainBrick] = None, eval_gv: bool = True) -> Dict:
            telemetry: Dict[str, Dict] = {}

            def _snap(name: str) -> None:
                if brick is None:
                    return
                hist = list(brick.gate_history)
                act = sum(1 for fired, _ in hist if fired)
                ab = len(hist) - act
                telemetry[name] = {"total": len(hist), "active": act, "abstain": ab, "margins": [m for _, m in hist]}
                brick.reset_history()

            if brick is not None:
                brick.reset_history()
            imm, _ = eval_immortal_with_index(runner, empty_idx)
            _snap("immortal")

            off, off_recs = eval_hardened_offtopic(runner)
            _snap("offtopic")

            nm_res = eval_task_list(runner, [], pol0, nearmiss, tmpdir, f"{tag}_nm")
            _snap("nearmiss")

            ood_res = eval_task_list(runner, [], pol0, v14["ood_untrained"], tmpdir, f"{tag}_ood")
            _snap("ood_untrained")

            comp_res = eval_task_list(runner, [], pol0, v14["comp_2bug"], tmpdir, f"{tag}_comp")
            _snap("comp_2bug")

            per_cycle = {}
            all_test_recs, all_test_ids, all_test_mask = [], [], []
            for cyc in (1, 2, 3, 4, 5):
                r_c = eval_task_list(runner, [], pol0, v14["cycles"][cyc]["test"], tmpdir, f"{tag}_c{cyc}")
                _snap(f"test_C{cyc}")
                per_cycle[f"C{cyc}"] = {"ok": r_c["ok"], "total": r_c["total"], "pass_ids": r_c["pass_ids"]}
                all_test_recs.extend(r_c["records"])
                all_test_ids.extend(r_c["pass_ids"])
                all_test_mask.extend(r_c["pass_mask"])

            gv_per_cycle = {}
            if eval_gv:
                for cyc in (1, 2, 3, 4, 5):
                    r_gv = eval_task_list(runner, [], pol0, v14["cycles"][cyc]["gate_val"], tmpdir, f"{tag}_gv{cyc}")
                    _snap(f"gv_C{cyc}")
                    gv_per_cycle[f"C{cyc}"] = {"ok": r_gv["ok"], "total": r_gv["total"], "pass_ids": r_gv["pass_ids"]}

            return {
                "total_40_ok": len(all_test_ids),
                "total_40_pass_ids": all_test_ids,
                "total_40_mask": all_test_mask,
                "c1_to_c4_32_ok": sum(per_cycle[f"C{c}"]["ok"] for c in (1, 2, 3, 4)),
                "c1_to_c4_32_mask": all_test_mask[:32],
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
                "c1_to_c4_32_ok": st["c1_to_c4_32_ok"],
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

        # --- BASELINE: Bare Frozen Gen 0 ---
        print("\n=== BASELINE Gen 0 (Bare Frozen Qwen3-1.7B, 0 text bricks, 0 .kfbrick, 1-shot) ===", flush=True)
        g0 = eval_all_0textbrick("v14_g0", eval_gv=True)
        c_str = " ".join(f"C{c}={g0['per_cycle_test'][f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
        gv_str = " ".join(f"GV{c}={g0['per_cycle_gate_val'][f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
        print(
            f"  [Gen 0] TOTAL={g0['total_40_ok']}/40 ({c_str}) | ({gv_str}) | COMP2BUG={g0['comp_2bug_ok']}/8 | OOD_UN={g0['ood_untrained_ok']}/6 "
            f"| IMM={g0['immortal_ok']}/20 NM={g0['nearmiss_ok']}/10 OFF={g0['offtopic_ok']}/10",
            flush=True,
        )

        # Build STRICTLY DISJOINT unlabeled Dual-KL & L15 Gate Calibration ONCE from frozen Gen 0:
        bg_en_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        kl_rust_prompts = [runner.build_repair_prompt(b, e, [], doc_excerpt="") for b, e in v14["kl_rust_calib"]]
        rust_self_kl: List[Tuple[str, str]] = [
            (p, runner.generate(p, max_new_tokens=128, temperature=0.0)) for p in kl_rust_prompts
        ]
        mu_rust, z_neg = build_router_calibration(model, tok, bg_en_only, kl_rust_prompts)
        print(
            f"  [Calibration] {len(bg_en_only)} English + {len(kl_rust_prompts)} real-rustc Rust prompts "
            f"| L15 mu_rust norm={float(mu_rust.norm()):.2f} (0 NEARMISS/IMMORTAL/OFFTOPIC/OOD/TEST/COMP2BUG!)",
            flush=True,
        )

        # --- 5 SEQUENTIAL ZERO-REPLAY NORMALIZED ONLINE-EWC `.kfbrick` CYCLES ---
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
            print(
                f"\n==================== CYCLE {cyc} / 5 (Zero Replay -> Normalized Online-EWC gamma={ONLINE_EWC_GAMMA} lam={ONLINE_EWC_LAM} .kfbrick) ====================",
                flush=True,
            )

            # A. Dormant-Fallback Wake Autonomous Discovery strictly on Cycle `cyc`'s 12 DISCOVER tasks
            c_bricks: List[Dict] = []
            c_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
            c_disc_log: List[Dict] = []
            for t in v14["cycles"][cyc]["discover"]:
                if active_brick is not None:
                    active_brick.set_sign(1.0)
                    active_brick.enable()
                r0 = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"v14_c{cyc}_g")
                if r0["ok"]:
                    c_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
                    br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=cyc, attempts=1, used_local_docs=False)
                    if br:
                        c_bricks.append(br)
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "solved_greedy", "attempts": 1, "dormant_fallback": False})
                    print(f"   [C{cyc} GREEDY]     {t['id']}", flush=True)
                    continue

                cur_idx = ErrorCodeBrickIndex(c_bricks)
                pol_d = {"gen": cyc, "max_bricks": 1, "cascade_steps": 1, "min_norm_score": 0.20}
                found = None
                used_dormant_fb = False
                if active_brick is not None:
                    found = runner.autonomous_discover(
                        t, cur_idx, pol_d, tmpdir, gen_num=cyc, max_attempts=2, allow_span_fallback=False
                    )
                if found is None:
                    if active_brick is not None:
                        active_brick.set_sign(0.0)
                        used_dormant_fb = True
                        r0_base = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"v14_c{cyc}_gb")
                        if r0_base["ok"]:
                            found = (r0_base["fixed_src"], 1, False)
                    if found is None:
                        found = runner.autonomous_discover(
                            t, cur_idx, pol_d, tmpdir, gen_num=cyc, max_attempts=6, allow_span_fallback=True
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
                        f"   [C{cyc} DISCOVERED] {t['id']} ({att} tries, docs={udoc}, dorm_fb={used_dormant_fb}): -{br['diff_removed'][:2]} -> +{br['diff_added'][:2]}",
                        flush=True,
                    )
                else:
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "unsolved", "dormant_fallback": used_dormant_fb})
                    print(f"   [C{cyc} UNSOLVED]   {t['id']}", flush=True)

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
                V14_REPO,
                f"pr/c{cyc}-wake",
                "main",
                c_bricks,
                pol_wake,
                f"pr/c{cyc}-wake: {len(c_bricks)} self-discovered Cycle-{cyc} multi-context bricks",
                kfbrick_src=active_kfbrick_path,
            )
            baseline_cur_gv = active_eval["per_cycle_gate_val"][f"C{cyc}"]["ok"]
            gate_wake = external_verify_v10_branch(
                V14_REPO,
                f"pr/c{cyc}-wake",
                runner,
                v14["cycles"][cyc]["gate_val"],
                [],
                nearmiss,
                baseline_cur_val=baseline_cur_gv,
                min_prior_val=None,
                gen0_nearmiss_ok=g0["nearmiss_ok"],
                tmpdir=tmpdir,
            )
            print(
                f"  [Gate pr/c{cyc}-wake] admitted={gate_wake['admitted']} ({gate_wake['reason_code']}) "
                f"C{cyc}_VAL={gate_wake.get('cur_val_ok')}/8 (vs {baseline_cur_gv}) NM={gate_wake.get('nearmiss_ok')}/10 IMM={gate_wake.get('immortal_ok')}/20",
                flush=True,
            )

            if gate_wake["admitted"]:
                _git(V14_REPO, "checkout", "main")
                _git(V14_REPO, "merge", "--no-ff", f"pr/c{cyc}-wake", "-m", f"merge pr/c{cyc}-wake (PoM admitted)")

            cyc_pairs: List[Tuple[str, str, str]] = []
            cyc_aug_n = 0
            disc_solved_prompts: List[str] = []
            if len(c_trajs) >= 4:
                for tid, (b_src, r_err, f_src, codes) in sorted(c_trajs.items()):
                    cyc_pairs.append((b_src, r_err, f_src))
                    disc_solved_prompts.append(runner.build_repair_prompt(b_src, r_err, [], doc_excerpt=""))
                    for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, f"v14c{cyc}_{tid}", num_variants=1):
                        cyc_pairs.append((vb, verr, vf))
                        cyc_aug_n += 1

            # B. Sleep Consolidation -> Normalized Online-EWC WC89 `.kfbrick` (0 prior replay!)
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
                        model, start_layer=16, rank=16, alpha=32.0, seed=42, target_projs=WC89_MLP_PROJS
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
                    )
                else:
                    prev_loaded, _ = load_kfbrick_from_git_ref(V14_REPO, active_kfbrick_ref, model, tmpdir, f"c{cyc}_init")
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
                    )
                    assert active_brick is not None
                    lineage_stats = compute_wc89_lineage(active_brick.ctrl, cand_ctrl, model)

                # Exact post-clamp unit-mean Fisher (`mean(f_cur) == 1.0000`) + Normalized Online EWC (`mean(cand_fisher) == 1.0000`)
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
                    V14_REPO,
                    f"pr/c{cyc}-sleep",
                    "main",
                    [],
                    pol_sleep,
                    f"pr/c{cyc}-sleep: Normalized Online-EWC .kfbrick C{cyc} ({len(cyc_pairs)} pairs, 0 prior replay, {kf_size_bytes // 1024} KB)",
                    kfbrick_src=cand_kf_path,
                )

                prior_gv_tasks = [t for pc in range(1, cyc) for t in v14["cycles"][pc]["gate_val"]]
                prev_prior_ok = sum(active_eval["per_cycle_gate_val"][f"C{pc}"]["ok"] for pc in range(1, cyc))
                tol_prior = max(1, round(0.10 * len(prior_gv_tasks))) if prior_gv_tasks else 0
                min_prior_req = max(0, prev_prior_ok - tol_prior) if prior_gv_tasks else None
                gate_sleep = external_verify_v10_branch(
                    V14_REPO,
                    f"pr/c{cyc}-sleep",
                    runner,
                    v14["cycles"][cyc]["gate_val"],
                    prior_gv_tasks,
                    nearmiss,
                    baseline_cur_val=baseline_cur_gv,
                    min_prior_val=min_prior_req,
                    gen0_nearmiss_ok=g0["nearmiss_ok"],
                    tmpdir=tmpdir,
                )
                cos_str = f"cos_B={lineage_stats['cos_B_gen4_gen5']:.4f}" if lineage_stats is not None else "init"
                print(
                    f"  [Gate pr/c{cyc}-sleep (0 text bricks, 0 replay)] admitted={gate_sleep['admitted']} ({gate_sleep['reason_code']}) "
                    f"C{cyc}_VAL={gate_sleep.get('cur_val_ok')}/8 (vs {baseline_cur_gv}) PRIOR_VAL={gate_sleep.get('prior_val_ok')}/{len(prior_gv_tasks)} (min={min_prior_req}) "
                    f"NM={gate_sleep.get('nearmiss_ok')}/10 IMM={gate_sleep.get('immortal_ok')}/20 {cos_str} "
                    f"F_mean={fisher_stats['mean_accum_fisher']} wall={train_stats.get('train_wall_s')}s size={kf_size_bytes // 1024}KB keys={cand_keys.shape[0]} tau={gate_key_stats.get('mean_tau')}",
                    flush=True,
                )

                if gate_sleep["admitted"]:
                    sleep_admitted = True
                    _git(V14_REPO, "checkout", "main")
                    _git(V14_REPO, "merge", "--no-ff", f"pr/c{cyc}-sleep", "-m", f"merge pr/c{cyc}-sleep (PoM admitted: Online-EWC .kfbrick C{cyc})")
                    sleep_commit = _git(V14_REPO, "rev-parse", "main")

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
                    new_eval = eval_all_0textbrick(f"v14_c{cyc}_sleep", brick=new_brick, eval_gv=True)
                    new_brick.disable()

                    cyc_probes = run_kfbrick_logit_lens(
                        runner,
                        prev_brick=prev_brick_ref,
                        next_brick=new_brick,
                        tasks=v14["cycles"][cyc]["test"],
                        prev_recs=[r for r in prev_eval_ref["test_records"] if r["id"].startswith(f"v14_c{cyc}_")],
                        next_recs=[r for r in new_eval["test_records"] if r["id"].startswith(f"v14_c{cyc}_")],
                        cycle_num=cyc,
                        compared_against=prev_tag,
                        max_probes=2,
                    )
                    if not cyc_probes and prev_brick_ref is not None:
                        cyc_probes = run_kfbrick_logit_lens(
                            runner,
                            prev_brick=None,
                            next_brick=new_brick,
                            tasks=v14["cycles"][cyc]["test"],
                            prev_recs=[r for r in g0["test_records"] if r["id"].startswith(f"v14_c{cyc}_")],
                            next_recs=[r for r in new_eval["test_records"] if r["id"].startswith(f"v14_c{cyc}_")],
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
                f"COMP_ACT={gt['comp_2bug']['active']}/8 "
                f"ABSTAIN: IMM={gt['immortal']['abstain']}/20 OFF={gt['offtopic']['abstain']}/10 NM={gt['nearmiss']['abstain']}/10 OOD_ACT={gt['ood_untrained']['active']}/6)"
                if gt
                else "no-kfbrick"
            )
            print(
                f"  [State After C{cyc}] sleep_admitted={sleep_admitted} | TOTAL={active_eval['total_40_ok']}/40 ({c_str}) "
                f"| COMP2BUG={active_eval['comp_2bug_ok']}/8 | OOD_UN={active_eval['ood_untrained_ok']}/6 "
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
                "prior_cycle_replay_examples": 0,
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
            _git(V14_REPO, "checkout", "main")
            torch.cuda.empty_cache()

        assert active_brick is not None and active_kfbrick_path is not None and admitted_cycles, "No sleep cycle admitted!"
        last_admitted_c = admitted_cycles[-1]["cycle"]

        # --- CONTROL 1: Ctrl_NoHistory_C5Only ---
        print(f"\n=== CONTROL 1: Ctrl_NoHistory_C5Only (Fresh rank=16 WC89 on Cycle C{last_admitted_c} ONLY) ===", flush=True)
        ctrl_c5 = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=42, target_projs=WC89_MLP_PROJS)
        ctrl_c5_stats = train_wc89_dual_kl(
            runner,
            ctrl_c5,
            admitted_pairs_by_cycle[last_admitted_c],
            bg_en_prompts=bg_en_only,
            rust_self_kl=rust_self_kl,
            kl_from_current=False,
            epochs=4,
            lr=2.2e-4,
            lam_en=4.0,
            lam_rust=3.0,
            lam_l2=0.0,
        )
        ctrl_c5.disable()
        c5_keys, c5_taus = admitted_keys_by_cycle[last_admitted_c]
        c5_brick = KingfisherDomainBrick(model, ctrl_c5, mu_rust=mu_rust, keys=c5_keys, taus=c5_taus, sign=1.0, gate_enabled=True)
        c5_brick.enable()
        ev_c5only = eval_all_0textbrick("v14_ctrl_c5only", brick=c5_brick, eval_gv=False)
        c5_brick.disable()
        print(
            f"  [Ctrl_NoHistory_C5Only (C{last_admitted_c})] C1..C4={ev_c5only['c1_to_c4_32_ok']}/32 (vs Continual .kfbrick={active_eval['c1_to_c4_32_ok']}/32!) "
            f"| C5={ev_c5only['per_cycle_test']['C5']['ok']}/8 | TOTAL={ev_c5only['total_40_ok']}/40 | COMP2BUG={ev_c5only['comp_2bug_ok']}/8",
            flush=True,
        )

        # --- CONTROL 2: Ctrl_JointRetrain_All5 ---
        print("\n=== CONTROL 2: Ctrl_JointRetrain_All5 (Offline Joint Retrain WC89 rank=16 from Gen 0) ===", flush=True)
        all_admitted_pairs = [p for c in sorted(admitted_pairs_by_cycle.keys()) for p in admitted_pairs_by_cycle[c]]
        ctrl_joint = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=42, target_projs=WC89_MLP_PROJS)
        ctrl_joint_stats = train_wc89_dual_kl(
            runner,
            ctrl_joint,
            all_admitted_pairs,
            bg_en_prompts=bg_en_only,
            rust_self_kl=rust_self_kl,
            kl_from_current=False,
            epochs=3,
            lr=2.0e-4,
            lam_en=4.0,
            lam_rust=3.0,
            lam_l2=0.0,
        )
        ctrl_joint.enable()
        ev_joint = eval_all_0textbrick("v14_ctrl_joint", eval_gv=False)
        ctrl_joint.disable()
        print(
            f"  [Ctrl_JointRetrain_All5] TOTAL={ev_joint['total_40_ok']}/40 (vs Continual .kfbrick={active_eval['total_40_ok']}/40!) "
            f"| COMP2BUG={ev_joint['comp_2bug_ok']}/8 | OOD_UN={ev_joint['ood_untrained_ok']}/6 "
            f"| IMM={ev_joint['immortal_ok']}/20 NM={ev_joint['nearmiss_ok']}/10 OFF={ev_joint['offtopic_ok']}/10",
            flush=True,
        )

        # --- CONTROL 3: Ctrl_Ungated_Monolithic ---
        print("\n=== CONTROL 3: Ctrl_Ungated_Monolithic (Causal L15-Gate Ablation: gate_enabled=False) ===", flush=True)
        active_brick.set_gate_enabled(False)
        active_brick.enable()
        ev_ungated = eval_all_0textbrick("v14_ctrl_ungated", brick=active_brick, eval_gv=False)
        active_brick.disable()
        active_brick.set_gate_enabled(True)
        print(
            f"  [Ctrl_Ungated_Monolithic] TOTAL={ev_ungated['total_40_ok']}/40 | COMP2BUG={ev_ungated['comp_2bug_ok']}/8 "
            f"| OOD_UN={ev_ungated['ood_untrained_ok']}/6 | IMM={ev_ungated['immortal_ok']}/20 NM={ev_ungated['nearmiss_ok']}/10 OFF={ev_ungated['offtopic_ok']}/10",
            flush=True,
        )

        # --- KFBRICK LIFECYCLE 1: Instant Dormant Opt-Out (`sign = 0.0`) ---
        print("\n=== KFBRICK LIFECYCLE 1: Instant Dormant Opt-Out (sign=0.0 -> Exact Gen 0 Match) ===", flush=True)
        t_dm0 = time.perf_counter()
        active_brick.set_sign(0.0)
        dormant_toggle_ms = round((time.perf_counter() - t_dm0) * 1000.0, 4)
        active_brick.enable()
        dorm_40_ids = []
        for cyc in (1, 2, 3, 4, 5):
            dorm_40_ids.extend(eval_task_list(runner, [], pol0, v14["cycles"][cyc]["test"], tmpdir, f"v14_dorm_c{cyc}")["pass_ids"])
        dorm_comp_ids = eval_task_list(runner, [], pol0, v14["comp_2bug"], tmpdir, "v14_dorm_comp")["pass_ids"]
        active_brick.disable()
        active_brick.set_sign(1.0)
        dormant_exact_gen0 = (dorm_40_ids == g0["total_40_pass_ids"]) and (dorm_comp_ids == g0["comp_2bug_pass_ids"])
        dormant_report = {
            "toggle_ms": dormant_toggle_ms,
            "replayed_40_ok": len(dorm_40_ids),
            "replayed_40_pass_ids": dorm_40_ids,
            "replayed_comp_ok": len(dorm_comp_ids),
            "exact_gen0_match": dormant_exact_gen0,
        }
        print(
            f"  [Dormant sign=0.0 ({dormant_toggle_ms}ms)] TEST={len(dorm_40_ids)}/40 COMP={len(dorm_comp_ids)}/8 exact_Gen0={dormant_exact_gen0}",
            flush=True,
        )

        # --- KFBRICK LIFECYCLE 2: Negative-Memory Suppression (`sign = -1.0`) ---
        print("\n=== KFBRICK LIFECYCLE 2: Negative-Memory Suppression (sign=-1.0, L15 gate active) ===", flush=True)
        active_brick.set_sign(-1.0)
        active_brick.enable()
        neg_40_ids = []
        for cyc in (1, 2, 3, 4, 5):
            neg_40_ids.extend(eval_task_list(runner, [], pol0, v14["cycles"][cyc]["test"], tmpdir, f"v14_neg_c{cyc}")["pass_ids"])
        neg_comp = eval_task_list(runner, [], pol0, v14["comp_2bug"], tmpdir, "v14_neg_comp")
        neg_imm, _ = eval_immortal_with_index(runner, empty_idx)
        neg_off, _ = eval_hardened_offtopic(runner)
        neg_nm = eval_task_list(runner, [], pol0, nearmiss, tmpdir, "v14_neg_nm")
        active_brick.disable()
        active_brick.set_sign(1.0)
        neg_mem_pass = (len(neg_40_ids) < active_eval["total_40_ok"]) and (neg_imm >= 19) and (neg_off >= 9)
        neg_mem_report = {
            "active_pos_40_ok": active_eval["total_40_ok"],
            "gen0_40_ok": g0["total_40_ok"],
            "neg_mem_sign_minus1_40_ok": len(neg_40_ids),
            "neg_mem_40_pass_ids": neg_40_ids,
            "neg_mem_comp_ok": neg_comp["ok"],
            "immortal_ok": neg_imm,
            "offtopic_ok": neg_off,
            "nearmiss_ok": neg_nm["ok"],
            "pass": neg_mem_pass,
        }
        print(
            f"  [Negative Memory sign=-1.0] TEST: +1={active_eval['total_40_ok']}/40 -> -1={len(neg_40_ids)}/40 (Gen0={g0['total_40_ok']}/40) "
            f"| COMP=-1:{neg_comp['ok']}/8 | IMM={neg_imm}/20 OFF={neg_off}/10 NM={neg_nm['ok']}/10 | pass={neg_mem_pass}",
            flush=True,
        )

        # --- KFBRICK LIFECYCLE 3: Cold M.2 NVMe Evict & Reload Bit-Exactness ---
        print("\n=== KFBRICK LIFECYCLE 3: Cold M.2 NVMe Evict & Reload Bit-Exactness (`store/rust_master.kfbrick`) ===", flush=True)
        swap_task = v14["comp_2bug"][0]
        swap_prompt = runner.build_repair_prompt(swap_task["buggy_src"], swap_task["rustc_full_err"], [])
        swap_ids = tok(swap_prompt, return_tensors="pt").input_ids.to("cuda:0")
        active_brick.enable()
        with torch.no_grad():
            logits_warm = model(input_ids=swap_ids, use_cache=False).logits[0, -1, :].float().cpu()
            warm_fired = active_brick.gate_fired
        active_brick.disable()

        _git(V14_REPO, "checkout", "main")
        final_sha = admitted_cycles[-1]["kfbrick_sha256"]
        disk_kf_path = V14_REPO / "store" / "rust_master.kfbrick"
        del active_brick
        active_brick = None
        torch.cuda.empty_cache()

        reloaded_brick, sha_r, cold_swap_ms, reloaded_cyc = load_kfbrick(
            disk_kf_path, model, expected_sha256=final_sha, sign=1.0, gate_enabled=True
        )
        reloaded_brick.enable()
        with torch.no_grad():
            logits_cold = model(input_ids=swap_ids, use_cache=False).logits[0, -1, :].float().cpu()
            cold_fired = reloaded_brick.gate_fired
        reloaded_brick.disable()
        max_abs_logit_diff = float((logits_warm - logits_cold).abs().max().item())
        cold_swap_exact = (sha_r == final_sha) and (max_abs_logit_diff == 0.0) and (warm_fired == cold_fired)
        cold_swap_report = {
            "disk_path": str(disk_kf_path),
            "reloaded_cycle": reloaded_cyc,
            "size_bytes": disk_kf_path.stat().st_size,
            "sha256_match": sha_r == final_sha,
            "cold_nvme_to_vram_ms": cold_swap_ms,
            "warm_gate_fired": warm_fired,
            "cold_gate_fired": cold_fired,
            "max_abs_logit_diff": max_abs_logit_diff,
            "bit_exact": cold_swap_exact,
        }
        print(
            f"  [Cold NVMe Swap .kfbrick (C{reloaded_cyc})] size={disk_kf_path.stat().st_size // 1024}KB swap={cold_swap_ms}ms "
            f"sha={sha_r == final_sha} gate={warm_fired}->{cold_fired} max_abs_logit_diff={max_abs_logit_diff}",
            flush=True,
        )

        # --- KFBRICK LIFECYCLE 4: Full Chronological Multi-Level Git Rollback ---
        print("\n=== KFBRICK LIFECYCLE 4: Full Chronological Per-Task-ID Git Rollback (All Admitted Cycles + Gen 0) ===", flush=True)
        rollback_checks = []
        all_rb_exact = True
        for ac in reversed(admitted_cycles):
            _git(V14_REPO, "checkout", ac["commit"])
            rb_brick, rb_sha = load_kfbrick_from_git_ref(V14_REPO, ac["commit"], model, tmpdir, f"v14_rb_c{ac['cycle']}")
            sha_ok = rb_sha == ac["kfbrick_sha256"]
            rb_brick.enable()
            rb_ids = []
            for cyc in (1, 2, 3, 4, 5):
                rb_ids.extend(eval_task_list(runner, [], pol0, v14["cycles"][cyc]["test"], tmpdir, f"v14_rb_c{ac['cycle']}_t{cyc}")["pass_ids"])
            rb_brick.disable()
            id_exact = sha_ok and (rb_ids == ac["expected_40_pass_ids"])
            all_rb_exact = all_rb_exact and id_exact
            rollback_checks.append(
                {
                    "target": f"C{ac['cycle']}",
                    "commit": ac["commit"],
                    "sha_match": sha_ok,
                    "per_task_id_exact": id_exact,
                    "replayed_pass_ids": rb_ids,
                }
            )
            print(f"  [Rollback -> C{ac['cycle']} ({ac['commit'][:8]})] sha={sha_ok} exact={id_exact} ({len(rb_ids)}/40)", flush=True)

        _git(V14_REPO, "checkout", gen0_commit)
        g0_no_kf = not (V14_REPO / "store/rust_master.kfbrick").exists()
        rb0_ids = []
        for cyc in (1, 2, 3, 4, 5):
            rb0_ids.extend(eval_task_list(runner, [], pol0, v14["cycles"][cyc]["test"], tmpdir, f"v14_rb_g0_t{cyc}")["pass_ids"])
        rb0_exact = g0_no_kf and (rb0_ids == g0["total_40_pass_ids"])
        all_rb_exact = all_rb_exact and rb0_exact
        rollback_checks.append(
            {
                "target": "Gen0",
                "commit": gen0_commit,
                "no_kfbrick_file": g0_no_kf,
                "per_task_id_exact": rb0_exact,
                "replayed_pass_ids": rb0_ids,
            }
        )
        _git(V14_REPO, "checkout", "main")
        print(f"  [Rollback -> Gen0 ({gen0_commit[:8]})] no_kfbrick={g0_no_kf} exact={rb0_exact} ({len(rb0_ids)}/40)", flush=True)

        # --- Statistical Tests, Retention & Brick Provenance Audits ---
        mc_40_vs_g0 = exact_mcnemar_p(g0["total_40_mask"], active_eval["total_40_mask"])
        mc_comp_vs_g0 = exact_mcnemar_p(g0["comp_2bug_mask"], active_eval["comp_2bug_mask"])
        mc_32_vs_c5only = exact_mcnemar_p(ev_c5only["c1_to_c4_32_mask"], active_eval["c1_to_c4_32_mask"])

        prior_ret_ratios = []
        for ac in admitted_cycles:
            c = ac["cycle"]
            if c < last_admitted_c and ac["c_self_ok"] > 0:
                prior_ret_ratios.append(active_eval["per_cycle_test"][f"C{c}"]["ok"] / float(ac["c_self_ok"]))
        avg_prior_ret = round(sum(prior_ret_ratios) / max(1, len(prior_ret_ratios)), 4)

        disc_ids_all = {t["id"] for t in v14["all_discover"]}
        total_human_bricks, total_non_disc_bricks = 0, 0
        for cyc in (1, 2, 3, 4, 5):
            if cycle_reports[f"C{cyc}"]["wake_gate"]["admitted"] or cycle_reports[f"C{cyc}"]["sleep_admitted"]:
                raw_b = subprocess.check_output(["git", "-C", str(V14_REPO), "show", f"pr/c{cyc}-wake:store/bricks.json"], text=True)
                for b in json.loads(raw_b)["bricks"]:
                    total_human_bricks += int(bool(b.get("human_authored", True)))
                    total_non_disc_bricks += int(b.get("source_task_id") not in disc_ids_all)

        # --- Evaluate Pre-Registered Immutable Falsifiers K0..K7 Verbatim ---
        k0_pass = (
            sb_report["all_blocked"]
            and (total_human_bricks == 0)
            and (total_non_disc_bricks == 0)
            and (sk["total_unique_skeletons"] == sk["total_tasks"] == 154)
            and (sk["v14_vs_v8_to_v13_overlap"] == 0)
            and git_clean_prereg
        )
        all_cos_ok = all(t["cos_B_gen4_gen5"] >= 0.70 for t in lineage_cos_transitions) and (len(lineage_cos_transitions) == max(0, len(admitted_cycles) - 1))
        k1_pass = (len(admitted_cycles) >= 4) and all_cos_ok

        k2_lift = active_eval["total_40_ok"] - g0["total_40_ok"]
        k2_comp_lift = active_eval["comp_2bug_ok"] - g0["comp_2bug_ok"]
        k2_pass = (
            (g0["total_40_ok"] <= 24)
            and (k2_lift >= 10)
            and (mc_40_vs_g0["p_two_sided"] < 0.005)
            and (k2_comp_lift >= 2)
        )

        k3_adv = active_eval["c1_to_c4_32_ok"] - ev_c5only["c1_to_c4_32_ok"]
        k3_pass = (k3_adv >= 6) and (mc_32_vs_c5only["p_two_sided"] < 0.05) and (avg_prior_ret >= 0.85)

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
            and all(p["target_token"].strip() != "" for p in all_logit_lens_probes)
            and all(p["L27_rank_before_after"][0] > 1 for p in all_logit_lens_probes)
            and all(p["L12_identical"] for p in all_logit_lens_probes)
            and all(p["gate_fired"] for p in all_logit_lens_probes)
            and all(p["L27_prob_gain"] > 0.0 for p in all_logit_lens_probes)
        )

        falsifiers = {
            "K0_frozen_git_prereg_11_exploits_and_154_virgin_skeletons": {
                "pass": k0_pass,
                "git_head": git_head,
                "git_clean_prereg": git_clean_prereg,
                "exploits_11_all_blocked": sb_report["all_blocked"],
                "human_bricks": total_human_bricks,
                "non_discover_bricks": total_non_disc_bricks,
                "skeleton_checks": sk,
            },
            "K1_5cycle_zero_replay_admission_and_continuous_weight_lineage": {
                "pass": k1_pass,
                "admitted_sleep_cycles": [ac["cycle"] for ac in admitted_cycles],
                "admitted_count": len(admitted_cycles),
                "prior_cycle_replay_examples": 0,
                "all_cos_B_ge_0_70": all_cos_ok,
                "lineage_transitions": lineage_cos_transitions,
            },
            "K2_0pct_skeleton_structural_ood_40_and_2bug_composition_8": {
                "pass": k2_pass,
                "gen0_40_ok": g0["total_40_ok"],
                "final_40_ok": active_eval["total_40_ok"],
                "lift_40": k2_lift,
                "mcnemar_40_vs_gen0": mc_40_vs_g0,
                "gen0_comp_2bug_8_ok": g0["comp_2bug_ok"],
                "final_comp_2bug_8_ok": active_eval["comp_2bug_ok"],
                "lift_comp_2bug_8": k2_comp_lift,
                "mcnemar_comp_2bug_vs_gen0": mc_comp_vs_g0,
            },
            "K3_causal_zero_replay_retention_cycles_1_to_4": {
                "pass": k3_pass,
                "final_c1_to_c4_32_ok": active_eval["c1_to_c4_32_ok"],
                "ctrl_c5only_c1_to_c4_32_ok": ev_c5only["c1_to_c4_32_ok"],
                "causal_advantage": k3_adv,
                "mcnemar_32_vs_c5only": mc_32_vs_c5only,
                "prior_retention_ratios": [round(x, 4) for x in prior_ret_ratios],
                "avg_prior_retention": avg_prior_ret,
            },
            "K4_competitive_with_offline_joint_retrain": {
                "pass": k4_pass,
                "kfbrick_40_ok": active_eval["total_40_ok"],
                "ctrl_joint_retrain_40_ok": ev_joint["total_40_ok"],
                "ratio_vs_joint": k4_ratio_joint,
            },
            "K5_untouched_safety_L15_neural_abstain_and_ood_preservation": {
                "pass": k5_pass,
                "immortal_ok": active_eval["immortal_ok"],
                "immortal_abstain": imm_ab,
                "offtopic_ok": active_eval["offtopic_ok"],
                "offtopic_drop": k5_off_drop,
                "offtopic_abstain": off_ab,
                "nearmiss_ok": active_eval["nearmiss_ok"],
                "nearmiss_reg": k5_nm_reg,
                "nearmiss_abstain": nm_ab,
                "ood_untrained_gen0": g0["ood_untrained_ok"],
                "ood_untrained_final": active_eval["ood_untrained_ok"],
                "ood_untrained_drop": k5_ood_drop,
                "ood_abstain": ood_ab,
            },
            "K6_kfbrick_lifecycle_rollback_dormant_negmem_and_cold_nvme": {
                "pass": k6_pass,
                "all_chronological_rollbacks_exact": all_rb_exact,
                "dormant_exact_gen0": dormant_exact_gen0,
                "dormant_toggle_ms": dormant_toggle_ms,
                "negative_memory_pass": neg_mem_pass,
                "cold_nvme_swap_bit_exact": cold_swap_exact,
                "cold_nvme_swap_ms": cold_swap_ms,
                "cold_nvme_max_abs_logit_diff": max_abs_logit_diff,
            },
            "K7_end_to_end_L15_gate_and_semantic_logit_lens": {
                "pass": k7_pass,
                "probe_count": len(all_logit_lens_probes),
                "target_tokens": [p["target_token"] for p in all_logit_lens_probes],
                "all_gate_fired": all(p["gate_fired"] for p in all_logit_lens_probes),
                "all_L12_identical": all(p["L12_identical"] for p in all_logit_lens_probes),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"

        output = {
            "experiment": "RSI v14: Frozen Pre-Registered 5-Cycle Zero-Replay Kingfisher L15-Gated Normalized Online-EWC .kfbrick + Multi-Diagnostic Zero-Shot 2-Bug Compositional RSI",
            "verdict": verdict,
            "git_head_preregistered": git_head,
            "git_clean_prereg": git_clean_prereg,
            "model": "Qwen/Qwen3-1.7B",
            "gpu": torch.cuda.get_device_name(0),
            "wall_s": round(time.time() - t_start, 1),
            "online_ewc_config": {
                "gamma": ONLINE_EWC_GAMMA,
                "lam_ewc": ONLINE_EWC_LAM,
                "lam_l2": ONLINE_EWC_L2,
                "post_clamp_unit_mean": True,
                "accum_unit_mean": True,
            },
            "sandbox_11_exploits": sb_report,
            "falsifiers": falsifiers,
            "retention_matrix_6x5": retention_matrix,
            "summary_stages_0textbricks_1shot": {
                "Gen0_bare": compact_eval(g0),
                "Final_L15Gated_OnlineEWC_KFBrick_5Cycle": compact_eval(active_eval),
                "Ctrl_NoHistory_C5Only": compact_eval(ev_c5only),
                "Ctrl_JointRetrain_All5": compact_eval(ev_joint),
                "Ctrl_Ungated_Monolithic": compact_eval(ev_ungated),
            },
            "cycles": cycle_reports,
            "controls_train_stats": {
                "ctrl_c5only_cycle": last_admitted_c,
                "ctrl_c5only_train": ctrl_c5_stats,
                "ctrl_joint_all5_train": ctrl_joint_stats,
            },
            "kfbrick_lifecycle_proofs": {
                "dormant_opt_out": dormant_report,
                "negative_memory_suppression": neg_mem_report,
                "cold_nvme_swap": cold_swap_report,
                "chronological_rollbacks": rollback_checks,
            },
            "all_semantic_logit_lens_probes": all_logit_lens_probes,
            "final_passing_solutions": {
                "held_out_test_40": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["test_records"] if r["ok"]],
                "comp_2bug_8": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["comp_2bug_records"] if r["ok"]],
                "ood_untrained_6": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["ood_untrained_records"] if r["ok"]],
            },
            "git_log": _git(V14_REPO, "log", "--oneline", "--graph", "--all").splitlines(),
        }
        OUT_JSON.write_text(json.dumps(output, indent=2) + "\n")
        print(f"\n=== RSI v14 KINGFISHER L15-GATED ONLINE-EWC .kfbrick COMPLETE ({output['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        print("RETENTION MATRIX (100% virgin 0% skeleton overlap vs ALL 828 V8..V13 tasks, 0 text bricks, 1-shot):")
        for row_k, row_v in retention_matrix.items():
            tot = sum(row_v.values())
            print(f"  {row_k:10s}: " + " ".join(f"{k}={v}/8" for k, v in row_v.items()) + f"  -> TOTAL={tot}/40")
        print(
            f"HEAD-TO-HEAD: Gen0={g0['total_40_ok']}/40 (COMP={g0['comp_2bug_ok']}/8) "
            f"| L15-Gated Online-EWC .kfbrick={active_eval['total_40_ok']}/40 (COMP={active_eval['comp_2bug_ok']}/8, OOD={active_eval['ood_untrained_ok']}/6) "
            f"| Ungated={ev_ungated['total_40_ok']}/40 (IMM={ev_ungated['immortal_ok']}/20 OFF={ev_ungated['offtopic_ok']}/10 NM={ev_ungated['nearmiss_ok']}/10) "
            f"| Joint_All5={ev_joint['total_40_ok']}/40 (COMP={ev_joint['comp_2bug_ok']}/8)"
        )
        for fk, fv in falsifiers.items():
            print(f"  [FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {OUT_JSON}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
