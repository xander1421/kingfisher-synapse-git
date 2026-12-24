"""Reversible KL-Guarded Sleep-LoRA Weight Consolidation (`sleep_lora.py`).

Consolidates autonomously discovered, compiler-verified `DISCOVER` Rust fixes
directly into reversible rank-16 LoRA hooks on upper layers (`layers[14..28]`)
of `Qwen/Qwen3-1.7B` — so the small 1.7B base weights themselves permanently
improve at `0` bricks, `0` extra prompt tokens, `1-shot greedy`, while base
weights `W_0` stay bit-exact untouched for 1-microsecond rollback!

Strict invariants:
  - Training pairs come STRICTLY from verified `DISCOVER` solutions.
  - KL-divergence anchor uses ONLY generic `BG_CALIBRATION_TEXTS` (ZERO overlap
    with `IMMORTAL`, `GATE_VAL`, `NEARMISS`, or `HELD_OUT_TEST`).
  - Mechanical alpha-renaming re-verifies every variant through real `/usr/bin/rustc`
    + native execution before entering Sleep training.
"""
from __future__ import annotations

import hashlib
import math
import random
import re
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from rsi_tasks import compile_and_run_verified, extract_error_codes

RUST_KEEP_IDENTS = {
    "main", "new", "default", "from", "into", "clone", "copy", "fmt", "eq", "ne",
    "cmp", "partial_cmp", "hash", "drop", "deref", "deref_mut", "as_ref", "as_mut",
    "len", "is_empty", "push", "pop", "get", "set", "take", "replace", "swap",
    "iter", "into_iter", "next", "collect", "map", "filter", "unwrap", "expect",
    "ok", "err", "some", "none", "pin", "as_deref", "split_at_mut", "from_ref",
    "borrow", "to_owned", "to_string", "to_str", "as_str", "as_bytes", "chars",
    "String", "Vec", "Box", "Option", "Result", "Pin", "Cell", "RefCell", "Cow",
    "Path", "PathBuf", "PhantomData", "PhantomPinned", "BTreeMap", "HashMap",
    "Send", "Sync", "Sized", "Unpin", "Copy", "Clone", "Debug", "Default",
    "PartialEq", "Eq", "Ord", "PartialOrd", "Display", "Drop", "Iterator",
    "Fn", "FnMut", "FnOnce", "Self", "Some", "None", "Ok", "Err",
}

SYNTH_TYPES = [
    ["AlphaNode", "BetaRec", "GammaBox", "DeltaObj"],
    ["ItemSpec", "CoreUnit", "NodeSlot", "DataWrap"],
    ["RecEntry", "ValFrame", "CellUnit", "TagStore"],
]
SYNTH_FNS = [
    ["proc_a", "proc_b", "calc_x", "make_y", "run_z"],
    ["op_one", "op_two", "eval_m", "step_n", "read_k"],
    ["exec_p", "exec_q", "comp_r", "init_s", "work_t"],
]


def alpha_rename_verified_variants(
    buggy_src: str,
    fixed_src: str,
    orig_codes: List[str],
    tmpdir: Path,
    task_id: str,
    num_variants: int = 2,
) -> List[Tuple[str, str, str]]:
    """Generate compiler-verified alpha-renamed `(buggy, rustc_err, fixed)` variants strictly from one DISCOVER pair."""
    # Find user-defined types & functions declared in `buggy_src`
    type_decls = [
        m.group(2)
        for m in re.finditer(r"\b(struct|enum|trait)\s+([A-Z][A-Za-z0-9_]*)\b", buggy_src)
        if m.group(2) not in RUST_KEEP_IDENTS
    ]
    fn_decls = [
        m.group(1)
        for m in re.finditer(r"\bfn\s+([a-z_][a-zA-Z0-9_]*)\b", buggy_src)
        if m.group(1) not in RUST_KEEP_IDENTS
    ]
    type_decls = list(dict.fromkeys(type_decls))
    fn_decls = list(dict.fromkeys(fn_decls))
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

        def apply_map(src: str) -> str:
            # Replace only outside string literals (split by string tokens)
            parts = re.split(r'("(?:\\.|[^"\\])*")', src)
            for idx in range(0, len(parts), 2):
                seg = parts[idx]
                for old, new in mapping.items():
                    seg = re.sub(rf"\b{re.escape(old)}\b", new, seg)
                parts[idx] = seg
            return "".join(parts)

        b_ren = apply_map(buggy_src)
        f_ren = apply_map(fixed_src)
        if b_ren == buggy_src or f_ren == fixed_src:
            continue

        # Verify through REAL /usr/bin/rustc: renamed buggy MUST still fail with same error codes,
        # and renamed fixed MUST compile & exit 0!
        ok_b, st_b, err_b = compile_and_run_verified(b_ren, tmpdir, f"aug_b_{task_id}_v{v_idx}")
        if ok_b or st_b != "compile":
            continue
        if extract_error_codes(err_b) != orig_codes:
            continue
        ok_f, _, _ = compile_and_run_verified(f_ren, tmpdir, f"aug_f_{task_id}_v{v_idx}")
        if not ok_f:
            continue
        variants.append((b_ren, err_b, f_ren))
    return variants


class SleepLoRAController:
    """Reversible hook-based LoRA adapter on `layers[start_layer..end_layer]` of Qwen3."""

    TARGET_PROJS = (
        ("self_attn", "q_proj"),
        ("self_attn", "k_proj"),
        ("self_attn", "v_proj"),
        ("self_attn", "o_proj"),
        ("mlp", "gate_proj"),
        ("mlp", "up_proj"),
        ("mlp", "down_proj"),
    )

    def __init__(
        self,
        model: nn.Module,
        start_layer: int = 14,
        rank: int = 16,
        alpha: float = 32.0,
        seed: int = 42,
        target_projs: Optional[Tuple[Tuple[str, str], ...]] = None,
    ) -> None:
        self.model = model
        self.device = next(model.parameters()).device
        self.start_layer = start_layer
        self.rank = rank
        self.alpha = alpha
        self.scale = alpha / float(rank)
        self.target_projs = tuple(target_projs) if target_projs is not None else self.TARGET_PROJS
        self.handles: List = []
        self.enabled: bool = False
        self.adapters = nn.ModuleDict()

        gen = torch.Generator(device="cpu").manual_seed(seed)
        n_layers = len(model.model.layers)
        for li in range(start_layer, n_layers):
            layer = model.model.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                key = f"L{li}_{proj_nm}"
                in_f, out_f = lin.in_features, lin.out_features
                mod = nn.Module()
                a = torch.empty(in_f, rank, dtype=torch.float32)
                nn.init.kaiming_uniform_(a, a=math.sqrt(5), generator=gen)
                b = torch.zeros(rank, out_f, dtype=torch.float32)
                mod.A = nn.Parameter(a.to(self.device))
                mod.B = nn.Parameter(b.to(self.device))
                self.adapters[key] = mod

    def parameters(self):
        return self.adapters.parameters()

    def num_params(self) -> int:
        return sum(p.numel() for p in self.adapters.parameters())

    def enable(self) -> None:
        if self.enabled:
            return
        n_layers = len(self.model.model.layers)
        for li in range(self.start_layer, n_layers):
            layer = self.model.model.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                key = f"L{li}_{proj_nm}"
                mod = self.adapters[key]
                scale = self.scale

                def _make_hook(m_ref, sc):
                    def _hook(_mod, inp, out):
                        x = inp[0]
                        delta = (x.float() @ m_ref.A) @ m_ref.B
                        return out + (delta * sc).to(out.dtype)

                    return _hook

                self.handles.append(lin.register_forward_hook(_make_hook(mod, scale)))
        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False

    def save(self, path: Path) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        sd = {k: v.detach().cpu() for k, v in self.adapters.state_dict().items()}
        payload = {
            "start_layer": self.start_layer,
            "rank": self.rank,
            "alpha": self.alpha,
            "target_projs": [list(x) for x in self.target_projs],
            "state_dict": sd,
        }
        torch.save(payload, path)
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def load(self, path: Path) -> None:
        payload = torch.load(path, map_location=self.device, weights_only=True)
        self.adapters.load_state_dict(payload["state_dict"])


def train_sleep_lora(
    runner,
    controller: SleepLoRAController,
    train_pairs: List[Tuple[str, str, str]],
    bg_kl_prompts: List[str],
    epochs: int = 5,
    lr: float = 2.5e-4,
    lambda_kl: float = 0.6,
    grad_accum: int = 4,
    seed: int = 42,
) -> Dict:
    """KL-guarded Sleep-LoRA consolidation strictly on self-discovered verified `DISCOVER` pairs."""
    t0 = time.time()
    model = runner.model
    tok = runner.tok
    device = runner.device

    # 1. Precompute frozen base probabilities on generic `BG_CALIBRATION_TEXTS` for per-token KL guard!
    controller.disable()
    bg_refs: List[Tuple[torch.Tensor, torch.Tensor]] = []
    with torch.no_grad():
        for txt in bg_kl_prompts:
            ids = tok(txt, return_tensors="pt").input_ids.to(device)
            t_win = min(16, ids.shape[1])
            logits = model(input_ids=ids, use_cache=False).logits[:, -t_win:, :].float()
            probs = F.softmax(logits.reshape(-1, logits.shape[-1]), dim=-1).detach()
            bg_refs.append((ids, probs, t_win))

    # 2. Pre-tokenize `(prompt_bare, completion)` examples — CE loss STRICTLY on completion tokens!
    samples: List[Tuple[torch.Tensor, torch.Tensor]] = []
    eos_s = tok.eos_token or "<|im_end|>"
    for buggy_src, rustc_err, fixed_src in train_pairs:
        prompt = runner.build_repair_prompt(buggy_src, rustc_err, [])
        completion = f"```rust\n{fixed_src.strip()}\n```{eos_s}"
        p_ids = tok.encode(prompt, add_special_tokens=False)
        c_ids = tok.encode(completion, add_special_tokens=False)
        full = torch.tensor([p_ids + c_ids], dtype=torch.long, device=device)
        labels = torch.tensor([[-100] * len(p_ids) + c_ids], dtype=torch.long, device=device)
        samples.append((full, labels))

    if not samples:
        return {"trained": False, "reason": "no_samples"}

    # 3. Enable LoRA hooks and optimize ONLY LoRA A/B parameters (base weights stay frozen!)
    controller.enable()
    opt = torch.optim.AdamW(controller.parameters(), lr=lr, weight_decay=0.01)
    total_opt_steps = max(1, math.ceil((len(samples) * epochs) / grad_accum))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=total_opt_steps, eta_min=lr * 0.1)

    rng = random.Random(seed)
    ce_hist: List[float] = []
    kl_hist: List[float] = []
    micro_step = 0
    opt_steps = 0

    opt.zero_grad(set_to_none=True)
    with torch.enable_grad():
        for ep in range(epochs):
            order = list(range(len(samples)))
            rng.shuffle(order)
            for idx in order:
                full_ids, labels = samples[idx]
                out = model(input_ids=full_ids, labels=labels, use_cache=False)
                ce_loss = out.loss

                # Pair each micro-step with one per-token KL anchor check on generic background text
                bg_ids, bg_p0, t_win = bg_refs[micro_step % len(bg_refs)]
                bg_logits = model(input_ids=bg_ids, use_cache=False).logits[:, -t_win:, :].float()
                log_p = F.log_softmax(bg_logits.reshape(-1, bg_logits.shape[-1]), dim=-1)
                kl_loss = F.kl_div(log_p, bg_p0, reduction="batchmean")

                total_loss = (ce_loss + lambda_kl * kl_loss) / grad_accum
                total_loss.backward()

                ce_hist.append(float(ce_loss.item()))
                kl_hist.append(float(kl_loss.item()))
                micro_step += 1

                if micro_step % grad_accum == 0:
                    torch.nn.utils.clip_grad_norm_(controller.parameters(), 1.0)
                    opt.step()
                    sched.step()
                    opt.zero_grad(set_to_none=True)
                    opt_steps += 1

        if micro_step % grad_accum != 0:
            torch.nn.utils.clip_grad_norm_(controller.parameters(), 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
            opt_steps += 1

    torch.cuda.synchronize()
    return {
        "trained": True,
        "num_train_samples": len(samples),
        "epochs": epochs,
        "optimizer_steps": opt_steps,
        "lora_params": controller.num_params(),
        "start_layer": controller.start_layer,
        "rank": controller.rank,
        "alpha": controller.alpha,
        "lambda_kl": lambda_kl,
        "ce_loss_first5": round(sum(ce_hist[:5]) / max(1, len(ce_hist[:5])), 4),
        "ce_loss_last5": round(sum(ce_hist[-5:]) / max(1, len(ce_hist[-5:])), 4),
        "kl_loss_last5": round(sum(kl_hist[-5:]) / max(1, len(kl_hist[-5:])), 5),
        "train_wall_s": round(time.time() - t0, 1),
    }


@torch.no_grad()
def layer_logit_lens_weights_probe(
    model,
    tokenizer,
    controller: SleepLoRAController,
    bare_prompt: str,
    common_prefix_text: str,
    target_fix_token_id: int,
    layers: Tuple[int, ...] = (12, 18, 22, 25, 27),
) -> Dict:
    """Project L12..L27 residuals on IDENTICAL bare prompt: frozen Gen0 vs Sleep-LoRA Gen4 (0 bricks!)."""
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

    was_enabled = controller.enabled
    try:
        controller.disable()
        before = probe_current()
        controller.enable()
        after = probe_current()
    finally:
        if was_enabled:
            controller.enable()
        else:
            controller.disable()

    return {
        "target_token": tokenizer.decode([target_fix_token_id]),
        "target_token_id": int(target_fix_token_id),
        "gen0_frozen_weights": before,
        "gen4_sleep_lora_weights": after,
        "L27_prob_gain": round(after["L27"]["target_prob"] - before["L27"]["target_prob"], 6),
        "L27_rank_before_after": [before["L27"]["target_rank"], after["L27"]["target_rank"]],
    }
