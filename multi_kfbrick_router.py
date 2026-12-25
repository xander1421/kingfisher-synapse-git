"""Kingfisher Multi-Brick Additive `L15` Lego-MoE Router (`multi_kfbrick_router.py`).

Bridge 2 upgrade unifying `KingfisherDomainBrick` (continual `.kfbrick`) and `KingfisherLegoMoERouter`:
  - Mounts `N` independent `.kfbrick` binary objects simultaneously (each with its own `L15` centroid keys `K_b`,
    per-key abstain thresholds `taus_b`, WC89 `L16..L27` MLP adapter `A_b, B_b`, SHA-256 digest, and lifecycle
    `sign_b ∈ {+1.0 (active), 0.0 (dormant), -1.0 (negative memory)}`).
  - Inside the SINGLE prefill pass (at `ROUTER_LAYER = 15`, BEFORE `L16` executes):
      * Computes `z = normalize(normalize(h15[:u_end].mean(dim=0)) - mu_rust)`.
      * For EVERY mounted brick `b` with `sign_b != 0.0`:
            `margin_b = max_k (z · K_b[k] - taus_b[k])`.
      * **Additive Multi-Brick Activation:** ALL bricks with `margin_b > 0.0` fire simultaneously:
            `out = out + sum_{b in active} ((x @ A_b) @ (B_b * (scale_b * sign_b))).to(out.dtype)`
      * If NO brick exceeds its threshold: **ABSTAIN (`active = []`) -> 100% bit-identical frozen `Gen 0`!**
  - Supports hot-mount, hot-unmount, per-brick sign flipping (`+1 / 0 / -1`), and cold M.2 NVMe reload with
    SHA-256 verification and `max_abs_logit_diff == 0.0` determinism.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F

from kfbrick_engine import KingfisherDomainBrick, load_kfbrick
from lego_moe_router import PROMPT_TAIL_STRIP, ROUTER_LAYER
from rsi_v7_wc89_real import WC89_MLP_PROJS


class KingfisherMultiBrickRouter:
    """Single-pass additive `L15` neural router over `N` independent mounted `.kfbrick` weight modules."""

    def __init__(self, model, mu_rust: torch.Tensor, start_layer: int = 16, target_projs=WC89_MLP_PROJS) -> None:
        self.model = model
        self.device = next(model.parameters()).device
        self.mu_rust_dev = mu_rust.float().to(self.device)
        self.start_layer = int(start_layer)
        self.target_projs = tuple(target_projs)
        self.bricks: Dict[str, KingfisherDomainBrick] = {}
        self.handles: List = []
        self.enabled: bool = False
        self.active_names: List[str] = []
        self.active_masks_by_name: Dict[str, torch.Tensor] = {}
        self.batch_attention_mask: Optional[torch.Tensor] = None
        self.last_margins: Dict[str, float] = {}
        self.route_history: List[Tuple[List[str], Dict[str, float]]] = []

    def set_batch_mask(self, attention_mask: Optional[torch.Tensor]) -> None:
        self.batch_attention_mask = attention_mask

    def mount(self, name: str, brick: KingfisherDomainBrick) -> None:
        brick.disable()
        brick.ctrl.disable()
        self.bricks[name] = brick

    def mount_from_nvme(
        self,
        name: str,
        path: Path,
        expected_sha256: Optional[str] = None,
        sign: float = 1.0,
        gate_enabled: bool = True,
    ) -> Tuple[str, float, int]:
        brick, sha, swap_ms, cyc = load_kfbrick(
            path, self.model, expected_sha256=expected_sha256, sign=sign, gate_enabled=gate_enabled
        )
        self.mount(name, brick)
        return sha, swap_ms, cyc

    def unmount(self, name: str) -> Optional[KingfisherDomainBrick]:
        return self.bricks.pop(name, None)

    def set_sign(self, name: str, sign: float) -> None:
        self.bricks[name].set_sign(sign)

    def reset_history(self) -> None:
        self.route_history.clear()
        self.active_names = []
        self.active_masks_by_name = {}
        self.batch_attention_mask = None
        self.last_margins = {}

    def enable(self) -> None:
        if self.enabled:
            return
        self.active_names = []
        self.active_masks_by_name = {}
        self.last_margins = {}

        def _gate_hook(_mod, _inp, out):
            h = out[0] if isinstance(out, tuple) else out
            if h.shape[1] > 1:
                bsz, seq_len, _ = h.shape
                if bsz == 1:
                    u_end = max(1, seq_len - PROMPT_TAIL_STRIP)
                    u = F.normalize(h[0, :u_end].float().mean(dim=0), dim=-1)
                    z = F.normalize(u - self.mu_rust_dev, dim=-1)
                    act: List[str] = []
                    mgs: Dict[str, float] = {}
                    for nm, br in sorted(self.bricks.items()):
                        if br.sign == 0.0:
                            mgs[nm] = -999.0
                            continue
                        if not br.gate_enabled:
                            act.append(nm)
                            mgs[nm] = 999.0
                            continue
                        mg = float(((z @ br.keys_dev.T) - br.taus_dev).max().item())
                        mgs[nm] = round(mg, 4)
                        if mg > 0.0:
                            act.append(nm)
                    self.active_names = act
                    self.active_masks_by_name = {}
                    self.last_margins = mgs
                    self.route_history.append((list(act), dict(mgs)))
                else:
                    mask = self.batch_attention_mask
                    per_name_flags: Dict[str, List[float]] = {nm: [] for nm in sorted(self.bricks.keys())}
                    any_act: set = set()
                    for bi in range(bsz):
                        if mask is not None and mask.shape[0] == bsz and mask.shape[1] == seq_len:
                            nz = torch.nonzero(mask[bi], as_tuple=False)
                            st_b = int(nz[0].item()) if nz.numel() > 0 else 0
                            en_b = int(nz[-1].item()) + 1 if nz.numel() > 0 else seq_len
                        else:
                            st_b, en_b = 0, seq_len
                        u_end_b = max(st_b + 1, en_b - PROMPT_TAIL_STRIP)
                        u_b = F.normalize(h[bi, st_b:u_end_b].float().mean(dim=0), dim=-1)
                        z_b = F.normalize(u_b - self.mu_rust_dev, dim=-1)
                        act_b: List[str] = []
                        mgs_b: Dict[str, float] = {}
                        for nm, br in sorted(self.bricks.items()):
                            if br.sign == 0.0:
                                mgs_b[nm] = -999.0
                                per_name_flags[nm].append(0.0)
                                continue
                            if not br.gate_enabled:
                                act_b.append(nm)
                                any_act.add(nm)
                                mgs_b[nm] = 999.0
                                per_name_flags[nm].append(1.0)
                                continue
                            mg = float(((z_b @ br.keys_dev.T) - br.taus_dev).max().item())
                            mgs_b[nm] = round(mg, 4)
                            if mg > 0.0:
                                act_b.append(nm)
                                any_act.add(nm)
                                per_name_flags[nm].append(1.0)
                            else:
                                per_name_flags[nm].append(0.0)
                        self.last_margins = mgs_b
                        self.route_history.append((act_b, mgs_b))
                    self.active_names = sorted(any_act)
                    self.active_masks_by_name = {
                        nm: torch.tensor(vals, device=h.device, dtype=torch.float32).view(bsz, 1, 1)
                        for nm, vals in per_name_flags.items()
                        if nm in any_act
                    }
            return out

        self.handles.append(self.model.model.layers[ROUTER_LAYER].register_forward_hook(_gate_hook))

        n_layers = len(self.model.model.layers)
        for li in range(self.start_layer, n_layers):
            layer = self.model.model.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                key = f"L{li}_{proj_nm}"

                def _make_hook(k_name: str):
                    def _hook(_m, inp, out):
                        if not self.active_names:
                            return out
                        x_f = inp[0].float()
                        total_delta = None
                        for nm in self.active_names:
                            br = self.bricks.get(nm)
                            if br is None or br.sign == 0.0:
                                continue
                            mod = br.ctrl.adapters[k_name]
                            d = (x_f @ mod.A) @ (mod.B * (br.ctrl.scale * br.sign))
                            mv = self.active_masks_by_name.get(nm)
                            if mv is not None:
                                if x_f.shape[0] != mv.shape[0] and x_f.shape[0] % mv.shape[0] == 0:
                                    mv = mv.repeat_interleave(x_f.shape[0] // mv.shape[0], dim=0)
                                d = d * mv
                            total_delta = d if total_delta is None else (total_delta + d)
                        if total_delta is None:
                            return out
                        return out + total_delta.to(out.dtype)

                    return _hook

                self.handles.append(lin.register_forward_hook(_make_hook(key)))
        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False
        self.active_names = []
