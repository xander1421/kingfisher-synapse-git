#!/usr/bin/env python3
"""Exact non-vacuous zero-FP opcode census across all 4 engines (Linux x86-64, CUDA SASS, Mac ARM64)."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "paper" / "data" / "opcode_audit_verified.json"

X86_FP_RE = re.compile(
    r"^(f(add|sub|mul|div|sqrt|com|ild|ist|ld|st|chs|abs|rnd)|"
    r"v?(add|sub|mul|div|sqrt|cvt|comi|ucomi|max|min|rcp|rsqrt|round|dp|hadd|hsub|fmadd|fmsub|fnmadd|fnmsub)[0-9]*(ss|sd|ps|pd))"
)
CUDA_FP_RE = re.compile(r"^(FADD|FMUL|FFMA|FSETP|FSEL|FMNMX|DADD|DMUL|DFMA|DSETP|HADD|HMUL|HFMA|I2F|F2I|F2F|MUFU)\b")
ARM_FP_RE = re.compile(r"^(f(add|sub|mul|div|sqrt|madd|msub|nmadd|nmsub|cmp|cmpe|cvt|cvtzs|cvtzu|scvtf|ucvtf|max|min|neg|abs|rint))")


def audit_x86_objdump(bin_path: Path, fn_filter: str | None) -> dict:
    txt = subprocess.check_output(["objdump", "-d", "--no-show-raw-insn", str(bin_path)], text=True)
    insns = []
    in_fn = fn_filter is None
    for line in txt.splitlines():
        if fn_filter is not None:
            if re.match(r"^[0-9a-f]+ <.*>:$", line):
                in_fn = fn_filter in line
                continue
        if in_fn:
            m = re.match(r"^\s+[0-9a-f]+:\s+([a-z0-9]+)\b", line)
            if m:
                insns.append(m.group(1))
    fp_hits = [op for op in insns if X86_FP_RE.match(op)]
    return {"total_insns": len(insns), "unique_mnemonics": len(set(insns)), "fp_arith_ops": len(fp_hits), "fp_hits": fp_hits[:10]}


def audit_cuda_sass(bin_path: Path) -> dict:
    txt = subprocess.check_output(["cuobjdump", "-sass", str(bin_path)], text=True)
    kernels = re.findall(r"Function\s*:\s*(\S+)", txt)
    ops = []
    for line in txt.splitlines():
        m = re.match(r"^\s*/\*[0-9a-f]+\*/\s+(?:@!?P\d+\s+)?([A-Z][A-Z0-9_.]*)", line)
        if m:
            ops.append(m.group(1))
    fp_hits = [op for op in ops if CUDA_FP_RE.match(op)]
    return {
        "kernels": kernels,
        "num_kernels": len(kernels),
        "total_sass_insns": len(ops),
        "unique_sass_opcodes": len(set(ops)),
        "fp_arith_ops": len(fp_hits),
        "fp_hits": fp_hits[:10],
    }


def audit_mac_arm64() -> dict:
    remote_py = r"""
import json, re, subprocess
ARM_FP = re.compile(r"^(f(add|sub|mul|div|sqrt|madd|msub|nmadd|nmsub|cmp|cmpe|cvt|cvtzs|cvtzu|scvtf|ucvtf|max|min|neg|abs|rint))")
def scan(path, fn=None):
    txt = subprocess.check_output(["otool", "-tV", path], text=True)
    insns = []
    in_fn = fn is None
    for ln in txt.splitlines():
        if fn is not None:
            if ln.endswith(":") and not ln.startswith(" ") and not ln.startswith("\t"):
                in_fn = fn in ln
                continue
        if in_fn:
            m = re.match(r"^[0-9a-f]+\s+([a-z0-9.]+)\b", ln)
            if m:
                insns.append(m.group(1))
    fp = [x for x in insns if ARM_FP.match(x)]
    fmov = [x for x in insns if x == "fmov"]
    return {"total_insns": len(insns), "unique_mnemonics": len(set(insns)), "fp_arith_ops": len(fp), "fmov_lane_moves": len(fmov)}

print(json.dumps({
    "kflo2_arm64": scan("s283_kflo2/kflo2_arm64"),
    "kf_arm64_execute_zero_fp": scan("kf-rs/target/release/kf", "execute_zero_fp"),
    "kf_mcp_arm64_execute_zero_fp": scan("kf-rs/target/release/kf-mcp", "execute_zero_fp"),
}))
"""
    out = subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "macbox", "cd /Users/victorianikolenko/synapse-git && python3 -"],
        input=remote_py, text=True,
    )
    return json.loads(out)


def main() -> None:
    git_rev = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    report = {
        "git_rev_base": git_rev,
        "kf_linux_x86_64_execute_zero_fp": audit_x86_objdump(ROOT / "kf-rs/target/release/kf", "execute_zero_fp"),
        "kf_mcp_linux_x86_64_execute_zero_fp": audit_x86_objdump(ROOT / "kf-rs/target/release/kf-mcp", "execute_zero_fp"),
        "kflo2_cpu_linux_x86_64": audit_x86_objdump(ROOT / "s283_kflo2/kflo2_cpu", None),
        "kflo2_cuda_sm89_sass": audit_cuda_sass(ROOT / "s283_kflo2/kflo2_cuda"),
        **audit_mac_arm64(),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    for k, v in report.items():
        if isinstance(v, dict) and "fp_arith_ops" in v:
            assert v["fp_arith_ops"] == 0, (k, v)


if __name__ == "__main__":
    main()
