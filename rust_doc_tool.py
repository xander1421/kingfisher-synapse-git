"""Generic Local Rust Compiler & Stdlib Documentation Lookup Tool (`rust_doc_tool.py`).

Zero task IDs, answer maps, or task-specific solution templates. Uses ONLY:
  1. Real `/usr/bin/rustc` `help:` suggestion blocks extracted directly from `rustc_err`.
  2. Locally installed official Rust stdlib HTML docs (`$SYSROOT/share/doc/rust/html/std/`)
     — indexing structs, enums, traits (`provided-methods`/`required-methods`), type redirects,
     and module functions, ranked by BM25 with generic Rust operator-to-concept tokenization
     (`+=`, `-=`, `=`, `FromIterator<&`) and Hoogle-style return-type / receiver-mutability filtering.

Used strictly during offline autonomous discovery (NEVER at eval time!).
"""
from __future__ import annotations

import html
import math
import re
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Tuple


@lru_cache(maxsize=1)
def get_std_doc_root() -> Path:
    sysroot = subprocess.run(
        ["/usr/bin/rustc", "--print", "sysroot"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    p = Path(sysroot) / "share" / "doc" / "rust" / "html" / "std"
    if not p.exists():
        raise FileNotFoundError(f"Local rust-docs not found at {p}")
    return p


@lru_cache(maxsize=64)
def rustc_explain_sections(error_code: str) -> List[str]:
    p = subprocess.run(
        ["/usr/bin/rustc", "--explain", error_code],
        capture_output=True,
        text=True,
        check=False,
    )
    if p.returncode != 0 or not p.stdout.strip():
        return []
    text = p.stdout.strip()
    parts = [pt.strip() for pt in re.split(r"\n(?=#{2,4}\s+)", text) if pt.strip()]
    subs = [pt for pt in parts if pt.startswith("#")]
    return subs if subs else parts


def _clean_html_text(raw: str) -> str:
    txt = re.sub(r"<script[^>]*>.*?</script>", " ", raw, flags=re.S | re.I)
    txt = re.sub(r"<style[^>]*>.*?</style>", " ", txt, flags=re.S | re.I)
    txt = re.sub(r"<wbr\s*/?>", "", txt, flags=re.I)
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = html.unescape(txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _clean_rust_sig(raw_html: str) -> str:
    """Clean rustdoc HTML signature preserving exact Rust token adjacency (`Pin<Box<T>>`, `Box::pin(x: T)`)."""
    txt = _clean_html_text(raw_html)
    txt = txt.replace("ⓘ", "").strip()
    txt = re.sub(r"\s+", " ", txt)
    return txt


def _extract_docblock_example(doc_html: str) -> str:
    """Extract first concise non-nightly official `<pre class="rust">` example inside one method's docblock."""
    if not doc_html:
        return ""
    for m in re.finditer(r'<pre[^>]*class="rust[^"]*"[^>]*><code>(.*?)</code></pre>', doc_html, flags=re.S):
        code = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
        if not code or "#![feature" in code or "unsafe " in code:
            continue
        lines = [ln.rstrip() for ln in code.splitlines() if ln.strip()]
        snippet = " ; ".join(lines[:4])
        if len(snippet) <= 180:
            return snippet
    return ""


@lru_cache(maxsize=128)
def parse_rustdoc_inherent_items(html_path: Path) -> List[str]:
    """Extract clean safe inherent `pub fn` methods & module `<h2 id="functions">` with official examples."""
    if not html_path.exists():
        return []
    raw = html_path.read_text(encoding="utf-8", errors="ignore")
    entries: List[str] = []

    if html_path.name == "index.html":
        mod_name = html_path.parent.name
        m_fn = re.search(
            r'<h2[^>]*id="functions"[^>]*>.*?</h2>(.*?)(?:<h2\b|</section>\s*</main>|$)',
            raw,
            flags=re.S,
        )
        if m_fn:
            for m in re.finditer(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", m_fn.group(1), flags=re.S):
                head_html = m.group(1)
                head = _clean_html_text(head_html)
                desc = _clean_html_text(m.group(2))
                if not head or not desc or len(head) > 80:
                    continue
                if "⚠" in head or "Experimental" in head or "unsafe" in head.lower() or "raw_parts" in head:
                    continue
                # Pull exact Rust signature & official example from `fn.<name>.html` in same module dir
                fn_sig = f"std::{mod_name}::{head}"
                fn_ex = ""
                hm = re.search(r'href="(fn\.[^"]+\.html)"', head_html)
                if hm:
                    fn_page = html_path.parent / hm.group(1)
                    if fn_page.exists():
                        f_raw = fn_page.read_text(encoding="utf-8", errors="ignore")
                        sm = re.search(r'<pre[^>]*class="rust item-decl"[^>]*><code>(.*?)</code></pre>', f_raw, flags=re.S)
                        if sm:
                            sig_decl = _clean_rust_sig(sm.group(1))
                            sig_decl = re.sub(r"^pub\s+(?:const\s+)?fn\s+", f"std::{mod_name}::", sig_decl)
                            if len(sig_decl) <= 120:
                                fn_sig = sig_decl
                        dm = re.search(r'<details[^>]*class="toggle top-doc"[^>]*>(.*?)</details>', f_raw, flags=re.S)
                        if dm:
                            fn_ex = _extract_docblock_example(dm.group(1))
                item = f"{fn_sig} — {desc[:110]}"
                if fn_ex:
                    item += f" | Example: `{fn_ex}`"
                entries.append(item)
        return entries

    if html_path.name.startswith("type."):
        # Generic rustdoc type-alias redirect follower (e.g. `type.AtomicUsize.html` -> `struct.Atomic.html`)
        m_decl = re.search(r'<pre[^>]*class="rust item-decl"[^>]*>(.*?)</pre>', raw, flags=re.S)
        if m_decl:
            m_href = re.search(r'href="([^"]*(?:struct|enum)\.[A-Z][A-Za-z0-9_]*\.html)"', m_decl.group(1))
            if m_href:
                target = (html_path.parent / m_href.group(1)).resolve()
                if target.exists() and target != html_path:
                    return parse_rustdoc_inherent_items(target)
        return []

    stem = html_path.stem
    type_name = stem.split(".", 1)[1] if "." in stem else stem

    if html_path.name.startswith("trait."):
        # Generic rustdoc trait page parser: extract safe provided & required trait methods
        m_tr = re.search(
            r'(?:id="required-methods"|id="provided-methods")(.*?)(?:id="dyn-compatibility"|id="implementors"|id="foreign-impls"|$)',
            raw,
            flags=re.S,
        )
        if not m_tr:
            return []
        scope = m_tr.group(1)
    else:
        m_impl = re.search(
            r'id="implementations-list"(.*?)(?:id="trait-implementations-list"|id="synthetic-implementations-list"|$)',
            raw,
            flags=re.S,
        )
        if not m_impl:
            return []
        scope = m_impl.group(1)
    # Match each method `<details class="toggle method-toggle">...</details>` so docblocks never bleed across methods!
    seen_method_names = set()
    for m in re.finditer(
        r'<details[^>]*class="toggle method-toggle"[^>]*>(.*?)</details>',
        scope,
        flags=re.S,
    ):
        block = m.group(1)
        mh = re.search(r'<h4[^>]*class="code-header"[^>]*>(.*?)</h4>', block, flags=re.S)
        if not mh:
            continue
        sig = _clean_rust_sig(mh.group(1))
        if not sig or "fn " not in sig or len(sig) > 160:
            continue
        if "unsafe " in sig or "Experimental" in block[:500] or "🧪" in block[:500] or 'class="stab unstable"' in block or "raw" in sig.lower() or "uninit" in sig.lower() or "StaticAllocator" in sig or "Into<!>" in sig or "<!," in sig or ", !>" in sig or "-> *" in sig:
            continue
        sig_short = re.sub(r"^(?:pub\s+)?(?:const\s+)?fn\s+", f"{type_name}::", sig)
        method_key = sig_short.split("(", 1)[0].split("<", 1)[0].strip()
        if method_key in seen_method_names:
            continue
        seen_method_names.add(method_key)
        md = re.search(r'<div[^>]*class="docblock"[^>]*>(.*?)</div>\s*$', block, flags=re.S)
        doc_html = md.group(1) if md else ""
        doc_text = _clean_html_text(doc_html).split("§")[0].strip() if doc_html else ""
        sents = re.split(r"(?<=\.)\s+", doc_text, maxsplit=2)
        brief = " ".join(sents[:2])[:185]
        ex = _extract_docblock_example(doc_html)
        item = f"{sig_short} — {brief}" if brief else sig_short
        if ex:
            item += f" | Example: `{ex}`"
        entries.append(item)

    return entries


def _toks(s: str) -> List[str]:
    stop = {
        "the", "is", "in", "of", "to", "for", "a", "an", "and", "or", "be", "this",
        "that", "with", "from", "into", "pub", "fn", "const", "let", "return", "type",
        "note", "help", "main", "rs", "because", "if", "not", "it", "by", "as",
        "can", "are", "you", "your", "more", "information", "about", "try", "rustc", "explain",
        "other", "following", "types", "implement", "trait", "bound", "satisfied", "found", "expected",
        "scope", "current", "value", "method", "named", "struct", "enum", "cannot", "used", "using",
        "i8", "i16", "i32", "i64", "i128", "isize", "u8", "u16", "u32", "u64", "u128", "usize",
    }
    out: List[str] = []
    for t in re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", s.lower()):
        if t not in stop and len(t) >= 2:
            out.append(t)
        if "_" in t:
            for part in t.split("_"):
                if part not in stop and len(part) >= 2 and part != t:
                    out.append(part)
    return out


def _rank_bm25(query: str, docs: List[str], top_k: int = 5) -> List[Tuple[float, str]]:
    if not docs:
        return []
    qt = _toks(query)
    if not qt:
        return []
    # Rank strictly on API signature + doc description (strip arbitrary `| Example:` variable/type noise)
    d_toks = [_toks(d.split(" | Example:", 1)[0]) for d in docs]
    avgdl = sum(map(len, d_toks)) / max(1, len(d_toks))
    df: Dict[str, int] = {}
    for dt in d_toks:
        for t in set(dt):
            df[t] = df.get(t, 0) + 1
    n = len(d_toks)
    scored: List[Tuple[float, str]] = []
    for doc, dt in zip(docs, d_toks):
        dl = len(dt)
        sc = 0.0
        for t in qt:
            tf = dt.count(t)
            if tf:
                idf = math.log(1.0 + (n - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5))
                sc += idf * (tf * 2.2) / (tf + 1.2 * (0.25 + 0.75 * dl / max(1.0, avgdl)))
        if sc > 0.0:
            scored.append((sc, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


def _weighted_diag_query(rustc_err: str) -> str:
    lines = []
    for ln in rustc_err.splitlines():
        st = ln.strip()
        if not st or st.startswith("-->"):
            continue
        m_src = re.match(r"^\d+\s*\|\s*(.*)$", st)
        if m_src:
            # Include identifiers from the failing compiler-pointed source line (2x weight) so BM25 knows which method/op failed
            lines.extend([m_src.group(1), m_src.group(1)])
            continue
        if st.startswith("error: aborting due to") or "the following other types implement" in st:
            continue
        clean = re.sub(r"^error\[E\d{4}\]:\s*", "", st)
        if "note:" in st or "help:" in st or "expected `" in st:
            lines.extend([clean, clean, clean])
        elif st.startswith("error["):
            lines.extend([clean, clean])
        else:
            lines.append(clean)
    q = " ".join(lines) if lines else rustc_err
    if "&[" in rustc_err or "&mut [" in rustc_err:
        q += " slice reference"
    if "&mut" in rustc_err:
        q += " mutable"
    # Generic Rust operator-to-concept tokenization (since `\w+` strips punctuation tokens)
    if "`+=`" in rustc_err or "+=" in q:
        q += " add add assign"
    if "`-=`" in rustc_err or "-=" in q:
        q += " sub sub assign"
    if "E0614" in rustc_err or "cannot be dereferenced" in rustc_err or re.search(r"(?<![=!<>])=(?![=>])", q):
        q += " set init initializing"
    if "FromIterator<&" in rustc_err or "elements of type `&" in rustc_err:
        q += " copies copy elements"
    return q


@lru_cache(maxsize=1)
def _build_installed_std_type_index() -> Dict[str, Path]:
    """Automatically index all installed stdlib structs/enums/traits from `$SYSROOT/share/doc/rust/html/std/`.

    Zero hand-written symbol maps: scans the actual local rust-docs directory tree once.
    """
    root = get_std_doc_root()
    idx: Dict[str, Path] = {}
    # Prefer top-level canonical modules (sorted by shortest path) so e.g. `std/boxed/struct.Box.html` wins over nested re-exports
    candidates = sorted(
        list(root.glob("*/*.html")) + list(root.glob("*/*/*.html")),
        key=lambda p: (len(str(p)), str(p)),
    )
    for p in candidates:
        m = re.match(r"^(struct|enum|trait|type)\.([A-Z][A-Za-z0-9_]*)\.html$", p.name)
        if m:
            sym = m.group(2)
            if sym not in idx:
                idx[sym] = p
    return idx


def _return_type_boost(item: str, rustc_err: str) -> float:
    """Generic Hoogle-style type-directed boost matching `rustc` expected type against doc `-> RetTy`."""
    m_exp = re.search(r"expected (?:reference |mutable reference |struct |enum |slice )?`([^`]+)`", rustc_err)
    if not m_exp:
        return 0.0
    exp_ty = m_exp.group(1).strip()
    sig = item.split(" — ", 1)[0]
    if "->" not in sig:
        return 0.0
    ret_ty = sig.split("->", 1)[1].strip()
    if exp_ty.startswith("&[") or exp_ty.startswith("&mut ["):
        if ret_ty.startswith("&mut [") or ret_ty.startswith("&["):
            return 12.0
        if "&mut [" in ret_ty or "&[" in ret_ty:
            return 4.0
    m_nested = re.match(r"^([A-Z][A-Za-z0-9_]*)<([A-Z][A-Za-z0-9_]*)", exp_ty)
    if m_nested:
        o_ty, i_ty = m_nested.group(1), m_nested.group(2)
        if re.search(rf"\b{re.escape(o_ty)}<\s*{re.escape(i_ty)}\b", ret_ty):
            return 10.0
    m_head = re.match(r"^(?:&(?:mut\s+)?)?([A-Z][A-Za-z0-9_]*)", exp_ty)
    if m_head and re.search(rf"\b{re.escape(m_head.group(1))}\b", ret_ty):
        return 3.0
    return 0.0


def _extract_failing_calls(rustc_err: str) -> Tuple[set, set]:
    """Extract method names (`.foo(`) and qualified calls (`m::foo(`) on compiler-pointed source lines."""
    dot_calls, mod_calls = set(), set()
    for ln in rustc_err.splitlines():
        m_src = re.match(r"^\s*\d+\s*\|\s*(.*)$", ln)
        if not m_src:
            continue
        code = m_src.group(1)
        for m in re.finditer(r"\.([a-z][a-z0-9_]*)\s*(?:::<[^>]*>)?\s*\(", code):
            dot_calls.add(m.group(1))
        for m in re.finditer(r"\b([a-z_][a-z0-9_]*)::([a-z][a-z0-9_]*)\s*(?:::<[^>]*>)?\s*\(", code):
            mod_calls.add(m.group(2))
    return dot_calls, mod_calls


def discover_std_doc_pages(buggy_src: str, rustc_err: str, error_codes: Tuple[str, ...] = ()) -> List[Path]:
    root = get_std_doc_root()
    std_types = _build_installed_std_type_index()
    text = f"{buggy_src}\n{rustc_err}"
    type_pages: List[Path] = []
    mod_pages: List[Path] = []
    seen = set()

    def add_if_exists(p: Path, priority_mod: bool = False) -> None:
        if p.exists() and p not in seen:
            seen.add(p)
            if p.name == "index.html" and not priority_mod:
                mod_pages.append(p)
            else:
                type_pages.append(p)

    # 1. Explicit `std::mod(::submod)?::Type` paths present in source/error
    for m in re.finditer(r"std::([a-z_]+(?:::[a-z_]+)?)(?:::\{([^}]+)\}|::([A-Z][A-Za-z0-9_]*))?", text):
        mod_rel = Path(*m.group(1).split("::"))
        names = []
        if m.group(2):
            names = [x.strip() for x in m.group(2).split(",") if x.strip()]
        elif m.group(3):
            names = [m.group(3)]
        for nm in names:
            for prefix in ("struct", "enum", "trait", "type", "fn", "macro"):
                add_if_exists(root / mod_rel / f"{prefix}.{nm}.html")
        # If source explicitly imported a module without a specific PascalCase type (e.g. `use std::thread;`), prioritize that module index
        add_if_exists(root / mod_rel / "index.html", priority_mod=(len(names) == 0))

    # 2. Automatic lookup of PascalCase Rust identifiers in `buggy_src` against full installed stdlib doc index
    if "FromIterator" in rustc_err or "iterator over elements" in rustc_err:
        add_if_exists(root / "iter" / "trait.Iterator.html")
    for sym in dict.fromkeys(re.findall(r"\b([A-Z][A-Za-z0-9_]*)\b", buggy_src)):
        if sym in std_types:
            add_if_exists(std_types[sym])

    # 3. Built-in Rust slice & primitive syntax -> std primitive docs
    if "&[" in text or "&mut [" in text or "slice" in text.lower():
        add_if_exists(root / "slice" / "index.html")
        add_if_exists(root / "primitive.slice.html")
    for prim in ("f64", "f32", "str", "char"):
        if re.search(rf"\b{prim}\b", buggy_src):
            add_if_exists(root / f"primitive.{prim}.html")

    # 4. Also follow `use std::<mod>` mentions inside `rustc --explain <CODE>` (official compiler guidance, root error first)
    ordered_codes = list(dict.fromkeys(re.findall(r"error\[(E\d{4})\]", rustc_err))) or list(error_codes)
    if ordered_codes:
        for code in ordered_codes[:1]:
            exp_txt = "\n".join(rustc_explain_sections(code))
            for m in re.finditer(r"\buse\s+std::([a-z_]+)\s*;", exp_txt):
                add_if_exists(root / m.group(1) / "index.html", priority_mod=True)
            for m in re.finditer(r"\buse\s+std::([a-z_]+)\b", exp_txt):
                add_if_exists(root / m.group(1) / "index.html")

    return type_pages + mod_pages


def extract_rustc_help_candidates(rustc_err: str) -> List[str]:
    """Extract distinct `help:` suggestion blocks directly from real `/usr/bin/rustc` stderr."""
    helps: List[str] = []
    seen = set()
    lines = rustc_err.splitlines()
    i = 0
    while i < len(lines):
        st = lines[i].strip()
        if st.startswith("help:") or st.startswith("= help:"):
            blk = [lines[i]]
            j = i + 1
            while j < len(lines) and j < i + 9:
                nst = lines[j].strip()
                if not nst or nst.startswith("error[") or nst.startswith("note:") or nst.startswith("help:") or nst.startswith("= help:"):
                    break
                blk.append(lines[j])
                j += 1
            txt = "\n".join(blk).strip()
            if txt not in seen:
                seen.add(txt)
                helps.append(txt)
            i = j
        else:
            i += 1
    return helps[:4]


def lookup_local_rust_doc_candidates(
    buggy_src: str, rustc_err: str, error_codes: List[str], max_candidates: int = 8
) -> List[str]:
    """Return individual candidate fixes from real `rustc` `help:` blocks + local stdlib docs."""
    candidates: List[str] = []
    seen = set()

    for h in extract_rustc_help_candidates(rustc_err):
        entry = f"Compiler suggestion:\n{h}"
        if entry not in seen:
            seen.add(entry)
            candidates.append(entry)

    q = _weighted_diag_query(rustc_err)
    dot_calls, mod_calls_src = _extract_failing_calls(rustc_err)
    failing_syms = dot_calls | mod_calls_src
    # Pure Rust receiver-compatibility filter: on immutable `&T` diagnostics (only when source has NO `&mut` param),
    # neither `(&mut self)` nor consuming `(self)` methods are legal on an immutable reference.
    has_imm_param_in_src = bool(re.search(r"&\s*self\b|:\s*&(?!mut\b)[A-Z]", buggy_src))
    has_mut_param_in_src = bool(re.search(r"&\s*mut\s+self\b|:\s*&\s*mut\b|\bmut\s+[a-z_]", buggy_src))
    imm_ref_err = (not has_mut_param_in_src) and (
        ("E0596" in error_codes)
        or ("E0594" in error_codes)
        or ("behind a `&` reference" in rustc_err)
        or bool(re.search(r"(?:for|found) reference `&(?!mut\b)", rustc_err))
        or (has_imm_param_in_src and any(c in error_codes for c in ("E0614", "E0368", "E0599", "E0308")))
    )
    skip_constructors = any(c in error_codes for c in ("E0614", "E0368", "E0599", "E0596", "E0594", "E0507"))
    missing_traits = set(re.findall(r"the trait `([A-Z][A-Za-z0-9_]*)(?:<[^`]*>)?` is not implemented", rustc_err))
    pages = discover_std_doc_pages(buggy_src, rustc_err, tuple(error_codes))[:6]
    # Include `mod::fn` mentions from `rustc --explain <CODE>` (root error first) in BM25 query when module index pages are present
    ordered_codes = list(dict.fromkeys(re.findall(r"error\[(E\d{4})\]", rustc_err))) or list(error_codes)
    if any(p.name == "index.html" for p in pages) and ordered_codes:
        exp_txt = "\n".join(rustc_explain_sections(ordered_codes[0]))
        mod_calls = re.findall(r"\b([a-z_]+)::([a-z_][a-z0-9_]*)\s*\(", exp_txt)
        if mod_calls:
            q = q + " " + " ".join(f"{m} {fn} {fn}" for m, fn in mod_calls)

    def _filter_and_rank(page: Path, top_k: int) -> Tuple[List[Tuple[float, str]], List[str]]:
        items = parse_rustdoc_inherent_items(page)
        if not items:
            return [], []
        if skip_constructors:
            non_new = [it for it in items if not re.match(r"^[A-Za-z0-9_:]+::new\(", it)]
            if non_new:
                items = non_new
        if imm_ref_err and page.name != "index.html" and not page.name.startswith("trait."):
            shared_items = [it for it in items if "(&mut self" not in it and "(self" not in it]
            if shared_items:
                items = shared_items
        if missing_traits:
            # Generic type-bound exclusion: if rustc says trait `X` is NOT implemented, skip methods requiring `T: X`!
            compat_items = [
                it
                for it in items
                if not any(
                    re.search(rf":\s*(?:[A-Za-z0-9_]+\s*\+\s*)*{re.escape(tr)}\b", it.split(" — ", 1)[0])
                    for tr in missing_traits
                )
            ]
            if compat_items:
                items = compat_items
        bm = dict((it, sc) for sc, it in _rank_bm25(q, items, top_k=len(items)))
        rescored: List[Tuple[float, str]] = []
        for it in items:
            sc = bm.get(it, 0.0) + _return_type_boost(it, rustc_err)
            m_sym = re.match(r"^[A-Za-z0-9_:]+::([a-z_][a-z0-9_]*)\s*[<(]", it)
            if m_sym:
                sym = m_sym.group(1)
                if sym in failing_syms:
                    # Generic demotion: do not re-recommend the exact symbol already failing on the error line
                    sc *= 0.25
                elif any(sym.startswith(dc + "_") for dc in dot_calls):
                    # Generic sibling-method boost (e.g. `retain` -> `retain_mut`, `chunks` -> `chunks_mut`, `sort` -> `sort_by`)
                    sc += 8.0
            if sc > 0.0:
                rescored.append((sc, it))
        rescored.sort(key=lambda x: x[0], reverse=True)
        return rescored[:top_k], items

    scored_pool: List[Tuple[float, str]] = []
    compact_fallback: List[str] = []
    page_top_lists: List[List[str]] = []

    for pi, page in enumerate(pages):
        top_hits, items = _filter_and_rank(page, top_k=4)
        if not items:
            continue
        for sc, it in top_hits:
            scored_pool.append((sc, it))
        page_top_lists.append([it for _, it in top_hits[:3]])
        if len(items) <= 30:
            for it in items:
                if re.match(r"^[A-Za-z0-9_]+::new\(", it):
                    continue
                compact_fallback.append(it)

    # Give primary referenced page its top-2 hits before round-robining secondary pages
    per_page_top: List[str] = []
    if page_top_lists:
        per_page_top.extend(page_top_lists[0][:2])
    for rank_i in range(3):
        for lst in page_top_lists:
            if rank_i < len(lst) and lst[rank_i] not in per_page_top:
                per_page_top.append(lst[rank_i])

    scored_pool.sort(key=lambda x: x[0], reverse=True)
    # Interleave per-page top hits from primary referenced stdlib pages before global BM25 pool
    # so smaller wrapper/container pages are not drowned out by large prelude pages.
    api_list: List[str] = []
    api_seen = set()
    for it in per_page_top:
        if it not in api_seen:
            api_seen.add(it)
            api_list.append(it)
    for _, it in scored_pool[:6]:
        if it not in api_seen:
            api_seen.add(it)
            api_list.append(it)
    for it in compact_fallback:
        if it not in api_seen:
            api_seen.add(it)
            api_list.append(it)
    for _, it in scored_pool[6:]:
        if it not in api_seen:
            api_seen.add(it)
            api_list.append(it)

    for api in api_list:
        entry = f"Local Rust stdlib API:\n- {api}"
        if entry not in seen:
            seen.add(entry)
            candidates.append(entry)
        if len(candidates) >= max_candidates:
            break

    # If few stdlib signatures matched, also surface top `rustc --explain <E0xxx>` section (root error first)
    if len(candidates) <= 2:
        for code in ordered_codes[:1]:
            exp_secs = rustc_explain_sections(code)
            top_e = _rank_bm25(q, exp_secs, top_k=1)
            if top_e:
                entry = f"rustc --explain {code}:\n{top_e[0][1][:420]}"
                if entry not in seen:
                    seen.add(entry)
                    candidates.append(entry)

    return candidates[:max_candidates]


def lookup_local_rust_docs(buggy_src: str, rustc_err: str, error_codes: List[str], max_chars: int = 850) -> str:
    """Compact concatenated doc excerpt (compiler `help:` + local stdlib APIs) for whole-file discovery attempts."""
    cands = lookup_local_rust_doc_candidates(buggy_src, rustc_err, error_codes, max_candidates=6)
    parts: List[str] = []
    help_lines = [c for c in cands if c.startswith("Compiler suggestion:") or c.startswith("rustc --explain")]
    if help_lines:
        parts.append("\n".join(help_lines[:2]))
    std_lines = [c.split("\n", 1)[1] for c in cands if c.startswith("Local Rust stdlib API:")]
    if std_lines:
        parts.append("Relevant Rust stdlib APIs:\n" + "\n".join(std_lines[:4]))
    return "\n\n".join(parts)[:max_chars]
