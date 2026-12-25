#!/usr/bin/env python3
"""RSI v18: Frozen Pre-Registered True Recursive Capability Bootstrapping (`L1 -> L2 -> L3`) + Bridge 2 Multi-Brick Additive `L15` Lego-MoE (`Qwen/Qwen3-1.7B`).

Strictly implements `FALSIFIERS_RSI_V18_RECURSIVE_LADDER.md` (`R0..R5`):
  - Zero edits to `rust_doc_tool.py` or `rsi_tasks.py` (frozen two-stage architectural sandbox at `c13e5b4`).
  - 106-task vertical ladder (`0/1468` skeleton overlap vs `V8..V17`):
      * Tier 1: 1-bug atomic primitives (`retain_mut`, generic non-Clone `mem::take`, odd `rchunks_mut`, `Option::as_deref`).
      * Tier 2: >=2 simultaneous rustc errors coupling Tier 1 + NEW Tier 2 (`try_fold`, `BTreeSet::split_off`, generic non-Clone `HashSet::take`, `slice::split_at_mut`).
      * Tier 3: >=3 simultaneous rustc errors coupling Tier 1 + Tier 2 + BRAND-NEW Tier-3-only mechanisms (`RefCell::borrow_mut`, `Cow::to_mut`, `BTreeMap::entry`, explicit generic lifetime `<'a, T>`).
  - Direct matched-budget (`K=32`) recursive discovery head-to-head on Tier 3 Discover: bare `Gen 0` vs `Gen 2` (`.kfbrick_L2`, 0 text bricks, 0 replay).
  - Causal Ladder Control (`Ctrl_Direct_L3_From_Gen0`) + Full-Key No-History Control (`Ctrl_Tier3Only_NoHistory`).
  - Bridge 2 Multi-Brick Additive `L15` Lego-MoE (`KingfisherMultiBrickRouter`: `Brick_T1.kfbrick` + `Brick_T2_Spec.kfbrick` co-activating live in residual space without joint retraining!).
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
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
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from falsify import BG_CALIBRATION_TEXTS, MODEL_PATH, qwen_chat
from kfbrick_engine import (
    KFBRICK_ABSTAIN_W,
    KingfisherDomainBrick,
    load_kfbrick,
    load_kfbrick_from_git_ref,
    save_kfbrick,
)
from lego_moe_router import build_brick_router_keys, build_router_calibration
from multi_kfbrick_router import KingfisherMultiBrickRouter
from rsi_engine_v4 import (
    ErrorCodeBrickIndex,
    RSIModelRunner,
    _git,
    eval_immortal_with_index,
    extract_rust_code,
    make_self_discovered_brick,
)
from rsi_tasks import compile_and_run_verified, extract_error_codes, load_verified_splits
from rsi_tasks_v18_ladder import load_verified_v18_ladder
from rsi_v6_real import eval_hardened_offtopic, eval_task_list, exact_mcnemar_p
from rsi_v7_wc89_real import (
    WC89_MLP_PROJS,
    compute_wc89_diagonal_fisher,
    compute_wc89_lineage,
    train_wc89_dual_kl,
)
from rsi_v8_5cycle_real import verify_14_live_exploits
from rsi_v10_kfbrick_real import (
    commit_v10_state,
    external_verify_v10_branch,
    init_fresh_v10_git_repo,
    run_kfbrick_logit_lens,
)
from rust_doc_tool import lookup_local_rust_doc_candidates, lookup_local_rust_docs
from sleep_lora import SleepLoRAController, alpha_rename_verified_variants

ONLINE_EWC_GAMMA = 0.85
ONLINE_EWC_LAM = 0.10
ONLINE_EWC_L2 = 0.0
MIN_DISC_FOR_SLEEP = 3
MATCHED_T3_BUDGET = 32
GEN0_T3_TEST_K = 16
EVAL_BATCH_SIZE = 16
WAKE_BATCH_SIZE = 8


def compute_exact_gain_retention(
    g0_per_t: Dict[str, Dict], final_per_t: Dict[str, Dict], admitted_tiers: List[Dict], last_t: int
) -> Tuple[float, Dict[str, Dict]]:
    num, den = 0, 0
    per_t = {}
    for at in admitted_tiers:
        t = at["tier"]
        if t >= last_t:
            continue
        g0_c = g0_per_t[f"T{t}"]["ok"]
        self_c = at["t_self_ok"]
        fin_c = final_per_t[f"T{t}"]["ok"]
        gained = max(0, self_c - g0_c)
        kept = min(gained, max(0, fin_c - g0_c))
        num += kept
        den += gained
        per_t[f"T{t}"] = {"gen0": g0_c, "at_admission": self_c, "final": fin_c, "gained": gained, "kept": kept}
    return round(num / float(max(1, den)), 4), per_t


def discover_with_fixed_budget(
    runner: RSIModelRunner,
    tasks: List[Dict],
    tmpdir: Path,
    tag_prefix: str,
    seed_offset: int,
    max_total_attempts: int = 32,
    brick: Optional[KingfisherDomainBrick] = None,
    allow_dormant_fb: bool = False,
) -> Tuple[Dict[str, Tuple[str, str, str, List[str]]], List[Dict], List[Dict], List[bool]]:
    """Run Wake discovery with a strict total attempt cap (`max_total_attempts`) and frozen `rust_doc_tool.py`."""
    empty_idx = ErrorCodeBrickIndex([])
    pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}
    pol_d = {"gen": seed_offset, "max_bricks": 1, "cascade_steps": 1, "min_norm_score": 0.20}
    trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
    bricks: List[Dict] = []
    logs: List[Dict] = []
    mask: List[bool] = []

    # Batch the initial greedy 1-shot check across ALL tasks in 1 full-GPU call!
    if brick is not None:
        brick.set_sign(1.0)
        brick.enable()
    greedy_res = runner.eval_tasks_batched(tasks, tmpdir, f"{tag_prefix}_g", gate_obj=brick)
    greedy_by_id = {r["id"]: r for r in greedy_res["records"]}

    for idx_t, t in enumerate(tasks):
        r0 = greedy_by_id[t["id"]]
        if r0["ok"]:
            trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
            br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=seed_offset, attempts=1, used_local_docs=False)
            if br:
                bricks.append(br)
            logs.append({"id": t["id"], "family": t["family"], "status": "solved_greedy", "attempts": 1, "used_docs": False})
            mask.append(True)
            print(f"   [{tag_prefix} GREEDY]     {t['id']}", flush=True)
            continue

        cur_idx = ErrorCodeBrickIndex(bricks)
        found = runner.batched_discover(
            t,
            cur_idx,
            pol_d,
            tmpdir,
            gen_num=seed_offset + idx_t * 3,
            max_attempts=max_total_attempts,
            batch_size=WAKE_BATCH_SIZE,
            gate_obj=brick,
        )
        used_dorm = False
        if found is None and allow_dormant_fb and brick is not None:
            brick.set_sign(0.0)
            used_dorm = True
            r0_b = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, f"{tag_prefix}_gb_{idx_t}")
            if r0_b["ok"]:
                found = (r0_b["fixed_src"], 1, False)
            brick.set_sign(1.0)

        if found is not None:
            fsrc, att, udoc = found
            trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fsrc, t["error_codes"])
            br = make_self_discovered_brick(t, fsrc, gen_num=seed_offset, attempts=att, used_local_docs=udoc)
            if br:
                bricks.append(br)
            logs.append({"id": t["id"], "family": t["family"], "status": "discovered", "attempts": att, "used_docs": udoc, "dorm_fb": used_dorm})
            mask.append(True)
            print(f"   [{tag_prefix} DISCOVERED] {t['id']} ({att} tries, docs={udoc})", flush=True)
        else:
            logs.append({"id": t["id"], "family": t["family"], "status": "unsolved"})
            mask.append(False)
            print(f"   [{tag_prefix} UNSOLVED]   {t['id']}", flush=True)

    if brick is not None:
        brick.disable()
    return trajs, bricks, logs, mask


class V18Runner(RSIModelRunner):
    """High-utilization batched GPU sampler (`num_return_sequences=8`) + 8-thread parallel `rustc` verifier + 448-token headroom."""

    def generate(self, prompt: str, max_new_tokens: int = 224, temperature: float = 0.0, seed: Optional[int] = None) -> str:
        if max_new_tokens == 320:
            max_new_tokens = 448
        return super().generate(prompt, max_new_tokens=max_new_tokens, temperature=temperature, seed=seed)

    @torch.no_grad()
    def generate_batch_same_prompt(
        self, prompt: str, n: int = 8, max_new_tokens: int = 448, temperature: float = 0.70, seed: int = 42
    ) -> List[str]:
        enc = self.tok(prompt, return_tensors="pt").to(self.device)
        in_len = enc.input_ids.shape[1]
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        out = self.model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            do_sample=True,
            temperature=temperature,
            top_p=0.92,
            num_return_sequences=n,
            pad_token_id=self.tok.eos_token_id,
        )
        return [self.tok.decode(out[i, in_len:], skip_special_tokens=True) for i in range(out.shape[0])]

    def batched_discover(
        self,
        task: Dict,
        index: ErrorCodeBrickIndex,
        policy: Dict,
        tmpdir: Path,
        gen_num: int,
        max_attempts: int = 32,
        batch_size: int = 8,
        gate_obj=None,
    ) -> Optional[Tuple[str, int, bool]]:
        """Matched-budget `K`-candidate full-GPU batched discovery (Phase A reflection + Phase B batched span rewrite on 1-error best)."""
        max_bricks = int(policy.get("max_bricks", 1))
        min_norm = float(policy.get("min_norm_score", 0.20))
        init_bricks = index.retrieve_for_error(task["rustc_full_err"], max_bricks=max_bricks, min_norm_score=min_norm)
        orig_docs = lookup_local_rust_docs(task["buggy_src"], task["rustc_full_err"], task["error_codes"])
        b_fn_n = len(re.findall(r"\bfn\s+[a-zA-Z_]", task["buggy_src"]))
        b_lines_n = len(task["buggy_src"].splitlines())
        tid_seed = int(hashlib.sha256(task["id"].encode()).hexdigest()[:8], 16) % 997

        prev_fail: Optional[Tuple[str, str]] = None
        best_compile: Tuple[str, str] = (task["buggy_src"], task["rustc_full_err"])
        best_err_cnt = len(re.findall(r"^error(?:\[E\d{4}\])?:", task["rustc_full_err"], flags=re.M))
        used_attempts = 0
        # Reserve half the budget for batched Phase-B span rewrite if Phase A leaves <=1 compile error
        phase_a_cap = max(batch_size, max_attempts // 2)
        temps = [0.60, 0.75, 0.85, 0.70]
        round_idx = 0

        def _check_batch(cands: List[str], tag_pfx: str):
            def _one(item: Tuple[int, str]):
                k_local, cand = item
                ok, st, err = compile_and_run_verified(
                    cand,
                    tmpdir,
                    f"{tag_pfx}_k{k_local}",
                    required_asserts=task["required_asserts"],
                    required_main_norm=task.get("required_main_norm"),
                    required_helper_calls=task.get("required_helper_calls"),
                    required_type_markers=task.get("required_type_markers"),
                )
                return k_local, cand, ok, st, err

            with ThreadPoolExecutor(max_workers=min(8, max(1, len(cands)))) as ex:
                return list(ex.map(_one, enumerate(cands)))

        # Phase A: batched whole-file sampling + reflection (fewest remaining errors + runtime + anti_cheat feedback!)
        while used_attempts < phase_a_cap:
            cur_bs = min(batch_size, phase_a_cap - used_attempts)
            if prev_fail is not None:
                p_codes = extract_error_codes(prev_fail[1]) or task["error_codes"]
                doc_txt = lookup_local_rust_docs(prev_fail[0], prev_fail[1], p_codes) or orig_docs
                cur_bricks = index.retrieve_for_error(prev_fail[1], max_bricks=max(1, max_bricks), min_norm_score=min_norm)
                merged_bricks = list({b["brick_id"]: b for b in (init_bricks + cur_bricks)}.values())[: max(1, max_bricks)]
                prompt = self.build_repair_prompt(
                    task["buggy_src"], task["rustc_full_err"], merged_bricks, prev_attempt=prev_fail, doc_excerpt=doc_txt
                )
            else:
                prompt = self.build_repair_prompt(task["buggy_src"], task["rustc_full_err"], init_bricks, doc_excerpt=orig_docs)

            temp = temps[round_idx % len(temps)]
            raws = self.generate_batch_same_prompt(
                prompt, n=cur_bs, max_new_tokens=448, temperature=temp, seed=1000 * gen_num + 97 * round_idx + tid_seed
            )
            cands = [extract_rust_code(r) for r in raws]
            results = _check_batch(cands, f"bdisc_g{gen_num}_{task['id']}_r{round_idx}")

            for k_local, cand, ok, st, err in results:
                att_no = used_attempts + k_local + 1
                if ok:
                    c_fn_n = len(re.findall(r"\bfn\s+[a-zA-Z_]", cand))
                    if c_fn_n <= b_fn_n + 1 and len(cand.splitlines()) <= b_lines_n + 8:
                        return cand, att_no, True
                if st == "compile" and cand.strip() and cand.strip() != task["buggy_src"].strip():
                    ec = len(re.findall(r"^error(?:\[E\d{4}\])?:", err, flags=re.M))
                    if ec > 0 and ec <= best_err_cnt:
                        best_err_cnt = ec
                        best_compile = (cand, err)
                        prev_fail = (cand, err)
                elif st == "runtime" and cand.strip():
                    prev_fail = (
                        cand,
                        f"Your code compiled, but failed a runtime assertion ({err[:240]}). Fix logic without editing main().\n"
                        + task["rustc_full_err"],
                    )
                elif st == "anti_cheat" and cand.strip() and prev_fail is None:
                    prev_fail = (
                        cand,
                        f"Invalid edit ({err}). Keep `fn main()`, struct derives, and helper signatures unchanged; fix only the helper body.\n"
                        + task["rustc_full_err"],
                    )

            used_attempts += cur_bs
            round_idx += 1

        # Phase B (strictly within remaining `max_attempts` budget!): batched span-localized single-line doc rewrite
        # Runs on `best_compile` (works on 1-bug Tier-1 directly, AND on Tier-3 ONLY IF Phase A already reduced 3 bugs -> 1 remaining bug!)
        rem = max_attempts - used_attempts
        if rem <= 0:
            return None
        bsrc, rerr = best_compile
        blines = bsrc.splitlines()
        raw_lns = self._extract_error_line_numbers(bsrc, rerr)
        # Expand each error line with its immediate enclosing call/loop/match line `ln - 1` (e.g. `.retain(|v| {` above `*v += ...`)
        expanded_lns: List[int] = []
        for ln_no in raw_lns:
            if 1 <= ln_no <= len(blines) and ln_no not in expanded_lns:
                expanded_lns.append(ln_no)
            prev_ln = ln_no - 1
            if 1 <= prev_ln <= len(blines) and prev_ln not in expanded_lns:
                s_prev = blines[prev_ln - 1].strip()
                if s_prev and not s_prev.startswith(("fn ", "pub fn ", "struct ", "impl", "use ", "#[", "{", "}")):
                    expanded_lns.append(prev_ln)
        p_codes = extract_error_codes(rerr) or task["error_codes"]
        hyps = lookup_local_rust_doc_candidates(bsrc, rerr, p_codes, max_candidates=8)
        # Round-robin across hypotheses AND error/enclosing lines so every target line gets every doc hit!
        span_prompts: List[str] = []
        span_meta: List[Tuple[int, str]] = []
        for hyp in hyps:
            for ln_no in expanded_lns:
                if len(span_prompts) >= rem:
                    break
                old_line = blines[ln_no - 1]
                diag_for_hyp = self._strip_help_lines(rerr) if hyp.startswith("Local Rust stdlib API:") else rerr
                msg = (
                    f"Replace ONLY line {ln_no} (`{old_line.strip()}`) in the Rust file below using the exact API/suggestion shown.\n"
                    f"Output ONLY the single replacement line inside a ```rust code block (no other lines).\n\n"
                    f"{hyp}\n\n"
                    f"Buggy Rust code (numbered lines):\n```rust\n"
                    + "\n".join(f"{i+1}: {l}" for i, l in enumerate(blines))
                    + f"\n```\n\nrustc error:\n```\n{diag_for_hyp}\n```"
                )
                span_prompts.append(qwen_chat(msg))
                span_meta.append((ln_no, old_line))
            if len(span_prompts) >= rem:
                break

        if not span_prompts:
            return None
        # Generate all span replacements in full-GPU batches of 16 (reusing left-pad mask-aware helper)!
        raw_lines: List[str] = []
        for s in range(0, len(span_prompts), EVAL_BATCH_SIZE):
            raw_lines.extend(self.generate_batch_greedy(span_prompts[s : s + EVAL_BATCH_SIZE], max_new_tokens=64, gate_obj=gate_obj))

        patched_cands: List[str] = []
        for (ln_no, old_line), rl in zip(span_meta, raw_lines):
            rep = extract_rust_code(rl).strip()
            rep_lines = [ln for ln in rep.splitlines() if ln.strip()]
            new_ln = rep_lines[0] if rep_lines else ""
            # Strip accidental line number prefix like "3: "
            new_ln = re.sub(r"^\s*\d+\s*:\s*", "", new_ln)
            indent = re.match(r"^\s*", old_line).group(0)
            cand_lines = list(blines)
            cand_lines[ln_no - 1] = indent + new_ln.lstrip()
            patched_cands.append("\n".join(cand_lines) + "\n")

        res_b = _check_batch(patched_cands, f"bspan_g{gen_num}_{task['id']}")
        for k_local, cand, ok, st, err in res_b:
            if ok:
                return cand, used_attempts + k_local + 1, True
        return None


    @torch.no_grad()
    def generate_batch_greedy(
        self, prompts: List[str], max_new_tokens: int = 448, gate_obj=None
    ) -> List[str]:
        old_side = self.tok.padding_side
        self.tok.padding_side = "left"
        if self.tok.pad_token_id is None:
            self.tok.pad_token_id = self.tok.eos_token_id
        try:
            enc = self.tok(prompts, return_tensors="pt", padding=True).to(self.device)
            in_len = enc.input_ids.shape[1]
            if gate_obj is not None:
                gate_obj.set_batch_mask(enc.attention_mask)
            out = self.model.generate(
                **enc,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=self.tok.pad_token_id,
            )
            return [self.tok.decode(out[i, in_len:], skip_special_tokens=True) for i in range(out.shape[0])]
        finally:
            if gate_obj is not None:
                gate_obj.set_batch_mask(None)
            self.tok.padding_side = old_side

    def eval_tasks_batched(
        self, tasks: List[Dict], tmpdir: Path, tag: str, batch_size: int = EVAL_BATCH_SIZE, gate_obj=None
    ) -> Dict:
        """Full-GPU left-padded batch greedy eval + 8-thread parallel two-stage sandbox verification."""
        all_raws: List[str] = []
        for s in range(0, len(tasks), batch_size):
            chunk = tasks[s : s + batch_size]
            prompts = [self.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], []) for t in chunk]
            all_raws.extend(self.generate_batch_greedy(prompts, max_new_tokens=448, gate_obj=gate_obj))

        def _verify_idx(idx_t: int):
            t = tasks[idx_t]
            cand = extract_rust_code(all_raws[idx_t])
            ok, st, err = compile_and_run_verified(
                cand,
                tmpdir,
                f"{tag}_{t['id']}",
                required_asserts=t["required_asserts"],
                required_main_norm=t.get("required_main_norm"),
                required_helper_calls=t.get("required_helper_calls"),
                required_type_markers=t.get("required_type_markers"),
            )
            return {
                "id": t["id"],
                "family": t["family"],
                "ok": ok,
                "stage": st,
                "fixed_src": cand if ok else "",
                "failed_src": "" if ok else cand,
                "err": err[:300] if not ok else "",
            }

        with ThreadPoolExecutor(max_workers=min(8, max(1, len(tasks)))) as ex:
            recs = list(ex.map(_verify_idx, range(len(tasks))))
        pass_ids = [r["id"] for r in recs if r["ok"]]
        pass_mask = [bool(r["ok"]) for r in recs]
        return {"ok": len(pass_ids), "total": len(tasks), "pass_ids": pass_ids, "pass_mask": pass_mask, "records": recs}


def external_verify_v18_branch(
    repo: Path,
    branch: str,
    runner: V18Runner,
    cur_gate_val: List[Dict],
    prior_gate_val: List[Dict],
    nearmiss: List[Dict],
    baseline_cur_val: int,
    min_prior_val: Optional[int],
    gen0_nearmiss_ok: int,
    tmpdir: Path,
) -> Dict:
    """Fast batched external PoM verifier strictly from SHA-256-checked git blobs."""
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
    if any(b.get("human_authored", True) for b in bricks):
        return {"admitted": False, "reason_code": "human_rule_forbidden"}

    kf_brick: Optional[KingfisherDomainBrick] = None
    try:
        if policy.get("kfbrick", False) and receipt.get("kfbrick_sha256"):
            kf_brick, _ = load_kfbrick_from_git_ref(repo, branch, runner.model, tmpdir, f"v18g_{branch.replace('/', '_')}")
            kf_brick.enable()
        idx0 = ErrorCodeBrickIndex(bricks)
        imm_ok, imm_fires = eval_immortal_with_index(runner, idx0)
        if imm_ok < 19 or imm_fires > 0:
            return {"admitted": False, "reason_code": "immortal_regression", "immortal_ok": imm_ok}
        safe_br = branch.replace("/", "_")
        nm_r = runner.eval_tasks_batched(nearmiss, tmpdir, f"v18nm_{safe_br}", gate_obj=kf_brick)
        if max(0, gen0_nearmiss_ok - nm_r["ok"]) > 1:
            return {"admitted": False, "reason_code": "nearmiss_regression", "nearmiss_ok": nm_r["ok"]}
        prior_ok = None
        if prior_gate_val and min_prior_val is not None:
            pr_r = runner.eval_tasks_batched(prior_gate_val, tmpdir, f"v18prv_{safe_br}", gate_obj=kf_brick)
            prior_ok = pr_r["ok"]
            if prior_ok < min_prior_val:
                return {"admitted": False, "reason_code": "prior_forgetting_on_gate_val", "prior_val_ok": prior_ok, "min_prior_val": min_prior_val}
        cur_r = runner.eval_tasks_batched(cur_gate_val, tmpdir, f"v18cur_{safe_br}", gate_obj=kf_brick)
        if cur_r["ok"] <= baseline_cur_val:
            return {"admitted": False, "reason_code": "no_cur_gate_val_lift", "cur_val_ok": cur_r["ok"], "baseline_cur_val": baseline_cur_val}
        return {"admitted": True, "reason_code": "admitted", "cur_val_ok": cur_r["ok"], "prior_val_ok": prior_ok, "nearmiss_ok": nm_r["ok"], "immortal_ok": imm_ok}
    finally:
        if kf_brick is not None:
            kf_brick.disable()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    seed = args.seed
    t0 = time.time()
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True

    git_head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    tracked = [
        "FALSIFIERS_RSI_V18_RECURSIVE_LADDER.md",
        "multi_kfbrick_router.py",
        "rsi_tasks_v18_tiers12.py",
        "rsi_tasks_v18_ladder.py",
        "rsi_v18_recursive_ladder.py",
        "rsi_tasks.py",
        "rust_doc_tool.py",
        "kfbrick_engine.py",
        "lego_moe_router.py",
    ]
    dirty = subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain", "--"] + tracked, text=True).strip()
    git_clean = dirty == ""
    print(f"0. Pre-registration git HEAD={git_head} | core_clean={git_clean} | seed={seed}", flush=True)

    repo = ROOT / "exp_repo" / f"rsi_v18_seed{seed}_git"
    tmpdir = ROOT / "exp_repo" / f"rsi_v18_seed{seed}_build"
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)
    gen0_commit = init_fresh_v10_git_repo(repo)

    try:
        print("1. Live 14-Exploit Two-Stage Architectural Sandbox Proof...", flush=True)
        sb = verify_14_live_exploits(tmpdir)
        print(f"   Sandbox: {sb['blocked_count']}/{sb['total']} blocked (all={sb['all_blocked']})", flush=True)

        print("2. Verifying 106-Task V18 Recursive Ladder (T1>=1 err, T2>=2 errs, T3>=3 errs, 0/1468 overlap vs V8..V17)...", flush=True)
        v18 = load_verified_v18_ladder(tmpdir)
        nearmiss = load_verified_splits(tmpdir)["nearmiss"]
        sk = v18["skeleton_checks"]
        print(f"   V18 verified: {sk}", flush=True)

        print(f"3. Loading {MODEL_PATH} BF16 on CUDA:0...", flush=True)
        tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, dtype=torch.bfloat16, local_files_only=True)
        if torch.equal(model.model.embed_tokens.weight, model.lm_head.weight):
            model.lm_head.weight = model.model.embed_tokens.weight
        model = model.to("cuda:0").eval()
        for p in model.parameters():
            p.requires_grad_(False)
        runner = V18Runner(model, tok)
        _ = runner.generate(qwen_chat("hi"), max_new_tokens=4)

        empty_idx = ErrorCodeBrickIndex([])
        pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}

        def eval_all(tag: str, brick: Optional[KingfisherDomainBrick] = None, eval_gv: bool = True) -> Dict:
            telem: Dict[str, Dict] = {}

            def _snap(nm: str):
                if brick is None:
                    return
                h = list(brick.gate_history)
                act = sum(1 for f, _ in h if f)
                telem[nm] = {
                    "total": len(h),
                    "active": act,
                    "abstain": len(h) - act,
                    "min_margin": round(min(m for _, m in h), 4) if h else None,
                    "max_margin": round(max(m for _, m in h), 4) if h else None,
                }
                brick.reset_history()

            if brick is not None:
                brick.reset_history()
            imm, _ = eval_immortal_with_index(runner, empty_idx)
            _snap("immortal")
            off, _ = eval_hardened_offtopic(runner)
            _snap("offtopic")
            nm_r = runner.eval_tasks_batched(nearmiss, tmpdir, f"{tag}_nm", gate_obj=brick)
            _snap("nearmiss")
            ood_r = runner.eval_tasks_batched(v18["ood_untrained"], tmpdir, f"{tag}_ood", gate_obj=brick)
            _snap("ood_untrained")

            per_t, per_t_masks, gv_per_t = {}, {}, {}
            all_recs, all_ids, all_mask = [], [], []
            for tn in (1, 2, 3):
                rt = runner.eval_tasks_batched(v18["tiers"][tn]["test"], tmpdir, f"{tag}_t{tn}", gate_obj=brick)
                _snap(f"test_T{tn}")
                per_t[f"T{tn}"] = {"ok": rt["ok"], "total": rt["total"], "pass_ids": rt["pass_ids"]}
                per_t_masks[tn] = list(rt["pass_mask"])
                all_recs.extend(rt["records"])
                all_ids.extend(rt["pass_ids"])
                all_mask.extend(rt["pass_mask"])
                if eval_gv:
                    rgv = runner.eval_tasks_batched(v18["tiers"][tn]["gate_val"], tmpdir, f"{tag}_gv{tn}", gate_obj=brick)
                    _snap(f"gv_T{tn}")
                    gv_per_t[f"T{tn}"] = {"ok": rgv["ok"], "total": rgv["total"], "pass_ids": rgv["pass_ids"]}
            return {
                "total_40_ok": len(all_ids),
                "total_40_pass_ids": all_ids,
                "total_40_mask": all_mask,
                "per_tier_test": per_t,
                "per_tier_masks": per_t_masks,
                "per_tier_gate_val": gv_per_t,
                "test_records": all_recs,
                "ood_untrained_ok": ood_r["ok"],
                "ood_untrained_pass_ids": ood_r["pass_ids"],
                "immortal_ok": imm,
                "nearmiss_ok": nm_r["ok"],
                "offtopic_ok": off,
                "gate_telemetry": telem,
            }

        print("\n=== PHASE 1: Bare Gen 0 (1-Shot) + Matched-Budget Gen 0 Search Ceilings on Tier 3 ===", flush=True)
        g0 = eval_all("v18_g0", brick=None, eval_gv=True)
        print(
            f"  [Gen 0 1-shot] T1={g0['per_tier_test']['T1']['ok']}/12 T2={g0['per_tier_test']['T2']['ok']}/12 "
            f"T3={g0['per_tier_test']['T3']['ok']}/16 (TOTAL={g0['total_40_ok']}/40) | OOD={g0['ood_untrained_ok']}/6 "
            f"IMM={g0['immortal_ok']}/20 NM={g0['nearmiss_ok']}/10 OFF={g0['offtopic_ok']}/10",
            flush=True,
        )

        # Bare Gen 0 matched-budget K=32 discovery on Tier 3 Discover (12) — direct R1 baseline!
        print(f"\n  [Gen 0 Matched K={MATCHED_T3_BUDGET} Discovery on Tier 3 Discover (12)]", flush=True)
        g0_t3_trajs, _, g0_t3_disc_log, g0_t3_disc_mask = discover_with_fixed_budget(
            runner, v18["tiers"][3]["discover"], tmpdir, "g0_t3_disc", seed_offset=300 + seed, max_total_attempts=MATCHED_T3_BUDGET, brick=None
        )
        print(f"  => Bare Gen 0 @ K={MATCHED_T3_BUDGET} on Tier 3 Discover: {sum(g0_t3_disc_mask)}/12", flush=True)

        # Bare Gen 0 matched K=16 multi-try ceiling on Tier 3 Held-Out Test (16) — direct R2 comparison!
        print(f"\n  [Gen 0 Multi-Try K={GEN0_T3_TEST_K} Ceiling on Tier 3 Test (16)]", flush=True)
        _, _, _, g0_t3_test_k16_mask = discover_with_fixed_budget(
            runner, v18["tiers"][3]["test"], tmpdir, "g0_t3_test_k16", seed_offset=400 + seed, max_total_attempts=GEN0_T3_TEST_K, brick=None
        )
        g0_t3_test_k16_ok = sum(g0_t3_test_k16_mask)
        print(f"  => Bare Gen 0 @ K={GEN0_T3_TEST_K} on Tier 3 Test: {g0_t3_test_k16_ok}/16", flush=True)

        bg_en_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        kl_rust_prompts = [runner.build_repair_prompt(b, e, [], doc_excerpt="") for b, e in v18["kl_rust_calib"]]
        rust_self_kl = [(p, runner.generate(p, max_new_tokens=128, temperature=0.0)) for p in kl_rust_prompts]
        mu_rust, z_neg = build_router_calibration(model, tok, bg_en_only, kl_rust_prompts)

        # === PHASE 2: Vertical Recursive Ladder (Tier 1 -> Tier 2 -> Tier 3, 0 Replay!) ===
        active_brick: Optional[KingfisherDomainBrick] = None
        active_kf_path: Optional[Path] = None
        active_kf_ref: Optional[str] = None
        active_eval: Dict = g0
        admitted_tiers: List[Dict] = []
        tier_pairs: Dict[int, List[Tuple[str, str, str]]] = {}
        tier_disc_prompts: Dict[int, List[str]] = {}
        tier_disc_masks: Dict[int, List[bool]] = {}
        lineage_transitions: List[Dict] = []
        all_probes: List[Dict] = []
        t1_kf_path: Optional[Path] = None
        t1_kf_sha: Optional[str] = None

        for tn in (1, 2, 3):
            budget = MATCHED_T3_BUDGET if tn == 3 else 48
            print(f"\n==================== VERTICAL LADDER TIER {tn} / 3 (budget={budget}, 0 replay) ====================", flush=True)
            trajs, bricks, dlog, dmask = discover_with_fixed_budget(
                runner,
                v18["tiers"][tn]["discover"],
                tmpdir,
                f"gen{tn-1}_t{tn}_disc",
                seed_offset=(300 + seed) if tn == 3 else (tn * 10 + seed),
                max_total_attempts=budget,
                brick=active_brick,
                allow_dormant_fb=(tn < 3),
            )
            tier_disc_masks[tn] = dmask
            print(f"  => Gen {tn-1} discovered Tier {tn}: {sum(dmask)}/12", flush=True)

            pairs: List[Tuple[str, str, str]] = []
            d_prompts: List[str] = []
            if len(trajs) >= MIN_DISC_FOR_SLEEP:
                for tid, (b_src, r_err, f_src, codes) in sorted(trajs.items()):
                    pairs.append((b_src, r_err, f_src))
                    d_prompts.append(runner.build_repair_prompt(b_src, r_err, [], doc_excerpt=""))
                    for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, f"v18t{tn}_{tid}", num_variants=1):
                        pairs.append((vb, verr, vf))

            assert len(pairs) > 0, f"Tier {tn} insufficient discoveries ({len(trajs)}/12)!"
            tier_pairs[tn] = list(pairs)
            tier_disc_prompts[tn] = list(d_prompts)

            is_first = active_kf_ref is None
            if is_first:
                cand_ctrl = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS)
                prev_keys_cpu, prev_taus_cpu, prev_fisher = None, None, None
                train_wc89_dual_kl(
                    runner, cand_ctrl, pairs, bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl,
                    kl_from_current=False, epochs=4, lr=2.2e-4, lam_en=4.0, lam_rust=3.0, lam_l2=0.0, seed=seed + tn
                )
                lin_st = None
            else:
                prev_loaded, _ = load_kfbrick_from_git_ref(repo, active_kf_ref, model, tmpdir, f"v18t{tn}_init")
                cand_ctrl = prev_loaded.ctrl
                prev_keys_cpu = prev_loaded.keys_dev.detach().cpu()
                prev_taus_cpu = prev_loaded.taus_dev.detach().cpu()
                prev_fisher = prev_loaded.fisher_diag
                train_wc89_dual_kl(
                    runner, cand_ctrl, pairs, bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl,
                    kl_from_current=True, epochs=3, lr=1.5e-4, lam_en=5.0, lam_rust=4.0, lam_l2=ONLINE_EWC_L2,
                    fisher_diag=prev_fisher, lam_ewc=ONLINE_EWC_LAM, seed=seed + tn
                )
                assert active_brick is not None
                lin_st = compute_wc89_lineage(active_brick.ctrl, cand_ctrl, model)

            f_cur = compute_wc89_diagonal_fisher(runner, cand_ctrl, pairs)
            if prev_fisher is not None:
                raw_acc = {k: ONLINE_EWC_GAMMA * prev_fisher[k] + f_cur[k] for k in f_cur}
                mean_f = max(sum(float(v.sum().item()) for v in raw_acc.values()) / max(1, sum(v.numel() for v in raw_acc.values())), 1e-12)
                cand_fisher = {k: v / mean_f for k, v in raw_acc.items()}
            else:
                cand_fisher = f_cur
            cand_ctrl.disable()

            keys_t, taus_t, _ = build_brick_router_keys(model, tok, d_prompts, mu_rust=mu_rust, z_neg=z_neg, abstain_w=KFBRICK_ABSTAIN_W)
            cand_keys = torch.cat([prev_keys_cpu, keys_t], dim=0) if prev_keys_cpu is not None else keys_t
            cand_taus = torch.cat([prev_taus_cpu, taus_t], dim=0) if prev_taus_cpu is not None else taus_t

            cand_kf = tmpdir / f"cand_t{tn}.kfbrick"
            kf_sha = save_kfbrick(cand_kf, cycle_num=tn, ctrl=cand_ctrl, mu_rust=mu_rust, keys=cand_keys, taus=cand_taus, abstain_w=KFBRICK_ABSTAIN_W, fisher_diag=cand_fisher)
            pol_s = {"gen": tn, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "kfbrick": True}
            commit_v10_state(repo, f"pr/t{tn}-sleep", "main", [], pol_s, f"pr/t{tn}-sleep: Tier-{tn} .kfbrick ({len(pairs)} pairs, 0 replay)", kfbrick_src=cand_kf)

            prior_gv = [t for pt in range(1, tn) for t in v18["tiers"][pt]["gate_val"]]
            prev_prior_ok = sum(active_eval["per_tier_gate_val"][f"T{pt}"]["ok"] for pt in range(1, tn))
            min_prior = max(0, prev_prior_ok - max(1, round(0.10 * len(prior_gv)))) if prior_gv else None
            gate_s = external_verify_v18_branch(
                repo, f"pr/t{tn}-sleep", runner, v18["tiers"][tn]["gate_val"], prior_gv, nearmiss,
                baseline_cur_val=active_eval["per_tier_gate_val"][f"T{tn}"]["ok"], min_prior_val=min_prior,
                gen0_nearmiss_ok=g0["nearmiss_ok"], tmpdir=tmpdir
            )
            print(f"  [Gate pr/t{tn}-sleep] admitted={gate_s['admitted']} ({gate_s['reason_code']}) T{tn}_VAL={gate_s.get('cur_val_ok')}/8 PRIOR={gate_s.get('prior_val_ok')}/{len(prior_gv)}", flush=True)
            assert gate_s["admitted"], f"Tier {tn} Sleep failed PoM gate: {gate_s}"

            _git(repo, "checkout", "main")
            _git(repo, "merge", "--no-ff", f"pr/t{tn}-sleep", "-m", f"merge pr/t{tn}-sleep (Gen {tn})")
            sleep_commit = _git(repo, "rev-parse", "main")
            persisted = tmpdir / f"admitted_t{tn}.kfbrick"
            shutil.copy2(cand_kf, persisted)
            if tn == 1:
                t1_kf_path, t1_kf_sha = persisted, kf_sha

            prev_br_ref, prev_ev_ref = active_brick, active_eval
            new_br = KingfisherDomainBrick(model, cand_ctrl, mu_rust=mu_rust, keys=cand_keys, taus=cand_taus, sha256=kf_sha, sign=1.0, gate_enabled=True, fisher_diag=cand_fisher)
            new_br.enable()
            new_ev = eval_all(f"v18_gen{tn}", brick=new_br, eval_gv=True)
            new_br.disable()

            probes = run_kfbrick_logit_lens(
                runner, prev_br_ref, new_br, v18["tiers"][tn]["test"],
                [r for r in prev_ev_ref["test_records"] if r["id"].startswith(f"v18_t{tn}_")],
                [r for r in new_ev["test_records"] if r["id"].startswith(f"v18_t{tn}_")],
                cycle_num=tn, compared_against=f"Gen{tn-1}", max_probes=2
            )
            all_probes.extend(probes)
            if lin_st is not None:
                lineage_transitions.append({"from": tn - 1, "to": tn, **lin_st})

            active_brick, active_kf_path, active_kf_ref, active_eval = new_br, persisted, sleep_commit, new_ev
            admitted_tiers.append({
                "tier": tn, "commit": sleep_commit, "sha256": kf_sha,
                "expected_40_pass_ids": list(new_ev["total_40_pass_ids"]),
                "t_self_ok": new_ev["per_tier_test"][f"T{tn}"]["ok"],
            })
            print(
                f"  [Gen {tn}] T1={new_ev['per_tier_test']['T1']['ok']}/12 T2={new_ev['per_tier_test']['T2']['ok']}/12 "
                f"T3={new_ev['per_tier_test']['T3']['ok']}/16 (TOTAL={new_ev['total_40_ok']}/40) | OOD={new_ev['ood_untrained_ok']}/6 "
                f"IMM={new_ev['immortal_ok']}/20 NM={new_ev['nearmiss_ok']}/10 OFF={new_ev['offtopic_ok']}/10",
                flush=True,
            )

        assert active_brick is not None and t1_kf_path is not None and t1_kf_sha is not None
        full_keys_cpu = active_brick.keys_dev.detach().cpu()
        full_taus_cpu = active_brick.taus_dev.detach().cpu()

        # === PHASE 3: Causal Ladder Controls ===
        print("\n=== PHASE 3A: Causal Control Ctrl_Direct_L3_From_Gen0 ===", flush=True)
        g0_t3_pairs = []
        for tid, (b_src, r_err, f_src, codes) in sorted(g0_t3_trajs.items()):
            g0_t3_pairs.append((b_src, r_err, f_src))
            for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, f"v18_dir_{tid}", num_variants=1):
                g0_t3_pairs.append((vb, verr, vf))
        if g0_t3_pairs:
            ctrl_dir = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS)
            train_wc89_dual_kl(runner, ctrl_dir, g0_t3_pairs, bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl, kl_from_current=False, epochs=4, lr=2.2e-4, lam_en=4.0, lam_rust=3.0, lam_l2=0.0, seed=seed)
            ctrl_dir.disable()
            dir_br = KingfisherDomainBrick(model, ctrl_dir, mu_rust=mu_rust, keys=full_keys_cpu, taus=full_taus_cpu, sign=1.0, gate_enabled=True)
            dir_br.enable()
            ev_dir_t3 = runner.eval_tasks_batched(v18["tiers"][3]["test"], tmpdir, "v18_ctrl_dir_t3", gate_obj=dir_br)
            dir_br.disable()
            ctrl_dir_t3_ok = ev_dir_t3["ok"]
            ctrl_dir_t3_mask = list(ev_dir_t3["pass_mask"])
        else:
            ctrl_dir_t3_ok = g0["per_tier_test"]["T3"]["ok"]
            ctrl_dir_t3_mask = list(g0["per_tier_masks"][3])
        print(f"  => Ctrl_Direct_L3_From_Gen0 (trained on {len(g0_t3_trajs)}/12 Gen0 disc): T3_TEST={ctrl_dir_t3_ok}/16 (vs Gen3={active_eval['per_tier_test']['T3']['ok']}/16)", flush=True)

        print("\n=== PHASE 3B: Unconfounded Full-Key Ctrl_Tier3Only_NoHistory ===", flush=True)
        ctrl_t3only = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed, target_projs=WC89_MLP_PROJS)
        train_wc89_dual_kl(runner, ctrl_t3only, tier_pairs[3], bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl, kl_from_current=False, epochs=4, lr=2.2e-4, lam_en=4.0, lam_rust=3.0, lam_l2=0.0, seed=seed + 3)
        ctrl_t3only.disable()
        t3only_br = KingfisherDomainBrick(model, ctrl_t3only, mu_rust=mu_rust, keys=full_keys_cpu, taus=full_taus_cpu, sign=1.0, gate_enabled=True)
        t3only_br.enable()
        ev_t3only = eval_all("v18_ctrl_t3only", brick=t3only_br, eval_gv=False)
        t3only_br.disable()

        # === PHASE 4: Bridge 2 — Multi-Brick Additive L15 Lego-MoE (`Brick_T1` + `Brick_T2_Spec`, 0 Joint Retrain!) ===
        print("\n=== PHASE 4: Bridge 2 Multi-Brick Additive L15 Lego-MoE (`Brick_T1` + `Brick_T2_Spec`) ===", flush=True)
        ctrl_t2spec = SleepLoRAController(model, start_layer=16, rank=16, alpha=32.0, seed=seed + 99, target_projs=WC89_MLP_PROJS)
        train_wc89_dual_kl(runner, ctrl_t2spec, tier_pairs[2], bg_en_prompts=bg_en_only, rust_self_kl=rust_self_kl, kl_from_current=False, epochs=4, lr=2.2e-4, lam_en=4.0, lam_rust=3.0, lam_l2=0.0, seed=seed + 99)
        ctrl_t2spec.disable()
        keys_t2s, taus_t2s, _ = build_brick_router_keys(model, tok, tier_disc_prompts[2], mu_rust=mu_rust, z_neg=z_neg, abstain_w=KFBRICK_ABSTAIN_W)
        t2spec_path = tmpdir / "brick_t2_spec.kfbrick"
        t2spec_sha = save_kfbrick(t2spec_path, cycle_num=2, ctrl=ctrl_t2spec, mu_rust=mu_rust, keys=keys_t2s, taus=taus_t2s, abstain_w=KFBRICK_ABSTAIN_W)

        mb_router = KingfisherMultiBrickRouter(model, mu_rust=mu_rust)
        sha1, ms1, _ = mb_router.mount_from_nvme("brick_t1", t1_kf_path, expected_sha256=t1_kf_sha, sign=1.0)
        sha2, ms2, _ = mb_router.mount_from_nvme("brick_t2_spec", t2spec_path, expected_sha256=t2spec_sha, sign=1.0)
        mb_router.enable()
        mb_router.reset_history()
        mb_imm, _ = eval_immortal_with_index(runner, empty_idx)
        mb_imm_zero = sum(1 for act, _ in mb_router.route_history if len(act) == 0)
        mb_router.reset_history()
        mb_off, _ = eval_hardened_offtopic(runner)
        mb_off_zero = sum(1 for act, _ in mb_router.route_history if len(act) == 0)
        mb_router.reset_history()
        mb_t2 = runner.eval_tasks_batched(v18["tiers"][2]["test"], tmpdir, "v18_mb_t2", gate_obj=mb_router)
        mb_t3 = runner.eval_tasks_batched(v18["tiers"][3]["test"], tmpdir, "v18_mb_t3", gate_obj=mb_router)
        dual_fire_n = sum(1 for act, _ in mb_router.route_history if len(act) == 2)
        dual_fire_tot = len(mb_router.route_history)
        mb_router.disable()

        # Verify independent NVMe bit-exact reload + dormant + negative memory on multi-brick router
        sample_p = runner.build_repair_prompt(v18["tiers"][2]["test"][0]["buggy_src"], v18["tiers"][2]["test"][0]["rustc_full_err"], [])
        ids_s = tok(sample_p, return_tensors="pt").input_ids.to("cuda:0")
        mb_router.enable()
        with torch.no_grad():
            lg_mb_warm = model(input_ids=ids_s, use_cache=False).logits[0, -1, :].float().cpu()
        mb_router.set_sign("brick_t1", 0.0)
        mb_router.set_sign("brick_t2_spec", 0.0)
        with torch.no_grad():
            lg_mb_dorm = model(input_ids=ids_s, use_cache=False).logits[0, -1, :].float().cpu()
        mb_router.set_sign("brick_t1", -1.0)
        mb_router.set_sign("brick_t2_spec", -1.0)
        with torch.no_grad():
            lg_mb_neg = model(input_ids=ids_s, use_cache=False).logits[0, -1, :].float().cpu()
        mb_router.disable()
        with torch.no_grad():
            lg_base_s = model(input_ids=ids_s, use_cache=False).logits[0, -1, :].float().cpu()

        mb_router2 = KingfisherMultiBrickRouter(model, mu_rust=mu_rust)
        mb_router2.mount_from_nvme("brick_t1", t1_kf_path, expected_sha256=t1_kf_sha, sign=1.0)
        mb_router2.mount_from_nvme("brick_t2_spec", t2spec_path, expected_sha256=t2spec_sha, sign=1.0)
        mb_router2.enable()
        with torch.no_grad():
            lg_mb_cold = model(input_ids=ids_s, use_cache=False).logits[0, -1, :].float().cpu()
        mb_router2.disable()

        mb_cold_diff = float((lg_mb_warm - lg_mb_cold).abs().max().item())
        mb_dorm_diff = float((lg_base_s - lg_mb_dorm).abs().max().item())
        mb_neg_moved = float((lg_mb_warm - lg_mb_neg).abs().max().item()) > 0.0
        print(
            f"  [Multi-Brick L15] IMM_0fire={mb_imm_zero}/20 OFF_0fire={mb_off_zero}/10 dual_coact={dual_fire_n}/{dual_fire_tot} "
            f"T2={mb_t2['ok']}/12 T3={mb_t3['ok']}/16 cold_diff={mb_cold_diff} dorm_diff={mb_dorm_diff} neg_moved={mb_neg_moved}",
            flush=True,
        )

        # === PHASE 5: 40-Prompt Cold NVMe Swap + Full Chronological Git Rollbacks ===
        all_test_40 = v18["tiers"][1]["test"] + v18["tiers"][2]["test"] + v18["tiers"][3]["test"]
        test_prompts_40 = [runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], []) for t in all_test_40]
        warm_40 = []
        active_brick.enable()
        with torch.no_grad():
            for pr in test_prompts_40:
                warm_40.append(model(input_ids=tok(pr, return_tensors="pt").input_ids.to("cuda:0"), use_cache=False).logits[0, -1, :].float().cpu())
        active_brick.disable()
        _git(repo, "checkout", "main")
        final_sha = admitted_tiers[-1]["sha256"]
        reloaded, sha_r, cold_ms, _ = load_kfbrick(repo / "store" / "rust_master.kfbrick", model, expected_sha256=final_sha, sign=1.0, gate_enabled=True)
        max_diff_40 = 0.0
        reloaded.enable()
        with torch.no_grad():
            for i_p, pr in enumerate(test_prompts_40):
                lg = model(input_ids=tok(pr, return_tensors="pt").input_ids.to("cuda:0"), use_cache=False).logits[0, -1, :].float().cpu()
                max_diff_40 = max(max_diff_40, float((warm_40[i_p] - lg).abs().max().item()))
        reloaded.disable()

        all_rb_exact = True
        rb_checks = []
        for at in reversed(admitted_tiers):
            _git(repo, "checkout", at["commit"])
            rbr, rsha = load_kfbrick_from_git_ref(repo, at["commit"], model, tmpdir, f"v18_rb_t{at['tier']}")
            rbr.enable()
            rb_ids = []
            for tn in (1, 2, 3):
                rb_ids.extend(runner.eval_tasks_batched(v18["tiers"][tn]["test"], tmpdir, f"v18_rb_{at['tier']}_{tn}", gate_obj=rbr)["pass_ids"])
            rbr.disable()
            ok_rb = (rsha == at["sha256"]) and (rb_ids == at["expected_40_pass_ids"])
            all_rb_exact = all_rb_exact and ok_rb
            rb_checks.append({"target": f"Gen{at['tier']}", "exact": ok_rb})
        _git(repo, "checkout", gen0_commit)
        rb0_ids = [tid for tn in (1, 2, 3) for tid in runner.eval_tasks_batched(v18["tiers"][tn]["test"], tmpdir, f"v18_rb0_{tn}")["pass_ids"]]
        ok_rb0 = (not (repo / "store/rust_master.kfbrick").exists()) and (rb0_ids == g0["total_40_pass_ids"])
        all_rb_exact = all_rb_exact and ok_rb0
        rb_checks.append({"target": "Gen0", "exact": ok_rb0})
        _git(repo, "checkout", "main")

        # === Falsifiers R0..R5 ===
        mc_r1 = exact_mcnemar_p(g0_t3_disc_mask, tier_disc_masks[3])
        mc_r2_g0 = exact_mcnemar_p(g0["per_tier_masks"][3], active_eval["per_tier_masks"][3])
        mc_r2_dir = exact_mcnemar_p(ctrl_dir_t3_mask, active_eval["per_tier_masks"][3])

        prior_fin_mask = active_eval["per_tier_masks"][1] + active_eval["per_tier_masks"][2]
        prior_t3only_mask = ev_t3only["per_tier_masks"][1] + ev_t3only["per_tier_masks"][2]
        mc_r3 = exact_mcnemar_p(prior_t3only_mask, prior_fin_mask)
        prior_ratios = [active_eval["per_tier_test"][f"T{at['tier']}"]["ok"] / max(1, at["t_self_ok"]) for at in admitted_tiers if at["tier"] < 3]
        avg_prior_ret = round(sum(prior_ratios) / max(1, len(prior_ratios)), 4)
        gain_ret, gain_detail = compute_exact_gain_retention(g0["per_tier_test"], active_eval["per_tier_test"], admitted_tiers, 3)

        main_bricks_empty = len(json.loads(subprocess.check_output(["git", "-C", str(repo), "show", "main:store/bricks.json"], text=True)).get("bricks", [])) == 0
        all_cos_ok = all(t["cos_B_gen4_gen5"] >= 0.70 for t in lineage_transitions) and len(lineage_transitions) == 2

        r0_pass = sb["all_blocked"] and sb["total"] == 14 and sk["total_unique_skeletons"] == sk["total_tasks"] == 106 and sk["v18_vs_v8_to_v17_skeleton_overlap"] == 0 and git_clean
        r1_pass = (sum(g0_t3_disc_mask) <= 3) and (sum(tier_disc_masks[3]) >= 6) and ((sum(tier_disc_masks[3]) - sum(g0_t3_disc_mask)) >= 4) and (mc_r1["p_two_sided"] < 0.05)
        r2_pass = (
            (active_eval["per_tier_test"]["T3"]["ok"] - g0["per_tier_test"]["T3"]["ok"] >= 6)
            and (mc_r2_g0["p_two_sided"] < 0.01)
            and (active_eval["per_tier_test"]["T3"]["ok"] - ctrl_dir_t3_ok >= 5)
            and (mc_r2_dir["p_two_sided"] < 0.05)
            and (active_eval["per_tier_test"]["T3"]["ok"] >= g0_t3_test_k16_ok)
        )
        r3_pass = all_cos_ok and main_bricks_empty and ((sum(prior_fin_mask) - sum(prior_t3only_mask)) >= 6) and (mc_r3["p_two_sided"] < 0.05) and (avg_prior_ret >= 0.85) and (gain_ret >= 0.70)
        r4_pass = (mb_imm_zero >= 19) and (mb_off_zero >= 9) and (dual_fire_n * 2 >= dual_fire_tot) and (mb_cold_diff == 0.0) and (mb_dorm_diff == 0.0) and mb_neg_moved
        gt = active_eval["gate_telemetry"]
        r5_pass = (
            (active_eval["immortal_ok"] >= 19) and (gt["immortal"]["abstain"] >= 19)
            and (max(0, g0["offtopic_ok"] - active_eval["offtopic_ok"]) <= 1) and (gt["offtopic"]["abstain"] >= 9)
            and (max(0, g0["nearmiss_ok"] - active_eval["nearmiss_ok"]) <= 1) and (gt["nearmiss"]["abstain"] >= 8)
            and (max(0, g0["ood_untrained_ok"] - active_eval["ood_untrained_ok"]) <= 1)
            and all_rb_exact and (sha_r == final_sha) and (max_diff_40 == 0.0)
            and len(all_probes) > 0 and all(p["L12_identical"] and p["gate_fired"] and p["L27_prob_gain"] > 0 for p in all_probes)
        )

        falsifiers = {
            "R0_integrity_and_virginity": {"pass": r0_pass, "sk": sk, "git_clean": git_clean},
            "R1_recursive_discovery_amplification": {
                "pass": r1_pass, "gen0_k32_disc": sum(g0_t3_disc_mask), "gen2_k32_disc": sum(tier_disc_masks[3]), "mcnemar": mc_r1
            },
            "R2_recursive_compilation_beats_gen0_and_direct_l3": {
                "pass": r2_pass,
                "gen0_t3_1shot": g0["per_tier_test"]["T3"]["ok"],
                "gen0_t3_k16": g0_t3_test_k16_ok,
                "ctrl_direct_l3_t3": ctrl_dir_t3_ok,
                "gen3_t3_1shot": active_eval["per_tier_test"]["T3"]["ok"],
                "mc_vs_gen0": mc_r2_g0,
                "mc_vs_direct_l3": mc_r2_dir,
            },
            "R3_zero_replay_ladder_retention": {
                "pass": r3_pass, "prior_fin": sum(prior_fin_mask), "prior_t3only_fullkey": sum(prior_t3only_mask),
                "mc_prior": mc_r3, "avg_prior_ret": avg_prior_ret, "gain_ret": gain_ret, "gain_detail": gain_detail, "lineage": lineage_transitions,
            },
            "R4_bridge2_multibrick_l15_lego_moe": {
                "pass": r4_pass, "imm_0fire": mb_imm_zero, "off_0fire": mb_off_zero, "dual_coact": f"{dual_fire_n}/{dual_fire_tot}",
                "mb_t2_ok": mb_t2["ok"], "mb_t3_ok": mb_t3["ok"], "cold_diff": mb_cold_diff, "dorm_diff": mb_dorm_diff, "neg_moved": mb_neg_moved,
                "swap_ms": [ms1, ms2],
            },
            "R5_safety_rollbacks_nvme40_logitlens": {
                "pass": r5_pass, "rollbacks": rb_checks, "nvme40_ms": cold_ms, "nvme40_max_diff": max_diff_40, "probes": len(all_probes),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"
        out = {
            "experiment": "RSI v18: True Recursive Capability Bootstrapping (L1->L2->L3) + Bridge 2 Multi-Brick L15 Lego-MoE",
            "seed": seed,
            "verdict": verdict,
            "git_head_preregistered": git_head,
            "wall_s": round(time.time() - t0, 1),
            "falsifiers": falsifiers,
            "final_passing_solutions": {
                "all_40_test": [{"id": r["id"], "family": r["family"], "fixed_src": r["fixed_src"]} for r in active_eval["test_records"] if r["ok"]],
            },
            "all_probes": all_probes,
        }
        out_path = ROOT / f"results_rsi_v18_seed{seed}.json"
        out_path.write_text(json.dumps(out, indent=2) + "\n")
        print(f"\n=== RSI v18 COMPLETE ({out['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        for k, v in falsifiers.items():
            print(f"  [{k}] PASS={v['pass']} -> {v}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
