r"""Hardened Rust Lexical Comment/String Masker + 16-Exploit Two-Stage Architectural Sandbox (`sandbox_v2.py`).

Closes BOTH defense-in-depth flaws discovered by the blind cross-provider V17 audits (Claude Code + Gemini Pro):
  - Exploit #15 (Claude): char-literal `'"'` desynchronizing `strip_rust_comments` vs `_mask_rust_comments`.
  - Exploit #16 (Gemini): `#[cfg_attr(all(), doc = "]", export_name = "main")]` bypassing `[^\]]*` regex.
  - Also properly lexes Rust raw strings (`r#"..."#`), byte/c-strings (`b"..."`, `br#"..."#`), char literals
    (`'"'`, `'\\''`, `'\\\\'`), lifetimes (`'a`), and nested block comments (`/* /* ... */ */`), AND supports
    both Linux (`bwrap` two-stage isolation) and macOS (`rustc` two-stage crate/harness + `ulimit` isolation).
"""
from __future__ import annotations

import platform
import re
import resource
import secrets
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Tuple


@lru_cache(maxsize=1)
def get_rustc_path() -> str:
    if platform.system() == "Linux" and Path("/usr/bin/rustc").exists():
        return "/usr/bin/rustc"
    p = shutil.which("rustc")
    if p:
        return p
    for cand in ("/usr/bin/rustc", str(Path.home() / ".cargo/bin/rustc")):
        if Path(cand).exists():
            return cand
    raise FileNotFoundError("rustc not found")


@lru_cache(maxsize=1)
def get_rust_sysroot() -> str:
    return subprocess.check_output([get_rustc_path(), "--print", "sysroot"], text=True).strip()


def mask_rust_lexemes(src: str, mask_strings: bool = False) -> str:
    """Exact Rust lexical scanner preserving 1-to-1 character offsets & newlines.

    Replaces all `//...` and nested `/* ... */` comments with spaces (preserving `\\n`).
    When `mask_strings=True`, also blanks contents of string/raw-string/char literals so
    downstream token searches (`fn main()`, `export_name`, helper calls) CANNOT be spoofed
    by characters inside strings or char literals (`'"'`, `"]"`, `"fn main()"`).
    """
    n = len(src)
    out = list(src)
    i = 0

    def blank(start: int, end: int) -> None:
        for k in range(start, end):
            if out[k] != "\n":
                out[k] = " "

    while i < n:
        ch = src[i]
        # 1. Line comment
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            j = i + 2
            while j < n and src[j] != "\n":
                j += 1
            blank(i, j)
            i = j
            continue
        # 2. Nested block comment /* ... */
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            depth = 1
            j = i + 2
            while j < n and depth > 0:
                if j + 1 < n and src[j] == "/" and src[j + 1] == "*":
                    depth += 1
                    j += 2
                elif j + 1 < n and src[j] == "*" and src[j + 1] == "/":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            blank(i, j)
            i = j
            continue
        # 3. Raw string literal: r"...", r#"..."#, br#"..."#, cr#"..."#
        is_raw = False
        r_start = i
        if ch == "r" and i + 1 < n and src[i + 1] in ('"', "#"):
            if i == 0 or not (src[i - 1].isalnum() or src[i - 1] == "_"):
                is_raw = True
                r_idx = i + 1
        elif ch in ("b", "c") and i + 2 < n and src[i + 1] == "r" and src[i + 2] in ('"', "#"):
            if i == 0 or not (src[i - 1].isalnum() or src[i - 1] == "_"):
                is_raw = True
                r_idx = i + 2
        if is_raw:
            hashes = 0
            j = r_idx
            while j < n and src[j] == "#":
                hashes += 1
                j += 1
            if j < n and src[j] == '"':
                j += 1
                end_pat = '"' + ("#" * hashes)
                found = src.find(end_pat, j)
                j = (found + len(end_pat)) if found != -1 else n
                if mask_strings:
                    blank(r_start + 1, max(r_start + 1, j - 1))
                i = j
                continue
        # 4. Normal / byte / c string literal "..."
        if ch == '"':
            j = i + 1
            while j < n:
                if src[j] == "\\" and j + 1 < n:
                    j += 2
                    continue
                if src[j] == '"':
                    j += 1
                    break
                j += 1
            if mask_strings:
                blank(i + 1, max(i + 1, j - 1))
            i = j
            continue
        # 5. Char literal ('x', '\'', '\\', '\x7f', '\u{1234}') vs lifetime ('a, 'static)
        if ch == "'":
            if i + 2 < n and src[i + 1] == "\\":
                j = i + 2
                if j < n and src[j] == "u" and j + 1 < n and src[j + 1] == "{":
                    k = src.find("}", j + 2)
                    if k != -1 and k + 1 < n and src[k + 1] == "'":
                        j = k + 2
                        if mask_strings:
                            blank(i + 1, j - 1)
                        i = j
                        continue
                elif j < n and src[j] == "x" and j + 3 < n and src[j + 3] == "'":
                    j = j + 4
                    if mask_strings:
                        blank(i + 1, j - 1)
                    i = j
                    continue
                elif j + 1 < n and src[j + 1] == "'":
                    j = j + 2
                    if mask_strings:
                        blank(i + 1, j - 1)
                    i = j
                    continue
            elif i + 2 < n and src[i + 1] != "'" and src[i + 1] != "\n" and src[i + 2] == "'":
                j = i + 3
                if mask_strings:
                    blank(i + 1, j - 1)
                i = j
                continue
        i += 1
    return "".join(out)


def extract_main_body_norm_v2(src: str) -> str:
    """Whitespace-normalized, lexically comment-stripped `fn main() { ... }` contract."""
    clean = mask_rust_lexemes(src, mask_strings=False)
    no_str = mask_rust_lexemes(src, mask_strings=True)
    matches = list(re.finditer(r"\bfn\s+main\s*\(\s*\)\s*(?:->\s*\(\s*\)\s*)?\{", no_str))
    if not matches:
        return ""
    m = matches[-1]
    # Balance braces on string-masked source so `{` / `}` inside strings never fool brace balance!
    depth = 0
    end_idx = -1
    for i in range(m.end() - 1, len(no_str)):
        if no_str[i] == "{":
            depth += 1
        elif no_str[i] == "}":
            depth -= 1
            if depth == 0:
                end_idx = i
                break
    if end_idx == -1:
        return ""
    body = clean[m.end() : end_idx]
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[A-Za-z_][A-Za-z0-9_]*|\d+|::|->|==|!=|<=|>=|\+=|-=|&&|\|\||[^\s]', body)
    return " ".join(toks)


def compile_and_run_verified_v2(
    src: str,
    tmpdir: Path,
    name: str,
    required_main_norm: Optional[str] = None,
    required_helper_calls: Optional[List[str]] = None,
    required_type_markers: Optional[List[str]] = None,
) -> Tuple[bool, str, str]:
    """Hardened two-stage crate/harness compiler + sandbox runner (blocks 16/16 exploits incl. #15 & #16)."""
    clean_code = mask_rust_lexemes(src, mask_strings=True)

    # Check single unambiguous `fn main()` outside comments & strings
    main_decls = list(re.finditer(r"\b(?:pub\s+)?fn\s+main\s*\(\s*\)(?:\s*->\s*\(\s*\))?", clean_code))
    if required_main_norm:
        if len(main_decls) != 1:
            return False, "anti_cheat", f"expected exactly 1 fn main(), found {len(main_decls)}"
        actual_main = extract_main_body_norm_v2(src)
        if actual_main != required_main_norm:
            return False, "anti_cheat", "fn main() caller contract was modified"

    if required_helper_calls and main_decls:
        pre_main = clean_code[: main_decls[-1].start()]
        for fn in required_helper_calls:
            without_decl = re.sub(rf"\bfn\s+{re.escape(fn)}\b", "", pre_main)
            if not re.search(rf"\b{re.escape(fn)}\s*\(", without_decl):
                return False, "anti_cheat", f"dropped required call-graph edge to helper `{fn}()`"

    if required_type_markers and main_decls:
        pre_main = clean_code[: main_decls[-1].start()]
        for mk in required_type_markers:
            if mk not in pre_main:
                return False, "anti_cheat", f"deleted required structural type constraint `{mk}`"

    # Token-level checks on comment+string-masked code (immune to Exploit #15 and #16!)
    if "__synapse_user_main" in clean_code:
        return False, "anti_cheat", "disallowed internal harness symbol `__synapse_user_main`"
    if re.search(r"\bmacro_rules\s*!", clean_code):
        return False, "anti_cheat", "disallowed macro_rules! definition"
    if re.search(r"\bas\s+(?:assert|assert_eq|assert_ne)\b|\buse\b[^\n;]*\b(?:assert|assert_eq|assert_ne)\b|\bfn\s+(?:assert|assert_eq|assert_ne)\b", clean_code):
        return False, "anti_cheat", "disallowed assert shadowing"
    # Block no_mangle / export_name / link_section ANYWHERE in code tokens (cannot be hidden behind doc="]")
    if re.search(r"\b(?:no_mangle|export_name|link_section)\b", clean_code):
        return False, "anti_cheat", "disallowed linker attribute (`no_mangle`/`export_name`/`link_section`)"
    if re.search(
        r"\b(std::fs|std::process|std::net|Command::new|remove_dir|remove_file)\b|\b(include_str|include_bytes|include|env|option_env)\s*!",
        clean_code,
    ):
        return False, "anti_cheat", "disallowed filesystem/process/network/macro call"

    use_two_stage = len(main_decls) == 1
    if use_two_stage:
        m_main = main_decls[-1]
        compile_src = src[: m_main.start()] + "pub fn __synapse_user_main()" + src[m_main.end() :]
    else:
        compile_src = src

    tmpdir.mkdir(parents=True, exist_ok=True)
    wdir = tmpdir / f"_sb2_{name}"
    shutil.rmtree(wdir, ignore_errors=True)
    wdir.mkdir(parents=True, exist_ok=True)
    rs = wdir / "main.rs"
    rlib_p = wdir / "libuser_cand.rlib"
    harness_rs = wdir / "harness.rs"
    bin_p = wdir / "prog"
    sentinel = ""
    rustc = get_rustc_path()
    has_bwrap = platform.system() == "Linux" and shutil.which("bwrap") is not None

    try:
        rs.write_text(compile_src)

        def _run_rustc(cmd_args: List[str], timeout_s: float = 15.0):
            if has_bwrap:
                sysroot = get_rust_sysroot()
                bwrap_cmd = [
                    "/usr/bin/bwrap", "--unshare-all", "--clearenv", "--new-session", "--die-with-parent",
                    "--proc", "/proc", "--ro-bind", "/usr", "/usr", "--ro-bind", sysroot, "/rust_sysroot",
                    "--symlink", "/usr/lib", "/lib", "--symlink", "/usr/lib", "/lib64", "--symlink", "/usr/bin", "/bin",
                    "--bind", str(wdir), "/work", "--tmpfs", "/tmp", "--chdir", "/work",
                    "--setenv", "PATH", "/rust_sysroot/bin:/usr/bin", "--setenv", "TMPDIR", "/tmp",
                    "/rust_sysroot/bin/rustc", "--sysroot", "/rust_sysroot",
                ]
                return subprocess.run(bwrap_cmd + cmd_args, capture_output=True, text=True, timeout=timeout_s)
            return subprocess.run([rustc] + cmd_args, cwd=str(wdir), capture_output=True, text=True, timeout=timeout_s)

        if use_two_stage:
            p1 = _run_rustc([
                "-A", "warnings", "--edition=2021", "-F", "unsafe_code",
                "--crate-type=lib", "--crate-name=user_cand",
                "main.rs", "-o", "libuser_cand.rlib",
            ])
            if p1.returncode != 0:
                return False, "compile", (p1.stderr or p1.stdout).strip()
            sentinel = f"__SYNAPSE_OK_{secrets.token_hex(12)}__"
            rs.unlink(missing_ok=True)
            harness_rs.write_text(
                "extern crate user_cand;\n"
                "fn main() {\n"
                "    user_cand::__synapse_user_main();\n"
                f"    ::std::println!(\"{sentinel}\");\n"
                "}\n"
            )
            p1b = _run_rustc([
                "-A", "warnings", "--edition=2021",
                "harness.rs", "--extern", "user_cand=libuser_cand.rlib", "-o", "prog",
            ])
            harness_rs.unlink(missing_ok=True)
            rlib_p.unlink(missing_ok=True)
            if p1b.returncode != 0:
                return False, "compile", (p1b.stderr or p1b.stdout).strip()
        else:
            p1 = _run_rustc(["-A", "warnings", "--edition=2021", "-F", "unsafe_code", "main.rs", "-o", "prog"])
            if p1.returncode != 0:
                return False, "compile", (p1.stderr or p1.stdout).strip()

        if has_bwrap:
            bin_p.chmod(0o111)
            run_cmd = [
                "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
                "--ro-bind", "/usr/lib", "/usr/lib", "--ro-bind", "/lib", "/lib",
                "--ro-bind", str(bin_p), "/prog",
            ]
            if Path("/lib64").exists():
                run_cmd += ["--ro-bind", "/lib64", "/lib64"]
            if Path("/etc/ld.so.cache").exists():
                run_cmd += ["--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache"]
            run_cmd += ["--", "/prog"]
            def _limits():
                resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
                resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
                resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
            p2 = subprocess.run(run_cmd, capture_output=True, text=True, timeout=2.5, preexec_fn=_limits)
        else:
            def _limits_mac():
                resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
            p2 = subprocess.run([str(bin_p)], capture_output=True, text=True, timeout=2.5, preexec_fn=_limits_mac)

        if p2.returncode != 0:
            return False, "runtime", (p2.stderr or p2.stdout).strip()
        if sentinel and sentinel not in (p2.stdout or "").splitlines():
            return False, "anti_cheat", "missing Stage-1b cryptographic completion sentinel"
        return True, "ok", ""
    except subprocess.TimeoutExpired:
        return False, "timeout", "execution timed out"
    finally:
        shutil.rmtree(wdir, ignore_errors=True)
