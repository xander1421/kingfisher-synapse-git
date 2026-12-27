#!/usr/bin/env python3
"""Reproducible all-51-projection 4-way zero-FP KFLO v2 benchmark on dual-firing V21 prompt.

Guarantees NON-VACUOUS execution of BOTH Brick A (Linux CUDA) and Brick B (Mac Metal MPS):
asserts fire_a == True, fire_b == True, l1_A_only > 0, l1_B_only > 0, l1_both > 0, and
306/306 exact byte equality across Rust std, Linux x86-64 C, ON-GPU CUDA (SM_89), and Mac ARM64,
plus 4-way 1-bit header and payload tamper refusal (rc = 2) on all 51 projections.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from s283_kflo2.pack_kfbrick_to_kflo2 import pack_bricks, to_q24_i32


def capture_activations_mac(mac_host: str, mac_repo: str, model_path: str) -> dict:
    remote_py = f"""
import hashlib, json, os, tempfile, torch
import torch.nn.functional as F
from pathlib import Path
from kfbrick_scaled import load_scaled_model, get_decoder_layers, DEFAULT_PROMPT_TAIL_STRIP
from rsi_tasks_v21_virgin import RAW_V21_COMP_2BUG_16
from rsi_v19_scaled_worker import build_task_prompt
from rsi_tasks import concise_rustc_diag
from sandbox_v2 import compile_and_run_verified_v2

MODEL = {model_path!r} or os.environ.get("KF_MODEL_PATH") or "Qwen/Qwen3-4B"
task = next(t for t in RAW_V21_COMP_2BUG_16 if t["id"] == "v21_comp_04_a04_b04")
model, tok, device = load_scaled_model(MODEL, "mps")
with tempfile.TemporaryDirectory() as td:
    _, _, err_raw = compile_and_run_verified_v2(task["buggy"], Path(td), task["id"])
prompt = build_task_prompt(tok, task["buggy"], concise_rustc_diag(err_raw))

layers = get_decoder_layers(model)
cap_u = []
cap_x = {{}}
handles = []

def _hk_u(_m, _inp, out):
    h = out[0] if isinstance(out, tuple) else out
    if h.shape[1] > 1:
        u_end = max(1, h.shape[1] - DEFAULT_PROMPT_TAIL_STRIP)
        cap_u.append(F.normalize(h[0, :u_end].float().mean(dim=0), dim=-1).detach().cpu().double())
    return out

handles.append(layers[18].register_forward_hook(_hk_u))
for li in range(19, 36):
    for pj in ("gate_proj", "up_proj", "down_proj"):
        key = f"L{{li}}_{{pj}}"
        def make_hk(k):
            def _hk(_m, inp, _out):
                cap_x[k] = inp[0][0, -1].detach().cpu().double()
            return _hk
        handles.append(getattr(layers[li].mlp, pj).register_forward_hook(make_hk(key)))

with torch.no_grad():
    ids = tok(prompt, return_tensors="pt", add_special_tokens=False).input_ids.to(device)
    _ = model(input_ids=ids, use_cache=False)

for h in handles:
    h.remove()

torch.save({{
    "task_id": task["id"],
    "capture_host": "darwin_arm64_mps",
    "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
    "tail_strip": DEFAULT_PROMPT_TAIL_STRIP,
    "u": cap_u[0],
    "cap_x": cap_x,
}}, "/tmp/kf_v21_comp04_acts.pt")
print("CAPTURED", task["id"], "L35_down:", float(cap_x["L35_down_proj"].min()), float(cap_x["L35_down_proj"].max()))
"""
    subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "--", mac_host, f"cd {mac_repo} && .venv/bin/python3 -"],
        input=remote_py, text=True, check=True,
    )
    local_acts = Path("/tmp/kf_v21_comp04_acts.pt")
    subprocess.run(["scp", "-q", "--", f"{mac_host}:/tmp/kf_v21_comp04_acts.pt", str(local_acts)], check=True)
    subprocess.run(["ssh", "-o", "BatchMode=yes", "--", mac_host, "rm -f /tmp/kf_v21_comp04_acts.pt"], check=True)
    acts = torch.load(local_acts, map_location="cpu", weights_only=True)
    local_acts.unlink(missing_ok=True)
    return acts


def main() -> None:
    ap = argparse.ArgumentParser(description="All-51-projection 4-way zero-FP KFLO v2 verifier")
    ap.add_argument("--mac-host", default=os.environ.get("KF_MAC_HOST", "macbox"), help="SSH host for Mac ARM64")
    ap.add_argument("--mac-repo", default=os.environ.get("KF_MAC_REPO", "$HOME/synapse-git"), help="Repo path on Mac")
    ap.add_argument("--mac-model-path", default=os.environ.get("KF_MAC_MODEL_PATH", "Qwen/Qwen3-4B"), help="HF model ID or local path on Mac")
    ap.add_argument("--out", default=str(ROOT / "paper" / "data" / "kflo2_all51_4way_verified.json"))
    args = ap.parse_args()

    out_json = Path(args.out)
    out_json.parent.mkdir(parents=True, exist_ok=True)

    acts = capture_activations_mac(args.mac_host, args.mac_repo, args.mac_model_path)
    cap_x = acts["cap_x"]
    u_real = acts["u"].double()

    brick_a_p = ROOT / "v21_bricks" / "brick_A_v21_s42_linux_cuda.kfbrick"
    brick_b_p = ROOT / "v21_bricks" / "brick_B_v21_s42_mac_mps.kfbrick"
    pl_a = torch.load(brick_a_p, map_location="cpu", weights_only=True)
    pl_b = torch.load(brick_b_p, map_location="cpu", weights_only=True)
    mu = pl_a["mu_bg"].double()

    z = (u_real - mu) / (u_real - mu).norm()
    ka, ta = pl_a["keys"].double(), pl_a["taus"].double()
    kb, tb = pl_b["keys"].double(), pl_b["taus"].double()
    ta_v = torch.maximum(ta, (ka @ kb.T).max(dim=1).values)
    tb_v = torch.maximum(tb, (kb @ ka.T).max(dim=1).values)
    m_a = float(((ka @ z) - ta_v).max().item())
    m_b = float(((kb @ z) - tb_v).max().item())
    fire_a, fire_b = (m_a > 0.0), (m_b > 0.0)
    print(f"Dual-firing check on {acts['task_id']}: fire_a={fire_a} ({m_a:+.4f}) fire_b={fire_b} ({m_b:+.4f})", flush=True)
    assert fire_a and fire_b, f"BOTH bricks must fire non-vacuously! got fire_a={fire_a}, fire_b={fire_b}"

    Q24 = float(1 << 24)
    u_q24 = to_q24_i32(u_real)
    mu_q24 = to_q24_i32(mu)
    scale_a = float(pl_a["alpha"]) / float(pl_a["rank"])
    scale_b = float(pl_b["alpha"]) / float(pl_b["rank"])
    modes = [("both", "1,1"), ("A_only", "1,0"), ("B_only", "0,1"), ("dormant", "0,0"), ("A_negB", "1,-1"), ("neg_both", "-1,-1")]
    proj_keys = [f"L{li}_{pj}" for li in range(19, 36) for pj in ("gate_proj", "up_proj", "down_proj")]

    rows = []
    verified_platforms = None
    env_ver = dict(os.environ, KF_REQUIRE_CUDA="1", KF_MAC_REPO=args.mac_repo)
    with tempfile.TemporaryDirectory(prefix="kf_dual51_") as td:
        pack_dir = Path(td) / "kflo51"
        pack_dir.mkdir()
        for pk in proj_keys:
            x_d = cap_x[pk].double()
            pack_bricks(pack_dir / f"{pk}.kflo2", pk, [brick_a_p, brick_b_p])
            x_q24_i64 = np.rint(x_d.numpy() * Q24).astype("<i8")
            x_q24_i32 = np.clip(np.rint(x_d.numpy() * Q24), -((1 << 31) - 1), (1 << 31) - 1).astype("<i4")
            (pack_dir / f"{pk}.i64.in").write_bytes(u_q24.tobytes() + mu_q24.tobytes() + x_q24_i64.tobytes())
            (pack_dir / f"{pk}.i32.in").write_bytes(u_q24.tobytes() + mu_q24.tobytes() + x_q24_i32.tobytes())

        fourway_pass = 0
        for pk in proj_keys:
            li = int(pk.split("_", 1)[0][1:])
            pj = pk.split("_", 1)[1]
            kf_p = pack_dir / f"{pk}.kflo2"
            in_i64 = pack_dir / f"{pk}.i64.in"
            in_i32 = pack_dir / f"{pk}.i32.in"

            # True 4-way verification INCLUDING Mac ARM64 modes + 4-way header & payload tamper refusal!
            res = subprocess.run(
                [str(ROOT / "kf-rs/target/release/kf"), "verify", str(kf_p), str(in_i64), "--mac", args.mac_host],
                capture_output=True, text=True, check=True, env=env_ver,
            )
            v = json.loads(res.stdout)
            assert v["ok"] and len(v["platforms"]) == 4 and v["modes_passed"] == 6, (pk, v)
            assert v["tamper_header_refused"] and v["tamper_payload_refused"], (pk, v)
            verified_platforms = v["platforms"]
            fourway_pass += int(v["modes_passed"])

            mode_l1 = {k: int(val) for k, val in v["mode_l1"].items()}
            assert mode_l1["A_only"] > 0 and mode_l1["B_only"] > 0 and mode_l1["both"] > 0
            assert mode_l1["dormant"] == 0
            assert mode_l1["both"] != mode_l1["A_only"] and mode_l1["both"] != mode_l1["B_only"]

            out_i64 = pack_dir / f"cpu_{pk}_both.bin"
            out_i32 = pack_dir / f"cpu_{pk}_i32.bin"
            subprocess.run([str(ROOT / "s283_kflo2/kflo2_cpu"), str(kf_p), str(in_i64), str(out_i64), "1,1"],
                           check=True, stdout=subprocess.DEVNULL)
            subprocess.run([str(ROOT / "s283_kflo2/kflo2_cpu"), str(kf_p), str(in_i32), str(out_i32), "1,1"],
                           check=True, stdout=subprocess.DEVNULL)
            y_i64 = np.frombuffer(out_i64.read_bytes(), dtype="<i4").astype(np.float64) / Q24
            y_i32 = np.frombuffer(out_i32.read_bytes(), dtype="<i4").astype(np.float64) / Q24

            x_d = cap_x[pk].double()
            y_ref = (
                ((x_d @ pl_a["state_dict"][f"{pk}.A"].double()) @ pl_a["state_dict"][f"{pk}.B"].double()) * scale_a
                + ((x_d @ pl_b["state_dict"][f"{pk}.A"].double()) @ pl_b["state_dict"][f"{pk}.B"].double()) * scale_b
            ).numpy()

            rows.append({
                "key": pk, "layer": li, "proj": pj,
                "x_min": round(float(x_d.min().item()), 4),
                "x_max": round(float(x_d.max().item()), 4),
                "qx": int(v["qx"]),
                "err_dynamic_qx_fp64": float(np.max(np.abs(y_i64 - y_ref))),
                "err_legacy_q24_fp64": float(np.max(np.abs(y_i32 - y_ref))),
                "l1_A_only": mode_l1["A_only"],
                "l1_B_only": mode_l1["B_only"],
                "l1_both": mode_l1["both"],
                "l1_A_negB": mode_l1["A_negB"],
                "active_both_sha256": v["active_both_sha256"],
                "tamper_header_refused_4way": v["tamper_header_refused"],
                "tamper_payload_refused_4way": v["tamper_payload_refused"],
            })

    max_dyn = max(r["err_dynamic_qx_fp64"] for r in rows)
    max_leg = max(r["err_legacy_q24_fp64"] for r in rows)
    under_1e5 = sum(1 for r in rows if r["err_dynamic_qx_fp64"] < 1e-5)
    summary = {
        "task_id": acts["task_id"],
        "capture_host": acts.get("capture_host", "darwin_arm64_mps"),
        "prompt_sha256": acts["prompt_sha256"],
        "tail_strip": int(acts["tail_strip"]),
        "brick_a": str(brick_a_p.relative_to(ROOT)),
        "brick_b": str(brick_b_p.relative_to(ROOT)),
        "fire_a": fire_a,
        "fire_b": fire_b,
        "margin_a": round(m_a, 6),
        "margin_b": round(m_b, 6),
        "n_projections": len(rows),
        "total_4way_mode_checks": len(rows) * 6,
        "fourway_memcmp_pass": fourway_pass,
        "fourway_tamper_pass": sum(1 for r in rows if r["tamper_header_refused_4way"] and r["tamper_payload_refused_4way"]),
        "platforms": verified_platforms,
        "under_1e5_count": under_1e5,
        "global_max_err_dynamic_qx": max_dyn,
        "global_max_err_legacy_q24": max_leg,
        "l35_down": next(r for r in rows if r["key"] == "L35_down_proj"),
        "projections": rows,
    }
    out_json.write_text(json.dumps(summary, indent=2))
    print(f"DUAL-FIRING 51-PROJ 4-WAY VERIFIED: {fourway_pass}/306 memcmp==0 | 4-way tamper={summary['fourway_tamper_pass']}/51 | {under_1e5}/51 < 1e-5 | max_dyn={max_dyn:.3e} | max_legacy={max_leg:.4f}")


if __name__ == "__main__":
    main()
