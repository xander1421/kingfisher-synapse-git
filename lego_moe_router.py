"""Kingfisher Composable Routed Lego-MoE Weight-Brick Engine (`lego_moe_router.py`).

Zero text bricks, zero extra prompt tokens, zero regex/error-code routing rules, 1-shot inference:
  - Frozen base model (`Qwen/Qwen3-1.7B` BF16) layers `L0..L15` run ONCE during prefill.
  - A post-`L15` hook computes the centered unit-normalized mean `L15` activation of the user prompt:
        `z = normalize(h15[:u_end].mean(dim=0) - mu_rust)`
    where `mu_rust` is computed ONCE from frozen `Gen 0` on dedicated unlabeled generic Rust prompts.
  - Each mounted Lego weight-brick `c` stores:
      1. Its discrete immutable Kingfisher WC89 MLP adapter (`gate_proj, up_proj, down_proj`, `L16..L27`,
         `rank=8`, `alpha=16.0`, `2.36M` params, `~4.5 MB`; Attention `Q/K/V/O` 100% frozen!).
      2. Its pure neural `L15` router keys `K_c [M, 2048]` and self-calibrated per-key abstain thresholds
         `taus_c [M] = (1 - w) * s_neg(k) + w * s_pos_loo(k)` (`w = 0.80`), derived STRICTLY from
         Cycle `c`'s own self-discovered `DISCOVER_c` prompts + unlabeled negative calibration (`BG_CALIBRATION_TEXTS`
         + `DEDICATED_V9_KL_RUST_SOURCES`) — ZERO test/val/nearmiss/immortal/offtopic/OOD peeking!
      3. Its lifecycle state `sign ∈ {+1.0 (active), 0.0 (dormant/unmounted), -1.0 (negative memory)}`.
  - Inside the SINGLE prefill pass (before `L16` executes!):
      * `margin_c = max_k (z · K_c[k] - taus_c[k])` for every active mounted brick `c`.
      * If `max_c margin_c > 0.0`: route `L16..L27` to `brick_{c*}` (`sign[c*] * LoRA_{c*}(x)`).
      * Else: **ABSTAIN (`0` bricks active -> `L16..L27` return bit-identical frozen `Gen 0` outputs!)**.
  - On every decode step (`seq_len == 1`), `L16..L27` keep the prefill-selected `current_active_brick`.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F

from rsi_v7_wc89_real import WC89_MLP_PROJS
from sleep_lora import SleepLoRAController

ROUTER_LAYER = 15
DEFAULT_ABSTAIN_W = 0.80
PROMPT_TAIL_STRIP = 7  # Strips trailing `<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n` tokens


@torch.no_grad()
def extract_l15_mean_activations(
    model,
    tokenizer,
    prompts: List[str],
    layer_idx: int = ROUTER_LAYER,
    tail_strip: int = PROMPT_TAIL_STRIP,
) -> torch.Tensor:
    """Extract unit-sphere FP32 mean `L15` activations over user prompt tokens from frozen base model."""
    device = next(model.parameters()).device
    outs: List[torch.Tensor] = []
    cap: Dict[str, torch.Tensor] = {}

    def _hk(_m, _inp, out):
        h = out[0] if isinstance(out, tuple) else out
        cap["h"] = h[0].float().detach()
        return out

    hnd = model.model.layers[layer_idx].register_forward_hook(_hk)
    try:
        for p in prompts:
            ids = tokenizer(p, return_tensors="pt").input_ids.to(device)
            _ = model(input_ids=ids, use_cache=False)
            h = cap["h"]
            u_end = max(1, h.shape[0] - tail_strip)
            outs.append(F.normalize(h[:u_end].mean(dim=0), dim=-1).cpu())
    finally:
        hnd.remove()
    return torch.stack(outs, dim=0)


def build_router_calibration(
    model,
    tokenizer,
    bg_en_prompts: List[str],
    kl_rust_prompts: List[str],
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Compute shared frozen `mu_rust` and unlabeled negative matrix `z_neg` ONCE from frozen Gen 0."""
    h_en = extract_l15_mean_activations(model, tokenizer, bg_en_prompts)
    h_ru = extract_l15_mean_activations(model, tokenizer, kl_rust_prompts)
    mu_rust = h_ru.mean(dim=0, keepdim=True)  # [1, D]
    z_en = F.normalize(h_en - mu_rust, dim=-1)
    z_ru = F.normalize(h_ru - mu_rust, dim=-1)
    z_neg = torch.cat([z_en, z_ru], dim=0)  # [N_neg, D]
    return mu_rust.squeeze(0), z_neg


def build_brick_router_keys(
    model,
    tokenizer,
    discover_prompts: List[str],
    mu_rust: torch.Tensor,
    z_neg: torch.Tensor,
    abstain_w: float = DEFAULT_ABSTAIN_W,
) -> Tuple[torch.Tensor, torch.Tensor, Dict[str, float]]:
    """Compute Cycle `c`'s `L15` neural keys `K_c` & unsupervised LOO+neg thresholds `taus_c`."""
    h_disc = extract_l15_mean_activations(model, tokenizer, discover_prompts)
    keys = F.normalize(h_disc - mu_rust.unsqueeze(0), dim=-1)  # [M, D]
    s_neg = (z_neg @ keys.T).max(dim=0).values  # [M]
    if keys.shape[0] > 1:
        sim = keys @ keys.T
        sim.fill_diagonal_(-1.0)
        s_pos_loo = sim.max(dim=0).values
    else:
        s_pos_loo = torch.full_like(s_neg, 0.85)
    taus = torch.maximum(s_neg + 0.05, (1.0 - abstain_w) * s_neg + abstain_w * s_pos_loo)
    stats = {
        "num_keys": int(keys.shape[0]),
        "abstain_w": float(abstain_w),
        "mean_s_neg": round(float(s_neg.mean().item()), 4),
        "mean_s_pos_loo": round(float(s_pos_loo.mean().item()), 4),
        "mean_tau": round(float(taus.mean().item()), 4),
    }
    return keys, taus, stats


def save_lego_brick(
    path: Path,
    cycle_id: int,
    ctrl: SleepLoRAController,
    keys: torch.Tensor,
    taus: torch.Tensor,
    mu_rust: torch.Tensor,
    abstain_w: float = DEFAULT_ABSTAIN_W,
) -> str:
    """Serialize ONE self-contained WC89 MLP Weight-Brick + its `L15` neural router keys to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sd = {k: v.detach().cpu() for k, v in ctrl.adapters.state_dict().items()}
    payload = {
        "format": "kingfisher_lego_brick_v1",
        "cycle_id": int(cycle_id),
        "start_layer": int(ctrl.start_layer),
        "rank": int(ctrl.rank),
        "alpha": float(ctrl.alpha),
        "target_projs": [list(x) for x in ctrl.target_projs],
        "state_dict": sd,
        "router_layer": ROUTER_LAYER,
        "abstain_w": float(abstain_w),
        "keys": keys.detach().cpu().float(),
        "taus": taus.detach().cpu().float(),
        "mu_rust": mu_rust.detach().cpu().float(),
    }
    torch.save(payload, path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_lego_brick(
    path: Path,
    model,
    expected_sha256: Optional[str] = None,
) -> Tuple[int, SleepLoRAController, torch.Tensor, torch.Tensor, torch.Tensor, str, float]:
    """Load ONE Lego Weight-Brick from disk (M.2 NVMe) with optional SHA-256 verification and timing."""
    t0 = time.perf_counter()
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None:
        assert sha == expected_sha256, f"Brick SHA-256 mismatch on {path}: {sha} != {expected_sha256}"
    payload = torch.load(path, map_location="cpu", weights_only=True)
    tp = tuple((a, b) for a, b in payload["target_projs"])
    ctrl = SleepLoRAController(
        model,
        start_layer=int(payload["start_layer"]),
        rank=int(payload["rank"]),
        alpha=float(payload["alpha"]),
        target_projs=tp,
    )
    ctrl.adapters.load_state_dict({k: v.to(ctrl.device) for k, v in payload["state_dict"].items()})
    swap_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return (
        int(payload["cycle_id"]),
        ctrl,
        payload["keys"].float(),
        payload["taus"].float(),
        payload["mu_rust"].float(),
        sha,
        swap_ms,
    )


class KingfisherLegoMoERouter:
    """Single-pass `L15` neural hidden-state router over mounted WC89 MLP Weight-Bricks (`L16..L27`)."""

    def __init__(self, model, mu_rust: torch.Tensor, start_layer: int = 16, target_projs=WC89_MLP_PROJS) -> None:
        self.model = model
        self.device = next(model.parameters()).device
        self.mu_rust_dev = mu_rust.float().to(self.device)
        self.start_layer = start_layer
        self.target_projs = tuple(target_projs)
        self.mounted: Dict[int, Dict] = {}
        self.handles: List = []
        self.enabled: bool = False
        self.current_active_brick: int = 0
        self.current_margin: float = -999.0
        self.route_history: List[Tuple[int, float]] = []

    def mount(
        self,
        cycle_id: int,
        ctrl: SleepLoRAController,
        keys: torch.Tensor,
        taus: torch.Tensor,
        sha256: str,
        sign: float = 1.0,
    ) -> None:
        ctrl.disable()  # Router owns forward hooks directly
        self.mounted[int(cycle_id)] = {
            "ctrl": ctrl,
            "keys_dev": keys.float().to(self.device),
            "taus_dev": taus.float().to(self.device),
            "sha256": sha256,
            "sign": float(sign),
        }

    def unmount(self, cycle_id: int) -> Optional[Dict]:
        return self.mounted.pop(int(cycle_id), None)

    def set_sign(self, cycle_id: int, sign: float) -> None:
        self.mounted[int(cycle_id)]["sign"] = float(sign)

    def reset_history(self) -> None:
        self.route_history.clear()
        self.current_active_brick = 0
        self.current_margin = -999.0

    def enable(self) -> None:
        if self.enabled:
            return
        self.current_active_brick = 0
        self.current_margin = -999.0

        # 1. Post-L15 neural routing hook (executes ONCE on prefill `seq_len > 1`, before L16!)
        def _route_hook(_mod, _inp, out):
            h = out[0] if isinstance(out, tuple) else out
            if h.shape[1] > 1:
                u_end = max(1, h.shape[1] - PROMPT_TAIL_STRIP)
                u = F.normalize(h[0, :u_end].float().mean(dim=0), dim=-1)
                z = F.normalize(u - self.mu_rust_dev, dim=-1)
                best_c, best_m = 0, -999.0
                for cid, entry in self.mounted.items():
                    if entry["sign"] == 0.0:
                        continue
                    margins = (z @ entry["keys_dev"].T) - entry["taus_dev"]
                    m = float(margins.max().item())
                    if m > best_m:
                        best_m = m
                        best_c = cid
                chosen = best_c if best_m > 0.0 else 0
                self.current_active_brick = chosen
                self.current_margin = best_m
                self.route_history.append((chosen, round(best_m, 4)))
            return out

        self.handles.append(self.model.model.layers[ROUTER_LAYER].register_forward_hook(_route_hook))

        # 2. WC89 MLP-only hooks on L16..L27 (Attention Q/K/V/O 100% frozen & untouched!)
        n_layers = len(self.model.model.layers)
        for li in range(self.start_layer, n_layers):
            layer = self.model.model.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                key = f"L{li}_{proj_nm}"

                def _make_mlp_hook(k_name: str):
                    def _hook(_m, inp, out):
                        cid = self.current_active_brick
                        if cid == 0:
                            return out
                        entry = self.mounted.get(cid)
                        if entry is None or entry["sign"] == 0.0:
                            return out
                        ctrl = entry["ctrl"]
                        mod = ctrl.adapters[k_name]
                        x = inp[0]
                        delta = (x.float() @ mod.A) @ mod.B
                        return out + (delta * (ctrl.scale * entry["sign"])).to(out.dtype)

                    return _hook

                self.handles.append(lin.register_forward_hook(_make_mlp_hook(key)))

        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False
        self.current_active_brick = 0


def load_router_from_git_ref(
    repo: Path, ref: str, model, tmpdir: Path, tag: str
) -> Tuple[KingfisherLegoMoERouter, Dict[str, str]]:
    """Reconstruct a complete `KingfisherLegoMoERouter` strictly from git blobs after SHA-256 verification."""
    r_raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:store/pom_receipt.json"], capture_output=True, check=True)
    receipt = json.loads(r_raw.stdout.decode())
    brick_shas: Dict[str, str] = receipt.get("weight_bricks_sha256", {})
    assert brick_shas, f"No weight_bricks_sha256 in {ref}:store/pom_receipt.json"

    mu_rust_ref: Optional[torch.Tensor] = None
    loaded = []
    for rel_path, exp_sha in sorted(brick_shas.items()):
        w_raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{rel_path}"], capture_output=True, check=True)
        got_sha = hashlib.sha256(w_raw.stdout).hexdigest()
        assert got_sha == exp_sha, f"Git blob SHA-256 mismatch on {ref}:{rel_path}: {got_sha} != {exp_sha}"
        pt_tmp = tmpdir / f"git_{tag}_{Path(rel_path).name}"
        pt_tmp.parent.mkdir(parents=True, exist_ok=True)
        pt_tmp.write_bytes(w_raw.stdout)
        cid, ctrl, keys, taus, mu_rust, sha, _ = load_lego_brick(pt_tmp, model, expected_sha256=exp_sha)
        pt_tmp.unlink(missing_ok=True)
        if mu_rust_ref is None:
            mu_rust_ref = mu_rust
        loaded.append((cid, ctrl, keys, taus, sha))

    assert mu_rust_ref is not None
    router = KingfisherLegoMoERouter(model, mu_rust=mu_rust_ref)
    for cid, ctrl, keys, taus, sha in loaded:
        router.mount(cid, ctrl, keys, taus, sha, sign=1.0)
    return router, brick_shas
