#!/usr/bin/env python3
"""Reproducible live 4-brick Linux CUDA fleet benchmark (solo CUDA vs 4-brick fleet,
N=50 steady-state sign-toggle latency, off-domain abstain, VRAM, and 4-brick 4-way KFLO2)."""
import json
import re
import statistics
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from brick_corpora import CONCURRENCY_CORPUS, TRAITS_LIFETIMES_CORPUS
from rsi_tasks import concise_rustc_diag
from sandbox_v2 import compile_and_run_verified_v2

BASE = "http://127.0.0.1:8765"
OUT_JSON = ROOT / "paper" / "data" / "fleet_4brick_verified.json"
SYS_REPAIR = (
    "You are a Rust compiler repair assistant. Fix the Rust code so it compiles cleanly and "
    "passes all assertions in `fn main()` without modifying `fn main()`. Output ONLY a single "
    "```rust ... ``` code block containing the complete fixed Rust file."
)
BRICKS = ["domain_a_linux", "domain_b_mac", "domain_c_concurrency", "domain_d_traits_lifetimes"]


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{BASE}{path}", timeout=30) as r:
        return json.loads(r.read())


def post(path: str, obj: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(obj).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def set_signs(mapping: dict[str, int]) -> list[float]:
    times = []
    for nm, sg in mapping.items():
        r = post("/bricks/sign", {"name": nm, "sign": sg})
        assert r["ok"], r
        times.append(float(r["toggle_ms"]))
    return times


def extract_rust(txt: str) -> str:
    m = re.search(r"```(?:rust)?\s*\n(.*?)```", txt, re.S)
    return m.group(1) if m else txt


def user_prompt(buggy: str, err: str) -> str:
    return (
        f"Fix this Rust code:\n```rust\n{buggy}\n```\n\n"
        f"Compiler error:\n{err}\n\n"
        "Return ONLY the complete fixed ```rust ... ``` code block without changing `fn main()`."
    )


def eval_split(tasks: list[dict], target_brick: str, tmp: Path) -> dict:
    rows = []
    for t in tasks:
        _, _, err_raw = compile_and_run_verified_v2(t["buggy"], tmp, t["id"])
        p = user_prompt(t["buggy"], concise_rustc_diag(err_raw))
        g = post("/generate", {"prompt": p, "system": SYS_REPAIR, "max_new_tokens": 300, "temperature": 0.0})
        rc = post("/api/rustc_check", {"code": extract_rust(g["text"])})
        rows.append({
            "id": t["id"],
            "active_bricks": g["active_bricks"],
            "target_fired": target_brick in g["active_bricks"],
            "rustc_ok": bool(rc["ok"]),
            "stage": rc["stage"],
            "tok_per_s": float(g["tok_per_s"]),
        })
    return {
        "pass_count": sum(1 for r in rows if r["rustc_ok"]),
        "total": len(rows),
        "target_fired_count": sum(1 for r in rows if r["target_fired"]),
        "pass_ids": [r["id"] for r in rows if r["rustc_ok"]],
        "median_tok_per_s": round(statistics.median(r["tok_per_s"] for r in rows), 2),
        "tasks": rows,
    }


def main() -> None:
    status = get("/bricks")
    assert status["device"] == "cuda" and len(status["bricks"]) == 4, status
    vram_out = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=used_memory", "--format=csv,noheader,nounits"], text=True
    ).strip().splitlines()
    vram_mib = int(vram_out[0].strip()) if vram_out else 0

    try:
        # 1. N=50 steady-state sign toggle benchmark (5 warmup + 50 measured on Linux CUDA)
        for i in range(5):
            set_signs({"domain_c_concurrency": -1 if i % 2 == 0 else 1})
        toggle_ms = []
        for i in range(50):
            sg = -1 if i % 2 == 0 else 1
            r = post("/bricks/sign", {"name": "domain_c_concurrency", "sign": sg})
            toggle_ms.append(float(r["toggle_ms"]))
        set_signs({b: 1 for b in BRICKS})
        toggle_sorted = sorted(toggle_ms)
        toggle_stats = {
            "n": len(toggle_ms),
            "warmup": 5,
            "min_ms": round(toggle_sorted[0], 4),
            "median_ms": round(statistics.median(toggle_sorted), 4),
            "p95_ms": round(toggle_sorted[int(0.95 * len(toggle_sorted))], 4),
            "max_ms": round(toggle_sorted[-1], 4),
        }

        with tempfile.TemporaryDirectory(prefix="kf_fleet_bench_") as td:
            tmp = Path(td)
            # 2. Full 4-brick fleet evaluation (all 4 at +1)
            set_signs({b: 1 for b in BRICKS})
            fleet_c = eval_split(CONCURRENCY_CORPUS["test"], "domain_c_concurrency", tmp)
            fleet_d = eval_split(TRAITS_LIFETIMES_CORPUS["test"], "domain_d_traits_lifetimes", tmp)

            # 3. Matched Solo Linux CUDA evaluation (other 3 bricks dormant at sign=0)
            set_signs({b: (1 if b == "domain_c_concurrency" else 0) for b in BRICKS})
            solo_cuda_c = eval_split(CONCURRENCY_CORPUS["test"], "domain_c_concurrency", tmp)
            set_signs({b: (1 if b == "domain_d_traits_lifetimes" else 0) for b in BRICKS})
            solo_cuda_d = eval_split(TRAITS_LIFETIMES_CORPUS["test"], "domain_d_traits_lifetimes", tmp)

            # Restore all 4 active (+1)
            set_signs({b: 1 for b in BRICKS})

        # 4. Off-domain clean abstention (4-brick fleet)
        off_q = post("/generate", {"prompt": "What is the capital of France? Answer in one short sentence.", "max_new_tokens": 48, "temperature": 0.0})
        oai = post("/v1/chat/completions", {
            "model": "Qwen/Qwen3-4B",
            "messages": [
                {"role": "system", "content": "Be concise."},
                {"role": "user", "content": "Remember token KF-4070."},
                {"role": "assistant", "content": "Noted: KF-4070."},
                {"role": "user", "content": "What token did I ask you to remember?"},
            ],
            "max_tokens": 32, "temperature": 0.0,
        })

        # 5. Live 4-brick 4-way KFLO v2 proof via /verify/kflo2 (mac_host = macbox)
        audit_prompt = """Fix this Rust code:
```rust
use std::cell::RefCell;

pub struct AuditTrail {
    entries: RefCell<Vec<String>>,
}

impl AuditTrail {
    pub fn new() -> Self { Self { entries: RefCell::new(Vec::new()) } }
    pub fn append(&self, msg: &str) { self.entries.borrow_mut().push(msg.to_string()); }
    pub fn first_entry(&self) -> &str { &self.entries.borrow()[0] }
}

fn main() {
    let a = AuditTrail::new();
    a.append("boot");
    assert_eq!(a.first_entry(), "boot");
}
```
Compiler error:
error[E0515]: cannot return value referencing temporary value
Return ONLY the complete fixed ```rust ... ``` code block without changing `fn main()`."""
        ver4 = post("/verify/kflo2", {
            "layer_proj": "L35_down_proj",
            "mac_host": "macbox",
            "prompt": audit_prompt,
            "system": SYS_REPAIR,
        })
        assert ver4["ok"], ver4

        c_mac = json.loads((ROOT / "bricks/brick_C_concurrency_mac_mps.report.json").read_text())["meta"]
        d_mac = json.loads((ROOT / "bricks/brick_D_traits_lifetimes_mac_mps.report.json").read_text())["meta"]

        out = {
            "device": status["device"],
            "model_id": status["model_id"],
            "gate_mode": status["gate_mode"],
            "vram_mib": vram_mib,
            "mounted_bricks": [b["name"] for b in status["bricks"]],
            "sign_toggle_linux_cuda": toggle_stats,
            "brick_c_concurrency": {
                "gen0_mac": c_mac["gen0_test_ok"],
                "solo_mac_mps": c_mac["brick_test_ok"],
                "solo_linux_cuda": solo_cuda_c,
                "fleet_4brick_linux_cuda": fleet_c,
            },
            "brick_d_traits_lifetimes": {
                "gen0_mac": d_mac["gen0_test_ok"],
                "solo_mac_mps": d_mac["brick_test_ok"],
                "solo_linux_cuda": solo_cuda_d,
                "fleet_4brick_linux_cuda": fleet_d,
            },
            "off_domain_france": {
                "active_bricks": off_q["active_bricks"],
                "margins": off_q["margins"],
                "text": off_q["text"],
            },
            "openai_multiturn": {
                "active_bricks": oai["kf_meta"]["active_bricks"],
                "reply": oai["choices"][0]["message"]["content"],
            },
            "four_brick_4way_kflo2": ver4,
        }
        OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUT_JSON.write_text(json.dumps(out, indent=2))
        print(
            f"FLEET BENCH SAVED: C[solo_mac={c_mac['brick_test_ok']}/8, solo_cuda={solo_cuda_c['pass_count']}/8, fleet={fleet_c['pass_count']}/8] "
            f"| D[solo_mac={d_mac['brick_test_ok']}/8, solo_cuda={solo_cuda_d['pass_count']}/8, fleet={fleet_d['pass_count']}/8] "
            f"| toggle median={toggle_stats['median_ms']}ms p95={toggle_stats['p95_ms']}ms | 4-brick 4-way ok={ver4['ok']}"
        )
    finally:
        set_signs({b: 1 for b in BRICKS})


if __name__ == "__main__":
    main()
