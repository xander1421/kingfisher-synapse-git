"""Brand-New Structurally-Distinct OOD Rust Benchmark (`rsi_tasks_structural_ood.py`).

Designed specifically to eliminate template isomorphism (`K2`):
  - `STRUCTURAL_OOD_TRAINED` (18 tasks: 10 Cycle-1 families + 8 Cycle-2 families):
    Every task embeds a Cycle-1 or Cycle-2 Rust error family inside a COMPLETELY DIFFERENT
    program structure (`struct` + `impl` methods, `for` loops, `if`/`else`/`match` branches,
    multi-field state, strict emptied-field / non-`Clone` / once-only behavioral assertions).
  - `STRUCTURAL_OOD_UNTRAINED` (6 tasks: 6 brand-new Rust error families NEVER in Cycle 1 or Cycle 2):
    Reported strictly separately so trained-family structural transfer and zero-shot
    unseen-family performance are never conflated.

Includes a programmatic normalized AST/token-skeleton overlap checker (`verify_zero_skeleton_overlap`)
that normalizes all user identifiers, numeric/string literals, and primitive integer types and
asserts `0 / 24` skeleton matches against ALL Cycle-1 and Cycle-2 `DISCOVER` tasks.

`_oracle_gold` is verified once at startup under dual-`bwrap` + `rustc -F unsafe_code` and stripped
completely before any model sees the tasks.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Set, Tuple

from rsi_tasks import (
    compile_and_run_verified,
    concise_rustc_diag,
    extract_error_codes,
    extract_main_asserts,
    extract_main_body_norm,
    extract_required_helper_calls,
    extract_required_type_markers,
    strip_rust_comments,
)
from rsi_tasks_c2 import extract_c2_type_markers

RUST_KEYWORDS_AND_STD: Set[str] = {
    "as", "break", "const", "continue", "crate", "else", "enum", "extern", "false", "fn",
    "for", "if", "impl", "in", "let", "loop", "match", "mod", "move", "mut", "pub", "ref",
    "return", "self", "Self", "static", "struct", "super", "trait", "true", "type", "unsafe",
    "use", "where", "while", "dyn", "std", "Vec", "String", "str", "Option", "Result", "Box",
    "Pin", "PhantomPinned", "PhantomData", "BTreeMap", "HashMap", "HashSet", "Arc", "Rc",
    "RefCell", "OnceLock", "Cow", "Mutex", "RwLock", "Cell", "VecDeque", "Path", "FnMut",
    "Fn", "Sized", "Copy", "Clone", "Default", "PartialEq", "Eq", "Ord", "PartialOrd", "Hash",
    "Some", "None", "Ok", "Err", "bool", "char", "main", "assert", "assert_eq", "vec", "format",
    "sync", "cell", "rc", "borrow", "collections", "marker", "pin", "path", "mem", "slice",
    "thread", "spawn", "join", "unwrap", "unwrap_or", "iter", "copied", "filter", "map",
    "collect", "sum", "len", "push", "is_empty", "chars", "entry", "or_insert", "values",
    "next_back", "sort", "new", "from", "max", "find", "drain", "lock", "read", "write",
    "get", "set", "take", "replace", "swap", "borrow_mut", "get_or_init", "into_owned",
    "into_boxed_slice", "split_at_mut", "from_ref", "display", "to_string", "as_deref",
    "as_ref", "as_str", "ok_or", "clone", "Borrowed", "Owned", "insert",
}


def normalize_rust_skeleton(src: str) -> str:
    """Normalize user identifiers, literals, and primitive integer types (Claude-style isomorphism check)."""
    clean = strip_rust_comments(src)
    pre_main = re.split(r"\bfn\s+main\s*\(", clean, maxsplit=1)[0]
    # Replace string literals and char literals
    s = re.sub(r'"(?:\\.|[^"\\])*"', '"STR"', pre_main)
    s = re.sub(r"'(?:\\.|[^'\\])'", "'C'", s)
    # Replace integer literals & primitive numeric types
    s = re.sub(r"\b(?:i8|i16|i32|i64|i128|isize|u8|u16|u32|u64|u128|usize|f32|f64)\b", "INT", s)
    s = re.sub(r"\b\d+(?:INT)?\b", "NUM", s)
    # Replace user identifiers consistently with positional placeholders ID0, ID1, ...
    id_map: Dict[str, str] = {}

    def _sub_id(m: re.Match) -> str:
        tok = m.group(0)
        if tok in RUST_KEYWORDS_AND_STD or tok in ("STR", "INT", "NUM"):
            return tok
        if tok not in id_map:
            id_map[tok] = f"ID{len(id_map)}"
        return id_map[tok]

    s = re.sub(r"\b[A-Za-z_][A-Za-z0-9_]*\b", _sub_id, s)
    return re.sub(r"\s+", " ", s).strip()


def extract_so_type_markers(src: str) -> List[str]:
    base = extract_c2_type_markers(src)
    for tok in ("RwLock<", "HashSet<", "PhantomData<"):
        if tok in src and tok not in base:
            base.append(tok)
    return base


# Part A: 18 Structurally-Distinct OOD Programs on Trained Families (10 Cycle-1 + 8 Cycle-2)
RAW_STRUCTURAL_OOD_TRAINED: List[Dict[str, str]] = [
    # --- 10 Cycle-1 Families in Brand-New Multi-Line Struct/Impl/Loop Contexts ---
    {
        "id": "so_c1_01_pin_impl",
        "cycle": "C1",
        "family": "pin_box_selfref",
        "buggy": (
            "use std::marker::PhantomPinned;\n"
            "use std::pin::Pin;\n"
            "struct Session { id: u32, _pin: PhantomPinned }\n"
            "impl Session {\n"
            "    fn open(id: u32) -> Pin<Box<Self>> {\n"
            "        let raw = Box::new(Self { id, _pin: PhantomPinned });\n"
            "        Pin::new(raw)\n"
            "    }\n"
            "    fn id(&self) -> u32 { self.id }\n"
            "}\n"
            "fn main() { let s = Session::open(42); assert_eq!(s.id(), 42); }\n"
        ),
        "_oracle_gold": (
            "use std::marker::PhantomPinned;\n"
            "use std::pin::Pin;\n"
            "struct Session { id: u32, _pin: PhantomPinned }\n"
            "impl Session {\n"
            "    fn open(id: u32) -> Pin<Box<Self>> {\n"
            "        Box::pin(Self { id, _pin: PhantomPinned })\n"
            "    }\n"
            "    fn id(&self) -> u32 { self.id }\n"
            "}\n"
            "fn main() { let s = Session::open(42); assert_eq!(s.id(), 42); }\n"
        ),
    },
    {
        "id": "so_c1_02_mem_take_strict",
        "cycle": "C1",
        "family": "mem_take_struct_field",
        "buggy": (
            "struct Mailer { draft: String, sent: usize }\n"
            "impl Mailer {\n"
            "    fn flush(&mut self) -> String {\n"
            "        self.sent += 1;\n"
            "        self.draft\n"
            "    }\n"
            "}\n"
            "fn main() { let mut m = Mailer { draft: String::from(\"hello\"), sent: 0 }; assert_eq!(m.flush(), \"hello\"); assert!(m.draft.is_empty()); assert_eq!(m.sent, 1); }\n"
        ),
        "_oracle_gold": (
            "struct Mailer { draft: String, sent: usize }\n"
            "impl Mailer {\n"
            "    fn flush(&mut self) -> String {\n"
            "        self.sent += 1;\n"
            "        std::mem::take(&mut self.draft)\n"
            "    }\n"
            "}\n"
            "fn main() { let mut m = Mailer { draft: String::from(\"hello\"), sent: 0 }; assert_eq!(m.flush(), \"hello\"); assert!(m.draft.is_empty()); assert_eq!(m.sent, 1); }\n"
        ),
    },
    {
        "id": "so_c1_03_as_deref_impl",
        "cycle": "C1",
        "family": "option_as_deref",
        "buggy": (
            "struct Endpoint { host: Option<String>, port: u16 }\n"
            "impl Endpoint {\n"
            "    fn host_or<'a>(&'a self, fallback: &'a str) -> &'a str {\n"
            "        let h: Option<&str> = self.host;\n"
            "        h.unwrap_or(fallback)\n"
            "    }\n"
            "}\n"
            "fn main() { let e = Endpoint { host: Some(String::from(\"db\")), port: 5432 }; assert_eq!(e.host_or(\"local\"), \"db\"); assert_eq!(e.port, 5432); }\n"
        ),
        "_oracle_gold": (
            "struct Endpoint { host: Option<String>, port: u16 }\n"
            "impl Endpoint {\n"
            "    fn host_or<'a>(&'a self, fallback: &'a str) -> &'a str {\n"
            "        let h: Option<&str> = self.host.as_deref();\n"
            "        h.unwrap_or(fallback)\n"
            "    }\n"
            "}\n"
            "fn main() { let e = Endpoint { host: Some(String::from(\"db\")), port: 5432 }; assert_eq!(e.host_or(\"local\"), \"db\"); assert_eq!(e.port, 5432); }\n"
        ),
    },
    {
        "id": "so_c1_04_phantom_impl",
        "cycle": "C1",
        "family": "phantom_data_unused",
        "buggy": (
            "use std::marker::PhantomData;\n"
            "struct Reading<Unit> {\n"
            "    raw: i32,\n"
            "    mult: i32,\n"
            "}\n"
            "impl<Unit> Reading<Unit> {\n"
            "    fn new(raw: i32, mult: i32) -> Self { Self { raw, mult } }\n"
            "    fn value(&self) -> i32 { self.raw * self.mult }\n"
            "}\n"
            "fn main() { let r: Reading<u8> = Reading::new(6, 7); assert_eq!(r.value(), 42); }\n"
        ),
        "_oracle_gold": (
            "use std::marker::PhantomData;\n"
            "struct Reading<Unit> {\n"
            "    raw: i32,\n"
            "    mult: i32,\n"
            "    _unit: PhantomData<Unit>,\n"
            "}\n"
            "impl<Unit> Reading<Unit> {\n"
            "    fn new(raw: i32, mult: i32) -> Self { Self { raw, mult, _unit: PhantomData } }\n"
            "    fn value(&self) -> i32 { self.raw * self.mult }\n"
            "}\n"
            "fn main() { let r: Reading<u8> = Reading::new(6, 7); assert_eq!(r.value(), 42); }\n"
        ),
    },
    {
        "id": "so_c1_05_dyn_sized_loop",
        "cycle": "C1",
        "family": "dyn_trait_sized_bound",
        "buggy": (
            "trait Scorer {\n"
            "    fn score(&self, x: i32) -> i32;\n"
            "    fn blank() -> Self;\n"
            "}\n"
            "struct Offset(i32);\n"
            "impl Scorer for Offset {\n"
            "    fn score(&self, x: i32) -> i32 { x + self.0 }\n"
            "    fn blank() -> Self { Offset(0) }\n"
            "}\n"
            "fn total_score(items: &[&dyn Scorer], base: i32) -> i32 {\n"
            "    let mut acc = 0;\n"
            "    for it in items { acc += it.score(base); }\n"
            "    acc\n"
            "}\n"
            "fn main() { let a = Offset(2); let b = Offset(5); assert_eq!(total_score(&[&a, &b], 10), 27); }\n"
        ),
        "_oracle_gold": (
            "trait Scorer {\n"
            "    fn score(&self, x: i32) -> i32;\n"
            "    fn blank() -> Self where Self: Sized;\n"
            "}\n"
            "struct Offset(i32);\n"
            "impl Scorer for Offset {\n"
            "    fn score(&self, x: i32) -> i32 { x + self.0 }\n"
            "    fn blank() -> Self { Offset(0) }\n"
            "}\n"
            "fn total_score(items: &[&dyn Scorer], base: i32) -> i32 {\n"
            "    let mut acc = 0;\n"
            "    for it in items { acc += it.score(base); }\n"
            "    acc\n"
            "}\n"
            "fn main() { let a = Offset(2); let b = Offset(5); assert_eq!(total_score(&[&a, &b], 10), 27); }\n"
        ),
    },
    {
        "id": "so_c1_06_slice_from_ref_clamp",
        "cycle": "C1",
        "family": "slice_from_ref_single",
        "buggy": (
            "fn max_elem(xs: &[i32]) -> i32 { xs.iter().copied().max().unwrap_or(0) }\n"
            "fn capped_single(val: &i32, cap: i32) -> i32 {\n"
            "    let m = max_elem(val);\n"
            "    if m > cap { cap } else { m }\n"
            "}\n"
            "fn main() { assert_eq!(capped_single(&15, 10), 10); assert_eq!(capped_single(&4, 10), 4); }\n"
        ),
        "_oracle_gold": (
            "fn max_elem(xs: &[i32]) -> i32 { xs.iter().copied().max().unwrap_or(0) }\n"
            "fn capped_single(val: &i32, cap: i32) -> i32 {\n"
            "    let m = max_elem(std::slice::from_ref(val));\n"
            "    if m > cap { cap } else { m }\n"
            "}\n"
            "fn main() { assert_eq!(capped_single(&15, 10), 10); assert_eq!(capped_single(&4, 10), 4); }\n"
        ),
    },
    {
        "id": "so_c1_07_split_at_mut_swap",
        "cycle": "C1",
        "family": "split_at_mut_slice",
        "buggy": (
            "fn swap_halves_head(buf: &mut [i32], mid: usize) {\n"
            "    let left = &mut buf[0];\n"
            "    let right = &mut buf[mid];\n"
            "    std::mem::swap(left, right);\n"
            "}\n"
            "fn main() { let mut a = [1, 2, 9, 4]; swap_halves_head(&mut a, 2); assert_eq!(a, [9, 2, 1, 4]); }\n"
        ),
        "_oracle_gold": (
            "fn swap_halves_head(buf: &mut [i32], mid: usize) {\n"
            "    let (lo, hi) = buf.split_at_mut(mid);\n"
            "    std::mem::swap(&mut lo[0], &mut hi[0]);\n"
            "}\n"
            "fn main() { let mut a = [1, 2, 9, 4]; swap_halves_head(&mut a, 2); assert_eq!(a, [9, 2, 1, 4]); }\n"
        ),
    },
    {
        "id": "so_c1_08_btree_ord_struct",
        "cycle": "C1",
        "family": "btreemap_ord_derive",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct JobRank { tier: u8, id: u16 }\n"
            "fn highest_label(pairs: &[(u8, u16, &'static str)]) -> &'static str {\n"
            "    let mut tbl = BTreeMap::new();\n"
            "    for &(tier, id, lbl) in pairs {\n"
            "        tbl.insert(JobRank { tier, id }, lbl);\n"
            "    }\n"
            "    *tbl.values().next_back().unwrap()\n"
            "}\n"
            "fn main() { assert_eq!(highest_label(&[(1, 9, \"lo\"), (2, 1, \"hi\")]), \"hi\"); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct JobRank { tier: u8, id: u16 }\n"
            "fn highest_label(pairs: &[(u8, u16, &'static str)]) -> &'static str {\n"
            "    let mut tbl = BTreeMap::new();\n"
            "    for &(tier, id, lbl) in pairs {\n"
            "        tbl.insert(JobRank { tier, id }, lbl);\n"
            "    }\n"
            "    *tbl.values().next_back().unwrap()\n"
            "}\n"
            "fn main() { assert_eq!(highest_label(&[(1, 9, \"lo\"), (2, 1, \"hi\")]), \"hi\"); }\n"
        ),
    },
    {
        "id": "so_c1_09_boxed_slice_loop",
        "cycle": "C1",
        "family": "vec_into_boxed_slice",
        "buggy": (
            "fn keep_positive_scaled(xs: &[i32], factor: i32) -> Box<[i32]> {\n"
            "    let mut out = Vec::new();\n"
            "    for &x in xs {\n"
            "        if x > 0 { out.push(x * factor); }\n"
            "    }\n"
            "    out\n"
            "}\n"
            "fn main() { assert_eq!(&*keep_positive_scaled(&[-3, 2, 0, 5], 3), &[6, 15]); }\n"
        ),
        "_oracle_gold": (
            "fn keep_positive_scaled(xs: &[i32], factor: i32) -> Box<[i32]> {\n"
            "    let mut out = Vec::new();\n"
            "    for &x in xs {\n"
            "        if x > 0 { out.push(x * factor); }\n"
            "    }\n"
            "    out.into_boxed_slice()\n"
            "}\n"
            "fn main() { assert_eq!(&*keep_positive_scaled(&[-3, 2, 0, 5], 3), &[6, 15]); }\n"
        ),
    },
    {
        "id": "so_c1_10_entry_deref_loop",
        "cycle": "C1",
        "family": "hashmap_entry_deref",
        "buggy": (
            "use std::collections::HashMap;\n"
            "fn count_letters(word: &str) -> HashMap<char, usize> {\n"
            "    let mut hist = HashMap::new();\n"
            "    for ch in word.chars() {\n"
            "        hist.entry(ch).or_insert(0) += 1;\n"
            "    }\n"
            "    hist\n"
            "}\n"
            "fn main() { let h = count_letters(\"abca\"); assert_eq!(h[&'a'], 2); assert_eq!(h[&'b'], 1); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "fn count_letters(word: &str) -> HashMap<char, usize> {\n"
            "    let mut hist = HashMap::new();\n"
            "    for ch in word.chars() {\n"
            "        *hist.entry(ch).or_insert(0) += 1;\n"
            "    }\n"
            "    hist\n"
            "}\n"
            "fn main() { let h = count_letters(\"abca\"); assert_eq!(h[&'a'], 2); assert_eq!(h[&'b'], 1); }\n"
        ),
    },
    # --- 8 Cycle-2 Families in Brand-New Multi-Line Struct/Impl/Loop Contexts ---
    {
        "id": "so_c2_01_arc_thread_impl",
        "cycle": "C2",
        "family": "arc_thread_clone",
        "buggy": (
            "use std::sync::Arc;\n"
            "struct Batch { items: Arc<Vec<i32>>, bonus: i32 }\n"
            "impl Batch {\n"
            "    fn run_sum(self) -> i32 {\n"
            "        let h = std::thread::spawn(move || self.items.iter().filter(|x| **x > 0).sum::<i32>());\n"
            "        h.join().unwrap() + self.items.len() as i32 + self.bonus\n"
            "    }\n"
            "}\n"
            "fn main() { let b = Batch { items: Arc::new(vec![-1, 5, 7]), bonus: 2 }; assert_eq!(b.run_sum(), 17); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Arc;\n"
            "struct Batch { items: Arc<Vec<i32>>, bonus: i32 }\n"
            "impl Batch {\n"
            "    fn run_sum(self) -> i32 {\n"
            "        let shared = Arc::clone(&self.items);\n"
            "        let h = std::thread::spawn(move || shared.iter().filter(|x| **x > 0).sum::<i32>());\n"
            "        h.join().unwrap() + self.items.len() as i32 + self.bonus\n"
            "    }\n"
            "}\n"
            "fn main() { let b = Batch { items: Arc::new(vec![-1, 5, 7]), bonus: 2 }; assert_eq!(b.run_sum(), 17); }\n"
        ),
    },
    {
        "id": "so_c2_02_refcell_impl_loop",
        "cycle": "C2",
        "family": "refcell_borrow_mut",
        "buggy": (
            "use std::cell::RefCell;\n"
            "struct Ledger { entries: RefCell<Vec<i32>> }\n"
            "impl Ledger {\n"
            "    fn push_nonzero(&self, xs: &[i32]) {\n"
            "        for &x in xs {\n"
            "            if x != 0 { self.entries.push(x); }\n"
            "        }\n"
            "    }\n"
            "    fn sum(&self) -> i32 { self.entries.borrow().iter().sum() }\n"
            "}\n"
            "fn main() { let l = Ledger { entries: RefCell::new(Vec::new()) }; l.push_nonzero(&[0, 4, -1, 0, 6]); assert_eq!(l.sum(), 9); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "struct Ledger { entries: RefCell<Vec<i32>> }\n"
            "impl Ledger {\n"
            "    fn push_nonzero(&self, xs: &[i32]) {\n"
            "        for &x in xs {\n"
            "            if x != 0 { self.entries.borrow_mut().push(x); }\n"
            "        }\n"
            "    }\n"
            "    fn sum(&self) -> i32 { self.entries.borrow().iter().sum() }\n"
            "}\n"
            "fn main() { let l = Ledger { entries: RefCell::new(Vec::new()) }; l.push_nonzero(&[0, 4, -1, 0, 6]); assert_eq!(l.sum(), 9); }\n"
        ),
    },
    {
        "id": "so_c2_03_iter_copied_impl",
        "cycle": "C2",
        "family": "iter_copied_collect",
        "buggy": (
            "struct Series { data: Vec<i32> }\n"
            "impl Series {\n"
            "    fn above_sorted(&self, lo: i32) -> Vec<i32> {\n"
            "        let mut res: Vec<i32> = self.data.iter().filter(|n| **n >= lo).collect();\n"
            "        res.sort();\n"
            "        res\n"
            "    }\n"
            "}\n"
            "fn main() { let s = Series { data: vec![9, 2, 7, 1] }; assert_eq!(s.above_sorted(5), vec![7, 9]); }\n"
        ),
        "_oracle_gold": (
            "struct Series { data: Vec<i32> }\n"
            "impl Series {\n"
            "    fn above_sorted(&self, lo: i32) -> Vec<i32> {\n"
            "        let mut res: Vec<i32> = self.data.iter().copied().filter(|n| *n >= lo).collect();\n"
            "        res.sort();\n"
            "        res\n"
            "    }\n"
            "}\n"
            "fn main() { let s = Series { data: vec![9, 2, 7, 1] }; assert_eq!(s.above_sorted(5), vec![7, 9]); }\n"
        ),
    },
    {
        "id": "so_c2_04_oncelock_impl",
        "cycle": "C2",
        "family": "oncelock_get_or_init",
        "buggy": (
            "use std::sync::OnceLock;\n"
            "struct LazyMul { cell: OnceLock<i32>, factor: i32 }\n"
            "impl LazyMul {\n"
            "    fn get_scaled(&self, base: i32) -> i32 {\n"
            "        *self.cell = base * self.factor;\n"
            "        *self.cell.get().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let lm = LazyMul { cell: OnceLock::new(), factor: 3 }; assert_eq!(lm.get_scaled(5), 15); assert_eq!(lm.get_scaled(99), 15); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::OnceLock;\n"
            "struct LazyMul { cell: OnceLock<i32>, factor: i32 }\n"
            "impl LazyMul {\n"
            "    fn get_scaled(&self, base: i32) -> i32 {\n"
            "        *self.cell.get_or_init(|| base * self.factor)\n"
            "    }\n"
            "}\n"
            "fn main() { let lm = LazyMul { cell: OnceLock::new(), factor: 3 }; assert_eq!(lm.get_scaled(5), 15); assert_eq!(lm.get_scaled(99), 15); }\n"
        ),
    },
    {
        "id": "so_c2_05_cow_impl_branch",
        "cycle": "C2",
        "family": "cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "struct Labeler { fallback: &'static str }\n"
            "impl Labeler {\n"
            "    fn finalize(&self, raw: Cow<'_, str>) -> String {\n"
            "        if raw.is_empty() {\n"
            "            String::from(self.fallback)\n"
            "        } else {\n"
            "            raw\n"
            "        }\n"
            "    }\n"
            "}\n"
            "fn main() { let lb = Labeler { fallback: \"none\" }; assert_eq!(lb.finalize(Cow::Borrowed(\"\")), \"none\"); assert_eq!(lb.finalize(Cow::Borrowed(\"ok\")), \"ok\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "struct Labeler { fallback: &'static str }\n"
            "impl Labeler {\n"
            "    fn finalize(&self, raw: Cow<'_, str>) -> String {\n"
            "        if raw.is_empty() {\n"
            "            String::from(self.fallback)\n"
            "        } else {\n"
            "            raw.into_owned()\n"
            "        }\n"
            "    }\n"
            "}\n"
            "fn main() { let lb = Labeler { fallback: \"none\" }; assert_eq!(lb.finalize(Cow::Borrowed(\"\")), \"none\"); assert_eq!(lb.finalize(Cow::Borrowed(\"ok\")), \"ok\"); }\n"
        ),
    },
    {
        "id": "so_c2_06_mutex_impl_loop",
        "cycle": "C2",
        "family": "mutex_lock_guard",
        "buggy": (
            "use std::sync::Mutex;\n"
            "struct Accumulator { total: Mutex<i32> }\n"
            "impl Accumulator {\n"
            "    fn add_positive(&self, xs: &[i32]) {\n"
            "        for &x in xs {\n"
            "            if x > 0 { *self.total += x; }\n"
            "        }\n"
            "    }\n"
            "    fn value(&self) -> i32 { *self.total.lock().unwrap() }\n"
            "}\n"
            "fn main() { let a = Accumulator { total: Mutex::new(1) }; a.add_positive(&[-5, 4, 3]); assert_eq!(a.value(), 8); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Mutex;\n"
            "struct Accumulator { total: Mutex<i32> }\n"
            "impl Accumulator {\n"
            "    fn add_positive(&self, xs: &[i32]) {\n"
            "        for &x in xs {\n"
            "            if x > 0 { *self.total.lock().unwrap() += x; }\n"
            "        }\n"
            "    }\n"
            "    fn value(&self) -> i32 { *self.total.lock().unwrap() }\n"
            "}\n"
            "fn main() { let a = Accumulator { total: Mutex::new(1) }; a.add_positive(&[-5, 4, 3]); assert_eq!(a.value(), 8); }\n"
        ),
    },
    {
        "id": "so_c2_07_rc_struct_pair",
        "cycle": "C2",
        "family": "rc_clone_share",
        "buggy": (
            "use std::rc::Rc;\n"
            "struct NodePair { left: Rc<String>, right: Rc<String> }\n"
            "fn wrap_pair(label: Rc<String>, prefix: &str) -> (NodePair, usize) {\n"
            "    let plen = prefix.len();\n"
            "    let a = label;\n"
            "    let b = label;\n"
            "    (NodePair { left: a, right: b }, plen)\n"
            "}\n"
            "fn main() { let r = Rc::new(String::from(\"root\")); let (np, n) = wrap_pair(Rc::clone(&r), \"ab\"); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*np.left, *np.right); assert_eq!(n, 2); }\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "struct NodePair { left: Rc<String>, right: Rc<String> }\n"
            "fn wrap_pair(label: Rc<String>, prefix: &str) -> (NodePair, usize) {\n"
            "    let plen = prefix.len();\n"
            "    let a = Rc::clone(&label);\n"
            "    let b = label;\n"
            "    (NodePair { left: a, right: b }, plen)\n"
            "}\n"
            "fn main() { let r = Rc::new(String::from(\"root\")); let (np, n) = wrap_pair(Rc::clone(&r), \"ab\"); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*np.left, *np.right); assert_eq!(n, 2); }\n"
        ),
    },
    {
        "id": "so_c2_08_mem_replace_enum_impl",
        "cycle": "C2",
        "family": "mem_replace_nondefault",
        "buggy": (
            "enum Mode { Idle, Busy(i32) }\n"
            "struct Machine { cur: Mode, steps: usize }\n"
            "impl Machine {\n"
            "    fn switch(&mut self, next: Mode) -> Mode {\n"
            "        self.steps += 1;\n"
            "        let prev = self.cur;\n"
            "        self.cur = next;\n"
            "        prev\n"
            "    }\n"
            "}\n"
            "fn main() { let mut m = Machine { cur: Mode::Busy(3), steps: 0 }; let old = m.switch(Mode::Idle); assert_eq!(m.steps, 1); assert!(matches!(old, Mode::Busy(3))); assert!(matches!(m.cur, Mode::Idle)); }\n"
        ),
        "_oracle_gold": (
            "enum Mode { Idle, Busy(i32) }\n"
            "struct Machine { cur: Mode, steps: usize }\n"
            "impl Machine {\n"
            "    fn switch(&mut self, next: Mode) -> Mode {\n"
            "        self.steps += 1;\n"
            "        std::mem::replace(&mut self.cur, next)\n"
            "    }\n"
            "}\n"
            "fn main() { let mut m = Machine { cur: Mode::Busy(3), steps: 0 }; let old = m.switch(Mode::Idle); assert_eq!(m.steps, 1); assert!(matches!(old, Mode::Busy(3))); assert!(matches!(m.cur, Mode::Idle)); }\n"
        ),
    },
]

# Part B: 6 Brand-New UNTRAINED Error Families (NEVER in Cycle 1 or Cycle 2 — reported strictly separately!)
RAW_STRUCTURAL_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "so_u_01_rwlock_write",
        "cycle": "UNTRAINED",
        "family": "rwlock_write_guard",
        "buggy": (
            "use std::sync::RwLock;\n"
            "struct Gauge { cur: RwLock<i32> }\n"
            "impl Gauge {\n"
            "    fn add(&self, delta: i32) {\n"
            "        *self.cur += delta;\n"
            "    }\n"
            "    fn read(&self) -> i32 { *self.cur.read().unwrap() }\n"
            "}\n"
            "fn main() { let g = Gauge { cur: RwLock::new(4) }; g.add(6); assert_eq!(g.read(), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::RwLock;\n"
            "struct Gauge { cur: RwLock<i32> }\n"
            "impl Gauge {\n"
            "    fn add(&self, delta: i32) {\n"
            "        *self.cur.write().unwrap() += delta;\n"
            "    }\n"
            "    fn read(&self) -> i32 { *self.cur.read().unwrap() }\n"
            "}\n"
            "fn main() { let g = Gauge { cur: RwLock::new(4) }; g.add(6); assert_eq!(g.read(), 10); }\n"
        ),
    },
    {
        "id": "so_u_02_option_take_noncopy",
        "cycle": "UNTRAINED",
        "family": "option_take_noncopy",
        "buggy": (
            "struct Secret(i32);\n"
            "struct Vault { item: Option<Secret> }\n"
            "impl Vault {\n"
            "    fn extract(&mut self) -> Option<Secret> {\n"
            "        self.item\n"
            "    }\n"
            "}\n"
            "fn main() { let mut v = Vault { item: Some(Secret(9)) }; assert_eq!(v.extract().unwrap().0, 9); assert!(v.item.is_none()); }\n"
        ),
        "_oracle_gold": (
            "struct Secret(i32);\n"
            "struct Vault { item: Option<Secret> }\n"
            "impl Vault {\n"
            "    fn extract(&mut self) -> Option<Secret> {\n"
            "        self.item.take()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut v = Vault { item: Some(Secret(9)) }; assert_eq!(v.extract().unwrap().0, 9); assert!(v.item.is_none()); }\n"
        ),
    },
    {
        "id": "so_u_03_hashset_derive",
        "cycle": "UNTRAINED",
        "family": "hashset_eq_hash",
        "buggy": (
            "use std::collections::HashSet;\n"
            "struct Tag(u32);\n"
            "fn unique_count(raw: &[u32]) -> usize {\n"
            "    let mut seen = HashSet::new();\n"
            "    for &v in raw { seen.insert(Tag(v)); }\n"
            "    seen.len()\n"
            "}\n"
            "fn main() { assert_eq!(unique_count(&[1, 2, 1, 3, 2]), 3); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashSet;\n"
            "#[derive(PartialEq, Eq, Hash)]\n"
            "struct Tag(u32);\n"
            "fn unique_count(raw: &[u32]) -> usize {\n"
            "    let mut seen = HashSet::new();\n"
            "    for &v in raw { seen.insert(Tag(v)); }\n"
            "    seen.len()\n"
            "}\n"
            "fn main() { assert_eq!(unique_count(&[1, 2, 1, 3, 2]), 3); }\n"
        ),
    },
    {
        "id": "so_u_04_cell_get_set",
        "cycle": "UNTRAINED",
        "family": "cell_get_set",
        "buggy": (
            "use std::cell::Cell;\n"
            "struct Tally { cur: Cell<i32> }\n"
            "impl Tally {\n"
            "    fn bump(&self, k: i32) {\n"
            "        self.cur += k;\n"
            "    }\n"
            "    fn get(&self) -> i32 { self.cur.get() }\n"
            "}\n"
            "fn main() { let t = Tally { cur: Cell::new(3) }; t.bump(8); assert_eq!(t.get(), 11); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "struct Tally { cur: Cell<i32> }\n"
            "impl Tally {\n"
            "    fn bump(&self, k: i32) {\n"
            "        self.cur.set(self.cur.get() + k);\n"
            "    }\n"
            "    fn get(&self) -> i32 { self.cur.get() }\n"
            "}\n"
            "fn main() { let t = Tally { cur: Cell::new(3) }; t.bump(8); assert_eq!(t.get(), 11); }\n"
        ),
    },
    {
        "id": "so_u_05_option_ok_or",
        "cycle": "UNTRAINED",
        "family": "option_ok_or_result",
        "buggy": (
            "fn first_even(xs: &[i32]) -> Result<i32, &'static str> {\n"
            "    let v = xs.iter().copied().find(|x| x % 2 == 0)?;\n"
            "    Ok(v)\n"
            "}\n"
            "fn main() { assert_eq!(first_even(&[1, 4, 6]), Ok(4)); assert!(first_even(&[1, 3]).is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn first_even(xs: &[i32]) -> Result<i32, &'static str> {\n"
            "    let v = xs.iter().copied().find(|x| x % 2 == 0).ok_or(\"none\")?;\n"
            "    Ok(v)\n"
            "}\n"
            "fn main() { assert_eq!(first_even(&[1, 4, 6]), Ok(4)); assert!(first_even(&[1, 3]).is_err()); }\n"
        ),
    },
    {
        "id": "so_u_06_vec_drain_owned",
        "cycle": "UNTRAINED",
        "family": "vec_drain_owned",
        "buggy": (
            "struct Bag { items: Vec<i32> }\n"
            "impl Bag {\n"
            "    fn drain_sum(&mut self) -> i32 {\n"
            "        let mut s = 0;\n"
            "        for x in self.items { s += x; }\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { let mut b = Bag { items: vec![2, 5, 8] }; assert_eq!(b.drain_sum(), 15); assert!(b.items.is_empty()); }\n"
        ),
        "_oracle_gold": (
            "struct Bag { items: Vec<i32> }\n"
            "impl Bag {\n"
            "    fn drain_sum(&mut self) -> i32 {\n"
            "        let mut s = 0;\n"
            "        for x in self.items.drain(..) { s += x; }\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { let mut b = Bag { items: vec![2, 5, 8] }; assert_eq!(b.drain_sum(), 15); assert!(b.items.is_empty()); }\n"
        ),
    },
]


def verify_zero_skeleton_overlap(
    discover_tasks: List[Dict],
    structural_tasks: List[Dict],
) -> Tuple[int, List[Tuple[str, str]]]:
    """Programmatically verify 0 normalized token-skeleton overlap between DISCOVER and STRUCTURAL_OOD."""
    disc_skels: Dict[str, str] = {normalize_rust_skeleton(t["buggy_src"]): t["id"] for t in discover_tasks}
    overlaps: List[Tuple[str, str]] = []
    for t in structural_tasks:
        sk = normalize_rust_skeleton(t["buggy_src"])
        if sk in disc_skels:
            overlaps.append((t["id"], disc_skels[sk]))
    return len(overlaps), overlaps


def load_verified_structural_ood_splits(tmpdir: Path) -> Dict[str, List[Dict]]:
    """Verify every Structural-OOD task fails buggy & passes gold under dual-bwrap, then strip `_oracle_gold`."""
    raw_splits = {
        "structural_trained": RAW_STRUCTURAL_OOD_TRAINED,
        "structural_untrained": RAW_STRUCTURAL_OOD_UNTRAINED,
    }
    verified: Dict[str, List[Dict]] = {}
    for split_name, items in raw_splits.items():
        out: List[Dict] = []
        for item in items:
            tid = item["id"]
            buggy = item["buggy"]
            gold = item["_oracle_gold"]
            req_asserts = extract_main_asserts(buggy)
            req_main_norm = extract_main_body_norm(buggy)
            req_helpers = extract_required_helper_calls(buggy)
            req_markers = extract_so_type_markers(buggy)

            ok_b, st_b, err_b = compile_and_run_verified(buggy, tmpdir, f"{tid}_bug")
            assert (not ok_b) and st_b == "compile", f"Structural OOD {tid} buggy must fail compile, got {st_b}: {err_b}"
            codes = extract_error_codes(err_b)
            assert codes, f"Structural OOD {tid} has no E0xxx code: {err_b}"

            ok_g, st_g, err_g = compile_and_run_verified(
                gold,
                tmpdir,
                f"{tid}_gold",
                required_asserts=req_asserts,
                required_main_norm=req_main_norm,
                required_helper_calls=req_helpers,
                required_type_markers=req_markers,
            )
            assert ok_g, f"Structural OOD {tid} gold failed dual-bwrap ({st_g}): {err_g}"

            out.append(
                {
                    "id": tid,
                    "cycle": item["cycle"],
                    "family": item["family"],
                    "buggy_src": buggy,
                    "rustc_err": concise_rustc_diag(err_b, max_lines=20),
                    "rustc_full_err": err_b,
                    "error_codes": codes,
                    "required_asserts": req_asserts,
                    "required_main_norm": req_main_norm,
                    "required_helper_calls": req_helpers,
                    "required_type_markers": req_markers,
                }
            )
        verified[split_name] = out
    return verified
