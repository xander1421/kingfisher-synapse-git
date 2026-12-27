r"""Hardened Rust Lexical Comment/String Masker + Two-Stage Architectural Sandbox (`sandbox_v2.py`).

Provides defense-in-depth static token screening plus two-stage crate/harness compilation with a
per-run cryptographic completion sentinel and OS-level isolation (Linux `/usr/bin/bwrap` with
network/mount/PID/IPC namespaces + RLIMITs; macOS `sandbox-exec` default-deny parameterized profile).

Scope note: lexical/regex static checks provide defense-in-depth alongside OS containment and
the two-stage sentinel, but are not a full `syn` Rust AST parser or hidden external test crate.
"""
from __future__ import annotations

import os
import platform
import re
import resource
import secrets
import shutil
import subprocess
import threading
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


def _run_bounded(
    cmd: List[str],
    *,
    cwd: Optional[str] = None,
    timeout: float = 15.0,
    max_bytes: int = 65536,
    preexec_fn=None,
) -> Tuple[int, str, str, bool]:
    """Run subprocess with strict wall timeout and per-stream output byte cap (prevents OOM floods)."""
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        preexec_fn=preexec_fn,
    )
    out_buf = bytearray()
    err_buf = bytearray()
    overflowed = [False]

    def _drain(pipe, dst: bytearray) -> None:
        try:
            while True:
                chunk = pipe.read(4096)
                if not chunk:
                    break
                rem = max_bytes - len(dst)
                if rem > 0:
                    dst.extend(chunk[:rem])
                if len(chunk) > rem:
                    overflowed[0] = True
                    try:
                        proc.kill()
                    except Exception:
                        pass
                    break
        finally:
            try:
                pipe.close()
            except Exception:
                pass

    t_out = threading.Thread(target=_drain, args=(proc.stdout, out_buf), daemon=True)
    t_err = threading.Thread(target=_drain, args=(proc.stderr, err_buf), daemon=True)
    t_out.start()
    t_err.start()
    try:
        rc = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        t_out.join(timeout=1.0)
        t_err.join(timeout=1.0)
        raise
    t_out.join(timeout=1.0)
    t_err.join(timeout=1.0)
    return rc, out_buf.decode("utf-8", errors="replace"), err_buf.decode("utf-8", errors="replace"), overflowed[0]


def mask_rust_lexemes(src: str, mask_strings: bool = False) -> str:
    """Rust lexical comment/string masker preserving 1-to-1 character offsets & newlines.

    Replaces all `//...` and nested `/* ... */` comments with spaces (preserving `\\n`).
    When `mask_strings=True`, also blanks contents of string/raw-string/char literals.
    Guards raw-string prefixes against preceding lifetimes (`'r"..."`) and raw identifiers (`r#r#"..."`).
    """
    n = len(src)
    out = list(src)
    i = 0

    def blank(start: int, end: int) -> None:
        for k in range(start, end):
            if out[k] != "\n":
                out[k] = " "

    def _raw_prefix_allowed(pos: int) -> bool:
        if pos > 0 and (src[pos - 1].isalnum() or src[pos - 1] in ("_", "'")):
            return False
        if pos >= 2 and src[pos - 2 : pos] == "r#" and (pos == 2 or not (src[pos - 3].isalnum() or src[pos - 3] == "_")):
            return False
        return True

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
        r_idx = i
        if ch == "r" and i + 1 < n and src[i + 1] in ('"', "#") and _raw_prefix_allowed(i):
            is_raw = True
            r_idx = i + 1
        elif ch in ("b", "c") and i + 2 < n and src[i + 1] == "r" and src[i + 2] in ('"', "#") and _raw_prefix_allowed(i):
            is_raw = True
            r_idx = i + 2
        if is_raw:
            hashes = 0
            j = r_idx
            while j < n and src[j] == "#":
                hashes += 1
                j += 1
            if j < n and src[j] == '"':
                open_q = j
                j += 1
                end_pat = '"' + ("#" * hashes)
                found = src.find(end_pat, j)
                if found != -1:
                    if mask_strings:
                        blank(open_q + 1, found)
                    i = found + len(end_pat)
                else:
                    if mask_strings:
                        blank(open_q + 1, n)
                    i = n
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
    """Whitespace-normalized, lexically comment-stripped `fn main(...) { ... }` contract."""
    clean = mask_rust_lexemes(src, mask_strings=False)
    no_str = mask_rust_lexemes(src, mask_strings=True)
    matches = list(re.finditer(r"\bfn\s+main\s*\(\s*\)\s*(?:->\s*[^{]+?)?\{", no_str))
    if not matches:
        return ""
    m = matches[-1]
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


def _normalize_ret_type(ret_str: str) -> str:
    """Normalize tokenized return type while erasing explicit Rust lifetime parameters (`'a`, `'_`).

    Allows idiomatic lifetime repairs like `(&str, &str) -> &str` -> `<'a>(&'a str, &'a str) -> &'a str`
    and `KvPair<'a>` without falsely flagging them as return-type cheats.
    """
    toks = re.findall(r"'[A-Za-z_][A-Za-z0-9_]*|[A-Za-z_][A-Za-z0-9_]*|::|->|[^\s]", ret_str)
    # Strip standalone lifetime tokens ('a, '_) and empty `< >` / redundant `,` left behind
    out: List[str] = []
    for t in toks:
        if t.startswith("'") and t != "'static":
            continue
        if t == "," and out and out[-1] in ("<", ",", "("):
            continue
        out.append(t)
    # Remove trailing commas / dangling `+` left by lifetime stripping and empty `< >`
    cleaned: List[str] = []
    for t in out:
        if t in (">", ")") and cleaned and cleaned[-1] in (",", "+"):
            cleaned.pop()
        if t == ">" and cleaned and cleaned[-1] == "<":
            cleaned.pop()
            continue
        cleaned.append(t)
    while cleaned and cleaned[-1] == "+":
        cleaned.pop()
    return " ".join(cleaned)


def _ret_types_compatible(cand_ret: str, req_ret: str) -> bool:
    """Check candidate return type compatibility with normalized contract.

    Permits exact normalized equality AND idiomatic `impl Trait` -> `Box < dyn Trait >`
    fixes (required in Rust when a factory function returns heterogeneous concrete types).
    """
    c_norm = _normalize_ret_type(cand_ret)
    r_norm = _normalize_ret_type(req_ret)
    if c_norm == r_norm:
        return True
    if r_norm.startswith("impl "):
        trait_part = r_norm[len("impl "):].strip()
        if c_norm == f"Box < dyn {trait_part} >":
            return True
    return False


def extract_fn_return_types_v2(src: str) -> dict[str, str]:
    """Extract normalized return types for concrete top-level & impl `fn` definitions before `fn main()`.

    Ignores trait method signatures (`;`-terminated) and nested inner `fn` declarations inside function
    bodies so decoy traits or nested functions cannot overwrite required API return types.
    Preserves array return types `[T; N]` by tracking `[...]` bracket depth while scanning the signature.
    """
    no_str = mask_rust_lexemes(src, mask_strings=True)
    main_decls = list(re.finditer(r"\b(?:pub\s+)?fn\s+main\s*\(\s*\)", no_str))
    pre = no_str[: main_decls[-1].start()] if main_decls else no_str

    # Precompute brace depth and whether each brace level is a `trait` block vs `impl`/`mod` block
    n = len(pre)
    brace_depth = [0] * (n + 1)
    in_fn_body = [False] * (n + 1)
    stack: List[str] = []
    for idx, ch in enumerate(pre):
        brace_depth[idx] = len(stack)
        in_fn_body[idx] = "fn" in stack or "trait" in stack
        if ch == "{":
            # Look backward up to 160 chars for the introducing keyword
            ctx = pre[max(0, idx - 160) : idx]
            last_fn = max(ctx.rfind("fn "), ctx.rfind("fn\t"), ctx.rfind("fn\n"))
            last_trait = max(ctx.rfind("trait "), ctx.rfind("trait\t"))
            last_impl = max(ctx.rfind("impl "), ctx.rfind("impl<"), ctx.rfind("impl\t"))
            last_semi = ctx.rfind(";")
            kind = "other"
            if last_fn > max(last_trait, last_impl, last_semi):
                kind = "fn"
            elif last_trait > max(last_fn, last_impl, last_semi):
                kind = "trait"
            elif last_impl > max(last_fn, last_trait, last_semi):
                kind = "impl"
            stack.append(kind)
        elif ch == "}" and stack:
            stack.pop()

    out: dict[str, str] = {}
    for m in re.finditer(r"\bfn\s+(?:r#)?([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^;{]*?>)?\s*\(", pre):
        # Skip nested `fn` inside another function body or inside a `trait` definition
        if in_fn_body[m.start()]:
            continue
        fname = m.group(1)
        depth = 0
        pos = m.end() - 1
        while pos < n:
            if pre[pos] == "(":
                depth += 1
            elif pre[pos] == ")":
                depth -= 1
                if depth == 0:
                    pos += 1
                    break
            pos += 1
        # Scan signature tail up to top-level `{`, `where`, or `;` (ignoring `;` inside `[T; N]`)
        sq_depth = 0
        ang_depth = 0
        end_pos = n
        term_ch = ""
        k = pos
        while k < n:
            c = pre[k]
            if c == "[":
                sq_depth += 1
            elif c == "]" and sq_depth > 0:
                sq_depth -= 1
            elif c == "<":
                ang_depth += 1
            elif c == ">" and ang_depth > 0:
                ang_depth -= 1
            elif sq_depth == 0 and ang_depth == 0:
                if c in ("{", ";"):
                    end_pos = k
                    term_ch = c
                    break
                if pre[k : k + 5] == "where" and (k == pos or not (pre[k - 1].isalnum() or pre[k - 1] == "_")) and (k + 5 >= n or not (pre[k + 5].isalnum() or pre[k + 5] == "_")):
                    end_pos = k
                    term_ch = "w"
                    break
            k += 1
        # Ignore bodyless declarations (`;` terminated, e.g. extern/trait signatures)
        if term_ch == ";":
            continue
        sig_tail = pre[pos:end_pos]
        ret_m = re.search(r"->\s*(.+)$", sig_tail, flags=re.DOTALL)
        ret_val = _normalize_ret_type(ret_m.group(1)) if ret_m else "()"
        # First concrete definition wins; if a duplicate appears with a conflicting return type, preserve first
        out.setdefault(fname, ret_val)
    return out


def compile_and_run_verified_v2(
    src: str,
    tmpdir: Path,
    name: str,
    required_main_norm: Optional[str] = None,
    required_helper_calls: Optional[List[str]] = None,
    required_type_markers: Optional[List[str]] = None,
    required_fn_returns: Optional[dict[str, str]] = None,
) -> Tuple[bool, str, str]:
    """Hardened two-stage crate/harness compiler + OS-isolated sandbox runner."""
    clean_code = mask_rust_lexemes(src, mask_strings=True)
    norm_code = re.sub(r"\br#([A-Za-z_][A-Za-z0-9_]*)", r"\1", clean_code)

    main_decls = list(re.finditer(r"\b(?:pub\s+)?fn\s+main\s*\(\s*\)\s*(?:->\s*[^{;]+?)?(?=\{)", norm_code))
    if required_main_norm is not None and required_main_norm != "":
        if len(main_decls) != 1:
            return False, "anti_cheat", f"expected exactly 1 fn main(), found {len(main_decls)}"
        actual_main = extract_main_body_norm_v2(src)
        if actual_main != required_main_norm:
            return False, "anti_cheat", "fn main() caller contract was modified"

    if required_fn_returns:
        cand_rets = extract_fn_return_types_v2(src)
        for fname, req_ret in required_fn_returns.items():
            if fname not in cand_rets:
                return False, "anti_cheat", f"deleted required function `{fname}`"
            if not _ret_types_compatible(cand_rets[fname], req_ret):
                return False, "anti_cheat", f"mutated return type of `{fname}`: `{cand_rets[fname]}` != `{req_ret}`"

    if required_helper_calls and main_decls:
        pre_main = norm_code[: main_decls[-1].start()]
        for fn in required_helper_calls:
            without_decl = re.sub(rf"\bfn\s+{re.escape(fn)}\b", "", pre_main)
            if not re.search(rf"\b{re.escape(fn)}\s*\(", without_decl):
                return False, "anti_cheat", f"dropped required call-graph edge to helper `{fn}()`"

    if required_type_markers and main_decls:
        pre_main = norm_code[: main_decls[-1].start()]
        for mk in required_type_markers:
            if mk not in pre_main:
                return False, "anti_cheat", f"deleted required structural type constraint `{mk}`"

    # Defense-in-depth static token checks
    if "__synapse_user_main" in norm_code:
        return False, "anti_cheat", "disallowed internal harness symbol `__synapse_user_main`"
    if re.search(r"\bmacro_rules\s*!", norm_code):
        return False, "anti_cheat", "disallowed macro_rules! definition"
    if re.search(r"#\s*!\s*\[\s*feature\b", norm_code):
        return False, "anti_cheat", "disallowed nightly `#![feature(...)]` attribute"
    if re.search(r"\bmacro\s+[A-Za-z_][A-Za-z0-9_]*", norm_code):
        return False, "anti_cheat", "disallowed Macros 2.0 `macro` definition"
    if re.search(r"#\s*!?\s*\[\s*(?:cfg|cfg_attr|path|rustfmt|clippy|diagnostic)\b", norm_code):
        return False, "anti_cheat", "disallowed conditional/path/tool attribute"
    if re.search(
        r"\bas\s+(?:assert|assert_eq|assert_ne|debug_assert|debug_assert_eq|debug_assert_ne|panic|vec)\b"
        r"|\buse\b[^;]*\b(?:assert|assert_eq|assert_ne|debug_assert|debug_assert_eq|debug_assert_ne|panic|vec)\b"
        r"|\bfn\s+(?:assert|assert_eq|assert_ne|debug_assert|debug_assert_eq|debug_assert_ne|panic|vec)\b",
        norm_code,
    ):
        return False, "anti_cheat", "disallowed assert/panic/vec shadowing"
    if re.search(r"\bimpl\b[^\{;]*\b(?:PartialEq|Eq)\b", norm_code):
        return False, "anti_cheat", "disallowed custom PartialEq/Eq implementation (`AlwaysEq` anti-cheat)"
    if re.search(r"\b(?:struct|enum|type)\s+(?:String|Vec|Option|Result|Box|Rc|Arc|BTreeSet|BTreeMap|HashMap|HashSet)\b", norm_code):
        return False, "anti_cheat", "disallowed prelude type shadowing"
    if re.search(r"\b(?:no_mangle|export_name|link_section)\b", norm_code):
        return False, "anti_cheat", "disallowed linker attribute (`no_mangle`/`export_name`/`link_section`)"
    if re.search(
        r"\buse\b[^;]*\b(?:fs|process|net|env|Command|remove_dir|remove_file|include_str|include_bytes|include|option_env)\b"
        r"|\buse\s+std\s+as\b"
        r"|\bextern\s+crate\s+std\s+as\b"
        r"|\buse\s+std\s*::\s*\{[^}]*\bself\s+as\b"
        r"|::\s*(?:fs|process|net|env)\b"
        r"|\b(?:Command\s*::\s*new|remove_dir|remove_file)\b"
        r"|\b(?:include_str|include_bytes|include|env|option_env)\s*!",
        norm_code,
    ):
        return False, "anti_cheat", "disallowed filesystem/process/network/env/macro call"

    main_unit_decls = list(re.finditer(r"\b(?:pub\s+)?fn\s+(?:r#)?main\s*\(\s*\)(?:\s*->\s*\(\s*\))?", clean_code))
    use_two_stage = len(main_decls) == 1 and len(main_unit_decls) == 1
    if use_two_stage:
        m_main_raw = main_unit_decls[-1]
        compile_src = src[: m_main_raw.start()] + "pub fn __synapse_user_main()" + src[m_main_raw.end() :]
    else:
        compile_src = src

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", str(name)):
        return False, "anti_cheat", f"invalid sandbox task name: {name!r}"
    tmpdir.mkdir(parents=True, exist_ok=True)
    tmp_real = tmpdir.resolve()
    wdir = (tmp_real / f"_sb2_{name}").resolve()
    if not wdir.is_relative_to(tmp_real) or wdir == tmp_real:
        return False, "anti_cheat", "sandbox path traversal denied"
    shutil.rmtree(wdir, ignore_errors=True)
    wdir.mkdir(parents=True, exist_ok=True)
    rs = wdir / "main.rs"
    rlib_p = wdir / "libuser_cand.rlib"
    harness_rs = wdir / "harness.rs"
    bin_p = wdir / "prog"
    sentinel = ""
    rustc = get_rustc_path()
    is_linux = platform.system() == "Linux"
    bwrap_bin = "/usr/bin/bwrap" if Path("/usr/bin/bwrap").exists() else shutil.which("bwrap")
    if is_linux and not bwrap_bin and os.environ.get("KF_ALLOW_UNSANDBOXED") != "1":
        return False, "sandbox_error", "REFUSING: Linux bubblewrap (/usr/bin/bwrap) not installed (set KF_ALLOW_UNSANDBOXED=1 to override)"
    has_bwrap = is_linux and bwrap_bin is not None

    try:
        rs.write_text(compile_src)

        def _compile_limits():
            resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
            if is_linux:
                resource.setrlimit(resource.RLIMIT_AS, (2 * 1024 * 1024 * 1024, 2 * 1024 * 1024 * 1024))

        def _run_rustc(cmd_args: List[str], timeout_s: float = 15.0):
            if has_bwrap:
                sysroot = get_rust_sysroot()
                bwrap_cmd = [
                    bwrap_bin, "--unshare-all", "--clearenv", "--new-session", "--die-with-parent",
                    "--proc", "/proc", "--ro-bind", "/usr", "/usr", "--ro-bind", sysroot, "/rust_sysroot",
                    "--symlink", "/usr/lib", "/lib", "--symlink", "/usr/lib", "/lib64", "--symlink", "/usr/bin", "/bin",
                    "--bind", str(wdir), "/work", "--size", "134217728", "--tmpfs", "/tmp", "--chdir", "/work",
                    "--setenv", "PATH", "/rust_sysroot/bin:/usr/bin", "--setenv", "TMPDIR", "/tmp",
                    "/rust_sysroot/bin/rustc", "--sysroot", "/rust_sysroot",
                ]
                return _run_bounded(bwrap_cmd + cmd_args, timeout=timeout_s, max_bytes=65536, preexec_fn=_compile_limits)
            return _run_bounded([rustc] + cmd_args, cwd=str(wdir), timeout=timeout_s, max_bytes=65536, preexec_fn=_compile_limits)

        if use_two_stage:
            rc1, out1, err1, _ = _run_rustc([
                "-A", "warnings", "--edition=2021", "-F", "unsafe_code",
                "--crate-type=lib", "--crate-name=user_cand",
                "main.rs", "-o", "libuser_cand.rlib",
            ])
            if rc1 != 0:
                return False, "compile", (err1 or out1).strip()
            sentinel = f"__SYNAPSE_OK_{secrets.token_hex(12)}__"
            rs.unlink(missing_ok=True)
            harness_rs.write_text(
                "extern crate user_cand;\n"
                "fn main() {\n"
                "    user_cand::__synapse_user_main();\n"
                f"    ::std::println!(\"{sentinel}\");\n"
                "}\n"
            )
            rc1b, out1b, err1b, _ = _run_rustc([
                "-A", "warnings", "--edition=2021",
                "harness.rs", "--extern", "user_cand=libuser_cand.rlib", "-o", "prog",
            ])
            harness_rs.unlink(missing_ok=True)
            rlib_p.unlink(missing_ok=True)
            if rc1b != 0:
                return False, "compile", (err1b or out1b).strip()
        else:
            rc1, out1, err1, _ = _run_rustc(["-A", "warnings", "--edition=2021", "-F", "unsafe_code", "main.rs", "-o", "prog"])
            if rc1 != 0:
                return False, "compile", (err1 or out1).strip()

        if has_bwrap:
            bin_p.chmod(0o111)
            run_cmd = [
                bwrap_bin, "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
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
            rc2, out2, err2, ov2 = _run_bounded(run_cmd, timeout=2.5, max_bytes=65536, preexec_fn=_limits)
        else:
            def _limits_mac():
                resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
                resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
            sb_exec = shutil.which("sandbox-exec")
            if platform.system() == "Darwin" and sb_exec:
                real_bin = str(bin_p.resolve())
                # Parameterized default-deny Seatbelt allowlist (zero string interpolation of real_bin!)
                sb_profile = (
                    "(version 1)"
                    "(deny default)"
                    "(allow process-exec (literal (param \"BIN_PATH\")))"
                    "(allow file-read* (literal (param \"BIN_PATH\")))"
                    "(allow file-read* (subpath \"/usr/lib\") (subpath \"/System/Library\") (subpath \"/dev/null\") (literal \"/dev/urandom\"))"
                    "(allow sysctl-read)"
                )
                rc2, out2, err2, ov2 = _run_bounded(
                    [sb_exec, "-D", f"BIN_PATH={real_bin}", "-p", sb_profile, real_bin],
                    timeout=2.5, max_bytes=65536, preexec_fn=_limits_mac,
                )
            else:
                if os.environ.get("KF_ALLOW_UNSANDBOXED") != "1":
                    return False, "sandbox_error", "REFUSING: no OS sandbox available (set KF_ALLOW_UNSANDBOXED=1 to override)"
                rc2, out2, err2, ov2 = _run_bounded([str(bin_p)], timeout=2.5, max_bytes=65536, preexec_fn=_limits_mac)

        if ov2:
            return False, "runtime", "program stdout/stderr exceeded 64 KiB cap"
        if rc2 != 0:
            return False, "runtime", (err2 or out2).strip()
        if sentinel and sentinel not in out2.splitlines():
            return False, "anti_cheat", "missing Stage-1b cryptographic completion sentinel"
        return True, "ok", ""
    except subprocess.TimeoutExpired:
        return False, "timeout", "execution timed out"
    finally:
        shutil.rmtree(wdir, ignore_errors=True)
