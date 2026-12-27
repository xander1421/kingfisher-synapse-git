#!/usr/bin/env python3
"""Pack one or more REAL trained `.kfbrick` binaries into a zero-float S283 `.kflo2` binary.

Usage:
  pack_kfbrick_to_kflo2.py <out.kflo2> <layer_proj_key> <brick1.kfbrick> [brick2.kfbrick ...]
"""
from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path
import numpy as np
import torch

TARGET_MAX = 1 << 20
Q24 = 1 << 24
SCALE_SHIFT = 20


def qexp(t: torch.Tensor) -> int:
    m = float(t.abs().max().item())
    if m == 0.0:
        return 0
    q = 0
    while m * (2.0 ** q) < TARGET_MAX and q < 48:
        q += 1
    while m * (2.0 ** q) > TARGET_MAX and q > -32:
        q -= 1
    return max(-32, min(48, q))


def to_q24_i32(t: torch.Tensor) -> np.ndarray:
    arr = np.rint(t.detach().cpu().double().numpy() * Q24)
    return np.clip(arr, -((1 << 31) - 1), (1 << 31) - 1).astype("<i4")


def pack_bricks(out_path: Path, layer_proj_key: str, brick_paths: list[Path]) -> None:
    descs = []
    body = bytearray()
    H = I = O = R = None

    loaded = [torch.load(bp, map_location="cpu", weights_only=True) for bp in brick_paths]
    all_keys = [pl["keys"].double() for pl in loaded]

    for idx, pl in enumerate(loaded):
        sd = pl["state_dict"]
        A = sd[f"{layer_proj_key}.A"].double()  # [I, R]
        B = sd[f"{layer_proj_key}.B"].double()  # [R, O]
        keys = all_keys[idx]                    # [K, H]
        taus = pl["taus"].double()              # [K]
        if len(loaded) >= 2:
            other_keys = torch.cat([k for j, k in enumerate(all_keys) if j != idx], dim=0)
            taus = torch.maximum(taus, (keys @ other_keys.T).max(dim=1).values)
        rank = int(pl["rank"])
        alpha = float(pl["alpha"])
        scale = alpha / float(rank)
        scale_num = int(round(scale * (1 << SCALE_SHIFT)))
        if abs(scale_num) > (1 << 32):
            raise ValueError(f"scale_num={scale_num} exceeds parser bound +-2^32")

        if H is None:
            H = int(keys.shape[1])
            I, R = int(A.shape[0]), int(A.shape[1])
            O = int(B.shape[1])
        else:
            assert (int(keys.shape[1]), int(A.shape[0]), int(A.shape[1]), int(B.shape[1])) == (H, I, R, O), "shape mismatch"

        qa, qb = qexp(A), qexp(B)
        Ai = np.clip(np.rint(A.numpy() * (2.0 ** qa)), -(1 << 31), (1 << 31) - 1).astype("<i4")
        Bi = np.clip(np.rint(B.numpy() * (2.0 ** qb)), -(1 << 31), (1 << 31) - 1).astype("<i4")
        Ki = to_q24_i32(keys)
        Ti = to_q24_i32(taus)

        off_keys = len(body); body += Ki.tobytes()
        off_taus = len(body); body += Ti.tobytes()
        off_a    = len(body); body += Ai.tobytes()
        off_b    = len(body); body += Bi.tobytes()
        descs.append((int(keys.shape[0]), 1, scale_num, qa, qb, off_keys, off_taus, off_a, off_b))

    table = b"".join(struct.pack("<IiqiiQQQQ", *d) for d in descs)
    payload = table + bytes(body)
    hdr_prefix = struct.pack("<4sIIIIIII", b"KFL2", 2, len(descs), H, O, R, SCALE_SHIFT, I)
    assert len(hdr_prefix) == 32
    dig = hashlib.sha256(hdr_prefix + payload).digest()
    hdr = hdr_prefix + dig
    assert len(hdr) == 64
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(hdr + payload)
    print(f"Packed {out_path}: bricks={len(descs)} H={H} I={I} O={O} R={R} key={layer_proj_key} size={len(hdr)+len(payload)}B sha256={dig.hex()[:16]}...")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(2)
    pack_bricks(Path(sys.argv[1]), sys.argv[2], [Path(x) for x in sys.argv[3:]])
