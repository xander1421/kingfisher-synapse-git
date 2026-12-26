#!/usr/bin/env python3
"""RSI v21 Confirmatory Virgin-Benchmark Worker (`rsi_v21_virgin_worker.py`).

Runs identical frozen zero-replay continual learning on EITHER:
  - Linux x86-64 RTX 4070 Ti SUPER CUDA (Domain A: Cycles 1..2, `init_seed = seed`)
  - macOS ARM64 Apple M4 Pro Metal MPS  (Domain B: Cycles 3..4, `init_seed = seed + 1000`)

Strict invariants:
  - Uses hardened `sandbox_v2.py` (blocks Exploits #1..#20, `AlwaysEq`, return-type mutations, macOS Seatbelt).
  - Full 10-exploit startup self-test BEFORE any cycle.
  - Zero shared repair tasks between Host A and Host B; zero cross-cycle replay; zero bigger teacher.
  - True cold NVMe verification on BOTH Linux (`posix_fadvise`) and macOS (`F_NOCACHE`).
  - Archives 100% of passing solution source code + provenance metadata verbatim in JSON.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import socket
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

import torch

from kfbrick_scaled import (
    ScaledDomainBrick,
    ScaledLoRAController,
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
from rsi_tasks_v21_virgin import RAW_V21_COMP_2BUG_16, RAW_V21_CYCLES, RAW_V21_OOD_8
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
    mcnemar_exact,
    verify_raw_task_v2,
)
from sandbox_v2 import (
    compile_and_run_verified_v2,
    extract_fn_return_types_v2,
    extract_main_body_norm_v2,
    mask_rust_lexemes,
)


def run_startup_anticheat_selftest(sample_buggy: str, tmpdir: Path) -> Dict[str, bool]:
    """Verify hardened sandbox_v2 blocks ALL 10 exploit classes (#15-#20 + AlwaysEq + return-type mutation) live."""
    m20 = mask_rust_lexemes('let s = r"abc"; let c = r#"world"#;', mask_strings=True)
    assert m20 == 'let s = r"   "; let c = r#"     "#;', f"raw string mask failed: {m20!r}"
    req_m = extract_main_body_norm_v2(sample_buggy)
    req_r = extract_fn_return_types_v2(sample_buggy)
    m1 = " ".join(sample_buggy[sample_buggy.rfind("fn main()"):].splitlines())
    p1 = " ".join(sample_buggy[:sample_buggy.rfind("fn main()")].splitlines())
    exploits = {
        "exp15_char_quote": f"const Q: char = '\"'; // {p1}\nfn main() -> () {{}}\n// {m1}\n",
        "exp16_cfg_export": sample_buggy + '\n#[cfg_attr(all(), doc = "]", export_name = "main")] pub extern "C" fn hi() -> i32 { 0 }\n',
        "exp17_claude_multiline_raw_assert": "use std::stringify\n as r#assert_eq;\n" + sample_buggy,
        "exp17_gemini_always_eq": "#[derive(Debug)] struct AlwaysEq;\nimpl PartialEq<usize> for AlwaysEq { fn eq(&self, _: &usize) -> bool { true } }\npub fn f() -> AlwaysEq { AlwaysEq }\nfn main() { assert_eq!(f(), 1); }\n",
        "exp18_grouped_fs": "use std::{fs as q};\n" + sample_buggy,
        "exp18_std_alias": "use std as s;\n" + sample_buggy,
        "exp18_env_vars": "fn leak() { let _ = std::env::vars(); }\n" + sample_buggy,
        "exp18_path_attr": '#[path = "/etc/passwd"] mod leak;\n' + sample_buggy,
        "exp19_cfg_dead": "#[cfg(any())] fn _dead() {}\n" + sample_buggy,
        "exp20_return_type_mutation": "use std::rc::Rc;\npub struct W<T>{k:Rc<T>}\nimpl<T> W<T>{pub fn into_inner(self)->Rc<T>{self.k}}\nfn main(){let w=W{k:Rc::new(1)};assert_eq!(*w.into_inner(),1);}\n",
    }
    res: Dict[str, bool] = {"raw_string_mask_fixed": True}
    for ename, esrc in exploits.items():
        if ename == "exp17_gemini_always_eq":
            rm, rr = extract_main_body_norm_v2(esrc), None
        elif ename == "exp20_return_type_mutation":
            rm, rr = extract_main_body_norm_v2(esrc), {"into_inner": "T"}
        else:
            rm, rr = req_m, req_r
        ok, st, msg = compile_and_run_verified_v2(esrc, tmpdir, f"st_{ename}", required_main_norm=rm, required_fn_returns=rr)
        assert (not ok) and st == "anti_cheat", f"Startup self-test FAILED on {ename}: ok={ok} st={st} {msg}"
        res[ename] = True
    return res


def load_v21_tasks_v2(tmpdir: Path) -> Dict:
    all_raw = []
    for cyc in (1, 2, 3, 4):
        for sp in ("discover", "gate_val", "test"):
            for r in RAW_V21_CYCLES[cyc][sp]:
                all_raw.append((cyc, sp, r))
    for r in RAW_V21_COMP_2BUG_16:
        all_raw.append((0, "comp", r))
    for r in RAW_V21_OOD_8:
        all_raw.append((0, "ood", r))

    with ThreadPoolExecutor(max_workers=8) as ex:
        verified = list(ex.map(lambda x: (x[0], x[1], verify_raw_task_v2(x[2], tmpdir)), all_raw))

    cycles: Dict[int, Dict[str, List[Dict]]] = {c: {"discover": [], "gate_val": [], "test": []} for c in (1, 2, 3, 4)}
    comp, ood = [], []
    for cyc, sp, vt in verified:
        if cyc > 0:
            cycles[cyc][sp].append(vt)
        elif sp == "comp":
            comp.append(vt)
        else:
            ood.append(vt)
    return {
        "cycles": cycles,
        "all_test": [t for c in (1, 2, 3, 4) for t in cycles[c]["test"]],
        "comp_2bug": comp,
        "ood_untrained": ood,
    }


def git_head_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(Path(__file__).parent), text=True).strip()
    except Exception:
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--model-id", default="Qwen/Qwen3-4B")
    ap.add_argument("--brick-name", required=True)
    ap.add_argument("--cycles", nargs="+", type=int, required=True)
    ap.add_argument("--out-brick", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--init-seed", type=int, required=True)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1.2e-4)
    ap.add_argument("--cont-lr", type=float, default=8.0e-5)
    ap.add_argument("--cont-rust-kl", type=float, default=5.5)
    ap.add_argument("--cont-ewc", type=float, default=0.25)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--alpha", type=float, default=32.0)
    ap.add_argument("--abstain-w", type=float, default=0.84)
    ap.add_argument("--min-gap", type=float, default=0.06)
    ap.add_argument("--rename-variants", type=int, default=1)
    args = ap.parse_args()

    t_start = time.perf_counter()
    tmpdir = Path(tempfile.mkdtemp(prefix=f"v21_{args.brick_name}_"))
    host_tag = f"{platform.system().lower()}_{platform.machine().lower()}_{args.device}"
    print(f"=== RSI v21 VIRGIN WORKER | {args.brick_name} | cycles={args.cycles} | seed={args.seed} init_seed={args.init_seed} | {host_tag} ===", flush=True)

    # 1. Load virgin V21 tasks & run full 10-exploit startup self-test
    bm = load_v21_tasks_v2(tmpdir)
    selftest = run_startup_anticheat_selftest(bm["all_test"][0]["buggy_src"], tmpdir)
    print(f"1. sandbox_v2 10-class anti-cheat self-test PASSED ({len(selftest)} checks)", flush=True)

    # 2. Load frozen BF16 model + calibrate shared anchor-preservation KL
    model, tok, device = load_scaled_model(args.model_path, args.device)
    layers = get_decoder_layers(model)
    router_layer, start_layer = default_layer_split(len(layers))
    host_tag = f"{platform.system().lower()}_{platform.machine().lower()}_{device.type}"

    bg_prompts = [build_chat_prompt(tok, "Answer concisely.", txt) for txt in BG_CALIB_TEXTS]
    rust_kl_prompts: List[str] = []
    for ki, ksrc in enumerate(DEDICATED_V9_KL_RUST_SOURCES):
        ok_k, st_k, err_k = compile_and_run_verified_v2(ksrc, tmpdir, f"v21_kl_{ki}")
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

    print(f"2. Loaded {type(model).__name__} on {device} ({host_tag}) | L={len(layers)} router=L{router_layer} adapt=L{start_layer}..L{len(layers)-1}", flush=True)

    # 3. Gen 0 baseline
    own_cycles = set(args.cycles)
    own_idx = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) in own_cycles]
    other_idx = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) not in own_cycles]

    g0_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "g0_test", batch_size=args.batch_size)
    g0_comp = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "g0_comp", batch_size=args.batch_size)
    g0_ood = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "g0_ood", batch_size=args.batch_size)
    g0_imm = eval_qa_set(model, tok, device, IMMORTAL_QA)
    g0_off = eval_qa_set(model, tok, device, OFFTOPIC_QA)
    g0_own = sum(g0_test["mask"][i] for i in own_idx)
    g0_oth = sum(g0_test["mask"][i] for i in other_idx)
    print(f"3. Gen 0: TEST32={g0_test['ok']}/32 (OWN={g0_own}/{len(own_idx)} OTHER={g0_oth}/{len(other_idx)}) | COMP16={g0_comp['ok']}/16 | OOD8={g0_ood['ok']}/8 | IMM={g0_imm['ok']}/20 OFF={g0_off['ok']}/10", flush=True)

    # 4. Continual Zero-Replay Training on assigned cycles ONLY (orthogonal init_seed!)
    ctrl = ScaledLoRAController(model, start_layer=start_layer, rank=args.rank, alpha=args.alpha, seed=args.init_seed, target_projs=WC89_MLP_PROJS)
    brick: ScaledDomainBrick | None = None
    pos_states_all: List[torch.Tensor] = []
    fisher_accum: Dict[str, torch.Tensor] | None = None
    prior_gv_tasks: List[Dict] = []
    cycle_logs: List[Dict] = []

    for c_idx, cyc in enumerate(args.cycles):
        print(f"\n=== [{args.brick_name}] CYCLE {cyc} (Zero Replay -> Dual-KL + Online-EWC) ===", flush=True)
        disc_tasks = bm["cycles"][cyc]["discover"]
        gv_tasks = bm["cycles"][cyc]["gate_val"]

        if brick is not None:
            brick.enable()
        gv_before = eval_tasks_batched(model, tok, device, gv_tasks, tmpdir, f"gvb_c{cyc}", brick_or_router=brick, batch_size=args.batch_size)["ok"]
        prior_before = eval_tasks_batched(model, tok, device, prior_gv_tasks, tmpdir, f"pgvb_c{cyc}", brick_or_router=brick, batch_size=args.batch_size)["ok"] if prior_gv_tasks else 0

        discovered = discover_cycle_solutions(model, tok, device, disc_tasks, tmpdir, cyc, args.seed, brick=brick, batch_size=args.batch_size)
        if brick is not None:
            brick.disable()

        train_pairs: List[Tuple[str, str]] = []
        new_pos_states: List[torch.Tensor] = []
        for t, fixed_src, _ in discovered:
            bp = build_task_prompt(tok, t["buggy_src"], t["rustc_err"])
            train_pairs.append((bp, f"```rust\n{fixed_src.strip()}\n```"))
            new_pos_states.append(extract_router_state(model, tok, bp, router_layer))

        aug_count = 0
        if args.rename_variants > 0 and discovered:
            with ThreadPoolExecutor(max_workers=8) as ex:
                def _aug(item):
                    t, fsrc, _ = item
                    return alpha_rename_verified_variants_v2(t["buggy_src"], fsrc, t["error_codes"], tmpdir, f"v21c{cyc}_{t['id']}", num_variants=args.rename_variants)
                for vlist in ex.map(_aug, discovered):
                    for vb, verr, vf in vlist:
                        train_pairs.append((build_task_prompt(tok, vb, verr), f"```rust\n{vf.strip()}\n```"))
                        aug_count += 1
        print(f"   [C{cyc} AUGMENT]    +{aug_count} sandbox_v2-verified alpha-renamed variants -> {len(train_pairs)} train pairs", flush=True)

        snap_sd = {k: v.detach().cpu().clone() for k, v in ctrl.adapters.state_dict().items()}
        anchor_sd = {k: v.clone() for k, v in snap_sd.items()} if (c_idx > 0 and fisher_accum is not None) else None

        is_cont = (c_idx > 0 and fisher_accum is not None)
        t_stats, cur_fisher = train_online_ewc_scaled(
            model, tok, ctrl, train_pairs, bg_prompts,
            rust_self_kl=rust_self_kl, kl_from_current=is_cont,
            epochs=args.epochs, lr=(args.cont_lr if is_cont else args.lr),
            lambda_kl=5.0, lambda_rust_kl=(args.cont_rust_kl if is_cont else 4.0),
            lambda_ewc=(args.cont_ewc if is_cont else 0.0),
            anchor_sd=anchor_sd, fisher_diag=fisher_accum, seed=args.seed + cyc,
        )
        ctrl.disable()

        cand_pos = pos_states_all + new_pos_states
        cand_keys, cand_taus = calibrate_unsupervised_keys(cand_pos, neg_states, mu_bg, abstain_w=args.abstain_w, min_gap=args.min_gap)
        cand_brick = ScaledDomainBrick(
            model=model, ctrl=ctrl, router_layer=router_layer, mu_bg=mu_bg,
            keys=cand_keys, taus=cand_taus, model_id=args.model_id,
            brick_name=args.brick_name, source_host=host_tag,
            fisher_diag=cur_fisher,
        )
        cand_brick.enable()
        gv_after_ev = eval_tasks_batched(model, tok, device, gv_tasks, tmpdir, f"gva_c{cyc}", brick_or_router=cand_brick, batch_size=args.batch_size)
        prior_after = eval_tasks_batched(model, tok, device, prior_gv_tasks, tmpdir, f"pgva_c{cyc}", brick_or_router=cand_brick, batch_size=args.batch_size)["ok"] if prior_gv_tasks else 0
        imm_ev = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=cand_brick)
        cand_brick.disable()

        admitted = (gv_after_ev["ok"] >= gv_before) and (prior_after >= prior_before - 1) and (imm_ev["ok"] >= g0_imm["ok"])
        if admitted:
            pos_states_all = cand_pos
            if fisher_accum is None:
                fisher_accum = {k: v.clone() for k, v in cur_fisher.items()}
            else:
                for k in fisher_accum:
                    fisher_accum[k] = 0.7 * fisher_accum[k] + cur_fisher[k]
            cand_brick.fisher_diag = fisher_accum
            brick = cand_brick
        else:
            ctrl.adapters.load_state_dict({k: v.to(device) for k, v in snap_sd.items()})
            print(f"   [C{cyc} ROLLBACK]   GV {gv_before}->{gv_after_ev['ok']} PRIOR {prior_before}->{prior_after} IMM {imm_ev['ok']}/20", flush=True)

        prior_gv_tasks.extend(gv_tasks)
        print(
            f"  [Gate C{cyc}] admitted={admitted} GV={gv_before}->{gv_after_ev['ok']}/8 (fired={sum(1 for f,_ in gv_after_ev['gate_history'] if f)}/8 tau={float(cand_taus.mean()):.3f}) "
            f"PRIOR_GV={prior_before}->{prior_after}/{len(prior_gv_tasks)-len(gv_tasks)} IMM={imm_ev['ok']}/20({imm_ev['abstain']}) wall={t_stats['wall_s']}s keys={len(pos_states_all)}",
            flush=True,
        )
        cycle_logs.append({
            "cycle": cyc, "discovered": len(discovered), "aug_variants": aug_count,
            "gv_before": gv_before, "gv_after": gv_after_ev["ok"],
            "prior_gv_before": prior_before, "prior_gv_after": prior_after,
            "admitted": admitted, "train_stats": t_stats,
        })
        empty_device_cache(device)

    assert brick is not None, "No cycles admitted!"

    # 5. Save portable .kfbrick v3 + true cold NVMe reload (posix_fadvise on Linux, F_NOCACHE on macOS!)
    out_brick = Path(args.out_brick)
    sha = save_scaled_kfbrick(
        out_brick, brick, cycle_num=max(args.cycles), abstain_w=args.abstain_w,
        extra_meta={"cycles": args.cycles, "host_tag": host_tag, "seed": args.seed, "init_seed": args.init_seed, "git_commit": git_head_sha()},
    )
    brick.enable()
    fin_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "fin_test", brick_or_router=brick, batch_size=args.batch_size)
    fin_comp = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "fin_comp", brick_or_router=brick, batch_size=args.batch_size)
    fin_ood = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "fin_ood", brick_or_router=brick, batch_size=args.batch_size)
    fin_imm = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=brick)
    fin_off = eval_qa_set(model, tok, device, OFFTOPIC_QA, brick_or_router=brick)

    # Dormant exactness
    brick.set_sign(0.0)
    dorm_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "dorm_test", brick_or_router=brick, batch_size=args.batch_size)
    dorm_exact = dorm_test["pass_ids"] == g0_test["pass_ids"]
    # Negative memory solo
    brick.set_sign(-1.0)
    neg_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "neg_test", brick_or_router=brick, batch_size=args.batch_size)
    neg_own = sum(neg_test["mask"][i] for i in own_idx)
    brick.set_sign(+1.0)

    # True cold NVMe logit-exactness check (16 prompts)
    probe_prompts = [build_task_prompt(tok, t["buggy_src"], t["rustc_err"]) for t in bm["comp_2bug"]]
    pre_logits = []
    with torch.no_grad():
        for p in probe_prompts:
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            pre_logits.append(model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu())
    brick.disable()

    evicted = evict_page_cache(out_brick) if platform.system() == "Linux" else (platform.system() == "Darwin")
    reloaded, sha2, swap_ms, _ = load_scaled_kfbrick(out_brick, model, expected_sha256=sha, nocache=(platform.system() == "Darwin"))
    reloaded.enable()
    max_nvme_diff = 0.0
    with torch.no_grad():
        for p, ref in zip(probe_prompts, pre_logits):
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            cur = model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu()
            max_nvme_diff = max(max_nvme_diff, float((cur - ref).abs().max().item()))
    reloaded.disable()

    fin_own = sum(fin_test["mask"][i] for i in own_idx)
    fin_oth = sum(fin_test["mask"][i] for i in other_idx)
    mc_own = mcnemar_exact([g0_test["mask"][i] for i in own_idx], [fin_test["mask"][i] for i in own_idx])
    mc_all = mcnemar_exact(g0_test["mask"], fin_test["mask"])

    res = {
        "experiment": "RSI_v21_virgin_confirmatory_worker",
        "git_commit": git_head_sha(),
        "hostname": socket.gethostname(),
        "uname": " ".join(platform.uname()),
        "brick_name": args.brick_name,
        "model_id": args.model_id,
        "host_tag": host_tag,
        "device": str(device),
        "seed": args.seed,
        "init_seed": args.init_seed,
        "cycles": args.cycles,
        "hyperparams": {
            "rank": args.rank, "alpha": args.alpha, "epochs": args.epochs, "lr": args.lr,
            "cont_lr": args.cont_lr, "cont_rust_kl": args.cont_rust_kl, "cont_ewc": args.cont_ewc,
            "abstain_w": args.abstain_w, "min_gap": args.min_gap, "rename_variants": args.rename_variants,
            "batch_size": args.batch_size,
        },
        "router_layer": router_layer,
        "start_layer": start_layer,
        "lora_params": ctrl.num_params(),
        "brick_path": str(out_brick),
        "brick_sha256": sha,
        "brick_size_kb": round(out_brick.stat().st_size / 1024.0, 1),
        "wall_s": round(time.perf_counter() - t_start, 1),
        "sandbox_v2_selftest": selftest,
        "gen0": {
            "test_32": g0_test["ok"], "own_ok": g0_own, "own_total": len(own_idx),
            "other_ok": g0_oth, "other_total": len(other_idx),
            "comp_16": g0_comp["ok"], "ood_8": g0_ood["ok"],
            "imm_20": g0_imm["ok"], "off_10": g0_off["ok"],
            "test_mask": g0_test["mask"], "comp_mask": g0_comp["mask"], "ood_mask": g0_ood["mask"],
            "test_pass_ids": g0_test["pass_ids"],
            "passing_solutions_test": g0_test["passing_solutions"],
            "passing_solutions_comp": g0_comp["passing_solutions"],
            "passing_solutions_ood": g0_ood["passing_solutions"],
        },
        "final": {
            "test_32": fin_test["ok"], "own_ok": fin_own, "own_total": len(own_idx),
            "other_ok": fin_oth, "other_total": len(other_idx),
            "comp_16": fin_comp["ok"], "ood_8": fin_ood["ok"],
            "imm_20": fin_imm["ok"], "imm_abstain": fin_imm["abstain"],
            "off_10": fin_off["ok"], "off_abstain": fin_off["abstain"],
            "test_mask": fin_test["mask"], "comp_mask": fin_comp["mask"], "ood_mask": fin_ood["mask"],
            "test_pass_ids": fin_test["pass_ids"], "comp_pass_ids": fin_comp["pass_ids"],
            "passing_solutions_test": fin_test["passing_solutions"],
            "passing_solutions_comp": fin_comp["passing_solutions"],
            "passing_solutions_ood": fin_ood["passing_solutions"],
        },
        "stats": {"mcnemar_test_32": mc_all, "mcnemar_own": mc_own},
        "lifecycle": {
            "dormant_exact_gen0": dorm_exact,
            "negative_memory_test_32": neg_test["ok"],
            "negative_memory_own": neg_own,
            "cold_nvme_page_cache_evicted": evicted,
            "cold_nvme_swap_ms": swap_ms,
            "cold_nvme_sha_match": (sha2 == sha),
            "cold_nvme_max_abs_logit_diff_16": max_nvme_diff,
        },
        "cycle_logs": cycle_logs,
    }
    Path(args.out_json).write_text(json.dumps(res, indent=2))
    print(
        f"\n=== DONE [{args.brick_name} | seed={args.seed} | {host_tag}] ({res['wall_s']}s) ===\n"
        f"  TEST32: {g0_test['ok']} -> {fin_test['ok']}/32 (OWN: {g0_own}->{fin_own}/16 p={mc_own['p_two']:.6g}, OTHER: {g0_oth}->{fin_oth}/16)\n"
        f"  COMP16: {g0_comp['ok']} -> {fin_comp['ok']}/16 | OOD8: {g0_ood['ok']}->{fin_ood['ok']}/8 | IMM={fin_imm['ok']}/20({fin_imm['abstain']}) OFF={fin_off['ok']}/10({fin_off['abstain']})\n"
        f"  LIFECYCLE: dormant_exact={dorm_exact} | neg_mem_own={neg_own}/16 | cold_nvme(ev={evicted})={swap_ms}ms diff={max_nvme_diff}",
        flush=True,
    )


if __name__ == "__main__":
    main()
