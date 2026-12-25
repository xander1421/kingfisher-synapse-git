"""Kingfisher L15-Gated Continual WC89 Domain Weight-Brick Engine (`kfbrick_engine.py`).

Unifies the two proven breakthroughs from `v8` and `v9`:
  1. **Neural `L15` Domain Gate (inside the single prefill pass, before `L16`):**
     - Uses unit-sphere centered `L15` keys accumulated strictly from admitted cycles' own `DISCOVER`
       prompts (`0` replay!) with unsupervised per-key abstain threshold
           `tau_k = max(s_neg(k) + 0.05, (1 - w) * s_neg(k) + w * s_pos_loo(k))` (`w = 0.65`)
       calibrated strictly against unlabeled `BG_CALIBRATION_TEXTS` (8 English) + real-`rustc`
       `DEDICATED_V9_KL_RUST_SOURCES` (12 generic Rust) — ZERO test/val/nearmiss/immortal/offtopic/OOD peeking!
     - Off-domain prompts (`IMMORTAL`, `UNSEEN_OFFTOPIC`, `NEARMISS`) abstain -> `L16..L27` return
       **100% bit-identical frozen `Gen 0` outputs**!
     - In-domain Rust prompts activate `rust_master.kfbrick` (`sign ∈ {+1.0, 0.0, -1.0}`).
  2. **Continual `L16..L27` WC89 MLP Adapter (`gate/up/down`, `rank=16`, `alpha=32.0`, `4.72M` params;
     Attention `Q/K/V/O` 100% FROZEN!):**
     - Evolves continuously across 5 zero-replay cycles (`Gen 0 -> C1 -> C2 -> C3 -> C4 -> C5`) directly
       from each cycle's SHA-256-verified git blob (`store/rust_master.kfbrick`), enabling cross-cycle
       positive transfer AND zero-shot multi-cycle 2-bug composition!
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

from lego_moe_router import PROMPT_TAIL_STRIP, ROUTER_LAYER
from rsi_v7_wc89_real import WC89_MLP_PROJS
from sleep_lora import SleepLoRAController

KFBRICK_ABSTAIN_W = 0.60


class KingfisherDomainBrick:
    """Single-pass `L15`-gated continual WC89 MLP domain brick (`store/rust_master.kfbrick`)."""

    def __init__(
        self,
        model,
        ctrl: SleepLoRAController,
        mu_rust: torch.Tensor,
        keys: torch.Tensor,
        taus: torch.Tensor,
        sha256: str = "",
        sign: float = 1.0,
        gate_enabled: bool = True,
        fisher_diag: Optional[Dict[str, torch.Tensor]] = None,
    ) -> None:
        self.model = model
        self.device = next(model.parameters()).device
        self.ctrl = ctrl
        self.ctrl.disable()  # Owned by this gated controller
        self.mu_rust_dev = mu_rust.float().to(self.device)
        self.keys_dev = keys.float().to(self.device)
        self.taus_dev = taus.float().to(self.device)
        self.sha256 = sha256
        self.sign = float(sign)
        self.gate_enabled = bool(gate_enabled)
        self.fisher_diag: Optional[Dict[str, torch.Tensor]] = (
            {k: v.detach().cpu().float() for k, v in fisher_diag.items()} if fisher_diag is not None else None
        )
        self.handles: List = []
        self.enabled: bool = False
        self.gate_fired: bool = False
        self.gate_fired_vec: Optional[torch.Tensor] = None
        self.batch_attention_mask: Optional[torch.Tensor] = None
        self.last_margin: float = -999.0
        self.gate_history: List[Tuple[bool, float]] = []

    def set_batch_mask(self, attention_mask: Optional[torch.Tensor]) -> None:
        self.batch_attention_mask = attention_mask

    def reset_history(self) -> None:
        self.gate_history.clear()
        self.gate_fired = False
        self.gate_fired_vec = None
        self.batch_attention_mask = None
        self.last_margin = -999.0

    def set_sign(self, sign: float) -> None:
        self.sign = float(sign)

    def set_gate_enabled(self, gate_enabled: bool) -> None:
        self.gate_enabled = bool(gate_enabled)

    def enable(self) -> None:
        if self.enabled:
            return
        self.gate_fired = False
        self.last_margin = -999.0

        def _gate_hook(_mod, _inp, out):
            h = out[0] if isinstance(out, tuple) else out
            if h.shape[1] > 1:
                bsz, seq_len, _ = h.shape
                if bsz == 1:
                    if self.sign == 0.0:
                        self.gate_fired = False
                        self.last_margin = -999.0
                    elif not self.gate_enabled:
                        self.gate_fired = True
                        self.last_margin = 999.0
                    else:
                        u_end = max(1, seq_len - PROMPT_TAIL_STRIP)
                        u = F.normalize(h[0, :u_end].float().mean(dim=0), dim=-1)
                        z = F.normalize(u - self.mu_rust_dev, dim=-1)
                        margin = float(((z @ self.keys_dev.T) - self.taus_dev).max().item())
                        self.gate_fired = margin > 0.0
                        self.last_margin = margin
                    self.gate_fired_vec = None
                    self.gate_history.append((self.gate_fired, round(self.last_margin, 4)))
                else:
                    fired_list = []
                    mask = self.batch_attention_mask
                    for bi in range(bsz):
                        if self.sign == 0.0:
                            f_b, mg_b = False, -999.0
                        elif not self.gate_enabled:
                            f_b, mg_b = True, 999.0
                        else:
                            if mask is not None and mask.shape[0] == bsz and mask.shape[1] == seq_len:
                                nz = torch.nonzero(mask[bi], as_tuple=False)
                                st_b = int(nz[0].item()) if nz.numel() > 0 else 0
                                en_b = int(nz[-1].item()) + 1 if nz.numel() > 0 else seq_len
                            else:
                                st_b, en_b = 0, seq_len
                            u_end_b = max(st_b + 1, en_b - PROMPT_TAIL_STRIP)
                            u_b = F.normalize(h[bi, st_b:u_end_b].float().mean(dim=0), dim=-1)
                            z_b = F.normalize(u_b - self.mu_rust_dev, dim=-1)
                            mg_b = float(((z_b @ self.keys_dev.T) - self.taus_dev).max().item())
                            f_b = mg_b > 0.0
                        fired_list.append(1.0 if f_b else 0.0)
                        self.gate_history.append((f_b, round(mg_b, 4)))
                        self.last_margin = mg_b
                    self.gate_fired = any(x > 0.5 for x in fired_list)
                    self.gate_fired_vec = torch.tensor(fired_list, device=h.device, dtype=torch.float32).view(bsz, 1, 1)
            return out

        self.handles.append(self.model.model.layers[ROUTER_LAYER].register_forward_hook(_gate_hook))

        n_layers = len(self.model.model.layers)
        for li in range(self.ctrl.start_layer, n_layers):
            layer = self.model.model.layers[li]
            for block_nm, proj_nm in self.ctrl.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                key = f"L{li}_{proj_nm}"

                def _make_hook(k_name: str):
                    def _hook(_m, inp, out):
                        if (not self.gate_fired) or self.sign == 0.0:
                            return out
                        mod = self.ctrl.adapters[k_name]
                        x = inp[0]
                        delta = (x.float() @ mod.A) @ (mod.B * (self.ctrl.scale * self.sign))
                        if self.gate_fired_vec is not None:
                            # Handle beam/num_return_sequences expansion cleanly (`x.shape[0]` multiple of `vec.shape[0]`)
                            gv = self.gate_fired_vec
                            if x.shape[0] != gv.shape[0] and x.shape[0] % gv.shape[0] == 0:
                                gv = gv.repeat_interleave(x.shape[0] // gv.shape[0], dim=0)
                            delta = delta * gv
                        return out + delta.to(out.dtype)

                    return _hook

                self.handles.append(lin.register_forward_hook(_make_hook(key)))
        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False
        self.gate_fired = False


def save_kfbrick(
    path: Path,
    cycle_num: int,
    ctrl: SleepLoRAController,
    mu_rust: torch.Tensor,
    keys: torch.Tensor,
    taus: torch.Tensor,
    abstain_w: float = KFBRICK_ABSTAIN_W,
    fisher_diag: Optional[Dict[str, torch.Tensor]] = None,
) -> str:
    """Serialize self-contained `.kfbrick` (WC89 MLP weights + `L15` neural domain gate + optional Diagonal Fisher EWC)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sd = {k: v.detach().cpu() for k, v in ctrl.adapters.state_dict().items()}
    fd_fp16 = {k: v.detach().cpu().to(torch.float16) for k, v in fisher_diag.items()} if fisher_diag is not None else None
    payload = {
        "format": "kingfisher_domain_kfbrick_v2",
        "cycle": int(cycle_num),
        "start_layer": int(ctrl.start_layer),
        "rank": int(ctrl.rank),
        "alpha": float(ctrl.alpha),
        "target_projs": [list(x) for x in ctrl.target_projs],
        "state_dict": sd,
        "fisher_diag": fd_fp16,
        "router_layer": ROUTER_LAYER,
        "abstain_w": float(abstain_w),
        "mu_rust": mu_rust.detach().cpu().float(),
        "keys": keys.detach().cpu().float(),
        "taus": taus.detach().cpu().float(),
    }
    torch.save(payload, path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_kfbrick(
    path: Path,
    model,
    expected_sha256: Optional[str] = None,
    sign: float = 1.0,
    gate_enabled: bool = True,
) -> Tuple[KingfisherDomainBrick, str, float, int]:
    """Cold-load `.kfbrick` from disk (M.2 NVMe) with optional SHA-256 verification and timing."""
    t0 = time.perf_counter()
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None:
        assert sha == expected_sha256, f"kfbrick SHA-256 mismatch on {path}: {sha} != {expected_sha256}"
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
    raw_fd = payload.get("fisher_diag")
    fd_fp32 = {k: v.float() for k, v in raw_fd.items()} if raw_fd is not None else None
    brick = KingfisherDomainBrick(
        model=model,
        ctrl=ctrl,
        mu_rust=payload["mu_rust"].float(),
        keys=payload["keys"].float(),
        taus=payload["taus"].float(),
        sha256=sha,
        sign=sign,
        gate_enabled=gate_enabled,
        fisher_diag=fd_fp32,
    )
    swap_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return brick, sha, swap_ms, int(payload["cycle"])


def load_kfbrick_from_git_ref(
    repo: Path, ref: str, model, tmpdir: Path, tag: str
) -> Tuple[KingfisherDomainBrick, str]:
    """Reconstruct `KingfisherDomainBrick` strictly from git blob `store/rust_master.kfbrick` after SHA-256 check."""
    r_raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:store/pom_receipt.json"], capture_output=True, check=True)
    w_raw = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:store/rust_master.kfbrick"], capture_output=True, check=True)
    receipt = json.loads(r_raw.stdout.decode())
    exp_sha = receipt.get("kfbrick_sha256")
    got_sha = hashlib.sha256(w_raw.stdout).hexdigest()
    assert got_sha == exp_sha, f"kfbrick git blob SHA-256 mismatch on {ref}: {got_sha} != {exp_sha}"
    pt_tmp = tmpdir / f"git_{tag}.kfbrick"
    pt_tmp.parent.mkdir(parents=True, exist_ok=True)
    pt_tmp.write_bytes(w_raw.stdout)
    brick, sha, _, _ = load_kfbrick(pt_tmp, model, expected_sha256=exp_sha)
    pt_tmp.unlink(missing_ok=True)
    return brick, sha
