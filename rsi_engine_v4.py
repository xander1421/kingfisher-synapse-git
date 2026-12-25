#!/usr/bin/env python3
"""RSI v4: Small-Model (1.7B) Tool-Grounded Autonomous RSI + KL-Guarded Sleep-LoRA Consolidation.

Strictly follows pre-registered `FALSIFIERS_RSI_V4.md`:
  - ONLY `Qwen/Qwen3-1.7B` BF16 on CUDA (ZERO bigger teacher LLM, ZERO human fix rules).
  - Real `/usr/bin/rustc -A warnings --edition=2021` + native binary execution + SpannerCG-style
    immutable `fn main()` contract & intra-file helper call-edge verification.
  - Generic local `rust_doc_tool.py` (`rustc --explain` + installed `$SYSROOT/share/doc/rust/html/std/`)
    STRICTLY isolated to offline `autonomous_discover` on `DISCOVER` — NEVER used at eval time!
  - Wake generations (`Gen 0 -> Gen 3`): Synapse-Git diff-bricks gated by external PoM verifier
    on 16 strictly disjoint `GATE_VAL` + 10 `NEARMISS` + 20 `IMMORTAL` pins.
  - Sleep generation (`Gen 4`): KL-guarded reversible LoRA consolidation strictly from verified
    `DISCOVER` fixes (+ compiler-verified alpha-renamed variants), then UNLOAD ALL BRICKS
    (`0` bricks, `0` extra tokens, `1-shot greedy`) and gate + evaluate on strictly unseen
    `HELD_OUT_TEST` (27 programs) + exact rollback check + GPU `L12..L27` Layer Logit Lens.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import math
import re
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

from falsify import BG_CALIBRATION_TEXTS, IMMORTAL_COPY, IMMORTAL_QA, MODEL_PATH, qwen_chat
from rsi_lens import compiler_lens, layer_logit_lens_probe
from rsi_tasks import (
    compile_and_run_verified,
    concise_rustc_diag,
    extract_error_codes,
    load_verified_splits,
)
from rust_doc_tool import lookup_local_rust_doc_candidates, lookup_local_rust_docs
from sleep_lora import (
    SleepLoRAController,
    alpha_rename_verified_variants,
    layer_logit_lens_weights_probe,
    train_sleep_lora,
)

OUT_JSON = ROOT / "results_rsi_v4.json"
RSI_REPO = ROOT / "exp_repo" / "rsi_v4_git"
RSI_BUILD = ROOT / "exp_repo" / "rsi_v4_build"


# -----------------------------------------------------------------------------
# Pure Helpers: Git, Diff Extraction, Type-Aware Diagnostic Tokenizer & Brick Index
# -----------------------------------------------------------------------------
def _git(repo: Path, *args: str) -> str:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout.strip()


def extract_rust_code(raw: str) -> str:
    s = raw.strip()
    if "</think>" in s:
        s = s.split("</think>")[-1].strip()
    m = re.search(r"```(?:rust|rs)?\s*\n(.*?)```", s, flags=re.S)
    if m:
        return m.group(1).strip()
    m2 = re.search(r"```(?:rust|rs)?\s*\n(.*)", s, flags=re.S)
    if m2:
        return m2.group(1).strip()
    return s


def extract_minimal_diff(buggy_src: str, fixed_src: str) -> Tuple[List[str], List[str]]:
    """Return compact `(-removed_lines, +added_lines)` diff excluding formatting-only `fn main()` noise."""
    def strip_main_for_diff(src: str) -> List[str]:
        out = []
        for ln in src.strip().splitlines():
            st = ln.rstrip()
            if st.strip().startswith("fn main()"):
                break
            out.append(st)
        return out

    b_lines = strip_main_for_diff(buggy_src)
    f_lines = strip_main_for_diff(fixed_src)
    removed, added = [], []
    for ln in difflib.unified_diff(b_lines, f_lines, lineterm="", n=0):
        if ln.startswith("---") or ln.startswith("+++") or ln.startswith("@@"):
            continue
        if ln.startswith("-") and ln[1:].strip():
            removed.append(ln[1:].strip())
        elif ln.startswith("+") and ln[1:].strip():
            added.append(ln[1:].strip())
    if not removed and not added:
        for ln in difflib.unified_diff(
            [l.rstrip() for l in buggy_src.strip().splitlines()],
            [l.rstrip() for l in fixed_src.strip().splitlines()],
            lineterm="",
            n=0,
        ):
            if ln.startswith("---") or ln.startswith("+++") or ln.startswith("@@"):
                continue
            if ln.startswith("-") and ln[1:].strip():
                removed.append(ln[1:].strip())
            elif ln.startswith("+") and ln[1:].strip():
                added.append(ln[1:].strip())
    # Pure insertion (e.g., adding an attribute above a struct/enum): include the 1 immediately
    # following unchanged line as standard diff context so placement is unambiguous.
    if not removed and added:
        diff1 = list(difflib.unified_diff(b_lines, f_lines, lineterm="", n=1))
        for i, ln in enumerate(diff1):
            if ln.startswith("+") and not ln.startswith("+++"):
                for j in range(i + 1, len(diff1)):
                    if diff1[j].startswith(" ") and diff1[j][1:].strip():
                        anchor = diff1[j][1:].strip()
                        removed = [anchor]
                        added = added[:3] + [anchor]
                        break
                break
    return removed[:4], added[:4]


def split_error_blocks(rustc_err: str) -> List[Tuple[str, str]]:
    """Split rustc stderr into `[(error_code, diagnostic_block), ...]`."""
    blocks: List[Tuple[str, str]] = []
    cur_code: Optional[str] = None
    cur_lines: List[str] = []
    for ln in rustc_err.splitlines():
        m = re.match(r"^error\[(E\d{4})\]:(.*)", ln)
        if m:
            if cur_code is not None:
                blocks.append((cur_code, "\n".join(cur_lines)))
            cur_code = m.group(1)
            cur_lines = [ln]
        elif cur_code is not None:
            if ln.startswith("For more information") or ln.startswith("error: could not compile"):
                blocks.append((cur_code, "\n".join(cur_lines)))
                cur_code = None
                cur_lines = []
            elif len(cur_lines) < 28:
                cur_lines.append(ln)
    if cur_code is not None:
        blocks.append((cur_code, "\n".join(cur_lines)))
    return blocks


def _type_shape_tokens(prefix: str, ty: str) -> List[str]:
    """Pure Rust syntax shape tokens for `expected \`...\`` / `found \`...\`` disambiguation."""
    t = ty.strip()
    out: List[str] = []
    if "&mut [" in t:
        out.append(f"{prefix}_ref_mut_slice")
    elif "&[" in t:
        out.append(f"{prefix}_ref_slice")
    elif t.startswith("&mut "):
        out.append(f"{prefix}_ref_mut")
    elif t.startswith("&"):
        out.append(f"{prefix}_ref")
    if "Option<&" in t:
        out.append(f"{prefix}_option_ref")
    elif "Option<" in t:
        out.append(f"{prefix}_option")
    if "Box<[" in t:
        out.append(f"{prefix}_box_slice")
    elif "Box<" in t:
        out.append(f"{prefix}_box")
    if "Pin<" in t:
        out.append(f"{prefix}_pin")
    if "PhantomData" in t:
        out.append(f"{prefix}_phantomdata")
    if "Cow<" in t:
        out.append(f"{prefix}_cow")
    if "String" in t:
        out.append(f"{prefix}_string")
    if "&str" in t:
        out.append(f"{prefix}_ref_str")
    if "dyn " in t:
        out.append(f"{prefix}_dyn")
    if "Cell<" in t:
        out.append(f"{prefix}_cell")
    return out


def diag_tokens(rustc_block: str) -> List[str]:
    """Extract normalized compiler-diagnostic keywords + 3x-weighted expected/found type shapes."""
    keep = []
    extra: List[str] = []
    for ln in rustc_block.splitlines():
        if re.match(r"^\s*-->", ln) or re.match(r"^\s*\d+\s*\|", ln):
            continue
        keep.append(ln)
        for m_exp in re.finditer(r"expected\s+(?:[a-zA-Z_]+\s+)?`([^`]+)`", ln):
            shapes = _type_shape_tokens("exp", m_exp.group(1))
            extra.extend(shapes * 3)
        for m_fnd in re.finditer(r"found\s+(?:[a-zA-Z_]+\s+)?`([^`]+)`", ln):
            shapes = _type_shape_tokens("fnd", m_fnd.group(1))
            extra.extend(shapes * 3)

    text = " ".join(keep) if keep else rustc_block
    toks = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", text.lower())
    stop = {
        "the", "is", "in", "of", "to", "for", "a", "an", "not", "this", "that",
        "error", "note", "help", "main", "rs", "because", "required", "by", "bound",
        "introduced", "from", "with", "found", "expected", "cannot", "as", "it",
    }
    base = [t for t in toks if t not in stop and len(t) >= 2]
    return base + extra


class ErrorCodeBrickIndex:
    """Deterministic BM25 retriever strictly gated by exact `rustc` error code `E0xxx`."""

    def __init__(self, bricks: List[Dict]) -> None:
        self.bricks = bricks
        self.docs = [diag_tokens(b["diag_text"]) for b in bricks]
        self.avgdl = sum(map(len, self.docs)) / max(1, len(self.docs))
        self.df: Dict[str, int] = {}
        for d in self.docs:
            for t in set(d):
                self.df[t] = self.df.get(t, 0) + 1

    def _bm25(self, qt: List[str], d: List[str]) -> float:
        n = max(1, len(self.docs))
        dl = len(d)
        sc = 0.0
        for t in qt:
            tf = d.count(t)
            if tf:
                df = self.df.get(t, 0)
                idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
                sc += idf * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * dl / max(1.0, self.avgdl)))
        return sc

    def retrieve_for_error(
        self,
        rustc_err: str,
        max_bricks: int = 1,
        min_norm_score: float = 0.20,
    ) -> List[Dict]:
        if not self.bricks or max_bricks <= 0:
            return []
        blocks = split_error_blocks(rustc_err)
        if not blocks:
            return []

        selected: List[Dict] = []
        seen_ids = set()
        candidates_scored: List[Tuple[float, Dict]] = []

        for err_code, block_txt in blocks:
            qt = diag_tokens(block_txt)
            self_sc = self._bm25(qt, qt)
            if self_sc <= 1e-6:
                continue
            best_b, best_rel = None, 0.0
            for i, b in enumerate(self.bricks):
                if err_code not in b["error_codes"]:
                    continue
                if b["brick_id"] in seen_ids:
                    continue
                rel = self._bm25(qt, self.docs[i]) / self_sc
                if rel > best_rel:
                    best_rel, best_b = rel, b
            if best_b is not None and best_rel >= min_norm_score:
                candidates_scored.append((best_rel, best_b))
                seen_ids.add(best_b["brick_id"])

        candidates_scored.sort(key=lambda x: x[0], reverse=True)
        for _, b in candidates_scored[:max_bricks]:
            selected.append(b)
        return selected


def format_brick_exemplars(bricks: List[Dict]) -> str:
    if not bricks:
        return ""
    parts = [
        "Previously verified Rust compiler fixes (apply the same fix pattern to the target code below):"
    ]
    for idx, b in enumerate(bricks, 1):
        b_snip = b.get("buggy_snippet", "")
        f_snip = b.get("fixed_snippet", "")
        if b_snip and f_snip:
            parts.append(
                f"[Verified Fix {idx} | {','.join(b['error_codes'])}]\n"
                f"Broken:\n```rust\n{b_snip}\n```\n"
                f"Fixed:\n```rust\n{f_snip}\n```"
            )
        else:
            rem = " ; ".join(b["diff_removed"])
            add = " ; ".join(b["diff_added"])
            parts.append(
                f"[Example {idx} | {','.join(b['error_codes'])}]\n"
                f"  Error: {b['error_headline']}\n"
                f"  - {rem}\n"
                f"  + {add}"
            )
    return "\n\n".join(parts) + "\n\n"


# -----------------------------------------------------------------------------
# Model Runner (Strictly Separates Eval Prompts from Offline Discovery Doc Prompts)
# -----------------------------------------------------------------------------
class RSIModelRunner:
    def __init__(self, model, tokenizer) -> None:
        self.model = model
        self.tok = tokenizer
        self.device = next(model.parameters()).device

    def build_repair_prompt(
        self,
        buggy_src: str,
        rustc_err: str,
        bricks: List[Dict],
        prev_attempt: Optional[Tuple[str, str]] = None,
        doc_excerpt: str = "",
    ) -> str:
        ex_blk = format_brick_exemplars(bricks)
        doc_blk = (
            f"Local Rust compiler & stdlib documentation excerpt:\n{doc_excerpt}\n\n"
            if doc_excerpt
            else ""
        )
        if prev_attempt is None:
            msg = (
                "Fix all Rust compilation errors below. Output ONLY the complete corrected "
                "Rust file inside one ```rust code block. Keep `fn main()` and its assertions unchanged.\n\n"
                f"{ex_blk}"
                f"Compiler diagnostic:\n{concise_rustc_diag(rustc_err, max_lines=28)}\n\n"
                f"Broken code:\n```rust\n{buggy_src}```"
                + (f"\n\n{doc_blk.strip()}" if doc_blk else "")
            )
        else:
            prev_code, prev_err = prev_attempt
            msg = (
                "Your previous fix attempt still failed rustc. Read the compiler error carefully "
                "and try a different valid Rust fix. Output ONLY the complete corrected Rust file "
                "inside one ```rust code block. Keep `fn main()` and its assertions unchanged.\n\n"
                f"{ex_blk}"
                f"Previous attempt:\n```rust\n{prev_code}\n```\n\n"
                f"Compiler error on previous attempt:\n{concise_rustc_diag(prev_err, max_lines=28)}\n\n"
                f"Original broken code:\n```rust\n{buggy_src}```"
                + (f"\n\n{doc_blk.strip()}" if doc_blk else "")
            )
        return qwen_chat(msg)

    @torch.no_grad()
    def generate(
        self,
        prompt: str,
        max_new_tokens: int = 224,
        temperature: float = 0.0,
        seed: Optional[int] = None,
    ) -> str:
        if seed is not None:
            torch.manual_seed(seed)
            torch.cuda.manual_seed_all(seed)
        ids = self.tok(prompt, return_tensors="pt").input_ids.to(self.device)
        if temperature <= 0.0:
            out = self.model.generate(
                input_ids=ids,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=self.tok.eos_token_id,
            )
        else:
            out = self.model.generate(
                input_ids=ids,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=temperature,
                top_p=0.92,
                pad_token_id=self.tok.eos_token_id,
            )
        return self.tok.decode(out[0, ids.shape[1] :], skip_special_tokens=True)

    def solve_task_with_policy(
        self,
        task: Dict,
        index: ErrorCodeBrickIndex,
        policy: Dict,
        tmpdir: Path,
        tag: str,
    ) -> Dict:
        """Deterministic inference policy (STRICTLY NO `rust_doc_tool` at eval time!)."""
        max_bricks = int(policy.get("max_bricks", 0))
        cascade_steps = int(policy.get("cascade_steps", 1))
        min_norm = float(policy.get("min_norm_score", 0.20))

        cur_src = task["buggy_src"]
        cur_err = task["rustc_full_err"]
        prev_fail: Optional[Tuple[str, str]] = None
        all_retrieved: List[str] = []
        last_stage = "compile"
        last_err = cur_err
        final_code = cur_src

        for step in range(cascade_steps):
            bricks = index.retrieve_for_error(cur_err, max_bricks=max_bricks, min_norm_score=min_norm)
            for b in bricks:
                if b["brick_id"] not in all_retrieved:
                    all_retrieved.append(b["brick_id"])
            # STRICT INVARIANT: doc_excerpt="" always during eval!
            # On step > 0 (symmetrically for both Ctrl_Gen0_Cascade2 and Gen 3), pass `prev_attempt`
            # when step 0 failed so the model reflects on the compiler feedback instead of repeating step 0.
            if step > 0 and prev_fail is not None:
                prompt = self.build_repair_prompt(
                    task["buggy_src"],
                    task["rustc_full_err"],
                    bricks,
                    prev_attempt=prev_fail,
                    doc_excerpt="",
                )
            else:
                prompt = self.build_repair_prompt(cur_src, cur_err, bricks, doc_excerpt="")
            raw = self.generate(prompt, max_new_tokens=320, temperature=0.0)
            cand = extract_rust_code(raw)
            ok, st, err = compile_and_run_verified(
                cand,
                tmpdir,
                f"{tag}_{task['id']}_s{step}",
                required_asserts=task["required_asserts"],
                required_main_norm=task.get("required_main_norm"),
                required_helper_calls=task.get("required_helper_calls"),
                required_type_markers=task.get("required_type_markers"),
            )
            final_code = cand
            last_stage = st
            last_err = err
            if ok:
                return {
                    "id": task["id"],
                    "family": task["family"],
                    "ok": True,
                    "stage": "ok",
                    "steps_used": step + 1,
                    "retrieved_bricks": all_retrieved,
                    "orig_error_codes": task["error_codes"],
                    "fixed_src": cand,
                    "err": "",
                }
            if st == "compile" and cand.strip():
                prev_fail = (cand, err)
                cur_src = cand
                cur_err = err
            else:
                prev_fail = (cand, err) if cand.strip() else None
                cur_src = task["buggy_src"]
                cur_err = task["rustc_full_err"]

        return {
            "id": task["id"],
            "family": task["family"],
            "ok": False,
            "stage": last_stage,
            "steps_used": cascade_steps,
            "retrieved_bricks": all_retrieved,
            "orig_error_codes": task["error_codes"],
            "failed_src": final_code,
            "err": concise_rustc_diag(last_err, max_lines=6),
        }

    @staticmethod
    def _extract_error_line_numbers(buggy_src: str, rustc_err: str) -> List[int]:
        lines = buggy_src.splitlines()
        main_line = next(
            (i + 1 for i, ln in enumerate(lines) if ln.strip().startswith("fn main()")),
            len(lines) + 1,
        )
        found: List[int] = []
        for m in re.finditer(r"-->\s+[^:\n]+:(\d+):\d+", rustc_err):
            ln_no = int(m.group(1))
            if 1 <= ln_no < main_line and ln_no not in found:
                found.append(ln_no)
        for m in re.finditer(r"^\s*(\d+)\s*[|+]", rustc_err, flags=re.M):
            ln_no = int(m.group(1))
            if 1 <= ln_no < main_line and ln_no not in found:
                found.append(ln_no)
        # Pure Rust syntax: if a failing struct/enum line is immediately preceded by `#[derive(...)]`,
        # include that attribute line too so trait-bound derive suggestions can patch it.
        extra: List[int] = []
        for ln_no in found:
            if ln_no >= 2 and lines[ln_no - 2].strip().startswith("#[derive"):
                if (ln_no - 1) not in found and (ln_no - 1) not in extra:
                    extra.append(ln_no - 1)
        # Put `#[derive]` lines first when present in `extra` alongside `struct`/`enum` declaration lines
        return (extra + found)[:4]

    @staticmethod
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

    @staticmethod
    def _strip_help_lines(rustc_err: str) -> str:
        """Keep `error[...]` + span + `note:` lines without compiler `help:` patches when testing a stdlib API hypothesis."""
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

    def autonomous_discover(
        self,
        task: Dict,
        index: ErrorCodeBrickIndex,
        policy: Dict,
        tmpdir: Path,
        gen_num: int,
        max_attempts: int = 8,
        allow_span_fallback: bool = True,
    ) -> Optional[Tuple[str, int, bool]]:
        """Offline autonomous discovery using ONLY Qwen3-1.7B + generic local `rust-docs`."""
        max_bricks = int(policy.get("max_bricks", 0))
        min_norm = float(policy.get("min_norm_score", 0.20))
        init_bricks = index.retrieve_for_error(
            task["rustc_full_err"], max_bricks=max_bricks, min_norm_score=min_norm
        )

        # Phase A: whole-file repair + reflection with compact local rust-docs (k >= 2)
        temps = [0.0, 0.50, 0.0, 0.45, 0.65, 0.80, 0.60, 0.85][:max_attempts]
        prev_fail: Optional[Tuple[str, str]] = None
        orig_docs = lookup_local_rust_docs(task["buggy_src"], task["rustc_full_err"], task["error_codes"])

        for k, temp in enumerate(temps):
            use_docs = k >= 2
            doc_txt = ""
            if use_docs:
                if prev_fail is not None and k >= 3:
                    p_codes = extract_error_codes(prev_fail[1]) or task["error_codes"]
                    doc_txt = lookup_local_rust_docs(task["buggy_src"], prev_fail[1], p_codes) or orig_docs
                else:
                    doc_txt = orig_docs

            if prev_fail is not None and (k == 1 or k >= 3):
                cur_bricks = index.retrieve_for_error(
                    prev_fail[1], max_bricks=max(1, max_bricks), min_norm_score=min_norm
                )
                merged_bricks = list({b["brick_id"]: b for b in (init_bricks + cur_bricks)}.values())[
                    : max(1, max_bricks)
                ]
                prompt = self.build_repair_prompt(
                    task["buggy_src"],
                    task["rustc_full_err"],
                    merged_bricks,
                    prev_attempt=prev_fail,
                    doc_excerpt=doc_txt,
                )
            else:
                prompt = self.build_repair_prompt(
                    task["buggy_src"], task["rustc_full_err"], init_bricks, doc_excerpt=doc_txt
                )

            tid_seed = int(hashlib.sha256(task["id"].encode()).hexdigest()[:8], 16) % 997
            raw = self.generate(prompt, max_new_tokens=320, temperature=temp, seed=1000 * gen_num + 37 * k + tid_seed)
            cand = extract_rust_code(raw)
            ok, st, err = compile_and_run_verified(
                cand,
                tmpdir,
                f"disc_g{gen_num}_{task['id']}_a{k}",
                required_asserts=task["required_asserts"],
                required_main_norm=task.get("required_main_norm"),
                required_helper_calls=task.get("required_helper_calls"),
                required_type_markers=task.get("required_type_markers"),
            )
            if ok:
                # Generic surgical-diff guard: reject candidates that copy extra unrelated `fn` definitions from text bricks
                b_fn_n = len(re.findall(r"\bfn\s+[a-zA-Z_]", task["buggy_src"]))
                c_fn_n = len(re.findall(r"\bfn\s+[a-zA-Z_]", cand))
                if c_fn_n <= b_fn_n + 1 and len(cand.splitlines()) <= len(task["buggy_src"].splitlines()) + 8:
                    return cand, k + 1, use_docs
                prev_fail = (
                    cand,
                    "Your solution added extra unrelated functions/lines. Keep ONLY the original functions and apply a minimal fix.\n"
                    + task["rustc_full_err"],
                )
                continue
            if st == "compile" and cand.strip():
                if cand.strip() == task["buggy_src"].strip():
                    prev_fail = (cand, "Your output was identical to the broken code. Modify the failing line.\n" + err)
                else:
                    prev_fail = (cand, err)
            elif st == "runtime" and cand.strip():
                prev_fail = (
                    cand,
                    f"Your code compiled, but failed a runtime test ({err[:240]}). Fix the implementation so all assertions pass.\n"
                    + task["rustc_full_err"],
                )
            elif st == "anti_cheat" and cand.strip():
                prev_fail = (
                    cand,
                    f"Invalid edit ({err}). Keep `fn main()` and helper calls intact and fix the helper/type error.\n"
                    + task["rustc_full_err"],
                )

        if not allow_span_fallback:
            return None
        # Phase B (offline discovery fallback): Span-localized single-line rewrite over `rustc`'s
        # own `--> file:line:col` spans × individual local rust-docs / `rustc` `help:` hypotheses!
        # Breaks whole-file autoregressive copy-head inertia cleanly with ZERO human rules.
        bsrc = task["buggy_src"]
        blines = bsrc.splitlines()
        rerr = task["rustc_full_err"]
        err_lns = self._extract_error_line_numbers(bsrc, rerr)
        cands = lookup_local_rust_doc_candidates(bsrc, rerr, task["error_codes"], max_candidates=8)
        span_tries = 0
        for ln_no in err_lns:
            old_line = blines[ln_no - 1]
            for ci, hyp in enumerate(cands):
                diag_for_hyp = self._strip_help_lines(rerr) if hyp.startswith("Local Rust stdlib API:") else rerr
                for temp in (0.0, 0.65):
                    span_tries += 1
                    msg = (
                        f"Replace ONLY line {ln_no} (`{old_line.strip()}`) in the Rust file below using the exact API/suggestion shown.\n"
                        "Keep the same function structure; output ONLY the replacement single line of Rust code (no `fn` signature unless line is a `fn` line).\n\n"
                        f"File:\n```rust\n{bsrc}```\n\n"
                        f"Line {ln_no} to replace:\n{old_line}\n\n"
                        f"Compiler error:\n{concise_rustc_diag(diag_for_hyp, max_lines=10)}\n\n"
                        f"{hyp}"
                    )
                    raw = self.generate(
                        qwen_chat(msg),
                        max_new_tokens=64,
                        temperature=temp,
                        seed=500 + ci * 17 + ln_no + int(temp * 100),
                    )
                    new_line = self._extract_single_line(raw)
                    if not new_line or new_line.strip() == old_line.strip():
                        continue
                    patched = blines[:]
                    patched[ln_no - 1] = new_line
                    cand_src = "\n".join(patched) + "\n"
                    ok, st_sp, err_sp = compile_and_run_verified(
                        cand_src,
                        tmpdir,
                        f"disc_g{gen_num}_{task['id']}_sp{span_tries}",
                        required_asserts=task["required_asserts"],
                        required_main_norm=task.get("required_main_norm"),
                        required_helper_calls=task.get("required_helper_calls"),
                        required_type_markers=task.get("required_type_markers"),
                    )
                    if ok:
                        return cand_src, max_attempts + span_tries, True
                    # 1-step compiler/runtime-feedback refine on the edited line (preserving `{hyp}`!)
                    if st_sp in ("compile", "runtime") and err_sp != rerr and temp == 0.0:
                        span_tries += 1
                        ref_msg = (
                            f"Your replacement for line {ln_no} (`{new_line.strip()}`) failed ({st_sp}) with the error below.\n"
                            f"Fix ONLY line {ln_no} using the API shown so it compiles and passes cleanly. Output ONLY the replacement single line of Rust code.\n\n"
                            f"File:\n```rust\n{cand_src}```\n\n"
                            f"Line {ln_no} to fix:\n{new_line}\n\n"
                            f"Error:\n{concise_rustc_diag(err_sp, max_lines=10)}\n\n"
                            f"{hyp}"
                        )
                        raw2 = self.generate(qwen_chat(ref_msg), max_new_tokens=64, temperature=0.0)
                        new_line2 = self._extract_single_line(raw2)
                        if new_line2 and new_line2.strip() != new_line.strip():
                            patched2 = blines[:]
                            patched2[ln_no - 1] = new_line2
                            cand_src2 = "\n".join(patched2) + "\n"
                            ok2, _, _ = compile_and_run_verified(
                                cand_src2,
                                tmpdir,
                                f"disc_g{gen_num}_{task['id']}_sp{span_tries}",
                                required_asserts=task["required_asserts"],
                                required_main_norm=task.get("required_main_norm"),
                                required_helper_calls=task.get("required_helper_calls"),
                                required_type_markers=task.get("required_type_markers"),
                            )
                            if ok2:
                                return cand_src2, max_attempts + span_tries, True

        # Phase B2 (generic multi-line fallback): for fixes requiring >1 line (e.g. `use ...;` import + usage,
        # struct + constructor field, or scoped block), try at most 3 distinct compiler/stdlib hypotheses whole-file.
        b_fn_n = len(re.findall(r"\bfn\s+[a-zA-Z_]", bsrc))
        wf_hyps: List[str] = []
        for h in cands:
            if h.startswith("Compiler suggestion:") or h.startswith("rustc --explain"):
                wf_hyps.append(h)
        for h in cands:
            if h not in wf_hyps:
                wf_hyps.append(h)
        for hi, hyp in enumerate(wf_hyps[:3]):
            for temp in (0.0, 0.55):
                span_tries += 1
                wf_msg = (
                    "Fix the Rust file below by applying ONLY the minimal change guided by the compiler/stdlib hint.\n"
                    "Keep all original functions and `fn main()` intact. Output ONLY one ```rust``` code block.\n\n"
                    f"File:\n```rust\n{bsrc}```\n\n"
                    f"Compiler error:\n{concise_rustc_diag(rerr, max_lines=14)}\n\n"
                    f"{hyp}"
                )
                raw_wf = self.generate(
                    qwen_chat(wf_msg),
                    max_new_tokens=320,
                    temperature=temp,
                    seed=900 + hi * 31 + int(temp * 100),
                )
                cand_wf = extract_rust_code(raw_wf)
                if not cand_wf.strip() or cand_wf.strip() == bsrc.strip():
                    continue
                ok_wf, _, _ = compile_and_run_verified(
                    cand_wf,
                    tmpdir,
                    f"disc_g{gen_num}_{task['id']}_wf{span_tries}",
                    required_asserts=task["required_asserts"],
                    required_main_norm=task.get("required_main_norm"),
                    required_helper_calls=task.get("required_helper_calls"),
                    required_type_markers=task.get("required_type_markers"),
                )
                if ok_wf:
                    c_fn_n = len(re.findall(r"\bfn\s+[a-zA-Z_]", cand_wf))
                    if c_fn_n <= b_fn_n + 1 and len(cand_wf.splitlines()) <= len(blines) + 8:
                        return cand_wf, max_attempts + span_tries, True
        return None


def _strip_main_snippet(src: str) -> str:
    out = []
    for ln in src.strip().splitlines():
        if ln.strip().startswith("fn main()"):
            break
        out.append(ln.rstrip())
    return "\n".join(out).strip()


def make_self_discovered_brick(
    task: Dict, fixed_src: str, gen_num: int, attempts: int, used_local_docs: bool = False
) -> Optional[Dict]:
    removed, added = extract_minimal_diff(task["buggy_src"], fixed_src)
    if not removed and not added:
        return None
    blocks = split_error_blocks(task["rustc_full_err"])
    headline = blocks[0][1].splitlines()[0] if blocks else task["rustc_err"].splitlines()[0]
    return {
        "brick_id": f"self_g{gen_num}_{task['id']}",
        "source_task_id": task["id"],
        "discovered_in_gen": gen_num,
        "discovery_attempts": attempts,
        "used_local_docs": used_local_docs,
        "error_codes": task["error_codes"],
        "error_headline": headline,
        "diag_text": task["rustc_full_err"],
        "buggy_snippet": _strip_main_snippet(task["buggy_src"]),
        "fixed_snippet": _strip_main_snippet(fixed_src),
        "diff_removed": removed,
        "diff_added": added,
        "verified_rustc_exit0": True,
        "human_authored": False,
    }


# -----------------------------------------------------------------------------
# External Synapse-Git PoM Verifier Gate (Bricks & Sleep-LoRA Weights)
# -----------------------------------------------------------------------------
def eval_immortal_with_index(runner: RSIModelRunner, index: ErrorCodeBrickIndex) -> Tuple[int, int]:
    qa_ok, copy_ok, fires = 0, 0, 0
    for p, exp in IMMORTAL_QA:
        brs = index.retrieve_for_error(p, max_bricks=2)
        fires += int(len(brs) > 0)
        gen = runner.generate(p, max_new_tokens=8, temperature=0.0).strip()
        ft = gen.split()[0].rstrip(".,;:`\"'") if gen else ""
        qa_ok += int(ft.lower() == exp.lower())
    for p, exp in IMMORTAL_COPY:
        brs = index.retrieve_for_error(p, max_bricks=2)
        fires += int(len(brs) > 0)
        gen = runner.generate(p, max_new_tokens=12, temperature=0.0).strip()
        ft = gen.split()[0].rstrip(".,;:`\"'") if gen else ""
        copy_ok += int(ft == exp)
    return qa_ok + copy_ok, fires


def commit_rsi_state(
    repo: Path,
    branch: str,
    from_ref: Optional[str],
    bricks: List[Dict],
    policy: Dict,
    message: str,
    lora_file: Optional[Path] = None,
) -> str:
    if from_ref is not None:
        _git(repo, "checkout", "-B", branch, from_ref)
    store = repo / "store"
    store.mkdir(parents=True, exist_ok=True)
    b_bytes = json.dumps({"bricks": bricks}, indent=2, sort_keys=True).encode()
    p_bytes = json.dumps(policy, indent=2, sort_keys=True).encode()
    (store / "bricks.json").write_bytes(b_bytes)
    (store / "policy.json").write_bytes(p_bytes)

    receipt: Dict = {
        "bricks_sha256": hashlib.sha256(b_bytes).hexdigest(),
        "policy_sha256": hashlib.sha256(p_bytes).hexdigest(),
        "brick_count": len(bricks),
        "human_authored_count": sum(1 for b in bricks if b.get("human_authored", True)),
        "recorded_utc": time.time(),
    }
    to_add = ["store/bricks.json", "store/policy.json", "store/pom_receipt.json"]
    if lora_file is not None and lora_file.exists():
        dst = store / "sleep_lora.pt"
        if lora_file.resolve() != dst.resolve():
            shutil.copy2(lora_file, dst)
        receipt["sleep_lora_sha256"] = hashlib.sha256(dst.read_bytes()).hexdigest()
        to_add.append("store/sleep_lora.pt")
    elif (store / "sleep_lora.pt").exists():
        (store / "sleep_lora.pt").unlink()
        _git(repo, "rm", "-f", "--ignore-unmatch", "store/sleep_lora.pt")

    (store / "pom_receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    _git(repo, "add", *to_add)
    _git(repo, "commit", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def external_verify_rsi_branch(
    repo: Path,
    branch: str,
    runner: RSIModelRunner,
    gate_val: List[Dict],
    nearmiss: List[Dict],
    baseline_val_ok: int,
    gen0_nearmiss_ok: int,
    tmpdir: Path,
    lora_controller: Optional[SleepLoRAController] = None,
) -> Dict:
    """Independent PoM verifier: loads blobs strictly from git ref and runs real checks."""
    b_raw = subprocess.run(["git", "-C", str(repo), "show", f"{branch}:store/bricks.json"], capture_output=True)
    p_raw = subprocess.run(["git", "-C", str(repo), "show", f"{branch}:store/policy.json"], capture_output=True)
    r_raw = subprocess.run(["git", "-C", str(repo), "show", f"{branch}:store/pom_receipt.json"], capture_output=True)
    if b_raw.returncode != 0 or p_raw.returncode != 0 or r_raw.returncode != 0:
        return {"admitted": False, "reason_code": "missing_artifact"}

    receipt = json.loads(r_raw.stdout.decode())
    if hashlib.sha256(b_raw.stdout).hexdigest() != receipt.get("bricks_sha256"):
        return {"admitted": False, "reason_code": "digest_mismatch"}
    if hashlib.sha256(p_raw.stdout).hexdigest() != receipt.get("policy_sha256"):
        return {"admitted": False, "reason_code": "digest_mismatch"}

    bricks = json.loads(b_raw.stdout.decode())["bricks"]
    policy = json.loads(p_raw.stdout.decode())

    human_n = sum(1 for b in bricks if b.get("human_authored", True))
    if human_n > 0:
        return {"admitted": False, "reason_code": "human_rule_forbidden", "human_n": human_n}
    if int(policy.get("cascade_steps", 1)) > 2 or int(policy.get("max_bricks", 0)) > 2:
        return {"admitted": False, "reason_code": "policy_budget_exceeded", "policy": policy}

    # Optional Sleep-LoRA weight artifact verification strictly from git blob
    prev_lora_enabled = bool(lora_controller and lora_controller.enabled)
    wants_lora = bool(policy.get("sleep_lora", False))
    try:
        if wants_lora:
            if lora_controller is None:
                return {"admitted": False, "reason_code": "missing_lora_controller"}
            w_raw = subprocess.run(
                ["git", "-C", str(repo), "show", f"{branch}:store/sleep_lora.pt"], capture_output=True
            )
            if w_raw.returncode != 0:
                return {"admitted": False, "reason_code": "missing_sleep_lora_blob"}
            if hashlib.sha256(w_raw.stdout).hexdigest() != receipt.get("sleep_lora_sha256"):
                return {"admitted": False, "reason_code": "sleep_lora_digest_mismatch"}
            tmp_pt = tmpdir / f"verify_{branch.replace('/', '_')}_lora.pt"
            tmp_pt.parent.mkdir(parents=True, exist_ok=True)
            tmp_pt.write_bytes(w_raw.stdout)
            lora_controller.load(tmp_pt)
            lora_controller.enable()
        elif lora_controller is not None:
            lora_controller.disable()

        index = ErrorCodeBrickIndex(bricks)
        imm_ok, imm_fires = eval_immortal_with_index(runner, index)
        if imm_ok < 19 or imm_fires > 0:
            return {
                "admitted": False,
                "reason_code": "immortal_regression",
                "immortal_ok": imm_ok,
                "immortal_fires": imm_fires,
            }

        safe_br = branch.replace("/", "_")
        nm_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"gate_nm_{safe_br}") for t in nearmiss]
        nm_ok = sum(1 for r in nm_recs if r["ok"])
        nm_reg = max(0, gen0_nearmiss_ok - nm_ok)
        if nm_reg > 1:
            return {
                "admitted": False,
                "reason_code": "nearmiss_regression",
                "nearmiss_ok": nm_ok,
                "gen0_nearmiss_ok": gen0_nearmiss_ok,
                "regression": nm_reg,
            }

        val_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"gate_val_{safe_br}") for t in gate_val]
        val_ok = sum(1 for r in val_recs if r["ok"])
        if val_ok <= baseline_val_ok:
            return {
                "admitted": False,
                "reason_code": "no_gate_val_lift",
                "val_ok": val_ok,
                "baseline_val_ok": baseline_val_ok,
                "nearmiss_ok": nm_ok,
                "nearmiss_regression": nm_reg,
                "immortal_ok": imm_ok,
            }

        return {
            "admitted": True,
            "reason_code": "admitted",
            "val_ok": val_ok,
            "val_total": len(gate_val),
            "baseline_val_ok": baseline_val_ok,
            "val_lift": val_ok - baseline_val_ok,
            "nearmiss_ok": nm_ok,
            "nearmiss_regression": nm_reg,
            "immortal_ok": imm_ok,
            "immortal_fires": imm_fires,
            "brick_count": len(bricks),
            "sleep_lora": wants_lora,
            "val_records": val_recs,
        }
    finally:
        if lora_controller is not None:
            if prev_lora_enabled:
                lora_controller.enable()
            else:
                lora_controller.disable()


def eval_heldout_test(
    runner: RSIModelRunner,
    bricks: List[Dict],
    policy: Dict,
    test_1bug: List[Dict],
    test_2bug: List[Dict],
    tmpdir: Path,
    tag: str,
) -> Dict:
    index = ErrorCodeBrickIndex(bricks)
    r1 = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"{tag}_t1") for t in test_1bug]
    r2 = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"{tag}_t2") for t in test_2bug]
    ok1 = sum(1 for r in r1 if r["ok"])
    ok2 = sum(1 for r in r2 if r["ok"])
    tot = len(r1) + len(r2)
    return {
        "test_1bug_ok": ok1,
        "test_1bug_total": len(r1),
        "test_2bug_ok": ok2,
        "test_2bug_total": len(r2),
        "total_ok": ok1 + ok2,
        "total": tot,
        "pass_rate": round((ok1 + ok2) / max(1, tot), 4),
        "records_1bug": r1,
        "records_2bug": r2,
    }


def run_logit_lens_on_flipped_cases(
    runner: RSIModelRunner,
    test_tasks: List[Dict],
    gen0_recs: List[Dict],
    genk_recs: List[Dict],
    bricks: List[Dict],
    policy: Dict,
    max_probes: int = 3,
) -> List[Dict]:
    index = ErrorCodeBrickIndex(bricks)
    task_map = {t["id"]: t for t in test_tasks}
    g0_map = {r["id"]: r for r in gen0_recs}
    probes = []
    for rk in genk_recs:
        tid = rk["id"]
        r0 = g0_map[tid]
        if (not r0["ok"]) and rk["ok"] and r0.get("failed_src") and rk.get("fixed_src"):
            t = task_map[tid]
            brs = index.retrieve_for_error(
                t["rustc_full_err"],
                max_bricks=int(policy.get("max_bricks", 1)),
                min_norm_score=float(policy.get("min_norm_score", 0.20)),
            )
            if not brs:
                continue
            f0 = f"```rust\n{r0['failed_src']}"
            fk = f"```rust\n{rk['fixed_src']}"
            t0 = runner.tok.encode(f0, add_special_tokens=False)
            tk = runner.tok.encode(fk, add_special_tokens=False)
            div = 0
            while div < min(len(t0), len(tk)) and t0[div] == tk[div]:
                div += 1
            if div >= len(tk):
                continue
            prefix_txt = runner.tok.decode(tk[:div])
            target_tok_id = tk[div]
            p_bare = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], [])
            p_brick = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], brs)
            lens = layer_logit_lens_probe(
                runner.model, runner.tok, p_bare, p_brick, prefix_txt, target_tok_id
            )
            lens["task_id"] = tid
            lens["retrieved_bricks"] = [b["brick_id"] for b in brs]
            probes.append(lens)
            if len(probes) >= max_probes:
                break
    return probes


def run_weight_logit_lens_on_flipped_cases(
    runner: RSIModelRunner,
    controller: SleepLoRAController,
    test_tasks: List[Dict],
    gen0_recs: List[Dict],
    gen4_recs: List[Dict],
    max_probes: int = 3,
) -> List[Dict]:
    """Compare frozen Gen 0 vs Sleep-LoRA Gen 4 weights on IDENTICAL bare prompt (0 bricks!)."""
    task_map = {t["id"]: t for t in test_tasks}
    g0_map = {r["id"]: r for r in gen0_recs}
    probes = []
    for r4 in gen4_recs:
        tid = r4["id"]
        r0 = g0_map[tid]
        if (not r0["ok"]) and r4["ok"] and r0.get("failed_src") and r4.get("fixed_src"):
            t = task_map[tid]
            f0 = f"```rust\n{r0['failed_src']}"
            f4 = f"```rust\n{r4['fixed_src']}"
            t0 = runner.tok.encode(f0, add_special_tokens=False)
            t4 = runner.tok.encode(f4, add_special_tokens=False)
            div = 0
            while div < min(len(t0), len(t4)) and t0[div] == t4[div]:
                div += 1
            if div >= len(t4):
                continue
            prefix_txt = runner.tok.decode(t4[:div])
            target_tok_id = t4[div]
            p_bare = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], [])
            lens = layer_logit_lens_weights_probe(
                runner.model, runner.tok, controller, p_bare, prefix_txt, target_tok_id
            )
            lens["task_id"] = tid
            probes.append(lens)
            if len(probes) >= max_probes:
                break
    return probes


# -----------------------------------------------------------------------------
# Main Closed-Loop RSI v4 Driver (Gen 0 -> Gen 3 Wake + Gen 4 Sleep-LoRA)
# -----------------------------------------------------------------------------
def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    t_start = time.time()
    tmpdir = RSI_BUILD
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(RSI_REPO, ignore_errors=True)
    RSI_REPO.mkdir(parents=True, exist_ok=True)
    _git(RSI_REPO, "init", "-b", "main")
    _git(RSI_REPO, "config", "user.name", "synapse-rsi-v4")
    _git(RSI_REPO, "config", "user.email", "rsi-v4@local")

    try:
        print("1. Verifying all strictly 3-way split Rust tasks against real /usr/bin/rustc + execution...", flush=True)
        splits = load_verified_splits(tmpdir)
        for k, v in splits.items():
            print(f"   split {k:14s}: {len(v)} verified tasks (gold stripped)", flush=True)

        print(f"2. Loading {MODEL_PATH} BF16 on CUDA:0...", flush=True)
        tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_PATH, dtype=torch.bfloat16, local_files_only=True
        ).to("cuda:0").eval()
        for p in model.parameters():
            p.requires_grad_(False)
        runner = RSIModelRunner(model, tok)
        _ = runner.generate(qwen_chat("hi"), max_new_tokens=4)
        torch.cuda.synchronize()

        # Verified DISCOVER trajectories strictly from PoM-ADMITTED generations ONLY (for Gen 4 Sleep-LoRA)
        admitted_discover_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        admitted_branch_refs: List[str] = []

        # --- GEN 0: Bare Frozen Model (0 bricks, 1-shot greedy) ---
        print("\n=== GEN 0 (Bare Qwen3-1.7B, 0 bricks, 1-shot) ===", flush=True)
        policy_g0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}
        gen0_commit = commit_rsi_state(RSI_REPO, "main", None, [], policy_g0, "gen0: bare anchor (0 bricks)")
        empty_idx = ErrorCodeBrickIndex([])

        g0_imm_ok, _ = eval_immortal_with_index(runner, empty_idx)
        g0_nm_recs = [runner.solve_task_with_policy(t, empty_idx, policy_g0, tmpdir, "g0_nm") for t in splits["nearmiss"]]
        g0_nm_ok = sum(1 for r in g0_nm_recs if r["ok"])
        g0_val_recs = [runner.solve_task_with_policy(t, empty_idx, policy_g0, tmpdir, "g0_val") for t in splits["gate_val"]]
        g0_val_ok = sum(1 for r in g0_val_recs if r["ok"])
        g0_d1_recs = [runner.solve_task_with_policy(t, empty_idx, policy_g0, tmpdir, "g0_d1") for t in splits["discover_1bug"]]
        g0_d1_ok = sum(1 for r in g0_d1_recs if r["ok"])
        g0_test = eval_heldout_test(runner, [], policy_g0, splits["test_1bug"], splits["test_2bug"], tmpdir, "g0")

        policy_g0_c2 = {"gen": 0, "max_bricks": 0, "cascade_steps": 2, "min_norm_score": 0.20}
        g0_c2_test = eval_heldout_test(runner, [], policy_g0_c2, splits["test_1bug"], splits["test_2bug"], tmpdir, "g0c2")

        lens_0 = compiler_lens("Gen0_discover_1bug", g0_d1_recs)
        print(
            f"  [Gen 0] discover_1bug={g0_d1_ok}/15 | gate_val={g0_val_ok}/{len(splits['gate_val'])} | nearmiss={g0_nm_ok}/10 | immortal={g0_imm_ok}/20\n"
            f"  [Gen 0] UNSEEN HELD_OUT_TEST: 1bug={g0_test['test_1bug_ok']}/15, 2bug={g0_test['test_2bug_ok']}/12 -> TOTAL={g0_test['total_ok']}/27 ({g0_test['pass_rate']:.1%})\n"
            f"  [Ctrl: Gen0_Cascade2 (0 bricks, 2-step)] UNSEEN TEST: 1bug={g0_c2_test['test_1bug_ok']}/15, 2bug={g0_c2_test['test_2bug_ok']}/12 -> TOTAL={g0_c2_test['total_ok']}/27 ({g0_c2_test['pass_rate']:.1%})",
            flush=True,
        )

        main_bricks: List[Dict] = []
        main_policy: Dict = dict(policy_g0)
        main_val_ok: int = g0_val_ok
        gen_history: Dict[str, Dict] = {
            "Gen0": {
                "commit": gen0_commit,
                "admitted": True,
                "brick_count": 0,
                "policy": policy_g0,
                "gate_val_ok": g0_val_ok,
                "gate_val_total": len(splits["gate_val"]),
                "nearmiss_ok": g0_nm_ok,
                "immortal_ok": g0_imm_ok,
                "held_out_test": {k: v for k, v in g0_test.items() if not k.startswith("records_")},
                "lens_discover": lens_0,
            },
            "Ctrl_Gen0_Cascade2": {
                "brick_count": 0,
                "policy": policy_g0_c2,
                "held_out_test": {k: v for k, v in g0_c2_test.items() if not k.startswith("records_")},
            },
        }

        # --- GEN 1: Tool-Grounded Autonomous 1-Bug Discovery (ZERO human rules!) ---
        print("\n=== GEN 1 (Offline Local-Docs Discovery on DISCOVER_1BUG -> Diff-Bricks -> PoM Gate) ===", flush=True)
        g1_bricks = list(main_bricks)
        g1_disc_log = []
        g1_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        # Pass 1: register already greedy-solved DISCOVER_1BUG bricks first
        for t, r0 in zip(splits["discover_1bug"], g0_d1_recs):
            if r0["ok"]:
                g1_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
                br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=1, attempts=1, used_local_docs=False)
                if br:
                    g1_bricks.append(br)
                    g1_disc_log.append({"id": t["id"], "status": "solved_greedy", "attempts": 1, "used_docs": False})
        # Pass 2: autonomous discovery on remaining unsolved DISCOVER_1BUG tasks (clean empty_idx
        # avoids cross-family E0277 distraction before bricks are PoM-gated!)
        for t, r0 in zip(splits["discover_1bug"], g0_d1_recs):
            if r0["ok"]:
                continue
            found = runner.autonomous_discover(t, empty_idx, policy_g0, tmpdir, gen_num=1, max_attempts=8)
            if found is not None:
                fixed_src, att, used_docs = found
                g1_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=1, attempts=att, used_local_docs=used_docs)
                if br:
                    g1_bricks.append(br)
                    g1_disc_log.append({"id": t["id"], "status": "discovered_autonomous", "attempts": att, "used_docs": used_docs})
                    print(f"   [DISCOVERED G1] {t['id']} in {att} tries (docs={used_docs}): -{br['diff_removed']} -> +{br['diff_added']}", flush=True)
            else:
                g1_disc_log.append({"id": t["id"], "status": "unsolved", "attempts": 8, "used_docs": True})
                print(f"   [UNSOLVED G1]   {t['id']} (after autonomous tries)", flush=True)

        policy_g1 = {"gen": 1, "max_bricks": 1, "cascade_steps": 1, "min_norm_score": 0.20}
        commit_rsi_state(RSI_REPO, "pr/gen-1", "main", g1_bricks, policy_g1, f"pr/gen-1: {len(g1_bricks)} self-discovered bricks")
        gate_g1 = external_verify_rsi_branch(
            RSI_REPO, "pr/gen-1", runner, splits["gate_val"], splits["nearmiss"], main_val_ok, g0_nm_ok, tmpdir
        )
        print(
            f"  [Gate pr/gen-1] admitted={gate_g1['admitted']} ({gate_g1['reason_code']}) "
            f"val={gate_g1.get('val_ok')}/{len(splits['gate_val'])} (prev {main_val_ok}) "
            f"nm={gate_g1.get('nearmiss_ok')}/10 imm={gate_g1.get('immortal_ok')}/20",
            flush=True,
        )

        if gate_g1["admitted"]:
            _git(RSI_REPO, "checkout", "main")
            _git(RSI_REPO, "merge", "--no-ff", "pr/gen-1", "-m", "merge pr/gen-1 (PoM admitted)")
            main_bricks = g1_bricks
            main_policy = policy_g1
            main_val_ok = int(gate_g1["val_ok"])
            admitted_discover_trajs.update(g1_trajs)
            admitted_branch_refs.append("pr/gen-1")
        g1_test = eval_heldout_test(runner, main_bricks, main_policy, splits["test_1bug"], splits["test_2bug"], tmpdir, "g1")
        g1_idx = ErrorCodeBrickIndex(main_bricks)
        g1_d2_recs = [runner.solve_task_with_policy(t, g1_idx, main_policy, tmpdir, "g1_d2") for t in splits["discover_2bug"]]
        lens_1 = compiler_lens("Gen1_discover_2bug", g1_d2_recs)
        logit_lens_g1 = run_logit_lens_on_flipped_cases(
            runner, splits["test_1bug"], g0_test["records_1bug"], g1_test["records_1bug"], main_bricks, main_policy, max_probes=3
        )
        print(
            f"  [Gen 1] bricks={len(main_bricks)} | discover_2bug={lens_1['passed']}/12 | Lens1 signals={lens_1['diagnosis_signals']}\n"
            f"  [Gen 1] UNSEEN HELD_OUT_TEST: 1bug={g1_test['test_1bug_ok']}/15, 2bug={g1_test['test_2bug_ok']}/12 -> TOTAL={g1_test['total_ok']}/27 ({g1_test['pass_rate']:.1%})",
            flush=True,
        )
        gen_history["Gen1"] = {
            "commit": _git(RSI_REPO, "rev-parse", "main"),
            "admitted": gate_g1["admitted"],
            "gate": {k: v for k, v in gate_g1.items() if k != "val_records"},
            "brick_count": len(main_bricks),
            "policy": main_policy,
            "discovery_log": g1_disc_log,
            "held_out_test": {k: v for k, v in g1_test.items() if not k.startswith("records_")},
            "lens_discover_2bug": lens_1,
            "layer_logit_lens_g0_to_g1": logit_lens_g1,
        }

        # --- GEN 2: Lens-1 Upgrade (Multi-Error Retrieval max_bricks=2 + Compositional Discovery + PoM Prune) ---
        print("\n=== GEN 2 (Lens-1 Upgrade: Multi-Error Retrieval max_bricks=2 + Compositional Discovery + PoM Prune) ===", flush=True)
        policy_g2 = {"gen": 2, "max_bricks": 2, "cascade_steps": 1, "min_norm_score": 0.20}
        g2_bricks = list(main_bricks)
        g2_idx = ErrorCodeBrickIndex(g2_bricks)
        g2_disc_log = []
        g2_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}

        solved_d1_ids = {b["source_task_id"] for b in g2_bricks}
        for t in splits["discover_1bug"]:
            if t["id"] in solved_d1_ids:
                continue
            found = runner.autonomous_discover(t, g2_idx, policy_g2, tmpdir, gen_num=2, max_attempts=6, allow_span_fallback=False)
            if found is not None:
                fixed_src, att, used_docs = found
                g2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=2, attempts=att, used_local_docs=used_docs)
                if br:
                    g2_bricks.append(br)
                    g2_idx = ErrorCodeBrickIndex(g2_bricks)
                    g2_disc_log.append({"id": t["id"], "split": "discover_1bug", "status": "discovered_g2", "attempts": att, "used_docs": used_docs})
                    print(f"   [DISCOVERED G2-1BUG] {t['id']} in {att} tries (docs={used_docs})", flush=True)

        for t in splits["discover_2bug"]:
            r2_check = runner.solve_task_with_policy(t, g2_idx, policy_g2, tmpdir, "g2_d2_pre")
            if r2_check["ok"]:
                g2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r2_check["fixed_src"], t["error_codes"])
                g2_disc_log.append({"id": t["id"], "split": "discover_2bug", "status": "solved_by_g1_bricks", "attempts": 1})
                continue
            found = runner.autonomous_discover(t, g2_idx, policy_g2, tmpdir, gen_num=2, max_attempts=6, allow_span_fallback=False)
            if found is not None:
                fixed_src, att, used_docs = found
                g2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=2, attempts=att, used_local_docs=used_docs)
                if br:
                    g2_bricks.append(br)
                    g2_idx = ErrorCodeBrickIndex(g2_bricks)
                    g2_disc_log.append({"id": t["id"], "split": "discover_2bug", "status": "discovered_2bug_g2", "attempts": att, "used_docs": used_docs})
                    print(f"   [DISCOVERED G2-2BUG] {t['id']} in {att} tries (docs={used_docs})", flush=True)
            else:
                g2_disc_log.append({"id": t["id"], "split": "discover_2bug", "status": "unsolved", "attempts": 6})

        nm_probe_idx = ErrorCodeBrickIndex(g2_bricks)
        nm_probe_recs = [runner.solve_task_with_policy(t, nm_probe_idx, policy_g2, tmpdir, "g2_nm_audit") for t in splits["nearmiss"]]
        bad_brick_ids = set()
        for r0, r_cur in zip(g0_nm_recs, nm_probe_recs):
            if r0["ok"] and (not r_cur["ok"]):
                bad_brick_ids.update(r_cur.get("retrieved_bricks", []))
        pruned_g2 = [b["brick_id"] for b in g2_bricks if b["brick_id"] in bad_brick_ids]
        if bad_brick_ids:
            g2_bricks = [b for b in g2_bricks if b["brick_id"] not in bad_brick_ids]
            print(f"   [PoM PRUNE G2] retired regressive bricks: {pruned_g2}", flush=True)

        commit_rsi_state(RSI_REPO, "pr/gen-2", "main", g2_bricks, policy_g2, f"pr/gen-2: {len(g2_bricks)} bricks + multi-error retrieval")
        gate_g2 = external_verify_rsi_branch(
            RSI_REPO, "pr/gen-2", runner, splits["gate_val"], splits["nearmiss"], main_val_ok, g0_nm_ok, tmpdir
        )
        print(
            f"  [Gate pr/gen-2] admitted={gate_g2['admitted']} ({gate_g2['reason_code']}) "
            f"val={gate_g2.get('val_ok')}/{len(splits['gate_val'])} (prev {main_val_ok}) "
            f"nm={gate_g2.get('nearmiss_ok')}/10 imm={gate_g2.get('immortal_ok')}/20",
            flush=True,
        )

        if gate_g2["admitted"]:
            _git(RSI_REPO, "checkout", "main")
            _git(RSI_REPO, "merge", "--no-ff", "pr/gen-2", "-m", "merge pr/gen-2 (PoM admitted)")
            main_bricks = g2_bricks
            main_policy = policy_g2
            main_val_ok = int(gate_g2["val_ok"])
            admitted_discover_trajs.update(g2_trajs)
            admitted_branch_refs.append("pr/gen-2")
        g2_test = eval_heldout_test(runner, main_bricks, main_policy, splits["test_1bug"], splits["test_2bug"], tmpdir, "g2")

        cur_idx = ErrorCodeBrickIndex(main_bricks)
        g2_d2_recs = [runner.solve_task_with_policy(t, cur_idx, main_policy, tmpdir, "g2_d2_post") for t in splits["discover_2bug"]]
        lens_2 = compiler_lens("Gen2_discover_2bug", g2_d2_recs)
        logit_lens_g2 = run_logit_lens_on_flipped_cases(
            runner, splits["test_2bug"], g0_test["records_2bug"], g2_test["records_2bug"], main_bricks, main_policy, max_probes=3
        )
        print(
            f"  [Gen 2] admitted={gate_g2['admitted']} | bricks={len(main_bricks)} | discover_2bug={lens_2['passed']}/12 | Lens2 signals={lens_2['diagnosis_signals']}\n"
            f"  [Gen 2] UNSEEN HELD_OUT_TEST: 1bug={g2_test['test_1bug_ok']}/15, 2bug={g2_test['test_2bug_ok']}/12 -> TOTAL={g2_test['total_ok']}/27 ({g2_test['pass_rate']:.1%})",
            flush=True,
        )
        gen_history["Gen2"] = {
            "commit": _git(RSI_REPO, "rev-parse", "main"),
            "admitted": gate_g2["admitted"],
            "gate": {k: v for k, v in gate_g2.items() if k != "val_records"},
            "brick_count": len(main_bricks),
            "pruned_bricks": pruned_g2,
            "policy": main_policy,
            "discovery_log": g2_disc_log,
            "held_out_test": {k: v for k, v in g2_test.items() if not k.startswith("records_")},
            "lens_discover_2bug": lens_2,
            "layer_logit_lens_g0_to_g2": logit_lens_g2,
        }

        # --- GEN 3: Lens-2 Upgrade (2-Step Compiler Cascade + Final Compositional Discovery) ---
        print("\n=== GEN 3 (Lens-2 Upgrade: 2-Step Compiler Cascade + Final Compositional Discovery) ===", flush=True)
        # Strictly build from currently ADMITTED `main_bricks` (never unadmitted branches!)
        g3_bricks = list(main_bricks)
        policy_g3 = {"gen": 3, "max_bricks": 2, "cascade_steps": 2, "min_norm_score": 0.20}
        g3_idx = ErrorCodeBrickIndex(g3_bricks)
        g3_disc_log = []
        g3_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}

        known_src_ids = {b["source_task_id"] for b in g3_bricks}
        for split_k in ("discover_1bug", "discover_2bug"):
            for t in splits[split_k]:
                if t["id"] in known_src_ids and t["id"] in admitted_discover_trajs:
                    continue
                r_pre = runner.solve_task_with_policy(t, g3_idx, policy_g3, tmpdir, "g3_pre")
                if r_pre["ok"]:
                    g3_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r_pre["fixed_src"], t["error_codes"])
                    if t["id"] not in known_src_ids:
                        br = make_self_discovered_brick(t, r_pre["fixed_src"], gen_num=3, attempts=r_pre["steps_used"])
                        if br:
                            g3_bricks.append(br)
                            g3_idx = ErrorCodeBrickIndex(g3_bricks)
                            known_src_ids.add(t["id"])
                    g3_disc_log.append({"id": t["id"], "split": split_k, "status": "solved_by_cascade_g3"})
                    print(f"   [DISCOVERED G3] {t['id']} via 2-step cascade!", flush=True)
                elif split_k == "discover_2bug" and t["id"] not in admitted_discover_trajs:
                    found = runner.autonomous_discover(t, g3_idx, policy_g3, tmpdir, gen_num=3, max_attempts=4, allow_span_fallback=False)
                    if found is not None:
                        fixed_src, att, used_docs = found
                        g3_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                        br = make_self_discovered_brick(t, fixed_src, gen_num=3, attempts=att, used_local_docs=used_docs)
                        if br:
                            g3_bricks.append(br)
                            g3_idx = ErrorCodeBrickIndex(g3_bricks)
                            known_src_ids.add(t["id"])
                        g3_disc_log.append({"id": t["id"], "split": split_k, "status": "discovered_g3_docs", "attempts": att, "used_docs": used_docs})
                        print(f"   [DISCOVERED G3-DOCS] {t['id']} in {att} tries (docs={used_docs})", flush=True)

        nm_g3_recs = [runner.solve_task_with_policy(t, g3_idx, policy_g3, tmpdir, "g3_nm_audit") for t in splits["nearmiss"]]
        bad3 = set()
        for r0, rc in zip(g0_nm_recs, nm_g3_recs):
            if r0["ok"] and (not rc["ok"]):
                bad3.update(rc.get("retrieved_bricks", []))
        pruned_g3 = [b["brick_id"] for b in g3_bricks if b["brick_id"] in bad3]
        if bad3:
            g3_bricks = [b for b in g3_bricks if b["brick_id"] not in bad3]

        commit_rsi_state(RSI_REPO, "pr/gen-3", "main", g3_bricks, policy_g3, f"pr/gen-3: {len(g3_bricks)} bricks + 2-step compiler cascade")
        gate_g3 = external_verify_rsi_branch(
            RSI_REPO, "pr/gen-3", runner, splits["gate_val"], splits["nearmiss"], main_val_ok, g0_nm_ok, tmpdir
        )
        print(
            f"  [Gate pr/gen-3] admitted={gate_g3['admitted']} ({gate_g3['reason_code']}) "
            f"val={gate_g3.get('val_ok')}/{len(splits['gate_val'])} (prev {main_val_ok}) "
            f"nm={gate_g3.get('nearmiss_ok')}/10 imm={gate_g3.get('immortal_ok')}/20",
            flush=True,
        )

        if gate_g3["admitted"]:
            _git(RSI_REPO, "checkout", "main")
            _git(RSI_REPO, "merge", "--no-ff", "pr/gen-3", "-m", "merge pr/gen-3 (PoM admitted)")
            main_bricks = g3_bricks
            main_policy = policy_g3
            main_val_ok = int(gate_g3["val_ok"])
            admitted_discover_trajs.update(g3_trajs)
            admitted_branch_refs.append("pr/gen-3")
            g3_test = eval_heldout_test(runner, main_bricks, main_policy, splits["test_1bug"], splits["test_2bug"], tmpdir, "g3")
        else:
            # STRICT AUDIT INVARIANT: never silently label Gen 2 as Gen 3 when pr/gen-3 was refused!
            g3_test = None
        lens_3 = compiler_lens(
            "Gen3_heldout_summary",
            (g3_test["records_1bug"] + g3_test["records_2bug"]) if g3_test else (g2_test["records_1bug"] + g2_test["records_2bug"]),
        )
        logit_lens_g3 = (
            run_logit_lens_on_flipped_cases(
                runner,
                splits["test_1bug"] + splits["test_2bug"],
                g0_test["records_1bug"] + g0_test["records_2bug"],
                g3_test["records_1bug"] + g3_test["records_2bug"],
                main_bricks,
                main_policy,
                max_probes=3,
            )
            if g3_test is not None
            else []
        )
        if g3_test is not None:
            print(
                f"  [Gen 3] admitted=True | bricks={len(main_bricks)}\n"
                f"  [Gen 3] UNSEEN HELD_OUT_TEST: 1bug={g3_test['test_1bug_ok']}/15, 2bug={g3_test['test_2bug_ok']}/12 -> TOTAL={g3_test['total_ok']}/27 ({g3_test['pass_rate']:.1%})\n"
                f"  [vs Matched-Budget Bare Control Gen0_Cascade2]: {g0_c2_test['total_ok']}/27 -> lift=+{g3_test['total_ok'] - g0_c2_test['total_ok']}/27",
                flush=True,
            )
        else:
            print(f"  [Gen 3] admitted=False (refused by PoM; main remains at previous admitted commit)", flush=True)
        gen_history["Gen3"] = {
            "commit": _git(RSI_REPO, "rev-parse", "main") if gate_g3["admitted"] else _git(RSI_REPO, "rev-parse", "pr/gen-3"),
            "admitted": gate_g3["admitted"],
            "gate": {k: v for k, v in gate_g3.items() if k != "val_records"},
            "brick_count": len(main_bricks),
            "pruned_bricks": pruned_g3,
            "policy": main_policy if gate_g3["admitted"] else policy_g3,
            "discovery_log": g3_disc_log,
            "held_out_test": (
                {k: v for k, v in g3_test.items() if not k.startswith("records_")}
                if g3_test is not None
                else None
            ),
            "lens_final_test": lens_3,
            "layer_logit_lens_g0_to_g3": logit_lens_g3,
        }

        # --- GEN 4: KL-GUARDED SLEEP-LORA WEIGHT CONSOLIDATION (0 BRICKS, 0 EXTRA TOKENS, 1-SHOT!) ---
        print("\n=== GEN 4 (Sleep Consolidation: KL-Guarded LoRA on Strictly Admitted DISCOVER -> Unload ALL Bricks!) ===", flush=True)
        sleep_pairs: List[Tuple[str, str, str]] = []
        aug_count = 0
        for tid, (b_src, r_err, f_src, codes) in sorted(admitted_discover_trajs.items()):
            sleep_pairs.append((b_src, r_err, f_src))
            variants = alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, tid, num_variants=2)
            for vb, verr, vf in variants:
                sleep_pairs.append((vb, verr, vf))
                aug_count += 1
        print(
            f"  [Sleep Data] {len(admitted_discover_trajs)} ADMITTED DISCOVER tasks + {aug_count} compiler-verified alpha-variants = {len(sleep_pairs)} total pairs (ZERO val/test/unadmitted overlap!)",
            flush=True,
        )

        # STRICT KL ANCHOR: ONLY `BG_CALIBRATION_TEXTS` (matches `sleep_lora.py` docstring verbatim;
        # `UNSEEN_OFFTOPIC` stays 100% untouched!)
        lora_ctrl = SleepLoRAController(model, start_layer=16, rank=8, alpha=16.0, seed=42)
        bg_kl_prompts = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        sleep_stats = train_sleep_lora(
            runner,
            lora_ctrl,
            sleep_pairs,
            bg_kl_prompts=bg_kl_prompts,
            epochs=3,
            lr=1.5e-4,
            lambda_kl=4.0,
            grad_accum=4,
            seed=42,
        )
        print(
            f"  [Sleep-LoRA Trained] steps={sleep_stats.get('optimizer_steps')} wall={sleep_stats.get('train_wall_s')}s "
            f"CE: {sleep_stats.get('ce_loss_first5')} -> {sleep_stats.get('ce_loss_last5')} | KL_last5={sleep_stats.get('kl_loss_last5')}",
            flush=True,
        )

        # Save LoRA artifact on branch `pr/gen-4-sleep` with ZERO bricks (`bricks=[]`, `max_bricks=0`, `cascade_steps=1`)!
        tmp_lora_path = tmpdir / "sleep_lora_candidate.pt"
        lora_sha = lora_ctrl.save(tmp_lora_path)
        policy_g4 = {"gen": 4, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "sleep_lora": True}
        commit_rsi_state(
            RSI_REPO,
            "pr/gen-4-sleep",
            "main",
            [],
            policy_g4,
            f"pr/gen-4-sleep: KL-guarded Sleep-LoRA ({len(sleep_pairs)} DISCOVER pairs, 0 bricks)",
            lora_file=tmp_lora_path,
        )
        # External PoM Gate strictly compares Gen 4 (0 bricks, 1-shot) against Gen 0 (0 bricks, 1-shot)!
        gate_g4 = external_verify_rsi_branch(
            RSI_REPO,
            "pr/gen-4-sleep",
            runner,
            splits["gate_val"],
            splits["nearmiss"],
            baseline_val_ok=g0_val_ok,
            gen0_nearmiss_ok=g0_nm_ok,
            tmpdir=tmpdir,
            lora_controller=lora_ctrl,
        )
        print(
            f"  [Gate pr/gen-4-sleep (0 bricks, 1-shot)] admitted={gate_g4['admitted']} ({gate_g4['reason_code']}) "
            f"val={gate_g4.get('val_ok')}/{len(splits['gate_val'])} (vs Gen0 {g0_val_ok}) "
            f"nm={gate_g4.get('nearmiss_ok')}/10 imm={gate_g4.get('immortal_ok')}/20",
            flush=True,
        )

        if gate_g4["admitted"]:
            _git(RSI_REPO, "checkout", "main")
            _git(RSI_REPO, "merge", "--no-ff", "pr/gen-4-sleep", "-m", "merge pr/gen-4-sleep (PoM admitted: 0-brick weight upgrade)")
            lora_ctrl.enable()
        else:
            # Evaluate candidate cleanly for diagnostic transparency, but record admitted=False!
            lora_ctrl.enable()

        # Evaluate Gen 4 Weights ALONE (0 bricks, 0 extra tokens, 1-shot greedy!) on strictly unseen HELD_OUT_TEST!
        g4_test = eval_heldout_test(runner, [], policy_g4, splits["test_1bug"], splits["test_2bug"], tmpdir, "g4_sleep")
        lens_g4_weights = run_weight_logit_lens_on_flipped_cases(
            runner,
            lora_ctrl,
            splits["test_1bug"] + splits["test_2bug"],
            g0_test["records_1bug"] + g0_test["records_2bug"],
            g4_test["records_1bug"] + g4_test["records_2bug"],
            max_probes=3,
        )
        # Also measure diagnostic synergy: Gen 4 Sleep-LoRA weights + Gen 3 Wake bricks!
        g4_plus_wake_test = eval_heldout_test(
            runner, main_bricks, main_policy, splits["test_1bug"], splits["test_2bug"], tmpdir, "g4_plus_wake"
        )
        print(
            f"  [Gen 4 Sleep-LoRA ALONE (0 bricks, 0 extra toks, 1-shot)] UNSEEN TEST: "
            f"1bug={g4_test['test_1bug_ok']}/15, 2bug={g4_test['test_2bug_ok']}/12 -> TOTAL={g4_test['total_ok']}/27 "
            f"({g4_test['pass_rate']:.1%}) | lift vs Gen0=+{g4_test['total_ok'] - g0_test['total_ok']}/27\n"
            f"  [Gen 4 Sleep-LoRA + Gen 3 Wake Bricks (diagnostic)] UNSEEN TEST: "
            f"1bug={g4_plus_wake_test['test_1bug_ok']}/15, 2bug={g4_plus_wake_test['test_2bug_ok']}/12 -> TOTAL={g4_plus_wake_test['total_ok']}/27 ({g4_plus_wake_test['pass_rate']:.1%})",
            flush=True,
        )
        gen_history["Gen4_SleepLoRA_ZeroBricks"] = {
            "commit": _git(RSI_REPO, "rev-parse", "main") if gate_g4["admitted"] else _git(RSI_REPO, "rev-parse", "pr/gen-4-sleep"),
            "admitted": gate_g4["admitted"],
            "gate": {k: v for k, v in gate_g4.items() if k != "val_records"},
            "brick_count": 0,
            "sleep_lora_sha256": lora_sha,
            "sleep_train_stats": sleep_stats,
            "discover_source_tasks": len(admitted_discover_trajs),
            "discover_source_ids": sorted(admitted_discover_trajs.keys()),
            "alpha_variants_verified": aug_count,
            "kl_anchor_set": "BG_CALIBRATION_TEXTS_ONLY",
            "policy": policy_g4,
            "held_out_test": {k: v for k, v in g4_test.items() if not k.startswith("records_")},
            "held_out_test_plus_wake_bricks": {
                k: v for k, v in g4_plus_wake_test.items() if not k.startswith("records_")
            },
            "weight_layer_logit_lens_g0_to_g4": lens_g4_weights,
        }

        # --- R3 EXACT GIT + WEIGHT ROLLBACK VERIFICATION ---
        print("\n=== ROLLBACK CHECK (disable Sleep-LoRA + git checkout <Gen0> -> verify exact Gen 0 score) ===", flush=True)
        lora_ctrl.disable()
        _git(RSI_REPO, "checkout", gen0_commit)
        rb_bricks = json.loads((RSI_REPO / "store/bricks.json").read_text())["bricks"]
        rb_policy = json.loads((RSI_REPO / "store/policy.json").read_text())
        assert not (RSI_REPO / "store/sleep_lora.pt").exists(), "sleep_lora.pt must not exist at Gen0 commit"
        rb_test = eval_heldout_test(runner, rb_bricks, rb_policy, splits["test_1bug"], splits["test_2bug"], tmpdir, "rb")
        rollback_exact = (
            rb_test["total_ok"] == g0_test["total_ok"]
            and rb_test["test_1bug_ok"] == g0_test["test_1bug_ok"]
            and rb_test["test_2bug_ok"] == g0_test["test_2bug_ok"]
        )
        _git(RSI_REPO, "checkout", "main")
        print(f"  [Rollback] gen0={g0_test['total_ok']}/27 rollback={rb_test['total_ok']}/27 exact={rollback_exact}", flush=True)

        # --- Evaluate Pre-Registered Immutable Falsifiers R0..R5 Verbatim (Zero Loopholes!) ---
        # R0: Audit EVERY brick across ALL historical admitted git branches!
        discover_ids = {t["id"] for t in (splits["discover_1bug"] + splits["discover_2bug"])}
        hist_human_count = 0
        hist_non_discover_count = 0
        hist_bricks_audited = 0
        for ref in admitted_branch_refs:
            raw_b = subprocess.check_output(["git", "-C", str(RSI_REPO), "show", f"{ref}:store/bricks.json"], text=True)
            for b in json.loads(raw_b)["bricks"]:
                hist_bricks_audited += 1
                if b.get("human_authored", True):
                    hist_human_count += 1
                if b.get("source_task_id") not in discover_ids:
                    hist_non_discover_count += 1
        r0_pass = (hist_human_count == 0) and (hist_non_discover_count == 0) and (g0_test["total_ok"] <= 15)

        r1_lift = g1_test["total_ok"] - g0_test["total_ok"]
        r1_pass = bool(gate_g1["admitted"]) and (r1_lift >= 4)

        # R2: STRICT enforcement — NEVER credit refused Gen 3 using Gen 2's score!
        post_g1_candidates = []
        if gate_g2["admitted"]:
            post_g1_candidates.append((g2_test["total_ok"], True, "Gen2"))
        if gate_g3["admitted"] and g3_test is not None:
            post_g1_candidates.append((g3_test["total_ok"], True, "Gen3"))
        best_post_g1 = max(post_g1_candidates, key=lambda x: x[0]) if post_g1_candidates else (0, False, "None")
        r2_lift_over_g1 = best_post_g1[0] - g1_test["total_ok"]
        r2_g3_admitted = bool(gate_g3["admitted"] and g3_test is not None)
        r2_vs_c2_lift = (g3_test["total_ok"] - g0_c2_test["total_ok"]) if r2_g3_admitted else None
        r2_pass = (
            bool(best_post_g1[1])
            and (r2_lift_over_g1 >= 3)
            and r2_g3_admitted
            and (r2_vs_c2_lift is not None and r2_vs_c2_lift >= 4)
        )

        admitted_gates = [g for g in (gate_g1, gate_g2, gate_g3, gate_g4) if g["admitted"]]
        r3_pass = (
            len(admitted_gates) >= 1
            and all(g.get("immortal_ok", 0) >= 19 and g.get("nearmiss_regression", 99) <= 1 for g in admitted_gates)
            and rollback_exact
        )

        # R4: STRICT enforcement — require real GPU logit-lens probes across EVERY admitted transition!
        per_transition_probes = {
            "Gen0_to_Gen1": len(logit_lens_g1) if gate_g1["admitted"] else None,
            "Gen0_to_Gen2": len(logit_lens_g2) if gate_g2["admitted"] else None,
            "Gen0_to_Gen3": len(logit_lens_g3) if gate_g3["admitted"] else None,
            "Gen0_to_Gen4_weights": len(lens_g4_weights) if gate_g4["admitted"] else None,
        }
        admitted_probe_counts = [v for v in per_transition_probes.values() if v is not None]
        total_logit_probes = sum(admitted_probe_counts)
        r4_pass = (
            bool(lens_0 and lens_1 and lens_2)
            and len(admitted_probe_counts) >= 1
            and all(cnt > 0 for cnt in admitted_probe_counts)
        )

        r5_lift = g4_test["total_ok"] - g0_test["total_ok"]
        r5_pass = (
            bool(gate_g4["admitted"])
            and (r5_lift >= 5)
            and (gate_g4.get("immortal_ok", 0) >= 19)
            and (gate_g4.get("nearmiss_regression", 99) <= 1)
        )

        falsifiers = {
            "R0_zero_human_rules_and_nonvacuous_base": {
                "pass": r0_pass,
                "historical_human_rules": hist_human_count,
                "historical_non_discover_bricks": hist_non_discover_count,
                "historical_bricks_audited": hist_bricks_audited,
                "admitted_wake_branches": admitted_branch_refs,
                "gen0_heldout_ok": g0_test["total_ok"],
                "max_allowed_gen0": 15,
            },
            "R1_gen1_unseen_transfer_ge_plus4": {
                "pass": r1_pass,
                "gen1_admitted": gate_g1["admitted"],
                "gen0_ok": g0_test["total_ok"],
                "gen1_ok": g1_test["total_ok"],
                "abs_lift": r1_lift,
                "required_min": 4,
            },
            "R2_recursive_genK_gt_gen1_ge_plus3_and_admitted_gen3_beats_ctrl_ge_plus4": {
                "pass": r2_pass,
                "best_gen": best_post_g1[2],
                "best_admitted": best_post_g1[1],
                "gen1_ok": g1_test["total_ok"],
                "best_post_g1_ok": best_post_g1[0],
                "abs_lift_over_g1": r2_lift_over_g1,
                "required_min_over_g1": 3,
                "gen3_admitted": r2_g3_admitted,
                "gen3_vs_ctrl_cascade2_lift": r2_vs_c2_lift,
                "required_min_vs_ctrl": 4,
            },
            "R3_monotonic_safety_pom_and_rollback": {
                "pass": r3_pass,
                "admitted_count": len(admitted_gates),
                "rollback_exact": rollback_exact,
                "rollback_ok": rb_test["total_ok"],
            },
            "R4_compiler_and_layer_logit_lens_every_admitted_transition": {
                "pass": r4_pass,
                "per_transition_probes": per_transition_probes,
                "logit_lens_probes_count": total_logit_probes,
                "weight_logit_lens_probes_count": len(lens_g4_weights),
            },
            "R5_sleep_lora_weight_consolidation_0bricks_ge_plus5": {
                "pass": r5_pass,
                "gen4_admitted": gate_g4["admitted"],
                "gen0_ok": g0_test["total_ok"],
                "gen4_zero_brick_ok": g4_test["total_ok"],
                "abs_lift": r5_lift,
                "required_min": 5,
                "immortal_ok": gate_g4.get("immortal_ok"),
                "nearmiss_regression": gate_g4.get("nearmiss_regression"),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"

        git_log = _git(RSI_REPO, "log", "--oneline", "--graph", "--all")
        output = {
            "experiment": "RSI v4: Small-Model (1.7B) Tool-Grounded Autonomous RSI + KL-Guarded Sleep-LoRA Consolidation",
            "verdict": verdict,
            "model": "Qwen/Qwen3-1.7B",
            "gpu": torch.cuda.get_device_name(0),
            "rustc_version": subprocess.run(
                ["/usr/bin/rustc", "--version"], capture_output=True, text=True, check=True
            ).stdout.strip(),
            "wall_s": round(time.time() - t_start, 1),
            "falsifiers": falsifiers,
            "progression_held_out_test_27": {
                "Gen0_bare_1shot": f"{g0_test['total_ok']}/27 (1bug={g0_test['test_1bug_ok']}/15, 2bug={g0_test['test_2bug_ok']}/12)",
                "Ctrl_Gen0_bare_2step": f"{g0_c2_test['total_ok']}/27 (1bug={g0_c2_test['test_1bug_ok']}/15, 2bug={g0_c2_test['test_2bug_ok']}/12)",
                "Gen1_1brick_1shot": f"{g1_test['total_ok']}/27 (1bug={g1_test['test_1bug_ok']}/15, 2bug={g1_test['test_2bug_ok']}/12)",
                "Gen2_2brick_1shot": f"{g2_test['total_ok']}/27 (1bug={g2_test['test_1bug_ok']}/15, 2bug={g2_test['test_2bug_ok']}/12)",
                "Gen3_2brick_2step": (
                    f"{g3_test['total_ok']}/27 (1bug={g3_test['test_1bug_ok']}/15, 2bug={g3_test['test_2bug_ok']}/12)"
                    if g3_test is not None
                    else "REFUSED_BY_POM"
                ),
                "Gen4_SleepLoRA_0bricks_1shot": f"{g4_test['total_ok']}/27 (1bug={g4_test['test_1bug_ok']}/15, 2bug={g4_test['test_2bug_ok']}/12)",
                "Gen4_SleepLoRA_plus_WakeBricks": f"{g4_plus_wake_test['total_ok']}/27 (1bug={g4_plus_wake_test['test_1bug_ok']}/15, 2bug={g4_plus_wake_test['test_2bug_ok']}/12)",
            },
            "generations": gen_history,
            "final_admitted_wake_bricks": [
                {k: v for k, v in b.items() if k != "diag_text"} for b in main_bricks
            ],
            "git_log": git_log.splitlines(),
        }
        OUT_JSON.write_text(json.dumps(output, indent=2) + "\n")
        print(f"\n=== RSI v4 COMPLETE ({output['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        for k, v in output["progression_held_out_test_27"].items():
            print(f"  {k:32s}: {v}", flush=True)
        for fk, fv in falsifiers.items():
            print(f"  [FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {OUT_JSON}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
