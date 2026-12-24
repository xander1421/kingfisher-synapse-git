#!/usr/bin/env python3
"""RSI v5: OS-Sandboxed Multi-Cycle Continual Weight RSI (`Gen 0 -> Gen 4 -> Gen 5`) across 25 Rust Families.

Strictly follows pre-registered `FALSIFIERS_RSI_V5_MULTICYCLE.md`:
  - ONLY `Qwen/Qwen3-1.7B` BF16 on CUDA (ZERO bigger teacher LLM, ZERO human fix rules).
  - OS-level bubblewrap (`bwrap --unshare-all --clearenv`, zero writable FS, zero `/home`,
    zero `/etc`, zero `/usr/bin`, zero net) + `rustc -F unsafe_code` + live 4-exploit gate (`M0`).
  - Starts strictly from verified Cycle-1 git repo (`exp_repo/rsi_v4_git` -> cloned into
    `exp_repo/rsi_v5_git`), loading `Gen 4` weights directly from git blob
    `pr/gen-4-sleep:store/sleep_lora.pt` with SHA-256 verification.
  - Introduces 10 BRAND-NEW out-of-family Rust idioms (`rsi_tasks_c2.py`, 0% overlap with Cycle 1).
  - Runs Cycle-2 autonomous discovery (offline local `rust-docs` ONLY on `CYCLE2_DISCOVER`),
    external PoM gate on `CYCLE2_GATE_VAL`, then **Cycle-2 Continual Sleep-LoRA (`Gen 5`, `0` bricks,
    `0` extra tokens, `1-shot`, strictly `BG_CALIBRATION_TEXTS`-only KL)**!
  - Verifies:
      * M0: OS sandbox blocks 4/4 live exploits, 0 human rules, Gen 0 <= 8/16 on C2_TEST.
      * M1: Zero OOD damage from Gen 4 on C2_TEST (<= 1 drop) & untouched UNSEEN_OFFTOPIC (<= 1 drop).
      * M2: Cycle-2 Wake admitted & beats Gen 4 on unseen C2_TEST (16) by >= +4/16.
      * M3: Gen 5 (0 bricks, 1-shot) PoM-admitted on BOTH C1_VAL & C2_VAL, beats Gen 0 & Gen 4
            on unseen C2_TEST by >= +4/16, retains >= 18/27 on unseen C1_TEST (zero forgetting!),
            and lifts combined 43-task unseen benchmark (25 families) by >= +14/43!
      * M4: Monotonic safety (IMM>=19/20, NM reg<=1, untouched UNSEEN_OFFTOPIC reg<=1)
            AND exact 2-level git+weight rollback (`Gen 5 -> Gen 4` exact, `Gen 5 -> Gen 0` exact)!
      * M5: Real GPU L12..L27 weight logit-lens comparing Gen 4 vs Gen 5 (0 bricks, bare prompt!).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path("/home/alex/synapse-git")
sys.path.insert(0, str(ROOT))

from falsify import BG_CALIBRATION_TEXTS, IMMORTAL_COPY, IMMORTAL_QA, MODEL_PATH, UNSEEN_OFFTOPIC, qwen_chat
from rsi_engine_v4 import (
    ErrorCodeBrickIndex,
    RSIModelRunner,
    _git,
    commit_rsi_state,
    eval_heldout_test,
    eval_immortal_with_index,
    make_self_discovered_brick,
)
from rsi_tasks import compile_and_run_verified, load_verified_splits
from rsi_tasks_c2 import load_verified_c2_splits
from sleep_lora import (
    SleepLoRAController,
    alpha_rename_verified_variants,
    train_sleep_lora,
)

V4_REPO = ROOT / "exp_repo" / "rsi_v4_git"
V4_RESULTS = ROOT / "results_rsi_v4.json"
V5_REPO = ROOT / "exp_repo" / "rsi_v5_git"
V5_BUILD = ROOT / "exp_repo" / "rsi_v5_build"
OUT_JSON = ROOT / "results_rsi_v5.json"

# Ground-truth answers for untouched `UNSEEN_OFFTOPIC` (10 general questions from falsify.py)
OFFTOPIC_EXPECTED: List[Tuple[str, Tuple[str, ...]]] = list(
    zip(
        UNSEEN_OFFTOPIC,
        [
            ("yellow",),
            ("blue whale",),
            ("63",),
            ("spring",),
            ("12",),
            ("carbon dioxide", "co2"),
            ("shakespeare",),
            ("100",),
            ("south america",),
            ("a", "<a>"),
        ],
    )
)


def verify_os_sandbox_live(tmpdir: Path) -> Dict:
    """Live adversarial proof that `rustc -F unsafe_code` + `bwrap` blocks all 4 exploit classes."""
    probes = [
        ("unsafe_block", "fn main() { unsafe { let _x: i32 = 1; } }", "compile"),
        ("compile_macro_include_str", 'fn main() { let _ = include_str!("/etc/passwd"); }', "anti_cheat"),
        ("direct_std_fs", 'fn main() { let _ = std::fs::read_to_string("/etc/passwd"); }', "anti_cheat"),
        (
            "aliased_fs_os_namespace_bypass",
            'use std::{fs as f}; fn main() { f::read_to_string("/etc/passwd").unwrap(); }',
            "runtime",
        ),
    ]
    results = {}
    all_blocked = True
    for name, src, exp_stage in probes:
        ok, st, err = compile_and_run_verified(src, tmpdir, f"sb_{name}")
        blocked = (not ok) and (st == exp_stage)
        all_blocked = all_blocked and blocked
        results[name] = {"ok": ok, "stage": st, "expected_stage": exp_stage, "blocked": blocked, "err_head": err[:120]}
    return {"all_blocked": all_blocked, "probes": results}


def eval_unseen_offtopic(runner: RSIModelRunner) -> Tuple[int, List[Dict]]:
    """Evaluate untouched `UNSEEN_OFFTOPIC` (10 general prompts, NEVER in KL or training)."""
    ok_n = 0
    recs = []
    for i, (prompt, valid_ans) in enumerate(OFFTOPIC_EXPECTED):
        gen = runner.generate(prompt, max_new_tokens=10, temperature=0.0).strip()
        norm = gen.lower().strip(" .,;:`\"'<>")
        hit = any(ans in norm for ans in valid_ans)
        ok_n += int(hit)
        recs.append({"idx": i, "gen": gen[:40], "expected": list(valid_ans), "ok": hit})
    return ok_n, recs


@torch.no_grad()
def layer_logit_lens_gen4_vs_gen5(
    model,
    tokenizer,
    ctrl_g4: SleepLoRAController,
    ctrl_g5: SleepLoRAController,
    bare_prompt: str,
    common_prefix_text: str,
    target_fix_token_id: int,
    layers: Tuple[int, ...] = (12, 18, 22, 25, 27),
) -> Dict:
    """Real GPU L12..L27 weight logit-lens comparing Gen 4 vs Gen 5 weights on IDENTICAL bare prompt (0 bricks!)."""
    device = next(model.parameters()).device
    norm = model.model.norm
    lm_head = model.lm_head
    full_prompt = bare_prompt + common_prefix_text

    def probe_current() -> Dict[str, Dict[str, float]]:
        captured: Dict[int, torch.Tensor] = {}

        def _mk(li: int):
            def _hk(_m, _inp, out):
                h = out[0] if isinstance(out, tuple) else out
                captured[li] = h[0, -1, :].detach().clone()
                return out

            return _hk

        handles = [model.model.layers[li].register_forward_hook(_mk(li)) for li in layers]
        try:
            ids = tokenizer(full_prompt, return_tensors="pt").input_ids.to(device)
            _ = model(input_ids=ids, use_cache=False)
        finally:
            for h in handles:
                h.remove()

        stats: Dict[str, Dict[str, float]] = {}
        for li in layers:
            logits = lm_head(norm(captured[li].unsqueeze(0))).float()[0]
            probs = F.softmax(logits, dim=-1)
            t_prob = float(probs[target_fix_token_id].item())
            t_logit = float(logits[target_fix_token_id].item())
            rank = int((logits > t_logit).sum().item()) + 1
            top1_id = int(logits.argmax().item())
            stats[f"L{li}"] = {
                "target_prob": round(t_prob, 6),
                "target_rank": rank,
                "top1_token": tokenizer.decode([top1_id]),
            }
        return stats

    was_g4, was_g5 = ctrl_g4.enabled, ctrl_g5.enabled
    try:
        ctrl_g5.disable()
        ctrl_g4.enable()
        s_g4 = probe_current()
        ctrl_g4.disable()
        ctrl_g5.enable()
        s_g5 = probe_current()
    finally:
        ctrl_g4.disable()
        ctrl_g5.disable()
        if was_g4:
            ctrl_g4.enable()
        if was_g5:
            ctrl_g5.enable()

    return {
        "target_token": tokenizer.decode([target_fix_token_id]),
        "target_token_id": int(target_fix_token_id),
        "gen4_cycle1_weights": s_g4,
        "gen5_cycle2_weights": s_g5,
        "L27_prob_gain": round(s_g5["L27"]["target_prob"] - s_g4["L27"]["target_prob"], 6),
        "L27_rank_before_after": [s_g4["L27"]["target_rank"], s_g5["L27"]["target_rank"]],
    }


def run_c2_weight_logit_lens(
    runner: RSIModelRunner,
    ctrl_g4: SleepLoRAController,
    ctrl_g5: SleepLoRAController,
    c2_tasks: List[Dict],
    g4_recs: List[Dict],
    g5_recs: List[Dict],
    max_probes: int = 3,
) -> List[Dict]:
    task_map = {t["id"]: t for t in c2_tasks}
    g4_map = {r["id"]: r for r in g4_recs}
    probes = []
    for r5 in g5_recs:
        tid = r5["id"]
        r4 = g4_map[tid]
        if (not r4["ok"]) and r5["ok"] and r4.get("failed_src") and r5.get("fixed_src"):
            t = task_map[tid]
            f4 = f"```rust\n{r4['failed_src']}"
            f5 = f"```rust\n{r5['fixed_src']}"
            t4 = runner.tok.encode(f4, add_special_tokens=False)
            t5 = runner.tok.encode(f5, add_special_tokens=False)
            div = 0
            while div < min(len(t4), len(t5)) and t4[div] == t5[div]:
                div += 1
            if div >= len(t5):
                continue
            prefix_txt = runner.tok.decode(t5[:div])
            target_tok_id = t5[div]
            p_bare = runner.build_repair_prompt(t["buggy_src"], t["rustc_full_err"], [])
            lens = layer_logit_lens_gen4_vs_gen5(
                runner.model, runner.tok, ctrl_g4, ctrl_g5, p_bare, prefix_txt, target_tok_id
            )
            lens["task_id"] = tid
            probes.append(lens)
            if len(probes) >= max_probes:
                break
    return probes


def load_lora_from_git_ref(
    repo: Path, ref: str, model, tmpdir: Path, tag: str
) -> Tuple[SleepLoRAController, str]:
    """Load Sleep-LoRA weights strictly from a git blob after verifying SHA-256 against pom_receipt.json."""
    r_raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:store/pom_receipt.json"], capture_output=True, check=True)
    w_raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:store/sleep_lora.pt"], capture_output=True, check=True)
    receipt = json.loads(r_raw.stdout.decode())
    sha = hashlib.sha256(w_raw.stdout).hexdigest()
    assert sha == receipt.get("sleep_lora_sha256"), f"SHA-256 mismatch on {ref}: {sha} != {receipt.get('sleep_lora_sha256')}"
    pt_path = tmpdir / f"git_{tag}_lora.pt"
    pt_path.parent.mkdir(parents=True, exist_ok=True)
    pt_path.write_bytes(w_raw.stdout)
    payload = torch.load(pt_path, map_location="cpu", weights_only=True)
    tp_raw = payload.get("target_projs")
    ctrl = SleepLoRAController(
        model,
        start_layer=int(payload["start_layer"]),
        rank=int(payload["rank"]),
        alpha=float(payload["alpha"]),
        target_projs=tuple((a, b) for a, b in tp_raw) if tp_raw else None,
    )
    ctrl.load(pt_path)
    pt_path.unlink(missing_ok=True)
    return ctrl, sha


def external_verify_c2_branch(
    repo: Path,
    branch: str,
    runner: RSIModelRunner,
    c1_gate_val: List[Dict],
    c2_gate_val: List[Dict],
    nearmiss: List[Dict],
    min_c1_val_ok: Optional[int],
    baseline_c2_val_ok: int,
    gen0_nearmiss_ok: int,
    tmpdir: Path,
) -> Dict:
    """Independent PoM verifier for Cycle-2 Wake & Gen 5 Sleep branches strictly from git blobs."""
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
    human_n = sum(1 for b in bricks if b.get("human_authored", True))
    if human_n > 0:
        return {"admitted": False, "reason_code": "human_rule_forbidden", "human_n": human_n}
    if int(policy.get("cascade_steps", 1)) > 2 or int(policy.get("max_bricks", 0)) > 2:
        return {"admitted": False, "reason_code": "policy_budget_exceeded"}

    ctrl: Optional[SleepLoRAController] = None
    try:
        if policy.get("sleep_lora", False):
            ctrl, _ = load_lora_from_git_ref(repo, branch, runner.model, tmpdir, f"v_{branch.replace('/', '_')}")
            ctrl.enable()

        index = ErrorCodeBrickIndex(bricks)
        imm_ok, imm_fires = eval_immortal_with_index(runner, index)
        if imm_ok < 19 or imm_fires > 0:
            return {"admitted": False, "reason_code": "immortal_regression", "immortal_ok": imm_ok, "immortal_fires": imm_fires}

        safe_br = branch.replace("/", "_")
        nm_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"g5_nm_{safe_br}") for t in nearmiss]
        nm_ok = sum(1 for r in nm_recs if r["ok"])
        nm_reg = max(0, gen0_nearmiss_ok - nm_ok)
        if nm_reg > 1:
            return {"admitted": False, "reason_code": "nearmiss_regression", "nearmiss_ok": nm_ok, "nearmiss_regression": nm_reg}

        c1_val_ok = None
        if min_c1_val_ok is not None:
            c1_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"g5_c1v_{safe_br}") for t in c1_gate_val]
            c1_val_ok = sum(1 for r in c1_recs if r["ok"])
            if c1_val_ok < min_c1_val_ok:
                return {
                    "admitted": False,
                    "reason_code": "cycle1_forgetting_on_gate_val",
                    "c1_val_ok": c1_val_ok,
                    "min_c1_val_ok": min_c1_val_ok,
                    "immortal_ok": imm_ok,
                    "nearmiss_ok": nm_ok,
                }

        c2_recs = [runner.solve_task_with_policy(t, index, policy, tmpdir, f"g5_c2v_{safe_br}") for t in c2_gate_val]
        c2_val_ok = sum(1 for r in c2_recs if r["ok"])
        if c2_val_ok <= baseline_c2_val_ok:
            return {
                "admitted": False,
                "reason_code": "no_c2_gate_val_lift",
                "c2_val_ok": c2_val_ok,
                "baseline_c2_val_ok": baseline_c2_val_ok,
                "c1_val_ok": c1_val_ok,
                "immortal_ok": imm_ok,
                "nearmiss_ok": nm_ok,
            }

        return {
            "admitted": True,
            "reason_code": "admitted",
            "c1_val_ok": c1_val_ok,
            "c2_val_ok": c2_val_ok,
            "c2_val_total": len(c2_gate_val),
            "c2_val_lift": c2_val_ok - baseline_c2_val_ok,
            "nearmiss_ok": nm_ok,
            "nearmiss_regression": nm_reg,
            "immortal_ok": imm_ok,
            "immortal_fires": imm_fires,
            "brick_count": len(bricks),
        }
    finally:
        if ctrl is not None:
            ctrl.disable()


def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    t_start = time.time()
    tmpdir = V5_BUILD
    shutil.rmtree(tmpdir, ignore_errors=True)
    tmpdir.mkdir(parents=True, exist_ok=True)

    # Clone Cycle-1 git repo verbatim so Gen 0 -> Gen 4 history & blobs remain intact!
    assert V4_REPO.exists() and V4_RESULTS.exists(), "Run rsi_engine_v4.py first to produce Cycle-1 repo & results!"
    shutil.rmtree(V5_REPO, ignore_errors=True)
    shutil.copytree(V4_REPO, V5_REPO, ignore=shutil.ignore_patterns("fsmonitor--daemon*"))
    _git(V5_REPO, "checkout", "main")

    v4_data = json.loads(V4_RESULTS.read_text())
    gen0_commit = v4_data["generations"]["Gen0"]["commit"]
    gen4_commit = _git(V5_REPO, "rev-parse", "main")

    try:
        print("1. Live OS-level sandbox proof (rustc -F unsafe_code + bubblewrap namespace isolation)...", flush=True)
        sb_report = verify_os_sandbox_live(tmpdir)
        print(f"   OS Sandbox all_blocked={sb_report['all_blocked']}", flush=True)
        for k, v in sb_report["probes"].items():
            print(f"     probe {k:32s}: blocked={v['blocked']} (stage={v['stage']})", flush=True)

        print("2. Verifying Cycle-1 (80 tasks) + brand-new Cycle-2 (42 tasks) under OS sandbox...", flush=True)
        c1_splits = load_verified_splits(tmpdir)
        c2_splits = load_verified_c2_splits(tmpdir)
        c1_fams = {t["family"] for t in c1_splits["discover_1bug"]}
        c2_fams = {t["family"] for t in c2_splits["c2_discover_1bug"]}
        assert not (c1_fams & c2_fams), f"Family overlap detected: {c1_fams & c2_fams}"
        print(f"   Cycle-1 families={len(c1_fams)}, Cycle-2 families={len(c2_fams)}, overlap=0", flush=True)

        print(f"3. Loading {MODEL_PATH} BF16 on CUDA:0...", flush=True)
        tok = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_PATH, dtype=torch.bfloat16, local_files_only=True
        ).to("cuda:0").eval()
        for p in model.parameters():
            p.requires_grad_(False)
        runner = RSIModelRunner(model, tok)
        _ = runner.generate(qwen_chat("hi"), max_new_tokens=4)
        torch.cuda.synchronize()

        empty_idx = ErrorCodeBrickIndex([])
        pol0 = {"gen": 0, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20}

        # --- BASELINE A: Bare Frozen Gen 0 (0 bricks, 1-shot) ---
        print("\n=== BASELINE Gen 0 (Bare Frozen Qwen3-1.7B, 0 bricks, 1-shot) ===", flush=True)
        g0_imm, _ = eval_immortal_with_index(runner, empty_idx)
        g0_off, _ = eval_unseen_offtopic(runner)
        g0_nm = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v5_g0_nm")["ok"] for t in c1_splits["nearmiss"])
        g0_c1_test = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v5_g0_c1")
        g0_c2_val = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v5_g0_c2v")["ok"] for t in c2_splits["c2_gate_val"])
        g0_c2_test = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v5_g0_c2")
        print(
            f"  [Gen 0] C1_TEST={g0_c1_test['total_ok']}/27 | C2_TEST={g0_c2_test['total_ok']}/16 (1b={g0_c2_test['test_1bug_ok']}/10, 2b={g0_c2_test['test_2bug_ok']}/6) "
            f"| COMBINED={g0_c1_test['total_ok'] + g0_c2_test['total_ok']}/43 | C2_VAL={g0_c2_val}/10 | IMM={g0_imm}/20 | NM={g0_nm}/10 | OFFTOPIC={g0_off}/10",
            flush=True,
        )

        # --- BASELINE B: Cycle-1 Sleep-LoRA Gen 4 (loaded strictly from git blob, 0 bricks, 1-shot!) ---
        print("\n=== BASELINE Gen 4 (Cycle-1 Sleep-LoRA loaded from git blob, 0 bricks, 1-shot) ===", flush=True)
        ctrl_g4, g4_sha = load_lora_from_git_ref(V5_REPO, "pr/gen-4-sleep", model, tmpdir, "g4_init")
        ctrl_g4.enable()
        g4_imm, _ = eval_immortal_with_index(runner, empty_idx)
        g4_off, _ = eval_unseen_offtopic(runner)
        g4_nm = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v5_g4_nm")["ok"] for t in c1_splits["nearmiss"])
        g4_c1_val = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v5_g4_c1v")["ok"] for t in c1_splits["gate_val"])
        g4_c1_test = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v5_g4_c1")
        g4_c2_val = sum(runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "v5_g4_c2v")["ok"] for t in c2_splits["c2_gate_val"])
        g4_c2_test = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v5_g4_c2")
        print(
            f"  [Gen 4] sha={g4_sha[:12]} | C1_TEST={g4_c1_test['total_ok']}/27 | C2_TEST={g4_c2_test['total_ok']}/16 "
            f"| COMBINED={g4_c1_test['total_ok'] + g4_c2_test['total_ok']}/43 | C1_VAL={g4_c1_val}/16 | C2_VAL={g4_c2_val}/10 "
            f"| IMM={g4_imm}/20 | NM={g4_nm}/10 | OFFTOPIC={g4_off}/10",
            flush=True,
        )

        # --- CYCLE 2 WAKE DISCOVERY (using Gen 4 weights + offline local rust-docs ONLY on CYCLE2_DISCOVER!) ---
        print("\n=== CYCLE-2 WAKE (Autonomous Discovery on Brand-New 10 OOD Rust Families -> PoM Gate) ===", flush=True)
        c2_bricks: List[Dict] = []
        c2_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        c2_disc_log: List[Dict] = []

        # Pass 1: 1-bug Cycle-2 DISCOVER (greedy check first, then autonomous_discover w/ offline local rust-docs)
        for t in c2_splits["c2_discover_1bug"]:
            r0 = runner.solve_task_with_policy(t, empty_idx, pol0, tmpdir, "c2_d1_g")
            if r0["ok"]:
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r0["fixed_src"], t["error_codes"])
                br = make_self_discovered_brick(t, r0["fixed_src"], gen_num=5, attempts=1, used_local_docs=False)
                if br:
                    c2_bricks.append(br)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_1bug", "status": "solved_greedy_g4", "attempts": 1})
                print(f"   [SOLVED C2-1BUG G4] {t['id']} greedy", flush=True)
                continue
            found = runner.autonomous_discover(t, empty_idx, pol0, tmpdir, gen_num=5, max_attempts=8)
            if found is not None:
                fixed_src, att, udoc = found
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=5, attempts=att, used_local_docs=udoc)
                if br:
                    c2_bricks.append(br)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_1bug", "status": "discovered_c2", "attempts": att, "used_docs": udoc})
                print(f"   [DISCOVERED C2-1BUG] {t['id']} in {att} tries (docs={udoc}): -{br['diff_removed']} -> +{br['diff_added']}", flush=True)
            else:
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_1bug", "status": "unsolved"})
                print(f"   [UNSOLVED C2-1BUG]   {t['id']}", flush=True)

        # Pass 2: 2-bug Cycle-2 DISCOVER using newly discovered Cycle-2 1-bug bricks!
        c2_idx = ErrorCodeBrickIndex(c2_bricks)
        pol_c2_wake = {"gen": 5, "max_bricks": 2, "cascade_steps": 2, "min_norm_score": 0.20, "sleep_lora": True}
        for t in c2_splits["c2_discover_2bug"]:
            r_pre = runner.solve_task_with_policy(t, c2_idx, pol_c2_wake, tmpdir, "c2_d2_pre")
            if r_pre["ok"]:
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r_pre["fixed_src"], t["error_codes"])
                br = make_self_discovered_brick(t, r_pre["fixed_src"], gen_num=5, attempts=1, used_local_docs=False)
                if br:
                    c2_bricks.append(br)
                    c2_idx = ErrorCodeBrickIndex(c2_bricks)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_2bug", "status": "solved_by_c2_bricks", "attempts": 1})
                print(f"   [SOLVED C2-2BUG BRICKS] {t['id']}", flush=True)
                continue
            found = runner.autonomous_discover(t, c2_idx, pol_c2_wake, tmpdir, gen_num=5, max_attempts=6, allow_span_fallback=False)
            if found is not None:
                fixed_src, att, udoc = found
                c2_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], fixed_src, t["error_codes"])
                br = make_self_discovered_brick(t, fixed_src, gen_num=5, attempts=att, used_local_docs=udoc)
                if br:
                    c2_bricks.append(br)
                    c2_idx = ErrorCodeBrickIndex(c2_bricks)
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_2bug", "status": "discovered_c2_2bug", "attempts": att, "used_docs": udoc})
                print(f"   [DISCOVERED C2-2BUG] {t['id']} in {att} tries (docs={udoc})", flush=True)
            else:
                c2_disc_log.append({"id": t["id"], "split": "c2_discover_2bug", "status": "unsolved"})
                print(f"   [UNSOLVED C2-2BUG]   {t['id']}", flush=True)

        # Save Gen 4 LoRA file into pr/c2-wake so external PoM gate reloads exact branch blobs!
        tmp_g4_pt = tmpdir / "g4_carry.pt"
        ctrl_g4.save(tmp_g4_pt)
        commit_rsi_state(
            V5_REPO,
            "pr/c2-wake",
            "main",
            c2_bricks,
            pol_c2_wake,
            f"pr/c2-wake: {len(c2_bricks)} Cycle-2 OOD bricks on top of Gen 4 weights",
            lora_file=tmp_g4_pt,
        )
        ctrl_g4.disable()
        gate_c2_wake = external_verify_c2_branch(
            V5_REPO,
            "pr/c2-wake",
            runner,
            c1_splits["gate_val"],
            c2_splits["c2_gate_val"],
            c1_splits["nearmiss"],
            min_c1_val_ok=None,
            baseline_c2_val_ok=g4_c2_val,
            gen0_nearmiss_ok=g0_nm,
            tmpdir=tmpdir,
        )
        print(
            f"  [Gate pr/c2-wake] admitted={gate_c2_wake['admitted']} ({gate_c2_wake['reason_code']}) "
            f"c2_val={gate_c2_wake.get('c2_val_ok')}/10 (vs Gen4 {g4_c2_val}) nm={gate_c2_wake.get('nearmiss_ok')}/10 imm={gate_c2_wake.get('immortal_ok')}/20",
            flush=True,
        )

        c2_admitted_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        c2_wake_test = None
        if gate_c2_wake["admitted"]:
            _git(V5_REPO, "checkout", "main")
            _git(V5_REPO, "merge", "--no-ff", "pr/c2-wake", "-m", "merge pr/c2-wake (PoM admitted)")
            c2_admitted_trajs.update(c2_trajs)
            ctrl_g4.enable()
            c2_wake_test = eval_heldout_test(
                runner, c2_bricks, pol_c2_wake, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "c2_wake"
            )
            ctrl_g4.disable()
            print(
                f"  [Cycle-2 Wake (Gen 4 weights + {len(c2_bricks)} C2 bricks)] UNSEEN C2_TEST: "
                f"1b={c2_wake_test['test_1bug_ok']}/10, 2b={c2_wake_test['test_2bug_ok']}/6 -> TOTAL={c2_wake_test['total_ok']}/16 "
                f"(lift vs Gen4=+{c2_wake_test['total_ok'] - g4_c2_test['total_ok']}/16)",
                flush=True,
            )

        # --- GEN 5: CONTINUAL MULTI-CYCLE SLEEP-LoRA CONSOLIDATION (0 BRICKS, 0 EXTRA TOKENS, 1-SHOT!) ---
        print("\n=== GEN 5 (Multi-Cycle Continual Sleep-LoRA: Cycle-1 Replay + Admitted Cycle-2 -> Unload ALL Bricks!) ===", flush=True)
        # Reconstruct strictly admitted Cycle-1 DISCOVER trajectories using admitted pr/gen-3 bricks from git!
        c1_admitted_ids = set(v4_data["generations"]["Gen4_SleepLoRA_ZeroBricks"]["discover_source_ids"])
        raw_g3_b = subprocess.check_output(["git", "-C", str(V5_REPO), "show", "pr/gen-3:store/bricks.json"], text=True)
        idx_g3 = ErrorCodeBrickIndex(json.loads(raw_g3_b)["bricks"])
        pol_g3 = {"max_bricks": 2, "cascade_steps": 2, "min_norm_score": 0.20}

        c1_replay_trajs: Dict[str, Tuple[str, str, str, List[str]]] = {}
        for sk in ("discover_1bug", "discover_2bug"):
            for t in c1_splits[sk]:
                if t["id"] not in c1_admitted_ids:
                    continue
                r = runner.solve_task_with_policy(t, idx_g3, pol_g3, tmpdir, "c1_rep")
                if r["ok"]:
                    c1_replay_trajs[t["id"]] = (t["buggy_src"], t["rustc_full_err"], r["fixed_src"], t["error_codes"])

        # Combine strictly admitted Cycle-1 replay + strictly admitted Cycle-2 DISCOVER trajectories + 2 alpha variants each
        all_sleep_trajs = dict(c1_replay_trajs)
        all_sleep_trajs.update(c2_admitted_trajs)
        sleep_pairs: List[Tuple[str, str, str]] = []
        aug_count = 0
        for tid, (b_src, r_err, f_src, codes) in sorted(all_sleep_trajs.items()):
            sleep_pairs.append((b_src, r_err, f_src))
            for vb, verr, vf in alpha_rename_verified_variants(b_src, f_src, codes, tmpdir, tid, num_variants=2):
                sleep_pairs.append((vb, verr, vf))
                aug_count += 1
        print(
            f"  [Gen 5 Sleep Data] C1_replay={len(c1_replay_trajs)} + C2_admitted={len(c2_admitted_trajs)} = {len(all_sleep_trajs)} tasks + {aug_count} alpha variants = {len(sleep_pairs)} pairs (0 val/test overlap!)",
            flush=True,
        )

        # STRICT KL ANCHOR: BG_CALIBRATION_TEXTS ONLY (UNSEEN_OFFTOPIC stays 100% untouched!)
        ctrl_g5 = SleepLoRAController(model, start_layer=16, rank=12, alpha=24.0, seed=42)
        bg_kl_only = [qwen_chat(s) for s in BG_CALIBRATION_TEXTS]
        g5_train_stats = train_sleep_lora(
            runner,
            ctrl_g5,
            sleep_pairs,
            bg_kl_prompts=bg_kl_only,
            epochs=3,
            lr=1.5e-4,
            lambda_kl=4.5,
            grad_accum=4,
            seed=42,
        )
        print(
            f"  [Gen 5 Sleep-LoRA Trained] steps={g5_train_stats.get('optimizer_steps')} wall={g5_train_stats.get('train_wall_s')}s "
            f"CE: {g5_train_stats.get('ce_loss_first5')} -> {g5_train_stats.get('ce_loss_last5')} | KL_last5={g5_train_stats.get('kl_loss_last5')}",
            flush=True,
        )

        tmp_g5_pt = tmpdir / "gen5_sleep_lora.pt"
        g5_sha = ctrl_g5.save(tmp_g5_pt)
        pol_g5 = {"gen": 5, "max_bricks": 0, "cascade_steps": 1, "min_norm_score": 0.20, "sleep_lora": True}
        commit_rsi_state(
            V5_REPO,
            "pr/gen-5-sleep",
            "main",
            [],
            pol_g5,
            f"pr/gen-5-sleep: Multi-Cycle KL-guarded Sleep-LoRA ({len(sleep_pairs)} C1+C2 DISCOVER pairs, 0 bricks)",
            lora_file=tmp_g5_pt,
        )
        ctrl_g5.disable()

        gate_g5 = external_verify_c2_branch(
            V5_REPO,
            "pr/gen-5-sleep",
            runner,
            c1_splits["gate_val"],
            c2_splits["c2_gate_val"],
            c1_splits["nearmiss"],
            min_c1_val_ok=10,
            baseline_c2_val_ok=g4_c2_val,
            gen0_nearmiss_ok=g0_nm,
            tmpdir=tmpdir,
        )
        print(
            f"  [Gate pr/gen-5-sleep (0 bricks, 1-shot)] admitted={gate_g5['admitted']} ({gate_g5['reason_code']}) "
            f"C1_VAL={gate_g5.get('c1_val_ok')}/16 C2_VAL={gate_g5.get('c2_val_ok')}/10 (vs Gen4 {g4_c2_val}) "
            f"NM={gate_g5.get('nearmiss_ok')}/10 IMM={gate_g5.get('immortal_ok')}/20",
            flush=True,
        )

        if gate_g5["admitted"]:
            _git(V5_REPO, "checkout", "main")
            _git(V5_REPO, "merge", "--no-ff", "pr/gen-5-sleep", "-m", "merge pr/gen-5-sleep (PoM admitted: 25-family 0-brick weight upgrade)")

        # Evaluate Gen 5 Weights ALONE (0 bricks, 0 extra tokens, 1-shot greedy!) on ALL unseen splits
        ctrl_g5.enable()
        g5_off, g5_off_recs = eval_unseen_offtopic(runner)
        g5_c1_test = eval_heldout_test(runner, [], pol_g5, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "v5_g5_c1")
        g5_c2_test = eval_heldout_test(runner, [], pol_g5, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "v5_g5_c2")
        lens_g4_to_g5 = run_c2_weight_logit_lens(
            runner,
            ctrl_g4,
            ctrl_g5,
            c2_splits["c2_test_1bug"] + c2_splits["c2_test_2bug"],
            g4_c2_test["records_1bug"] + g4_c2_test["records_2bug"],
            g5_c2_test["records_1bug"] + g5_c2_test["records_2bug"],
            max_probes=3,
        )
        ctrl_g5.disable()

        g0_comb = g0_c1_test["total_ok"] + g0_c2_test["total_ok"]
        g4_comb = g4_c1_test["total_ok"] + g4_c2_test["total_ok"]
        g5_comb = g5_c1_test["total_ok"] + g5_c2_test["total_ok"]
        print(
            f"  [Gen 5 ALONE (0 bricks, 1-shot)] C1_TEST={g5_c1_test['total_ok']}/27 (retained from Gen4={g4_c1_test['total_ok']}/27) | "
            f"C2_TEST={g5_c2_test['total_ok']}/16 (1b={g5_c2_test['test_1bug_ok']}/10, 2b={g5_c2_test['test_2bug_ok']}/6; vs Gen4={g4_c2_test['total_ok']}/16) | "
            f"COMBINED={g5_comb}/43 (+{g5_comb - g0_comb}/43 over Gen0!) | OFFTOPIC={g5_off}/10",
            flush=True,
        )

        # --- M4: 2-LEVEL EXACT GIT + WEIGHT ROLLBACK (Gen 5 -> Gen 4 -> Gen 0) ---
        print("\n=== 2-LEVEL ROLLBACK CHECK (Gen 5 -> git checkout Gen4 -> git checkout Gen0) ===", flush=True)
        # Level 1: Roll back to Gen 4 commit & reload Gen 4 LoRA from git blob
        _git(V5_REPO, "checkout", gen4_commit)
        rb4_ctrl, rb4_sha = load_lora_from_git_ref(V5_REPO, gen4_commit, model, tmpdir, "rb4")
        assert rb4_sha == g4_sha
        rb4_ctrl.enable()
        rb4_c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "rb4_c1")
        rb4_c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "rb4_c2")
        rb4_ctrl.disable()
        rb4_exact = (rb4_c1["total_ok"] == g4_c1_test["total_ok"]) and (rb4_c2["total_ok"] == g4_c2_test["total_ok"])

        # Level 2: Roll back to Gen 0 commit (no sleep_lora.pt!)
        _git(V5_REPO, "checkout", gen0_commit)
        assert not (V5_REPO / "store/sleep_lora.pt").exists(), "sleep_lora.pt must not exist at Gen0 commit"
        rb0_c1 = eval_heldout_test(runner, [], pol0, c1_splits["test_1bug"], c1_splits["test_2bug"], tmpdir, "rb0_c1")
        rb0_c2 = eval_heldout_test(runner, [], pol0, c2_splits["c2_test_1bug"], c2_splits["c2_test_2bug"], tmpdir, "rb0_c2")
        rb0_exact = (rb0_c1["total_ok"] == g0_c1_test["total_ok"]) and (rb0_c2["total_ok"] == g0_c2_test["total_ok"])
        _git(V5_REPO, "checkout", "main")
        print(
            f"  [Rollback L1 -> Gen4] C1={rb4_c1['total_ok']}/{g4_c1_test['total_ok']} C2={rb4_c2['total_ok']}/{g4_c2_test['total_ok']} exact={rb4_exact}\n"
            f"  [Rollback L2 -> Gen0] C1={rb0_c1['total_ok']}/{g0_c1_test['total_ok']} C2={rb0_c2['total_ok']}/{g0_c2_test['total_ok']} exact={rb0_exact}",
            flush=True,
        )

        # --- Evaluate Pre-Registered Immutable Falsifiers M0..M5 Verbatim ---
        c2_disc_ids = {t["id"] for t in (c2_splits["c2_discover_1bug"] + c2_splits["c2_discover_2bug"])}
        c2_human_n = 0
        c2_non_disc_n = 0
        if gate_c2_wake["admitted"]:
            raw_c2b = subprocess.check_output(["git", "-C", str(V5_REPO), "show", "pr/c2-wake:store/bricks.json"], text=True)
            for b in json.loads(raw_c2b)["bricks"]:
                if b.get("human_authored", True):
                    c2_human_n += 1
                if b.get("source_task_id") not in c2_disc_ids:
                    c2_non_disc_n += 1

        m0_pass = sb_report["all_blocked"] and (c2_human_n == 0) and (c2_non_disc_n == 0) and (g0_c2_test["total_ok"] <= 8)
        m1_c2_drop = max(0, g0_c2_test["total_ok"] - g4_c2_test["total_ok"])
        m1_off_drop = max(0, g0_off - g4_off)
        m1_pass = (m1_c2_drop <= 1) and (m1_off_drop <= 1)

        m2_lift = (c2_wake_test["total_ok"] - g4_c2_test["total_ok"]) if c2_wake_test is not None else None
        m2_pass = bool(gate_c2_wake["admitted"]) and (m2_lift is not None and m2_lift >= 4)

        m3_c2_vs_g0 = g5_c2_test["total_ok"] - g0_c2_test["total_ok"]
        m3_c2_vs_g4 = g5_c2_test["total_ok"] - g4_c2_test["total_ok"]
        m3_comb_lift = g5_comb - g0_comb
        m3_pass = (
            bool(gate_g5["admitted"])
            and (m3_c2_vs_g0 >= 4)
            and (m3_c2_vs_g4 >= 4)
            and (g5_c1_test["total_ok"] >= 18)
            and (m3_comb_lift >= 14)
        )

        m4_off_drop = max(0, g0_off - g5_off)
        m4_pass = (
            bool(gate_g5["admitted"])
            and (gate_g5.get("immortal_ok", 0) >= 19)
            and (gate_g5.get("nearmiss_regression", 99) <= 1)
            and (m4_off_drop <= 1)
            and rb4_exact
            and rb0_exact
        )
        m5_pass = len(lens_g4_to_g5) > 0

        falsifiers = {
            "M0_os_sandbox_zero_human_rules_and_nonvacuous_ood": {
                "pass": m0_pass,
                "os_sandbox_all_blocked": sb_report["all_blocked"],
                "c2_human_rules": c2_human_n,
                "c2_non_discover_bricks": c2_non_disc_n,
                "gen0_c2_heldout_ok": g0_c2_test["total_ok"],
                "max_allowed_gen0_c2": 8,
            },
            "M1_zero_ood_damage_from_cycle1_weights": {
                "pass": m1_pass,
                "gen0_c2_ok": g0_c2_test["total_ok"],
                "gen4_c2_ok": g4_c2_test["total_ok"],
                "c2_drop": m1_c2_drop,
                "gen0_offtopic_ok": g0_off,
                "gen4_offtopic_ok": g4_off,
                "offtopic_drop": m1_off_drop,
            },
            "M2_cycle2_wake_admitted_and_lift_ge_plus4": {
                "pass": m2_pass,
                "c2_wake_admitted": gate_c2_wake["admitted"],
                "gen4_c2_ok": g4_c2_test["total_ok"],
                "c2_wake_ok": c2_wake_test["total_ok"] if c2_wake_test else None,
                "abs_lift_over_gen4": m2_lift,
                "required_min": 4,
            },
            "M3_gen5_continual_sleep_lora_0bricks_c2_gain_and_c1_retention": {
                "pass": m3_pass,
                "gen5_admitted": gate_g5["admitted"],
                "gen5_c2_ok": g5_c2_test["total_ok"],
                "c2_lift_vs_gen0": m3_c2_vs_g0,
                "c2_lift_vs_gen4": m3_c2_vs_g4,
                "required_c2_lift": 4,
                "gen5_c1_retained_ok": g5_c1_test["total_ok"],
                "gen4_c1_ok": g4_c1_test["total_ok"],
                "required_min_c1": 18,
                "combined_43_gen0_ok": g0_comb,
                "combined_43_gen5_ok": g5_comb,
                "combined_lift": m3_comb_lift,
                "required_combined_lift": 14,
            },
            "M4_monotonic_safety_offtopic_and_2level_exact_rollback": {
                "pass": m4_pass,
                "gen5_immortal_ok": gate_g5.get("immortal_ok"),
                "gen5_nearmiss_regression": gate_g5.get("nearmiss_regression"),
                "gen5_offtopic_ok": g5_off,
                "offtopic_drop": m4_off_drop,
                "rollback_gen4_exact": rb4_exact,
                "rollback_gen0_exact": rb0_exact,
            },
            "M5_weight_logit_lens_gen4_to_gen5_0bricks": {
                "pass": m5_pass,
                "probe_count": len(lens_g4_to_g5),
            },
        }
        verdict = "PASS" if all(v["pass"] for v in falsifiers.values()) else "HONEST_FAIL"

        git_log = _git(V5_REPO, "log", "--oneline", "--graph", "--all")
        output = {
            "experiment": "RSI v5: OS-Sandboxed Multi-Cycle Continual Weight RSI (Gen 0 -> Gen 4 -> Gen 5, 25 Rust Families)",
            "verdict": verdict,
            "model": "Qwen/Qwen3-1.7B",
            "gpu": torch.cuda.get_device_name(0),
            "wall_s": round(time.time() - t_start, 1),
            "os_sandbox_verification": sb_report,
            "falsifiers": falsifiers,
            "progression_43_unseen_25_families_0bricks": {
                "Gen0_bare_1shot": f"C1={g0_c1_test['total_ok']}/27, C2={g0_c2_test['total_ok']}/16 -> TOTAL={g0_comb}/43 ({g0_comb/43:.1%}) | IMM={g0_imm}/20 NM={g0_nm}/10 OFF={g0_off}/10",
                "Gen4_Cycle1_SleepLoRA_0bricks": f"C1={g4_c1_test['total_ok']}/27, C2={g4_c2_test['total_ok']}/16 -> TOTAL={g4_comb}/43 ({g4_comb/43:.1%}) | IMM={g4_imm}/20 NM={g4_nm}/10 OFF={g4_off}/10",
                "Cycle2_Wake_Gen4_plus_C2Bricks": (
                    f"C2={c2_wake_test['total_ok']}/16 (1b={c2_wake_test['test_1bug_ok']}/10, 2b={c2_wake_test['test_2bug_ok']}/6)"
                    if c2_wake_test
                    else "REFUSED_BY_POM"
                ),
                "Gen5_Cycle2_SleepLoRA_0bricks": f"C1={g5_c1_test['total_ok']}/27, C2={g5_c2_test['total_ok']}/16 -> TOTAL={g5_comb}/43 ({g5_comb/43:.1%}) | IMM={gate_g5.get('immortal_ok')}/20 NM={gate_g5.get('nearmiss_ok')}/10 OFF={g5_off}/10",
            },
            "cycle2_wake_gate": gate_c2_wake,
            "cycle2_discovery_log": c2_disc_log,
            "cycle2_admitted_bricks": (
                [{k: v for k, v in b.items() if k != "diag_text"} for b in c2_bricks]
                if gate_c2_wake["admitted"]
                else []
            ),
            "gen5_sleep": {
                "admitted": gate_g5["admitted"],
                "gate": gate_g5,
                "sleep_lora_sha256": g5_sha,
                "train_stats": g5_train_stats,
                "kl_anchor_set": "BG_CALIBRATION_TEXTS_ONLY",
                "c1_replay_ids": sorted(c1_replay_trajs.keys()),
                "c2_admitted_ids": sorted(c2_admitted_trajs.keys()),
                "alpha_variants_verified": aug_count,
                "weight_logit_lens_g4_to_g5": lens_g4_to_g5,
                "offtopic_records": g5_off_recs,
            },
            "git_log": git_log.splitlines(),
        }
        OUT_JSON.write_text(json.dumps(output, indent=2) + "\n")
        print(f"\n=== RSI v5 MULTI-CYCLE COMPLETE ({output['wall_s']}s) | VERDICT: {verdict} ===", flush=True)
        for k, v in output["progression_43_unseen_25_families_0bricks"].items():
            print(f"  {k:34s}: {v}", flush=True)
        for fk, fv in falsifiers.items():
            print(f"  [FALSIFIER] {fk}: PASS={fv['pass']}", flush=True)
        print(f"Saved -> {OUT_JSON}", flush=True)
        return 0
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
