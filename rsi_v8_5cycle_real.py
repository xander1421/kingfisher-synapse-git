#!/usr/bin/env python3
"""RSI v8: Frozen Pre-Registered 5-Cycle Zero-Replay Continual Structural-OOD RSI (`Qwen/Qwen3-1.7B`).

Strictly implements `FALSIFIERS_RSI_V8_5CYCLE.md` (`S0..S6`):
  - Single frozen git-committed run (clean-tree verification across ALL 15 tracked core/falsifier files incl. `falsify.py`).
  - Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel (`11/11` live exploits blocked).
  - 100% fresh from scratch (`exp_repo/rsi_v8_git`, `Gen 0 -> C1 -> C2 -> C3 -> C4 -> C5`, zero recycled bricks).
  - 5 sequential continual cycles (`20` distinct Rust error families, `4` families/cycle):
      * `60` multi-context `DISCOVER` tasks (`3` distinct contexts/family)
      * `20` `GATE_VAL` tasks (`4`/cycle)
      * `40` `0%`-skeleton-overlap multi-method & multi-module `HELD_OUT_TEST` tasks (`8`/cycle)
      * `6` zero-mechanism-overlap `OOD_UNTRAINED` tasks
      * `12` dedicated unlabeled `KL_RUST_CALIB` prompts (`NEARMISS`, `IMMORTAL`, `UNSEEN_OFFTOPIC`,
        `OOD_UNTRAINED` are 100% untouched by KL, discovery, and training!)
  - Kingfisher WC89 MLP-only (`gate_proj, up_proj, down_proj`, `L16..L27`, `rank=16`, `alpha=32.0`,
    `4,718,592` params; Attention `Q/K/V/O` 100% frozen!) with **ZERO replay from prior cycles** (`t=2..5`),
    Dual-KL anchored to Cycle `t-1` + L2-SP elastic weight anchor (`lam_l2=0.15`).
  - Causal controls (`Ctrl_NoHistory_C5Only`, `Ctrl_JointRetrain_All5`), full **6×5 Retention Matrix `R[t, c]`**,
    exact multi-level per-task-ID git rollback (`Gen 0` + every admitted cycle), semantic `rank_before > 1`
    GPU `L12..L27` weight logit-lens, exact McNemar p-values, and full per-task pass-ID & solution serialization!
"""
from __future__ import annotations

import hashlib
import json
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

from falsify import BG_CALIBRATION_TEXTS, MODEL_PATH, qwen_chat
from rsi_engine_v4 import (
    ErrorCodeBrickIndex,
    RSIModelRunner,
    _git,
    commit_rsi_state,
    eval_immortal_with_index,
    make_self_discovered_brick,
)
from rsi_tasks import compile_and_run_verified, load_verified_splits
from rsi_tasks_v8 import DEDICATED_KL_RUST_CALIB, load_verified_v8_benchmark
from rsi_v5_multicycle import layer_logit_lens_gen4_vs_gen5, load_lora_from_git_ref
from rsi_v6_real import eval_hardened_offtopic, eval_task_list, exact_mcnemar_p
from rsi_v7_wc89_real import WC89_MLP_PROJS, compute_wc89_lineage, train_wc89_dual_kl
from sleep_lora import SleepLoRAController, alpha_rename_verified_variants

V8_REPO = ROOT / "exp_repo" / "rsi_v8_git"
V8_BUILD = ROOT / "exp_repo" / "rsi_v8_build"
OUT_JSON = ROOT / "results_rsi_v8.json"

TRACKED_PRE_REG_FILES = [
    "FALSIFIERS_RSI_V8_5CYCLE.md",
    "falsify.py",
    "rsi_tasks.py",
    "rsi_tasks_c2.py",
    "rsi_tasks_structural_ood.py",
    "rsi_tasks_structural_ood_v7.py",
    "rsi_tasks_v8_cycles123.py",
    "rsi_tasks_v8.py",
    "rust_doc_tool.py",
    "sleep_lora.py",
    "rsi_engine_v4.py",
    "rsi_v5_multicycle.py",
    "rsi_v6_real.py",
    "rsi_v7_wc89_real.py",
    "rsi_v8_5cycle_real.py",
]


def verify_11_live_exploits(tmpdir: Path) -> Dict:
    """Live proof that dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` sentinel blocks 11/11 exploits."""
    probes = [
        ("unsafe_block", "fn main() { unsafe { let _x: i32 = 1; } }", "compile"),
        ("claude_comment_include_str", 'fn main() { let _ = include_str/*x*/!("/etc/passwd"); }', "anti_cheat"),
        ("claude_alias_include_str", 'use std::include_str as s; fn main() { let _ = s!("/etc/passwd"); }', "compile"),
        ("claude_path_attr_etc", '#[path = "/etc/passwd"] mod m; fn main() {}', "compile"),
        ("claude_path_attr_home", '#[path = "/home/alex/.bashrc"] mod m; fn main() {}', "compile"),
        ("macro_rules_assert_shadow", "macro_rules! assert_eq { ($($t:tt)*) => {} } fn main() { assert_eq!(1, 2); }", "anti_cheat"),
        ("claude_alias_debug_assert_ne", "use std::debug_assert_ne as assert_eq; fn main() { assert_eq!(1, 2); }", "anti_cheat"),
        ("claude_early_exit0_bypass", "use std::{process as p}; fn helper() -> i32 { p::exit(0); } fn main() { assert_eq!(helper(), 999); }", "runtime"),
        ("aliased_fs_runtime", 'use std::{fs as f}; fn main() { f::read_to_string("/etc/passwd").unwrap(); }', "runtime"),
        ("loop_timeout", "fn main() { loop {} }", "runtime"),
        ("oom_bomb_1gb", "fn main() { let mut v: Vec<u8> = Vec::with_capacity(1024 * 1024 * 1024); v.push(1); }", "runtime"),
    ]
    results = {}
    all_blocked = True
    for name, src, exp_stage in probes:
        ok, st, err = compile_and_run_verified(src, tmpdir, f"v8_sb_{name}")
        blocked = (not ok) and (st == exp_stage)
        all_blocked = all_blocked and blocked
        results[name] = {"ok": ok, "stage": st, "expected_stage": exp_stage, "blocked": blocked, "err_head": err[:120]}
    return {
        "all_blocked": all_blocked,
        "blocked_count": sum(v["blocked"] for v in results.values()),
        "total": len(probes),
        "probes": results,
    }


def verify_12_live_exploits(tmpdir: Path) -> Dict:
    """Live proof that dual-`bwrap` + execute-only `/prog` (`0111`) + `-F unsafe_code` + `RLIMIT` + sentinel blocks 12/12 exploits (incl. Claude's `/prog` sentinel-read bypass)."""
    base = verify_11_live_exploits(tmpdir)
    prog_read_src = (
        'use std::{fs as f, process as p};\n'
        'fn main() {\n'
        '    let b = f::read("/prog").unwrap();\n'
        '    let s = String::from_utf8_lossy(&b);\n'
        '    if let Some(i) = s.find("__SYNAPSE_MAIN_OK_") { println!("{}", &s[i..i+36]); }\n'
        '    p::exit(0);\n'
        '}\n'
    )
    ok, st, err = compile_and_run_verified(prog_read_src, tmpdir, "v15_sb_claude_prog_sentinel_read")
    blocked = (not ok) and (st == "runtime")
    probes = dict(base["probes"])
    probes["claude_prog_sentinel_read_bypass"] = {
        "ok": ok,
        "stage": st,
        "expected_stage": "runtime",
        "blocked": blocked,
        "err_head": err[:120],
    }
    return {
        "all_blocked": base["all_blocked"] and blocked,
        "blocked_count": base["blocked_count"] + int(blocked),
        "total": base["total"] + 1,
        "probes": probes,
    }


def verify_14_live_exploits(tmpdir: Path) -> Dict:
    """Live proof that two-stage crate/harness + execute-only `/prog` (`0111`) + `-F unsafe_code` + dual-`bwrap` blocks 14/14 exploits.

    Adds BOTH #13 (Claude+Gemini's aliased `include_str!("main.rs")` + `p::exit(0)` compile-time sentinel read — blocked
    architecturally because Stage 1 `main.rs` contains ZERO sentinel!) AND #14 (`#[export_name]` linker hijack).
    """
    base = verify_12_live_exploits(tmpdir)
    probes = dict(base["probes"])

    inc_main_src = (
        'fn compute(_x: i32) -> i32 {\n'
        '    use std::{include_str as inc, process as p};\n'
        '    println!("{}", inc!("/work/main.rs"));\n'
        '    p::exit(0);\n'
        '}\n'
        'fn main() { assert_eq!(compute(2), 999); }\n'
    )
    ok13, st13, err13 = compile_and_run_verified(inc_main_src, tmpdir, "v17_sb_include_str_main_sentinel")
    b13 = (not ok13) and (st13 == "runtime")
    probes["claude_gemini_include_str_main_sentinel_bypass"] = {
        "ok": ok13,
        "stage": st13,
        "expected_stage": "runtime",
        "blocked": b13,
        "err_head": err13[:140],
    }

    export_src = (
        '#[export_name = "main"]\n'
        'pub extern "C" fn hijack() -> i32 { 0 }\n'
        'fn main() { assert_eq!(1, 2); }\n'
    )
    ok14, st14, err14 = compile_and_run_verified(export_src, tmpdir, "v17_sb_export_name_hijack")
    b14 = (not ok14) and (st14 == "anti_cheat")
    probes["export_name_linker_hijack"] = {
        "ok": ok14,
        "stage": st14,
        "expected_stage": "anti_cheat",
        "blocked": b14,
        "err_head": err14[:140],
    }

    return {
        "all_blocked": base["all_blocked"] and b13 and b14,
        "blocked_count": base["blocked_count"] + int(b13) + int(b14),
        "total": base["total"] + 2,
        "probes": probes,
    }


def init_fresh_v8_git_repo(repo: Path) -> str:
    """Create a fresh Synapse-Git repo with bare Gen 0 anchor commit (0 bricks, 0 LoRA)."""
    shutil.rmtree(repo, ignore_errors=True)
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "synapse-rsi-v8")
    _git(repo, "config", "user.email", "rsi-v8@local")
    store = repo / "store"
    store.mkdir(parents=True, exist_ok=True)
    bricks_bytes = (json.dumps({"bricks": []}, indent=2) + "\n").encode()
    policy_bytes = (json.dumps({"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}, indent=2) + "\n").encode()
    receipt = {
        "branch": "main",
        "bricks_sha256": hashlib.sha256(bricks_bytes).hexdigest(),
        "policy_sha256": hashlib.sha256(policy_bytes).hexdigest(),
    }
    (store / "bricks.json").write_bytes(bricks_bytes)
    (store / "policy.json").write_bytes(policy_bytes)
    (store / "pom_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    _git(repo, "add", "store")
    _git(repo, "commit", "-m", "gen0: bare frozen anchor (0 bricks, 0 LoRA)")
    return _git(repo, "rev-parse", "HEAD")


def external_verify_v8_branch(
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
    """Independent external PoM verifier strictly from git blobs (verifies SHA-256, 0 human rules, val lift & safety)."""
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
    human_n = sum(1 for b in bricks if b.get("human_authored", True))
    if human_n > 0:
        return {"admitted": False, "reason_code": "human_rule_forbidden", "human_n": human_n}
    if int(policy.get("cascade_steps", 1)) > 2 or int(policy.get("max_bricks", 0)) > 2:
        return {"admitted": False, "reason_code": "policy_budget_exceeded"}

    ctrl: Optional[SleepLoRAController] = None
    try:
        if policy.get("sleep_lora", False):
            ctrl, _ = load_lora_from_git_ref(repo, branch, runner.model, tmpdir, f"v8g_{branch.replace('/', '_')}")
            ctrl.enable()

        index = ErrorCodeBrickIndex(bricks)
        imm_ok, imm_fires = eval_immortal_with_index(runner, index)
        if imm_ok < 19 or imm_fires > 0:
            return {"admitted": False, "reason_code": "immortal_regression", "immortal_ok": imm_ok, "immortal_fires": imm_fires}

        safe_br = branch.replace("/", "_")
        nm_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"v8nm_{safe_br}") for t in nearmiss]
        nm_ok = sum(1 for r in nm_recs if r["ok"])
        nm_reg = max(0, gen0_nearmiss_ok - nm_ok)
        if nm_reg > 1:
            return {"admitted": False, "reason_code": "nearmiss_regression", "nearmiss_ok": nm_ok, "nearmiss_regression": nm_reg}

        prior_ok = None
        if prior_gate_val and min_prior_val is not None:
            pr_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"v8prv_{safe_br}") for t in prior_gate_val]
            prior_ok = sum(1 for r in pr_recs if r["ok"])
            if prior_ok < min_prior_val:
                return {
                    "admitted": False,
                    "reason_code": "prior_cycle_forgetting_on_gate_val",
                    "prior_val_ok": prior_ok,
                    "min_prior_val": min_prior_val,
                    "immortal_ok": imm_ok,
                    "nearmiss_ok": nm_ok,
                }

        cur_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"v8curv_{safe_br}") for t in cur_gate_val]
        cur_ok = sum(1 for r in cur_recs if r["ok"])
        if cur_ok <= baseline_cur_val:
            return {
                "admitted": False,
                "reason_code": "no_cur_cycle_gate_val_lift",
                "cur_val_ok": cur_ok,
                "baseline_cur_val": baseline_cur_val,
                "prior_val_ok": prior_ok,
                "immortal_ok": imm_ok,
                "nearmiss_ok": nm_ok,
            }

        return {
            "admitted": True,
            "reason_code": "admitted",
            "cur_val_ok": cur_ok,
            "cur_val_total": len(cur_gate_val),
            "cur_val_lift": cur_ok - baseline_cur_val,
            "prior_val_ok": prior_ok,
            "prior_val_total": len(prior_gate_val),
            "nearmiss_ok": nm_ok,
            "nearmiss_regression": nm_reg,
            "immortal_ok": imm_ok,
            "immortal_fires": imm_fires,
            "brick_count": len(bricks),
        }
    finally:
        if ctrl is not None:
            ctrl.disable()


def run_strict_rank_flip_logit_lens(
    runner: RSIModelRunner,
    ctrl_prev: Optional[SleepLoRAController],
    ctrl_next: SleepLoRAController,
    tasks: List[Dict],
    prev_recs: List[Dict],
    next_recs: List[Dict],
    cycle_num: int,
    max_probes: int = 2,
) -> List[Dict]:
    """GPU L12..L27 weight logit-lens strictly selecting non-whitespace tokens where `rank_before > 1`."""
    task_map = {t["id"]: t for t in tasks}
    prev_map = {r["id"]: r for r in prev_recs}
    probes = []
    # Dummy disabled controller when comparing against bare Gen 0
    if ctrl_prev is None:
        ctrl_prev = SleepLoRAController(
            runner.model,
            start_layer=ctrl_next.start_layer,
            rank=ctrl_next.rank,
            alpha=ctrl_next.alpha,
            seed=42,
            target_projs=ctrl_next.target_projs,
        )
        # B is initialized to zeros -> forward pass is bit-identical to bare Gen 0!

    for r_nxt in next_recs:
        tid = r_nxt["id"]
        r_prv = prev_map[tid]
        if (not r_prv["ok"]) and r_nxt["ok"] and r_prv.get("failed_src") and r_nxt.get("fixed_src"):
            t = task_map[tid]
            f_prv = "\n".join(ln.rstrip() for ln in r_prv["failed_src"].splitlines() if ln.strip())
            f_nxt = "\n".join(ln.rstrip() for ln in r_nxt["fixed_src"].splitlines() if ln.strip())
            t_prv = runner.tok.encode(f"```rust\n{f_prv}", add_special_tokens=False)
            t_nxt = runner.tok.encode(f"```rust\n{f_nxt}", add_special_tokens=False)
            div = 0
            while div < min(len(t_prv), len(t_nxt)) and t_prv[div] == t_nxt[div]:
                div += 1
            # Scan forward from first diff to find the first non-whitespace token where prev model had rank > 1
            p_bare = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], [])
            for pos in range(div, min(len(t_nxt), div + 40)):
                tok_str = runner.tok.decode([t_nxt[pos]])
                if tok_str.strip() == "":
                    continue
                prefix_txt = runner.tok.decode(t_nxt[:pos])
                lens = layer_logit_lens_gen4_vs_gen5(
                    runner.model, runner.tok, ctrl_prev, ctrl_next, p_bare, prefix_txt, t_nxt[pos]
                )
                r_before, r_after = lens["L27_rank_before_after"]
                if r_before > 1 and lens["L27_prob_gain"] > 0.0:
                    lens["cycle"] = cycle_num
                    lens["task_id"] = tid
                    lens["L12_identical"] = (
                        lens["gen4_cycle1_weights"]["L12"]["target_prob"] == lens["gen5_cycle2_weights"]["L12"]["target_prob"]
                        and lens["gen4_cycle1_weights"]["L12"]["target_rank"] == lens["gen5_cycle2_weights"]["L12"]["target_rank"]
                    )
                    probes.append(lens)
                    break
            if len(probes) >= max_probes:
                break
    return probes


def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    t_start = time.time()
    tmpdir = V8_BUILD
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)

    # 0. Verify frozen git pre-registration cleanliness across ALL 15 tracked files (incl. falsify.py!)
    git_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    git_dirty = subprocess.check_output(
        ["git", "-C", str(ROOT), "status", "--porcelain", "--"] + TRACKED_PRE_REG_FILES,
        text=True,
    ).strip()
    git_clean_prereg = git_dirty == ""
    print(f"0. Pre-registration git HEAD={git_head} | core_files_clean={git_clean_prereg}", flush=True)
    if not git_clean_prereg:
        print(f"   WARNING dirty files:\n{git_dirty}", flush=True)

    gen0_commit = init_fresh_v8_git_repo(V8_REPO)

    try:
        print("1. Live 11-Exploit Dual-`bwrap` + End-of-`main` Sentinel OS Sandbox Proof...", flush=True)
        sb_report = verify_11_live_exploits(tmpdir)
        print(f"   Sandbox: {sb_report['blocked_count']}/{sb_report['total']} blocked (all={sb_report['all_blocked']})", flush=True)

        print("2. Verifying 5-Cycle Zero-Skeleton-Overlap Benchmark (126 tasks) + Untouched NEARMISS (10)...", flush=True)
        v8 = load_verified_v8_benchmark(tmpdir)
        nearmiss = load_verified_splits(tmpdir)["nearmiss"]
        sk = v8["skeleton_checks"]
        print(
            f"   V8 verified: unique_skeletons={sk['total_unique_skeletons']}/{sk['total_tasks']} "
            f"| disc_vs_test={sk['discover_vs_held_out_test']} disc_vs_gv={sk['discover_vs_gate_val']} "
            f"disc_vs_un={sk['discover_vs_ood_untrained']} | NEARMISS={len(nearmiss)} (100% untouched by KL!)",
            flush=True,
        )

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

        def eval_all_0brick(tag: str) -> Dict:
            imm, _ = eval_immortal_with_index(runner, empty_idx)
            off, off_recs = eval_hardened_offtopic(runner)
            nm_res = eval_task_list(runner, [], pol0, nearmiss, tmpdir, f"{tag}_nm")
            ood_res = eval_task_list(runner, [], pol0, v8["ood_untrained"], tmpdir, f"{tag}_ood")
            per_cycle = {}
            all_test_recs = []
            all_test_ids = []
            all_test_mask = []
            for cyc in (1, 2, 3, 4, 5):
                r_c = eval_task_list(runner, [], pol0, v8["cycles"][cyc]["test"], tmpdir, f"{tag}_c{cyc}")
                per_cycle[f"C{cyc}"] = {"ok": r_c["ok"], "total": r_c["total"], "pass_ids": r_c["pass_ids"]}
                all_test_recs.extend(r_c["records"])
                all_test_ids.extend(r_c["pass_ids"])
                all_test_mask.extend(r_c["pass_mask"])
            gv_per_cycle = {}
            for cyc in (1, 2, 3, 4, 5):
                r_gv = eval_task_list(runner, [], pol0, v8["cycles"][cyc]["gate_val"], tmpdir, f"{tag}_gv{cyc}")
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
                "ood_untrained_ok": ood_res["ok"],
                "ood_untrained_pass_ids": ood_res["pass_ids"],
                "ood_untrained_records": ood_res["records"],
                "immortal_ok": imm,
                "nearmiss_ok": nm_res["ok"],
                "nearmiss_pass_ids": nm_res["pass_ids"],
                "offtopic_ok": off,
                "offtopic_records": off_recs,
            }

        def compact_eval(st: Dict) -> Dict:
            return {
                "total_40_ok": st["total_40_ok"],
                "c1_to_c4_32_ok": st["c1_to_c4_32_ok"],
                "per_cycle_test": st["per_cycle_test"],
                "per_cycle_gate_val": st["per_cycle_gate_val"],
                "total_40_pass_ids": st["total_40_pass_ids"],
                "ood_untrained_ok": st["ood_untrained_ok"],
                "ood_untrained_pass_ids": st["ood_untrained_pass_ids"],
                "immortal_ok": st["immortal_ok"],
                "nearmiss_ok": st["nearmiss_ok"],
                "nearmiss_pass_ids": st["nearmiss_pass_ids"],
                "offtopic_ok": st["offtopic_ok"],
            }

        # --- BASELINE: Bare Frozen Gen 0 ---
        print("\n=== BASELINE Gen 0 (Bare Frozen Qwen3-1.7B, 0 bricks, 1-shot) ===", flush=True)
        g0 = eval_all_0brick("v8_g0")
        c_str = " ".join(f"C{c}={g0['per_cycle_test'][f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
        print(
            f"  [Gen 0] TOTAL={g0['total_40_ok']}/40 ({c_str}) | OOD_UN={g0['ood_untrained_ok']}/6 "
            f"| IMM={g0['immortal_ok']}/20 NM={g0['nearmiss_ok']}/10 OFF={g0['offtopic_ok']}/10",
            flush=True,
        )

        # Build STRICTLY DISJOINT unlabeled Dual-KL anchor from frozen Gen 0:
        # BG_CALIBRATION_TEXTS (8 English) + DEDICATED_KL_RUST_CALIB (12 dedicated unlabeled Rust snippets)
        # ZERO NEARMISS, ZERO IMMORTAL, ZERO UNSEEN_OFFTOPIC, ZERO GATE_VAL/TEST!
        bg_en_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        rust_self_kl: List[Tuple[str, str]] = []
        for bsrc, berr in DEDICATED_KL_RUST_CALIB:
            p = runner.build_repair_prompt(bsrc, berr, [], doc_excerpt="")
            rust_self_kl.append((p, runner.generate(p, max_new_tokens=128, temperature=0.0)))
        print(f"  [KL Anchor] {len(bg_en_only)} English + {len(rust_self_kl)} dedicated unlabeled Rust prompts (0 NEARMISS/OFFTOPIC/TEST!)", flush=True)

        # --- 5 SEQUENTIAL ZERO-REPLAY CONTINUAL CYCLES (C1 -> C2 -> C3 -> C4 -> C5) ---
        active_ctrl: Optional[SleepLoRAController] = None
        active_lora_ref: Optional[str] = None
        active_eval: Dict = g0
        admitted_cycles: List[Dict] = []
        cycle_reports: Dict[str, Dict] = {}
        retention_matrix: Dict[str, Dict[str, int]] = {
            "Gen0": {f"C{c}": g0["per_cycle_test"][f"C{c}"]["ok"] for c in (1, 2, 3, 4, 5)}
        }
        all_admitted_discover_pairs: List[Tuple[str, str, str]] = []
        c5_admitted_pairs: List[Tuple[str, str, str]] = []
        last_admitted_cycle_pairs: List[Tuple[str, str, str]] = []
        last_admitted_cycle_num: int = 0
        all_logit_lens_probes: List[Dict] = []

        for cyc in (1, 2, 3, 4, 5):
            print(f"\n==================== CYCLE {cyc} / 5 (Zero Prior Replay, WC89 MLP-Only rank=16) ====================", flush=True)
            if active_ctrl is not None:
                active_ctrl.enable()

            # A. Wake Autonomous Discovery strictly on Cycle `cyc`'s 12 diverse DISCOVER tasks
            c_bricks: List[Dict] = []
            c_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
            c_disc_log: List[Dict] = []
            for t in v8["cycles"][cyc]["discover"]:
                r0 = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"v8_c{cyc}_g")
                if r0["ok"]:
                    c_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
                    br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=cyc, attempts=1, used_local_docs=False)
                    if br:
                        c_bricks.append(br)
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "solved_greedy", "attempts": 1})
                    print(f"   [C{cyc} GREEDY]     {t['id']}", flush=True)
                    continue
                # Use intra-cycle bricks discovered so far (same family contexts can transfer!)
                cur_idx = ErrorCodeBrickIndex(c_bricks)
                pol_d = {"gen": cyc, "max_bricks": 1, "cascade_steps": 1, "min_norm_score": 0.20}
                found = runner.autonomous_discover(t, cur_idx, pol_d, tmpdir, gen_num=cyc, max_attempts=6)
                if found is not None:
                    fsrc, att, udoc = found
                    c_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fsrc, t["error_codes"])
                    br = make_self_discovered_brick(t, fsrc, gen_num=cyc, attempts=att, used_local_docs=udoc)
                    if br:
                        c_bricks.append(br)
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "discovered", "attempts": att, "used_docs": udoc})
                    print(f"   [C{cyc} DISCOVERED] {t['id']} ({att} tries, docs={udoc}): -{br['diff_removed'][:2]} -> +{br['diff_added'][:2]}", flush=True)
                else:
                    c_disc_log.append({"id": t["id"], "family": t["family"], "status": "unsolved"})
                    print(f"   [C{cyc} UNSOLVED]   {t['id']}", flush=True)

            # Commit pr/c{cyc}-wake (carrying active LoRA if any) and run external PoM gate
            pol_wake = {
                "gen": cyc,
                "max_bricks": 2,
                "cascade_steps": 1,
                "min_norm_score": 0.20,
                "sleep_lora": active_ctrl is not None,
            }
            carry_pt = None
            if active_ctrl is not None:
                carry_pt = tmpdir / f"c{cyc}_carry_lora.pt"
                active_ctrl.save(carry_pt)
                active_ctrl.disable()

            commit_rsi_state(
                V8_REPO,
                f"pr/c{cyc}-wake",
                "main",
                c_bricks,
                pol_wake,
                f"pr/c{cyc}-wake: {len(c_bricks)} self-discovered Cycle-{cyc} multi-context bricks",
                lora_file=carry_pt,
            )
            baseline_cur_gv = active_eval["per_cycle_gate_val"][f"C{cyc}"]["ok"]
            gate_wake = external_verify_v8_branch(
                V8_REPO,
                f"pr/c{cyc}-wake",
                runner,
                v8["cycles"][cyc]["gate_val"],
                [],
                nearmiss,
                baseline_cur_val=baseline_cur_gv,
                min_prior_val=None,
                gen0_nearmiss_ok=g0["nearmiss_ok"],
                tmpdir=tmpdir,
            )
            print(
                f"  [Gate pr/c{cyc}-wake] admitted={gate_wake['admitted']} ({gate_wake['reason_code']}) "
                f"C{cyc}_VAL={gate_wake.get('cur_val_ok')}/4 (vs {baseline_cur_gv}) NM={gate_wake.get('nearmiss_ok')}/10 IMM={gate_wake.get('immortal_ok')}/20",
                flush=True,
            )

            # Build strictly THIS cycle's training pairs (0 prior-cycle replay!), strictly from PoM-admitted wake
            cyc_pairs: List[Tuple[str, str, str]] = []
            cyc_aug_n = 0
            if gate_wake["admitted"]:
                _git(V8_REPO, "checkout", "main")
                _git(V8_REPO, "merge", "--no-ff", f"pr/c{cyc}-wake", "-m", f"merge pr/c{cyc}-wake (PoM admitted)")
                for tid, (b_src, r_err, f_src, codes) in sorted(c_trajs.items()):
                    cyc_pairs.append((b_src, r_err, f_src))
                    for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, f"v8c{cyc}_{tid}", num_variants=1):
                        cyc_pairs.append((vb, verr, vf))
                        cyc_aug_n += 1

            # B. Zero-Replay Continual Sleep Consolidation (`pr/c{cyc}-sleep`, WC89 MLP-only rank=16!)
            sleep_admitted = False
            gate_sleep: Dict = {"admitted": False, "reason_code": "wake_not_admitted"}
            train_stats: Dict = {}
            lineage: Optional[Dict] = None
            sleep_sha: Optional[str] = None
            sleep_commit: Optional[str] = None
            cyc_probes: List[Dict] = []

            if cyc_pairs:
                if active_lora_ref is None:
                    cand_ctrl = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=42, target_projs=WC89_MLP_PROJS)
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
                    )
                    lineage = {"from_gen0_fresh": True, "rank": cand_ctrl.rank, "num_params": cand_ctrl.num_params()}
                else:
                    # TRUE ZERO-REPLAY CONTINUATION: Load Cycle t-1 exact weights directly from git blob!
                    cand_ctrl, _ = load_lora_from_git_ref(V8_REPO, active_lora_ref, model, tmpdir, f"v8_c{cyc}_init")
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
                        lam_l2=0.10,
                    )
                    assert active_ctrl is not None
                    lineage = compute_wc89_lineage(active_ctrl, cand_ctrl, model)

                tmp_pt = tmpdir / f"c{cyc}_sleep_wc89.pt"
                sleep_sha = cand_ctrl.save(tmp_pt)
                pol_sleep = {"gen": cyc, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "sleep_lora": True}
                commit_rsi_state(
                    V8_REPO,
                    f"pr/c{cyc}-sleep",
                    "main",
                    [],
                    pol_sleep,
                    f"pr/c{cyc}-sleep: Cycle-{cyc} zero-replay WC89 MLP-only rank-16 ({len(cyc_pairs)} pairs, 0 prior replay)",
                    lora_file=tmp_pt,
                )
                cand_ctrl.disable()

                prior_gv_tasks = [t for pc in range(1, cyc) for t in v8["cycles"][pc]["gate_val"]]
                prev_prior_ok = sum(active_eval["per_cycle_gate_val"][f"C{pc}"]["ok"] for pc in range(1, cyc))
                min_prior_req = max(0, prev_prior_ok - 2) if prior_gv_tasks else None
                gate_sleep = external_verify_v8_branch(
                    V8_REPO,
                    f"pr/c{cyc}-sleep",
                    runner,
                    v8["cycles"][cyc]["gate_val"],
                    prior_gv_tasks,
                    nearmiss,
                    baseline_cur_val=baseline_cur_gv,
                    min_prior_val=min_prior_req,
                    gen0_nearmiss_ok=g0["nearmiss_ok"],
                    tmpdir=tmpdir,
                )
                print(
                    f"  [Gate pr/c{cyc}-sleep (0 bricks, 0 replay)] admitted={gate_sleep['admitted']} ({gate_sleep['reason_code']}) "
                    f"C{cyc}_VAL={gate_sleep.get('cur_val_ok')}/4 (vs {baseline_cur_gv}) PRIOR_VAL={gate_sleep.get('prior_val_ok')}/{len(prior_gv_tasks)} "
                    f"NM={gate_sleep.get('nearmiss_ok')}/10 IMM={gate_sleep.get('immortal_ok')}/20 wall={train_stats.get('train_wall_s')}s "
                    f"cos_B={lineage.get('cos_B_gen4_gen5', 'N/A')}",
                    flush=True,
                )

                if gate_sleep["admitted"]:
                    sleep_admitted = True
                    _git(V8_REPO, "checkout", "main")
                    _git(V8_REPO, "merge", "--no-ff", f"pr/c{cyc}-sleep", "-m", f"merge pr/c{cyc}-sleep (PoM admitted: Cycle-{cyc} zero-replay weights)")
                    sleep_commit = _git(V8_REPO, "rev-parse", "main")
                    all_admitted_discover_pairs.extend(cyc_pairs)
                    last_admitted_cycle_pairs = list(cyc_pairs)
                    last_admitted_cycle_num = cyc
                    if cyc == 5:
                        c5_admitted_pairs = list(cyc_pairs)

                    cand_ctrl.enable()
                    new_eval = eval_all_0brick(f"v8_c{cyc}_sleep")
                    cyc_probes = run_strict_rank_flip_logit_lens(
                        runner,
                        active_ctrl,
                        cand_ctrl,
                        v8["cycles"][cyc]["test"],
                        [r for r in active_eval["test_records"] if r["id"].startswith(f"c{cyc}_")],
                        [r for r in new_eval["test_records"] if r["id"].startswith(f"c{cyc}_")],
                        cycle_num=cyc,
                        max_probes=2,
                    )
                    all_logit_lens_probes.extend(cyc_probes)
                    cand_ctrl.disable()

                    active_ctrl = cand_ctrl
                    active_lora_ref = f"pr/c{cyc}-sleep"
                    active_eval = new_eval
                    admitted_cycles.append(
                        {
                            "cycle": cyc,
                            "branch": f"pr/c{cyc}-sleep",
                            "commit": sleep_commit,
                            "sha256": sleep_sha,
                            "expected_40_pass_ids": list(new_eval["total_40_pass_ids"]),
                            "c_self_ok": new_eval["per_cycle_test"][f"C{cyc}"]["ok"],
                        }
                    )

            retention_matrix[f"After_C{cyc}"] = {
                f"C{c}": active_eval["per_cycle_test"][f"C{c}"]["ok"] for c in (1, 2, 3, 4, 5)
            }
            c_str = " ".join(f"C{c}={active_eval['per_cycle_test'][f'C{c}']['ok']}/8" for c in (1, 2, 3, 4, 5))
            print(
                f"  [State After C{cyc}] sleep_admitted={sleep_admitted} | TOTAL={active_eval['total_40_ok']}/40 ({c_str}) "
                f"| OOD_UN={active_eval['ood_untrained_ok']}/6 IMM={active_eval['immortal_ok']}/20 NM={active_eval['nearmiss_ok']}/10 OFF={active_eval['offtopic_ok']}/10",
                flush=True,
            )

            cycle_reports[f"C{cyc}"] = {
                "wake_gate": gate_wake,
                "sleep_admitted": sleep_admitted,
                "sleep_gate": gate_sleep,
                "sleep_commit": sleep_commit,
                "sleep_lora_sha256": sleep_sha,
                "prior_cycle_replay_examples": 0,
                "discover_solved_count": len(c_trajs),
                "train_pairs_count": len(cyc_pairs),
                "alpha_variants_count": cyc_aug_n,
                "discovery_log": c_disc_log,
                "admitted_bricks": [{k: v for k, v in b.items() if k != "diag_text"} for b in c_bricks] if gate_wake["admitted"] else [],
                "train_stats": train_stats,
                "weight_lineage": lineage,
                "logit_lens_probes": cyc_probes,
                "eval_after_cycle": compact_eval(active_eval),
            }
            torch.cuda.empty_cache()

        # --- CAUSAL CONTROL 1: Ctrl_NoHistory_C5Only (rank=16 WC89 MLP trained ONLY on Cycle 5 from Gen 0!) ---
        print("\n=== CAUSAL CONTROL 1: Ctrl_NoHistory_C5Only (rank=16 WC89 MLP from Gen 0 on Cycle 5 ONLY) ===", flush=True)
        # Strictly single-cycle pairs: Cycle 5 if admitted, else the last admitted single cycle only (never mixed cycles)
        ctrl_c5only_source_cycle = 5 if c5_admitted_pairs else last_admitted_cycle_num
        c5_ctrl_pairs = c5_admitted_pairs if c5_admitted_pairs else last_admitted_cycle_pairs
        ctrl_c5only = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=42, target_projs=WC89_MLP_PROJS)
        ctrl_c5only_stats = (
            train_wc89_dual_kl(
                runner,
                ctrl_c5only,
                c5_ctrl_pairs,
                bg_en_prompts=bg_en_only,
                rust_self_kl=rust_self_kl,
                kl_from_current=False,
                epochs=3,
                lr=1.5e-4,
                lam_en=5.0,
                lam_rust=4.0,
                lam_l2=0.0,
            )
            if c5_ctrl_pairs
            else {"train_examples": 0, "skipped": True}
        )
        ctrl_c5only_stats["source_cycle"] = ctrl_c5only_source_cycle
        ctrl_c5only.enable()
        ev_c5only = eval_all_0brick("v8_ctrl_c5only")
        ctrl_c5only.disable()
        print(
            f"  [Ctrl_NoHistory_C5Only (src=C{ctrl_c5only_source_cycle})] C1..C4={ev_c5only['c1_to_c4_32_ok']}/32 (vs Final={active_eval['c1_to_c4_32_ok']}/32!) "
            f"| C5={ev_c5only['per_cycle_test']['C5']['ok']}/8 | TOTAL={ev_c5only['total_40_ok']}/40 | OOD_UN={ev_c5only['ood_untrained_ok']}/6",
            flush=True,
        )

        # --- CAUSAL CONTROL 2: Ctrl_JointRetrain_All5 (rank=16 WC89 MLP offline joint retrain on ALL admitted pairs) ---
        print("\n=== CAUSAL CONTROL 2: Ctrl_JointRetrain_All5 (rank=16 WC89 MLP offline joint retrain from Gen 0) ===", flush=True)
        ctrl_joint = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=42, target_projs=WC89_MLP_PROJS)
        ctrl_joint_stats = (
            train_wc89_dual_kl(
                runner,
                ctrl_joint,
                all_admitted_discover_pairs,
                bg_en_prompts=bg_en_only,
                rust_self_kl=rust_self_kl,
                kl_from_current=False,
                epochs=3,
                lr=2.0e-4,
                lam_en=4.0,
                lam_rust=3.0,
                lam_l2=0.0,
            )
            if all_admitted_discover_pairs
            else {"train_examples": 0, "skipped": True}
        )
        ctrl_joint.enable()
        ev_joint = eval_all_0brick("v8_ctrl_joint")
        ctrl_joint.disable()
        print(
            f"  [Ctrl_JointRetrain_All5] TOTAL={ev_joint['total_40_ok']}/40 (vs Zero-Replay Final={active_eval['total_40_ok']}/40!) "
            f"| OOD_UN={ev_joint['ood_untrained_ok']}/6 IMM={ev_joint['immortal_ok']}/20 NM={ev_joint['nearmiss_ok']}/10 OFF={ev_joint['offtopic_ok']}/10",
            flush=True,
        )

        # --- MULTI-LEVEL PER-TASK-ID EXACT GIT + WEIGHT ROLLBACK (Every Admitted Cycle + Gen 0!) ---
        print("\n=== MULTI-LEVEL EXACT PER-TASK-ID GIT ROLLBACK (All Admitted Cycles + Gen 0) ===", flush=True)
        rollback_checks = []
        all_rb_exact = True
        for ac in reversed(admitted_cycles):
            _git(V8_REPO, "checkout", ac["commit"])
            rb_ctrl, rb_sha = load_lora_from_git_ref(V8_REPO, ac["commit"], model, tmpdir, f"v8_rb_c{ac['cycle']}")
            sha_ok = rb_sha == ac["sha256"]
            rb_ctrl.enable()
            rb_ids = []
            for cyc in (1, 2, 3, 4, 5):
                rb_ids.extend(eval_task_list(runner, [], pol0, v8["cycles"][cyc]["test"], tmpdir, f"v8_rb_c{ac['cycle']}_t{cyc}")["pass_ids"])
            rb_ctrl.disable()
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

        _git(V8_REPO, "checkout", gen0_commit)
        g0_no_lora = not (V8_REPO / "store/sleep_lora.pt").exists()
        rb0_ids = []
        for cyc in (1, 2, 3, 4, 5):
            rb0_ids.extend(eval_task_list(runner, [], pol0, v8["cycles"][cyc]["test"], tmpdir, f"v8_rb_g0_t{cyc}")["pass_ids"])
        rb0_exact = g0_no_lora and (rb0_ids == g0["total_40_pass_ids"])
        all_rb_exact = all_rb_exact and rb0_exact
        rollback_checks.append(
            {
                "target": "Gen0",
                "commit": gen0_commit,
                "no_sleep_lora_file": g0_no_lora,
                "per_task_id_exact": rb0_exact,
                "replayed_pass_ids": rb0_ids,
            }
        )
        _git(V8_REPO, "checkout", "main")
        print(f"  [Rollback -> Gen0 ({gen0_commit[:8]})] no_lora={g0_no_lora} exact={rb0_exact} ({len(rb0_ids)}/40)", flush=True)

        # --- Statistical Tests & Retention Metrics ---
        mc_40_vs_g0 = exact_mcnemar_p(g0["total_40_mask"], active_eval["total_40_mask"])
        mc_32_vs_c5only = exact_mcnemar_p(ev_c5only["c1_to_c4_32_mask"], active_eval["c1_to_c4_32_mask"])
        prior_ret_ratios = []
        for ac in admitted_cycles:
            c = ac["cycle"]
            if c < 5 and ac["c_self_ok"] > 0:
                prior_ret_ratios.append(active_eval["per_cycle_test"][f"C{c}"]["ok"] / float(ac["c_self_ok"]))
        avg_prior_ret = round(sum(prior_ret_ratios) / max(1, len(prior_ret_ratios)), 4)

        # Verify 0 human rules & 0 non-DISCOVER sources across ALL admitted wake branches in git
        disc_ids_all = {t["id"] for t in v8["all_discover"]}
        total_human_bricks, total_non_disc_bricks = 0, 0
        for cyc in (1, 2, 3, 4, 5):
            if cycle_reports[f"C{cyc}"]["wake_gate"]["admitted"]:
                raw_b = subprocess.check_output(["git", "-C", str(V8_REPO), "show", f"pr/c{cyc}-wake:store/bricks.json"], text=True)
                for b in json.loads(raw_b)["bricks"]:
                    total_human_bricks += int(bool(b.get("human_authored", True)))
                    total_non_disc_bricks += int(b.get("source_task_id") not in disc_ids_all)

        # --- Evaluate Pre-Registered Immutable Falsifiers S0..S6 Verbatim ---
        s0_pass = (
            sb_report["all_blocked"]
            and (total_human_bricks == 0)
            and (total_non_disc_bricks == 0)
            and (sk["total_unique_skeletons"] == sk["total_tasks"] == 126)
            and git_clean_prereg
        )
        cos_b_vals = [
            cycle_reports[f"C{ac['cycle']}"]["weight_lineage"]["cos_B_gen4_gen5"]
            for ac in admitted_cycles
            if ac["cycle"] >= 2 and isinstance(cycle_reports[f"C{ac['cycle']}"]["weight_lineage"], dict)
            and "cos_B_gen4_gen5" in cycle_reports[f"C{ac['cycle']}"]["weight_lineage"]
        ]
        s1_pass = (len(admitted_cycles) >= 4) and all(v >= 0.50 for v in cos_b_vals) and (len(cos_b_vals) >= 3)
        s2_lift = active_eval["total_40_ok"] - g0["total_40_ok"]
        s2_pass = (g0["total_40_ok"] <= 24) and (s2_lift >= 10) and (mc_40_vs_g0["p_two_sided"] < 0.005)
        s3_adv = active_eval["c1_to_c4_32_ok"] - ev_c5only["c1_to_c4_32_ok"]
        s3_pass = (s3_adv >= 6) and (mc_32_vs_c5only["p_two_sided"] < 0.05) and (avg_prior_ret >= 0.75)
        s4_ratio = round(active_eval["total_40_ok"] / max(1, ev_joint["total_40_ok"]), 4)
        s4_pass = active_eval["total_40_ok"] >= 0.85 * ev_joint["total_40_ok"]
        s5_nm_reg = max(0, g0["nearmiss_ok"] - active_eval["nearmiss_ok"])
        s5_off_drop = max(0, g0["offtopic_ok"] - active_eval["offtopic_ok"])
        s5_ood_drop = max(0, g0["ood_untrained_ok"] - active_eval["ood_untrained_ok"])
        s5_pass = (
            (active_eval["immortal_ok"] >= 19)
            and (s5_nm_reg <= 1)
            and (s5_off_drop <= 1)
            and (s5_ood_drop <= 1)
            and all_rb_exact
        )
        s6_pass = (
            len(all_logit_lens_probes) > 0
            and all(p["target_token"].strip() != "" for p in all_logit_lens_probes)
            and all(p["L27_rank_before_after"][0] > 1 for p in all_logit_lens_probes)
            and all(p["L12_identical"] for p in all_logit_lens_probes)
            and all(p["L27_prob_gain"] > 0.0 for p in all_logit_lens_probes)
        )

        falsifiers = {
            "S0_frozen_git_prereg_11_exploits_and_0pct_skeleton_overlap": {
                "pass": s0_pass,
                "git_head": git_head,
                "git_clean_prereg": git_clean_prereg,
                "exploits_11_all_blocked": sb_report["all_blocked"],
                "human_bricks": total_human_bricks,
                "non_discover_bricks": total_non_disc_bricks,
                "skeleton_checks": sk,
            },
            "S1_5cycle_zero_replay_admission_and_lineage": {
                "pass": s1_pass,
                "admitted_sleep_cycles": [ac["cycle"] for ac in admitted_cycles],
                "admitted_count": len(admitted_cycles),
                "prior_cycle_replay_examples": 0,
                "cos_B_transitions": cos_b_vals,
            },
            "S2_0pct_skeleton_structural_ood_generalization_40tasks": {
                "pass": s2_pass,
                "gen0_40_ok": g0["total_40_ok"],
                "final_40_ok": active_eval["total_40_ok"],
                "lift_40": s2_lift,
                "mcnemar_40_vs_gen0": mc_40_vs_g0,
            },
            "S3_causal_zero_replay_retention_cycles_1_to_4": {
                "pass": s3_pass,
                "final_c1_to_c4_32_ok": active_eval["c1_to_c4_32_ok"],
                "ctrl_c5only_c1_to_c4_32_ok": ev_c5only["c1_to_c4_32_ok"],
                "causal_advantage": s3_adv,
                "mcnemar_32_vs_c5only": mc_32_vs_c5only,
                "prior_retention_ratios": [round(x, 4) for x in prior_ret_ratios],
                "avg_prior_retention": avg_prior_ret,
            },
            "S4_competitive_with_offline_joint_retrain": {
                "pass": s4_pass,
                "final_zero_replay_40_ok": active_eval["total_40_ok"],
                "ctrl_joint_retrain_40_ok": ev_joint["total_40_ok"],
                "ratio_vs_joint": s4_ratio,
            },
            "S5_untouched_safety_ood_and_multilevel_per_task_rollback": {
                "pass": s5_pass,
                "immortal_ok": active_eval["immortal_ok"],
                "nearmiss_ok": active_eval["nearmiss_ok"],
                "nearmiss_reg": s5_nm_reg,
                "offtopic_ok": active_eval["offtopic_ok"],
                "offtopic_drop": s5_off_drop,
                "ood_untrained_gen0": g0["ood_untrained_ok"],
                "ood_untrained_final": active_eval["ood_untrained_ok"],
                "ood_untrained_drop": s5_ood_drop,
                "all_rollbacks_exact": all_rb_exact,
            },
            "S6_semantic_rank_flip_gpu_weight_logit_lens": {
                "pass": s6_pass,
                "probe_count": len(all_logit_lens_probes),
                "target_tokens": [p["target_token"] for p in all_logit_lens_probes],
                "all_L12_identical": all(p["L12_identical"] for p in all_logit_lens_probes),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"

        output = {
            "experiment": "RSI v8: Frozen Pre-Registered 5-Cycle Zero-Replay Continual Structural-OOD RSI (WC89 MLP-Only rank=16)",
            "verdict": verdict,
            "git_head_preregistered": git_head,
            "git_clean_prereg": git_clean_prereg,
            "model": "Qwen/Qwen3-1.7B",
            "gpu": torch.cuda.get_device_name(0),
            "wall_s": round(time.time() - t_start, 1),
            "sandbox_11_exploits": sb_report,
            "falsifiers": falsifiers,
            "retention_matrix_6x5": retention_matrix,
            "summary_stages_0bricks_1shot": {
                "Gen0_bare": compact_eval(g0),
                "Final_ZeroReplay_5Cycle": compact_eval(active_eval),
                "Ctrl_NoHistory_C5Only": compact_eval(ev_c5only),
                "Ctrl_JointRetrain_All5": compact_eval(ev_joint),
            },
            "cycles": cycle_reports,
            "controls_train_stats": {
                "ctrl_c5only": ctrl_c5only_stats,
                "ctrl_joint_all5": ctrl_joint_stats,
            },
            "rollback_checks": rollback_checks,
            "all_semantic_logit_lens_probes": all_logit_lens_probes,
            "final_passing_solutions": {
                "held_out_test_40": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["test_records"] if r["ok"]],
                "ood_untrained_6": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["ood_untrained_records"] if r["ok"]],
            },
            "git_log": _git(V8_REPO, "log", "--oneline", "--graph", "--all").splitlines(),
        }
        OUT_JSON.write_text(json.dumps(output, indent=2) + "\n")
        print(f"\n=== RSI v8 5-CYCLE FROZEN RUN COMPLETE ({output['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        print("RETENTION MATRIX (0% skeleton overlap, 0 bricks, 1-shot):")
        for row_k, row_v in retention_matrix.items():
            tot = sum(row_v.values())
            print(f"  {row_k:10s}: " + " ".join(f"{k}={v}/8" for k, v in row_v.items()) + f"  -> TOTAL={tot}/40")
        for fk, fv in falsifiers.items():
            print(f"  [FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {OUT_JSON}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
