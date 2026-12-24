"""Growable Sparse Synapse Layer (GSSL v2) — isotropic mean-pooled key + sharp routing.

Attaches to a frozen causal LM right after the last decoder layer (before `final_norm ->
lm_head`). Uses background-centered mean-pooled prompt residual as the semantic key
(collapsing transformer anisotropy cone) and sharp sparse routing strictly above `tau`.

Off-topic queries with max cosine <= tau yield EXACT zero delta (no addition executed),
preserving bit-identical base behavior on the same device/seed.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F


@dataclass
class SlotMeta:
    slot_id: str
    domain: str
    method: str
    born_utc: float
    target_token_id: int
    target_text: str
    trigger_sha: str
    hits: int = 0
    retired: bool = False
    sha256: str = ""


class GSSLBank:
    """Dynamic GPU bank of independent sparse synapses with isotropic keys & sharp gate."""

    def __init__(
        self,
        hidden_size: int,
        device: torch.device,
        dtype: torch.dtype = torch.bfloat16,
        tau: float = 0.65,
        top_k: int = 4,
        sharpness: float = 30.0,
    ) -> None:
        self.D = hidden_size
        self.device = device
        self.dtype = dtype
        self.tau = tau
        self.top_k = top_k
        self.sharpness = sharpness
        self.enabled = True
        self.track_hits = True

        self.bg_mean = torch.zeros((self.D,), device=device, dtype=torch.float32)
        self.keys = torch.empty((0, self.D), device=device, dtype=torch.float32)
        self.vals = torch.empty((0, self.D), device=device, dtype=torch.float32)
        self.gates = torch.empty((0,), device=device, dtype=torch.float32)
        self.metas: List[SlotMeta] = []

        self.last_max_sim: float = 0.0
        self.last_fired_count: int = 0
        self.last_read_ms: float = 0.0

    def __len__(self) -> int:
        return len(self.metas)

    def clear(self) -> None:
        self.keys = torch.empty((0, self.D), device=self.device, dtype=torch.float32)
        self.vals = torch.empty((0, self.D), device=self.device, dtype=torch.float32)
        self.gates = torch.empty((0,), device=self.device, dtype=torch.float32)
        self.metas.clear()

    def set_bg_mean(self, mu: torch.Tensor) -> None:
        self.bg_mean = mu.detach().to(self.device, torch.float32).view(self.D)

    @staticmethod
    def _slot_digest(k: torch.Tensor, v: torch.Tensor, g: float) -> str:
        h = hashlib.sha256()
        h.update(k.detach().cpu().float().numpy().tobytes())
        h.update(v.detach().cpu().float().numpy().tobytes())
        h.update(f"{g:.8f}".encode())
        return h.hexdigest()

    def make_key_from_seq(self, h_seq: torch.Tensor) -> torch.Tensor:
        """Isotropic prompt key: mean-pool over prompt tokens minus background mean."""
        # h_seq: [B, T, D] -> [B, D]
        pooled = h_seq.float().mean(dim=1)
        return F.normalize(pooled - self.bg_mean.unsqueeze(0), dim=-1)

    def append_slot(
        self,
        key_unit: torch.Tensor,
        val: torch.Tensor,
        gate: float,
        slot_id: str,
        domain: str,
        method: str,
        target_token_id: int,
        target_text: str,
        trigger_text: str,
    ) -> SlotMeta:
        k_n = F.normalize(key_unit.detach().to(self.device, torch.float32).view(1, self.D), dim=-1)
        v_f = val.detach().to(self.device, torch.float32).view(1, self.D)
        g_f = torch.tensor([float(gate)], device=self.device, dtype=torch.float32)

        self.keys = torch.cat([self.keys, k_n], dim=0)
        self.vals = torch.cat([self.vals, v_f], dim=0)
        self.gates = torch.cat([self.gates, g_f], dim=0)

        meta = SlotMeta(
            slot_id=slot_id,
            domain=domain,
            method=method,
            born_utc=time.time(),
            target_token_id=int(target_token_id),
            target_text=target_text,
            trigger_sha=hashlib.sha256(trigger_text.encode()).hexdigest()[:16],
            hits=0,
            retired=False,
            sha256=self._slot_digest(k_n[0], v_f[0], gate),
        )
        self.metas.append(meta)
        return meta

    def remove_slots(self, slot_ids: set[str]) -> int:
        keep_idx = [i for i, m in enumerate(self.metas) if m.slot_id not in slot_ids]
        removed = len(self.metas) - len(keep_idx)
        if removed == 0:
            return 0
        if not keep_idx:
            self.clear()
            return removed
        idx_t = torch.tensor(keep_idx, device=self.device, dtype=torch.long)
        self.keys = self.keys.index_select(0, idx_t)
        self.vals = self.vals.index_select(0, idx_t)
        self.gates = self.gates.index_select(0, idx_t)
        self.metas = [self.metas[i] for i in keep_idx]
        return removed

    def read(self, x: torch.Tensor, time_cuda: bool = False) -> torch.Tensor:
        """Apply sparse thresholded lookup to the last position of hidden x: [B, T, D].

        Uses isotropic mean-pooled prompt key to route, injects delta into x[:, -1, :].
        When max cosine <= tau, returns `x` untouched (exact identity).
        """
        if not self.enabled or len(self) == 0:
            self.last_max_sim = 0.0
            self.last_fired_count = 0
            self.last_read_ms = 0.0
            return x

        if time_cuda and x.is_cuda:
            ev0 = torch.cuda.Event(enable_timing=True)
            ev1 = torch.cuda.Event(enable_timing=True)
            ev0.record()

        q = self.make_key_from_seq(x)  # [B, D]
        sim = torch.matmul(q, self.keys.T)  # [B, N]
        k = min(self.top_k, self.keys.shape[0])
        top_sim, top_idx = torch.topk(sim, k=k, dim=-1)  # [B, k]

        self.last_max_sim = float(top_sim[:, 0].max().item())
        active = top_sim > self.tau  # [B, k]
        any_fired = active.any(dim=-1)  # [B]

        if any_fired.any():
            # Sharp softmax strictly over active (> tau) slots so best match dominates without dilution.
            masked_scores = torch.where(
                active,
                self.sharpness * (top_sim - self.tau),
                torch.full_like(top_sim, -1e9),
            )
            w = torch.softmax(masked_scores, dim=-1)
            w = torch.where(active, w, torch.zeros_like(w))  # exact 0 on inactive slots
            sel_v = self.vals[top_idx] * self.gates[top_idx].unsqueeze(-1)  # [B, k, D]
            delta = (w.unsqueeze(-1) * sel_v).sum(dim=-2)  # [B, D]

            out = x.clone()
            mask_b = any_fired.unsqueeze(-1)  # [B, 1]
            out[:, -1, :] = torch.where(mask_b, x[:, -1, :] + delta.to(x.dtype), x[:, -1, :])
            self.last_fired_count = int(active[0].sum().item())
            if self.track_hits:
                for fi in top_idx[0][active[0]].tolist():
                    self.metas[fi].hits += 1
        else:
            out = x
            self.last_fired_count = 0

        if time_cuda and x.is_cuda:
            ev1.record()
            torch.cuda.synchronize()
            self.last_read_ms = float(ev0.elapsed_time(ev1))

        return out

    def save(self, directory: Path) -> str:
        directory.mkdir(parents=True, exist_ok=True)
        tensors_path = directory / "slots.pt"
        torch.save(
            {
                "bg_mean": self.bg_mean.detach().cpu(),
                "keys": self.keys.detach().cpu(),
                "vals": self.vals.detach().cpu(),
                "gates": self.gates.detach().cpu(),
            },
            tensors_path,
        )
        tensor_sha = hashlib.sha256(tensors_path.read_bytes()).hexdigest()
        manifest = {
            "version": 2,
            "hidden_size": self.D,
            "tau": self.tau,
            "top_k": self.top_k,
            "sharpness": self.sharpness,
            "count": len(self.metas),
            "tensors_sha256": tensor_sha,
            "slots": [asdict(m) for m in self.metas],
        }
        m_bytes = json.dumps(manifest, indent=2, sort_keys=True).encode()
        (directory / "manifest.json").write_bytes(m_bytes)
        return hashlib.sha256(m_bytes).hexdigest()

    def load(self, directory: Path) -> Dict:
        manifest = json.loads((directory / "manifest.json").read_text())
        tensors_path = directory / "slots.pt"
        actual_sha = hashlib.sha256(tensors_path.read_bytes()).hexdigest()
        if actual_sha != manifest["tensors_sha256"]:
            raise ValueError(
                f"REFUSING corrupt slot store: declared {manifest['tensors_sha256'][:12]}, "
                f"computed {actual_sha[:12]}"
            )
        blob = torch.load(tensors_path, map_location=self.device, weights_only=True)
        self.bg_mean = blob["bg_mean"].to(self.device, torch.float32)
        self.keys = blob["keys"].to(self.device, torch.float32)
        self.vals = blob["vals"].to(self.device, torch.float32)
        self.gates = blob["gates"].to(self.device, torch.float32)
        self.tau = float(manifest["tau"])
        self.top_k = int(manifest["top_k"])
        self.sharpness = float(manifest.get("sharpness", 30.0))
        self.metas = [SlotMeta(**s) for s in manifest["slots"]]
        return manifest


class GSSLModelWrapper:
    """Attaches a GSSLBank right after the final decoder layer of a frozen HF CausalLM."""

    def __init__(
        self, model, tokenizer, tau: float = 0.65, top_k: int = 4, sharpness: float = 30.0
    ) -> None:
        self.model = model
        self.tokenizer = tokenizer
        self.device = next(model.parameters()).device
        self.dtype = next(model.parameters()).dtype
        self.D = int(model.config.hidden_size)
        self.bank = GSSLBank(
            self.D, self.device, self.dtype, tau=tau, top_k=top_k, sharpness=sharpness
        )

        self._capture_seq_h: Optional[torch.Tensor] = None
        self.capture_mode = False
        self.time_reads = False

        last_layer = self.model.model.layers[-1]
        self._hook = last_layer.register_forward_hook(self._on_last_layer)

    def _on_last_layer(self, _module, _inp, output):
        is_tuple = isinstance(output, tuple)
        h = output[0] if is_tuple else output
        if self.capture_mode:
            self._capture_seq_h = h.detach().clone()
            return output
        h_new = self.bank.read(h, time_cuda=self.time_reads)
        if is_tuple:
            return (h_new,) + output[1:]
        return h_new

    @torch.no_grad()
    def capture_trigger(self, prompt: str) -> Tuple[torch.Tensor, torch.Tensor, int]:
        """Run one frozen forward pass and return (isotropic_key, last_tok_h, base_pred)."""
        ids = self.tokenizer(prompt, return_tensors="pt").input_ids.to(self.device)
        self.capture_mode = True
        try:
            out = self.model(input_ids=ids, use_cache=False)
        finally:
            self.capture_mode = False
        seq_h = self._capture_seq_h  # [1, T, D]
        key_u = self.bank.make_key_from_seq(seq_h).squeeze(0)  # [D]
        h_last = seq_h[0, -1, :]  # [D]
        base_pred = int(out.logits[0, -1].argmax().item())
        return key_u, h_last, base_pred

    @torch.no_grad()
    def calibrate_background(self, bg_prompts: List[str]) -> None:
        """Compute unsupervised background mean residual over generic text (runs once)."""
        pooled = []
        for p in bg_prompts:
            ids = self.tokenizer(p, return_tensors="pt").input_ids.to(self.device)
            self.capture_mode = True
            try:
                self.model(input_ids=ids, use_cache=False)
            finally:
                self.capture_mode = False
            pooled.append(self._capture_seq_h[0].float().mean(dim=0))
        self.bank.set_bg_mean(torch.stack(pooled, dim=0).mean(dim=0))

    def birth_hebbian(
        self,
        prompt: str,
        target_token_id: int,
        slot_id: str,
        domain: str = "general",
        eta: float = 1.6,
        cached: Optional[Tuple[torch.Tensor, torch.Tensor, int]] = None,
    ) -> Tuple[SlotMeta, float, float]:
        e2e0 = torch.cuda.Event(enable_timing=True)
        e2e1 = torch.cuda.Event(enable_timing=True)
        b0 = torch.cuda.Event(enable_timing=True)
        b1 = torch.cuda.Event(enable_timing=True)

        e2e0.record()
        key_u, h_last, base_pred = self.capture_trigger(prompt) if cached is None else cached

        b0.record()
        with torch.no_grad():
            W = self.model.lm_head.weight
            gamma = self.model.model.norm.weight.float()
            w_diff = (W[target_token_id].float() - W[base_pred].float()) / (gamma + 1e-4)
            rms_h = h_last.float().pow(2).mean().sqrt().clamp(min=1e-4)
            rms_u = w_diff.pow(2).mean().sqrt().clamp(min=1e-4)
            v = (eta * rms_h / rms_u) * w_diff
            meta = self.bank.append_slot(
                key_unit=key_u,
                val=v,
                gate=1.0,
                slot_id=slot_id,
                domain=domain,
                method="hebbian",
                target_token_id=target_token_id,
                target_text=self.tokenizer.decode([target_token_id]),
                trigger_text=prompt,
            )
        b1.record()
        e2e1.record()
        torch.cuda.synchronize()
        return meta, float(b0.elapsed_time(b1)), float(e2e0.elapsed_time(e2e1))

    def birth_polish(
        self,
        prompt: str,
        target_token_id: int,
        slot_id: str,
        domain: str = "general",
        steps: int = 12,
        lr_scale: float = 0.25,
        norm_cap_ratio: float = 1.8,
        cached: Optional[Tuple[torch.Tensor, torch.Tensor, int]] = None,
    ) -> Tuple[SlotMeta, float, float]:
        e2e0 = torch.cuda.Event(enable_timing=True)
        e2e1 = torch.cuda.Event(enable_timing=True)
        b0 = torch.cuda.Event(enable_timing=True)
        b1 = torch.cuda.Event(enable_timing=True)

        e2e0.record()
        key_u, h_last, _ = self.capture_trigger(prompt) if cached is None else cached

        b0.record()
        h_f = h_last.detach().float().unsqueeze(0)
        h_norm_val = h_f.norm().clamp(min=1e-4)
        rms_h = h_f.pow(2).mean().sqrt().clamp(min=1e-4)

        v = torch.zeros((1, self.D), device=self.device, dtype=torch.float32, requires_grad=True)
        target_t = torch.tensor([target_token_id], device=self.device, dtype=torch.long)
        opt = torch.optim.Adam([v], lr=float(lr_scale * rms_h.item()))

        norm_layer = self.model.model.norm
        lm_head = self.model.lm_head

        for _ in range(steps):
            opt.zero_grad(set_to_none=True)
            logits = lm_head(norm_layer((h_f + v).to(self.dtype))).float()
            loss_ce = F.cross_entropy(logits, target_t)
            loss_reg = 0.05 * (v.norm() / h_norm_val).pow(2)
            (loss_ce + loss_reg).backward()
            opt.step()
            with torch.no_grad():
                vn = v.norm()
                max_n = norm_cap_ratio * h_norm_val
                if vn > max_n:
                    v.mul_(max_n / vn)
                if float(loss_ce.item()) < 0.05:
                    break

        with torch.no_grad():
            meta = self.bank.append_slot(
                key_unit=key_u,
                val=v.squeeze(0),
                gate=1.0,
                slot_id=slot_id,
                domain=domain,
                method="polish",
                target_token_id=target_token_id,
                target_text=self.tokenizer.decode([target_token_id]),
                trigger_text=prompt,
            )
        b1.record()
        e2e1.record()
        torch.cuda.synchronize()
        return meta, float(b0.elapsed_time(b1)), float(e2e0.elapsed_time(e2e1))

    @torch.no_grad()
    def next_token_logits(self, prompt: str) -> torch.Tensor:
        ids = self.tokenizer(prompt, return_tensors="pt").input_ids.to(self.device)
        out = self.model(input_ids=ids, use_cache=False)
        return out.logits[0, -1].float()

    @torch.no_grad()
    def predict_next_token(self, prompt: str) -> Tuple[int, str, float]:
        ev0 = torch.cuda.Event(enable_timing=True)
        ev1 = torch.cuda.Event(enable_timing=True)
        ev0.record()
        logits = self.next_token_logits(prompt)
        tid = int(logits.argmax().item())
        ev1.record()
        torch.cuda.synchronize()
        return tid, self.tokenizer.decode([tid]), float(ev0.elapsed_time(ev1))

    @torch.no_grad()
    def generate_greedy(self, prompt: str, max_new_tokens: int = 12) -> str:
        ids = self.tokenizer(prompt, return_tensors="pt").input_ids.to(self.device)
        out = self.model.generate(
            input_ids=ids,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id,
        )
        return self.tokenizer.decode(out[0, ids.shape[1] :], skip_special_tokens=True)
