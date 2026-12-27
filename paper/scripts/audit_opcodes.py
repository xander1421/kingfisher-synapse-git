#!/usr/bin/env python3
"""Strict allowlist-based zero-FP opcode census across all 4 ISA targets.

Unlike regex blocklists (which can miss unfamiliar FP mnemonics), this auditor enforces
strict integer / control / memory / integer-SIMD mnemonic ALLOWLISTS and fails loudly
on ANY unknown or floating-point mnemonic, verifies every ARM64 `fmov` operand is strictly
a GPR<->SIMD integer lane move (rejecting FP immediates or SIMD-to-SIMD float moves), and
verifies via `cuobjdump --list-elf` that `kflo2_cuda` embeds native `sm_89` cubin SASS.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_JSON = ROOT / "paper" / "data" / "opcode_audit_verified.json"

# Strict allowlist of non-FP x86-64 mnemonics (prefixes stripped before matching).
# Note: `xorps` is permitted ONLY when operands are identical zero-idiom registers (`%xmmN,%xmmN`).
X86_INT_ALLOW = {
    "adc", "add", "addb", "addl", "addq", "addw", "and", "andb", "andl", "andq",
    "bsr", "bswap", "bt", "btc", "btr", "bts", "call", "callq", "cbw", "cdq", "cdqe",
    "cltq", "cmp", "cmpb", "cmpl", "cmpq", "cmpw", "cqo", "cqto", "cwde",
    "cmova", "cmovae", "cmovb", "cmovbe", "cmove", "cmovg", "cmovge", "cmovl", "cmovle",
    "cmovna", "cmovnae", "cmovnb", "cmovnbe", "cmovne", "cmovng", "cmovnge", "cmovnl",
    "cmovnle", "cmovno", "cmovnp", "cmovns", "cmovnz", "cmovo", "cmovp", "cmovs", "cmovz",
    "dec", "decl", "decq", "div", "divl", "divq", "endbr64", "hlt", "idiv", "idivl", "idivq",
    "imul", "imull", "imulq", "inc", "incl", "incq", "int3",
    "ja", "jae", "jb", "jbe", "je", "jg", "jge", "jl", "jle", "jmp", "jmpq",
    "jna", "jnae", "jnb", "jnbe", "jne", "jng", "jnge", "jnl", "jnle", "jno", "jnp", "jns", "jnz",
    "jo", "jp", "js", "jz", "lea", "leal", "leaq", "leave", "lzcnt",
    "mov", "movabs", "movaps", "movb", "movd", "movdqa", "movdqu", "movl", "movq",
    "movsbl", "movsbq", "movslq", "movswl", "movswq", "movups", "movw", "movzbl", "movzbq", "movzwl", "movzwq",
    "mul", "mull", "mulq", "neg", "negl", "negq", "nop", "nopl", "nopw", "not", "notl", "notq",
    "or", "orb", "orl", "orq", "pop", "popq", "push", "pushq", "ret", "retq",
    "rol", "roll", "rolq", "ror", "rorl", "rorq", "sal", "sar", "sarl", "sarq",
    "sbb", "sbbl", "sbbq", "seta", "setae", "setb", "setbe", "sete", "setg", "setge", "setl",
    "setle", "setne", "setno", "setns", "seto", "sets", "shl", "shld", "shll", "shlq",
    "shr", "shrd", "shrl", "shrq", "stos", "stosb", "stosl", "stosq",
    "sub", "subb", "subl", "subq", "test", "testb", "testl", "testq", "testw",
    "tzcnt", "ud2", "xadd", "xchg", "xor", "xorb", "xorl", "xorq",
    # Integer SSE2/AVX2 SIMD (used by gcc/rustc for SHA-256 & 16-byte struct copies)
    "packuswb", "paddb", "paddd", "paddq", "paddw", "pand", "pandn", "pcmpeqb", "pcmpeqd",
    "pmovmskb", "por", "pshufb", "pshufd", "pshufhw", "pshuflw", "pslld", "pslldq", "psllq", "psllw",
    "psrld", "psrldq", "psrlq", "psrlw", "punpckhbw", "punpckhdq", "punpckhqdq", "punpckhwd",
    "punpcklbw", "punpckldq", "punpcklqdq", "punpcklwd", "pxor", "pextrb", "pextrw", "pextrd", "pextrq", "pinsrb", "pinsrw", "pinsrd", "pinsrq",
    "vmovdqa", "vmovdqu", "vpaddd", "vpand", "vpor", "vpxor",
}
X86_PREFIXES = {"data16", "cs", "ds", "es", "fs", "gs", "ss", "rep", "repe", "repz", "repne", "repnz", "lock", "bnd", "notrack", "rex", "rex.W", "rex.B", "rex.X", "rex.R"}

# Strict allowlist of non-FP NVIDIA CUDA SASS opcode roots (dot-suffixes stripped before check).
CUDA_SASS_ROOT_ALLOW = {
    "BMOV", "BRA", "BSSY", "BSYNC", "CALL", "CS2R", "EXIT", "FLO", "IABS", "IADD3",
    "IMAD", "IMNMX", "ISETP", "LDG", "LDL", "LDS", "LEA", "LOP3", "MOV", "NOP",
    "P2R", "PLOP3", "POPC", "PRMT", "R2P", "RET", "S2R", "S2UR", "SEL", "SHF",
    "STG", "STL", "STS", "UIADD3", "UIMAD", "UISETP", "ULDC", "ULEA", "ULOP3",
    "UMOV", "USEL", "USHF", "WARPSYNC", "YIELD",
}

# Strict allowlist of non-FP Apple Silicon ARM64 mnemonics (dot-suffixes stripped before check).
ARM64_INT_ROOT_ALLOW = {
    "abs", "adc", "adcs", "add", "adds", "addv", "adr", "adrp", "and", "ands", "asr",
    "b", "bfi", "bfm", "bfxil", "bic", "bics", "bif", "bit", "bl", "blr", "br", "brk",
    "cbnz", "cbz", "ccmn", "ccmp", "cinc", "cinv", "cls", "clz", "cmeq", "cmge", "cmgt",
    "cmhi", "cmhs", "cmle", "cmlt", "cmn", "cmp", "cmtst", "cneg", "csel", "cset", "csetm",
    "csinc", "csinv", "csneg", "dup", "eor", "ext", "extr", "ins", "ld1", "ld2", "ld3", "ld4",
    "ldar", "ldaxr", "ldp", "ldpsw", "ldr", "ldrb", "ldrh", "ldrsb", "ldrsh", "ldrsw",
    "ldur", "ldurb", "ldurh", "ldursw", "lsl", "lsr", "madd", "mneg", "mov", "movi", "movk",
    "movn", "movz", "msub", "mul", "mvn", "neg", "negs", "ngc", "ngcs", "nop", "orn", "orr",
    "rbit", "ret", "rev", "rev16", "rev32", "rev64", "ror", "sabd", "sbc", "sbcs", "sbfiz",
    "sbfm", "sbfx", "sdiv", "shl", "smaddl", "smax", "smin", "smsubl", "smulh", "smull",
    "sqxtn", "sqxtn2", "st1", "stlr", "stlxr", "stp", "str", "strb", "strh", "stur", "sturb",
    "sturh", "sub", "subs", "sxtb", "sxth", "sxtw", "tbnz", "tbz", "tst", "uabd", "ubfiz",
    "ubfm", "ubfx", "udiv", "umaddl", "umax", "umin", "umov", "umsubl", "umulh", "umull",
    "uqxtn", "ushl", "ushll", "ushll2", "ushr", "uxtb", "uxth", "uzp1", "uzp2", "zip1", "zip2",
}


def audit_x86_objdump(bin_path: Path, fn_filters: list[str] | None) -> dict:
    txt = subprocess.check_output(["objdump", "-d", "--no-show-raw-insn", str(bin_path)], text=True)
    insns = []
    disallowed = []
    zero_idiom_xorps = 0
    in_fn = fn_filters is None
    matched_syms = []
    for line in txt.splitlines():
        if fn_filters is not None:
            m_sym = re.match(r"^[0-9a-f]+ <(.*)>:$", line)
            if m_sym:
                sym = m_sym.group(1)
                in_fn = any(f in sym for f in fn_filters)
                if in_fn:
                    matched_syms.append(sym)
                continue
        if not in_fn:
            continue
        m = re.match(r"^\s+[0-9a-f]+:\s+(.+?)(?:\s*#.*)?$", line)
        if not m:
            continue
        body = m.group(1).strip()
        if not body or body.startswith("."):
            continue
        toks = body.split()
        idx = 0
        while idx < len(toks) - 1 and toks[idx] in X86_PREFIXES:
            idx += 1
        mnem = toks[idx]
        operands = " ".join(toks[idx + 1:])
        insns.append(mnem)
        if mnem == "xorps":
            m_z = re.match(r"^(%xmm\d+),\s*(%xmm\d+)$", operands)
            if m_z and m_z.group(1) == m_z.group(2):
                zero_idiom_xorps += 1
                continue
            disallowed.append(f"{mnem} {operands}")
        elif mnem not in X86_INT_ALLOW:
            disallowed.append(f"{mnem} {operands}")
    return {
        "matched_symbols": len(matched_syms) if fn_filters else "full_binary",
        "total_insns": len(insns),
        "unique_mnemonics": len(set(insns)),
        "fp_arith_ops": len(disallowed),
        "zero_idiom_xorps": zero_idiom_xorps,
        "disallowed_ops": disallowed[:20],
    }


def audit_cuda_sass(bin_path: Path, expected_arch: str = "sm_89") -> dict:
    elf_txt = subprocess.check_output(["cuobjdump", "--list-elf", str(bin_path)], text=True)
    elf_archs = sorted(set(re.findall(r"\.(sm_\d+)\.cubin", elf_txt)))
    txt = subprocess.check_output(["cuobjdump", "-sass", str(bin_path)], text=True)
    kernels = re.findall(r"Function\s*:\s*(\S+)", txt)
    ops = []
    disallowed = []
    for line in txt.splitlines():
        m = re.match(r"^\s*/\*[0-9a-f]+\*/\s+(?:@!?(?:P\d+|PT)\s+)?([A-Z][A-Z0-9_.]*)", line)
        if m:
            op = m.group(1)
            ops.append(op)
            root = op.split(".", 1)[0]
            if root not in CUDA_SASS_ROOT_ALLOW:
                disallowed.append(op)
    arch_ok = (expected_arch in elf_archs) if expected_arch else bool(elf_archs)
    return {
        "elf_archs": elf_archs,
        "expected_arch": expected_arch,
        "arch_verified": arch_ok,
        "kernels": kernels,
        "num_kernels": len(kernels),
        "total_sass_insns": len(ops),
        "unique_sass_opcodes": len(set(ops)),
        "fp_arith_ops": len(disallowed),
        "disallowed_ops": disallowed[:20],
    }


def audit_mac_arm64(mac_host: str, mac_repo: str) -> dict:
    remote_py = f"""
import json, re, subprocess
ALLOW = {sorted(ARM64_INT_ROOT_ALLOW)!r}
ALLOW_SET = set(ALLOW)
FMOV_LANE_RE = re.compile(r"^((?:w|x)\\d+\\s*,\\s*(?:s|d)\\d+|(?:s|d)\\d+\\s*,\\s*(?:w|x)\\d+)$")

def scan(path, fn_filters=None):
    txt = subprocess.check_output(["otool", "-tV", path], text=True)
    insns, disallowed, fmov_lanes = [], [], []
    in_fn = fn_filters is None
    for ln in txt.splitlines():
        if fn_filters is not None and ln.endswith(":") and not ln.startswith((" ", "\\t")):
            in_fn = any(f in ln for f in fn_filters)
            continue
        if not in_fn:
            continue
        m = re.match(r"^[0-9a-f]+\\s+([a-z0-9.]+)(?:\\s+(.*?))?(?:\\s*;.*)?$", ln)
        if not m:
            continue
        mnem = m.group(1)
        ops = (m.group(2) or "").strip()
        insns.append(mnem)
        if mnem == "fmov":
            if FMOV_LANE_RE.match(ops):
                fmov_lanes.append(ops)
            else:
                disallowed.append(f"fmov {{ops}}")
        else:
            root = mnem.split(".", 1)[0]
            if root not in ALLOW_SET:
                disallowed.append(f"{{mnem}} {{ops}}")
    return {{
        "total_insns": len(insns),
        "unique_mnemonics": len(set(insns)),
        "fp_arith_ops": len(disallowed),
        "fmov_lane_moves": len(fmov_lanes),
        "fmov_operands_verified": fmov_lanes,
        "disallowed_ops": disallowed[:20],
    }}

print(json.dumps({{
    "kflo2_arm64": scan("s283_kflo2/kflo2_arm64"),
    "kf_arm64_execute_zero_fp": scan("kf-rs/target/release/kf", ["execute_zero_fp"]),
    "kf_mcp_arm64_execute_zero_fp": scan("kf-rs/target/release/kf-mcp", ["execute_zero_fp"]),
}}))
"""
    out = subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "--", mac_host, f"cd {mac_repo} && python3 -"],
        input=remote_py, text=True,
    )
    return json.loads(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="Strict allowlist zero-FP opcode auditor")
    ap.add_argument("--local-only", action="store_true", help="Skip remote Mac ARM64 SSH scan")
    ap.add_argument("--mac-host", default=os.environ.get("KF_MAC_HOST", ""), help="SSH alias for Mac ARM64")
    ap.add_argument("--mac-repo", default=os.environ.get("KF_MAC_REPO", "$HOME/synapse-git"), help="Repo path on Mac")
    ap.add_argument("--cuda-arch", default=os.environ.get("KF_CUDA_ARCH", "sm_89"), help="Expected CUDA SASS arch")
    ap.add_argument("--out", default=str(OUT_JSON), help="Output JSON path")
    args = ap.parse_args()

    try:
        git_rev = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        git_rev = "archive"

    report: dict = {
        "audit_mode": "strict_integer_allowlist_v2",
        "git_rev_base": git_rev,
        "kf_linux_x86_64_execute_zero_fp": audit_x86_objdump(ROOT / "kf-rs/target/release/kf", ["execute_zero_fp"]),
        "kf_linux_x86_64_kflo2_and_sha256_all": audit_x86_objdump(ROOT / "kf-rs/target/release/kf", ["kflo2", "sha256"]),
        "kf_mcp_linux_x86_64_execute_zero_fp": audit_x86_objdump(ROOT / "kf-rs/target/release/kf-mcp", ["execute_zero_fp"]),
        "kflo2_cpu_linux_x86_64": audit_x86_objdump(ROOT / "s283_kflo2/kflo2_cpu", None),
    }
    cuda_bin = ROOT / "s283_kflo2/kflo2_cuda"
    if cuda_bin.exists():
        report["kflo2_cuda_sm89_sass"] = audit_cuda_sass(cuda_bin, expected_arch=args.cuda_arch)
        assert report["kflo2_cuda_sm89_sass"]["arch_verified"], f"CUDA arch mismatch: {report['kflo2_cuda_sm89_sass']['elf_archs']}"
    if (not args.local_only) and args.mac_host:
        report.update(audit_mac_arm64(args.mac_host, args.mac_repo))

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    for k, v in report.items():
        if isinstance(v, dict) and "fp_arith_ops" in v:
            assert v["fp_arith_ops"] == 0, f"Disallowed/FP ops found in {k}: {v}"


if __name__ == "__main__":
    main()
