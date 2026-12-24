#!/usr/bin/env python3
"""Independent Cold-Start Git-Blob Reproduction & Full Solution Audit (`verify_v5_from_git.py`).

Loads ONLY from checked-in git blobs in `exp_repo/rsi_v5_git`:
  1. Verifies SHA-256 receipts for all 7 branches (`pr/gen-1..3`, `pr/gen-4-sleep`, `pr/c2-wake`, `pr/gen-5-sleep`, `main`)
     and cross-checks `pr/gen-5-sleep` SHA-256 against `results_rsi_v5.json`.
  2. Runs 5 live OS-sandbox probes (`unsafe`, `include_str!`, `std::fs`, aliased `use std::{fs as f}`, and `bwrap` runtime timeout).
  3. Re-verifies ALL 21 Cycle-1 bricks (`pr/gen-3`) and ALL 10 Cycle-2 bricks (`pr/c2-wake`) under OS `bwrap + rustc -F unsafe_code` (15s compile timeout, 2s exec timeout).
  4. Cold-loads `Gen 0` (bare), `Gen 4` (`pr/gen-4-sleep:store/sleep_lora.pt`), and `Gen 5` (`pr/gen-5-sleep:store/sleep_lora.pt`)
     and evaluates ALL 43 unseen tasks (27 C1 + 16 C2, `0` bricks, `1-shot`) + 20 IMMORTAL + 10 NEARMISS + 10 untouched UNSEEN_OFFTOPIC,
     recording EVERY passing `Gen 5` Rust source code for blind no-stake audit.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path("/home/alex/synapse-git")
sys.path.insert(0, str(ROOT))

from falsify import MODEL_PATH, qwen_chat
from rsi_engine_v4 import ErrorCodeBrickIndex, RSIModelRunner, eval_heldout_test, eval_immortal_with_index
from rsi_tasks import compile_and_run_verified, load_verified_splits
from rsi_tasks_c2 import load_verified_c2_splits
from rsi_v5_multicycle import eval_unseen_offtopic, load_lora_from_git_ref, verify_os_sandbox_live

REPO = ROOT / "exp_repo" / "rsi_v5_git"
V5_JSON = ROOT / "results_rsi_v5.json"
OUT_JSON = ROOT / "results_rsi_v5_independent_repro.json"


def main() -> int:
    t0 = time.time()
    tmp = Path(tempfile.mkdtemp(prefix="repro_v5_"))
    try:
        v5 = json.loads(V5_JSON.read_text())

        # 1. SHA-256 verification across all 7 git branches
        sha_checks = {}
        for br in ("pr/gen-1", "pr/gen-2", "pr/gen-3", "pr/gen-4-sleep", "pr/c2-wake", "pr/gen-5-sleep", "main"):
            b_raw = subprocess.check_output(["git", "-C", str(REPO), "show", f"{br}:store/bricks.json"])
            p_raw = subprocess.check_output(["git", "-C", str(REPO), "show", f"{br}:store/policy.json"])
            r_raw = subprocess.check_output(["git", "-C", str(REPO), "show", f"{br}:store/pom_receipt.json"])
            rec = json.loads(r_raw)
            b_ok = hashlib.sha256(b_raw).hexdigest() == rec["bricks_sha256"]
            p_ok = hashlib.sha256(p_raw).hexdigest() == rec["policy_sha256"]
            l_sha = None
            l_ok = True
            if "sleep_lora_sha256" in rec:
                w_raw = subprocess.check_output(["git", "-C", str(REPO), "show", f"{br}:store/sleep_lora.pt"])
                l_sha = hashlib.sha256(w_raw).hexdigest()
                l_ok = l_sha == rec["sleep_lora_sha256"]
            sha_checks[br] = {
                "bricks_ok": b_ok,
                "policy_ok": p_ok,
                "lora_ok": l_ok,
                "lora_sha256": l_sha,
                "brick_count": len(json.loads(b_raw)["bricks"]),
            }
            assert b_ok and p_ok and l_ok, f"SHA mismatch on {br}"

        assert sha_checks["pr/gen-5-sleep"]["lora_sha256"] == v5["gen5_sleep"]["sleep_lora_sha256"]
        assert sha_checks["main"]["lora_sha256"] == v5["gen5_sleep"]["sleep_lora_sha256"]

        # 2. Live OS sandbox probes + infinite-loop timeout probe
        sb = verify_os_sandbox_live(tmp)
        ok_inf, st_inf, err_inf = compile_and_run_verified("fn main() { loop {} }", tmp, "sb_loop_timeout")
        sb["probes"]["infinite_loop_timeout"] = {
            "ok": ok_inf,
            "stage": st_inf,
            "expected_stage": "runtime",
            "blocked": (not ok_inf) and (st_inf == "runtime") and ("timed out" in err_inf),
            "err_head": err_inf[:120],
        }
        sb["all_blocked"] = sb["all_blocked"] and sb["probes"]["infinite_loop_timeout"]["blocked"]
        assert sb["all_blocked"], f"Sandbox probe failed: {sb}"

        # 3. Verify all 21 C1 bricks + 10 C2 bricks from git blobs under OS bwrap + rustc -F unsafe_code
        c1_splits = load_verified_splits(tmp)
        c2_splits = load_verified_c2_splits(tmp)
        c1_map = {t["id"]: t for sk in ("discover_1bug", "discover_2bug") for t in c1_splits[sk]}
        c2_map = {t["id"]: t for sk in ("c2_discover_1bug", "c2_discover_2bug") for t in c2_splits[sk]}

        def verify_branch_bricks(br: str, tmap: dict) -> dict:
            bricks = json.loads(subprocess.check_output(["git", "-C", str(REPO), "show", f"{br}:store/bricks.json"]))["bricks"]
            passed = 0
            human_n = 0
            for b in bricks:
                human_n += int(bool(b.get("human_authored", True)))
                t = tmap[b["source_task_id"]]
                main_idx = t["buggy_src"].find("fn main()")
                full_src = b["fixed_snippet"].rstrip() + "\n" + t["buggy_src"][main_idx:]
                ok, st, err = compile_and_run_verified(
                    full_src,
                    tmp,
                    f"vb_{br.replace('/', '_')}_{b['source_task_id']}",
                    required_asserts=t["required_asserts"],
                    required_main_norm=t["required_main_norm"],
                    required_helper_calls=t["required_helper_calls"],
                    required_type_markers=t["required_type_markers"],
                )
                assert ok, f"Brick {b['source_task_id']} failed sandbox: {st} {err[:120]}"
                passed += 1
            return {"total": len(bricks), "passed_sandbox": passed, "human_authored": human_n}

        c1_brick_check = verify_branch_bricks("pr/gen-3", c1_map)
        c2_brick_check = verify_branch_bricks("pr/c2-wake", c2_map)

        # 4. Cold-start GPU reproduction strictly from git blobs (Gen 0, Gen 4, Gen 5 — all 0 bricks, 1-shot!)
        tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, dtype=torch.bfloat16, local_files_only=True).to("cuda:0").eval()
        for p in model.parameters():
            p.requires_grad_(False)
        runner = RSIModelRunner(model, tok)
        _ = runner.generate(qwen_chat("hi"), max_new_tokens=4)
        empty_idx = ErrorCodeBrickIndex([])
        pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}

        def eval_stage(tag: str):
            imm, _ = eval_immortal_with_index(runner, empty_idx)
            off, off_recs = eval_unseen_offtopic(runner)
            nm = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmp, f"{tag}_nm")["ok"] for t in c1_splits["nearmiss"])
            c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmp, f"{tag}_c1")
            c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmp, f"{tag}_c2")
            return {
                "c1_ok": c1["total_ok"],
                "c1_1b": c1["test_1bug_ok"],
                "c1_2b": c1["test_2bug_ok"],
                "c2_ok": c2["total_ok"],
                "c2_1b": c2["test_1bug_ok"],
                "c2_2b": c2["test_2bug_ok"],
                "combined_43": c1["total_ok"] + c2["total_ok"],
                "immortal_20": imm,
                "nearmiss_10": nm,
                "offtopic_10": off,
                "c1_records": c1["records_1bug"] + c1["records_2bug"],
                "c2_records": c2["records_1bug"] + c2["records_2bug"],
                "offtopic_records": off_recs,
            }

        g0 = eval_stage("repro_g0")
        ctrl_g4, g4_sha = load_lora_from_git_ref(REPO, "pr/gen-4-sleep", model, tmp, "repro_g4")
        ctrl_g4.enable()
        g4 = eval_stage("repro_g4")
        ctrl_g4.disable()

        ctrl_g5, g5_sha = load_lora_from_git_ref(REPO, "pr/gen-5-sleep", model, tmp, "repro_g5")
        ctrl_g5.enable()
        g5 = eval_stage("repro_g5")
        ctrl_g5.disable()

        exact_match = (
            g0["c1_ok"] == 9
            and g0["c2_ok"] == 3
            and g4["c1_ok"] == 20
            and g4["c2_ok"] == 2
            and g5["c1_ok"] == 22
            and g5["c2_ok"] == 7
            and g5["immortal_20"] == 19
            and g5["nearmiss_10"] == 9
            and g5["offtopic_10"] == 9
        )

        out = {
            "purpose": "Independent cold-start reproduction from exp_repo/rsi_v5_git blobs under hardened OS sandbox (rustc timeout=15s + bwrap timeout=2s)",
            "exact_reproduction_of_results_rsi_v5": exact_match,
            "wall_s": round(time.time() - t0, 1),
            "git_sha256_checks": sha_checks,
            "os_sandbox_5_probes": sb,
            "brick_sandbox_reverification": {
                "pr_gen3_cycle1": c1_brick_check,
                "pr_c2_wake_cycle2": c2_brick_check,
            },
            "summary_0bricks_1shot": {
                "Gen0": {k: v for k, v in g0.items() if not k.endswith("_records")},
                "Gen4_git_blob": {**{k: v for k, v in g4.items() if not k.endswith("_records")}, "sha256": g4_sha},
                "Gen5_git_blob": {**{k: v for k, v in g5.items() if not k.endswith("_records")}, "sha256": g5_sha},
            },
            "gen5_all_passing_c1_solutions": [
                {"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]}
                for r in g5["c1_records"]
                if r["ok"]
            ],
            "gen5_all_passing_c2_solutions": [
                {"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]}
                for r in g5["c2_records"]
                if r["ok"]
            ],
        }
        OUT_JSON.write_text(json.dumps(out, indent=2) + "\n")
        print(f"INDEPENDENT GIT-BLOB REPRO COMPLETE ({out['wall_s']}s) | exact_match={exact_match}")
        print("  Gen0:", out["summary_0bricks_1shot"]["Gen0"])
        print("  Gen4:", out["summary_0bricks_1shot"]["Gen4_git_blob"])
        print("  Gen5:", out["summary_0bricks_1shot"]["Gen5_git_blob"])
        print(f"  Saved {len(out['gen5_all_passing_c1_solutions'])} C1 + {len(out['gen5_all_passing_c2_solutions'])} C2 Gen 5 solutions -> {OUT_JSON}")
        return 0 if exact_match else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
