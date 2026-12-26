"""Universal Cross-Architecture & Cross-Hardware `.kfbrick` Engine (`kfbrick_scaled.py`).

Supports ANY SwiGLU transformer family (`Qwen3`, `Qwen3.5` Gated DeltaNet hybrid, `Ministral-3`, `Gemma-4`)
across BOTH NVIDIA CUDA (`x86_64`) and Apple Silicon Metal MPS (`arm64`) — enabling:
  1. Independent continual zero-replay Online-EWC `.kfbrick` training on heterogeneous hosts
     (e.g., Linux RTX 4070 Ti SUPER CUDA + Mac M4 Pro 24 GB Metal MPS) on the SAME frozen BF16 anchor.
  2. Portable `.kfbrick` v3 serialization (SHA-256 verified, CPU FP32 tensors, architecture/layer metadata)
     that hot-plugs across CUDA <-> MPS and cold-loads from NVMe with `max_abs_logit_diff == 0.0`.
  3. Additive multi-brick `L_router` neural self-gating (`ScaledMultiBrickRouter`) with per-brick
     `sign ∈ {+1.0 (active), 0.0 (dormant), -1.0 (negative memory)}` and left-padded batched inference.
"""
from __future__ import annotations

import hashlib
import math
import platform
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoModelForImageTextToText, AutoTokenizer

WC89_MLP_PROJS: Tuple[Tuple[str, str], ...] = (
    ("mlp", "gate_proj"),
    ("mlp", "up_proj"),
    ("mlp", "down_proj"),
)
DEFAULT_PROMPT_TAIL_STRIP = 12


def sync_device(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize()
    elif device.type == "mps":
        torch.mps.synchronize()


def empty_device_cache(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.empty_cache()
    elif device.type == "mps":
        torch.mps.empty_cache()


def get_decoder_layers(model: nn.Module) -> nn.ModuleList:
    """Resolve decoder layer list across Qwen3, Qwen3.5, Ministral-3, and Gemma-4 wrappers."""
    for path in (
        ("model", "layers"),
        ("model", "language_model", "layers"),
        ("language_model", "model", "layers"),
        ("language_model", "layers"),
    ):
        cur = model
        ok = True
        for attr in path:
            if hasattr(cur, attr):
                cur = getattr(cur, attr)
            else:
                ok = False
                break
        if ok and isinstance(cur, nn.ModuleList) and len(cur) > 0:
            return cur
    raise AttributeError(f"Could not locate decoder layers on {type(model).__name__}")


def default_layer_split(n_layers: int) -> Tuple[int, int]:
    """Proportional mid-network neural router layer + upper-half WC89 MLP adapter window."""
    if n_layers == 28:
        return 15, 16
    router_layer = n_layers // 2
    return router_layer, router_layer + 1


def load_scaled_model(model_path: str, device_str: str = "auto"):
    """Load BF16 model + left-padded tokenizer cleanly on CUDA or MPS (zero quantization)."""
    if device_str == "auto":
        if torch.cuda.is_available():
            device_str = "cuda"
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            device_str = "mps"
        else:
            device_str = "cpu"
    device = torch.device(device_str)
    tok = AutoTokenizer.from_pretrained(model_path)
    tok.padding_side = "left"
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    try:
        model = AutoModelForCausalLM.from_pretrained(
            model_path, dtype=torch.bfloat16, low_cpu_mem_usage=True
        )
    except ValueError:
        model = AutoModelForImageTextToText.from_pretrained(
            model_path, dtype=torch.bfloat16, low_cpu_mem_usage=True
        )
    model = model.to(device).eval()
    for p in model.parameters():
        p.requires_grad_(False)
    # Fix missing `generation_config.json` on Qwen3.5-4B (text_config.eos=248044 <|endoftext|> vs tok.eos=248046 <|im_end|>!)
    if tok.eos_token_id is not None and getattr(model, "generation_config", None) is not None:
        cur_eos = model.generation_config.eos_token_id
        cur_list = [cur_eos] if isinstance(cur_eos, int) else list(cur_eos or [])
        model.generation_config.eos_token_id = list(dict.fromkeys([int(tok.eos_token_id)] + [int(x) for x in cur_list]))
    return model, tok, device


def build_chat_prompt(tok, system_msg: str, user_msg: str) -> str:
    """Build no-thinking chat prompt cleanly across Qwen3, Qwen3.5, and Ministral-3 tokenizers."""
    msgs = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_msg},
    ]
    if hasattr(tok, "apply_chat_template") and getattr(tok, "chat_template", None):
        try:
            return tok.apply_chat_template(
                msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False
            )
        except TypeError:
            return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    return f"System: {system_msg}\n\nUser:\n{user_msg}\n\nAssistant:\n"


def find_user_turn_start(tok, system_msg: str, user_msg: str) -> int:
    """Return exact token index where user content starts (strips system prompt prefix cleanly across chat templates)."""
    p_full = build_chat_prompt(tok, system_msg, user_msg)
    p_empty = build_chat_prompt(tok, system_msg, "")
    a = tok(p_full, add_special_tokens=False).input_ids
    b = tok(p_empty, add_special_tokens=False).input_ids
    pref = 0
    lim = min(len(a), len(b))
    while pref < lim and a[pref] == b[pref]:
        pref += 1
    return pref


@torch.no_grad()
def extract_router_state(
    model: nn.Module,
    tok,
    prompt: str,
    router_layer: int,
    tail_strip: int = DEFAULT_PROMPT_TAIL_STRIP,
    prefix_strip: int = 0,
) -> torch.Tensor:
    """Extract L2-normalized mean hidden state at `router_layer` (single prefill, CPU float32)."""
    device = next(model.parameters()).device
    layers = get_decoder_layers(model)
    cap: List[torch.Tensor] = []

    def _hk(_m, _inp, out):
        h = out[0] if isinstance(out, tuple) else out
        if h.shape[1] > 1:
            st = min(max(0, int(prefix_strip)), max(0, h.shape[1] - 1))
            u_end = max(st + 1, h.shape[1] - tail_strip)
            u = F.normalize(h[0, st:u_end].float().mean(dim=0), dim=-1)
            cap.append(u.detach().cpu())
        return out

    hnd = layers[router_layer].register_forward_hook(_hk)
    try:
        ids = tok(prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
        _ = model(input_ids=ids, use_cache=False)
    finally:
        hnd.remove()
    return cap[0]


def _windowed_unit_z(
    h_slice: torch.Tensor,
    mu_bg_dev: torch.Tensor,
    window_size: int = 0,
    window_stride: int = 24,
) -> torch.Tensor:
    """Return [M, H] centered unit vectors: full-prompt mean plus optional sliding windows."""
    h_f = h_slice.float()
    t_len = h_f.shape[0]
    vecs = [F.normalize(h_f.mean(dim=0), dim=-1)]
    if window_size > 0 and t_len > window_size:
        starts = list(range(0, t_len - window_size + 1, max(1, window_stride)))
        if starts[-1] != t_len - window_size:
            starts.append(t_len - window_size)
        for st in starts:
            vecs.append(F.normalize(h_f[st : st + window_size].mean(dim=0), dim=-1))
    u_stack = torch.stack(vecs, dim=0)
    return F.normalize(u_stack - mu_bg_dev.unsqueeze(0), dim=-1)


@torch.no_grad()
def extract_router_window_states(
    model: nn.Module,
    tok,
    prompt: str,
    router_layer: int,
    tail_strip: int = DEFAULT_PROMPT_TAIL_STRIP,
    window_size: int = 48,
    window_stride: int = 24,
    prefix_strip: int = 0,
) -> List[torch.Tensor]:
    """Extract L2-normalized full + sliding-window hidden states at `router_layer` (CPU float32)."""
    device = next(model.parameters()).device
    layers = get_decoder_layers(model)
    cap: List[torch.Tensor] = []

    def _hk(_m, _inp, out):
        h = out[0] if isinstance(out, tuple) else out
        if h.shape[1] > 1:
            st = min(max(0, int(prefix_strip)), max(0, h.shape[1] - 1))
            u_end = max(st + 1, h.shape[1] - tail_strip)
            h_f = h[0, st:u_end].float()
            t_len = h_f.shape[0]
            cap.append(F.normalize(h_f.mean(dim=0), dim=-1).detach().cpu())
            if window_size > 0 and t_len > window_size:
                starts = list(range(0, t_len - window_size + 1, max(1, window_stride)))
                if starts[-1] != t_len - window_size:
                    starts.append(t_len - window_size)
                for st in starts:
                    cap.append(F.normalize(h_f[st : st + window_size].mean(dim=0), dim=-1).detach().cpu())
        return out

    hnd = layers[router_layer].register_forward_hook(_hk)
    try:
        ids = tok(prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
        _ = model(input_ids=ids, use_cache=False)
    finally:
        hnd.remove()
    return cap


def recalibrate_brick_taus_for_windows(
    brick: "ScaledDomainBrick",
    neg_window_states: Sequence[torch.Tensor],
    min_gap: float = 0.06,
) -> torch.Tensor:
    """Raise brick's per-key thresholds against windowed null states so max-over-windows never inflates false triggers."""
    mu = brick.mu_bg_dev.detach().cpu().float()
    neg_z = torch.stack([F.normalize(u.float() - mu, dim=-1) for u in neg_window_states], dim=0)
    keys = brick.keys_dev.detach().cpu().float()
    s_neg_win = (keys @ neg_z.T).max(dim=1).values
    new_taus = torch.maximum(brick.taus_dev.detach().cpu().float(), s_neg_win + min_gap)
    brick.taus_dev = new_taus.to(brick.device)
    return new_taus


def calibrate_unsupervised_keys(
    pos_states: Sequence[torch.Tensor],
    neg_states: Sequence[torch.Tensor],
    mu_bg: torch.Tensor,
    abstain_w: float = 0.60,
    min_gap: float = 0.05,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Calibrate unit-sphere centered keys & per-key abstain thresholds strictly from train positives + generic negatives."""
    pos_z = torch.stack([F.normalize(u.float() - mu_bg.float(), dim=-1) for u in pos_states], dim=0)
    neg_z = torch.stack([F.normalize(u.float() - mu_bg.float(), dim=-1) for u in neg_states], dim=0)
    n_pos = pos_z.shape[0]
    taus = []
    for i in range(n_pos):
        k = pos_z[i]
        s_neg = float((neg_z @ k).max().item())
        if n_pos > 1:
            sims = pos_z @ k
            sims[i] = -999.0
            s_pos_loo = float(sims.max().item())
        else:
            s_pos_loo = min(0.95, s_neg + 0.15)
        tau = max(s_neg + min_gap, (1.0 - abstain_w) * s_neg + abstain_w * s_pos_loo)
        taus.append(tau)
    return pos_z, torch.tensor(taus, dtype=torch.float32)


class ScaledLoRAController:
    """Device- & model-agnostic reversible WC89 MLP LoRA controller."""

    def __init__(
        self,
        model: nn.Module,
        start_layer: int,
        rank: int = 16,
        alpha: float = 32.0,
        seed: int = 42,
        target_projs: Tuple[Tuple[str, str], ...] = WC89_MLP_PROJS,
    ) -> None:
        self.model = model
        self.device = next(model.parameters()).device
        self.layers = get_decoder_layers(model)
        self.start_layer = int(start_layer)
        self.rank = int(rank)
        self.alpha = float(alpha)
        self.scale = float(alpha) / float(rank)
        self.target_projs = tuple(target_projs)
        self.handles: List = []
        self.enabled: bool = False
        self.adapters = nn.ModuleDict()

        gen = torch.Generator(device="cpu").manual_seed(seed)
        for li in range(self.start_layer, len(self.layers)):
            layer = self.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                key = f"L{li}_{proj_nm}"
                mod = nn.Module()
                a = torch.empty(lin.in_features, self.rank, dtype=torch.float32)
                nn.init.kaiming_uniform_(a, a=math.sqrt(5), generator=gen)
                b = torch.zeros(self.rank, lin.out_features, dtype=torch.float32)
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
        for li in range(self.start_layer, len(self.layers)):
            layer = self.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                mod = self.adapters[f"L{li}_{proj_nm}"]
                sc = self.scale

                def _mk(m_ref, scale_val):
                    def _hk(_m, inp, out):
                        x = inp[0]
                        delta = (x @ m_ref.A.to(x.dtype)) @ (m_ref.B.to(x.dtype) * scale_val)
                        return out + delta

                    return _hk

                self.handles.append(lin.register_forward_hook(_mk(mod, sc)))
        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False


class ScaledDomainBrick:
    """Single-pass neural-gated `.kfbrick` v3 (portable across CUDA and Apple Silicon MPS)."""

    def __init__(
        self,
        model: nn.Module,
        ctrl: ScaledLoRAController,
        router_layer: int,
        mu_bg: torch.Tensor,
        keys: torch.Tensor,
        taus: torch.Tensor,
        model_id: str = "",
        brick_name: str = "brick",
        source_host: str = "",
        sha256: str = "",
        sign: float = 1.0,
        gate_enabled: bool = True,
        tail_strip: int = DEFAULT_PROMPT_TAIL_STRIP,
        router_user_only: bool = False,
        fisher_diag: Optional[Dict[str, torch.Tensor]] = None,
    ) -> None:
        self.model = model
        self.layers = get_decoder_layers(model)
        self.device = next(model.parameters()).device
        self.ctrl = ctrl
        self.ctrl.disable()
        self.router_layer = int(router_layer)
        self.mu_bg_dev = mu_bg.float().to(self.device)
        self.keys_dev = keys.float().to(self.device)
        self.taus_dev = taus.float().to(self.device)
        self.model_id = model_id
        self.brick_name = brick_name
        self.source_host = source_host or f"{platform.system().lower()}_{platform.machine().lower()}_{self.device.type}"
        self.sha256 = sha256
        self.sign = float(sign)
        self.gate_enabled = bool(gate_enabled)
        self.tail_strip = int(tail_strip)
        self.router_user_only = bool(router_user_only)
        self.fisher_diag = (
            {k: v.detach().cpu().float() for k, v in fisher_diag.items()} if fisher_diag is not None else None
        )
        self._fast_dtype: Optional[torch.dtype] = None
        self._fast_ab: Dict[str, Tuple[torch.Tensor, torch.Tensor]] = {}
        self.handles: List = []
        self.enabled: bool = False
        self.gate_fired: bool = False
        self.gate_fired_vec: Optional[torch.Tensor] = None
        self.batch_attention_mask: Optional[torch.Tensor] = None
        self.last_margin: float = -999.0
        self.gate_history: List[Tuple[bool, float]] = []

    def get_fast_ab(self, key_nm: str, dtype: torch.dtype) -> Tuple[torch.Tensor, torch.Tensor]:
        """Cache target-dtype (A, B) views on device so decode hooks avoid 102 bf16<->fp32 casts/tok."""
        if self._fast_dtype != dtype or key_nm not in self._fast_ab:
            if self._fast_dtype != dtype:
                self._fast_ab.clear()
                self._fast_dtype = dtype
            mod = self.ctrl.adapters[key_nm]
            self._fast_ab[key_nm] = (mod.A.detach().to(dtype), mod.B.detach().to(dtype))
        return self._fast_ab[key_nm]

    def set_batch_mask(self, attention_mask: Optional[torch.Tensor]) -> None:
        self.batch_attention_mask = attention_mask

    def set_sign(self, sign: float) -> None:
        self.sign = float(sign)

    def set_gate_enabled(self, gate_enabled: bool) -> None:
        self.gate_enabled = bool(gate_enabled)

    def reset_history(self) -> None:
        self.gate_history.clear()
        self.gate_fired = False
        self.gate_fired_vec = None
        self.batch_attention_mask = None
        self.last_margin = -999.0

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
                        self.gate_fired, self.last_margin = False, -999.0
                    elif not self.gate_enabled:
                        self.gate_fired, self.last_margin = True, 999.0
                    else:
                        u_end = max(1, seq_len - self.tail_strip)
                        u = F.normalize(h[0, :u_end].float().mean(dim=0), dim=-1)
                        z = F.normalize(u - self.mu_bg_dev, dim=-1)
                        mg = float(((z @ self.keys_dev.T) - self.taus_dev).max().item())
                        self.gate_fired, self.last_margin = (mg > 0.0), mg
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
                            u_end_b = max(st_b + 1, en_b - self.tail_strip)
                            u_b = F.normalize(h[bi, st_b:u_end_b].float().mean(dim=0), dim=-1)
                            z_b = F.normalize(u_b - self.mu_bg_dev, dim=-1)
                            mg_b = float(((z_b @ self.keys_dev.T) - self.taus_dev).max().item())
                            f_b = mg_b > 0.0
                        fired_list.append(1.0 if f_b else 0.0)
                        self.gate_history.append((f_b, round(mg_b, 4)))
                        self.last_margin = mg_b
                    self.gate_fired = any(x > 0.5 for x in fired_list)
                    self.gate_fired_vec = torch.tensor(fired_list, device=h.device, dtype=torch.float32).view(bsz, 1, 1)
            return out

        self.handles.append(self.layers[self.router_layer].register_forward_hook(_gate_hook))
        for li in range(self.ctrl.start_layer, len(self.layers)):
            layer = self.layers[li]
            for block_nm, proj_nm in self.ctrl.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                k_name = f"L{li}_{proj_nm}"

                def _mk(key_nm: str):
                    def _hk(_m, inp, out):
                        if (not self.gate_fired) or self.sign == 0.0:
                            return out
                        mod = self.ctrl.adapters[key_nm]
                        x = inp[0]
                        delta = (x.float() @ mod.A) @ (mod.B * (self.ctrl.scale * self.sign))
                        if self.gate_fired_vec is not None:
                            gv = self.gate_fired_vec
                            if x.shape[0] != gv.shape[0] and x.shape[0] % gv.shape[0] == 0:
                                gv = gv.repeat_interleave(x.shape[0] // gv.shape[0], dim=0)
                            delta = delta * gv
                        return out + delta.to(out.dtype)

                    return _hk

                self.handles.append(lin.register_forward_hook(_mk(k_name)))
        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False
        self.gate_fired = False


def save_scaled_kfbrick(
    path: Path,
    brick: ScaledDomainBrick,
    cycle_num: int = 1,
    abstain_w: float = 0.60,
    extra_meta: Optional[Dict] = None,
) -> str:
    """Serialize portable cross-hardware `.kfbrick` v3 binary and return SHA-256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    sd = {k: v.detach().cpu().float() for k, v in brick.ctrl.adapters.state_dict().items()}
    fd_fp16 = (
        {k: v.detach().cpu().to(torch.float16) for k, v in brick.fisher_diag.items()}
        if brick.fisher_diag is not None
        else None
    )
    payload = {
        "format": "kingfisher_domain_kfbrick_v3",
        "model_id": brick.model_id,
        "brick_name": brick.brick_name,
        "source_host": brick.source_host,
        "cycle": int(cycle_num),
        "router_layer": int(brick.router_layer),
        "start_layer": int(brick.ctrl.start_layer),
        "rank": int(brick.ctrl.rank),
        "alpha": float(brick.ctrl.alpha),
        "target_projs": [list(x) for x in brick.ctrl.target_projs],
        "tail_strip": int(brick.tail_strip),
        "router_user_only": bool(brick.router_user_only),
        "abstain_w": float(abstain_w),
        "mu_bg": brick.mu_bg_dev.detach().cpu().float(),
        "keys": brick.keys_dev.detach().cpu().float(),
        "taus": brick.taus_dev.detach().cpu().float(),
        "state_dict": sd,
        "fisher_diag": fd_fp16,
        "meta": extra_meta or {},
    }
    torch.save(payload, path)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    brick.sha256 = sha
    return sha


def load_scaled_kfbrick(
    path: Path,
    model: nn.Module,
    expected_sha256: Optional[str] = None,
    sign: float = 1.0,
    gate_enabled: bool = True,
    nocache: bool = False,
) -> Tuple[ScaledDomainBrick, str, float, Dict]:
    """Cold-load portable `.kfbrick` v3 from NVMe with SHA-256 verification and timing."""
    import io
    t0 = time.perf_counter()
    if not path.is_file():
        raise ValueError(f"brick path is not a regular file: {path}")
    max_brick_bytes = 512 * 1024 * 1024
    if path.stat().st_size > max_brick_bytes:
        raise ValueError(f"brick file exceeds 512 MiB safety limit: {path.stat().st_size} bytes")
    if nocache and platform.system() == "Darwin":
        import fcntl
        with open(path, "rb") as f:
            fcntl.fcntl(f.fileno(), 48, 1)  # macOS F_NOCACHE: bypass unified buffer cache
            raw = f.read()
    else:
        raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and sha != expected_sha256:
        raise ValueError(f"SHA-256 mismatch on {path}: {sha} != {expected_sha256}")
    payload = torch.load(io.BytesIO(raw), map_location="cpu", weights_only=True)
    tp = tuple((a, b) for a, b in payload["target_projs"])
    ctrl = ScaledLoRAController(
        model,
        start_layer=int(payload["start_layer"]),
        rank=int(payload["rank"]),
        alpha=float(payload["alpha"]),
        target_projs=tp,
    )
    ctrl.adapters.load_state_dict({k: v.to(ctrl.device) for k, v in payload["state_dict"].items()})
    raw_fd = payload.get("fisher_diag")
    fd_fp32 = {k: v.float() for k, v in raw_fd.items()} if raw_fd is not None else None
    brick = ScaledDomainBrick(
        model=model,
        ctrl=ctrl,
        router_layer=int(payload["router_layer"]),
        mu_bg=payload["mu_bg"].float(),
        keys=payload["keys"].float(),
        taus=payload["taus"].float(),
        model_id=str(payload.get("model_id", "")),
        brick_name=str(payload.get("brick_name", path.stem)),
        source_host=str(payload.get("source_host", "unknown")),
        sha256=sha,
        sign=sign,
        gate_enabled=gate_enabled,
        tail_strip=int(payload.get("tail_strip", DEFAULT_PROMPT_TAIL_STRIP)),
        router_user_only=bool(payload.get("router_user_only", False)),
        fisher_diag=fd_fp32,
    )
    swap_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return brick, sha, swap_ms, dict(payload.get("meta", {}))


class ScaledMultiBrickRouter:
    """Single-pass additive neural router over `N` heterogeneous `.kfbrick` v3 bricks (e.g. CUDA + MPS)."""

    def __init__(
        self,
        model: nn.Module,
        router_layer: int,
        start_layer: int,
        mu_bg: torch.Tensor,
        target_projs: Tuple[Tuple[str, str], ...] = WC89_MLP_PROJS,
        tail_strip: int = DEFAULT_PROMPT_TAIL_STRIP,
        top_k: int = 2,
        second_margin_ratio: float = 0.0,
        cross_brick_guard: bool = True,
        window_size: int = 0,
        window_stride: int = 24,
    ) -> None:
        self.model = model
        self.layers = get_decoder_layers(model)
        self.device = next(model.parameters()).device
        self.router_layer = int(router_layer)
        self.start_layer = int(start_layer)
        self.mu_bg_dev = mu_bg.float().to(self.device)
        self.target_projs = tuple(target_projs)
        self.tail_strip = int(tail_strip)
        self.top_k = int(top_k)
        self.second_margin_ratio = float(second_margin_ratio)
        self.cross_brick_guard = bool(cross_brick_guard)
        self.window_size = int(window_size)
        self.window_stride = int(window_stride)
        self.bricks: Dict[str, ScaledDomainBrick] = {}
        self.eff_taus: Dict[str, torch.Tensor] = {}
        self.handles: List = []
        self.enabled: bool = False
        self.active_names: List[str] = []
        self.active_masks_by_name: Dict[str, torch.Tensor] = {}
        self.batch_attention_mask: Optional[torch.Tensor] = None
        self.prompt_prefix_strip: int = 0
        self.forced_names: Optional[List[str]] = None
        self.last_margins: Dict[str, float] = {}
        self.route_history: List[Tuple[List[str], Dict[str, float]]] = []

    def set_prompt_prefix_strip(self, prefix_strip: int) -> None:
        self.prompt_prefix_strip = max(0, int(prefix_strip))

    def set_forced_bricks(self, names: Optional[Sequence[str]]) -> None:
        """Force specific mounted bricks for the next call (still computes honest L18 margins and respects sign==0)."""
        self.forced_names = list(names) if names else None

    def _select_active(self, scored: List[Tuple[float, str]]) -> List[str]:
        """Relative-margin Top-K MoE brick selection: prevents 3-5x collision on 1-bug prompts while allowing 2-bug co-activation."""
        if not scored:
            return []
        scored.sort(key=lambda x: (-x[0], x[1]))
        chosen = [scored[0][1]]
        if self.top_k >= 2 and len(scored) >= 2:
            m1 = scored[0][0]
            for mg, nm in scored[1 : self.top_k]:
                if mg >= self.second_margin_ratio * m1:
                    chosen.append(nm)
        return sorted(chosen)

    def set_batch_mask(self, attention_mask: Optional[torch.Tensor]) -> None:
        self.batch_attention_mask = attention_mask

    def _recompute_eff_taus(self) -> None:
        """Zero-parameter cross-brick Voronoi guard over ACTIVE (sign != 0) bricks only: dormant bricks never distort solo baselines."""
        self.eff_taus = {}
        for nm, br in self.bricks.items():
            other_active = [o.keys_dev for onm, o in self.bricks.items() if onm != nm and o.sign != 0.0]
            if self.cross_brick_guard and br.sign != 0.0 and other_active:
                other_keys = torch.cat(other_active, dim=0)
                cross_max = (br.keys_dev @ other_keys.T).max(dim=1).values
                self.eff_taus[nm] = torch.maximum(br.taus_dev, cross_max)
            else:
                self.eff_taus[nm] = br.taus_dev

    def mount(self, name: str, brick: ScaledDomainBrick) -> None:
        brick.disable()
        brick.ctrl.disable()
        self.bricks[name] = brick
        self._recompute_eff_taus()

    def set_sign(self, name: str, sign: float) -> None:
        self.bricks[name].set_sign(sign)
        self._recompute_eff_taus()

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
                    u_end = max(1, seq_len - self.tail_strip)
                    z_full = _windowed_unit_z(h[0, :u_end], self.mu_bg_dev, self.window_size, self.window_stride)
                    z_user = None
                    if self.prompt_prefix_strip > 0 and self.prompt_prefix_strip < u_end:
                        z_user = _windowed_unit_z(h[0, self.prompt_prefix_strip : u_end], self.mu_bg_dev, self.window_size, self.window_stride)
                    scored: List[Tuple[float, str]] = []
                    mgs: Dict[str, float] = {}
                    for nm, br in sorted(self.bricks.items()):
                        if br.sign == 0.0:
                            mgs[nm] = -999.0
                            continue
                        if not br.gate_enabled:
                            scored.append((999.0, nm))
                            mgs[nm] = 999.0
                            continue
                        z_use = z_user if (br.router_user_only and z_user is not None) else z_full
                        taus_nm = self.eff_taus.get(nm, br.taus_dev)
                        mg = float(((z_use @ br.keys_dev.T) - taus_nm.unsqueeze(0)).max().item())
                        mgs[nm] = round(mg, 4)
                        if mg > 0.0:
                            scored.append((mg, nm))
                    if self.forced_names is not None:
                        act = sorted(
                            nm for nm in self.forced_names
                            if nm in self.bricks and self.bricks[nm].sign != 0.0
                        )
                    else:
                        act = self._select_active(scored)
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
                        u_end_b = max(st_b + 1, en_b - self.tail_strip)
                        z_mat_b = _windowed_unit_z(h[bi, st_b:u_end_b], self.mu_bg_dev, self.window_size, self.window_stride)
                        scored_b: List[Tuple[float, str]] = []
                        mgs_b: Dict[str, float] = {}
                        for nm, br in sorted(self.bricks.items()):
                            if br.sign == 0.0:
                                mgs_b[nm] = -999.0
                                continue
                            if not br.gate_enabled:
                                scored_b.append((999.0, nm))
                                mgs_b[nm] = 999.0
                                continue
                            taus_nm = self.eff_taus.get(nm, br.taus_dev)
                            mg = float(((z_mat_b @ br.keys_dev.T) - taus_nm.unsqueeze(0)).max().item())
                            mgs_b[nm] = round(mg, 4)
                            if mg > 0.0:
                                scored_b.append((mg, nm))
                        act_b = self._select_active(scored_b)
                        act_set = set(act_b)
                        any_act.update(act_set)
                        for nm in per_name_flags:
                            per_name_flags[nm].append(1.0 if nm in act_set else 0.0)
                        self.last_margins = mgs_b
                        self.route_history.append((act_b, mgs_b))
                    self.active_names = sorted(any_act)
                    self.active_masks_by_name = {
                        nm: torch.tensor(vals, device=h.device, dtype=torch.float32).view(bsz, 1, 1)
                        for nm, vals in per_name_flags.items()
                        if nm in any_act
                    }
            return out

        self.handles.append(self.layers[self.router_layer].register_forward_hook(_gate_hook))
        for li in range(self.start_layer, len(self.layers)):
            layer = self.layers[li]
            for block_nm, proj_nm in self.target_projs:
                lin = getattr(getattr(layer, block_nm), proj_nm)
                k_name = f"L{li}_{proj_nm}"

                def _mk(key_nm: str):
                    def _hk(_m, inp, out):
                        if not self.active_names:
                            return out
                        x = inp[0]
                        dt = out.dtype
                        total_delta = None
                        for nm in self.active_names:
                            br = self.bricks.get(nm)
                            if br is None or br.sign == 0.0:
                                continue
                            # Fast bottleneck multiply in model dtype: avoids [R, O] alloc and 2x fp32 casts per layer
                            a_d, b_d = br.get_fast_ab(key_nm, dt)
                            d = ((x @ a_d) * (br.ctrl.scale * br.sign)) @ b_d
                            mv = self.active_masks_by_name.get(nm)
                            if mv is not None:
                                if x.shape[0] != mv.shape[0] and x.shape[0] % mv.shape[0] == 0:
                                    mv = mv.repeat_interleave(x.shape[0] // mv.shape[0], dim=0)
                                d = d * mv.to(dt)
                            total_delta = d if total_delta is None else (total_delta + d)
                        if total_delta is None:
                            return out
                        return out + total_delta

                    return _hk

                self.handles.append(lin.register_forward_hook(_mk(k_name)))
        self.enabled = True

    def disable(self) -> None:
        for h in self.handles:
            h.remove()
        self.handles.clear()
        self.enabled = False
        self.active_names = []


def train_online_ewc_scaled(
    model: nn.Module,
    tok,
    controller: ScaledLoRAController,
    prompt_completion_pairs: Sequence[Tuple[str, str]],
    bg_kl_prompts: Sequence[str],
    rust_self_kl: Optional[Sequence[Tuple[str, str]]] = None,
    kl_from_current: bool = False,
    anchor_sd: Optional[Dict[str, torch.Tensor]] = None,
    fisher_prev: Optional[Dict[str, torch.Tensor]] = None,
    epochs: int = 4,
    lr: float = 2.2e-4,
    lambda_kl: float = 4.0,
    lambda_rust_kl: float = 3.0,
    lambda_ewc: float = 0.10,
    ewc_gamma: float = 0.90,
    grad_accum: int = 4,
    seed: int = 42,
    lm_chunk: int = 32,
) -> Tuple[Dict, Dict[str, torch.Tensor]]:
    """Zero-replay Dual-KL (English + completion-token Rust Self-KL) + Online-EWC sleep consolidation.

    Uses chunked `lm_head` backward (`lm_chunk=32`) via `model.model(...)[0]` + `model.lm_head(...)`,
    keeping peak vocab projection memory < 40 MiB even on 248k-vocab Qwen3.5-4B across BOTH CUDA and MPS.
    When `kl_from_current=True`, precomputes Rust completion reference logits WITH the pre-cycle adapter
    enabled on unlabeled generic Rust repair completions (`rust_self_kl`), preserving both base general
    Rust and prior admitted cycles without replaying any prior training example.
    """
    t0 = time.perf_counter()
    device = controller.device
    backbone = model.model
    lm_head = model.lm_head

    # 1. Precompute English KL reference logits from frozen Gen 0 (adapter disabled)
    controller.disable()
    bg_refs: List[Tuple[torch.Tensor, torch.Tensor, int]] = []
    with torch.no_grad():
        for txt in bg_kl_prompts:
            ids = tok(txt, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
            t_win = min(32, ids.shape[1])
            h_e = backbone(input_ids=ids, use_cache=False)[0][:, -t_win:, :]
            logits = lm_head(h_e).float()
            probs = F.softmax(logits.reshape(-1, logits.shape[-1]), dim=-1).detach().cpu()
            bg_refs.append((ids.cpu(), probs, t_win))
            del ids, h_e, logits

    # 2. Precompute Generic-Rust COMPLETION Self-KL reference logits (frozen Gen 0 on C1; pre-cycle adapter on C>=2!)
    rust_refs: List[Tuple[torch.Tensor, int, torch.Tensor]] = []
    if rust_self_kl and lambda_rust_kl > 0.0:
        if kl_from_current:
            controller.enable()
        with torch.no_grad():
            for p_txt, gen_txt in rust_self_kl:
                p_ids = tok.encode(p_txt, add_special_tokens=False)
                g_ids = tok.encode(gen_txt, add_special_tokens=False)
                if len(g_ids) < 3:
                    continue
                f_t = torch.tensor([p_ids + g_ids], dtype=torch.long, device=device)
                h_r = backbone(input_ids=f_t, use_cache=False)[0][:, len(p_ids) - 1 : -1, :]
                p_chunks: List[torch.Tensor] = []
                for s0 in range(0, h_r.shape[1], lm_chunk):
                    lg_c = lm_head(h_r[:, s0 : s0 + lm_chunk, :]).float()
                    p_chunks.append(F.softmax(lg_c.reshape(-1, lg_c.shape[-1]), dim=-1).detach().cpu())
                    del lg_c
                rust_refs.append((f_t.cpu(), len(p_ids), torch.cat(p_chunks, dim=0)))
                del f_t, h_r, p_chunks
        controller.disable()
    empty_device_cache(device)

    eos_s = tok.eos_token or ""
    samples: List[Tuple[torch.Tensor, int]] = []
    for prompt, completion in prompt_completion_pairs:
        p_ids = tok.encode(prompt, add_special_tokens=False)
        c_ids = tok.encode(completion + eos_s, add_special_tokens=False)
        if not c_ids:
            continue
        full = torch.tensor([p_ids + c_ids], dtype=torch.long)
        samples.append((full, len(p_ids)))

    if not samples:
        return {"trained": False, "reason": "no_samples"}, fisher_prev or {}

    def _chunked_ce_backward(h_slice: torch.Tensor, targets: torch.Tensor, scale: float) -> float:
        """Exact completion-only CE with chunked `lm_head` backward (< 40 MiB peak on 248k vocab)."""
        t_len = int(targets.shape[0])
        h_det = h_slice.detach()
        h_grad = torch.zeros_like(h_det)
        total_loss = 0.0
        for s0 in range(0, t_len, lm_chunk):
            s1 = min(t_len, s0 + lm_chunk)
            hc = h_det[:, s0:s1, :].detach().requires_grad_(True)
            lg = lm_head(hc).float()
            loss_c = F.cross_entropy(lg.reshape(-1, lg.shape[-1]), targets[s0:s1], reduction="sum") / float(t_len)
            total_loss += float(loss_c.item())
            (loss_c * scale).backward()
            h_grad[:, s0:s1, :] = hc.grad
            del hc, lg, loss_c
        h_slice.backward(h_grad)
        return total_loss

    def _chunked_kl_backward(h_slice: torch.Tensor, ref_probs_cpu: torch.Tensor, scale: float) -> float:
        """Exact batchmean KL with chunked `lm_head` backward (< 40 MiB peak on 248k vocab)."""
        t_len = int(h_slice.shape[1])
        h_det = h_slice.detach()
        h_grad = torch.zeros_like(h_det)
        total_kl = 0.0
        for s0 in range(0, t_len, lm_chunk):
            s1 = min(t_len, s0 + lm_chunk)
            hc = h_det[:, s0:s1, :].detach().requires_grad_(True)
            lg = lm_head(hc).float()
            ref_c = ref_probs_cpu[s0:s1].to(device)
            kl_c = F.kl_div(F.log_softmax(lg.reshape(-1, lg.shape[-1]), dim=-1), ref_c, reduction="sum") / float(t_len)
            total_kl += float(kl_c.item())
            (kl_c * scale).backward()
            h_grad[:, s0:s1, :] = hc.grad
            del hc, lg, ref_c, kl_c
        h_slice.backward(h_grad)
        return total_kl

    anchor_dev = (
        {k: v.detach().float().to(device) for k, v in anchor_sd.items()} if anchor_sd is not None else None
    )
    fisher_dev = (
        {k: v.detach().float().to(device) for k, v in fisher_prev.items()} if fisher_prev is not None else None
    )

    controller.enable()
    named_params = dict(controller.adapters.named_parameters())
    opt = torch.optim.AdamW(controller.parameters(), lr=lr, weight_decay=0.01)
    total_opt_steps = max(1, math.ceil((len(samples) * epochs) / grad_accum))
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=total_opt_steps, eta_min=lr * 0.1)

    rng = random.Random(seed)
    ce_hist: List[float] = []
    kl_hist: List[float] = []
    rkl_hist: List[float] = []
    ewc_hist: List[float] = []
    micro_step = 0
    opt_steps = 0

    opt.zero_grad(set_to_none=True)
    with torch.enable_grad():
        for _ep in range(epochs):
            order = list(range(len(samples)))
            rng.shuffle(order)
            for idx in order:
                full_ids_c, p_len = samples[idx]
                full_ids = full_ids_c.to(device)
                h_f = backbone(input_ids=full_ids, use_cache=False)[0][:, max(0, p_len - 1) : -1, :]
                ce_val = _chunked_ce_backward(h_f, full_ids[0, max(0, p_len - 1) + 1 :], scale=1.0 / float(grad_accum))
                del full_ids, h_f
                if device.type == "cuda":
                    torch.cuda.empty_cache()

                bg_ids_c, bg_p0_c, t_win = bg_refs[micro_step % len(bg_refs)]
                h_e = backbone(input_ids=bg_ids_c.to(device), use_cache=False)[0][:, -t_win:, :]
                kl_val = _chunked_kl_backward(h_e, bg_p0_c, scale=float(lambda_kl) / float(grad_accum))
                del h_e

                rkl_val = 0.0
                if rust_refs and lambda_rust_kl > 0.0:
                    r_ids_c, r_plen, r_p0_c = rust_refs[micro_step % len(rust_refs)]
                    h_r = backbone(input_ids=r_ids_c.to(device), use_cache=False)[0][:, r_plen - 1 : -1, :]
                    rkl_val = _chunked_kl_backward(h_r, r_p0_c, scale=float(lambda_rust_kl) / float(grad_accum))
                    del h_r

                ewc_val = 0.0
                if anchor_dev is not None and fisher_dev is not None and lambda_ewc > 0.0:
                    ewc_loss = torch.zeros((), device=device, dtype=torch.float32)
                    for k, p in named_params.items():
                        diff = p - anchor_dev[k]
                        ewc_loss = ewc_loss + (fisher_dev[k] * diff * diff).sum()
                    ewc_val = float(ewc_loss.item())
                    ((lambda_ewc * ewc_loss) / grad_accum).backward()
                    del ewc_loss

                ce_hist.append(ce_val)
                kl_hist.append(kl_val)
                rkl_hist.append(rkl_val)
                ewc_hist.append(ewc_val)
                micro_step += 1

                if micro_step % grad_accum == 0:
                    torch.nn.utils.clip_grad_norm_(controller.parameters(), 1.0)
                    opt.step()
                    sched.step()
                    opt.zero_grad(set_to_none=True)
                    if device.type == "mps":
                        torch.mps.empty_cache()
                    opt_steps += 1

        if micro_step % grad_accum != 0:
            torch.nn.utils.clip_grad_norm_(controller.parameters(), 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
            opt_steps += 1

        # Diagonal empirical Fisher update on current cycle's samples ONLY (0 replay!)
        f_cur = {k: torch.zeros_like(p, dtype=torch.float32) for k, p in named_params.items()}
        for full_ids_c, p_len in samples:
            opt.zero_grad(set_to_none=True)
            full_ids = full_ids_c.to(device)
            h_f = backbone(input_ids=full_ids, use_cache=False)[0][:, max(0, p_len - 1) : -1, :]
            _chunked_ce_backward(h_f, full_ids[0, max(0, p_len - 1) + 1 :], scale=1.0)
            del full_ids, h_f
            for k, p in named_params.items():
                if p.grad is not None:
                    f_cur[k].add_(p.grad.detach().float() ** 2)
        opt.zero_grad(set_to_none=True)
        for k in f_cur:
            f_cur[k].div_(float(len(samples)))
        f_mean = float(sum(v.mean().item() for v in f_cur.values()) / max(1, len(f_cur)))
        if f_mean > 0.0:
            for k in f_cur:
                f_cur[k].div_(f_mean)
        f_new: Dict[str, torch.Tensor] = {}
        for k in f_cur:
            if fisher_dev is not None and k in fisher_dev:
                f_new[k] = (ewc_gamma * fisher_dev[k] + f_cur[k]).detach().cpu()
            else:
                f_new[k] = f_cur[k].detach().cpu()

    empty_device_cache(device)
    sync_device(device)
    stats = {
        "trained": True,
        "device": str(device),
        "num_samples": len(samples),
        "num_rust_kl_seqs": len(rust_refs),
        "epochs": epochs,
        "opt_steps": opt_steps,
        "lora_params": controller.num_params(),
        "ce_first": round(ce_hist[0], 4),
        "ce_last": round(ce_hist[-1], 4),
        "kl_last": round(kl_hist[-1], 5),
        "rust_kl_last": round(rkl_hist[-1], 5),
        "ewc_last": round(ewc_hist[-1], 5),
        "wall_s": round(time.perf_counter() - t0, 2),
    }
    return stats, f_new
