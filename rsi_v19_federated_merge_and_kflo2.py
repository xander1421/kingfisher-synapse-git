#!/usr/bin/env python3
"""Federated Hot-Plug Multi-Brick Merge (Linux CUDA Brick A + Mac M4 Pro MPS Brick B) + S283 KFLO v2 3-Way Cross-ISA Proof.

Loads TWO independently trained `.kfbrick` v3 modules born on DIFFERENT hardware architectures:
  - `brick_A_linux_cuda.kfbrick` (trained on Linux x86-64 RTX 4070 Ti SUPER CUDA, Cycles 1..2 only)
  - `brick_B_mac_mps.kfbrick`    (trained on macOS ARM64 Apple M4 Pro Metal MPS, Cycles 3..5 only)
and mounts BOTH simultaneously on the frozen `Qwen/Qwen3.5-4B` BF16 anchor with ZERO joint retraining!

Then packs BOTH REAL bricks + REAL `Qwen3.5-4B` `L16` activations into `.kflo2` and proves `memcmp == 0`
across Linux x86-64 CPU (`kflo2_cpu`), Linux CUDA GPU (`kflo2_cuda`), and macOS ARM64 (`kflo2_arm64` via SSH).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import torch

from kfbrick_scaled import (
    ScaledMultiBrickRouter,
    default_layer_split,
    extract_router_state,
    get_decoder_layers,
    load_scaled_kfbrick,
    load_scaled_model,
)
from rsi_v19_scaled_worker import (
    BG_CALIB_TEXTS,
    IMMORTAL_QA,
    OFFTOPIC_QA,
    build_chat_prompt,
    build_task_prompt,
    eval_qa_set,
    eval_tasks_batched,
    evict_page_cache,
    load_v19_tasks_v2,
    mcnemar_exact,
)


def run_s283_kflo2_3way_proof(
    brick_a_path: Path,
    brick_b_path: Path,
    model,
    tok,
    device: torch.device,
    router_layer: int,
    start_layer: int,
    mu_bg: torch.Tensor,
    sample_prompt: str,
    tmpdir: Path,
    mac_host: str = "macbox",
) -> Dict:
    """Pack REAL federated bricks A+B into `.kflo2` and prove 3-way Linux-x86 == Linux-CUDA == Mac-ARM64 `memcmp == 0`."""
    kflo_dir = Path("/home/alex/synapse-git/s283_kflo2")
    layer_key = f"L{start_layer}_gate_proj"
    kflo2_file = tmpdir / "federated_qwen35_ab.kflo2"
    subprocess.run(
        [
            "/home/alex/Projects/2ndme/.venv/bin/python3",
            str(kflo_dir / "pack_kfbrick_to_kflo2.py"),
            str(kflo2_file),
            layer_key,
            str(brick_a_path),
            str(brick_b_path),
        ],
        check=True,
    )

    # Extract REAL `Qwen3.5-4B` L_router activation `u` AND REAL `start_layer` MLP input `x` on `sample_prompt`!
    u_real = extract_router_state(model, tok, sample_prompt, router_layer)
    layers = get_decoder_layers(model)
    cap_x: List[torch.Tensor] = []

    def _x_hk(_m, inp, _out):
        cap_x.append(inp[0][0, -1, :].detach().float().cpu())

    hnd = layers[start_layer].mlp.gate_proj.register_forward_hook(_x_hk)
    try:
        ids = tok(sample_prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
        with torch.no_grad():
            _ = model(input_ids=ids, use_cache=False)
    finally:
        hnd.remove()
    x_real = cap_x[0]

    Q24 = float(1 << 24)
    def to_i32(t: torch.Tensor) -> np.ndarray:
        return np.clip(np.rint(t.double().numpy() * Q24), -(1 << 31), (1 << 31) - 1).astype("<i4")

    in_bin = tmpdir / "real_qwen35_state.bin"
    in_bin.write_bytes(to_i32(u_real).tobytes() + to_i32(mu_bg).tobytes() + to_i32(x_real).tobytes())

    # Copy `.kflo2` + `real_qwen35_state.bin` to Mac M4 Pro
    subprocess.run(["scp", "-q", str(kflo2_file), str(in_bin), f"{mac_host}:~/synapse-git/s283_kflo2_sync/"], check=True)

    modes = [
        ("active_both", "1,1"),
        ("active_A_only", "1,0"),
        ("active_B_only", "0,1"),
        ("dormant_both", "0,0"),
        ("negmem_B", "1,-1"),
        ("negmem_both", "-1,-1"),
    ]
    mode_results = {}
    out_arrays = {}

    for mname, sign_csv in modes:
        out_cpu = tmpdir / f"out_cpu_{mname}.bin"
        out_gpu = tmpdir / f"out_cuda_{mname}.bin"
        out_mac = tmpdir / f"out_mac_{mname}.bin"

        subprocess.run([str(kflo_dir / "kflo2_cpu"), str(kflo2_file), str(in_bin), str(out_cpu), sign_csv], check=True, capture_output=True)
        subprocess.run([str(kflo_dir / "kflo2_cuda"), str(kflo2_file), str(in_bin), str(out_gpu), sign_csv], check=True, capture_output=True)
        subprocess.run(
            [
                "ssh", "-o", "BatchMode=yes", mac_host,
                f"~/synapse-git/s283_kflo2_sync/kflo2_arm64 ~/synapse-git/s283_kflo2_sync/{kflo2_file.name} ~/synapse-git/s283_kflo2_sync/{in_bin.name} ~/synapse-git/s283_kflo2_sync/out_mac_{mname}.bin {sign_csv}",
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(["scp", "-q", f"{mac_host}:~/synapse-git/s283_kflo2_sync/out_mac_{mname}.bin", str(out_mac)], check=True)

        b_cpu, b_gpu, b_mac = out_cpu.read_bytes(), out_gpu.read_bytes(), out_mac.read_bytes()
        sha_cpu = hashlib.sha256(b_cpu).hexdigest()
        sha_gpu = hashlib.sha256(b_gpu).hexdigest()
        sha_mac = hashlib.sha256(b_mac).hexdigest()
        all_eq = (b_cpu == b_gpu == b_mac)
        arr = np.frombuffer(b_cpu, dtype="<i4")
        out_arrays[mname] = arr
        mode_results[mname] = {
            "signs": sign_csv,
            "memcmp_x86_eq_cuda_eq_arm64": all_eq,
            "sha256": sha_cpu,
            "sha_match_cuda": sha_cpu == sha_gpu,
            "sha_match_arm64": sha_cpu == sha_mac,
            "l1_sum": int(np.abs(arr.astype(np.int64)).sum()),
        }
        print(f"  [KFLO2 {mname:14s} signs={sign_csv:5s}] 3-WAY MEMCMP==0: {all_eq} | sha={sha_cpu[:16]}... | l1={mode_results[mname]['l1_sum']}", flush=True)

    # Exact odd-symmetry check: delta([-1,-1]) == -delta([+1,+1]) bit-for-bit!
    odd_sym = bool(np.array_equal(out_arrays["negmem_both"], -out_arrays["active_both"]))
    dorm_zero = bool(mode_results["dormant_both"]["l1_sum"] == 0)

    # Tamper 1-bit flip check on BOTH header (`scale_shift`, byte 24) AND payload (`raw[-1]`) across ALL 3 targets!
    tamper_hdr = tmpdir / "tampered_hdr.kflo2"
    tamper_pay = tmpdir / "tampered_pay.kflo2"
    raw_h = bytearray(kflo2_file.read_bytes()); raw_h[24] ^= 0x01; tamper_hdr.write_bytes(bytes(raw_h))
    raw_p = bytearray(kflo2_file.read_bytes()); raw_p[-1] ^= 0x01; tamper_pay.write_bytes(bytes(raw_p))
    subprocess.run(["scp", "-q", str(tamper_hdr), str(tamper_pay), f"{mac_host}:~/synapse-git/s283_kflo2_sync/"], check=True)
    def _chk_tamper(tpath: Path, tag: str) -> bool:
        rc1 = subprocess.run([str(kflo_dir / "kflo2_cpu"), str(tpath), str(in_bin), str(tmpdir / f"{tag}_1.bin")], capture_output=True).returncode
        rc2 = subprocess.run([str(kflo_dir / "kflo2_cuda"), str(tpath), str(in_bin), str(tmpdir / f"{tag}_2.bin")], capture_output=True).returncode
        rc3 = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", mac_host, f"~/synapse-git/s283_kflo2_sync/kflo2_arm64 ~/synapse-git/s283_kflo2_sync/{tpath.name} ~/synapse-git/s283_kflo2_sync/{in_bin.name} ~/synapse-git/s283_kflo2_sync/{tag}_3.bin"],
            capture_output=True,
        ).returncode
        return (rc1 == 2 and rc2 == 2 and rc3 == 2)
    tamper_hdr_refused_all3 = _chk_tamper(tamper_hdr, "thdr")
    tamper_pay_refused_all3 = _chk_tamper(tamper_pay, "tpay")
    tamper_refused_all3 = tamper_hdr_refused_all3 and tamper_pay_refused_all3
    print(f"  [KFLO2 odd_sym={odd_sym} | dorm_zero={dorm_zero} | 1-bit hdr+payload tamper refused all 3={tamper_refused_all3} (hdr={tamper_hdr_refused_all3}, pay={tamper_pay_refused_all3})]", flush=True)

    s5_pass = (
        all(v["memcmp_x86_eq_cuda_eq_arm64"] for v in mode_results.values())
        and odd_sym
        and dorm_zero
        and tamper_refused_all3
    )
    return {
        "layer_key": layer_key,
        "kflo2_size_bytes": kflo2_file.stat().st_size,
        "modes": mode_results,
        "odd_symmetry_bit_exact": odd_sym,
        "dormant_exact_zero": dorm_zero,
        "tamper_1bit_header_refused_all_3_platforms": tamper_hdr_refused_all3,
        "tamper_1bit_payload_refused_all_3_platforms": tamper_pay_refused_all3,
        "tamper_1bit_refused_all_3_platforms": tamper_refused_all3,
        "S5_PASS": s5_pass,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--brick-a", required=True)
    ap.add_argument("--brick-b", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--second-ratio", type=float, default=0.55)
    ap.add_argument("--v20", action="store_true")
    args = ap.parse_args()

    t0 = time.perf_counter()
    tmpdir = Path(tempfile.mkdtemp(prefix="v19_fed_"))
    bm = load_v19_tasks_v2(tmpdir)
    model, tok, device = load_scaled_model(args.model_path, "cuda")
    layers = get_decoder_layers(model)
    router_layer, start_layer = default_layer_split(len(layers))

    # True cold NVMe load of BOTH bricks (evict OS page cache before load!)
    ba_path, bb_path = Path(args.brick_a), Path(args.brick_b)
    ev_a = evict_page_cache(ba_path)
    brick_a, sha_a, swap_a_ms, meta_a = load_scaled_kfbrick(ba_path, model)
    ev_b = evict_page_cache(bb_path)
    brick_b, sha_b, swap_b_ms, meta_b = load_scaled_kfbrick(bb_path, model)
    print(
        f"Loaded Federated Bricks:\n"
        f"  Brick A ({brick_a.source_host}): {ba_path.name} ({ba_path.stat().st_size/1024:.1f} KB, swap={swap_a_ms}ms, evicted={ev_a}, sha={sha_a[:12]}...)\n"
        f"  Brick B ({brick_b.source_host}): {bb_path.name} ({bb_path.stat().st_size/1024:.1f} KB, swap={swap_b_ms}ms, evicted={ev_b}, sha={sha_b[:12]}...)",
        flush=True,
    )

    idx_a = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) in (1, 2)]
    idx_b = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) in (3, 4, 5)]

    # 1. Gen 0 bare
    g0_t = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "g0t", batch_size=args.batch_size)
    g0_c = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "g0c", batch_size=args.batch_size)
    g0_o = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "g0o", batch_size=args.batch_size)
    g0_imm = eval_qa_set(model, tok, device, IMMORTAL_QA)
    g0_off = eval_qa_set(model, tok, device, OFFTOPIC_QA)

    # 2. Mount BOTH into ScaledMultiBrickRouter (ZERO joint retraining!)
    router = ScaledMultiBrickRouter(model, router_layer=router_layer, start_layer=start_layer, mu_bg=brick_a.mu_bg_dev.cpu(), top_k=2, second_margin_ratio=args.second_ratio)
    router.mount("A_linux_cuda", brick_a)
    router.mount("B_mac_mps", brick_b)
    router.enable()

    def _eval_cfg(tag: str, sa: float, sb: float, eval_all: bool = True) -> Dict:
        router.set_sign("A_linux_cuda", sa)
        router.set_sign("B_mac_mps", sb)
        rt = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, f"{tag}_t", brick_or_router=router, batch_size=args.batch_size)
        out = {
            "test_40": rt["ok"],
            "test_A_16": sum(rt["mask"][i] for i in idx_a),
            "test_B_24": sum(rt["mask"][i] for i in idx_b),
            "test_mask": rt["mask"],
            "test_pass_ids": rt["pass_ids"],
            "test_passing_solutions": rt["passing_solutions"],
        }
        if eval_all:
            rc = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, f"{tag}_c", brick_or_router=router, batch_size=args.batch_size)
            ro = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, f"{tag}_o", brick_or_router=router, batch_size=args.batch_size)
            ri = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=router)
            rf = eval_qa_set(model, tok, device, OFFTOPIC_QA, brick_or_router=router)
            co_act = sum(1 for act, _ in rc["gate_history"] if len(act) == 2)
            out.update({
                "comp_16": rc["ok"],
                "comp_mask": rc["mask"],
                "comp_passing_solutions": rc["passing_solutions"],
                "comp_both_bricks_coactivated": co_act,
                "ood_6": ro["ok"],
                "imm_20": ri["ok"],
                "imm_abstain": ri["abstain"],
                "off_10": rf["ok"],
                "off_abstain": rf["abstain"],
            })
        print(f"  [{tag:18s} sa={sa:+.0f} sb={sb:+.0f}] TEST40={out['test_40']}/40 (A={out['test_A_16']}/16 B={out['test_B_24']}/24)" + (f" COMP16={out['comp_16']}/16 (coact={out['comp_both_bricks_coactivated']}/16) IMM={out['imm_20']}/20({out['imm_abstain']}) OFF={out['off_10']}/10({out['off_abstain']})" if eval_all else ""), flush=True)
        return out

    cfg_a_only   = _eval_cfg("A_linux_only", +1.0, 0.0, eval_all=True)
    cfg_b_only   = _eval_cfg("B_mac_only",   0.0, +1.0, eval_all=True)
    cfg_fed_both = _eval_cfg("FED_A_plus_B", +1.0, +1.0, eval_all=True)
    cfg_dormant  = _eval_cfg("DORMANT_0_0",  0.0, 0.0, eval_all=False)
    cfg_neg_b    = _eval_cfg("NEGMEM_A_negB", +1.0, -1.0, eval_all=False)

    # Cold NVMe logit-exactness check on Federated [A+B]
    router.set_sign("A_linux_cuda", +1.0)
    router.set_sign("B_mac_mps", +1.0)
    probe_prompts = [build_task_prompt(tok, t["buggy_src"], t["rustc_err"]) for t in bm["comp_2bug"]]
    pre_l = []
    with torch.no_grad():
        for p in probe_prompts:
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            pre_l.append(model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu())
    router.disable()
    ev_a2 = evict_page_cache(ba_path)
    ev_b2 = evict_page_cache(bb_path)
    ba2, sha_a2, sw_a2, _ = load_scaled_kfbrick(ba_path, model, expected_sha256=sha_a)
    bb2, sha_b2, sw_b2, _ = load_scaled_kfbrick(bb_path, model, expected_sha256=sha_b)
    router2 = ScaledMultiBrickRouter(model, router_layer=router_layer, start_layer=start_layer, mu_bg=ba2.mu_bg_dev.cpu(), top_k=2, second_margin_ratio=args.second_ratio)
    router2.mount("A_linux_cuda", ba2)
    router2.mount("B_mac_mps", bb2)
    router2.enable()
    max_nvme_diff = 0.0
    with torch.no_grad():
        for p, ref in zip(probe_prompts, pre_l):
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            cur = model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu()
            max_nvme_diff = max(max_nvme_diff, float((cur - ref).abs().max().item()))
    router2.disable()

    # 3. Run S283 KFLO v2 3-Way Cross-ISA Integer Bit-Exact Proof on REAL Federated Bricks A + B!
    # Pick a comp_2bug prompt where BOTH Brick A and Brick B co-activate so every KFLO2 mode is non-vacuous!
    router.enable()
    router.set_sign("A_linux_cuda", +1.0)
    router.set_sign("B_mac_mps", +1.0)
    kflo_prompt = probe_prompts[0]
    with torch.no_grad():
        for p in probe_prompts:
            router.reset_history()
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            _ = model(input_ids=ids, use_cache=False)
            if router.route_history and len(router.route_history[-1][0]) == 2:
                kflo_prompt = p
                break
    router.disable()
    print("\n=== S283 KFLO v2 3-WAY CROSS-ISA PROOF (Linux x86-64 == RTX 4070 Ti CUDA == Mac M4 Pro ARM64) ===", flush=True)
    kflo2_proof = run_s283_kflo2_3way_proof(
        ba_path, bb_path, model, tok, device, router_layer, start_layer,
        brick_a.mu_bg_dev.cpu(), kflo_prompt, tmpdir,
    )

    g0_a = sum(g0_t["mask"][i] for i in idx_a)
    g0_b = sum(g0_t["mask"][i] for i in idx_b)
    mc_fed_t = mcnemar_exact(g0_t["mask"], cfg_fed_both["test_mask"])
    mc_fed_c = mcnemar_exact(g0_c["mask"], cfg_fed_both["comp_mask"])

    if args.v20:
        s1 = (cfg_a_only["test_A_16"] >= g0_a + 4 and cfg_a_only["test_B_24"] >= g0_b - 1 and
              cfg_b_only["test_B_24"] >= g0_b + 6 and cfg_b_only["test_A_16"] >= g0_a - 1)
        s2 = (cfg_fed_both["test_40"] >= g0_t["ok"] + 10 and mc_fed_t["p_two"] < 0.005 and
              cfg_fed_both["test_40"] > cfg_a_only["test_40"] and cfg_fed_both["test_40"] > cfg_b_only["test_40"] and
              cfg_fed_both["comp_16"] >= g0_c["ok"] + 5 and mc_fed_c["p_two"] < 0.05)
        s3 = (cfg_dormant["test_pass_ids"] == g0_t["pass_ids"] and
              cfg_b_only["test_A_16"] <= g0_a + 1 and cfg_b_only["test_B_24"] >= g0_b + 6 and
              cfg_neg_b["test_B_24"] <= g0_b - 4 and cfg_neg_b["test_A_16"] > g0_a and
              cfg_fed_both["imm_20"] >= g0_imm["ok"] and cfg_fed_both["imm_abstain"] >= 18 and
              cfg_fed_both["off_10"] >= g0_off["ok"] and cfg_fed_both["off_abstain"] == 10 and
              cfg_fed_both["ood_6"] >= g0_o["ok"] - 1 and
              max_nvme_diff == 0.0)
    else:
        s1 = (cfg_a_only["test_A_16"] >= g0_a + 3 and cfg_a_only["test_B_24"] >= g0_b - 1 and
              cfg_b_only["test_B_24"] >= g0_b + 4 and cfg_b_only["test_A_16"] >= g0_a - 1)
        s2 = (cfg_fed_both["test_40"] >= g0_t["ok"] + 8 and mc_fed_t["p_two"] < 0.01 and
              cfg_fed_both["test_40"] > cfg_a_only["test_40"] and cfg_fed_both["test_40"] > cfg_b_only["test_40"] and
              cfg_fed_both["comp_16"] >= g0_c["ok"] + 4 and mc_fed_c["p_two"] < 0.05)
        s3 = (cfg_dormant["test_pass_ids"] == g0_t["pass_ids"] and
              cfg_b_only["test_A_16"] <= g0_a + 1 and cfg_b_only["test_B_24"] >= g0_b + 4 and
              cfg_neg_b["test_B_24"] <= g0_b - 4 and cfg_neg_b["test_A_16"] > g0_a and
              cfg_fed_both["imm_20"] >= g0_imm["ok"] and cfg_fed_both["imm_abstain"] >= 18 and
              cfg_fed_both["off_10"] >= g0_off["ok"] and cfg_fed_both["off_abstain"] == 10 and
              max_nvme_diff == 0.0)
    s5 = kflo2_proof["S5_PASS"]

    out = {
        "experiment": "RSI_v19_federated_merge_and_s283_kflo2",
        "model_path": args.model_path,
        "brick_a_host": brick_a.source_host,
        "brick_b_host": brick_b.source_host,
        "brick_a_sha256": sha_a,
        "brick_b_sha256": sha_b,
        "wall_s": round(time.perf_counter() - t0, 1),
        "gen0": {"test_40": g0_t["ok"], "test_A_16": g0_a, "test_B_24": g0_b, "comp_16": g0_c["ok"], "ood_6": g0_o["ok"], "imm_20": g0_imm["ok"], "off_10": g0_off["ok"]},
        "A_linux_only": cfg_a_only,
        "B_mac_only": cfg_b_only,
        "FED_A_plus_B": cfg_fed_both,
        "DORMANT_0_0": cfg_dormant,
        "NEGMEM_A_negB": cfg_neg_b,
        "mcnemar_fed_test_vs_gen0": mc_fed_t,
        "mcnemar_fed_comp_vs_gen0": mc_fed_c,
        "router_config": {"top_k": 2, "second_margin_ratio": args.second_ratio, "cross_brick_guard": True},
        "cold_nvme_federated_reload": {"evicted_a": ev_a2, "evicted_b": ev_b2, "swap_a_ms": sw_a2, "swap_b_ms": sw_b2, "max_abs_logit_diff_16": max_nvme_diff},
        "s283_kflo2_3way_proof": kflo2_proof,
        "falsifiers": {"S1": s1, "S2": s2, "S3": s3, "S5": s5},
        "verdict": "PASS" if (s1 and s2 and s3 and s5) else "HONEST_FAIL",
    }
    Path(args.out_json).write_text(json.dumps(out, indent=2))
    print(f"\n=== FEDERATED MERGE + S283 KFLO2 COMPLETE | VERDICT={out['verdict']} | S1={s1} S2={s2} S3={s3} S5={s5} ===", flush=True)


if __name__ == "__main__":
    main()
