#!/usr/bin/env python3
"""RSI v21 Confirmatory 3-Seed Federated Merge + Symmetric Double-Dissociation + All-51-Projection 3-Way S283 KFLO v2 Proof.

Evaluates 3 independent seeds (42, 137, 2026) of independently trained bricks on the 100% virgin V21 benchmark:
  - Brick A: Linux x86-64 RTX 4070 Ti SUPER CUDA (Domain A C1..2, `init_seed = seed`)
  - Brick B: macOS ARM64 Apple M4 Pro Metal MPS  (Domain B C3..4, `init_seed = seed + 1000`)

Zero joint retraining, zero router hyperparameter tuning (`top_k=2, second_margin_ratio=0.0, cross_brick_guard=True`
with active-only Voronoi guard so `A_only` and `B_only` are 100% uncoupled standalone baselines!).
Persists 100% of passing solution source code for independent recompilation auditing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List

import numpy as np
import torch

from kfbrick_scaled import (
    ScaledMultiBrickRouter,
    WC89_MLP_PROJS,
    default_layer_split,
    extract_router_state,
    get_decoder_layers,
    load_scaled_kfbrick,
    load_scaled_model,
)
from rsi_v19_scaled_worker import (
    IMMORTAL_QA,
    OFFTOPIC_QA,
    build_task_prompt,
    eval_qa_set,
    eval_tasks_batched,
    evict_page_cache,
    mcnemar_exact,
)
from rsi_v21_virgin_worker import git_head_sha, load_v21_tasks_v2, run_startup_anticheat_selftest


def run_all51_s283_kflo2_3way_proof(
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
    """Pack & execute ALL 51 LoRA projections (L19..L35 x {gate,up,down}) across Linux x86-64 == ON-GPU CUDA == Mac ARM64."""
    kflo_dir = Path("/home/alex/synapse-git/s283_kflo2")
    layers = get_decoder_layers(model)
    n_layers = len(layers)

    # 1. Verify 0 FP instructions in all 3 compiled binaries!
    fp_x86 = int(subprocess.check_output(
        "objdump -d s283_kflo2/kflo2_cpu | grep -E '\\b(addss|addsd|mulss|mulsd|divss|divsd|sqrtss|sqrtsd|cvtsi2|cvtsd2|cvtss2|fld|fstp|fmul|fadd)\\b' | wc -l",
        shell=True, cwd="/home/alex/synapse-git", text=True,
    ).strip())
    fp_cuda = int(subprocess.check_output(
        "cuobjdump -sass s283_kflo2/kflo2_cuda | grep -E '\\b(FADD|FMUL|FFMA|FSETP|FSEL|FMNMX|DADD|DMUL|DFMA|I2F|F2I|MUFU)\\b' | wc -l",
        shell=True, cwd="/home/alex/synapse-git", text=True,
    ).strip())
    fp_arm64 = int(subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", mac_host, "otool -tv /Users/victorianikolenko/synapse-git/s283_kflo2_sync/kflo2_arm64 | grep -E '\\b(fadd|fmul|fdiv|fsub|fsqrt|scvtf|fcvtzs)\\b' | wc -l"],
        text=True,
    ).strip())
    print(f"  [KFLO2 binary FP-op counts] x86={fp_x86} cuda_sass={fp_cuda} arm64={fp_arm64}", flush=True)

    # 2. Capture REAL Qwen3-4B L18 router state `u_real` AND REAL layer inputs `x_real[L{li}_{proj}]` across ALL 17 adapted layers!
    u_real = extract_router_state(model, tok, sample_prompt, router_layer)
    cap_x: Dict[str, torch.Tensor] = {}
    handles = []
    for li in range(start_layer, n_layers):
        for blk_nm, proj_nm in WC89_MLP_PROJS:
            key = f"L{li}_{proj_nm}"
            lin = getattr(getattr(layers[li], blk_nm), proj_nm)
            def _mk(k_ref):
                def _hk(_m, inp, _out):
                    cap_x[k_ref] = inp[0][0, -1, :].detach().float().cpu()
                return _hk
            handles.append(lin.register_forward_hook(_mk(key)))
    try:
        ids = tok(sample_prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
        with torch.no_grad():
            _ = model(input_ids=ids, use_cache=False)
    finally:
        for h in handles:
            h.remove()

    # Load brick tensors once for FP64 fidelity check
    pl_a = torch.load(brick_a_path, map_location="cpu", weights_only=True)
    pl_b = torch.load(brick_b_path, map_location="cpu", weights_only=True)
    ka, kb = pl_a["keys"].double(), pl_b["keys"].double()
    ta = torch.maximum(pl_a["taus"].double(), (ka @ kb.T).max(dim=1).values)
    tb = torch.maximum(pl_b["taus"].double(), (kb @ ka.T).max(dim=1).values)
    z_ref = u_real.double() - mu_bg.double()
    z_ref = z_ref / z_ref.norm()
    fire_a = bool(((z_ref @ ka.T) - ta).max().item() > 0.0)
    fire_b = bool(((z_ref @ kb.T) - tb).max().item() > 0.0)
    scale_a = float(pl_a["alpha"]) / float(pl_a["rank"])
    scale_b = float(pl_b["alpha"]) / float(pl_b["rank"])

    Q24 = float(1 << 24)
    def to_i32(t: torch.Tensor) -> np.ndarray:
        return np.clip(np.rint(t.double().numpy() * Q24), -(1 << 31), (1 << 31) - 1).astype("<i4")

    pack_dir = tmpdir / "kflo51"
    pack_dir.mkdir(parents=True, exist_ok=True)
    u_bytes = to_i32(u_real).tobytes()
    mu_bytes = to_i32(mu_bg).tobytes()
    proj_keys = [f"L{li}_{proj_nm}" for li in range(start_layer, n_layers) for _, proj_nm in WC89_MLP_PROJS]
    assert len(proj_keys) == 51, f"expected 51 projections, got {len(proj_keys)}"

    for pk in proj_keys:
        kf = pack_dir / f"{pk}.kflo2"
        subprocess.run(
            ["/home/alex/Projects/2ndme/.venv/bin/python3", str(kflo_dir / "pack_kfbrick_to_kflo2.py"),
             str(kf), pk, str(brick_a_path), str(brick_b_path)],
            check=True, capture_output=True,
        )
        (pack_dir / f"{pk}.in").write_bytes(u_bytes + mu_bytes + to_i32(cap_x[pk]).tobytes())

    # Sync all 51 .kflo2 + .in files to Mac M4 Pro in ONE rsync call!
    remote_dir = "/Users/victorianikolenko/synapse-git/s283_kflo2_sync/kflo51"
    subprocess.run(["ssh", "-o", "BatchMode=yes", mac_host, f"rm -rf {remote_dir} && mkdir -p {remote_dir}"], check=True)
    subprocess.run(["rsync", "-az", f"{pack_dir}/", f"{mac_host}:{remote_dir}/"], check=True)

    modes = [
        ("active_both", "1,1"),
        ("active_A_only", "1,0"),
        ("active_B_only", "0,1"),
        ("dormant_both", "0,0"),
        ("negmem_B", "1,-1"),
        ("negmem_both", "-1,-1"),
    ]

    # Run ALL 51 x 6 = 306 ARM64 executions on Mac M4 Pro in ONE remote batch script!
    mac_script = (
        f"cd {remote_dir} && "
        "for pk in " + " ".join(proj_keys) + "; do "
        "  for m in active_both:1,1 active_A_only:1,0 active_B_only:0,1 dormant_both:0,0 negmem_B:1,-1 negmem_both:-1,-1; do "
        "    mn=${m%%:*}; sg=${m#*:}; "
        "    /Users/victorianikolenko/synapse-git/s283_kflo2_sync/kflo2_arm64 ${pk}.kflo2 ${pk}.in mac_${pk}_${mn}.bin ${sg} >/dev/null || exit 3; "
        "  done; "
        "done"
    )
    subprocess.run(["ssh", "-o", "BatchMode=yes", mac_host, mac_script], check=True)
    mac_out_dir = tmpdir / "mac_out51"
    mac_out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsync", "-az", f"{mac_host}:{remote_dir}/mac_*.bin", f"{mac_out_dir}/"], check=True)

    # Run all 306 on Linux x86-64 CPU + ON-GPU CUDA and assert bit-exact memcmp == 0 across all 3 platforms!
    memcmp_ok = 0
    total_checks = 0
    odd_sym_ok = 0
    dorm_zero_ok = 0
    active_nonzero = 0
    max_fp64_err = 0.0
    layer_summaries: List[Dict] = []

    for pk in proj_keys:
        kf = pack_dir / f"{pk}.kflo2"
        inf = pack_dir / f"{pk}.in"
        arrs = {}
        pk_ok = True
        for mname, scsv in modes:
            o_cpu = tmpdir / f"cpu_{pk}_{mname}.bin"
            o_gpu = tmpdir / f"gpu_{pk}_{mname}.bin"
            o_mac = mac_out_dir / f"mac_{pk}_{mname}.bin"
            subprocess.run([str(kflo_dir / "kflo2_cpu"), str(kf), str(inf), str(o_cpu), scsv], check=True, capture_output=True)
            subprocess.run([str(kflo_dir / "kflo2_cuda"), str(kf), str(inf), str(o_gpu), scsv], check=True, capture_output=True)
            b_cpu, b_gpu, b_mac = o_cpu.read_bytes(), o_gpu.read_bytes(), o_mac.read_bytes()
            eq3 = (b_cpu == b_gpu == b_mac)
            total_checks += 1
            if eq3:
                memcmp_ok += 1
            else:
                pk_ok = False
            arrs[mname] = np.frombuffer(b_cpu, dtype="<i4")

        odd_ok = bool(np.array_equal(arrs["negmem_both"], -arrs["active_both"]))
        dorm_ok = int(np.abs(arrs["dormant_both"].astype(np.int64)).sum()) == 0
        l1_both = int(np.abs(arrs["active_both"].astype(np.int64)).sum())
        if odd_ok:
            odd_sym_ok += 1
        if dorm_ok:
            dorm_zero_ok += 1
        if l1_both > 0:
            active_nonzero += 1

        # FP64 reference parity check on active_both (exact PyTorch double math!)
        x_d = cap_x[pk].double()
        ref_d = torch.zeros(pl_a["state_dict"][f"{pk}.B"].shape[1], dtype=torch.float64)
        if fire_a:
            ref_d += (x_d @ pl_a["state_dict"][f"{pk}.A"].double()) @ (pl_a["state_dict"][f"{pk}.B"].double() * scale_a)
        if fire_b:
            ref_d += (x_d @ pl_b["state_dict"][f"{pk}.A"].double()) @ (pl_b["state_dict"][f"{pk}.B"].double() * scale_b)
        q24_f = arrs["active_both"].astype(np.float64) / Q24
        fp64_err = float(np.max(np.abs(q24_f - ref_d.numpy())))
        max_fp64_err = max(max_fp64_err, fp64_err)
        layer_summaries.append({
            "key": pk, "all6_memcmp_eq": pk_ok, "odd_sym": odd_ok, "dorm_zero": dorm_ok,
            "active_both_l1": l1_both, "fp64_max_abs_err": round(fp64_err, 8),
            "active_both_sha256": hashlib.sha256(arrs["active_both"].tobytes()).hexdigest(),
        })

    # Tamper 1-bit flip check on BOTH header (`scale_shift`, byte 24) AND payload (`raw[-1]`) across ALL 3 platforms!
    kf0 = pack_dir / f"{proj_keys[0]}.kflo2"
    in0 = pack_dir / f"{proj_keys[0]}.in"
    tamper_hdr = tmpdir / "tamper_hdr.kflo2"
    tamper_pay = tmpdir / "tamper_pay.kflo2"
    rh = bytearray(kf0.read_bytes()); rh[24] ^= 0x01; tamper_hdr.write_bytes(bytes(rh))
    rp = bytearray(kf0.read_bytes()); rp[-1] ^= 0x01; tamper_pay.write_bytes(bytes(rp))
    subprocess.run(["scp", "-q", str(tamper_hdr), str(tamper_pay), f"{mac_host}:{remote_dir}/"], check=True)

    def _chk_tamper(tp: Path, tag: str) -> bool:
        r1 = subprocess.run([str(kflo_dir / "kflo2_cpu"), str(tp), str(in0), str(tmpdir / f"{tag}_1.bin")], capture_output=True).returncode
        r2 = subprocess.run([str(kflo_dir / "kflo2_cuda"), str(tp), str(in0), str(tmpdir / f"{tag}_2.bin")], capture_output=True).returncode
        r3 = subprocess.run(
            ["ssh", "-o", "BatchMode=yes", mac_host,
             f"/Users/victorianikolenko/synapse-git/s283_kflo2_sync/kflo2_arm64 {remote_dir}/{tp.name} {remote_dir}/{in0.name} {remote_dir}/{tag}_3.bin"],
            capture_output=True,
        ).returncode
        return (r1 == 2 and r2 == 2 and r3 == 2)

    t_hdr = _chk_tamper(tamper_hdr, "thdr")
    t_pay = _chk_tamper(tamper_pay, "tpay")
    c5_pass = (
        fp_x86 == 0 and fp_cuda == 0 and fp_arm64 == 0
        and memcmp_ok == 306 and total_checks == 306
        and odd_sym_ok == 51 and dorm_zero_ok == 51 and active_nonzero == 51
        and max_fp64_err < 1e-4 and t_hdr and t_pay
    )
    print(
        f"  [KFLO2 ALL-51 PROOF] 3-way memcmp==0: {memcmp_ok}/{total_checks} | active_nonzero={active_nonzero}/51 | "
        f"odd_sym={odd_sym_ok}/51 | dorm_zero={dorm_zero_ok}/51 | fp64_max_err={max_fp64_err:.2e} | "
        f"tamper(hdr={t_hdr}, pay={t_pay}) | C5_PASS={c5_pass}",
        flush=True,
    )
    return {
        "num_projections": 51,
        "total_3way_mode_checks": total_checks,
        "memcmp_3way_pass": memcmp_ok,
        "active_nonzero_projections": active_nonzero,
        "odd_symmetry_projections": odd_sym_ok,
        "dormant_zero_projections": dorm_zero_ok,
        "fp64_max_abs_err": max_fp64_err,
        "binary_fp_instructions": {"x86_64": fp_x86, "cuda_sass": fp_cuda, "arm64": fp_arm64},
        "tamper_1bit_header_refused_all3": t_hdr,
        "tamper_1bit_payload_refused_all3": t_pay,
        "fire_a_ref": fire_a,
        "fire_b_ref": fire_b,
        "projections": layer_summaries,
        "C5_PASS": c5_pass,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--brick-dir", default="/home/alex/synapse-git/v21_bricks")
    ap.add_argument("--seeds", nargs="+", type=int, default=[42, 137, 2026])
    ap.add_argument("--out-json", default="/home/alex/synapse-git/results_rsi_v21_confirmatory_federated.json")
    ap.add_argument("--batch-size", type=int, default=8)
    args = ap.parse_args()

    t0 = time.perf_counter()
    tmpdir = Path(tempfile.mkdtemp(prefix="v21_fed_"))
    bdir = Path(args.brick_dir)
    bm = load_v21_tasks_v2(tmpdir)
    selftest = run_startup_anticheat_selftest(bm["all_test"][0]["buggy_src"], tmpdir)
    print(f"=== RSI v21 CONFIRMATORY 3-SEED FEDERATED EVAL | seeds={args.seeds} | selftest={len(selftest)} OK ===", flush=True)

    model, tok, device = load_scaled_model(args.model_path, "cuda")
    layers = get_decoder_layers(model)
    router_layer, start_layer = default_layer_split(len(layers))

    idx_a = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) in (1, 2)]
    idx_b = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) in (3, 4)]
    assert len(idx_a) == 16 and len(idx_b) == 16

    # 1. Gen 0 bare anchor (evaluated once on Linux CUDA)
    g0_t = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "g0t", batch_size=args.batch_size)
    g0_c = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "g0c", batch_size=args.batch_size)
    g0_o = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "g0o", batch_size=args.batch_size)
    g0_imm = eval_qa_set(model, tok, device, IMMORTAL_QA)
    g0_off = eval_qa_set(model, tok, device, OFFTOPIC_QA)
    g0_a = sum(g0_t["mask"][i] for i in idx_a)
    g0_b = sum(g0_t["mask"][i] for i in idx_b)
    print(f"Gen 0 (Linux CUDA): TEST32={g0_t['ok']}/32 (A={g0_a}/16 B={g0_b}/16) COMP16={g0_c['ok']}/16 OOD8={g0_o['ok']}/8 IMM={g0_imm['ok']}/20 OFF={g0_off['ok']}/10", flush=True)

    # Pooled arrays across 3 seeds
    pool = {k: [] for k in (
        "g0_t", "g0_a", "g0_b", "g0_c", "g0_o",
        "a_t", "a_a", "a_b", "a_c",
        "b_t", "b_a", "b_b", "b_c",
        "best_t", "best_c",
        "fed_t", "fed_a", "fed_b", "fed_c", "fed_o",
        "negB_a", "negB_b", "negA_a", "negA_b",
    )}
    per_seed: Dict[str, Dict] = {}
    kflo_proof = None

    for seed in args.seeds:
        print(f"\n=== SEED {seed} FEDERATED ZERO-RETRAIN MERGE (Linux CUDA A + Mac M4 Pro MPS B) ===", flush=True)
        ba_path = bdir / f"brick_A_v21_s{seed}_linux_cuda.kfbrick"
        bb_path = bdir / f"brick_B_v21_s{seed}_mac_mps.kfbrick"
        ev_a = evict_page_cache(ba_path)
        brick_a, sha_a, sw_a, meta_a = load_scaled_kfbrick(ba_path, model)
        ev_b = evict_page_cache(bb_path)
        brick_b, sha_b, sw_b, meta_b = load_scaled_kfbrick(bb_path, model)

        # Verify orthogonal independent LoRA A initialization!
        a_w = brick_a.ctrl.adapters[f"L{start_layer}_gate_proj"].A.detach().float().flatten()
        b_w = brick_b.ctrl.adapters[f"L{start_layer}_gate_proj"].A.detach().float().flatten()
        init_cos = float((a_w @ b_w) / (a_w.norm() * b_w.norm() + 1e-12))
        print(f"  Brick A ({brick_a.source_host}, ev={ev_a}, {sw_a}ms) + Brick B ({brick_b.source_host}, ev={ev_b}, {sw_b}ms) | cos(A_mat)={init_cos:.5f}", flush=True)

        router = ScaledMultiBrickRouter(
            model, router_layer=router_layer, start_layer=start_layer,
            mu_bg=brick_a.mu_bg_dev.cpu(), top_k=2, second_margin_ratio=0.0, cross_brick_guard=True,
        )
        router.mount("A_linux_cuda", brick_a)
        router.mount("B_mac_mps", brick_b)
        router.enable()

        def _eval_cfg(tag: str, sa: float, sb: float, eval_all: bool = True) -> Dict:
            router.set_sign("A_linux_cuda", sa)
            router.set_sign("B_mac_mps", sb)
            rt = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, f"s{seed}_{tag}_t", brick_or_router=router, batch_size=args.batch_size)
            out = {
                "test_32": rt["ok"],
                "test_A_16": sum(rt["mask"][i] for i in idx_a),
                "test_B_16": sum(rt["mask"][i] for i in idx_b),
                "test_mask": rt["mask"],
                "test_pass_ids": rt["pass_ids"],
                "passing_solutions_test": rt["passing_solutions"],
            }
            if eval_all:
                rc = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, f"s{seed}_{tag}_c", brick_or_router=router, batch_size=args.batch_size)
                ro = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, f"s{seed}_{tag}_o", brick_or_router=router, batch_size=args.batch_size)
                ri = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=router)
                rf = eval_qa_set(model, tok, device, OFFTOPIC_QA, brick_or_router=router)
                co_act = sum(1 for act, _ in rc["gate_history"] if len(act) == 2)
                out.update({
                    "comp_16": rc["ok"], "comp_mask": rc["mask"], "comp_pass_ids": rc["pass_ids"],
                    "passing_solutions_comp": rc["passing_solutions"],
                    "comp_both_bricks_coactivated": co_act,
                    "ood_8": ro["ok"], "ood_mask": ro["mask"], "passing_solutions_ood": ro["passing_solutions"],
                    "imm_20": ri["ok"], "imm_abstain": ri["abstain"],
                    "off_10": rf["ok"], "off_abstain": rf["abstain"],
                })
            print(f"  [s{seed} {tag:16s} sa={sa:+.0f} sb={sb:+.0f}] TEST32={out['test_32']}/32 (A={out['test_A_16']}/16 B={out['test_B_16']}/16)" + (f" COMP16={out['comp_16']}/16(coact={out['comp_both_bricks_coactivated']}) OOD8={out['ood_8']}/8 IMM={out['imm_20']}/20({out['imm_abstain']}) OFF={out['off_10']}/10({out['off_abstain']})" if eval_all else ""), flush=True)
            return out

        cfg_a = _eval_cfg("A_linux_only", +1.0, 0.0, eval_all=True)
        cfg_b = _eval_cfg("B_mac_only", 0.0, +1.0, eval_all=True)
        cfg_f = _eval_cfg("FED_A_plus_B", +1.0, +1.0, eval_all=True)
        cfg_d = _eval_cfg("DORMANT_0_0", 0.0, 0.0, eval_all=False)
        cfg_nb = _eval_cfg("NEGMEM_A_negB", +1.0, -1.0, eval_all=False)
        cfg_na = _eval_cfg("NEGMEM_negA_B", -1.0, +1.0, eval_all=False)

        # True cold NVMe logit-exactness check (evict both!)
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
        ba2, _, sw_a2, _ = load_scaled_kfbrick(ba_path, model, expected_sha256=sha_a)
        bb2, _, sw_b2, _ = load_scaled_kfbrick(bb_path, model, expected_sha256=sha_b)
        router2 = ScaledMultiBrickRouter(
            model, router_layer=router_layer, start_layer=start_layer,
            mu_bg=ba2.mu_bg_dev.cpu(), top_k=2, second_margin_ratio=0.0, cross_brick_guard=True,
        )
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

        # On first seed, run FULL ALL-51-PROJECTION 3-Way S283 KFLO v2 Proof!
        if kflo_proof is None:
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
            print(f"\n=== ALL-51-PROJECTION 3-WAY S283 KFLO v2 PROOF (seed {seed}) ===", flush=True)
            kflo_proof = run_all51_s283_kflo2_3way_proof(
                ba_path, bb_path, model, tok, device, router_layer, start_layer,
                brick_a.mu_bg_dev.cpu(), kflo_prompt, tmpdir,
            )

        best_t_mask = cfg_a["test_mask"] if cfg_a["test_32"] >= cfg_b["test_32"] else cfg_b["test_mask"]
        best_c_mask = cfg_a["comp_mask"] if cfg_a["comp_16"] >= cfg_b["comp_16"] else cfg_b["comp_mask"]

        pool["g0_t"].extend(g0_t["mask"]); pool["g0_a"].extend(g0_t["mask"][i] for i in idx_a); pool["g0_b"].extend(g0_t["mask"][i] for i in idx_b)
        pool["g0_c"].extend(g0_c["mask"]); pool["g0_o"].extend(g0_o["mask"])
        pool["a_t"].extend(cfg_a["test_mask"]); pool["a_a"].extend(cfg_a["test_mask"][i] for i in idx_a); pool["a_b"].extend(cfg_a["test_mask"][i] for i in idx_b); pool["a_c"].extend(cfg_a["comp_mask"])
        pool["b_t"].extend(cfg_b["test_mask"]); pool["b_a"].extend(cfg_b["test_mask"][i] for i in idx_a); pool["b_b"].extend(cfg_b["test_mask"][i] for i in idx_b); pool["b_c"].extend(cfg_b["comp_mask"])
        pool["best_t"].extend(best_t_mask); pool["best_c"].extend(best_c_mask)
        pool["fed_t"].extend(cfg_f["test_mask"]); pool["fed_a"].extend(cfg_f["test_mask"][i] for i in idx_a); pool["fed_b"].extend(cfg_f["test_mask"][i] for i in idx_b)
        pool["fed_c"].extend(cfg_f["comp_mask"]); pool["fed_o"].extend(cfg_f["ood_mask"])
        pool["negB_a"].extend(cfg_nb["test_mask"][i] for i in idx_a); pool["negB_b"].extend(cfg_nb["test_mask"][i] for i in idx_b)
        pool["negA_a"].extend(cfg_na["test_mask"][i] for i in idx_a); pool["negA_b"].extend(cfg_na["test_mask"][i] for i in idx_b)

        per_seed[str(seed)] = {
            "brick_a_host": brick_a.source_host, "brick_b_host": brick_b.source_host,
            "brick_a_sha256": sha_a, "brick_b_sha256": sha_b,
            "lora_A_init_cosine": round(init_cos, 6),
            "A_linux_only": cfg_a, "B_mac_only": cfg_b, "FED_A_plus_B": cfg_f,
            "DORMANT_0_0": cfg_d, "NEGMEM_A_negB": cfg_nb, "NEGMEM_negA_B": cfg_na,
            "dormant_exact": (cfg_d["test_pass_ids"] == g0_t["pass_ids"]),
            "cold_nvme": {"evicted_a": ev_a2, "evicted_b": ev_b2, "swap_a_ms": sw_a2, "swap_b_ms": sw_b2, "max_abs_logit_diff_16": max_nvme_diff},
        }

    # Compute pooled exact two-sided McNemar statistics across all 3 seeds!
    mc_a_own = mcnemar_exact(pool["g0_a"], pool["a_a"])
    mc_b_own = mcnemar_exact(pool["g0_b"], pool["b_b"])
    mc_fed_g0_t = mcnemar_exact(pool["g0_t"], pool["fed_t"])
    mc_fed_a_t = mcnemar_exact(pool["a_t"], pool["fed_t"])
    mc_fed_b_t = mcnemar_exact(pool["b_t"], pool["fed_t"])
    mc_fed_best_t = mcnemar_exact(pool["best_t"], pool["fed_t"])
    mc_fed_g0_c = mcnemar_exact(pool["g0_c"], pool["fed_c"])
    mc_fed_a_c = mcnemar_exact(pool["a_c"], pool["fed_c"])
    mc_fed_b_c = mcnemar_exact(pool["b_c"], pool["fed_c"])
    mc_fed_best_c = mcnemar_exact(pool["best_c"], pool["fed_c"])

    n_coact = sum(per_seed[str(s)]["FED_A_plus_B"]["comp_both_bricks_coactivated"] for s in args.seeds)
    imm_ok = sum(per_seed[str(s)]["FED_A_plus_B"]["imm_20"] for s in args.seeds)
    imm_abs = sum(per_seed[str(s)]["FED_A_plus_B"]["imm_abstain"] for s in args.seeds)
    off_ok = sum(per_seed[str(s)]["FED_A_plus_B"]["off_10"] for s in args.seeds)
    off_abs = sum(per_seed[str(s)]["FED_A_plus_B"]["off_abstain"] for s in args.seeds)

    c0 = all(abs(per_seed[str(s)]["lora_A_init_cosine"]) < 0.15 for s in args.seeds) and all(selftest.values())
    c1 = (
        sum(pool["a_a"]) >= sum(pool["g0_a"]) + 12 and mc_a_own["p_two"] < 0.001 and sum(pool["a_b"]) >= sum(pool["g0_b"]) - 3
        and sum(pool["b_b"]) >= sum(pool["g0_b"]) + 12 and mc_b_own["p_two"] < 0.001 and sum(pool["b_a"]) >= sum(pool["g0_a"]) - 3
    )
    c2 = (
        sum(pool["fed_t"]) >= sum(pool["g0_t"]) + 24 and mc_fed_g0_t["p_two"] < 1e-5
        and sum(pool["fed_t"]) > sum(pool["a_t"]) and mc_fed_a_t["p_two"] < 0.01
        and sum(pool["fed_t"]) > sum(pool["b_t"]) and mc_fed_b_t["p_two"] < 0.01
        and sum(pool["fed_t"]) > sum(pool["best_t"]) and mc_fed_best_t["p_two"] < 0.05
    )
    c3 = (
        sum(pool["fed_c"]) >= sum(pool["g0_c"]) + 12 and mc_fed_g0_c["p_two"] < 0.001
        and sum(pool["fed_c"]) > sum(pool["a_c"]) and mc_fed_a_c["p_two"] < 0.05
        and sum(pool["fed_c"]) > sum(pool["b_c"]) and mc_fed_b_c["p_two"] < 0.05
        and n_coact >= 24
    )
    c4 = (
        all(per_seed[str(s)]["dormant_exact"] for s in args.seeds)
        and sum(pool["negB_b"]) <= sum(pool["b_b"]) - 12 and sum(pool["negB_b"]) <= sum(pool["g0_b"])
        and sum(pool["negB_a"]) >= sum(pool["g0_a"]) + 6
        and sum(pool["negA_a"]) <= sum(pool["a_a"]) - 12 and sum(pool["negA_a"]) <= sum(pool["g0_a"])
        and sum(pool["negA_b"]) >= sum(pool["g0_b"]) + 6
        and imm_ok == 60 and imm_abs >= 57 and off_ok == 30 and off_abs == 30
        and sum(pool["fed_o"]) >= sum(pool["g0_o"]) - 3
        and all(per_seed[str(s)]["cold_nvme"]["evicted_a"] and per_seed[str(s)]["cold_nvme"]["evicted_b"] and per_seed[str(s)]["cold_nvme"]["max_abs_logit_diff_16"] == 0.0 for s in args.seeds)
    )
    c5 = bool(kflo_proof and kflo_proof["C5_PASS"])
    verdict = "PASS" if (c0 and c1 and c2 and c3 and c4 and c5) else "HONEST_FAIL"

    out = {
        "experiment": "RSI_v21_confirmatory_3seed_virgin_federated",
        "git_commit": git_head_sha(),
        "hostname": socket.gethostname(),
        "uname": " ".join(platform.uname()),
        "model_path": args.model_path,
        "seeds": args.seeds,
        "router_config": {"top_k": 2, "second_margin_ratio": 0.0, "cross_brick_guard": True, "active_only_voronoi": True},
        "sandbox_v2_selftest": selftest,
        "wall_s": round(time.perf_counter() - t0, 1),
        "gen0_linux": {
            "test_32": g0_t["ok"], "test_A_16": g0_a, "test_B_16": g0_b,
            "comp_16": g0_c["ok"], "ood_8": g0_o["ok"], "imm_20": g0_imm["ok"], "off_10": g0_off["ok"],
            "test_pass_ids": g0_t["pass_ids"],
            "passing_solutions_test": g0_t["passing_solutions"],
            "passing_solutions_comp": g0_c["passing_solutions"],
            "passing_solutions_ood": g0_o["passing_solutions"],
        },
        "pooled_3seed": {
            "test_96": {"gen0": sum(pool["g0_t"]), "A_only": sum(pool["a_t"]), "B_only": sum(pool["b_t"]), "best_single": sum(pool["best_t"]), "FED_A_plus_B": sum(pool["fed_t"])},
            "domain_A_48": {"gen0": sum(pool["g0_a"]), "A_only": sum(pool["a_a"]), "B_only": sum(pool["b_a"]), "FED_A_plus_B": sum(pool["fed_a"]), "NEGMEM_A_negB": sum(pool["negB_a"]), "NEGMEM_negA_B": sum(pool["negA_a"])},
            "domain_B_48": {"gen0": sum(pool["g0_b"]), "A_only": sum(pool["a_b"]), "B_only": sum(pool["b_b"]), "FED_A_plus_B": sum(pool["fed_b"]), "NEGMEM_A_negB": sum(pool["negB_b"]), "NEGMEM_negA_B": sum(pool["negA_b"])},
            "comp_48": {"gen0": sum(pool["g0_c"]), "A_only": sum(pool["a_c"]), "B_only": sum(pool["b_c"]), "best_single": sum(pool["best_c"]), "FED_A_plus_B": sum(pool["fed_c"]), "dual_coact": n_coact},
            "ood_24": {"gen0": sum(pool["g0_o"]), "FED_A_plus_B": sum(pool["fed_o"])},
            "abstain": {"imm_60": imm_ok, "imm_abstain": imm_abs, "off_30": off_ok, "off_abstain": off_abs},
            "mcnemar": {
                "A_own_vs_g0": mc_a_own, "B_own_vs_g0": mc_b_own,
                "FED_test_vs_g0": mc_fed_g0_t, "FED_test_vs_A": mc_fed_a_t, "FED_test_vs_B": mc_fed_b_t, "FED_test_vs_best_single": mc_fed_best_t,
                "FED_comp_vs_g0": mc_fed_g0_c, "FED_comp_vs_A": mc_fed_a_c, "FED_comp_vs_B": mc_fed_b_c, "FED_comp_vs_best_single": mc_fed_best_c,
            },
        },
        "per_seed": per_seed,
        "s283_kflo2_all51_3way_proof": kflo_proof,
        "falsifiers": {"C0": c0, "C1": c1, "C2": c2, "C3": c3, "C4": c4, "C5": c5},
        "verdict": verdict,
    }
    Path(args.out_json).write_text(json.dumps(out, indent=2))
    print(
        f"\n=== RSI v21 CONFIRMATORY COMPLETE ({out['wall_s']}s) | VERDICT={verdict} | C0={c0} C1={c1} C2={c2} C3={c3} C4={c4} C5={c5} ===\n"
        f"  POOLED TEST_96: Gen0={sum(pool['g0_t'])} A={sum(pool['a_t'])} B={sum(pool['b_t'])} BestSingle={sum(pool['best_t'])} FED={sum(pool['fed_t'])} "
        f"(vsG0 p={mc_fed_g0_t['p_two']:.3g}, vsA p={mc_fed_a_t['p_two']:.3g}, vsB p={mc_fed_b_t['p_two']:.3g}, vsBest p={mc_fed_best_t['p_two']:.3g})\n"
        f"  POOLED COMP_48: Gen0={sum(pool['g0_c'])} A={sum(pool['a_c'])} B={sum(pool['b_c'])} FED={sum(pool['fed_c'])} (coact={n_coact}/48, vsG0 p={mc_fed_g0_c['p_two']:.3g}, vsA p={mc_fed_a_c['p_two']:.3g}, vsB p={mc_fed_b_c['p_two']:.3g})\n"
        f"  NEG-MEM DOUBLE DISSOC: A+negB -> A={sum(pool['negB_a'])}/48 B={sum(pool['negB_b'])}/48 | negA+B -> A={sum(pool['negA_a'])}/48 B={sum(pool['negA_b'])}/48",
        flush=True,
    )


if __name__ == "__main__":
    main()
