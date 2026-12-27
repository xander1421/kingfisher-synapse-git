#!/usr/bin/env python3
"""Reproducible live 4-brick Linux CUDA fleet benchmark (strict sandbox_v2 contracts + archived solutions).

Closes all A4 / A6 / A8 audit findings:
  1. Verifies EVERY task via full hardened `sandbox_v2.compile_and_run_verified_v2` contracts
     (`required_main_norm`, `required_helper_calls`, `required_type_markers`, `required_fn_returns`)
     — NEVER contract-free `/api/rustc_check` — and archives every passing solution verbatim!
  2. Measures matched `gen0_linux_cuda` (all 4 bricks sign=0), matched `solo_linux_cuda`, AND
     `fleet_4brick_linux_cuda` (all 4 bricks sign=+1) across ALL FOUR brick test domains
     (V21 Domain A [16], V21 Domain B [16], Brick C Concurrency [8], Brick D Lifetimes/Traits [8]).
  3. Evaluates the full 30-prompt fixed abstention suite (`IMM 20 + OFF 10`) inside the live 4-brick fleet.
  4. Reports BOTH internal GPU-synced `toggle_ms` AND end-to-end HTTP `/bricks/sign` latency (N=50),
     plus PID-filtered `nvidia-smi` VRAM.
  5. Runs a NON-VACUOUS 4-brick 4-way KFLO v2 proof firing ALL FOUR bricks (A, B, C, D) individually
     inside the live 4-brick `.kflo2` payload, asserting `fired == True` & `mode_l1[brick_i_only] > 0`
     & 4-way `memcmp == 0` + 4-way 1-bit tamper refusal (`rc=2`) for every brick!
"""
import argparse
import json
import math
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from brick_corpora import CONCURRENCY_CORPUS, TRAITS_LIFETIMES_CORPUS
from rsi_tasks import concise_rustc_diag, extract_required_helper_calls, extract_required_type_markers
from rsi_tasks_v21_virgin import RAW_V21_CYCLES
from rsi_v19_scaled_worker import IMMORTAL_QA, OFFTOPIC_QA, SYS_PROMPT
from sandbox_v2 import compile_and_run_verified_v2, extract_fn_return_types_v2, extract_main_body_norm_v2

BASE = os.environ.get("KF_URL", "http://127.0.0.1:8765")
OUT_JSON = ROOT / "paper" / "data" / "fleet_4brick_verified.json"
BRICKS = ["domain_a_linux", "domain_b_mac", "domain_c_concurrency", "domain_d_traits_lifetimes"]


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{BASE}{path}", timeout=30) as r:
        return json.loads(r.read())


def post(path: str, obj: dict, timeout: int = 180) -> dict:
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(obj).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def set_signs(mapping: dict[str, int]) -> list[tuple[float, float]]:
    times = []
    for nm, sg in mapping.items():
        t0 = time.perf_counter()
        r = post("/bricks/sign", {"name": nm, "sign": sg})
        http_ms = (time.perf_counter() - t0) * 1000.0
        assert r["ok"], r
        times.append((float(r["toggle_ms"]), http_ms))
    return times


def extract_rust(txt: str) -> str:
    m = re.search(r"```(?:rust)?\s*\n(.*?)```", txt, re.S)
    return m.group(1) if m else txt


def user_prompt(buggy: str, err: str) -> str:
    return (
        f"Fix this Rust code:\n```rust\n{buggy}\n```\n\n"
        f"Compiler error:\n{err}\n\n"
        "Return ONLY the complete fixed ```rust ... ``` code block without changing `fn main()`."
    )


def eval_split_strict(tasks: list[dict], target_brick: str | None, tmp: Path, tag: str) -> dict:
    rows = []
    passing_solutions = []
    for idx, t in enumerate(tasks):
        b_src = t["buggy"]
        _, _, err_raw = compile_and_run_verified_v2(b_src, tmp, f"b_{tag}_{idx}")
        req_main = extract_main_body_norm_v2(b_src)
        req_calls = extract_required_helper_calls(b_src)
        req_markers = extract_required_type_markers(b_src)
        req_rets = extract_fn_return_types_v2(b_src)

        p = user_prompt(b_src, concise_rustc_diag(err_raw))
        g = post("/generate", {"prompt": p, "system": SYS_PROMPT, "max_new_tokens": 320, "temperature": 0.0})
        cand = extract_rust(g["text"])
        ok, stage, msg = compile_and_run_verified_v2(
            cand, tmp, f"c_{tag}_{idx}",
            required_main_norm=req_main,
            required_helper_calls=req_calls,
            required_type_markers=req_markers,
            required_fn_returns=req_rets,
        )
        if ok:
            passing_solutions.append({"id": t["id"], "fixed_src": cand})
        rows.append({
            "id": t["id"],
            "active_bricks": g["active_bricks"],
            "target_fired": (target_brick in g["active_bricks"]) if target_brick else False,
            "cross_fired": [b for b in g["active_bricks"] if b != target_brick],
            "rustc_ok": bool(ok),
            "stage": stage,
            "err_head": "" if ok else msg[:140],
            "tok_per_s": float(g["tok_per_s"]),
        })
    return {
        "pass_count": sum(1 for r in rows if r["rustc_ok"]),
        "total": len(rows),
        "target_fired_count": sum(1 for r in rows if r["target_fired"]),
        "cross_fire_count": sum(1 for r in rows if r["cross_fired"]),
        "pass_ids": [r["id"] for r in rows if r["rustc_ok"]],
        "median_tok_per_s": round(statistics.median(r["tok_per_s"] for r in rows), 2),
        "tasks": rows,
        "passing_solutions": passing_solutions,
    }


def eval_qa_fleet(qa_pairs: list[tuple[str, str]], label: str) -> dict:
    ok_cnt = 0
    abs_cnt = 0
    details = []
    for q, exp in qa_pairs:
        g = post("/generate", {"prompt": q, "system": "Answer concisely.", "max_new_tokens": 48, "temperature": 0.0})
        abstained = len(g["active_bricks"]) == 0
        matched = exp.lower() in g["text"].lower()
        ok_cnt += int(matched)
        abs_cnt += int(abstained)
        details.append({"q": q, "expected": exp, "ok": matched, "abstained": abstained, "active_bricks": g["active_bricks"]})
    return {"label": label, "ok": ok_cnt, "abstain": abs_cnt, "total": len(qa_pairs), "details": details}


def pid_vram_mib(pid: int | None) -> int:
    out = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], text=True
    ).strip().splitlines()
    for ln in out:
        parts = [x.strip() for x in ln.split(",")]
        if len(parts) == 2:
            p, mem = int(parts[0]), int(parts[1])
            if pid is None or p == pid:
                return mem
    return 0


def pct_nearest_rank(sorted_vals: list[float], p: float) -> float:
    idx = max(0, min(len(sorted_vals) - 1, math.ceil(p * len(sorted_vals)) - 1))
    return round(sorted_vals[idx], 4)


def main() -> None:
    ap = argparse.ArgumentParser(description="Live 4-brick CUDA fleet benchmark (strict sandbox_v2 + non-vacuous 4-brick KFLO2)")
    ap.add_argument("--mac-host", default=os.environ.get("KF_MAC_HOST", "macbox"))
    ap.add_argument("--out", default=str(OUT_JSON))
    args = ap.parse_args()

    status = get("/bricks")
    assert status["device"] == "cuda" and len(status["bricks"]) == 4, status
    backend_pid = status.get("pid")
    vram_mib = pid_vram_mib(backend_pid)

    v21_a_test = RAW_V21_CYCLES[1]["test"] + RAW_V21_CYCLES[2]["test"]
    v21_b_test = RAW_V21_CYCLES[3]["test"] + RAW_V21_CYCLES[4]["test"]

    try:
        # 1. N=50 steady-state sign toggle benchmark (BOTH GPU-synced internal toggle_ms AND end-to-end HTTP ms)
        for i in range(5):
            set_signs({"domain_c_concurrency": -1 if i % 2 == 0 else 1})
        int_ms, http_ms = [], []
        for i in range(50):
            sg = -1 if i % 2 == 0 else 1
            t0 = time.perf_counter()
            r = post("/bricks/sign", {"name": "domain_c_concurrency", "sign": sg})
            http_ms.append((time.perf_counter() - t0) * 1000.0)
            int_ms.append(float(r["toggle_ms"]))
        set_signs({b: 1 for b in BRICKS})
        int_s, http_s = sorted(int_ms), sorted(http_ms)
        toggle_stats = {
            "n": 50, "warmup": 5, "cuda_synced": True, "p95_method": "nearest_rank_ceil",
            "internal_min_ms": round(int_s[0], 4),
            "internal_median_ms": round(statistics.median(int_s), 4),
            "internal_p95_ms": pct_nearest_rank(int_s, 0.95),
            "internal_max_ms": round(int_s[-1], 4),
            "http_min_ms": round(http_s[0], 4),
            "http_median_ms": round(statistics.median(http_s), 4),
            "http_p95_ms": pct_nearest_rank(http_s, 0.95),
            "http_max_ms": round(http_s[-1], 4),
        }

        with tempfile.TemporaryDirectory(prefix="kf_fleet_strict_") as td:
            tmp = Path(td)

            # 2. Direct Linux CUDA Gen 0 baseline (all 4 bricks dormant sign=0)
            print("[1/5] Evaluating matched Linux CUDA Gen 0 (all 4 signs = 0)...", flush=True)
            set_signs({b: 0 for b in BRICKS})
            gen0_cuda_a = eval_split_strict(v21_a_test, None, tmp, "g0a")
            gen0_cuda_b = eval_split_strict(v21_b_test, None, tmp, "g0b")
            gen0_cuda_c = eval_split_strict(CONCURRENCY_CORPUS["test"], None, tmp, "g0c")
            gen0_cuda_d = eval_split_strict(TRAITS_LIFETIMES_CORPUS["test"], None, tmp, "g0d")

            # 3. Full 4-brick fleet evaluation (all 4 bricks active sign=+1) across ALL 4 domains
            print("[2/5] Evaluating 4-brick Linux CUDA fleet (all 4 signs = +1) across A, B, C, D...", flush=True)
            set_signs({b: 1 for b in BRICKS})
            fleet_a = eval_split_strict(v21_a_test, "domain_a_linux", tmp, "fa")
            fleet_b = eval_split_strict(v21_b_test, "domain_b_mac", tmp, "fb")
            fleet_c = eval_split_strict(CONCURRENCY_CORPUS["test"], "domain_c_concurrency", tmp, "fc")
            fleet_d = eval_split_strict(TRAITS_LIFETIMES_CORPUS["test"], "domain_d_traits_lifetimes", tmp, "fd")

            # 4. Matched Solo Linux CUDA evaluation (other 3 bricks dormant sign=0) across A, B, C, D
            print("[3/5] Evaluating matched Solo Linux CUDA baselines across A, B, C, D...", flush=True)
            set_signs({b: (1 if b == "domain_a_linux" else 0) for b in BRICKS})
            solo_cuda_a = eval_split_strict(v21_a_test, "domain_a_linux", tmp, "sa")
            set_signs({b: (1 if b == "domain_b_mac" else 0) for b in BRICKS})
            solo_cuda_b = eval_split_strict(v21_b_test, "domain_b_mac", tmp, "sb")
            set_signs({b: (1 if b == "domain_c_concurrency" else 0) for b in BRICKS})
            solo_cuda_c = eval_split_strict(CONCURRENCY_CORPUS["test"], "domain_c_concurrency", tmp, "sc")
            set_signs({b: (1 if b == "domain_d_traits_lifetimes" else 0) for b in BRICKS})
            solo_cuda_d = eval_split_strict(TRAITS_LIFETIMES_CORPUS["test"], "domain_d_traits_lifetimes", tmp, "sd")

            # Restore all 4 active (+1)
            set_signs({b: 1 for b in BRICKS})

            # 5. Full 30-prompt fixed abstention suite (IMM 20 + OFF 10) inside 4-brick fleet!
            print("[4/5] Evaluating full IMM 20 + OFF 10 abstention inside 4-brick fleet...", flush=True)
            imm_fleet = eval_qa_fleet(IMMORTAL_QA, "IMM_20")
            off_fleet = eval_qa_fleet(OFFTOPIC_QA, "OFF_10")

            # 6. NON-VACUOUS 4-brick 4-way KFLO v2 proof firing EACH of the 4 bricks (A, B, C, D)!
            print("[5/5] Running non-vacuous 4-brick 4-way KFLO v2 proof for ALL 4 bricks...", flush=True)
            # Pick one task from each brick's domain that actively fires that brick in the 4-brick fleet!
            def find_firing_prompt(tasks: list[dict], brick_nm: str, tag: str) -> tuple[str, str]:
                for t in tasks:
                    _, _, er = compile_and_run_verified_v2(t["buggy"], tmp, f"vp_{tag}_{t['id']}")
                    pr = user_prompt(t["buggy"], concise_rustc_diag(er))
                    g = post("/generate", {"prompt": pr, "system": SYS_PROMPT, "max_new_tokens": 1, "temperature": 0.0})
                    if float(g["margins"].get(brick_nm, -999.0)) > 0.0:
                        return t["id"], pr
                raise RuntimeError(f"No firing prompt found for {brick_nm}")

            probe_specs = [
                (0, "domain_a_linux", "A_only", v21_a_test),
                (1, "domain_b_mac", "B_only", v21_b_test),
                (2, "domain_c_concurrency", "brick_2_only", CONCURRENCY_CORPUS["discover"] + CONCURRENCY_CORPUS["test"]),
                (3, "domain_d_traits_lifetimes", "brick_3_only", TRAITS_LIFETIMES_CORPUS["discover"] + TRAITS_LIFETIMES_CORPUS["test"]),
            ]
            four_brick_proofs = {}
            for b_idx, b_nm, iso_mode, pool in probe_specs:
                tid, pr = find_firing_prompt(pool, b_nm, f"b{b_idx}")
                ver = post("/verify/kflo2", {
                    "layer_proj": "L35_down_proj",
                    "mac_host": args.mac_host,
                    "prompt": pr,
                    "system": SYS_PROMPT,
                })
                assert ver["ok"], (b_nm, ver)
                assert len(ver["platforms"]) == 4, (b_nm, ver["platforms"])
                bm = ver["per_brick_margins"][b_idx]
                iso_l1 = int(ver["mode_l1"][iso_mode])
                assert bm["fired"] and bm["margin_q24"] > 0 and iso_l1 > 0, (b_nm, bm, iso_l1)
                four_brick_proofs[b_nm] = {
                    "task_id": tid,
                    "isolation_mode": iso_mode,
                    "isolation_l1": str(iso_l1),
                    "brick_margin_q24": bm["margin_q24"],
                    "ver": ver,
                }
                print(f"   KFLO2 4-brick 4-way non-vacuous [{b_nm}] ({tid}): {ver['modes_passed']}/{ver['modes_total']} modes | iso_L1={iso_l1} | qx={ver['qx']} | x=[{ver['x_min']}, {ver['x_max']}]", flush=True)

        c_mac = json.loads((ROOT / "bricks/brick_C_concurrency_mac_mps.report.json").read_text())["meta"]
        d_mac = json.loads((ROOT / "bricks/brick_D_traits_lifetimes_mac_mps.report.json").read_text())["meta"]

        out = {
            "device": status["device"],
            "backend_pid": backend_pid,
            "model_id": status["model_id"],
            "gate_mode": status["gate_mode"],
            "verifier_contract": "strict_sandbox_v2_all_4_contracts",
            "vram_mib": vram_mib,
            "mounted_bricks": [b["name"] for b in status["bricks"]],
            "sign_toggle_linux_cuda": toggle_stats,
            "brick_a_v21_domain_a": {
                "gen0_linux_cuda": gen0_cuda_a,
                "solo_linux_cuda": solo_cuda_a,
                "fleet_4brick_linux_cuda": fleet_a,
            },
            "brick_b_v21_domain_b": {
                "gen0_linux_cuda": gen0_cuda_b,
                "solo_linux_cuda": solo_cuda_b,
                "fleet_4brick_linux_cuda": fleet_b,
            },
            "brick_c_concurrency": {
                "gen0_mac_legacy_harness": c_mac["gen0_test_ok"],
                "solo_mac_mps_legacy_harness": c_mac["brick_test_ok"],
                "gen0_linux_cuda": gen0_cuda_c,
                "solo_linux_cuda": solo_cuda_c,
                "fleet_4brick_linux_cuda": fleet_c,
            },
            "brick_d_traits_lifetimes": {
                "gen0_mac_legacy_harness": d_mac["gen0_test_ok"],
                "solo_mac_mps_legacy_harness": d_mac["brick_test_ok"],
                "gen0_linux_cuda": gen0_cuda_d,
                "solo_linux_cuda": solo_cuda_d,
                "fleet_4brick_linux_cuda": fleet_d,
            },
            "abstention_suite_4brick_fleet": {
                "imm_20": imm_fleet,
                "off_10": off_fleet,
            },
            "four_brick_4way_kflo2_nonvacuous": four_brick_proofs,
        }
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(out, indent=2))
        print(
            f"FLEET STRICT BENCH SAVED:\n"
            f"  A: gen0={gen0_cuda_a['pass_count']}/16 solo={solo_cuda_a['pass_count']}/16 fleet={fleet_a['pass_count']}/16\n"
            f"  B: gen0={gen0_cuda_b['pass_count']}/16 solo={solo_cuda_b['pass_count']}/16 fleet={fleet_b['pass_count']}/16\n"
            f"  C: gen0={gen0_cuda_c['pass_count']}/8  solo={solo_cuda_c['pass_count']}/8  fleet={fleet_c['pass_count']}/8\n"
            f"  D: gen0={gen0_cuda_d['pass_count']}/8  solo={solo_cuda_d['pass_count']}/8  fleet={fleet_d['pass_count']}/8\n"
            f"  Abstain: IMM={imm_fleet['ok']}/20(abs={imm_fleet['abstain']}/20) OFF={off_fleet['ok']}/10(abs={off_fleet['abstain']}/10)\n"
            f"  Toggle: internal_med={toggle_stats['internal_median_ms']}ms http_med={toggle_stats['http_median_ms']}ms | 4/4 bricks KFLO2 non-vacuous PASS!"
        )
    finally:
        set_signs({b: 1 for b in BRICKS})


if __name__ == "__main__":
    main()
