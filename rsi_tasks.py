"""Strictly 3-way split Rust compiler-verified benchmark for Bounded RSI (Zero Human Rules).

Splits have ZERO overlap in struct names, function names, variable names, or test values:
  - DISCOVER_1BUG (15 tasks): atomic Rust compiler errors across 15 error idioms
  - DISCOVER_2BUG (12 tasks): compositional 2-error Rust programs
  - GATE_VAL (10 tasks): independent validation tasks for external PoM gate
  - NEARMISS (10 tasks): simpler Rust errors testing regression safety
  - HELD_OUT_TEST_1BUG (15 tasks) + HELD_OUT_TEST_2BUG (12 tasks) = 27 strictly unseen tests

ZERO human fix rules exist anywhere in this file. `_oracle_gold` is used ONLY once at
startup to verify every task is genuinely broken and genuinely solvable under `/usr/bin/rustc`,
then stripped completely before any model, discovery, or retrieval component touches the tasks.
"""
from __future__ import annotations

import re
import resource
import secrets
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple


@lru_cache(maxsize=1)
def _get_rust_sysroot() -> str:
    return subprocess.check_output(["/usr/bin/rustc", "--print", "sysroot"], text=True).strip()


def _mask_rust_comments(src: str) -> str:
    """Replace Rust comments with spaces preserving exact character offsets & newlines."""
    out = re.sub(r"/\*[\s\S]*?\*/", lambda m: "".join("\n" if ch == "\n" else " " for ch in m.group(0)), src)
    out = re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), out)
    return out


def strip_rust_comments(src: str) -> str:
    """Strip /* ... */ and // ... comments while keeping code & string literals intact."""
    out = []
    i, n = 0, len(src)
    in_str = False
    while i < n:
        ch = src[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(src[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and src[i + 1] == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
        elif ch == "/" and i + 1 < n and src[i + 1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def extract_main_asserts(src: str) -> List[str]:
    """Extract all `assert!(...)` / `assert_eq!(...)` statements from `fn main()` (balanced parens)."""
    clean = strip_rust_comments(src)
    m = re.search(r"fn\s+main\s*\(\s*\)\s*\{(.*)\}\s*$", clean, flags=re.S)
    if not m:
        return []
    body = m.group(1)
    stmts: List[str] = []
    for hm in re.finditer(r"assert(?:_eq)?!\s*\(", body):
        start = hm.start()
        i = hm.end() - 1
        depth = 0
        in_str = False
        while i < len(body):
            ch = body[i]
            if in_str:
                if ch == "\\" and i + 1 < len(body):
                    i += 2
                    continue
                if ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        j = i + 1
                        while j < len(body) and body[j].isspace():
                            j += 1
                        end = j + 1 if (j < len(body) and body[j] == ";") else i + 1
                        stmts.append(re.sub(r"\s+", " ", body[start:end]).strip())
                        break
            i += 1
    return stmts


def extract_main_body_norm(src: str) -> str:
    """Return whitespace-normalized, comment-stripped `fn main() { ... }` body (immutable caller contract)."""
    clean = strip_rust_comments(src)
    m = re.search(r"fn\s+main\s*\(\s*\)\s*\{(.*)\}\s*$", clean, flags=re.S)
    if not m:
        return ""
    # Normalize spaces around punctuation so formatting-only diffs don't false-fail,
    # while ANY token/mutability/assertion edit (like `&c` -> `&mut c`) fails immediately!
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[A-Za-z_][A-Za-z0-9_]*|\d+|::|->|==|!=|<=|>=|\+=|-=|&&|\|\||[^\s]', m.group(1))
    return " ".join(toks)


def extract_required_helper_calls(src: str) -> List[str]:
    """Extract non-main helper function names that are BOTH defined and called outside `fn main()`.

    Enforces SpannerCG/SCIP-style call-edge preservation so the model cannot reward-hack
    by deleting a helper call and returning a hardcoded constant (like `total_len(ch) -> 1`).
    """
    clean = strip_rust_comments(src)
    pre_main = re.split(r"\bfn\s+main\s*\(", clean, maxsplit=1)[0]
    defined = [fn for fn in re.findall(r"\bfn\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", pre_main) if fn != "main"]
    req = []
    for fn in dict.fromkeys(defined):
        # Count occurrences of `fn(` outside its own `fn <name>` declaration
        without_decl = re.sub(rf"\bfn\s+{re.escape(fn)}\b", "", pre_main)
        if re.search(rf"\b{re.escape(fn)}\s*\(", without_decl):
            req.append(fn)
    return req


def extract_required_type_markers(src: str) -> List[str]:
    """Extract structural Rust constraint types present in `buggy_src` that a valid fix cannot delete."""
    clean = strip_rust_comments(src)
    pre_main = re.split(r"\bfn\s+main\s*\(", clean, maxsplit=1)[0]
    markers = []
    for tok in ("PhantomPinned", "Cell<", "Pin<", "dyn "):
        if tok in pre_main:
            markers.append(tok)
    return markers


def compile_and_run_verified(
    src: str,
    tmpdir: Path,
    name: str,
    required_asserts: List[str] | None = None,
    required_main_norm: str | None = None,
    required_helper_calls: List[str] | None = None,
    required_type_markers: List[str] | None = None,
) -> Tuple[bool, str, str]:
    """Compile with real `/usr/bin/rustc -A warnings --edition=2021` AND execute native binary.

    Enforces SpannerCG-inspired structural anti-reward-hacking invariants:
      1. Immutable `fn main()` caller/test contract (prevents `&c -> &mut c` API mutation!)
      2. Preserved intra-file helper call edges (prevents `total_len(ch) -> 1` shortcut!)
      3. Disallowed `std::fs` / `std::process` calls in generated binaries.
    """
    if required_main_norm:
        actual_main = extract_main_body_norm(src)
        if actual_main != required_main_norm:
            return False, "anti_cheat", "fn main() caller contract was modified"
    elif required_asserts:
        clean = strip_rust_comments(src)
        m = re.search(r"fn\s+main\s*\(\s*\)\s*\{(.*)\}\s*$", clean, flags=re.S)
        if not m:
            return False, "anti_cheat", "missing fn main() block"
        norm_body = re.sub(r"\s+", " ", m.group(1))
        for req in required_asserts:
            if req not in norm_body:
                return False, "anti_cheat", f"missing executable assertion: {req}"

    if required_helper_calls:
        clean = strip_rust_comments(src)
        pre_main = re.split(r"\bfn\s+main\s*\(", clean, maxsplit=1)[0]
        for fn in required_helper_calls:
            without_decl = re.sub(rf"\bfn\s+{re.escape(fn)}\b", "", pre_main)
            if not re.search(rf"\b{re.escape(fn)}\s*\(", without_decl):
                return False, "anti_cheat", f"dropped required call-graph edge to helper `{fn}()`"

    if required_type_markers:
        clean = strip_rust_comments(src)
        pre_main = re.split(r"\bfn\s+main\s*\(", clean, maxsplit=1)[0]
        for mk in required_type_markers:
            if mk not in pre_main:
                return False, "anti_cheat", f"deleted required structural type constraint `{mk}`"

    clean_all = strip_rust_comments(src)
    if "__synapse_user_main" in clean_all:
        return False, "anti_cheat", "disallowed internal harness symbol `__synapse_user_main`"
    if re.search(r"\bmacro_rules\s*!", clean_all):
        return False, "anti_cheat", "disallowed macro_rules! definition (prevents assert shadowing)"
    if re.search(r"\bas\s+(?:assert|assert_eq|assert_ne)\b|\buse\b[^\n;]*\b(?:assert|assert_eq|assert_ne)\b|\bfn\s+(?:assert|assert_eq|assert_ne)\b", clean_all):
        return False, "anti_cheat", "disallowed assert/assert_eq aliasing or shadowing"
    if re.search(r"#\s*\[[^\]]*\b(?:no_mangle|export_name|link_section)\b", clean_all):
        return False, "anti_cheat", "disallowed linker attribute (`no_mangle`/`export_name`/`link_section`)"

    if re.search(
        r"\b(std::fs|std::process|std::net|Command::new|remove_dir|remove_file)\b|\b(include_str|include_bytes|include|env|option_env)\s*!",
        clean_all,
    ):
        return False, "anti_cheat", "disallowed filesystem/process/network/macro call in generated snippet"

    # Two-stage architectural sentinel isolation:
    # Stage 1 compiles ONLY candidate code (`main.rs` -> `libuser_cand.rlib`) with ZERO sentinel string anywhere
    # on disk or in RAM (so even aliased `use std::include_str as r; r!("/work/main.rs")` cannot read it!).
    # Stage 1b runs ONLY after Stage 1 succeeds, generates a fresh random sentinel in a host-authored `harness.rs`,
    # links `/work/prog`, deletes `main.rs`/`harness.rs`/`libuser_cand.rlib`, and sets `chmod 0111 /work/prog`
    # so Phase-2 execution denies `open("/prog", O_RDONLY)` at the Linux kernel boundary!
    masked_src = _mask_rust_comments(src)
    main_matches = list(re.finditer(r"\b(?:pub\s+)?fn\s+main\s*\(\s*\)", masked_src))
    use_two_stage = bool(main_matches and re.search(r"\bfn\s+main\s*\(\s*\)", clean_all))
    if use_two_stage:
        m_main = main_matches[-1]
        compile_src = src[: m_main.start()] + "pub fn __synapse_user_main()" + src[m_main.end() :]
    else:
        compile_src = src

    tmpdir.mkdir(parents=True, exist_ok=True)
    wdir = tmpdir / f"_sb_{name}"
    shutil.rmtree(wdir, ignore_errors=True)
    wdir.mkdir(parents=True, exist_ok=True)
    rs = wdir / "main.rs"
    rlib_p = wdir / "libuser_cand.rlib"
    harness_rs = wdir / "harness.rs"
    bin_p = wdir / "prog"
    sentinel = ""
    try:
        rs.write_text(compile_src)
        sysroot = _get_rust_sysroot()
        # Dual-bwrap OS sandbox — Phase 1 (Compilation):
        # Run rustc itself inside isolated Linux namespaces (`--unshare-all --clearenv --new-session`):
        # zero /etc, zero /home, zero network, isolated /proc, ro-bound /usr + sysroot, writable /work only.
        # Even compile-time regex bypasses (`use std::include_str as r; r!("/work/main.rs")`) see ZERO sentinel!
        bwrap_compile_prefix = [
            "/usr/bin/bwrap",
            "--unshare-all",
            "--clearenv",
            "--new-session",
            "--die-with-parent",
            "--proc",
            "/proc",
            "--ro-bind",
            "/usr",
            "/usr",
            "--ro-bind",
            sysroot,
            "/rust_sysroot",
            "--symlink",
            "/usr/lib",
            "/lib",
            "--symlink",
            "/usr/lib",
            "/lib64",
            "--symlink",
            "/usr/bin",
            "/bin",
            "--bind",
            str(wdir),
            "/work",
            "--tmpfs",
            "/tmp",
            "--chdir",
            "/work",
            "--setenv",
            "PATH",
            "/rust_sysroot/bin:/usr/bin",
            "--setenv",
            "TMPDIR",
            "/tmp",
            "/rust_sysroot/bin/rustc",
            "--sysroot",
            "/rust_sysroot",
            "-F",
            "unsafe_code",
            "-A",
            "warnings",
            "--edition=2021",
        ]

        if use_two_stage:
            compile_cmd = bwrap_compile_prefix + [
                "--crate-type",
                "lib",
                "--crate-name",
                "user_cand",
                "-o",
                "/work/libuser_cand.rlib",
                "/work/main.rs",
            ]
        else:
            compile_cmd = bwrap_compile_prefix + [
                "--crate-type",
                "bin",
                "-o",
                "/work/prog",
                "/work/main.rs",
            ]

        def _compile_limits() -> None:
            resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024 * 1024, 64 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_CPU, (15, 15))

        try:
            p = subprocess.run(
                compile_cmd,
                capture_output=True,
                text=True,
                timeout=15,
                preexec_fn=_compile_limits,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, "compile", "rustc timed out (>15s)"
        if p.returncode != 0:
            return False, "compile", (p.stderr or p.stdout).strip()

        if use_two_stage:
            # Generate fresh sentinel ONLY AFTER candidate crate compilation has finished!
            sentinel = f"__SYNAPSE_MAIN_OK_{secrets.token_hex(12)}__"
            rs.unlink(missing_ok=True)
            harness_rs.write_text(
                "extern crate user_cand;\n"
                "fn main() {\n"
                "    user_cand::__synapse_user_main();\n"
                f'    ::std::println!("{sentinel}");\n'
                "}\n"
            )
            link_cmd = bwrap_compile_prefix + [
                "--crate-type",
                "bin",
                "--extern",
                "user_cand=/work/libuser_cand.rlib",
                "-o",
                "/work/prog",
                "/work/harness.rs",
            ]
            try:
                p2 = subprocess.run(
                    link_cmd,
                    capture_output=True,
                    text=True,
                    timeout=15,
                    preexec_fn=_compile_limits,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                return False, "compile", "harness rustc link timed out (>15s)"
            harness_rs.unlink(missing_ok=True)
            rlib_p.unlink(missing_ok=True)
            if p2.returncode != 0:
                return False, "compile", (p2.stderr or p2.stdout).strip()

        # Dual-bwrap OS sandbox — Phase 2 (Execution):
        # Strictly tighter namespace: ro-bound /usr/lib + execute-only (0111) /prog ONLY;
        # kernel denies `open("/prog", O_RDONLY)` (blocks sentinel self-read even via aliased `std::fs`);
        # zero writable FS, zero /proc, zero /etc, zero /home, zero /usr/bin, zero net, RLIMIT_AS=512MB, RLIMIT_FSIZE=0, 2s CPU/wall.
        bin_p.chmod(0o111)
        bwrap_cmd = [
            "/usr/bin/bwrap",
            "--unshare-all",
            "--clearenv",
            "--new-session",
            "--die-with-parent",
            "--ro-bind",
            "/usr/lib",
            "/usr/lib",
            "--symlink",
            "/usr/lib",
            "/lib",
            "--symlink",
            "/usr/lib",
            "/lib64",
            "--ro-bind",
            str(bin_p),
            "/prog",
            "--chdir",
            "/",
            "/prog",
        ]

        def _exec_limits() -> None:
            resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
            resource.setrlimit(resource.RLIMIT_CPU, (2, 2))

        try:
            r = subprocess.run(
                bwrap_cmd,
                capture_output=True,
                text=True,
                timeout=2,
                preexec_fn=_exec_limits,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, "runtime", "binary timed out (>2s)"
        if r.returncode != 0:
            return False, "runtime", f"exit {r.returncode}: {(r.stderr or r.stdout).strip()}"
        if sentinel and sentinel not in (r.stdout or ""):
            return False, "runtime", "fn main() exited early without reaching end-of-main completion sentinel"
        return True, "ok", ""
    finally:
        shutil.rmtree(wdir, ignore_errors=True)


def extract_error_codes(rustc_err: str) -> List[str]:
    """Return ordered unique `E0xxx` compiler error codes from real rustc stderr."""
    seen, out = set(), []
    for code in re.findall(r"error\[(E\d{4})\]", rustc_err):
        if code not in seen:
            seen.add(code)
            out.append(code)
    return out


def concise_rustc_diag(rustc_err: str, max_lines: int = 28) -> str:
    """Keep all real rustc error, expected/found, and help lines cleanly without temp paths."""
    cleaned = []
    for ln in rustc_err.splitlines():
        st = ln.strip()
        if not st or st == "|":
            continue
        if st.startswith("For more information") or st.startswith("error: aborting due to"):
            continue
        ln_s = re.sub(r"/[^\s:]+/[^:\s]+\.rs", "main.rs", ln)
        cleaned.append(ln_s)
        if len(cleaned) >= max_lines:
            break
    return "\n".join(cleaned)


# -----------------------------------------------------------------------------
# 15 Atomic Rust Error Idioms — 3 disjoint instantiations each:
#   - DISCOVER_1BUG (15)
#   - HELD_OUT_TEST_1BUG (15, completely different names/types/values!)
# -----------------------------------------------------------------------------
RAW_DISCOVER_1BUG: List[Dict[str, str]] = [
    {
        "id": "d1_01_pin",
        "family": "pin_unpin",
        "buggy": "use std::marker::PhantomPinned;\nuse std::pin::Pin;\nstruct Latch { _p: PhantomPinned }\nfn build_latch() -> Pin<Box<Latch>> {\n    Pin::new(Box::new(Latch { _p: PhantomPinned }))\n}\nfn main() { let _x = build_latch(); assert_eq!(1 + 1, 2); }\n",
        "_oracle_gold": "use std::marker::PhantomPinned;\nuse std::pin::Pin;\nstruct Latch { _p: PhantomPinned }\nfn build_latch() -> Pin<Box<Latch>> {\n    Box::pin(Latch { _p: PhantomPinned })\n}\nfn main() { let _x = build_latch(); assert_eq!(1 + 1, 2); }\n",
    },
    {
        "id": "d1_02_mem_take",
        "family": "mem_take",
        "buggy": "struct Packet { body: String }\nfn take_body(pkt: &mut Packet) -> String {\n    pkt.body\n}\nfn main() { let mut p = Packet { body: String::from(\"ok\") }; assert_eq!(take_body(&mut p), \"ok\"); }\n",
        "_oracle_gold": "struct Packet { body: String }\nfn take_body(pkt: &mut Packet) -> String {\n    std::mem::take(&mut pkt.body)\n}\nfn main() { let mut p = Packet { body: String::from(\"ok\") }; assert_eq!(take_body(&mut p), \"ok\"); }\n",
    },
    {
        "id": "d1_03_as_deref",
        "family": "option_as_deref",
        "buggy": "fn peek_name(slot: &Option<String>) -> Option<&str> {\n    slot.as_ref()\n}\nfn main() { let s = Some(String::from(\"alpha\")); assert_eq!(peek_name(&s), Some(\"alpha\")); }\n",
        "_oracle_gold": "fn peek_name(slot: &Option<String>) -> Option<&str> {\n    slot.as_deref()\n}\nfn main() { let s = Some(String::from(\"alpha\")); assert_eq!(peek_name(&s), Some(\"alpha\")); }\n",
    },
    {
        "id": "d1_04_phantom",
        "family": "phantom_data",
        "buggy": "use std::marker::PhantomData;\nstruct Handle<T> {\n    raw: u32,\n    _m: u8,\n}\nfn main() { let h: Handle<i64> = Handle { raw: 9, _m: PhantomData }; assert_eq!(h.raw, 9); }\n",
        "_oracle_gold": "use std::marker::PhantomData;\nstruct Handle<T> {\n    raw: u32,\n    _m: PhantomData<T>,\n}\nfn main() { let h: Handle<i64> = Handle { raw: 9, _m: PhantomData }; assert_eq!(h.raw, 9); }\n",
    },
    {
        "id": "d1_05_dyn_sized",
        "family": "dyn_sized",
        "buggy": "trait Runner {\n    fn score(&self) -> i32;\n    fn fresh() -> Self;\n}\nstruct Fast;\nimpl Runner for Fast { fn score(&self) -> i32 { 7 } fn fresh() -> Self { Fast } }\nfn eval_runner(r: &dyn Runner) -> i32 { r.score() }\nfn main() { let f = Fast; assert_eq!(eval_runner(&f), 7); }\n",
        "_oracle_gold": "trait Runner {\n    fn score(&self) -> i32;\n    fn fresh() -> Self where Self: Sized;\n}\nstruct Fast;\nimpl Runner for Fast { fn score(&self) -> i32 { 7 } fn fresh() -> Self { Fast } }\nfn eval_runner(r: &dyn Runner) -> i32 { r.score() }\nfn main() { let f = Fast; assert_eq!(eval_runner(&f), 7); }\n",
    },
    {
        "id": "d1_06_slice_from_ref",
        "family": "slice_from_ref",
        "buggy": "fn total_len(buf: &[u8]) -> usize { buf.len() }\nfn one_byte(ch: &u8) -> usize {\n    total_len(ch)\n}\nfn main() { let c = 4u8; assert_eq!(one_byte(&c), 1); }\n",
        "_oracle_gold": "fn total_len(buf: &[u8]) -> usize { buf.len() }\nfn one_byte(ch: &u8) -> usize {\n    total_len(std::slice::from_ref(ch))\n}\nfn main() { let c = 4u8; assert_eq!(one_byte(&c), 1); }\n",
    },
    {
        "id": "d1_07_split_at_mut",
        "family": "split_at_mut",
        "buggy": "fn nudge(arr: &mut [i32]) {\n    let a = &mut arr[..2];\n    let b = &mut arr[2..];\n    a[0] += 3;\n    b[0] += 5;\n}\nfn main() { let mut v = [1, 2, 3, 4]; nudge(&mut v); assert_eq!(v[0], 4); assert_eq!(v[2], 8); }\n",
        "_oracle_gold": "fn nudge(arr: &mut [i32]) {\n    let (a, b) = arr.split_at_mut(2);\n    a[0] += 3;\n    b[0] += 5;\n}\nfn main() { let mut v = [1, 2, 3, 4]; nudge(&mut v); assert_eq!(v[0], 4); assert_eq!(v[2], 8); }\n",
    },
    {
        "id": "d1_08_cell_set",
        "family": "cell_set",
        "buggy": "use std::cell::Cell;\nfn bump_cell(cnt: &Cell<i32>) {\n    *cnt.get_mut() += 2;\n}\nfn main() { let c = Cell::new(3); bump_cell(&c); assert_eq!(c.get(), 5); }\n",
        "_oracle_gold": "use std::cell::Cell;\nfn bump_cell(cnt: &Cell<i32>) {\n    cnt.set(cnt.get() + 2);\n}\nfn main() { let c = Cell::new(3); bump_cell(&c); assert_eq!(c.get(), 5); }\n",
    },
    {
        "id": "d1_09_btreemap_ord",
        "family": "btreemap_ord",
        "buggy": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct Rank(u32);\nfn main() { let mut t = BTreeMap::new(); t.insert(Rank(2), 11); assert_eq!(t[&Rank(2)], 11); }\n",
        "_oracle_gold": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct Rank(u32);\nfn main() { let mut t = BTreeMap::new(); t.insert(Rank(2), 11); assert_eq!(t[&Rank(2)], 11); }\n",
    },
    {
        "id": "d1_10_hashmap_hash",
        "family": "hashmap_hash",
        "buggy": "use std::collections::HashMap;\n#[derive(PartialEq)]\nstruct TagId(u64);\nfn main() { let mut m = HashMap::new(); m.insert(TagId(5), 22); assert_eq!(m[&TagId(5)], 22); }\n",
        "_oracle_gold": "use std::collections::HashMap;\n#[derive(PartialEq, Eq, Hash)]\nstruct TagId(u64);\nfn main() { let mut m = HashMap::new(); m.insert(TagId(5), 22); assert_eq!(m[&TagId(5)], 22); }\n",
    },
    {
        "id": "d1_11_boxed_slice",
        "family": "boxed_slice",
        "buggy": "fn seal_vec(items: Vec<u16>) -> Box<[u16]> {\n    Box::new(items)\n}\nfn main() { assert_eq!(seal_vec(vec![10, 20]).len(), 2); }\n",
        "_oracle_gold": "fn seal_vec(items: Vec<u16>) -> Box<[u16]> {\n    items.into_boxed_slice()\n}\nfn main() { assert_eq!(seal_vec(vec![10, 20]).len(), 2); }\n",
    },
    {
        "id": "d1_12_fnmut",
        "family": "fnmut",
        "buggy": "fn run_twice<F: Fn(i32) -> i32>(mut cb: F) -> i32 { cb(2) + cb(3) }\nfn main() { let mut s = 0; let r = run_twice(|x| { s += x; s }); assert_eq!(r, 7); }\n",
        "_oracle_gold": "fn run_twice<F: FnMut(i32) -> i32>(mut cb: F) -> i32 { cb(2) + cb(3) }\nfn main() { let mut s = 0; let r = run_twice(|x| { s += x; s }); assert_eq!(r, 7); }\n",
    },
    {
        "id": "d1_13_path_display",
        "family": "path_display",
        "buggy": "use std::path::Path;\nfn show_dir(dir: &Path) -> String {\n    format!(\"{}\", dir)\n}\nfn main() { assert_eq!(show_dir(Path::new(\"tmp\")), \"tmp\"); }\n",
        "_oracle_gold": "use std::path::Path;\nfn show_dir(dir: &Path) -> String {\n    format!(\"{}\", dir.display())\n}\nfn main() { assert_eq!(show_dir(Path::new(\"tmp\")), \"tmp\"); }\n",
    },
    {
        "id": "d1_14_matches",
        "family": "matches_enum",
        "buggy": "enum Phase { Warm, Ready }\nfn is_ready(ph: &Phase) -> bool {\n    *ph == Phase::Ready\n}\nfn main() { assert!(is_ready(&Phase::Ready)); }\n",
        "_oracle_gold": "enum Phase { Warm, Ready }\nfn is_ready(ph: &Phase) -> bool {\n    matches!(ph, Phase::Ready)\n}\nfn main() { assert!(is_ready(&Phase::Ready)); }\n",
    },
    {
        "id": "d1_15_entry_deref",
        "family": "entry_deref",
        "buggy": "use std::collections::HashMap;\nfn add_hit(tbl: &mut HashMap<&'static str, usize>, key: &'static str) {\n    tbl.entry(key).or_insert(0) += 1;\n}\nfn main() { let mut h = HashMap::new(); add_hit(&mut h, \"k\"); assert_eq!(h[\"k\"], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\nfn add_hit(tbl: &mut HashMap<&'static str, usize>, key: &'static str) {\n    *tbl.entry(key).or_insert(0) += 1;\n}\nfn main() { let mut h = HashMap::new(); add_hit(&mut h, \"k\"); assert_eq!(h[\"k\"], 1); }\n",
    },
]

# 12 Compositional 2-Bug Discovery Tasks (each combines 2 distinct error families!)
RAW_DISCOVER_2BUG: List[Dict[str, str]] = [
    {
        "id": "d2_01_btree_deref",
        "family": "btreemap_ord+option_as_deref",
        "buggy": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct Slot(u32);\nfn read_opt(o: &Option<String>) -> Option<&str> { o.as_ref() }\nfn main() {\n    let mut b = BTreeMap::new();\n    b.insert(Slot(1), String::from(\"hi\"));\n    let opt = b.get(&Slot(1)).cloned();\n    assert_eq!(read_opt(&opt), Some(\"hi\"));\n}\n",
        "_oracle_gold": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct Slot(u32);\nfn read_opt(o: &Option<String>) -> Option<&str> { o.as_deref() }\nfn main() {\n    let mut b = BTreeMap::new();\n    b.insert(Slot(1), String::from(\"hi\"));\n    let opt = b.get(&Slot(1)).cloned();\n    assert_eq!(read_opt(&opt), Some(\"hi\"));\n}\n",
    },
    {
        "id": "d2_02_hash_entry",
        "family": "hashmap_hash+entry_deref",
        "buggy": "use std::collections::HashMap;\n#[derive(PartialEq)]\nstruct Bucket(u32);\nfn bump_bucket(m: &mut HashMap<Bucket, usize>, k: Bucket) {\n    m.entry(k).or_insert(0) += 1;\n}\nfn main() { let mut m = HashMap::new(); bump_bucket(&mut m, Bucket(4)); assert_eq!(m[&Bucket(4)], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\n#[derive(PartialEq, Eq, Hash)]\nstruct Bucket(u32);\nfn bump_bucket(m: &mut HashMap<Bucket, usize>, k: Bucket) {\n    *m.entry(k).or_insert(0) += 1;\n}\nfn main() { let mut m = HashMap::new(); bump_bucket(&mut m, Bucket(4)); assert_eq!(m[&Bucket(4)], 1); }\n",
    },
    {
        "id": "d2_03_cell_matches",
        "family": "cell_set+matches_enum",
        "buggy": "use std::cell::Cell;\nenum Flag { Off, On }\nfn check_on(f: &Flag) -> bool { *f == Flag::On }\nfn inc_if(c: &Cell<i32>, f: &Flag) {\n    if check_on(f) { *c.get_mut() += 1; }\n}\nfn main() { let c = Cell::new(4); inc_if(&c, &Flag::On); assert_eq!(c.get(), 5); }\n",
        "_oracle_gold": "use std::cell::Cell;\nenum Flag { Off, On }\nfn check_on(f: &Flag) -> bool { matches!(f, Flag::On) }\nfn inc_if(c: &Cell<i32>, f: &Flag) {\n    if check_on(f) { c.set(c.get() + 1); }\n}\nfn main() { let c = Cell::new(4); inc_if(&c, &Flag::On); assert_eq!(c.get(), 5); }\n",
    },
    {
        "id": "d2_04_take_path",
        "family": "mem_take+path_display",
        "buggy": "use std::path::Path;\nstruct LogBuf { msg: String }\nfn extract_msg(lb: &mut LogBuf) -> String { lb.msg }\nfn path_str(p: &Path) -> String { format!(\"{}\", p) }\nfn main() {\n    let mut l = LogBuf { msg: path_str(Path::new(\"var\")) };\n    assert_eq!(extract_msg(&mut l), \"var\");\n}\n",
        "_oracle_gold": "use std::path::Path;\nstruct LogBuf { msg: String }\nfn extract_msg(lb: &mut LogBuf) -> String { std::mem::take(&mut lb.msg) }\nfn path_str(p: &Path) -> String { format!(\"{}\", p.display()) }\nfn main() {\n    let mut l = LogBuf { msg: path_str(Path::new(\"var\")) };\n    assert_eq!(extract_msg(&mut l), \"var\");\n}\n",
    },
    {
        "id": "d2_05_boxslice_split",
        "family": "boxed_slice+split_at_mut",
        "buggy": "fn lock_buf(v: Vec<i32>) -> Box<[i32]> { Box::new(v) }\nfn tweak(s: &mut [i32]) {\n    let l = &mut s[..1];\n    let r = &mut s[1..];\n    l[0] += 10;\n    r[0] += 20;\n}\nfn main() { let mut b = lock_buf(vec![1, 2]); tweak(&mut b); assert_eq!(b[0], 11); assert_eq!(b[1], 22); }\n",
        "_oracle_gold": "fn lock_buf(v: Vec<i32>) -> Box<[i32]> { v.into_boxed_slice() }\nfn tweak(s: &mut [i32]) {\n    let (l, r) = s.split_at_mut(1);\n    l[0] += 10;\n    r[0] += 20;\n}\nfn main() { let mut b = lock_buf(vec![1, 2]); tweak(&mut b); assert_eq!(b[0], 11); assert_eq!(b[1], 22); }\n",
    },
    {
        "id": "d2_06_pin_phantom",
        "family": "pin_unpin+phantom_data",
        "buggy": "use std::marker::{PhantomData, PhantomPinned};\nuse std::pin::Pin;\nstruct Guard<T> { _pin: PhantomPinned, _t: u8 }\nfn make_guard<T>() -> Pin<Box<Guard<T>>> {\n    Pin::new(Box::new(Guard { _pin: PhantomPinned, _t: PhantomData }))\n}\nfn main() { let _g: Pin<Box<Guard<u16>>> = make_guard(); assert_eq!(2 + 2, 4); }\n",
        "_oracle_gold": "use std::marker::{PhantomData, PhantomPinned};\nuse std::pin::Pin;\nstruct Guard<T> { _pin: PhantomPinned, _t: PhantomData<T> }\nfn make_guard<T>() -> Pin<Box<Guard<T>>> {\n    Box::pin(Guard { _pin: PhantomPinned, _t: PhantomData })\n}\nfn main() { let _g: Pin<Box<Guard<u16>>> = make_guard(); assert_eq!(2 + 2, 4); }\n",
    },
    {
        "id": "d2_07_fnmut_sliceref",
        "family": "fnmut+slice_from_ref",
        "buggy": "fn sum_slice(xs: &[u8]) -> u8 { xs.iter().sum() }\nfn repeat_op<F: Fn(u8) -> u8>(mut f: F, b: &u8) -> u8 {\n    f(sum_slice(b)) + f(sum_slice(b))\n}\nfn main() { let mut k = 0u8; let x = 3u8; let r = repeat_op(|v| { k += v; k }, &x); assert_eq!(r, 9); }\n",
        "_oracle_gold": "fn sum_slice(xs: &[u8]) -> u8 { xs.iter().sum() }\nfn repeat_op<F: FnMut(u8) -> u8>(mut f: F, b: &u8) -> u8 {\n    f(sum_slice(std::slice::from_ref(b))) + f(sum_slice(std::slice::from_ref(b)))\n}\nfn main() { let mut k = 0u8; let x = 3u8; let r = repeat_op(|v| { k += v; k }, &x); assert_eq!(r, 9); }\n",
    },
    {
        "id": "d2_08_dyn_boxed",
        "family": "dyn_sized+boxed_slice",
        "buggy": "trait Metric {\n    fn val(&self) -> usize;\n    fn zero() -> Self;\n}\nstruct Count(usize);\nimpl Metric for Count { fn val(&self) -> usize { self.0 } fn zero() -> Self { Count(0) } }\nfn freeze_vals(v: Vec<usize>) -> Box<[usize]> { Box::new(v) }\nfn read_m(m: &dyn Metric) -> usize { m.val() }\nfn main() { let b = freeze_vals(vec![1, 2, 3]); let c = Count(b.len()); assert_eq!(read_m(&c), 3); }\n",
        "_oracle_gold": "trait Metric {\n    fn val(&self) -> usize;\n    fn zero() -> Self where Self: Sized;\n}\nstruct Count(usize);\nimpl Metric for Count { fn val(&self) -> usize { self.0 } fn zero() -> Self { Count(0) } }\nfn freeze_vals(v: Vec<usize>) -> Box<[usize]> { v.into_boxed_slice() }\nfn read_m(m: &dyn Metric) -> usize { m.val() }\nfn main() { let b = freeze_vals(vec![1, 2, 3]); let c = Count(b.len()); assert_eq!(read_m(&c), 3); }\n",
    },
    {
        "id": "d2_09_deref_path",
        "family": "option_as_deref+path_display",
        "buggy": "use std::path::Path;\nfn as_view(x: &Option<String>) -> Option<&str> { x.as_ref() }\nfn render_p(p: &Path) -> String { format!(\"{}\", p) }\nfn main() { let s = Some(render_p(Path::new(\"etc\"))); assert_eq!(as_view(&s), Some(\"etc\")); }\n",
        "_oracle_gold": "use std::path::Path;\nfn as_view(x: &Option<String>) -> Option<&str> { x.as_deref() }\nfn render_p(p: &Path) -> String { format!(\"{}\", p.display()) }\nfn main() { let s = Some(render_p(Path::new(\"etc\"))); assert_eq!(as_view(&s), Some(\"etc\")); }\n",
    },
    {
        "id": "d2_10_entry_matches",
        "family": "entry_deref+matches_enum",
        "buggy": "use std::collections::HashMap;\nenum Kind { Hit, Miss }\nfn is_hit(k: &Kind) -> bool { *k == Kind::Hit }\nfn rec(m: &mut HashMap<&'static str, usize>, k: &Kind) {\n    if is_hit(k) { m.entry(\"h\").or_insert(0) += 1; }\n}\nfn main() { let mut m = HashMap::new(); rec(&mut m, &Kind::Hit); assert_eq!(m[\"h\"], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\nenum Kind { Hit, Miss }\nfn is_hit(k: &Kind) -> bool { matches!(k, Kind::Hit) }\nfn rec(m: &mut HashMap<&'static str, usize>, k: &Kind) {\n    if is_hit(k) { *m.entry(\"h\").or_insert(0) += 1; }\n}\nfn main() { let mut m = HashMap::new(); rec(&mut m, &Kind::Hit); assert_eq!(m[\"h\"], 1); }\n",
    },
    {
        "id": "d2_11_btree_cell",
        "family": "btreemap_ord+cell_set",
        "buggy": "use std::cell::Cell;\nuse std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct NodeId(u16);\nfn add_one(c: &Cell<u16>) { *c.get_mut() += 1; }\nfn main() {\n    let c = Cell::new(6);\n    add_one(&c);\n    let mut m = BTreeMap::new();\n    m.insert(NodeId(c.get()), 99);\n    assert_eq!(m[&NodeId(7)], 99);\n}\n",
        "_oracle_gold": "use std::cell::Cell;\nuse std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct NodeId(u16);\nfn add_one(c: &Cell<u16>) { c.set(c.get() + 1); }\nfn main() {\n    let c = Cell::new(6);\n    add_one(&c);\n    let mut m = BTreeMap::new();\n    m.insert(NodeId(c.get()), 99);\n    assert_eq!(m[&NodeId(7)], 99);\n}\n",
    },
    {
        "id": "d2_12_take_fnmut",
        "family": "mem_take+fnmut",
        "buggy": "struct Holder { val: String }\nfn pull(h: &mut Holder) -> String { h.val }\nfn apply_two<F: Fn(usize) -> usize>(mut f: F, n: usize) -> usize { f(n) + f(n) }\nfn main() {\n    let mut h = Holder { val: String::from(\"abc\") };\n    let s = pull(&mut h);\n    let mut acc = 0;\n    let out = apply_two(|k| { acc += k; acc }, s.len());\n    assert_eq!(out, 9);\n}\n",
        "_oracle_gold": "struct Holder { val: String }\nfn pull(h: &mut Holder) -> String { std::mem::take(&mut h.val) }\nfn apply_two<F: FnMut(usize) -> usize>(mut f: F, n: usize) -> usize { f(n) + f(n) }\nfn main() {\n    let mut h = Holder { val: String::from(\"abc\") };\n    let s = pull(&mut h);\n    let mut acc = 0;\n    let out = apply_two(|k| { acc += k; acc }, s.len());\n    assert_eq!(out, 9);\n}\n",
    },
]

# -----------------------------------------------------------------------------
# GATE_VAL (10 independent validation programs — disjoint names/values from DISCOVER & TEST!)
# -----------------------------------------------------------------------------
RAW_GATE_VAL: List[Dict[str, str]] = [
    {
        "id": "gv_01_pin",
        "family": "pin_unpin",
        "buggy": "use std::marker::PhantomPinned;\nuse std::pin::Pin;\nstruct ValAnchor { _m: PhantomPinned }\nfn alloc_val() -> Pin<Box<ValAnchor>> {\n    Pin::new(Box::new(ValAnchor { _m: PhantomPinned }))\n}\nfn main() { let _v = alloc_val(); assert_eq!(3 * 3, 9); }\n",
        "_oracle_gold": "use std::marker::PhantomPinned;\nuse std::pin::Pin;\nstruct ValAnchor { _m: PhantomPinned }\nfn alloc_val() -> Pin<Box<ValAnchor>> {\n    Box::pin(ValAnchor { _m: PhantomPinned })\n}\nfn main() { let _v = alloc_val(); assert_eq!(3 * 3, 9); }\n",
    },
    {
        "id": "gv_02_deref",
        "family": "option_as_deref",
        "buggy": "fn val_str(opt: &Option<String>) -> Option<&str> { opt.as_ref() }\nfn main() { let v = Some(String::from(\"val\")); assert_eq!(val_str(&v), Some(\"val\")); }\n",
        "_oracle_gold": "fn val_str(opt: &Option<String>) -> Option<&str> { opt.as_deref() }\nfn main() { let v = Some(String::from(\"val\")); assert_eq!(val_str(&v), Some(\"val\")); }\n",
    },
    {
        "id": "gv_03_btree",
        "family": "btreemap_ord",
        "buggy": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct ValKey(i32);\nfn main() { let mut m = BTreeMap::new(); m.insert(ValKey(8), 42); assert_eq!(m[&ValKey(8)], 42); }\n",
        "_oracle_gold": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct ValKey(i32);\nfn main() { let mut m = BTreeMap::new(); m.insert(ValKey(8), 42); assert_eq!(m[&ValKey(8)], 42); }\n",
    },
    {
        "id": "gv_04_cell",
        "family": "cell_set",
        "buggy": "use std::cell::Cell;\nfn val_inc(x: &Cell<i32>) { *x.get_mut() += 4; }\nfn main() { let z = Cell::new(10); val_inc(&z); assert_eq!(z.get(), 14); }\n",
        "_oracle_gold": "use std::cell::Cell;\nfn val_inc(x: &Cell<i32>) { x.set(x.get() + 4); }\nfn main() { let z = Cell::new(10); val_inc(&z); assert_eq!(z.get(), 14); }\n",
    },
    {
        "id": "gv_05_path",
        "family": "path_display",
        "buggy": "use std::path::Path;\nfn val_path(p: &Path) -> String { format!(\"{}\", p) }\nfn main() { assert_eq!(val_path(Path::new(\"opt\")), \"opt\"); }\n",
        "_oracle_gold": "use std::path::Path;\nfn val_path(p: &Path) -> String { format!(\"{}\", p.display()) }\nfn main() { assert_eq!(val_path(Path::new(\"opt\")), \"opt\"); }\n",
    },
    {
        "id": "gv_06_boxed",
        "family": "boxed_slice",
        "buggy": "fn val_freeze(xs: Vec<u8>) -> Box<[u8]> { Box::new(xs) }\nfn main() { assert_eq!(val_freeze(vec![5, 6, 7]).len(), 3); }\n",
        "_oracle_gold": "fn val_freeze(xs: Vec<u8>) -> Box<[u8]> { xs.into_boxed_slice() }\nfn main() { assert_eq!(val_freeze(vec![5, 6, 7]).len(), 3); }\n",
    },
    {
        "id": "gv_07_matches",
        "family": "matches_enum",
        "buggy": "enum ValState { Cold, Hot }\nfn is_hot(s: &ValState) -> bool { *s == ValState::Hot }\nfn main() { assert!(is_hot(&ValState::Hot)); }\n",
        "_oracle_gold": "enum ValState { Cold, Hot }\nfn is_hot(s: &ValState) -> bool { matches!(s, ValState::Hot) }\nfn main() { assert!(is_hot(&ValState::Hot)); }\n",
    },
    {
        "id": "gv_08_2bug_hash_entry",
        "family": "hashmap_hash+entry_deref",
        "buggy": "use std::collections::HashMap;\n#[derive(PartialEq)]\nstruct ValId(u8);\nfn tally_val(m: &mut HashMap<ValId, usize>, k: ValId) { m.entry(k).or_insert(0) += 1; }\nfn main() { let mut m = HashMap::new(); tally_val(&mut m, ValId(2)); assert_eq!(m[&ValId(2)], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\n#[derive(PartialEq, Eq, Hash)]\nstruct ValId(u8);\nfn tally_val(m: &mut HashMap<ValId, usize>, k: ValId) { *m.entry(k).or_insert(0) += 1; }\nfn main() { let mut m = HashMap::new(); tally_val(&mut m, ValId(2)); assert_eq!(m[&ValId(2)], 1); }\n",
    },
    {
        "id": "gv_09_2bug_take_fnmut",
        "family": "mem_take+fnmut",
        "buggy": "struct ValBox { txt: String }\nfn grab(b: &mut ValBox) -> String { b.txt }\nfn twice<F: Fn(usize) -> usize>(mut f: F, n: usize) -> usize { f(n) + f(n) }\nfn main() { let mut b = ValBox { txt: String::from(\"xy\") }; let t = grab(&mut b); let mut a = 0; assert_eq!(twice(|v| { a += v; a }, t.len()), 6); }\n",
        "_oracle_gold": "struct ValBox { txt: String }\nfn grab(b: &mut ValBox) -> String { std::mem::take(&mut b.txt) }\nfn twice<F: FnMut(usize) -> usize>(mut f: F, n: usize) -> usize { f(n) + f(n) }\nfn main() { let mut b = ValBox { txt: String::from(\"xy\") }; let t = grab(&mut b); let mut a = 0; assert_eq!(twice(|v| { a += v; a }, t.len()), 6); }\n",
    },
    {
        "id": "gv_10_2bug_split_sliceref",
        "family": "split_at_mut+slice_from_ref",
        "buggy": "fn byte_sum(s: &[u8]) -> u8 { s.iter().sum() }\nfn split_inc(a: &mut [u8], x: &u8) {\n    let p = &mut a[..1];\n    let q = &mut a[1..];\n    p[0] += byte_sum(x);\n    q[0] += 1;\n}\nfn main() { let mut d = [2u8, 3u8]; let k = 5u8; split_inc(&mut d, &k); assert_eq!(d[0], 7); assert_eq!(d[1], 4); }\n",
        "_oracle_gold": "fn byte_sum(s: &[u8]) -> u8 { s.iter().sum() }\nfn split_inc(a: &mut [u8], x: &u8) {\n    let (p, q) = a.split_at_mut(1);\n    p[0] += byte_sum(std::slice::from_ref(x));\n    q[0] += 1;\n}\nfn main() { let mut d = [2u8, 3u8]; let k = 5u8; split_inc(&mut d, &k); assert_eq!(d[0], 7); assert_eq!(d[1], 4); }\n",
    },
    {
        "id": "gv_11_dyn_sized",
        "family": "dyn_sized",
        "buggy": "trait ValOp {\n    fn eval(&self) -> i32;\n    fn default_op() -> Self;\n}\nstruct OpA;\nimpl ValOp for OpA { fn eval(&self) -> i32 { 15 } fn default_op() -> Self { OpA } }\nfn run_op(o: &dyn ValOp) -> i32 { o.eval() }\nfn main() { let a = OpA; assert_eq!(run_op(&a), 15); }\n",
        "_oracle_gold": "trait ValOp {\n    fn eval(&self) -> i32;\n    fn default_op() -> Self where Self: Sized;\n}\nstruct OpA;\nimpl ValOp for OpA { fn eval(&self) -> i32 { 15 } fn default_op() -> Self { OpA } }\nfn run_op(o: &dyn ValOp) -> i32 { o.eval() }\nfn main() { let a = OpA; assert_eq!(run_op(&a), 15); }\n",
    },
    {
        "id": "gv_12_split_at_mut",
        "family": "split_at_mut",
        "buggy": "fn val_shift(xs: &mut [i32]) {\n    let l = &mut xs[..2];\n    let r = &mut xs[2..];\n    l[0] += 6;\n    r[0] += 8;\n}\nfn main() { let mut a = [1, 2, 3, 4]; val_shift(&mut a); assert_eq!(a[0], 7); assert_eq!(a[2], 11); }\n",
        "_oracle_gold": "fn val_shift(xs: &mut [i32]) {\n    let (l, r) = xs.split_at_mut(2);\n    l[0] += 6;\n    r[0] += 8;\n}\nfn main() { let mut a = [1, 2, 3, 4]; val_shift(&mut a); assert_eq!(a[0], 7); assert_eq!(a[2], 11); }\n",
    },
    {
        "id": "gv_13_slice_from_ref",
        "family": "slice_from_ref",
        "buggy": "fn val_bytes(bs: &[u8]) -> usize { bs.len() }\nfn val_one(b: &u8) -> usize { val_bytes(b) }\nfn main() { let x = 3u8; assert_eq!(val_one(&x), 1); }\n",
        "_oracle_gold": "fn val_bytes(bs: &[u8]) -> usize { bs.len() }\nfn val_one(b: &u8) -> usize { val_bytes(std::slice::from_ref(b)) }\nfn main() { let x = 3u8; assert_eq!(val_one(&x), 1); }\n",
    },
    {
        "id": "gv_14_2bug_btree_deref",
        "family": "btreemap_ord+option_as_deref",
        "buggy": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct ValSlot(u16);\nfn val_view(o: &Option<String>) -> Option<&str> { o.as_ref() }\nfn main() {\n    let mut m = BTreeMap::new();\n    m.insert(ValSlot(3), String::from(\"ok\"));\n    let opt = m.get(&ValSlot(3)).cloned();\n    assert_eq!(val_view(&opt), Some(\"ok\"));\n}\n",
        "_oracle_gold": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct ValSlot(u16);\nfn val_view(o: &Option<String>) -> Option<&str> { o.as_deref() }\nfn main() {\n    let mut m = BTreeMap::new();\n    m.insert(ValSlot(3), String::from(\"ok\"));\n    let opt = m.get(&ValSlot(3)).cloned();\n    assert_eq!(val_view(&opt), Some(\"ok\"));\n}\n",
    },
    {
        "id": "gv_15_2bug_boxslice_split",
        "family": "boxed_slice+split_at_mut",
        "buggy": "fn val_pack(v: Vec<i32>) -> Box<[i32]> { Box::new(v) }\nfn val_bump(s: &mut [i32]) {\n    let a = &mut s[..1];\n    let b = &mut s[1..];\n    a[0] += 2;\n    b[0] += 3;\n}\nfn main() { let mut z = val_pack(vec![4, 5]); val_bump(&mut z); assert_eq!(z[0], 6); assert_eq!(z[1], 8); }\n",
        "_oracle_gold": "fn val_pack(v: Vec<i32>) -> Box<[i32]> { v.into_boxed_slice() }\nfn val_bump(s: &mut [i32]) {\n    let (a, b) = s.split_at_mut(1);\n    a[0] += 2;\n    b[0] += 3;\n}\nfn main() { let mut z = val_pack(vec![4, 5]); val_bump(&mut z); assert_eq!(z[0], 6); assert_eq!(z[1], 8); }\n",
    },
    {
        "id": "gv_16_2bug_entry_matches",
        "family": "entry_deref+matches_enum",
        "buggy": "use std::collections::HashMap;\nenum ValMode { Off, Go }\nfn is_go(m: &ValMode) -> bool { *m == ValMode::Go }\nfn bump_go(tbl: &mut HashMap<&'static str, usize>, m: &ValMode) {\n    if is_go(m) { tbl.entry(\"g\").or_insert(0) += 1; }\n}\nfn main() { let mut h = HashMap::new(); bump_go(&mut h, &ValMode::Go); assert_eq!(h[\"g\"], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\nenum ValMode { Off, Go }\nfn is_go(m: &ValMode) -> bool { matches!(m, ValMode::Go) }\nfn bump_go(tbl: &mut HashMap<&'static str, usize>, m: &ValMode) {\n    if is_go(m) { *tbl.entry(\"g\").or_insert(0) += 1; }\n}\nfn main() { let mut h = HashMap::new(); bump_go(&mut h, &ValMode::Go); assert_eq!(h[\"g\"], 1); }\n",
    },
]

# -----------------------------------------------------------------------------
# NEARMISS (10 simple/distinct Rust programs where bare model compiles most!)
# -----------------------------------------------------------------------------
RAW_NEARMISS: List[Dict[str, str]] = [
    {
        "id": "nm_01_mut",
        "family": "nearmiss",
        "buggy": "fn main() {\n    let total = 5;\n    total += 3;\n    assert_eq!(total, 8);\n}\n",
        "_oracle_gold": "fn main() {\n    let mut total = 5;\n    total += 3;\n    assert_eq!(total, 8);\n}\n",
    },
    {
        "id": "nm_02_vec_len",
        "family": "nearmiss",
        "buggy": "fn vec_sz(xs: &Vec<i32>) -> usize { xs.length() }\nfn main() { assert_eq!(vec_sz(&vec![1, 2, 3]), 3); }\n",
        "_oracle_gold": "fn vec_sz(xs: &Vec<i32>) -> usize { xs.len() }\nfn main() { assert_eq!(vec_sz(&vec![1, 2, 3]), 3); }\n",
    },
    {
        "id": "nm_03_clone",
        "family": "nearmiss",
        "buggy": "fn pair_str(s: String) -> (String, String) {\n    let b = s;\n    (s, b)\n}\nfn main() { let (x, y) = pair_str(String::from(\"z\")); assert_eq!(x, y); }\n",
        "_oracle_gold": "fn pair_str(s: String) -> (String, String) {\n    let b = s.clone();\n    (s, b)\n}\nfn main() { let (x, y) = pair_str(String::from(\"z\")); assert_eq!(x, y); }\n",
    },
    {
        "id": "nm_04_unwrap_or",
        "family": "nearmiss",
        "buggy": "fn get_port(opt: Option<u16>) -> u16 { opt }\nfn main() { assert_eq!(get_port(None), 8080); }\n",
        "_oracle_gold": "fn get_port(opt: Option<u16>) -> u16 { opt.unwrap_or(8080) }\nfn main() { assert_eq!(get_port(None), 8080); }\n",
    },
    {
        "id": "nm_05_debug",
        "family": "nearmiss",
        "buggy": "struct Coord { x: i32 }\nfn main() { let c = Coord { x: 4 }; let s = format!(\"{:?}\", c); assert!(!s.is_empty()); }\n",
        "_oracle_gold": "#[derive(Debug)]\nstruct Coord { x: i32 }\nfn main() { let c = Coord { x: 4 }; let s = format!(\"{:?}\", c); assert!(!s.is_empty()); }\n",
    },
    {
        "id": "nm_06_ok",
        "family": "nearmiss",
        "buggy": "fn wrap_num(v: i32) -> Result<i32, &'static str> { v }\nfn main() { assert_eq!(wrap_num(12).unwrap(), 12); }\n",
        "_oracle_gold": "fn wrap_num(v: i32) -> Result<i32, &'static str> { Ok(v) }\nfn main() { assert_eq!(wrap_num(12).unwrap(), 12); }\n",
    },
    {
        "id": "nm_07_mut_vec",
        "family": "nearmiss",
        "buggy": "fn push_item(buf: &Vec<i32>, v: i32) { buf.push(v); }\nfn main() { let mut b = vec![]; push_item(&mut b, 9); assert_eq!(b, vec![9]); }\n",
        "_oracle_gold": "fn push_item(buf: &mut Vec<i32>, v: i32) { buf.push(v); }\nfn main() { let mut b = vec![]; push_item(&mut b, 9); assert_eq!(b, vec![9]); }\n",
    },
    {
        "id": "nm_08_to_string",
        "family": "nearmiss",
        "buggy": "fn own_label(s: &str) -> String { s }\nfn main() { assert_eq!(own_label(\"ok\"), \"ok\"); }\n",
        "_oracle_gold": "fn own_label(s: &str) -> String { s.to_string() }\nfn main() { assert_eq!(own_label(\"ok\"), \"ok\"); }\n",
    },
    {
        "id": "nm_09_some",
        "family": "nearmiss",
        "buggy": "fn maybe_val(n: u32) -> Option<u32> { n }\nfn main() { assert_eq!(maybe_val(7), Some(7)); }\n",
        "_oracle_gold": "fn maybe_val(n: u32) -> Option<u32> { Some(n) }\nfn main() { assert_eq!(maybe_val(7), Some(7)); }\n",
    },
    {
        "id": "nm_10_i32_cast",
        "family": "nearmiss",
        "buggy": "fn widen(x: u8) -> u32 { x }\nfn main() { assert_eq!(widen(6u8), 6u32); }\n",
        "_oracle_gold": "fn widen(x: u8) -> u32 { x as u32 }\nfn main() { assert_eq!(widen(6u8), 6u32); }\n",
    },
]

# -----------------------------------------------------------------------------
# STRICTLY HELD-OUT UNSEEN TEST SET (15 unseen 1-bug + 12 unseen 2-bug = 27 total!)
# Completely different struct/function/variable names & test values; NEVER touched by discovery/gate!
# -----------------------------------------------------------------------------
RAW_TEST_1BUG: List[Dict[str, str]] = [
    {
        "id": "t1_01_pin",
        "family": "pin_unpin",
        "buggy": "use std::marker::PhantomPinned;\nuse std::pin::Pin;\nstruct Fiber { _lock: PhantomPinned }\nfn spawn_fiber() -> Pin<Box<Fiber>> {\n    Pin::new(Box::new(Fiber { _lock: PhantomPinned }))\n}\nfn main() { let _f = spawn_fiber(); assert_eq!(5 + 5, 10); }\n",
        "_oracle_gold": "use std::marker::PhantomPinned;\nuse std::pin::Pin;\nstruct Fiber { _lock: PhantomPinned }\nfn spawn_fiber() -> Pin<Box<Fiber>> {\n    Box::pin(Fiber { _lock: PhantomPinned })\n}\nfn main() { let _f = spawn_fiber(); assert_eq!(5 + 5, 10); }\n",
    },
    {
        "id": "t1_02_mem_take",
        "family": "mem_take",
        "buggy": "struct Envelope { payload: String }\nfn consume_payload(env: &mut Envelope) -> String {\n    env.payload\n}\nfn main() { let mut e = Envelope { payload: String::from(\"rust\") }; assert_eq!(consume_payload(&mut e), \"rust\"); }\n",
        "_oracle_gold": "struct Envelope { payload: String }\nfn consume_payload(env: &mut Envelope) -> String {\n    std::mem::take(&mut env.payload)\n}\nfn main() { let mut e = Envelope { payload: String::from(\"rust\") }; assert_eq!(consume_payload(&mut e), \"rust\"); }\n",
    },
    {
        "id": "t1_03_as_deref",
        "family": "option_as_deref",
        "buggy": "fn borrow_title(maybe: &Option<String>) -> Option<&str> {\n    maybe.as_ref()\n}\nfn main() { let m = Some(String::from(\"zeta\")); assert_eq!(borrow_title(&m), Some(\"zeta\")); }\n",
        "_oracle_gold": "fn borrow_title(maybe: &Option<String>) -> Option<&str> {\n    maybe.as_deref()\n}\nfn main() { let m = Some(String::from(\"zeta\")); assert_eq!(borrow_title(&m), Some(\"zeta\")); }\n",
    },
    {
        "id": "t1_04_phantom",
        "family": "phantom_data",
        "buggy": "use std::marker::PhantomData;\nstruct Token<U> {\n    seq: u64,\n    _tag: u8,\n}\nfn main() { let tok: Token<bool> = Token { seq: 44, _tag: PhantomData }; assert_eq!(tok.seq, 44); }\n",
        "_oracle_gold": "use std::marker::PhantomData;\nstruct Token<U> {\n    seq: u64,\n    _tag: PhantomData<U>,\n}\nfn main() { let tok: Token<bool> = Token { seq: 44, _tag: PhantomData }; assert_eq!(tok.seq, 44); }\n",
    },
    {
        "id": "t1_05_dyn_sized",
        "family": "dyn_sized",
        "buggy": "trait Engine {\n    fn ticks(&self) -> i32;\n    fn init() -> Self;\n}\nstruct Turbo;\nimpl Engine for Turbo { fn ticks(&self) -> i32 { 19 } fn init() -> Self { Turbo } }\nfn measure(e: &dyn Engine) -> i32 { e.ticks() }\nfn main() { let t = Turbo; assert_eq!(measure(&t), 19); }\n",
        "_oracle_gold": "trait Engine {\n    fn ticks(&self) -> i32;\n    fn init() -> Self where Self: Sized;\n}\nstruct Turbo;\nimpl Engine for Turbo { fn ticks(&self) -> i32 { 19 } fn init() -> Self { Turbo } }\nfn measure(e: &dyn Engine) -> i32 { e.ticks() }\nfn main() { let t = Turbo; assert_eq!(measure(&t), 19); }\n",
    },
    {
        "id": "t1_06_slice_from_ref",
        "family": "slice_from_ref",
        "buggy": "fn checksum_len(bytes: &[u8]) -> usize { bytes.len() }\nfn check_single(val: &u8) -> usize {\n    checksum_len(val)\n}\nfn main() { let b = 9u8; assert_eq!(check_single(&b), 1); }\n",
        "_oracle_gold": "fn checksum_len(bytes: &[u8]) -> usize { bytes.len() }\nfn check_single(val: &u8) -> usize {\n    checksum_len(std::slice::from_ref(val))\n}\nfn main() { let b = 9u8; assert_eq!(check_single(&b), 1); }\n",
    },
    {
        "id": "t1_07_split_at_mut",
        "family": "split_at_mut",
        "buggy": "fn shift_pair(nums: &mut [i32]) {\n    let head = &mut nums[..2];\n    let tail = &mut nums[2..];\n    head[0] += 7;\n    tail[0] += 9;\n}\nfn main() { let mut q = [10, 20, 30, 40]; shift_pair(&mut q); assert_eq!(q[0], 17); assert_eq!(q[2], 39); }\n",
        "_oracle_gold": "fn shift_pair(nums: &mut [i32]) {\n    let (head, tail) = nums.split_at_mut(2);\n    head[0] += 7;\n    tail[0] += 9;\n}\nfn main() { let mut q = [10, 20, 30, 40]; shift_pair(&mut q); assert_eq!(q[0], 17); assert_eq!(q[2], 39); }\n",
    },
    {
        "id": "t1_08_cell_set",
        "family": "cell_set",
        "buggy": "use std::cell::Cell;\nfn advance_counter(ctr: &Cell<i32>) {\n    *ctr.get_mut() += 5;\n}\nfn main() { let z = Cell::new(20); advance_counter(&z); assert_eq!(z.get(), 25); }\n",
        "_oracle_gold": "use std::cell::Cell;\nfn advance_counter(ctr: &Cell<i32>) {\n    ctr.set(ctr.get() + 5);\n}\nfn main() { let z = Cell::new(20); advance_counter(&z); assert_eq!(z.get(), 25); }\n",
    },
    {
        "id": "t1_09_btreemap_ord",
        "family": "btreemap_ord",
        "buggy": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct Priority(u32);\nfn main() { let mut tree = BTreeMap::new(); tree.insert(Priority(9), 77); assert_eq!(tree[&Priority(9)], 77); }\n",
        "_oracle_gold": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct Priority(u32);\nfn main() { let mut tree = BTreeMap::new(); tree.insert(Priority(9), 77); assert_eq!(tree[&Priority(9)], 77); }\n",
    },
    {
        "id": "t1_10_hashmap_hash",
        "family": "hashmap_hash",
        "buggy": "use std::collections::HashMap;\n#[derive(PartialEq)]\nstruct DeviceKey(u64);\nfn main() { let mut reg = HashMap::new(); reg.insert(DeviceKey(12), 88); assert_eq!(reg[&DeviceKey(12)], 88); }\n",
        "_oracle_gold": "use std::collections::HashMap;\n#[derive(PartialEq, Eq, Hash)]\nstruct DeviceKey(u64);\nfn main() { let mut reg = HashMap::new(); reg.insert(DeviceKey(12), 88); assert_eq!(reg[&DeviceKey(12)], 88); }\n",
    },
    {
        "id": "t1_11_boxed_slice",
        "family": "boxed_slice",
        "buggy": "fn pack_words(src: Vec<u32>) -> Box<[u32]> {\n    Box::new(src)\n}\nfn main() { assert_eq!(pack_words(vec![4, 5, 6, 7]).len(), 4); }\n",
        "_oracle_gold": "fn pack_words(src: Vec<u32>) -> Box<[u32]> {\n    src.into_boxed_slice()\n}\nfn main() { assert_eq!(pack_words(vec![4, 5, 6, 7]).len(), 4); }\n",
    },
    {
        "id": "t1_12_fnmut",
        "family": "fnmut",
        "buggy": "fn invoke_pair<F: Fn(i32) -> i32>(mut func: F) -> i32 { func(4) + func(5) }\nfn main() { let mut tot = 0; let ans = invoke_pair(|n| { tot += n; tot }); assert_eq!(ans, 13); }\n",
        "_oracle_gold": "fn invoke_pair<F: FnMut(i32) -> i32>(mut func: F) -> i32 { func(4) + func(5) }\nfn main() { let mut tot = 0; let ans = invoke_pair(|n| { tot += n; tot }); assert_eq!(ans, 13); }\n",
    },
    {
        "id": "t1_13_path_display",
        "family": "path_display",
        "buggy": "use std::path::Path;\nfn render_file(fp: &Path) -> String {\n    format!(\"{}\", fp)\n}\nfn main() { assert_eq!(render_file(Path::new(\"srv\")), \"srv\"); }\n",
        "_oracle_gold": "use std::path::Path;\nfn render_file(fp: &Path) -> String {\n    format!(\"{}\", fp.display())\n}\nfn main() { assert_eq!(render_file(Path::new(\"srv\")), \"srv\"); }\n",
    },
    {
        "id": "t1_14_matches",
        "family": "matches_enum",
        "buggy": "enum Link { Down, Up }\nfn link_up(lk: &Link) -> bool {\n    *lk == Link::Up\n}\nfn main() { assert!(link_up(&Link::Up)); }\n",
        "_oracle_gold": "enum Link { Down, Up }\nfn link_up(lk: &Link) -> bool {\n    matches!(lk, Link::Up)\n}\nfn main() { assert!(link_up(&Link::Up)); }\n",
    },
    {
        "id": "t1_15_entry_deref",
        "family": "entry_deref",
        "buggy": "use std::collections::HashMap;\nfn count_ev(stats: &mut HashMap<&'static str, usize>, name: &'static str) {\n    stats.entry(name).or_insert(0) += 1;\n}\nfn main() { let mut st = HashMap::new(); count_ev(&mut st, \"rx\"); assert_eq!(st[\"rx\"], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\nfn count_ev(stats: &mut HashMap<&'static str, usize>, name: &'static str) {\n    *stats.entry(name).or_insert(0) += 1;\n}\nfn main() { let mut st = HashMap::new(); count_ev(&mut st, \"rx\"); assert_eq!(st[\"rx\"], 1); }\n",
    },
]

# 12 Brand-New Unseen 2-Bug Compositional Held-Out Test Programs!
RAW_TEST_2BUG: List[Dict[str, str]] = [
    {
        "id": "t2_01_btree_deref",
        "family": "btreemap_ord+option_as_deref",
        "buggy": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct Shard(u32);\nfn get_view(x: &Option<String>) -> Option<&str> { x.as_ref() }\nfn main() {\n    let mut idx = BTreeMap::new();\n    idx.insert(Shard(7), String::from(\"ok\"));\n    let v = idx.get(&Shard(7)).cloned();\n    assert_eq!(get_view(&v), Some(\"ok\"));\n}\n",
        "_oracle_gold": "use std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct Shard(u32);\nfn get_view(x: &Option<String>) -> Option<&str> { x.as_deref() }\nfn main() {\n    let mut idx = BTreeMap::new();\n    idx.insert(Shard(7), String::from(\"ok\"));\n    let v = idx.get(&Shard(7)).cloned();\n    assert_eq!(get_view(&v), Some(\"ok\"));\n}\n",
    },
    {
        "id": "t2_02_hash_entry",
        "family": "hashmap_hash+entry_deref",
        "buggy": "use std::collections::HashMap;\n#[derive(PartialEq)]\nstruct Peer(u32);\nfn note_peer(tbl: &mut HashMap<Peer, usize>, p: Peer) {\n    tbl.entry(p).or_insert(0) += 1;\n}\nfn main() { let mut tbl = HashMap::new(); note_peer(&mut tbl, Peer(9)); assert_eq!(tbl[&Peer(9)], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\n#[derive(PartialEq, Eq, Hash)]\nstruct Peer(u32);\nfn note_peer(tbl: &mut HashMap<Peer, usize>, p: Peer) {\n    *tbl.entry(p).or_insert(0) += 1;\n}\nfn main() { let mut tbl = HashMap::new(); note_peer(&mut tbl, Peer(9)); assert_eq!(tbl[&Peer(9)], 1); }\n",
    },
    {
        "id": "t2_03_cell_matches",
        "family": "cell_set+matches_enum",
        "buggy": "use std::cell::Cell;\nenum Signal { Low, High }\nfn high_sig(s: &Signal) -> bool { *s == Signal::High }\nfn tick_sig(ctr: &Cell<i32>, s: &Signal) {\n    if high_sig(s) { *ctr.get_mut() += 3; }\n}\nfn main() { let ctr = Cell::new(10); tick_sig(&ctr, &Signal::High); assert_eq!(ctr.get(), 13); }\n",
        "_oracle_gold": "use std::cell::Cell;\nenum Signal { Low, High }\nfn high_sig(s: &Signal) -> bool { matches!(s, Signal::High) }\nfn tick_sig(ctr: &Cell<i32>, s: &Signal) {\n    if high_sig(s) { ctr.set(ctr.get() + 3); }\n}\nfn main() { let ctr = Cell::new(10); tick_sig(&ctr, &Signal::High); assert_eq!(ctr.get(), 13); }\n",
    },
    {
        "id": "t2_04_take_path",
        "family": "mem_take+path_display",
        "buggy": "use std::path::Path;\nstruct Record { text: String }\nfn drain_rec(r: &mut Record) -> String { r.text }\nfn fmt_loc(loc: &Path) -> String { format!(\"{}\", loc) }\nfn main() {\n    let mut rec = Record { text: fmt_loc(Path::new(\"bin\")) };\n    assert_eq!(drain_rec(&mut rec), \"bin\");\n}\n",
        "_oracle_gold": "use std::path::Path;\nstruct Record { text: String }\nfn drain_rec(r: &mut Record) -> String { std::mem::take(&mut r.text) }\nfn fmt_loc(loc: &Path) -> String { format!(\"{}\", loc.display()) }\nfn main() {\n    let mut rec = Record { text: fmt_loc(Path::new(\"bin\")) };\n    assert_eq!(drain_rec(&mut rec), \"bin\");\n}\n",
    },
    {
        "id": "t2_05_boxslice_split",
        "family": "boxed_slice+split_at_mut",
        "buggy": "fn pack_arr(v: Vec<i32>) -> Box<[i32]> { Box::new(v) }\nfn bump_two(xs: &mut [i32]) {\n    let p = &mut xs[..1];\n    let q = &mut xs[1..];\n    p[0] += 4;\n    q[0] += 8;\n}\nfn main() { let mut z = pack_arr(vec![5, 6]); bump_two(&mut z); assert_eq!(z[0], 9); assert_eq!(z[1], 14); }\n",
        "_oracle_gold": "fn pack_arr(v: Vec<i32>) -> Box<[i32]> { v.into_boxed_slice() }\nfn bump_two(xs: &mut [i32]) {\n    let (p, q) = xs.split_at_mut(1);\n    p[0] += 4;\n    q[0] += 8;\n}\nfn main() { let mut z = pack_arr(vec![5, 6]); bump_two(&mut z); assert_eq!(z[0], 9); assert_eq!(z[1], 14); }\n",
    },
    {
        "id": "t2_06_pin_phantom",
        "family": "pin_unpin+phantom_data",
        "buggy": "use std::marker::{PhantomData, PhantomPinned};\nuse std::pin::Pin;\nstruct Anchor<K> { _p: PhantomPinned, _k: u8 }\nfn new_anchor<K>() -> Pin<Box<Anchor<K>>> {\n    Pin::new(Box::new(Anchor { _p: PhantomPinned, _k: PhantomData }))\n}\nfn main() { let _a: Pin<Box<Anchor<u32>>> = new_anchor(); assert_eq!(6 + 1, 7); }\n",
        "_oracle_gold": "use std::marker::{PhantomData, PhantomPinned};\nuse std::pin::Pin;\nstruct Anchor<K> { _p: PhantomPinned, _k: PhantomData<K> }\nfn new_anchor<K>() -> Pin<Box<Anchor<K>>> {\n    Box::pin(Anchor { _p: PhantomPinned, _k: PhantomData })\n}\nfn main() { let _a: Pin<Box<Anchor<u32>>> = new_anchor(); assert_eq!(6 + 1, 7); }\n",
    },
    {
        "id": "t2_07_fnmut_sliceref",
        "family": "fnmut+slice_from_ref",
        "buggy": "fn byte_tot(s: &[u8]) -> u8 { s.iter().sum() }\nfn call_twice<F: Fn(u8) -> u8>(mut cb: F, v: &u8) -> u8 {\n    cb(byte_tot(v)) + cb(byte_tot(v))\n}\nfn main() { let mut a = 0u8; let y = 4u8; let res = call_twice(|n| { a += n; a }, &y); assert_eq!(res, 12); }\n",
        "_oracle_gold": "fn byte_tot(s: &[u8]) -> u8 { s.iter().sum() }\nfn call_twice<F: FnMut(u8) -> u8>(mut cb: F, v: &u8) -> u8 {\n    cb(byte_tot(std::slice::from_ref(v))) + cb(byte_tot(std::slice::from_ref(v)))\n}\nfn main() { let mut a = 0u8; let y = 4u8; let res = call_twice(|n| { a += n; a }, &y); assert_eq!(res, 12); }\n",
    },
    {
        "id": "t2_08_dyn_boxed",
        "family": "dyn_sized+boxed_slice",
        "buggy": "trait Probe {\n    fn count(&self) -> usize;\n    fn empty() -> Self;\n}\nstruct Stat(usize);\nimpl Probe for Stat { fn count(&self) -> usize { self.0 } fn empty() -> Self { Stat(0) } }\nfn seal_nums(v: Vec<usize>) -> Box<[usize]> { Box::new(v) }\nfn inspect(p: &dyn Probe) -> usize { p.count() }\nfn main() { let b = seal_nums(vec![7, 8, 9, 10]); let st = Stat(b.len()); assert_eq!(inspect(&st), 4); }\n",
        "_oracle_gold": "trait Probe {\n    fn count(&self) -> usize;\n    fn empty() -> Self where Self: Sized;\n}\nstruct Stat(usize);\nimpl Probe for Stat { fn count(&self) -> usize { self.0 } fn empty() -> Self { Stat(0) } }\nfn seal_nums(v: Vec<usize>) -> Box<[usize]> { v.into_boxed_slice() }\nfn inspect(p: &dyn Probe) -> usize { p.count() }\nfn main() { let b = seal_nums(vec![7, 8, 9, 10]); let st = Stat(b.len()); assert_eq!(inspect(&st), 4); }\n",
    },
    {
        "id": "t2_09_deref_path",
        "family": "option_as_deref+path_display",
        "buggy": "use std::path::Path;\nfn slice_opt(s: &Option<String>) -> Option<&str> { s.as_ref() }\nfn show_loc(p: &Path) -> String { format!(\"{}\", p) }\nfn main() { let z = Some(show_loc(Path::new(\"lib\"))); assert_eq!(slice_opt(&z), Some(\"lib\")); }\n",
        "_oracle_gold": "use std::path::Path;\nfn slice_opt(s: &Option<String>) -> Option<&str> { s.as_deref() }\nfn show_loc(p: &Path) -> String { format!(\"{}\", p.display()) }\nfn main() { let z = Some(show_loc(Path::new(\"lib\"))); assert_eq!(slice_opt(&z), Some(\"lib\")); }\n",
    },
    {
        "id": "t2_10_entry_matches",
        "family": "entry_deref+matches_enum",
        "buggy": "use std::collections::HashMap;\nenum Event { Pass, Drop }\nfn is_pass(e: &Event) -> bool { *e == Event::Pass }\nfn log_ev(m: &mut HashMap<&'static str, usize>, e: &Event) {\n    if is_pass(e) { m.entry(\"p\").or_insert(0) += 1; }\n}\nfn main() { let mut m = HashMap::new(); log_ev(&mut m, &Event::Pass); assert_eq!(m[\"p\"], 1); }\n",
        "_oracle_gold": "use std::collections::HashMap;\nenum Event { Pass, Drop }\nfn is_pass(e: &Event) -> bool { matches!(e, Event::Pass) }\nfn log_ev(m: &mut HashMap<&'static str, usize>, e: &Event) {\n    if is_pass(e) { *m.entry(\"p\").or_insert(0) += 1; }\n}\nfn main() { let mut m = HashMap::new(); log_ev(&mut m, &Event::Pass); assert_eq!(m[\"p\"], 1); }\n",
    },
    {
        "id": "t2_11_btree_cell",
        "family": "btreemap_ord+cell_set",
        "buggy": "use std::cell::Cell;\nuse std::collections::BTreeMap;\n#[derive(PartialEq, Eq)]\nstruct WorkerId(u16);\nfn step_id(c: &Cell<u16>) { *c.get_mut() += 2; }\nfn main() {\n    let c = Cell::new(10);\n    step_id(&c);\n    let mut reg = BTreeMap::new();\n    reg.insert(WorkerId(c.get()), 55);\n    assert_eq!(reg[&WorkerId(12)], 55);\n}\n",
        "_oracle_gold": "use std::cell::Cell;\nuse std::collections::BTreeMap;\n#[derive(PartialEq, Eq, PartialOrd, Ord)]\nstruct WorkerId(u16);\nfn step_id(c: &Cell<u16>) { c.set(c.get() + 2); }\nfn main() {\n    let c = Cell::new(10);\n    step_id(&c);\n    let mut reg = BTreeMap::new();\n    reg.insert(WorkerId(c.get()), 55);\n    assert_eq!(reg[&WorkerId(12)], 55);\n}\n",
    },
    {
        "id": "t2_12_take_fnmut",
        "family": "mem_take+fnmut",
        "buggy": "struct CellBuf { data: String }\nfn steal(c: &mut CellBuf) -> String { c.data }\nfn run_both<F: Fn(usize) -> usize>(mut cb: F, k: usize) -> usize { cb(k) + cb(k) }\nfn main() {\n    let mut c = CellBuf { data: String::from(\"rust\") };\n    let w = steal(&mut c);\n    let mut s = 0;\n    let ans = run_both(|v| { s += v; s }, w.len());\n    assert_eq!(ans, 12);\n}\n",
        "_oracle_gold": "struct CellBuf { data: String }\nfn steal(c: &mut CellBuf) -> String { std::mem::take(&mut c.data) }\nfn run_both<F: FnMut(usize) -> usize>(mut cb: F, k: usize) -> usize { cb(k) + cb(k) }\nfn main() {\n    let mut c = CellBuf { data: String::from(\"rust\") };\n    let w = steal(&mut c);\n    let mut s = 0;\n    let ans = run_both(|v| { s += v; s }, w.len());\n    assert_eq!(ans, 12);\n}\n",
    },
]


def load_verified_splits(tmpdir: Path) -> Dict[str, List[Dict]]:
    """Verify every task against `/usr/bin/rustc` + binary run, then STRIP `_oracle_gold`!"""
    raw_splits = {
        "discover_1bug": RAW_DISCOVER_1BUG,
        "discover_2bug": RAW_DISCOVER_2BUG,
        "gate_val": RAW_GATE_VAL,
        "nearmiss": RAW_NEARMISS,
        "test_1bug": RAW_TEST_1BUG,
        "test_2bug": RAW_TEST_2BUG,
    }
    clean_splits: Dict[str, List[Dict]] = {}
    for split_name, items in raw_splits.items():
        verified = []
        for t in items:
            asserts = extract_main_asserts(t["buggy"])
            assert asserts, f"{t['id']} has no executable assert in fn main()"
            # For nearmiss nm_01_mut, the bug itself is inside fn main(); lock fn main() on all other tasks!
            main_norm = None if t["id"] == "nm_01_mut" else extract_main_body_norm(t["buggy"])
            req_calls = extract_required_helper_calls(t["buggy"])
            req_markers = extract_required_type_markers(t["buggy"])
            b_ok, _, b_err = compile_and_run_verified(t["buggy"], tmpdir, f"{t['id']}_bug")
            g_ok, g_st, g_err = compile_and_run_verified(
                t["_oracle_gold"],
                tmpdir,
                f"{t['id']}_gold",
                required_asserts=asserts,
                required_main_norm=main_norm,
                required_helper_calls=req_calls,
                required_type_markers=req_markers,
            )
            assert (not b_ok) and g_ok, (
                f"Oracle verification failed on {t['id']}: buggy_ok={b_ok}, "
                f"gold_ok={g_ok} ({g_st}: {g_err[:120]})"
            )
            # Strip `_oracle_gold` permanently! No downstream component ever sees gold code.
            verified.append(
                {
                    "id": t["id"],
                    "family": t["family"],
                    "buggy_src": t["buggy"],
                    "rustc_err": concise_rustc_diag(b_err, max_lines=28),
                    "rustc_full_err": b_err,
                    "error_codes": extract_error_codes(b_err),
                    "required_asserts": asserts,
                    "required_main_norm": main_norm,
                    "required_helper_calls": req_calls,
                    "required_type_markers": req_markers,
                }
            )
        clean_splits[split_name] = verified
    return clean_splits
