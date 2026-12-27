#!/usr/bin/env python3
"""Kingfisher Brick Forge (`kf_brick_forge.py`) — Production Compiler-Verified `.kfbrick` Creator.

Zero simulation, zero bigger teacher:
  1. Validates every corpus task live through hardened `sandbox_v2.py` (must fail `rustc` cleanly).
  2. Runs local self-discovery with `rustc` compiler feedback (zero external LLM teacher).
  3. Trains upper-half WC89 MLP LoRA adapter with Dual-KL anchor preservation (`train_online_ewc_scaled`).
  4. Calibrates shared-sphere `L18` abstain keys (`mu_bg` from generic Rust KL prompts -> zero-retrain
     compatibility with V21 Brick A/B and all future forged bricks!).
  5. Gates held-out `test` split + `IMM 20/20` + `OFF 10/10` and writes SHA-256 verified `.kfbrick` v3 + JSON receipt.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Tuple

import torch

from brick_corpora import BUILTIN_CORPORA
from kfbrick_scaled import (
    ScaledDomainBrick,
    ScaledLoRAController,
    WC89_MLP_PROJS,
    build_chat_prompt,
    calibrate_unsupervised_keys,
    default_layer_split,
    extract_router_state,
    get_decoder_layers,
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
    verify_raw_task_v2,
)
from rsi_v21_virgin_worker import run_startup_anticheat_selftest
from sandbox_v2 import compile_and_run_verified_v2


def validate_task_list(tasks: List[Dict[str, str]], split_name: str, allow_empty: bool = False) -> List[Dict[str, str]]:
    if not isinstance(tasks, list):
        raise ValueError(f"{split_name} must be a list of tasks")
    if (not allow_empty and len(tasks) == 0) or len(tasks) > 64:
        raise ValueError(f"{split_name} must contain 1..64 tasks (got {len(tasks)})")
    out = []
    for idx, t in enumerate(tasks):
        if not isinstance(t, dict):
            raise ValueError(f"{split_name}[{idx}] must be an object")
        tid = str(t.get("id") or "")
        fam = str(t.get("family") or "custom")
        buggy = str(t.get("buggy") or "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", tid):
            raise ValueError(f"invalid task id in {split_name}[{idx}]: {tid!r} (must match [A-Za-z0-9_-]{{1,48}})")
        if not buggy.strip():
            raise ValueError(f"empty buggy source in {split_name}[{idx}] ({tid})")
        out.append({"id": tid, "family": fam, "buggy": buggy})
    return out


def load_corpus(corpus_arg: str) -> Dict[str, List[Dict[str, str]]]:
    if corpus_arg in BUILTIN_CORPORA:
        raw = BUILTIN_CORPORA[corpus_arg]
        return {"discover": validate_task_list(raw["discover"], "discover"), "test": validate_task_list(raw.get("test", []), "test", allow_empty=True)}
    p = Path(corpus_arg)
    if not p.is_file():
        raise FileNotFoundError(f"Unknown corpus `{corpus_arg}` (expected one of {sorted(BUILTIN_CORPORA)} or a JSON file)")
    raw = json.loads(p.read_text())
    if not isinstance(raw, dict) or "discover" not in raw:
        raise ValueError("Custom corpus JSON must contain a `discover` list of {id, family, buggy} tasks")
    return {
        "discover": validate_task_list(raw["discover"], "discover"),
        "test": validate_task_list(raw.get("test", []), "test", allow_empty=True),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Forge a compiler-verified `.kfbrick` v3 skill brick.")
    ap.add_argument("--corpus", required=True, help="Builtin corpus name (`concurrency`, `traits_lifetimes`) or JSON path")
    ap.add_argument("--brick-name", required=True, help="Name embedded inside `.kfbrick`")
    ap.add_argument("--out", required=True, help="Output `.kfbrick` file path")
    ap.add_argument("--report", default="", help="Optional JSON receipt output path")
    ap.add_argument("--model-id", default="Qwen/Qwen3-4B")
    ap.add_argument("--model-path", default="Qwen/Qwen3-4B")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "mps", "cpu"])
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--alpha", type=float, default=32.0)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--lr", type=float, default=2.4e-4)
    ap.add_argument("--abstain-w", type=float, default=0.60)
    ap.add_argument("--min-gap", type=float, default=0.05)
    ap.add_argument("--rename-variants", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--init-seed", type=int, default=2042)
    ap.add_argument("--dry-run", action="store_true", help="Verify corpus + anti-cheat self-test with rustc only (no GPU)")
    ap.add_argument("--allow-unverified", action="store_true", help="Write brick even if held-out / IMM / OFF quality gates fail")
    args = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.brick_name):
        raise SystemExit(f"REFUSING invalid --brick-name: {args.brick_name!r}")

    t_start = time.perf_counter()
    corpus = load_corpus(args.corpus)
    print(f"=== KINGFISHER BRICK FORGE | {args.brick_name} | corpus={args.corpus} | discover={len(corpus['discover'])} test={len(corpus['test'])} ===", flush=True)

    with tempfile.TemporaryDirectory(prefix=f"kf_forge_{args.brick_name}_") as tmp_s:
        tmpdir = Path(tmp_s)
        _run_forge(args, corpus, tmpdir, t_start)


def _run_forge(args, corpus: Dict[str, List[Dict[str, str]]], tmpdir: Path, t_start: float) -> None:

    # 1. Verify every task compiles-fails cleanly under hardened sandbox_v2
    with ThreadPoolExecutor(max_workers=8) as ex:
        disc_tasks = list(ex.map(lambda r: verify_raw_task_v2(r, tmpdir), corpus["discover"]))
        test_tasks = list(ex.map(lambda r: verify_raw_task_v2(r, tmpdir), corpus["test"])) if corpus["test"] else []
    selftest = run_startup_anticheat_selftest(disc_tasks[0]["buggy_src"], tmpdir)
    print(f"[1/6] sandbox_v2 verified {len(disc_tasks)} discover + {len(test_tasks)} test tasks + {len(selftest)} anti-cheat gates", flush=True)

    if args.dry_run:
        summary = {
            "ok": True,
            "dry_run": True,
            "brick_name": args.brick_name,
            "corpus": args.corpus,
            "discover_verified": len(disc_tasks),
            "test_verified": len(test_tasks),
            "anticheat_checks": len(selftest),
            "elapsed_s": round(time.perf_counter() - t_start, 2),
        }
        if args.report:
            Path(args.report).parent.mkdir(parents=True, exist_ok=True)
            Path(args.report).write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary), flush=True)
        return

    # 2. Load frozen BF16 anchor & compute shared L18 null sphere (`mu_bg` identical to V21 Brick A/B!)
    model, tok, device = load_scaled_model(args.model_path, args.device)
    layers = get_decoder_layers(model)
    router_layer, start_layer = default_layer_split(len(layers))
    host_tag = f"{platform.system().lower()}_{platform.machine().lower()}_{device.type}"
    print(f"[2/6] Anchor {args.model_id} loaded on {device} ({host_tag}) | router=L{router_layer} adapt=L{start_layer}..L{len(layers)-1}", flush=True)

    bg_prompts = [build_chat_prompt(tok, "Answer concisely.", txt) for txt in BG_CALIB_TEXTS]
    rust_kl_prompts: List[str] = []
    for ki, ksrc in enumerate(DEDICATED_V9_KL_RUST_SOURCES):
        ok_k, st_k, err_k = compile_and_run_verified_v2(ksrc, tmpdir, f"forge_kl_{ki}")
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

    # 3. Gen 0 baseline on held-out test split + IMM + OFF
    g0_test = eval_tasks_batched(model, tok, device, test_tasks, tmpdir, "g0_test", batch_size=args.batch_size) if test_tasks else {"ok": 0, "n": 0, "mask": []}
    g0_imm = eval_qa_set(model, tok, device, IMMORTAL_QA)
    g0_off = eval_qa_set(model, tok, device, OFFTOPIC_QA)
    print(f"[3/6] Gen 0 baseline: TEST={g0_test['ok']}/{len(test_tasks)} | IMM={g0_imm['ok']}/20 | OFF={g0_off['ok']}/10", flush=True)

    # 4. Local compiler-verified self-discovery + alpha-renamed variants
    discovered = discover_cycle_solutions(model, tok, device, disc_tasks, tmpdir, 1, args.seed, brick=None, batch_size=args.batch_size)
    if not discovered:
        raise RuntimeError(f"Zero solutions discovered for {args.brick_name}; refusing to emit an empty brick.")

    train_pairs: List[Tuple[str, str]] = []
    pos_states: List[torch.Tensor] = []
    discovered_ids: List[str] = []
    for t, fixed_src, _ in discovered:
        bp = build_task_prompt(tok, t["buggy_src"], t["rustc_err"])
        train_pairs.append((bp, f"```rust\n{fixed_src.strip()}\n```"))
        pos_states.append(extract_router_state(model, tok, bp, router_layer))
        discovered_ids.append(t["id"])

    aug_count = 0
    if args.rename_variants > 0:
        with ThreadPoolExecutor(max_workers=8) as ex:
            def _aug(item):
                t, fsrc, _ = item
                return alpha_rename_verified_variants_v2(t["buggy_src"], fsrc, t["error_codes"], tmpdir, f"fg_{t['id']}", num_variants=args.rename_variants)
            for vlist in ex.map(_aug, discovered):
                for vb, verr, vf in vlist:
                    train_pairs.append((build_task_prompt(tok, vb, verr), f"```rust\n{vf.strip()}\n```"))
                    aug_count += 1
    print(f"[4/6] Discovered {len(discovered)}/{len(disc_tasks)} + {aug_count} verified variants -> {len(train_pairs)} train pairs", flush=True)

    # 5. Train WC89 MLP LoRA adapter with Dual-KL preservation
    ctrl = ScaledLoRAController(model, start_layer=start_layer, rank=args.rank, alpha=args.alpha, seed=args.init_seed, target_projs=WC89_MLP_PROJS)
    t_stats, cur_fisher = train_online_ewc_scaled(
        model, tok, ctrl, train_pairs, bg_prompts,
        rust_self_kl=rust_self_kl, kl_from_current=False,
        epochs=args.epochs, lr=args.lr,
        lambda_kl=5.0, lambda_rust_kl=4.0, lambda_ewc=0.0,
        seed=args.seed,
    )
    ctrl.disable()

    keys, taus = calibrate_unsupervised_keys(pos_states, neg_states, mu_bg, abstain_w=args.abstain_w, min_gap=args.min_gap)
    brick = ScaledDomainBrick(
        model=model, ctrl=ctrl, router_layer=router_layer, mu_bg=mu_bg,
        keys=keys, taus=taus, model_id=args.model_id,
        brick_name=args.brick_name, source_host=host_tag,
        fisher_diag=cur_fisher,
    )

    # 6. Evaluate trained brick on held-out test + IMM + OFF and enforce quality gates BEFORE writing output!
    brick.enable()
    b_test = eval_tasks_batched(model, tok, device, test_tasks, tmpdir, "b_test", brick_or_router=brick, batch_size=args.batch_size) if test_tasks else {"ok": 0, "n": 0, "mask": [], "gate_history": []}
    b_imm = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=brick)
    b_off = eval_qa_set(model, tok, device, OFFTOPIC_QA, brick_or_router=brick)
    brick.disable()

    gate_imm = b_imm["ok"] >= g0_imm["ok"] and b_imm["abstain"] == 20
    gate_off = b_off["ok"] >= g0_off["ok"] and b_off["abstain"] == 10
    gate_test = bool(test_tasks) and (b_test["ok"] >= g0_test["ok"])
    gate_passed = bool(gate_imm and gate_off and gate_test)

    out_path = Path(args.out)
    meta = {
        "corpus": args.corpus,
        "discovered_count": len(discovered),
        "discovered_ids": discovered_ids,
        "train_pairs": len(train_pairs),
        "gen0_test_ok": g0_test["ok"],
        "brick_test_ok": b_test["ok"],
        "test_total": len(test_tasks),
        "imm_ok": b_imm["ok"],
        "imm_abstain": b_imm["abstain"],
        "off_ok": b_off["ok"],
        "off_abstain": b_off["abstain"],
        "gate_passed": gate_passed,
        "train_wall_s": t_stats["wall_s"],
    }
    fired_test = sum(1 for f, _ in b_test.get("gate_history", []) if f)
    rep_path = Path(args.report) if args.report else out_path.with_suffix(".report.json")
    rep_path.parent.mkdir(parents=True, exist_ok=True)

    if not gate_passed and not args.allow_unverified:
        fail_rep = {
            "ok": False,
            "gate_passed": False,
            "error": f"REFUSING to emit regressed brick: TEST {g0_test['ok']}->{b_test['ok']}/{len(test_tasks)}, IMM={b_imm['ok']}/20(abs={b_imm['abstain']}), OFF={b_off['ok']}/10(abs={b_off['abstain']})",
            "brick_name": args.brick_name,
            "meta": meta,
            "elapsed_s": round(time.perf_counter() - t_start, 2),
        }
        rep_path.write_text(json.dumps(fail_rep, indent=2))
        print(json.dumps(fail_rep), flush=True)
        sys.exit(2)

    tmp_out = out_path.with_suffix(".kfbrick.tmp")
    sha = save_scaled_kfbrick(tmp_out, brick, cycle_num=1, abstain_w=args.abstain_w, extra_meta=meta)
    os.replace(tmp_out, out_path)
    print(
        f"[6/6] FORGED {out_path} ({out_path.stat().st_size}B, sha256={sha[:16]}...) | "
        f"TEST {g0_test['ok']}->{b_test['ok']}/{len(test_tasks)} (fired={fired_test}/{len(test_tasks)}) | "
        f"IMM={b_imm['ok']}/20(abs={b_imm['abstain']}) OFF={b_off['ok']}/10(abs={b_off['abstain']}) gate_passed={gate_passed}",
        flush=True,
    )
    report = {
        "ok": True,
        "gate_passed": gate_passed,
        "brick_name": args.brick_name,
        "path": str(out_path.resolve()),
        "sha256": sha,
        "size_bytes": out_path.stat().st_size,
        "source_host": host_tag,
        "n_keys": int(keys.shape[0]),
        "rank": args.rank,
        "meta": meta,
        "elapsed_s": round(time.perf_counter() - t_start, 2),
    }
    rep_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
