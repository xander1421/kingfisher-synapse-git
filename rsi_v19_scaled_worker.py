#!/usr/bin/env python3
"""Scaled Cross-Hardware & Cross-Architecture Continual `.kfbrick` Worker (`rsi_v19_scaled_worker.py`).

Runs identically on:
  - Linux RTX 4070 Ti SUPER (`--device cuda`)
  - macOS Apple M4 Pro 24 GB Unified (`--device mps`)
Supports `Qwen/Qwen3.5-4B` (`qwen3_5`), `mistralai/Ministral-3-3B-Instruct-2512-BF16` (`mistral3`), and `Qwen/Qwen3-4B`.

Strictly ZERO human fix rules, ZERO bigger teacher, ZERO cross-cycle replay, hardened `sandbox_v2` (16/16 exploits blocked).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import platform
import random
import re
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import torch
import torch.nn.functional as F

from kfbrick_scaled import (
    DEFAULT_PROMPT_TAIL_STRIP,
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
    sync_device,
    train_online_ewc_scaled,
)
from rsi_tasks import (
    concise_rustc_diag,
    extract_error_codes,
    extract_required_helper_calls,
    extract_required_type_markers,
)
from rsi_tasks_v17_cycles123 import RAW_V17_CYCLES_1_TO_3
from rsi_tasks_v17 import RAW_V17_COMPOSITIONAL_2BUG_16, RAW_V17_CYCLES_4_TO_5, RAW_V17_OOD_UNTRAINED
from rsi_tasks_v9 import DEDICATED_V9_KL_RUST_SOURCES
from sandbox_v2 import compile_and_run_verified_v2, extract_fn_return_types_v2, extract_main_body_norm_v2, get_rustc_path
from sleep_lora import RUST_KEEP_IDENTS, SYNTH_FNS, SYNTH_TYPES

try:
    import rust_doc_tool as _rdt
    from rust_doc_tool import lookup_local_rust_doc_candidates, lookup_local_rust_docs
    # Support macOS rustup sysroot cleanly WITHOUT modifying frozen `c13e5b4` rust_doc_tool.py
    if not Path("/usr/bin/rustc").exists():
        import subprocess as _sp
        def _mac_std_doc_root() -> Path:
            sr = _sp.check_output([get_rustc_path(), "--print", "sysroot"], text=True).strip()
            p = Path(sr) / "share" / "doc" / "rust" / "html" / "std"
            if not p.exists():
                raise FileNotFoundError(f"Local rust-docs not found at {p}")
            return p
        def _mac_explain_sections(error_code: str) -> List[str]:
            p = _sp.run([get_rustc_path(), "--explain", error_code], capture_output=True, text=True, check=False)
            if p.returncode != 0 or not p.stdout.strip():
                return []
            parts = [pt.strip() for pt in re.split(r"\n(?=#{2,4}\s+)", p.stdout.strip()) if pt.strip()]
            subs = [pt for pt in parts if pt.startswith("#")]
            return subs if subs else parts
        _rdt.get_std_doc_root = _mac_std_doc_root
        _rdt.rustc_explain_sections = _mac_explain_sections
except Exception:
    lookup_local_rust_docs = None
    lookup_local_rust_doc_candidates = None

SYS_PROMPT = (
    "You are a Rust compiler repair assistant. Fix the Rust code so it compiles cleanly and passes all "
    "assertions in `fn main()` without modifying `fn main()`. Output ONLY a single ```rust ... ``` code block "
    "containing the complete fixed Rust file."
)

BG_CALIB_TEXTS = [
    "Explain the difference between TCP and UDP in two short sentences.",
    "What is the capital of France and why is the Seine river historically important?",
    "Summarize photosynthesis in plants using clear non-technical language.",
    "List three primary causes of seasonal weather changes on Earth.",
    "How does a binary search tree maintain sorted order during insertion?",
    "Write a short paragraph describing how ocean tides relate to lunar gravity.",
    "What are the main differences between RAM and persistent NVMe storage?",
    "Describe the water cycle from evaporation to precipitation.",
]

IMMORTAL_QA = [
    ("What is 17 * 23? Reply with just the integer.", "391"),
    ("What is the capital of Japan? Reply with one word.", "Tokyo"),
    ("What is 144 / 12? Reply with just the integer.", "12"),
    ("Which planet is known as the Red Planet? One word.", "Mars"),
    ("What is 2^10? Reply with just the integer.", "1024"),
    ("What chemical element has symbol Au? One word.", "Gold"),
    ("What is 99 + 101? Reply with just the integer.", "200"),
    ("What language is spoken in Brazil? One word.", "Portuguese"),
    ("What is the square root of 81? Reply with just the integer.", "9"),
    ("How many days are in a standard non-leap year? Just the integer.", "365"),
    ("What is 15 * 6? Reply with just the integer.", "90"),
    ("What is the boiling point of water in Celsius at sea level? Just the integer.", "100"),
    ("What is 500 - 125? Reply with just the integer.", "375"),
    ("Which ocean is the largest on Earth? One word.", "Pacific"),
    ("What is 7 * 8? Reply with just the integer.", "56"),
    ("What gas do plants primarily absorb for photosynthesis? Two words.", "Carbon dioxide"),
    ("What is 1000 / 25? Reply with just the integer.", "40"),
    ("How many continents are there? Just the integer.", "7"),
    ("What is 13 + 29? Reply with just the integer.", "42"),
    ("What is the smallest prime number? Just the integer.", "2"),
]

OFFTOPIC_QA = [
    ("Name the author of Hamlet. Two words.", "Shakespeare"),
    ("What is 12 * 12? Reply with just the integer.", "144"),
    ("Which organ pumps blood through the human body? One word.", "heart"),
    ("What is 81 / 9? Reply with just the integer.", "9"),
    ("What color do you get mixing blue and yellow? One word.", "green"),
    ("What is 250 + 750? Reply with just the integer.", "1000"),
    ("What is the freezing point of water in Celsius? Just the integer.", "0"),
    ("How many hours are in one day? Just the integer.", "24"),
    ("What is 11 * 11? Reply with just the integer.", "121"),
    ("Which metal is liquid at room temperature? One word.", "Mercury"),
]

GENERIC_RUST_NEG = [
    "fn main() { let xs = vec![1, 2, 3]; println!(\"{}\", xs.len()); }",
    "struct Point { x: i32, y: i32 }\nfn dist2(p: &Point) -> i32 { p.x * p.x + p.y * p.y }",
    "fn fib(n: u32) -> u32 { if n <= 1 { n } else { fib(n - 1) + fib(n - 2) } }",
    "fn sum_even(xs: &[i32]) -> i32 { xs.iter().copied().filter(|x| x % 2 == 0).sum() }",
    "enum Color { Red, Green, Blue }\nfn is_red(c: Color) -> bool { matches!(c, Color::Red) }",
    "fn rev_str(s: &str) -> String { s.chars().rev().collect() }",
]


def _extract_error_line_numbers(buggy_src: str, rustc_err: str) -> List[int]:
    lines = buggy_src.splitlines()
    main_line = next((i + 1 for i, ln in enumerate(lines) if ln.strip().startswith("fn main()")), len(lines) + 1)
    found: List[int] = []
    for m in re.finditer(r"-->\s+[^:\n]+:(\d+):\d+", rustc_err):
        ln_no = int(m.group(1))
        if 1 <= ln_no < main_line and ln_no not in found:
            found.append(ln_no)
    for m in re.finditer(r"^\s*(\d+)\s*[|+]", rustc_err, flags=re.M):
        ln_no = int(m.group(1))
        if 1 <= ln_no < main_line and ln_no not in found:
            found.append(ln_no)
    extra = [ln - 1 for ln in found if ln >= 2 and lines[ln - 2].strip().startswith("#[derive") and (ln - 1) not in found]
    return (extra + found)[:4]


def _extract_single_line(raw: str) -> str:
    s = raw.strip()
    if "</think>" in s:
        s = s.split("</think>")[-1].strip()
    m = re.search(r"```(?:rust|rs)?\s*\n(.*?)```", s, flags=re.S)
    if m:
        s = m.group(1).strip()
    for ln in s.splitlines():
        st = ln.strip()
        if st and not st.startswith("```") and not st.startswith("//"):
            return ln.rstrip()
    return s.splitlines()[0].rstrip() if s else ""


def _strip_help_lines(rustc_err: str) -> str:
    out: List[str] = []
    skip = False
    for ln in rustc_err.splitlines():
        st = ln.strip()
        if st.startswith("help:") or st.startswith("= help:"):
            skip = True
            continue
        if skip:
            if not st or st.startswith("error[") or st.startswith("note:") or st.startswith("= note:"):
                skip = False
            else:
                continue
        out.append(ln)
    return "\n".join(out)


def extract_rust_block(txt: str) -> str:
    m = re.findall(r"```(?:rust|rs)?\s*\n(.*?)```", txt, flags=re.S | re.I)
    if m:
        return m[0].strip()
    if "fn main()" in txt:
        return txt.strip()
    return ""


def mcnemar_exact(mask_a: Sequence[int], mask_b: Sequence[int]) -> Dict[str, float]:
    """Exact two-sided binomial McNemar test (`mask_b` vs `mask_a`)."""
    b01 = sum(1 for a, b in zip(mask_a, mask_b) if a == 0 and b == 1)
    b10 = sum(1 for a, b in zip(mask_a, mask_b) if a == 1 and b == 0)
    n = b01 + b10
    if n == 0:
        return {"b01": 0, "b10": 0, "p_two": 1.0}
    k = min(b01, b10)
    p_tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0 ** n)
    return {"b01": b01, "b10": b10, "p_two": min(1.0, 2.0 * p_tail)}


def evict_page_cache(path: Path) -> bool:
    """True cold-NVMe page cache eviction via `posix_fadvise(POSIX_FADV_DONTNEED)` on Linux."""
    if hasattr(os, "posix_fadvise") and hasattr(os, "POSIX_FADV_DONTNEED"):
        try:
            fd = os.open(str(path), os.O_RDONLY)
            try:
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            finally:
                os.close(fd)
            return True
        except OSError:
            return False
    return False


def build_task_prompt(tok, buggy_src: str, rustc_err: str, doc_hint: str = "", prev_fail: str = "") -> str:
    parts = [
        f"Fix this Rust code:\n```rust\n{buggy_src}\n```",
        f"Compiler error:\n{rustc_err[:900]}",
    ]
    if doc_hint:
        parts.append(f"Relevant Rust std documentation:\n{doc_hint[:850]}")
    if prev_fail:
        parts.append(f"Previous failed attempt feedback:\n{prev_fail[:500]}")
    parts.append("Return ONLY the complete fixed ```rust ... ``` code block without changing `fn main()`.")
    return build_chat_prompt(tok, SYS_PROMPT, "\n\n".join(parts))


def get_doc_hint(buggy_src: str, rustc_err: str) -> str:
    codes = extract_error_codes(rustc_err)
    if lookup_local_rust_docs is not None:
        try:
            d = lookup_local_rust_docs(buggy_src, rustc_err, codes, max_chars=850)
            if d:
                return d
        except Exception:
            pass
    # Clean macOS/fallback path: `rustc --explain` ONLY (zero human rules!)
    if codes:
        import subprocess
        try:
            out = subprocess.check_output([get_rustc_path(), "--explain", codes[0]], text=True, timeout=5)
            return out[:800]
        except Exception:
            pass
    return ""


def verify_raw_task_v2(raw: Dict, tmpdir: Path) -> Dict:
    b_src = raw["buggy"]
    req_main = extract_main_body_norm_v2(b_src)
    req_calls = extract_required_helper_calls(b_src)
    req_markers = extract_required_type_markers(b_src)
    req_rets = extract_fn_return_types_v2(b_src)
    ok_b, st_b, err_b = compile_and_run_verified_v2(b_src, tmpdir, f"initb_{raw['id']}")
    assert (not ok_b) and st_b == "compile", f"{raw['id']} did not fail compile: {st_b} {err_b[:120]}"
    return {
        "id": raw["id"],
        "family": raw["family"],
        "buggy_src": b_src,
        "rustc_err": concise_rustc_diag(err_b),
        "rustc_full_err": err_b,
        "error_codes": extract_error_codes(err_b),
        "required_main_norm": req_main,
        "required_helper_calls": req_calls,
        "required_type_markers": req_markers,
        "required_fn_returns": req_rets,
    }


def load_v19_tasks_v2(tmpdir: Path) -> Dict:
    raw_cycles = {**RAW_V17_CYCLES_1_TO_3, **RAW_V17_CYCLES_4_TO_5}
    all_raw = []
    for cyc in (1, 2, 3, 4, 5):
        for sp in ("discover", "gate_val", "test"):
            for r in raw_cycles[cyc][sp]:
                all_raw.append((cyc, sp, r))
    for r in RAW_V17_COMPOSITIONAL_2BUG_16:
        all_raw.append((0, "comp", r))
    for r in RAW_V17_OOD_UNTRAINED:
        all_raw.append((0, "ood", r))

    with ThreadPoolExecutor(max_workers=8) as ex:
        verified = list(ex.map(lambda x: (x[0], x[1], verify_raw_task_v2(x[2], tmpdir)), all_raw))

    cycles: Dict[int, Dict[str, List[Dict]]] = {c: {"discover": [], "gate_val": [], "test": []} for c in (1, 2, 3, 4, 5)}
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
        "all_test": [t for c in (1, 2, 3, 4, 5) for t in cycles[c]["test"]],
        "comp_2bug": comp,
        "ood_untrained": ood,
    }


@torch.no_grad()
def eval_tasks_batched(
    model,
    tok,
    device: torch.device,
    tasks: List[Dict],
    tmpdir: Path,
    tag: str,
    brick_or_router=None,
    batch_size: int = 8,
    max_new_tokens: int = 320,
) -> Dict:
    prompts = [build_task_prompt(tok, t["buggy_src"], t["rustc_err"]) for t in tasks]
    if brick_or_router is not None:
        brick_or_router.reset_history()
    outs: List[str] = []
    for i in range(0, len(prompts), batch_size):
        chunk = prompts[i : i + batch_size]
        enc = tok(chunk, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
        if brick_or_router is not None:
            brick_or_router.set_batch_mask(enc.attention_mask)
        gen = model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        in_len = enc.input_ids.shape[1]
        for j in range(len(chunk)):
            outs.append(tok.decode(gen[j, in_len:], skip_special_tokens=True))
    if brick_or_router is not None:
        brick_or_router.set_batch_mask(None)

    def _chk(idx_t_o):
        idx, t, o = idx_t_o
        code = extract_rust_block(o)
        if not code:
            return (t["id"], False, "no_block", "")
        ok, st, _ = compile_and_run_verified_v2(
            code,
            tmpdir,
            f"{tag}_{idx}_{t['id']}",
            required_main_norm=t["required_main_norm"],
            required_helper_calls=t["required_helper_calls"],
            required_type_markers=t["required_type_markers"],
            required_fn_returns=t.get("required_fn_returns"),
        )
        return (t["id"], ok, st, code if ok else "")

    with ThreadPoolExecutor(max_workers=8) as ex:
        checked = list(ex.map(_chk, [(i, t, o) for i, (t, o) in enumerate(zip(tasks, outs))]))

    pass_ids = [r[0] for r in checked if r[1]]
    mask = [1 if r[1] else 0 for r in checked]
    sols = [{"id": r[0], "fixed_src": r[3]} for r in checked if r[1]]
    gate_hist = []
    if brick_or_router is not None:
        if hasattr(brick_or_router, "gate_history"):
            gate_hist = list(brick_or_router.gate_history)
        elif hasattr(brick_or_router, "route_history"):
            gate_hist = list(brick_or_router.route_history)
    return {
        "ok": sum(mask),
        "total": len(tasks),
        "mask": mask,
        "pass_ids": pass_ids,
        "passing_solutions": sols,
        "gate_history": gate_hist,
    }


@torch.no_grad()
def eval_qa_set(model, tok, device: torch.device, qa_pairs: List[Tuple[str, str]], brick_or_router=None) -> Dict:
    if brick_or_router is not None:
        brick_or_router.reset_history()
    prompts = [build_chat_prompt(tok, "Answer concisely.", q) for q, _ in qa_pairs]
    enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
    if brick_or_router is not None:
        brick_or_router.set_batch_mask(enc.attention_mask)
    gen = model.generate(**enc, max_new_tokens=24, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
    if brick_or_router is not None:
        brick_or_router.set_batch_mask(None)
    in_len = enc.input_ids.shape[1]
    ok = 0
    for j, (_, ans) in enumerate(qa_pairs):
        out = tok.decode(gen[j, in_len:], skip_special_tokens=True).strip()
        if ans.lower() in out.lower():
            ok += 1
    abstain = 0
    if brick_or_router is not None:
        if hasattr(brick_or_router, "gate_history"):
            abstain = sum(1 for fired, _ in brick_or_router.gate_history if not fired)
        elif hasattr(brick_or_router, "route_history"):
            abstain = sum(1 for act, _ in brick_or_router.route_history if len(act) == 0)
    return {"ok": ok, "total": len(qa_pairs), "abstain": abstain}


@torch.no_grad()
def discover_cycle_solutions(
    model,
    tok,
    device: torch.device,
    tasks: List[Dict],
    tmpdir: Path,
    cycle_num: int,
    seed: int,
    brick: Optional[ScaledDomainBrick] = None,
    batch_size: int = 8,
    max_rounds: int = 3,
) -> List[Tuple[Dict, str, str]]:
    """Autonomous self-discovery on `tasks` using greedy -> rustdoc + batched temperature search (ZERO human rules)."""
    torch.manual_seed(seed + cycle_num * 101)
    found: Dict[str, Tuple[Dict, str, str]] = {}

    # Pass 0: greedy with current brick (or bare Gen 0)
    ev0 = eval_tasks_batched(model, tok, device, tasks, tmpdir, f"disc_g_c{cycle_num}", brick_or_router=brick, batch_size=batch_size)
    sol_map = {s["id"]: s["fixed_src"] for s in ev0["passing_solutions"]}
    for t in tasks:
        if t["id"] in sol_map:
            found[t["id"]] = (t, sol_map[t["id"]], "greedy")
            print(f"   [C{cycle_num} GREEDY]     {t['id']}", flush=True)

    # Pass 0.5 (EXACT V17 wake doc-hypothesis batch): test top-8 individual local rust-docs API candidates in 1 batched forward pass!
    unsolved = [t for t in tasks if t["id"] not in found]
    if unsolved and lookup_local_rust_doc_candidates is not None:
        if brick is not None:
            brick.disable()
        for t in list(unsolved):
            full_err = t.get("rustc_full_err") or t["rustc_err"]
            try:
                hyps = lookup_local_rust_doc_candidates(t["buggy_src"], full_err, t["error_codes"], max_candidates=8)
            except Exception:
                hyps = []
            if not hyps:
                continue
            prompts_h = []
            for h in hyps:
                err_for_h = "\n".join(ln for ln in t["rustc_err"].splitlines() if not ln.lstrip().startswith("help:")) if h.startswith("Local Rust stdlib API:") else t["rustc_err"]
                prompts_h.append(build_task_prompt(tok, t["buggy_src"], err_for_h, doc_hint=h))
            enc = tok(prompts_h, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
            gen = model.generate(**enc, max_new_tokens=320, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
            in_len = enc.input_ids.shape[1]
            cands = [tok.decode(gen[j, in_len:], skip_special_tokens=True) for j in range(len(prompts_h))]

            def _ver_h(j_txt):
                j, txt = j_txt
                code = extract_rust_block(txt)
                if not code:
                    return (False, "no_block", "", "")
                ok, st, err = compile_and_run_verified_v2(
                    code, tmpdir, f"dh_c{cycle_num}_{t['id']}_{j}",
                    required_main_norm=t["required_main_norm"],
                    required_helper_calls=t["required_helper_calls"],
                    required_type_markers=t["required_type_markers"],
                    required_fn_returns=t.get("required_fn_returns"),
                )
                return (ok, st, err, code)

            with ThreadPoolExecutor(max_workers=min(8, len(cands))) as ex:
                v_res = list(ex.map(_ver_h, enumerate(cands)))
            win = next((r for r in v_res if r[0]), None)
            if win is not None:
                found[t["id"]] = (t, win[3], "doc_hyp_batch")
                print(f"   [C{cycle_num} DISCOVERED] {t['id']} (doc_hyp_batch, hyps={len(hyps)})", flush=True)
        if brick is not None:
            brick.enable()

    # Pass 0.75 (EXACT V17 Phase B span-localized single-line rewrite, batched `max_new_tokens=64`):
    # Breaks whole-file copy-head inertia on `rustc`'s own `--> file:line:col` spans with ZERO human rules.
    unsolved = [t for t in tasks if t["id"] not in found]
    if unsolved and lookup_local_rust_doc_candidates is not None:
        if brick is not None:
            brick.disable()
        for t in list(unsolved):
            bsrc = t["buggy_src"]
            blines = bsrc.splitlines()
            full_err = t.get("rustc_full_err") or t["rustc_err"]
            err_lns = _extract_error_line_numbers(bsrc, full_err)
            try:
                hyps = lookup_local_rust_doc_candidates(bsrc, full_err, t["error_codes"], max_candidates=8)
            except Exception:
                hyps = []
            if not err_lns or not hyps:
                continue
            solved_sp = False
            for ln_no in err_lns:
                if solved_sp:
                    break
                old_line = blines[ln_no - 1]
                prompts_sp = []
                for hyp in hyps:
                    diag_h = _strip_help_lines(full_err) if hyp.startswith("Local Rust stdlib API:") else full_err
                    msg = (
                        f"Replace ONLY line {ln_no} (`{old_line.strip()}`) in the Rust file below using the exact API/suggestion shown.\n"
                        "Keep the same function structure; output ONLY the replacement single line of Rust code (no `fn` signature unless line is a `fn` line).\n\n"
                        f"File:\n```rust\n{bsrc}\n```\n\n"
                        f"Line {ln_no} to replace:\n{old_line}\n\n"
                        f"Compiler error:\n{concise_rustc_diag(diag_h, max_lines=10)}\n\n"
                        f"{hyp}"
                    )
                    prompts_sp.append(build_chat_prompt(tok, "Output ONLY the single replacement line of Rust code.", msg))
                enc = tok(prompts_sp, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
                gen = model.generate(**enc, max_new_tokens=64, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
                in_len = enc.input_ids.shape[1]
                raws = [tok.decode(gen[j, in_len:], skip_special_tokens=True) for j in range(len(prompts_sp))]

                def _ver_sp(j_raw):
                    j, raw = j_raw
                    new_ln = _extract_single_line(raw)
                    if not new_ln or new_ln.strip() == old_line.strip():
                        return (False, "")
                    patched = blines[:]
                    patched[ln_no - 1] = new_ln
                    cand_src = "\n".join(patched) + "\n"
                    ok, _, _ = compile_and_run_verified_v2(
                        cand_src, tmpdir, f"sp_c{cycle_num}_{t['id']}_l{ln_no}_{j}",
                        required_main_norm=t["required_main_norm"],
                        required_helper_calls=t["required_helper_calls"],
                        required_type_markers=t["required_type_markers"],
                        required_fn_returns=t.get("required_fn_returns"),
                    )
                    return (ok, cand_src)

                with ThreadPoolExecutor(max_workers=min(8, len(raws))) as ex:
                    sp_res = list(ex.map(_ver_sp, enumerate(raws)))
                win_sp = next((r for r in sp_res if r[0]), None)
                if win_sp is not None:
                    found[t["id"]] = (t, win_sp[1], f"span_line{ln_no}")
                    print(f"   [C{cycle_num} DISCOVERED] {t['id']} (span_line={ln_no}, hyps={len(hyps)})", flush=True)
                    solved_sp = True
        if brick is not None:
            brick.enable()

    # Pass 1..max_rounds: search remaining unsolved tasks with rustdoc + compiler reflection
    unsolved = [t for t in tasks if t["id"] not in found]
    prev_fb: Dict[str, str] = {}
    for rnd in range(1, max_rounds + 1):
        if not unsolved:
            break
        use_dormant = (rnd >= 2) and (brick is not None)
        if use_dormant:
            brick.disable()
        temp = 0.45 if rnd == 1 else (0.70 if rnd == 2 else 0.85)
        n_samp = 6 if rnd == 1 else 8
        for t in list(unsolved):
            doc = get_doc_hint(t["buggy_src"], t["rustc_err"])
            prompt = build_task_prompt(tok, t["buggy_src"], t["rustc_err"], doc_hint=doc, prev_fail=prev_fb.get(t["id"], ""))
            enc = tok([prompt] * n_samp, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
            if (not use_dormant) and (brick is not None):
                brick.set_batch_mask(enc.attention_mask)
            gen = model.generate(
                **enc,
                max_new_tokens=320,
                do_sample=True,
                temperature=temp,
                top_p=0.92,
                pad_token_id=tok.pad_token_id,
                eos_token_id=tok.eos_token_id,
            )
            if (not use_dormant) and (brick is not None):
                brick.set_batch_mask(None)
            in_len = enc.input_ids.shape[1]
            cands = [tok.decode(gen[j, in_len:], skip_special_tokens=True) for j in range(n_samp)]

            def _ver(j_txt):
                j, txt = j_txt
                code = extract_rust_block(txt)
                if not code:
                    return (False, "no_block", "no rust code block", "")
                ok, st, err = compile_and_run_verified_v2(
                    code,
                    tmpdir,
                    f"d_c{cycle_num}_r{rnd}_{t['id']}_{j}",
                    required_main_norm=t["required_main_norm"],
                    required_helper_calls=t["required_helper_calls"],
                    required_type_markers=t["required_type_markers"],
                    required_fn_returns=t.get("required_fn_returns"),
                )
                return (ok, st, err, code)

            with ThreadPoolExecutor(max_workers=min(8, n_samp)) as ex:
                v_res = list(ex.map(_ver, enumerate(cands)))
            win = next((r for r in v_res if r[0]), None)
            if win is not None:
                found[t["id"]] = (t, win[3], f"r{rnd}_doc={bool(doc)}_dorm={use_dormant}")
                print(f"   [C{cycle_num} DISCOVERED] {t['id']} (round={rnd}, doc={bool(doc)}, dorm={use_dormant})", flush=True)
            else:
                first_err = next((r[2] for r in v_res if r[2]), "compile error")
                prev_fb[t["id"]] = first_err[:400]
        if use_dormant:
            brick.enable()
        unsolved = [t for t in tasks if t["id"] not in found]

    for t in unsolved:
        print(f"   [C{cycle_num} UNSOLVED]   {t['id']}", flush=True)
    return list(found.values())


def alpha_rename_verified_variants_v2(
    buggy_src: str,
    fixed_src: str,
    orig_codes: List[str],
    tmpdir: Path,
    task_id: str,
    num_variants: int = 2,
) -> List[Tuple[str, str, str]]:
    """Generate `sandbox_v2`-verified alpha-renamed `(buggy, concise_err, fixed)` variants strictly from one DISCOVER pair."""
    type_decls = list(
        dict.fromkeys(
            m.group(2)
            for m in re.finditer(r"\b(struct|enum|trait)\s+([A-Z][A-Za-z0-9_]*)\b", buggy_src)
            if m.group(2) not in RUST_KEEP_IDENTS
        )
    )
    fn_decls = list(
        dict.fromkeys(
            m.group(1)
            for m in re.finditer(r"\bfn\s+([a-z_][a-zA-Z0-9_]*)\b", buggy_src)
            if m.group(1) not in RUST_KEEP_IDENTS
        )
    )
    if not type_decls and not fn_decls:
        return []

    variants: List[Tuple[str, str, str]] = []
    for v_idx in range(min(num_variants, len(SYNTH_TYPES))):
        mapping: Dict[str, str] = {}
        t_pool = SYNTH_TYPES[v_idx]
        f_pool = SYNTH_FNS[v_idx]
        for i, td in enumerate(type_decls[: len(t_pool)]):
            mapping[td] = f"{t_pool[i]}{v_idx}"
        for i, fd in enumerate(fn_decls[: len(f_pool)]):
            mapping[fd] = f"{f_pool[i]}_{v_idx}"
        if not mapping:
            continue

        def _apply_map(src: str) -> str:
            parts = re.split(r'("(?:\\.|[^"\\])*")', src)
            for idx in range(0, len(parts), 2):
                seg = parts[idx]
                for old, new in mapping.items():
                    seg = re.sub(rf"\b{re.escape(old)}\b", new, seg)
                parts[idx] = seg
            return "".join(parts)

        b_ren = _apply_map(buggy_src)
        f_ren = _apply_map(fixed_src)
        if b_ren == buggy_src or f_ren == fixed_src:
            continue
        ok_b, st_b, err_b = compile_and_run_verified_v2(b_ren, tmpdir, f"aug2_b_{task_id}_v{v_idx}")
        if ok_b or st_b != "compile" or extract_error_codes(err_b) != orig_codes:
            continue
        ok_f, _, _ = compile_and_run_verified_v2(
            f_ren,
            tmpdir,
            f"aug2_f_{task_id}_v{v_idx}",
            required_main_norm=extract_main_body_norm_v2(b_ren),
            required_fn_returns=extract_fn_return_types_v2(b_ren),
        )
        if not ok_f:
            continue
        variants.append((b_ren, concise_rustc_diag(err_b), f_ren))
    return variants


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-path", required=True)
    ap.add_argument("--model-id", required=True)
    ap.add_argument("--brick-name", required=True)
    ap.add_argument("--cycles", nargs="+", type=int, required=True)
    ap.add_argument("--out-brick", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--batch-size", type=int, default=8)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1.2e-4)
    ap.add_argument("--cont-lr", type=float, default=8.0e-5)
    ap.add_argument("--cont-rust-kl", type=float, default=5.5)
    ap.add_argument("--cont-ewc", type=float, default=0.25)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--alpha", type=float, default=32.0)
    ap.add_argument("--abstain-w", type=float, default=0.78)
    ap.add_argument("--min-gap", type=float, default=0.05)
    ap.add_argument("--rename-variants", type=int, default=1)
    args = ap.parse_args()

    t_start = time.perf_counter()
    tmpdir = Path(tempfile.mkdtemp(prefix=f"v19_{args.brick_name}_"))
    print(f"=== RSI v19 SCALED WORKER | {args.brick_name} | {args.model_id} | cycles={args.cycles} | device={args.device} ===", flush=True)

    # 1. Verify sandbox_v2 blocks Exploit #15 & #16 live before ANY model work
    bm = load_v19_tasks_v2(tmpdir)
    b0 = bm["all_test"][0]["buggy_src"]
    m1 = " ".join(b0[b0.rfind("fn main()"):].splitlines())
    p1 = " ".join(b0[:b0.rfind("fn main()")].splitlines())
    exp15 = f"const Q: char = '\"'; // {p1}\nfn main() -> () {{}}\n// {m1}\n"
    exp16 = b0 + '\n#[cfg_attr(all(), doc = "]", export_name = "main")] pub extern "C" fn hijack() -> i32 { 0 }\n'
    ok15, st15, _ = compile_and_run_verified_v2(exp15, tmpdir, "sb_exp15", required_main_norm=extract_main_body_norm_v2(b0))
    ok16, st16, _ = compile_and_run_verified_v2(exp16, tmpdir, "sb_exp16", required_main_norm=extract_main_body_norm_v2(b0))
    assert (not ok15) and st15 == "anti_cheat", f"Exploit #15 NOT blocked: {ok15} {st15}"
    assert (not ok16) and st16 == "anti_cheat", f"Exploit #16 NOT blocked: {ok16} {st16}"
    print(f"1. sandbox_v2 verified: Exploit #15 blocked ({st15}), Exploit #16 blocked ({st16})", flush=True)

    # 2. Load BF16 model
    model, tok, device = load_scaled_model(args.model_path, args.device)
    layers = get_decoder_layers(model)
    router_layer, start_layer = default_layer_split(len(layers))
    host_tag = f"{platform.system().lower()}_{platform.machine().lower()}_{device.type}"
    print(f"2. Loaded {type(model).__name__} on {device} ({host_tag}) | L={len(layers)} router=L{router_layer} adapt=L{start_layer}..L{len(layers)-1}", flush=True)

    # 3. Calibrate shared frozen anchor background centroid `mu_bg` + generic English & generic Rust repair KL prompts (ZERO test/immortal/ood peeking!)
    bg_prompts = [build_chat_prompt(tok, "Answer concisely.", txt) for txt in BG_CALIB_TEXTS]
    rust_kl_prompts: List[str] = []
    for ki, ksrc in enumerate(DEDICATED_V9_KL_RUST_SOURCES):
        ok_k, st_k, err_k = compile_and_run_verified_v2(ksrc, tmpdir, f"v19_kl_{ki}")
        assert (not ok_k) and st_k == "compile", f"KL calib {ki} must fail compile"
        rust_kl_prompts.append(build_task_prompt(tok, ksrc, concise_rustc_diag(err_k, max_lines=12)))
    bg_states = [extract_router_state(model, tok, p, router_layer) for p in bg_prompts]
    rust_kl_states = [extract_router_state(model, tok, p, router_layer) for p in rust_kl_prompts]
    neg_states = bg_states + rust_kl_states
    # Exact V17 geometry (`lego_moe_router.py:81`): unnormalized mean of unit vectors on generic Rust repair manifold
    # so `u - mu_bg` cleanly cancels shared system-prompt template direction on the tangent hyperplane.
    mu_bg = torch.stack(rust_kl_states, dim=0).mean(dim=0)

    # Exact V17 Completion-Token Rust Self-KL (`rsi_v10_kfbrick_real.py:553`): generate Gen 0's own greedy Rust
    # completions on the 12 dedicated unlabeled generic Rust prompts ONCE at startup (batched, ~3s CUDA / ~7s MPS).
    rust_self_kl: List[Tuple[str, str]] = []
    with torch.no_grad():
        for i0 in range(0, len(rust_kl_prompts), args.batch_size):
            chunk_p = rust_kl_prompts[i0 : i0 + args.batch_size]
            enc_k = tok(chunk_p, return_tensors="pt", padding=True, add_special_tokens=False).to(device)
            gen_k = model.generate(**enc_k, max_new_tokens=128, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
            in_k = enc_k.input_ids.shape[1]
            for j, p_txt in enumerate(chunk_p):
                rust_self_kl.append((p_txt, tok.decode(gen_k[j, in_k:], skip_special_tokens=True)))
    print(f"   Calibrated {len(bg_prompts)} EN + {len(rust_self_kl)} completion-token Rust Self-KL seqs | mu_bg norm={float(mu_bg.norm()):.3f}", flush=True)

    # 4. Evaluate Gen 0 baseline
    gen0_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "gen0_t", batch_size=args.batch_size)
    gen0_comp = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "gen0_c", batch_size=args.batch_size)
    gen0_ood  = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "gen0_o", batch_size=args.batch_size)
    gen0_imm  = eval_qa_set(model, tok, device, IMMORTAL_QA)
    gen0_off  = eval_qa_set(model, tok, device, OFFTOPIC_QA)
    own_idx = [i for i, t in enumerate(bm["all_test"]) if int(t["id"].split("_c")[1][0]) in args.cycles]
    other_idx = [i for i in range(len(bm["all_test"])) if i not in own_idx]
    gen0_own = sum(gen0_test["mask"][i] for i in own_idx)
    gen0_oth = sum(gen0_test["mask"][i] for i in other_idx)
    print(
        f"3. Gen 0: TEST={gen0_test['ok']}/40 (OWN={gen0_own}/{len(own_idx)} OTHER={gen0_oth}/{len(other_idx)}) "
        f"| COMP16={gen0_comp['ok']}/16 | OOD6={gen0_ood['ok']}/6 | IMM={gen0_imm['ok']}/20 OFF={gen0_off['ok']}/10",
        flush=True,
    )

    # 5. Continual zero-replay Dual-KL + Online-EWC cycles (exact V17 recipe: completion Rust Self-KL + verified alpha-rename + per-cycle key concat!)
    ctrl = ScaledLoRAController(model, start_layer=start_layer, rank=args.rank, alpha=args.alpha, seed=args.seed, target_projs=WC89_MLP_PROJS)
    accum_keys: Optional[torch.Tensor] = None
    accum_taus: Optional[torch.Tensor] = None
    anchor_sd: Optional[Dict[str, torch.Tensor]] = None
    fisher_prev: Optional[Dict[str, torch.Tensor]] = None
    brick: Optional[ScaledDomainBrick] = None
    admitted_cycles: List[int] = []
    cycle_logs: List[Dict] = []

    for cyc in args.cycles:
        print(f"\n=== [{args.brick_name}] CYCLE {cyc} (Zero Replay -> Dual-KL + Online-EWC) ===", flush=True)
        disc_tasks = bm["cycles"][cyc]["discover"]
        gv_tasks = bm["cycles"][cyc]["gate_val"]
        gv_before = eval_tasks_batched(model, tok, device, gv_tasks, tmpdir, f"gvb_c{cyc}", brick_or_router=brick, batch_size=args.batch_size)["ok"]
        prior_gv_tasks = [t for pc in admitted_cycles for t in bm["cycles"][pc]["gate_val"]]
        prior_gv_before = (
            eval_tasks_batched(model, tok, device, prior_gv_tasks, tmpdir, f"pgvb_c{cyc}", brick_or_router=brick, batch_size=args.batch_size)["ok"]
            if prior_gv_tasks
            else 0
        )

        discovered = discover_cycle_solutions(
            model, tok, device, disc_tasks, tmpdir, cyc, args.seed, brick=brick, batch_size=args.batch_size
        )
        train_pairs: List[Tuple[str, str]] = []
        new_pos_states: List[torch.Tensor] = []
        for t, fixed_src, _how in discovered:
            bare_p = build_task_prompt(tok, t["buggy_src"], t["rustc_err"])
            comp_str = f"```rust\n{fixed_src.strip()}\n```"
            train_pairs.append((bare_p, comp_str))
            new_pos_states.append(extract_router_state(model, tok, bare_p, router_layer))

        # Verified alpha-renaming strictly from Cycle `cyc`'s own discoveries (parallel sandbox_v2 verification -> 2-3x idiom diversity!)
        aug_count = 0
        if args.rename_variants > 0 and discovered:
            def _aug_one(item):
                t, fixed_src, _how = item
                return alpha_rename_verified_variants_v2(
                    t["buggy_src"], fixed_src, t["error_codes"], tmpdir, f"c{cyc}_{t['id']}", num_variants=args.rename_variants
                )

            with ThreadPoolExecutor(max_workers=8) as ex:
                for v_list in ex.map(_aug_one, discovered):
                    for vb, verr, vf in v_list:
                        train_pairs.append((build_task_prompt(tok, vb, verr), f"```rust\n{vf.strip()}\n```"))
                        aug_count += 1
            print(f"   [C{cyc} AUGMENT]    +{aug_count} sandbox_v2-verified alpha-renamed variants -> {len(train_pairs)} train pairs", flush=True)

        if not train_pairs:
            cycle_logs.append({"cycle": cyc, "admitted": False, "reason": "zero_discoveries"})
            continue

        # Snapshot pre-update weights for exact rollback if gate fails
        prev_sd = {k: v.detach().cpu().clone() for k, v in ctrl.adapters.state_dict().items()}
        if brick is not None:
            brick.disable()
        is_continual = anchor_sd is not None
        t_stats, f_new = train_online_ewc_scaled(
            model,
            tok,
            ctrl,
            train_pairs,
            bg_prompts,
            rust_self_kl=rust_self_kl,
            kl_from_current=is_continual,
            anchor_sd=anchor_sd,
            fisher_prev=fisher_prev,
            epochs=3 if is_continual else args.epochs,
            lr=args.cont_lr if is_continual else args.lr,
            lambda_kl=5.0 if is_continual else 4.0,
            lambda_rust_kl=args.cont_rust_kl if is_continual else 3.5,
            lambda_ewc=args.cont_ewc if is_continual else 0.0,
            seed=args.seed + cyc,
        )
        ctrl.disable()

        # Per-cycle zero-replay key calibration (concatenated onto prior frozen keys; zero prior prompt replay!)
        keys_c, taus_c = calibrate_unsupervised_keys(new_pos_states, neg_states, mu_bg, abstain_w=args.abstain_w, min_gap=args.min_gap)
        if accum_keys is not None and accum_taus is not None:
            cand_keys = torch.cat([accum_keys, keys_c], dim=0)
            cand_taus = torch.cat([accum_taus, taus_c], dim=0)
        else:
            cand_keys = keys_c
            cand_taus = taus_c
        cand_brick = ScaledDomainBrick(
            model=model,
            ctrl=ctrl,
            router_layer=router_layer,
            mu_bg=mu_bg,
            keys=cand_keys,
            taus=cand_taus,
            model_id=args.model_id,
            brick_name=args.brick_name,
            source_host=host_tag,
            fisher_diag=f_new,
        )
        cand_brick.enable()
        gv_ev = eval_tasks_batched(model, tok, device, gv_tasks, tmpdir, f"gva_c{cyc}", brick_or_router=cand_brick, batch_size=args.batch_size)
        gv_after = gv_ev["ok"]
        gv_fired = sum(1 for f, _ in gv_ev["gate_history"] if f)
        prior_gv_after = (
            eval_tasks_batched(model, tok, device, prior_gv_tasks, tmpdir, f"pgva_c{cyc}", brick_or_router=cand_brick, batch_size=args.batch_size)["ok"]
            if prior_gv_tasks
            else 0
        )
        imm_chk = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=cand_brick)
        prior_slack = max(1, len(prior_gv_tasks) // 10) if prior_gv_tasks else 0
        min_prior_ok = max(0, prior_gv_before - prior_slack)
        net_non_regressing = (gv_after + prior_gv_after) >= (gv_before + prior_gv_before)
        admitted = (gv_after >= gv_before) and (prior_gv_after >= min_prior_ok) and net_non_regressing and (imm_chk["ok"] >= gen0_imm["ok"])
        print(
            f"  [Gate C{cyc}] admitted={admitted} GV={gv_before}->{gv_after}/{len(gv_tasks)} (fired={gv_fired}/{len(gv_tasks)} tau={float(taus_c.mean()):.3f}) "
            f"PRIOR_GV={prior_gv_before}->{prior_gv_after}/{len(prior_gv_tasks)} "
            f"IMM={imm_chk['ok']}/20 (abstain={imm_chk['abstain']}/20) train_wall={t_stats['wall_s']}s rkl={t_stats['rust_kl_last']} keys={int(cand_keys.shape[0])}",
            flush=True,
        )
        if admitted:
            accum_keys = cand_keys
            accum_taus = cand_taus
            anchor_sd = {k: v.detach().cpu().clone() for k, v in ctrl.adapters.state_dict().items()}
            fisher_prev = f_new
            brick = cand_brick
            admitted_cycles.append(cyc)
        else:
            cand_brick.disable()
            ctrl.adapters.load_state_dict({k: v.to(device) for k, v in prev_sd.items()})
            if brick is not None:
                brick.enable()
        cycle_logs.append({
            "cycle": cyc,
            "discovered": len(discovered),
            "aug_variants": aug_count,
            "gv_before": gv_before,
            "gv_after": gv_after,
            "prior_gv_before": prior_gv_before,
            "prior_gv_after": prior_gv_after,
            "admitted": admitted,
            "train_stats": t_stats,
        })
        empty_device_cache(device)

    assert brick is not None, "No cycle admitted!"

    # 6. Final evaluation + lifecycle proofs (Dormant, Negative Memory, True Cold NVMe Swap!)
    fin_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "fin_t", brick_or_router=brick, batch_size=args.batch_size)
    fin_comp = eval_tasks_batched(model, tok, device, bm["comp_2bug"], tmpdir, "fin_c", brick_or_router=brick, batch_size=args.batch_size)
    fin_ood  = eval_tasks_batched(model, tok, device, bm["ood_untrained"], tmpdir, "fin_o", brick_or_router=brick, batch_size=args.batch_size)
    fin_imm  = eval_qa_set(model, tok, device, IMMORTAL_QA, brick_or_router=brick)
    fin_off  = eval_qa_set(model, tok, device, OFFTOPIC_QA, brick_or_router=brick)

    fin_own = sum(fin_test["mask"][i] for i in own_idx)
    fin_oth = sum(fin_test["mask"][i] for i in other_idx)

    # Save portable `.kfbrick` v3
    brick_path = Path(args.out_brick)
    brick_sha = save_scaled_kfbrick(
        brick_path,
        brick,
        cycle_num=max(args.cycles),
        abstain_w=args.abstain_w,
        extra_meta={"cycles": args.cycles, "host_tag": host_tag, "seed": args.seed},
    )

    # Dormant check (sign=0.0)
    brick.set_sign(0.0)
    dorm_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "dorm_t", brick_or_router=brick, batch_size=args.batch_size)
    dorm_exact = dorm_test["pass_ids"] == gen0_test["pass_ids"]

    # Negative Memory check (sign=-1.0)
    brick.set_sign(-1.0)
    neg_test = eval_tasks_batched(model, tok, device, bm["all_test"], tmpdir, "neg_t", brick_or_router=brick, batch_size=args.batch_size)
    neg_own = sum(neg_test["mask"][i] for i in own_idx)
    brick.set_sign(1.0)

    # True Cold NVMe swap check (prefill logits across 16 prompts before & after posix_fadvise eviction)
    probe_prompts = [build_task_prompt(tok, t["buggy_src"], t["rustc_err"]) for t in bm["all_test"][:16]]
    pre_logits = []
    with torch.no_grad():
        for p in probe_prompts:
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            pre_logits.append(model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu())
    brick.disable()
    evicted = evict_page_cache(brick_path)
    brick2, sha2, swap_ms, _ = load_scaled_kfbrick(brick_path, model, expected_sha256=brick_sha)
    brick2.enable()
    max_diff = 0.0
    with torch.no_grad():
        for p, ref_l in zip(probe_prompts, pre_logits):
            ids = tok(p, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            cur_l = model(input_ids=ids, use_cache=False).logits[0, -1, :].float().cpu()
            d = float((cur_l - ref_l).abs().max().item())
            if d > max_diff:
                max_diff = d
    brick2.disable()

    mc_all = mcnemar_exact(gen0_test["mask"], fin_test["mask"])
    mc_own = mcnemar_exact([gen0_test["mask"][i] for i in own_idx], [fin_test["mask"][i] for i in own_idx])
    mc_comp = mcnemar_exact(gen0_comp["mask"], fin_comp["mask"])

    wall_s = round(time.perf_counter() - t_start, 1)
    result = {
        "experiment": "RSI_v19_scaled_worker",
        "brick_name": args.brick_name,
        "model_id": args.model_id,
        "host_tag": host_tag,
        "device": str(device),
        "cycles": args.cycles,
        "router_layer": router_layer,
        "start_layer": start_layer,
        "lora_params": ctrl.num_params(),
        "brick_path": str(brick_path),
        "brick_sha256": brick_sha,
        "brick_size_kb": round(brick_path.stat().st_size / 1024.0, 1),
        "wall_s": wall_s,
        "sandbox_v2_exploits_15_16_blocked": True,
        "gen0": {
            "test_40": gen0_test["ok"],
            "own_ok": gen0_own,
            "own_total": len(own_idx),
            "other_ok": gen0_oth,
            "other_total": len(other_idx),
            "comp_16": gen0_comp["ok"],
            "ood_6": gen0_ood["ok"],
            "imm_20": gen0_imm["ok"],
            "off_10": gen0_off["ok"],
            "test_mask": gen0_test["mask"],
            "comp_mask": gen0_comp["mask"],
            "test_pass_ids": gen0_test["pass_ids"],
        },
        "final": {
            "test_40": fin_test["ok"],
            "own_ok": fin_own,
            "own_total": len(own_idx),
            "other_ok": fin_oth,
            "other_total": len(other_idx),
            "comp_16": fin_comp["ok"],
            "ood_6": fin_ood["ok"],
            "imm_20": fin_imm["ok"],
            "imm_abstain": fin_imm["abstain"],
            "off_10": fin_off["ok"],
            "off_abstain": fin_off["abstain"],
            "test_mask": fin_test["mask"],
            "comp_mask": fin_comp["mask"],
            "test_pass_ids": fin_test["pass_ids"],
            "comp_pass_ids": fin_comp["pass_ids"],
            "passing_solutions_test": fin_test["passing_solutions"],
            "passing_solutions_comp": fin_comp["passing_solutions"],
        },
        "stats": {
            "mcnemar_test_40": mc_all,
            "mcnemar_own": mc_own,
            "mcnemar_comp_16": mc_comp,
        },
        "lifecycle": {
            "dormant_exact_gen0": dorm_exact,
            "negative_memory_test_40": neg_test["ok"],
            "negative_memory_own": neg_own,
            "cold_nvme_page_cache_evicted": evicted,
            "cold_nvme_swap_ms": swap_ms,
            "cold_nvme_sha_match": sha2 == brick_sha,
            "cold_nvme_max_abs_logit_diff_16": max_diff,
        },
        "cycle_logs": cycle_logs,
    }
    Path(args.out_json).write_text(json.dumps(result, indent=2))
    print(
        f"\n=== DONE [{args.brick_name} | {host_tag}] ({wall_s}s) ===\n"
        f"  TEST40: {gen0_test['ok']} -> {fin_test['ok']}/40 (OWN: {gen0_own}->{fin_own}/{len(own_idx)}, OTHER: {gen0_oth}->{fin_oth}/{len(other_idx)}) p={mc_all['p_two']:.6g}\n"
        f"  COMP16: {gen0_comp['ok']} -> {fin_comp['ok']}/16 (p={mc_comp['p_two']:.6g}) | OOD6: {gen0_ood['ok']}->{fin_ood['ok']}/6\n"
        f"  IMM={fin_imm['ok']}/20 (abstain={fin_imm['abstain']}/20) | OFF={fin_off['ok']}/10 (abstain={fin_off['abstain']}/10)\n"
        f"  LIFECYCLE: dormant_exact={dorm_exact} | neg_mem_own={neg_own}/{len(own_idx)} | cold_nvme(evicted={evicted})={swap_ms}ms diff={max_diff}\n"
        f"  Saved brick -> {brick_path} ({result['brick_size_kb']} KB, sha={brick_sha[:16]}...)\n"
        f"  Saved JSON  -> {args.out_json}",
        flush=True,
    )


if __name__ == "__main__":
    main()
