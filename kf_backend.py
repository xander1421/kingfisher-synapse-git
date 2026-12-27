#!/usr/bin/env python3
"""Persistent NDJSON tensor backend supervised by Rust `kf serve`.

Wraps the audited `kfbrick_scaled.py` engine for CUDA (Linux) and Metal MPS (Mac).
FD 1 is duplicated BEFORE importing PyTorch/Transformers and redirected to stderr so
no native C/CUDA/library stdout write can ever shift NDJSON IPC framing.
"""
from __future__ import annotations

import os
import sys

# Reserve real IPC fd BEFORE any third-party imports (A7-M4: prevents stray C/CUDA fd-1 output!)
_IPC_FD = os.dup(1)
os.dup2(2, 1)
_IPC_OUT = os.fdopen(_IPC_FD, "w", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr

import json
import math
import platform
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import torch
import torch.nn.functional as F

REPO_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO_DIR))
sys.path.insert(0, str(REPO_DIR / "s283_kflo2"))

from kfbrick_scaled import (
    ScaledMultiBrickRouter,
    build_chat_prompt,
    default_layer_split,
    find_user_turn_start,
    get_decoder_layers,
    load_scaled_kfbrick,
    load_scaled_model,
    sync_device,
)
from pack_kfbrick_to_kflo2 import pack_bricks, to_q24_i32


def _eprint(msg: str) -> None:
    sys.stderr.write(f"[kf_backend] {msg}\n")
    sys.stderr.flush()


def _sanitize_json(obj: Any) -> Any:
    """Replace NaN/Inf floats with None recursively so strict RFC 8259 JSON never breaks Rust IPC."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_json(v) for v in obj]
    return obj


def _parse_strict_sign(req: Dict[str, Any], default: Optional[int] = None) -> tuple[Optional[int], Optional[str]]:
    if "sign" not in req or req["sign"] is None:
        if default is not None:
            return default, None
        return None, "sign is required and must be exact integer -1, 0, or 1"
    raw = req["sign"]
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None, f"sign must be exact integer -1, 0, or 1 (got {type(raw).__name__}: {raw!r})"
    if raw not in (-1, 0, 1):
        return None, f"sign must be -1, 0, or 1 (got {raw})"
    return raw, None


class KfBackend:
    def __init__(self) -> None:
        self.model = None
        self.tok = None
        self.device = None
        self.router: Optional[ScaledMultiBrickRouter] = None
        self.model_id: str = ""
        self.model_path: str = ""
        self.gate_mode: str = "mean"
        self.window_size: int = 48
        self.window_stride: int = 24
        self.n_layers: int = 0
        self.router_layer: int = 18
        self.start_layer: int = 19
        self.brick_paths: Dict[str, str] = {}
        self.brick_meta: Dict[str, Dict[str, Any]] = {}

    def _ensure_router(self, mu_bg: torch.Tensor) -> None:
        if self.router is None:
            ws = self.window_size if self.gate_mode == "window" else 0
            if ws > 0:
                _eprint("WARNING: gate_mode=window active on mounted bricks without null-window tau recalibration")
            self.router = ScaledMultiBrickRouter(
                self.model,
                router_layer=self.router_layer,
                start_layer=self.start_layer,
                mu_bg=mu_bg.detach().cpu().float(),
                top_k=2,
                second_margin_ratio=0.0,
                cross_brick_guard=True,
                window_size=ws,
                window_stride=self.window_stride,
            )
            self.router.enable()

    def cmd_init(self, req: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self.model_id = str(req.get("model_id") or "Qwen/Qwen3-4B")
        self.model_path = str(req.get("model_path") or os.environ.get("KF_MODEL_PATH") or self.model_id)
        dev_str = str(req.get("device") or "auto")
        self.gate_mode = str(req.get("gate_mode") or "mean")
        self.window_size = int(req.get("window_size") or 48)
        self.window_stride = int(req.get("window_stride") or 24)
        _eprint(f"Loading anchor {self.model_path} on device={dev_str} (gate_mode={self.gate_mode})")
        self.model, self.tok, self.device = load_scaled_model(self.model_path, dev_str)
        layers = get_decoder_layers(self.model)
        self.n_layers = len(layers)
        self.router_layer, self.start_layer = default_layer_split(len(layers))
        sync_device(self.device)
        load_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "ok": True,
            "model_id": self.model_id,
            "model_path": self.model_path,
            "device": str(self.device),
            "host": f"{platform.system().lower()}_{platform.machine().lower()}",
            "n_layers": len(layers),
            "router_layer": self.router_layer,
            "start_layer": self.start_layer,
            "gate_mode": self.gate_mode,
            "load_ms": load_ms,
        }

    def cmd_mount(self, req: Dict[str, Any]) -> Dict[str, Any]:
        if self.model is None:
            return {"ok": False, "error": "anchor not initialized"}
        name = str(req.get("name") or "").strip()
        path_str = str(req.get("path") or "").strip()
        if not name or not path_str:
            return {"ok": False, "error": "name and path are required"}
        p = Path(path_str)
        if not p.is_file():
            return {"ok": False, "error": f"brick file not found or not a regular file: {p}"}
        if p.suffix != ".kfbrick":
            return {"ok": False, "error": f"brick path must end with .kfbrick: {p}"}
        if p.stat().st_size > 512 * 1024 * 1024:
            return {"ok": False, "error": f"brick file exceeds 512 MiB limit: {p}"}
        expected_sha = req.get("sha256")
        if expected_sha is not None:
            expected_sha = str(expected_sha).strip() or None
        sign, s_err = _parse_strict_sign(req, default=1)
        if s_err is not None or sign is None:
            return {"ok": False, "error": s_err or "invalid sign"}
        nocache = bool(req.get("nocache", False))
        try:
            # Peek compatibility metadata before mounting (A7-M18)
            pl = torch.load(p, map_location="cpu", weights_only=True)
            br_model = str(pl.get("model_id") or "")
            br_rl = int(pl.get("router_layer", self.router_layer))
            br_sl = int(pl.get("start_layer", self.start_layer))
            if br_model and self.model_id and br_model != self.model_id:
                return {"ok": False, "error": f"brick model_id mismatch: brick={br_model!r} != anchor={self.model_id!r}"}
            if br_rl != self.router_layer or br_sl != self.start_layer:
                return {"ok": False, "error": f"brick layer split ({br_rl}/{br_sl}) != anchor ({self.router_layer}/{self.start_layer})"}
            del pl
            brick, sha, swap_ms, meta = load_scaled_kfbrick(
                p, self.model, expected_sha256=expected_sha, sign=float(sign), nocache=nocache
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}
        self._ensure_router(brick.mu_bg_dev)
        assert self.router is not None
        self.router.mount(name, brick)
        self.brick_paths[name] = str(p.resolve())
        self.brick_meta[name] = {
            "rank": int(brick.ctrl.rank),
            "n_keys": int(brick.keys_dev.shape[0]),
            "source_host": brick.source_host,
            "size_bytes": p.stat().st_size,
            "meta_keys": sorted(list(meta.keys())),
        }
        return {
            "ok": True,
            "name": name,
            "path": self.brick_paths[name],
            "sha256": sha,
            "sign": sign,
            "swap_ms": swap_ms,
            "rank": int(brick.ctrl.rank),
            "n_keys": int(brick.keys_dev.shape[0]),
            "source_host": brick.source_host,
        }

    def cmd_set_sign(self, req: Dict[str, Any]) -> Dict[str, Any]:
        if self.router is None:
            return {"ok": False, "error": "no bricks mounted"}
        name = str(req.get("name") or "").strip()
        if name not in self.router.bricks:
            return {"ok": False, "error": f"brick not mounted: {name}"}
        sign, s_err = _parse_strict_sign(req, default=None)
        if s_err is not None or sign is None:
            return {"ok": False, "error": s_err or "invalid sign"}
        sync_device(self.device)
        t0 = time.perf_counter()
        self.router.set_sign(name, float(sign))
        sync_device(self.device)
        toggle_ms = round((time.perf_counter() - t0) * 1000.0, 4)
        return {"ok": True, "name": name, "sign": sign, "toggle_ms": toggle_ms}

    def cmd_unmount(self, req: Dict[str, Any]) -> Dict[str, Any]:
        if self.router is None:
            return {"ok": False, "error": "no bricks mounted"}
        name = str(req.get("name") or "").strip()
        if name not in self.router.bricks:
            return {"ok": False, "error": f"brick not mounted: {name}"}
        del self.router.bricks[name]
        self.brick_paths.pop(name, None)
        self.brick_meta.pop(name, None)
        self.router._recompute_eff_taus()
        return {"ok": True, "name": name, "mounted_count": len(self.router.bricks)}

    def cmd_list(self, _req: Dict[str, Any]) -> Dict[str, Any]:
        bricks_out: List[Dict[str, Any]] = []
        if self.router is not None:
            for nm in sorted(self.router.bricks.keys()):
                br = self.router.bricks[nm]
                info = self.brick_meta.get(nm, {})
                bricks_out.append({
                    "name": nm,
                    "path": self.brick_paths.get(nm, ""),
                    "sha256": br.sha256,
                    "sign": int(round(br.sign)),
                    "rank": int(br.ctrl.rank),
                    "n_keys": int(br.keys_dev.shape[0]),
                    "source_host": br.source_host,
                    "router_user_only": bool(br.router_user_only),
                    "size_bytes": info.get("size_bytes", 0),
                    "last_margin": self.router.last_margins.get(nm, None),
                })
        return {
            "ok": True,
            "pid": os.getpid(),
            "model_id": self.model_id,
            "device": str(self.device) if self.device is not None else "uninitialized",
            "host": f"{platform.system().lower()}_{platform.machine().lower()}",
            "gate_mode": self.gate_mode,
            "router_layer": self.router_layer,
            "start_layer": self.start_layer,
            "bricks": bricks_out,
        }

    @torch.inference_mode()
    def cmd_generate(self, req: Dict[str, Any]) -> Dict[str, Any]:
        if self.model is None or self.tok is None or self.device is None:
            return {"ok": False, "error": "anchor not initialized"}
        prompt_text = str(req.get("prompt") or "")
        system_msg = str(req.get("system") or "You are a concise, precise assistant.")
        max_new_tokens = max(1, min(2048, int(req.get("max_new_tokens") or 256)))
        temperature = float(req.get("temperature") or 0.0)
        raw_force = req.get("force_bricks")
        forced_list: Optional[List[str]] = None
        if raw_force is not None:
            if not isinstance(raw_force, list):
                return {"ok": False, "error": "force_bricks must be a list of brick names"}
            if self.router is None:
                return {"ok": False, "error": "no bricks mounted"}
            if "*" in raw_force:
                forced_list = sorted(self.router.bricks.keys())
            else:
                forced_list = [str(x) for x in raw_force if str(x).strip()]
                missing = [x for x in forced_list if x not in self.router.bricks]
                if missing:
                    return {"ok": False, "error": f"unknown force_bricks: {missing}"}

        formatted = build_chat_prompt(self.tok, system_msg, prompt_text)
        enc = self.tok(formatted, return_tensors="pt", add_special_tokens=False)
        input_ids = enc["input_ids"].to(self.device)
        attention_mask = enc["attention_mask"].to(self.device)
        if self.router is not None:
            self.router.reset_history()
            self.router.set_batch_mask(attention_mask)
            self.router.set_prompt_prefix_strip(find_user_turn_start(self.tok, system_msg, prompt_text))
            self.router.set_forced_bricks(forced_list)

        try:
            sync_device(self.device)
            t0 = time.perf_counter()
            gen_kwargs: Dict[str, Any] = {
                "input_ids": input_ids,
                "attention_mask": attention_mask,
                "max_new_tokens": max_new_tokens,
                "pad_token_id": self.tok.pad_token_id,
            }
            if temperature > 0.0:
                gen_kwargs["do_sample"] = True
                gen_kwargs["temperature"] = temperature
            else:
                gen_kwargs["do_sample"] = False
            out_ids = self.model.generate(**gen_kwargs)
            sync_device(self.device)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        finally:
            if self.router is not None:
                self.router.set_forced_bricks(None)

        gen_toks = out_ids[0, input_ids.shape[1] :]
        text = self.tok.decode(gen_toks, skip_special_tokens=True)
        n_gen = int(gen_toks.shape[0])
        hit_eos = bool(n_gen > 0 and self.tok.eos_token_id is not None and int(gen_toks[-1].item()) == int(self.tok.eos_token_id))
        finish_reason = "length" if (n_gen >= max_new_tokens and not hit_eos) else "stop"
        tok_s = round(n_gen / max(elapsed_ms / 1000.0, 1e-6), 2)
        active = list(self.router.active_names) if self.router is not None else []
        margins = dict(self.router.last_margins) if self.router is not None else {}
        return {
            "ok": True,
            "text": text,
            "active_bricks": active,
            "gate_mode_used": "forced" if forced_list else "auto",
            "margins": margins,
            "prompt_tokens": int(input_ids.shape[1]),
            "tokens_generated": n_gen,
            "finish_reason": finish_reason,
            "elapsed_ms": elapsed_ms,
            "tok_per_s": tok_s,
        }

    @torch.no_grad()
    def cmd_pack_verify(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Pack mounted bricks + REAL forward activations into `.kflo2` + `.in.bin` for zero-FP cross-ISA proof."""
        if self.model is None or self.tok is None or self.device is None:
            return {"ok": False, "error": "anchor not initialized"}
        if self.router is None or not self.router.bricks:
            return {"ok": False, "error": "no bricks mounted to verify"}
        layers = get_decoder_layers(self.model)
        default_key = f"L{len(layers) - 1}_down_proj"
        layer_proj = str(req.get("layer_proj") or default_key)
        prompt_text = str(req.get("prompt") or "fn main() { let v: Vec<i32> = vec![1, 2, 3]; println!(\"{:?}\", v); }")
        system_msg = str(req.get("system") or "You are a concise, precise assistant.")
        parts = layer_proj.split("_", 1)
        if len(parts) != 2 or not parts[0].startswith("L"):
            return {"ok": False, "error": f"invalid layer_proj: {layer_proj}"}
        li = int(parts[0][1:])
        proj_nm = parts[1]

        names = sorted(self.router.bricks.keys())
        brick_paths = [Path(self.brick_paths[nm]) for nm in names]
        tmp_dir = Path(tempfile.mkdtemp(prefix="kf_live_kflo2_"))
        kflo2_path = tmp_dir / f"{layer_proj}.kflo2"
        in_path = tmp_dir / f"{layer_proj}.in.bin"
        was_enabled = self.router.enabled
        h1 = h2 = None
        try:
            pack_bricks(kflo2_path, layer_proj, brick_paths)
            if was_enabled:
                self.router.disable()
            cap_u: List[torch.Tensor] = []
            cap_x: List[torch.Tensor] = []

            use_user_only = any(br.router_user_only for br in self.router.bricks.values())
            pref = find_user_turn_start(self.tok, system_msg, prompt_text) if use_user_only else 0

            def _hk_u(_m, _inp, out):
                h = out[0] if isinstance(out, tuple) else out
                if h.shape[1] > 1:
                    st = min(max(0, pref), max(0, h.shape[1] - 1))
                    u_end = max(st + 1, h.shape[1] - self.router.tail_strip)
                    cap_u.append(F.normalize(h[0, st:u_end].float().mean(dim=0), dim=-1).detach().cpu())
                return out

            def _hk_x(_m, inp, _out):
                x = inp[0]
                cap_x.append(x[0, -1].detach().cpu().double())

            h1 = layers[self.router_layer].register_forward_hook(_hk_u)
            h2 = getattr(layers[li].mlp, proj_nm).register_forward_hook(_hk_x)
            formatted = build_chat_prompt(self.tok, system_msg, prompt_text)
            ids = self.tok(formatted, return_tensors="pt", add_special_tokens=False).input_ids.to(self.device)
            _ = self.model(input_ids=ids, use_cache=False)

            if not cap_u or not cap_x:
                raise RuntimeError("failed to capture real activations")
            u_q24 = to_q24_i32(cap_u[0])
            mu_q24 = to_q24_i32(self.router.mu_bg_dev.detach().cpu())
            x_q24_i64 = np.rint(cap_x[0].numpy() * float(1 << 24)).astype("<i8")
            in_path.write_bytes(u_q24.tobytes() + mu_q24.tobytes() + x_q24_i64.tobytes())
            return {
                "ok": True,
                "kflo2_path": str(kflo2_path),
                "input_path": str(in_path),
                "layer_proj": layer_proj,
                "bricks": names,
                "x_min": round(float(cap_x[0].min().item()), 4),
                "x_max": round(float(cap_x[0].max().item()), 4),
            }
        except Exception as e:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            return {"ok": False, "error": f"pack_verify failed: {e}"}
        finally:
            if h1 is not None:
                h1.remove()
            if h2 is not None:
                h2.remove()
            if was_enabled and not self.router.enabled:
                self.router.enable()

    def dispatch(self, req: Dict[str, Any]) -> Dict[str, Any]:
        op = req.get("op")
        if op == "init":
            return self.cmd_init(req)
        if op == "mount":
            return self.cmd_mount(req)
        if op == "set_sign":
            return self.cmd_set_sign(req)
        if op == "unmount":
            return self.cmd_unmount(req)
        if op == "list":
            return self.cmd_list(req)
        if op == "generate":
            return self.cmd_generate(req)
        if op == "pack_verify":
            return self.cmd_pack_verify(req)
        if op == "ping":
            return {"ok": True, "pong": True}
        return {"ok": False, "error": f"unknown op: {op}"}


def main() -> None:
    backend = KfBackend()
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        req_id = None
        try:
            req = json.loads(line)
            if isinstance(req, dict):
                req_id = req.get("_req_id")
                resp = backend.dispatch(req)
            else:
                resp = {"ok": False, "error": "request must be JSON object"}
        except Exception as e:
            resp = {"ok": False, "error": f"backend exception: {e}"}
        if req_id is not None:
            resp["_req_id"] = req_id
        _IPC_OUT.write(json.dumps(_sanitize_json(resp), allow_nan=False) + "\n")
        _IPC_OUT.flush()


if __name__ == "__main__":
    main()
