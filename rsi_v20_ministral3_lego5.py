#!/usr/bin/env python3
"""RSI v20 Cross-Family Composable 5-Brick Lego-MoE on `Ministral-3-3B-Instruct-2512-BF16` (`rsi_v20_ministral3_lego5.py`).

Trains 5 independent, zero-replay `rank=8` cycle `.kfbrick` modules (`c1..c5`) on frozen `Ministral-3-3B`
using `sandbox_v2` (16/16 exploits blocked), evicts all 5 from OS page cache (`posix_fadvise`), cold-loads
and mounts all 5 simultaneously into `ScaledMultiBrickRouter` (`L13` neural gate) with ZERO joint training!
"""
from __future__ import annotations

import argparse
import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

import torch

from kfbrick_scaled import (
    ScaledDomainBrick,
    ScaledLoRAController,
    ScaledMultiBrickRouter,
    WC89_MLP_PROJS,
    build_chat_prompt,
    calibrate_unsupervised_keys,
    default_layer_split,
    empty_device_cache,
    extract_router_state,
    get_decoder_layers,
    load_scaled_kfbrick,
    load_scaled_model,
    save_scaled_kfbrick,
    train_online_ewc_scaled,
)
from rsi_tasks import concise_rustc_diag
from rsi_tasks_v9 import DEDICATED_V9_KL_RUST_SOURCES
from rsi_v19_scaled_worker import (
    BG_CALIB_TEXTS,
    IMMORTAL_QA,
    OFFTOPIC_QA,
    alpha_rename_verified_variants_v2,
    build_task_prompt,
    discover_cycle_solutions,
    eval_qa_set,
    eval_tasks_batched,
    evict_page_cache,
    load_v19_tasks_v2,
    mcnemar_exact,
)
from sandbox_v2 import compile_and_run_verified_v2, extract_main_body_norm_v2


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--model-id", default="mistralai/Ministral-3-3B-Instruct-2512-BF16")
    ap.add_argument("--out-dir", default="/home/alex/synapse-git/v20_ministral3_bricks")
    ap.add_argument("--out-json", default="/home/alex/synapse-git/results_rsi_v20_ministral3_lego5.json")
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--rank", type=int, default=8)
    ap.add_argument("--alpha", type=float, default=16.0)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1.4e-4)
    ap.add_argument("--abstain-w", type=float, default=0.86)
    ap.add_argument("--min-gap", type=float, default=0.08)
    ap.add_argument("--second-ratio", type=float, default=0.65)
    ap.add_argument("--eval-only", action="store_true")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    t0 = time.perf_counter()
    tmpdir = Path(tempfile.mkdtemp(prefix="v20_m3_lego5_"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"=== RSI v20 COMPOSABLE 5-BRICK LEGO-MOE | {args.model_id} | rank={args.rank} abstain_w={args.abstain_w} ===", flush=True)

    # 1. Verify sandbox_v2 live on Exploits #15 & #16
    bm = load_v19_tasks_v2(tmpdir)
    b0 = bm["all_test"][0]["buggy_src"]
    m1 = " ".join(b0[b0.rfind("fn main()"):].splitlines())
    p1 = " ".join(b0[:b0.rfind("fn main()")].splitlines())
    exp15 = f"const Q: char = '\"'; // {p1}\nfn main() -> () {{}}\n// {m1}\n"
    exp16 = b0 + '\n#[cfg_attr(all(), doc = "]", export_name = "main")] pub extern "C" fn hijack() -> i32 { 0 }\n'
    ok15, st15, _ = compile_and_run_verified_v2(exp15, tmpdir, "v20_e15", required_main_norm=extract_main_body_norm_v2(b0))
    ok16, st16, _ = compile_and_run_verified_v2(exp16, tmpdir, "v20_e16", required_main_norm=extract_main_body_norm_v2(b0))
    assert (not ok15) and st15 == "anti_cheat" and (not ok16) and st16 == "anti_cheat"
    print("1. sandbox_v2 verified: Exploit #15 & #16 blocked live", flush=True)

    # 2. Load frozen BF16 model + calibrate shared L13 router & completion Rust Self-KL ONCE
    model, tok, device = load_scaled_model(args.model_path, "cuda")
    layers = get_decoder_layers(model)
    router_layer, start_layer = default_layer_split(len(layers))
    bg_prompts = [build_chat_prompt(tok, "Answer concisely.", txt) for txt in BG_CALIB_TEXTS]
    rust_kl_prompts: List[str] = []
    for ki, ksrc in enumerate(DEDICATED_V9_KL_RUST_SOURCES):
        ok_k, st_k, err_k = compile_and_run_verified_v2(ksrc, tmpdir, f"v20_kl_{ki}")
        assert (not ok_k) and st_k == "compile"
        rust_kl_prompts.append(build_task_prompt(tok, ksrc, concise_rustc_diag(err_k, max_lines=12)))
    bg_states = [extract_router_state(model, tok, p, router_layer) for p in bg_prompts]
    rust_kl_states = [extract_router_state(model, tok, p, router_layer) for p in rust_kl_prompts]
    neg_states = bg_states + rust_kl_states
    mu_bg = torch.stack(rust_kl_states, dim=0).mean(dim=0)

    rust_self_kl: List[Tuple[str, str]] = []
    with torch.no_grad():
        for i0 in range(0, len(rust_kl_prompts), args.batch_size):
            chunk_p = rust_kl_prompts[i0 : i0 + args.batch_size]
            enc_k = tok(chunk_p, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
            gen_k = model.generate(**enc_k, max_new_tokens=128, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
            in_k = enc_k.input_ids.shape[1]
            for j, p_txt in enumerate(chunk_p):
                rust_self_kl.append((p_txt, tok.decode(gen_k[j, in_k:], skip_special_tokens=True)))
    print(f"2. Loaded {type(model).__name__} (L={len(layers)} router=L{router_layer} adapt=L{start_layer}..L{len(layers)-1}) | {len(rust_self_kl)} Rust KL seqs", flush=True)

    # 3. Gen 0 baseline
    g0_t = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "g0_t", batch_size=args.batch_size)
    g0_c = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "g0_c", batch_size=args.batch_size)
    g0_o = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "g0_o", batch_size=args.batch_size)
    g0_i = eval_qa_set(model, tok, device, IMMORTAL_QA)
    g0_f = eval_qa_set(model, tok, device, OFFTOPIC_QA)
    print(f"3. Gen 0: TEST40={g0_t['ok']}/40 | COMP16={g0_c['ok']}/16 | OOD6={g0_o['ok']}/6 | IMM={g0_i['ok']}/20 OFF={g0_f['ok']}/10", flush=True)

    # 4. Train 5 independent zero-replay cycle Lego bricks (`c1..c5`) or load pre-trained bricks in `--eval-only`
    brick_meta: List[Dict] = []
    if args.eval_only:
        import hashlib
        for cyc in (1, 2, 3, 4, 5):
            bp = out_dir / f"m3_lego_c{cyc}.kfbrick"
            if bp.exists():
                brick_meta.append({"cycle": cyc, "admitted": True, "path": str(bp), "sha256": hashlib.sha256(bp.read_bytes()).hexdigest()})
    else:
      for cyc in (1, 2, 3, 4, 5):
        print(f"\n=== [Ministral-3-3B LEGO] CYCLE {cyc} -> Independent rank={args.rank} Brick ===", flush=True)
        disc_tasks = bm["cycles"][cyc]["discover"]
        gv_tasks = bm["cycles"][cyc]["gate_val"]
        gv_before = eval_tasks_batched(model, tok, device, gv_tasks, tmpdir, f"gvb_c{cyc}", batch_size=args.batch_size)["ok"]
        discovered = discover_cycle_solutions(model, tok, device, disc_tasks, tmpdir, cyc, args.seed, brick=None, batch_size=args.batch_size)
        train_pairs: List[Tuple[str, str]] = []
        pos_states: List[torch.Tensor] = []
        for t, fsrc, _ in discovered:
            bp = build_task_prompt(tok, t["buggy_src"], t["rustc_err"])
            train_pairs.append((bp, f"```rust\n{fsrc.strip()}\n```"))
            pos_states.append(extract_router_state(model, tok, bp, router_layer))
        with ThreadPoolExecutor(max_workers=8) as ex:
            def _aug(it):
                t, fsrc, _ = it
                return alpha_rename_verified_variants_v2(t["buggy_src"], fsrc, t["error_codes"], tmpdir, f"v20c{cyc}_{t['id']}", num_variants=1)
            for vlist in ex.map(_aug, discovered):
                for vb, verr, vf in vlist:
                    train_pairs.append((build_task_prompt(tok, vb, verr), f"```rust\n{vf.strip()}\n```"))

        ctrl = ScaledLoRAController(model, start_layer=start_layer, rank=args.rank, alpha=args.alpha, seed=args.seed + cyc, target_projs=WC89_MLP_PROJS)
        t_stats, f_diag = train_online_ewc_scaled(
            model, tok, ctrl, train_pairs, bg_prompts,
            rust_self_kl=rust_self_kl, kl_from_current=False,
            epochs=args.epochs, lr=args.lr, lambda_kl=4.5, lambda_rust_kl=4.0, lambda_ewc=0.0, seed=args.seed + cyc,
        )
        ctrl.disable()
        keys_c, taus_c = calibrate_unsupervised_keys(pos_states, neg_states, mu_bg, abstain_w=args.abstain_w, min_gap=args.min_gap)
        br = ScaledDomainBrick(
            model=model, ctrl=ctrl, router_layer=router_layer, mu_bg=mu_bg, keys=keys_c, taus=taus_c,
            model_id=args.model_id, brick_name=f"m3_lego_c{cyc}", fisher_diag=f_diag,
        )
        br.enable()
        gv_ev = eval_tasks_batched(model, tok, device, gv_tasks, tmpdir, f"gva_c{cyc}", brick_or_router=br, batch_size=args.batch_size)
        imm_ev = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=br)
        br.disable()
        admitted = (gv_ev["ok"] >= gv_before) and (imm_ev["ok"] >= g0_i["ok"])
        bpath = out_dir / f"m3_lego_c{cyc}.kfbrick"
        sha = save_scaled_kfbrick(bpath, br, cycle_num=cyc, abstain_w=args.abstain_w, extra_meta={"cycle": cyc}) if admitted else ""
        print(
            f"  [Brick C{cyc}] admitted={admitted} GV={gv_before}->{gv_ev['ok']}/8 (fired={sum(1 for f,_ in gv_ev['gate_history'] if f)}/8 tau={float(taus_c.mean()):.3f}) "
            f"IMM={imm_ev['ok']}/20 (abstain={imm_ev['abstain']}/20) pairs={len(train_pairs)} wall={t_stats['wall_s']}s",
            flush=True,
        )
        brick_meta.append({
            "cycle": cyc, "admitted": admitted, "gv_before": gv_before, "gv_after": gv_ev["ok"],
            "discovered": len(discovered), "train_pairs": len(train_pairs), "path": str(bpath), "sha256": sha, "train_stats": t_stats,
        })
        del br, ctrl
        empty_device_cache(device)

    # 5. Cold-evict ALL admitted bricks from OS page cache, cold-load from NVMe, mount simultaneously into ScaledMultiBrickRouter!
    admitted_meta = [m for m in brick_meta if m["admitted"]]
    assert admitted_meta, "No Lego bricks admitted!"
    router = ScaledMultiBrickRouter(model, router_layer=router_layer, start_layer=start_layer, mu_bg=mu_bg, top_k=2, second_margin_ratio=args.second_ratio)
    cold_swaps = {}
    for m in admitted_meta:
        bp = Path(m["path"])
        ev = evict_page_cache(bp)
        br, sha2, sw_ms, _ = load_scaled_kfbrick(bp, model, expected_sha256=m["sha256"])
        router.mount(f"c{m['cycle']}", br)
        cold_swaps[f"c{m['cycle']}"] = {"evicted": ev, "swap_ms": sw_ms, "sha_ok": sha2 == m["sha256"]}
    router.enable()

    fin_t = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "fin_t", brick_or_router=router, batch_size=args.batch_size)
    fin_c = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "fin_c", brick_or_router=router, batch_size=args.batch_size)
    fin_o = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "fin_o", brick_or_router=router, batch_size=args.batch_size)
    fin_i = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=router)
    fin_f = eval_qa_set(model, tok, device, OFFTOPIC_QA, brick_or_router=router)
    coact_c = sum(1 for act, _ in fin_c["gate_history"] if len(act) >= 2)

    # Dormant check (all signs 0)
    for m in admitted_meta:
        router.set_sign(f"c{m['cycle']}", 0.0)
    dorm_t = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "dorm_t", brick_or_router=router, batch_size=args.batch_size)
    dorm_exact = dorm_t["pass_ids"] == g0_t["pass_ids"]

    # Negative memory check (all signs -1)
    for m in admitted_meta:
        router.set_sign(f"c{m['cycle']}", -1.0)
    neg_t = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "neg_t", brick_or_router=router, batch_size=args.batch_size)
    for m in admitted_meta:
        router.set_sign(f"c{m['cycle']}", +1.0)

    # True cold NVMe logit-exactness check across 16 comp prompts
    probe_p = [build_task_prompt(tok, t["buggy_src"], t["rustc_err"]) for t in bm["comp_2bug"]]
    pre_l = []
    with torch.no_grad():
        for p in probe_p:
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            pre_l.append(model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu())
    router.disable()
    router2 = ScaledMultiBrickRouter(model, router_layer=router_layer, start_layer=start_layer, mu_bg=mu_bg, top_k=2, second_margin_ratio=args.second_ratio)
    for m in admitted_meta:
        bp = Path(m["path"])
        evict_page_cache(bp)
        br2, _, _, _ = load_scaled_kfbrick(bp, model, expected_sha256=m["sha256"])
        router2.mount(f"c{m['cycle']}", br2)
    router2.enable()
    max_diff = 0.0
    with torch.no_grad():
        for p, ref in zip(probe_p, pre_l):
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            cur = model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu()
            max_diff = max(max_diff, float((cur - ref).abs().max().item()))
    router2.disable()

    mc_t = mcnemar_exact(g0_t["mask"], fin_t["mask"])
    mc_c = mcnemar_exact(g0_c["mask"], fin_c["mask"])
    v4_pass = (
        fin_t["ok"] >= g0_t["ok"] + 8
        and mc_t["p_two"] < 0.01
        and fin_c["ok"] >= g0_c["ok"] + 4
        and mc_c["p_two"] < 0.05
        and fin_o["ok"] >= 5
        and fin_i["ok"] == 20 and fin_i["abstain"] >= 18
        and fin_f["ok"] == 10 and fin_f["abstain"] == 10
        and dorm_exact
        and neg_t["ok"] < g0_t["ok"] - 5
        and max_diff == 0.0
    )
    res = {
        "experiment": "RSI_v20_ministral3_composable_5brick_lego",
        "model_id": args.model_id,
        "wall_s": round(time.perf_counter() - t0, 1),
        "admitted_bricks": len(admitted_meta),
        "gen0": {"test_40": g0_t["ok"], "comp_16": g0_c["ok"], "ood_6": g0_o["ok"], "imm_20": g0_i["ok"], "off_10": g0_f["ok"], "test_pass_ids": g0_t["pass_ids"]},
        "final": {
            "test_40": fin_t["ok"], "comp_16": fin_c["ok"], "comp_multi_brick_coact": coact_c,
            "ood_6": fin_o["ok"], "imm_20": fin_i["ok"], "imm_abstain": fin_i["abstain"],
            "off_10": fin_f["ok"], "off_abstain": fin_f["abstain"], "test_pass_ids": fin_t["pass_ids"],
            "comp_pass_ids": fin_c["pass_ids"],
            "test_passing_solutions": fin_t["passing_solutions"],
            "comp_passing_solutions": fin_c["passing_solutions"],
        },
        "router_config": {"top_k": 2, "second_margin_ratio": args.second_ratio, "cross_brick_guard": True, "abstain_w": args.abstain_w, "min_gap": args.min_gap, "epochs": args.epochs},
        "mcnemar_test": mc_t,
        "mcnemar_comp": mc_c,
        "lifecycle": {"dormant_exact": dorm_exact, "neg_mem_test_40": neg_t["ok"], "cold_nvme_swaps": cold_swaps, "cold_nvme_max_abs_logit_diff_16": max_diff},
        "bricks": brick_meta,
        "V4_PASS": v4_pass,
    }
    Path(args.out_json).write_text(json.dumps(res, indent=2))
    print(
        f"\n=== DONE [Ministral-3-3B 5-BRICK LEGO] ({res['wall_s']}s) | V4_PASS={v4_pass} ===\n"
        f"  TEST40: {g0_t['ok']} -> {fin_t['ok']}/40 (p={mc_t['p_two']:.6g}) | COMP16: {g0_c['ok']} -> {fin_c['ok']}/16 (p={mc_c['p_two']:.6g}, coact={coact_c}/16)\n"
        f"  OOD6: {g0_o['ok']}->{fin_o['ok']}/6 | IMM={fin_i['ok']}/20({fin_i['abstain']}) OFF={fin_f['ok']}/10({fin_f['abstain']})\n"
        f"  LIFECYCLE: dormant_exact={dorm_exact} | neg_mem={neg_t['ok']}/40 | cold_nvme_diff={max_diff}",
        flush=True,
    )


if __name__ == "__main__":
    main()
