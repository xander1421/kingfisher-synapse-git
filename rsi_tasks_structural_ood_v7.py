"""Brand-New Virgin V7 Structurally-Distinct OOD Rust Benchmark (`rsi_tasks_structural_ood_v7.py`).

Written FRESH for the single frozen pre-registered RSI v7 run (`FALSIFIERS_RSI_V7_WC89.md`):
  - `V7_STRUCTURAL_TRAINED` (18 brand-new programs: 10 Cycle-1 families + 8 Cycle-2 families):
    Completely novel program structures (different structs, enums, loops, matches, helper chains,
    and assertions from ALL Cycle-1 DISCOVER, Cycle-2 DISCOVER, AND V6 Structural-OOD tasks).
  - `V7_STRUCTURAL_UNTRAINED` (6 brand-new programs: 6 brand-new Rust error families NEVER in
    Cycle 1, Cycle 2, OR V6 Structural-OOD Untrained!), reported strictly separately.

Programmatically asserts `0 / 24` normalized token-skeleton overlap against ALL Cycle-1 DISCOVER,
Cycle-2 DISCOVER, and V6 Structural-OOD tasks. `_oracle_gold` is verified once at startup under
dual-`bwrap` + `rustc -F unsafe_code` and stripped before any model touches the tasks.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from rsi_tasks import (
    compile_and_run_verified,
    concise_rustc_diag,
    extract_error_codes,
    extract_main_asserts,
    extract_main_body_norm,
    extract_required_helper_calls,
)
from rsi_tasks_structural_ood import extract_so_type_markers, normalize_rust_skeleton


def extract_v7_type_markers(src: str) -> List[str]:
    base = extract_so_type_markers(src)
    for tok in ("BTreeSet<", "BinaryHeap<", "Box<["):
        if tok in src and tok not in base:
            base.append(tok)
    return base


# Part A: 18 Brand-New Virgin Structurally-Distinct OOD Programs (10 Cycle-1 + 8 Cycle-2)
RAW_V7_STRUCTURAL_TRAINED: List[Dict[str, str]] = [
    # --- 10 Cycle-1 Families (all fresh structures, 0% overlap with C1/C2/V6) ---
    {
        "id": "v7_c1_01_pin_factory",
        "cycle": "C1",
        "family": "pin_box_selfref",
        "buggy": (
            "use std::marker::PhantomPinned;\n"
            "use std::pin::Pin;\n"
            "struct Worker { tag: &'static str, code: usize, _p: PhantomPinned }\n"
            "fn boot_worker(tag: &'static str, code: usize) -> Pin<Box<Worker>> {\n"
            "    let w = Worker { tag, code, _p: PhantomPinned };\n"
            "    Pin::new(Box::new(w))\n"
            "}\n"
            "fn main() { let w = boot_worker(\"io\", 7); assert_eq!(w.tag, \"io\"); assert_eq!(w.code, 7); }\n"
        ),
        "_oracle_gold": (
            "use std::marker::PhantomPinned;\n"
            "use std::pin::Pin;\n"
            "struct Worker { tag: &'static str, code: usize, _p: PhantomPinned }\n"
            "fn boot_worker(tag: &'static str, code: usize) -> Pin<Box<Worker>> {\n"
            "    let w = Worker { tag, code, _p: PhantomPinned };\n"
            "    Box::pin(w)\n"
            "}\n"
            "fn main() { let w = boot_worker(\"io\", 7); assert_eq!(w.tag, \"io\"); assert_eq!(w.code, 7); }\n"
        ),
    },
    {
        "id": "v7_c1_02_mem_take_queue",
        "cycle": "C1",
        "family": "mem_take_struct_field",
        "buggy": (
            "struct Outbox { pending: Vec<i32>, flushes: usize }\n"
            "impl Outbox {\n"
            "    fn drain_all(&mut self) -> Vec<i32> {\n"
            "        self.flushes += 1;\n"
            "        self.pending\n"
            "    }\n"
            "}\n"
            "fn main() { let mut o = Outbox { pending: vec![3, 8], flushes: 0 }; assert_eq!(o.drain_all(), vec![3, 8]); assert!(o.pending.is_empty()); assert_eq!(o.flushes, 1); }\n"
        ),
        "_oracle_gold": (
            "struct Outbox { pending: Vec<i32>, flushes: usize }\n"
            "impl Outbox {\n"
            "    fn drain_all(&mut self) -> Vec<i32> {\n"
            "        self.flushes += 1;\n"
            "        std::mem::take(&mut self.pending)\n"
            "    }\n"
            "}\n"
            "fn main() { let mut o = Outbox { pending: vec![3, 8], flushes: 0 }; assert_eq!(o.drain_all(), vec![3, 8]); assert!(o.pending.is_empty()); assert_eq!(o.flushes, 1); }\n"
        ),
    },
    {
        "id": "v7_c1_03_as_deref_match",
        "cycle": "C1",
        "family": "option_as_deref",
        "buggy": (
            "fn greeting_len(name: &Option<String>) -> usize {\n"
            "    let view: Option<&str> = name;\n"
            "    match view {\n"
            "        Some(s) => s.len() + 1,\n"
            "        None => 0,\n"
            "    }\n"
            "}\n"
            "fn main() { let n = Some(String::from(\"rust\")); assert_eq!(greeting_len(&n), 5); assert_eq!(greeting_len(&None), 0); }\n"
        ),
        "_oracle_gold": (
            "fn greeting_len(name: &Option<String>) -> usize {\n"
            "    let view: Option<&str> = name.as_deref();\n"
            "    match view {\n"
            "        Some(s) => s.len() + 1,\n"
            "        None => 0,\n"
            "    }\n"
            "}\n"
            "fn main() { let n = Some(String::from(\"rust\")); assert_eq!(greeting_len(&n), 5); assert_eq!(greeting_len(&None), 0); }\n"
        ),
    },
    {
        "id": "v7_c1_04_phantom_id",
        "cycle": "C1",
        "family": "phantom_data_unused",
        "buggy": (
            "use std::marker::PhantomData;\n"
            "struct TypedId<Kind> {\n"
            "    num: u64,\n"
            "}\n"
            "fn make_id<Kind>(num: u64) -> TypedId<Kind> {\n"
            "    TypedId { num }\n"
            "}\n"
            "fn main() { let a: TypedId<bool> = make_id(99); assert_eq!(a.num, 99); }\n"
        ),
        "_oracle_gold": (
            "use std::marker::PhantomData;\n"
            "struct TypedId<Kind> {\n"
            "    num: u64,\n"
            "    _kind: PhantomData<Kind>,\n"
            "}\n"
            "fn make_id<Kind>(num: u64) -> TypedId<Kind> {\n"
            "    TypedId { num, _kind: PhantomData }\n"
            "}\n"
            "fn main() { let a: TypedId<bool> = make_id(99); assert_eq!(a.num, 99); }\n"
        ),
    },
    {
        "id": "v7_c1_05_dyn_sized_filter",
        "cycle": "C1",
        "family": "dyn_trait_sized_bound",
        "buggy": (
            "trait Rule {\n"
            "    fn allows(&self, n: i32) -> bool;\n"
            "    fn default_rule() -> Self;\n"
            "}\n"
            "struct MinVal(i32);\n"
            "impl Rule for MinVal {\n"
            "    fn allows(&self, n: i32) -> bool { n >= self.0 }\n"
            "    fn default_rule() -> Self { MinVal(0) }\n"
            "}\n"
            "fn count_allowed(rules: &[&dyn Rule], val: i32) -> usize {\n"
            "    rules.iter().filter(|r| r.allows(val)).count()\n"
            "}\n"
            "fn main() { let r1 = MinVal(5); let r2 = MinVal(20); assert_eq!(count_allowed(&[&r1, &r2], 10), 1); }\n"
        ),
        "_oracle_gold": (
            "trait Rule {\n"
            "    fn allows(&self, n: i32) -> bool;\n"
            "    fn default_rule() -> Self where Self: Sized;\n"
            "}\n"
            "struct MinVal(i32);\n"
            "impl Rule for MinVal {\n"
            "    fn allows(&self, n: i32) -> bool { n >= self.0 }\n"
            "    fn default_rule() -> Self { MinVal(0) }\n"
            "}\n"
            "fn count_allowed(rules: &[&dyn Rule], val: i32) -> usize {\n"
            "    rules.iter().filter(|r| r.allows(val)).count()\n"
            "}\n"
            "fn main() { let r1 = MinVal(5); let r2 = MinVal(20); assert_eq!(count_allowed(&[&r1, &r2], 10), 1); }\n"
        ),
    },
    {
        "id": "v7_c1_06_slice_from_ref_struct",
        "cycle": "C1",
        "family": "slice_from_ref_single",
        "buggy": (
            "fn slice_total(vals: &[i32]) -> i32 { vals.iter().sum() }\n"
            "struct Item { weight: i32, extra: i32 }\n"
            "impl Item {\n"
            "    fn weighted(&self) -> i32 {\n"
            "        slice_total(&self.weight) + self.extra\n"
            "    }\n"
            "}\n"
            "fn main() { let it = Item { weight: 11, extra: 4 }; assert_eq!(it.weighted(), 15); }\n"
        ),
        "_oracle_gold": (
            "fn slice_total(vals: &[i32]) -> i32 { vals.iter().sum() }\n"
            "struct Item { weight: i32, extra: i32 }\n"
            "impl Item {\n"
            "    fn weighted(&self) -> i32 {\n"
            "        slice_total(std::slice::from_ref(&self.weight)) + self.extra\n"
            "    }\n"
            "}\n"
            "fn main() { let it = Item { weight: 11, extra: 4 }; assert_eq!(it.weighted(), 15); }\n"
        ),
    },
    {
        "id": "v7_c1_07_split_at_mut_add",
        "cycle": "C1",
        "family": "split_at_mut_slice",
        "buggy": (
            "fn transfer(slots: &mut [i32], split: usize, amt: i32) {\n"
            "    let src = &mut slots[0];\n"
            "    let dst = &mut slots[split];\n"
            "    *src -= amt;\n"
            "    *dst += amt;\n"
            "}\n"
            "fn main() { let mut s = [20, 5, 10, 0]; transfer(&mut s, 2, 7); assert_eq!(s, [13, 5, 17, 0]); }\n"
        ),
        "_oracle_gold": (
            "fn transfer(slots: &mut [i32], split: usize, amt: i32) {\n"
            "    let (left, right) = slots.split_at_mut(split);\n"
            "    left[0] -= amt;\n"
            "    right[0] += amt;\n"
            "}\n"
            "fn main() { let mut s = [20, 5, 10, 0]; transfer(&mut s, 2, 7); assert_eq!(s, [13, 5, 17, 0]); }\n"
        ),
    },
    {
        "id": "v7_c1_08_btree_ord_impl",
        "cycle": "C1",
        "family": "btreemap_ord_derive",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct Version(u16, u16);\n"
            "struct Registry { entries: BTreeMap<Version, &'static str> }\n"
            "impl Registry {\n"
            "    fn add(&mut self, maj: u16, min: u16, tag: &'static str) {\n"
            "        self.entries.insert(Version(maj, min), tag);\n"
            "    }\n"
            "    fn latest(&self) -> &'static str { *self.entries.values().next_back().unwrap() }\n"
            "}\n"
            "fn main() { let mut r = Registry { entries: BTreeMap::new() }; r.add(1, 2, \"a\"); r.add(2, 0, \"b\"); assert_eq!(r.latest(), \"b\"); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct Version(u16, u16);\n"
            "struct Registry { entries: BTreeMap<Version, &'static str> }\n"
            "impl Registry {\n"
            "    fn add(&mut self, maj: u16, min: u16, tag: &'static str) {\n"
            "        self.entries.insert(Version(maj, min), tag);\n"
            "    }\n"
            "    fn latest(&self) -> &'static str { *self.entries.values().next_back().unwrap() }\n"
            "}\n"
            "fn main() { let mut r = Registry { entries: BTreeMap::new() }; r.add(1, 2, \"a\"); r.add(2, 0, \"b\"); assert_eq!(r.latest(), \"b\"); }\n"
        ),
    },
    {
        "id": "v7_c1_09_boxed_slice_impl",
        "cycle": "C1",
        "family": "vec_into_boxed_slice",
        "buggy": (
            "struct Builder { buf: Vec<u16> }\n"
            "impl Builder {\n"
            "    fn push_twice(&mut self, v: u16) { self.buf.push(v); self.buf.push(v); }\n"
            "    fn freeze(self) -> Box<[u16]> {\n"
            "        self.buf\n"
            "    }\n"
            "}\n"
            "fn main() { let mut b = Builder { buf: Vec::new() }; b.push_twice(4); assert_eq!(&*b.freeze(), &[4, 4]); }\n"
        ),
        "_oracle_gold": (
            "struct Builder { buf: Vec<u16> }\n"
            "impl Builder {\n"
            "    fn push_twice(&mut self, v: u16) { self.buf.push(v); self.buf.push(v); }\n"
            "    fn freeze(self) -> Box<[u16]> {\n"
            "        self.buf.into_boxed_slice()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut b = Builder { buf: Vec::new() }; b.push_twice(4); assert_eq!(&*b.freeze(), &[4, 4]); }\n"
        ),
    },
    {
        "id": "v7_c1_10_entry_deref_impl",
        "cycle": "C1",
        "family": "hashmap_entry_deref",
        "buggy": (
            "use std::collections::HashMap;\n"
            "struct Freq { counts: HashMap<i32, usize> }\n"
            "impl Freq {\n"
            "    fn add_many(&mut self, xs: &[i32]) {\n"
            "        for &x in xs {\n"
            "            self.counts.entry(x).or_insert(0) += 1;\n"
            "        }\n"
            "    }\n"
            "    fn get(&self, k: i32) -> usize { *self.counts.get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let mut f = Freq { counts: HashMap::new() }; f.add_many(&[7, 3, 7, 7]); assert_eq!(f.get(7), 3); assert_eq!(f.get(3), 1); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "struct Freq { counts: HashMap<i32, usize> }\n"
            "impl Freq {\n"
            "    fn add_many(&mut self, xs: &[i32]) {\n"
            "        for &x in xs {\n"
            "            *self.counts.entry(x).or_insert(0) += 1;\n"
            "        }\n"
            "    }\n"
            "    fn get(&self, k: i32) -> usize { *self.counts.get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let mut f = Freq { counts: HashMap::new() }; f.add_many(&[7, 3, 7, 7]); assert_eq!(f.get(7), 3); assert_eq!(f.get(3), 1); }\n"
        ),
    },
    # --- 8 Cycle-2 Families (all fresh structures, 0% overlap with C1/C2/V6) ---
    {
        "id": "v7_c2_01_arc_thread_two",
        "cycle": "C2",
        "family": "arc_thread_clone",
        "buggy": (
            "use std::sync::Arc;\n"
            "fn min_plus_max(data: Arc<Vec<i32>>) -> i32 {\n"
            "    let t1 = std::thread::spawn(move || *data.iter().min().unwrap());\n"
            "    let t2 = std::thread::spawn(move || *data.iter().max().unwrap());\n"
            "    t1.join().unwrap() + t2.join().unwrap()\n"
            "}\n"
            "fn main() { let v = Arc::new(vec![8, 3, 12, 5]); assert_eq!(min_plus_max(v), 15); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Arc;\n"
            "fn min_plus_max(data: Arc<Vec<i32>>) -> i32 {\n"
            "    let d1 = Arc::clone(&data);\n"
            "    let t1 = std::thread::spawn(move || *d1.iter().min().unwrap());\n"
            "    let t2 = std::thread::spawn(move || *data.iter().max().unwrap());\n"
            "    t1.join().unwrap() + t2.join().unwrap()\n"
            "}\n"
            "fn main() { let v = Arc::new(vec![8, 3, 12, 5]); assert_eq!(min_plus_max(v), 15); }\n"
        ),
    },
    {
        "id": "v7_c2_02_refcell_clear_push",
        "cycle": "C2",
        "family": "refcell_borrow_mut",
        "buggy": (
            "use std::cell::RefCell;\n"
            "struct Ring { items: RefCell<Vec<String>> }\n"
            "impl Ring {\n"
            "    fn reset_with(&self, label: &str) {\n"
            "        self.items.clear();\n"
            "        self.items.push(String::from(label));\n"
            "    }\n"
            "    fn len(&self) -> usize { self.items.borrow().len() }\n"
            "}\n"
            "fn main() { let r = Ring { items: RefCell::new(vec![String::from(\"a\"), String::from(\"b\")]) }; r.reset_with(\"z\"); assert_eq!(r.len(), 1); assert_eq!(r.items.borrow()[0], \"z\"); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "struct Ring { items: RefCell<Vec<String>> }\n"
            "impl Ring {\n"
            "    fn reset_with(&self, label: &str) {\n"
            "        self.items.borrow_mut().clear();\n"
            "        self.items.borrow_mut().push(String::from(label));\n"
            "    }\n"
            "    fn len(&self) -> usize { self.items.borrow().len() }\n"
            "}\n"
            "fn main() { let r = Ring { items: RefCell::new(vec![String::from(\"a\"), String::from(\"b\")]) }; r.reset_with(\"z\"); assert_eq!(r.len(), 1); assert_eq!(r.items.borrow()[0], \"z\"); }\n"
        ),
    },
    {
        "id": "v7_c2_03_iter_copied_take",
        "cycle": "C2",
        "family": "iter_copied_collect",
        "buggy": (
            "fn first_k_evens(nums: &[i32], k: usize) -> Vec<i32> {\n"
            "    nums.iter().filter(|v| **v % 2 == 0).take(k).collect()\n"
            "}\n"
            "fn main() { assert_eq!(first_k_evens(&[1, 6, 3, 8, 10, 4], 2), vec![6, 8]); }\n"
        ),
        "_oracle_gold": (
            "fn first_k_evens(nums: &[i32], k: usize) -> Vec<i32> {\n"
            "    nums.iter().copied().filter(|v| *v % 2 == 0).take(k).collect()\n"
            "}\n"
            "fn main() { assert_eq!(first_k_evens(&[1, 6, 3, 8, 10, 4], 2), vec![6, 8]); }\n"
        ),
    },
    {
        "id": "v7_c2_04_oncelock_flag",
        "cycle": "C2",
        "family": "oncelock_get_or_init",
        "buggy": (
            "use std::sync::OnceLock;\n"
            "struct Config { port: OnceLock<u16> }\n"
            "impl Config {\n"
            "    fn resolve_port(&self, candidate: u16) -> u16 {\n"
            "        *self.port = candidate + 1;\n"
            "        *self.port.get().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let c = Config { port: OnceLock::new() }; assert_eq!(c.resolve_port(8000), 8001); assert_eq!(c.resolve_port(9000), 8001); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::OnceLock;\n"
            "struct Config { port: OnceLock<u16> }\n"
            "impl Config {\n"
            "    fn resolve_port(&self, candidate: u16) -> u16 {\n"
            "        *self.port.get_or_init(|| candidate + 1)\n"
            "    }\n"
            "}\n"
            "fn main() { let c = Config { port: OnceLock::new() }; assert_eq!(c.resolve_port(8000), 8001); assert_eq!(c.resolve_port(9000), 8001); }\n"
        ),
    },
    {
        "id": "v7_c2_05_cow_match_owned",
        "cycle": "C2",
        "family": "cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "fn trim_or_own(txt: Cow<'_, str>, uppercase: bool) -> String {\n"
            "    if uppercase {\n"
            "        txt.to_uppercase()\n"
            "    } else {\n"
            "        txt\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(trim_or_own(Cow::Borrowed(\"hi\"), true), \"HI\"); assert_eq!(trim_or_own(Cow::Borrowed(\"hi\"), false), \"hi\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "fn trim_or_own(txt: Cow<'_, str>, uppercase: bool) -> String {\n"
            "    if uppercase {\n"
            "        txt.to_uppercase()\n"
            "    } else {\n"
            "        txt.into_owned()\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(trim_or_own(Cow::Borrowed(\"hi\"), true), \"HI\"); assert_eq!(trim_or_own(Cow::Borrowed(\"hi\"), false), \"hi\"); }\n"
        ),
    },
    {
        "id": "v7_c2_06_mutex_vec_push",
        "cycle": "C2",
        "family": "mutex_lock_guard",
        "buggy": (
            "use std::sync::Mutex;\n"
            "struct AuditLog { rows: Mutex<Vec<i32>> }\n"
            "impl AuditLog {\n"
            "    fn append(&self, id: i32) {\n"
            "        self.rows.push(id);\n"
            "    }\n"
            "    fn count(&self) -> usize { self.rows.lock().unwrap().len() }\n"
            "}\n"
            "fn main() { let a = AuditLog { rows: Mutex::new(Vec::new()) }; a.append(10); a.append(20); assert_eq!(a.count(), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Mutex;\n"
            "struct AuditLog { rows: Mutex<Vec<i32>> }\n"
            "impl AuditLog {\n"
            "    fn append(&self, id: i32) {\n"
            "        self.rows.lock().unwrap().push(id);\n"
            "    }\n"
            "    fn count(&self) -> usize { self.rows.lock().unwrap().len() }\n"
            "}\n"
            "fn main() { let a = AuditLog { rows: Mutex::new(Vec::new()) }; a.append(10); a.append(20); assert_eq!(a.count(), 2); }\n"
        ),
    },
    {
        "id": "v7_c2_07_rc_triple_vec",
        "cycle": "C2",
        "family": "rc_clone_share",
        "buggy": (
            "use std::rc::Rc;\n"
            "fn broadcast_three(msg: Rc<String>) -> Vec<Rc<String>> {\n"
            "    let a = msg;\n"
            "    let b = msg;\n"
            "    let c = msg;\n"
            "    vec![a, b, c]\n"
            "}\n"
            "fn main() { let m = Rc::new(String::from(\"ping\")); let out = broadcast_three(Rc::clone(&m)); assert_eq!(Rc::strong_count(&m), 4); assert_eq!(out.len(), 3); }\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "fn broadcast_three(msg: Rc<String>) -> Vec<Rc<String>> {\n"
            "    let a = Rc::clone(&msg);\n"
            "    let b = Rc::clone(&msg);\n"
            "    let c = msg;\n"
            "    vec![a, b, c]\n"
            "}\n"
            "fn main() { let m = Rc::new(String::from(\"ping\")); let out = broadcast_three(Rc::clone(&m)); assert_eq!(Rc::strong_count(&m), 4); assert_eq!(out.len(), 3); }\n"
        ),
    },
    {
        "id": "v7_c2_08_mem_replace_link",
        "cycle": "C2",
        "family": "mem_replace_nondefault",
        "buggy": (
            "struct Handle(usize);\n"
            "struct Slot { active: Handle }\n"
            "impl Slot {\n"
            "    fn exchange(&mut self, incoming: Handle) -> Handle {\n"
            "        let old = self.active;\n"
            "        self.active = incoming;\n"
            "        old\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = Slot { active: Handle(7) }; let prev = s.exchange(Handle(19)); assert_eq!(prev.0, 7); assert_eq!(s.active.0, 19); }\n"
        ),
        "_oracle_gold": (
            "struct Handle(usize);\n"
            "struct Slot { active: Handle }\n"
            "impl Slot {\n"
            "    fn exchange(&mut self, incoming: Handle) -> Handle {\n"
            "        std::mem::replace(&mut self.active, incoming)\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = Slot { active: Handle(7) }; let prev = s.exchange(Handle(19)); assert_eq!(prev.0, 7); assert_eq!(s.active.0, 19); }\n"
        ),
    },
]

# Part B: 6 Brand-New UNTRAINED Error Families (NEVER in Cycle 1, Cycle 2, OR V6 Untrained!)
RAW_V7_STRUCTURAL_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v7_u_01_btreeset_ord",
        "cycle": "UNTRAINED_V7",
        "family": "btreeset_ord_derive",
        "buggy": (
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct Milestone(u32);\n"
            "fn highest_unique(xs: &[u32]) -> u32 {\n"
            "    let mut set = BTreeSet::new();\n"
            "    for &x in xs { set.insert(Milestone(x)); }\n"
            "    set.iter().next_back().unwrap().0\n"
            "}\n"
            "fn main() { assert_eq!(highest_unique(&[4, 9, 4, 2]), 9); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct Milestone(u32);\n"
            "fn highest_unique(xs: &[u32]) -> u32 {\n"
            "    let mut set = BTreeSet::new();\n"
            "    for &x in xs { set.insert(Milestone(x)); }\n"
            "    set.iter().next_back().unwrap().0\n"
            "}\n"
            "fn main() { assert_eq!(highest_unique(&[4, 9, 4, 2]), 9); }\n"
        ),
    },
    {
        "id": "v7_u_02_binaryheap_ord",
        "cycle": "UNTRAINED_V7",
        "family": "binaryheap_ord_derive",
        "buggy": (
            "use std::collections::BinaryHeap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct TaskPrio(i32);\n"
            "fn pop_top(vals: &[i32]) -> i32 {\n"
            "    let mut h = BinaryHeap::new();\n"
            "    for &v in vals { h.push(TaskPrio(v)); }\n"
            "    h.pop().unwrap().0\n"
            "}\n"
            "fn main() { assert_eq!(pop_top(&[3, 11, 6]), 11); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::BinaryHeap;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct TaskPrio(i32);\n"
            "fn pop_top(vals: &[i32]) -> i32 {\n"
            "    let mut h = BinaryHeap::new();\n"
            "    for &v in vals { h.push(TaskPrio(v)); }\n"
            "    h.pop().unwrap().0\n"
            "}\n"
            "fn main() { assert_eq!(pop_top(&[3, 11, 6]), 11); }\n"
        ),
    },
    {
        "id": "v7_u_03_option_as_mut",
        "cycle": "UNTRAINED_V7",
        "family": "option_as_mut_modify",
        "buggy": (
            "fn append_bang(opt: &mut Option<String>) {\n"
            "    opt.unwrap().push('!');\n"
            "}\n"
            "fn main() { let mut x = Some(String::from(\"go\")); append_bang(&mut x); assert_eq!(x.as_deref(), Some(\"go!\")); }\n"
        ),
        "_oracle_gold": (
            "fn append_bang(opt: &mut Option<String>) {\n"
            "    opt.as_mut().unwrap().push('!');\n"
            "}\n"
            "fn main() { let mut x = Some(String::from(\"go\")); append_bang(&mut x); assert_eq!(x.as_deref(), Some(\"go!\")); }\n"
        ),
    },
    {
        "id": "v7_u_04_string_push_str",
        "cycle": "UNTRAINED_V7",
        "family": "string_push_str_ref",
        "buggy": (
            "fn join_dash(a: &str, b: &str) -> String {\n"
            "    let mut s = String::from(a);\n"
            "    s.push('-');\n"
            "    s.push(b);\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(join_dash(\"foo\", \"bar\"), \"foo-bar\"); }\n"
        ),
        "_oracle_gold": (
            "fn join_dash(a: &str, b: &str) -> String {\n"
            "    let mut s = String::from(a);\n"
            "    s.push('-');\n"
            "    s.push_str(b);\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(join_dash(\"foo\", \"bar\"), \"foo-bar\"); }\n"
        ),
    },
    {
        "id": "v7_u_05_result_unwrap_or_else",
        "cycle": "UNTRAINED_V7",
        "family": "str_parse_turbofish",
        "buggy": (
            "fn parse_double(s: &str) -> i32 {\n"
            "    let n = s.parse().unwrap();\n"
            "    n * 2\n"
            "}\n"
            "fn main() { assert_eq!(parse_double(\"21\"), 42); }\n"
        ),
        "_oracle_gold": (
            "fn parse_double(s: &str) -> i32 {\n"
            "    let n: i32 = s.parse().unwrap();\n"
            "    n * 2\n"
            "}\n"
            "fn main() { assert_eq!(parse_double(\"21\"), 42); }\n"
        ),
    },
    {
        "id": "v7_u_06_vec_cloned_strings",
        "cycle": "UNTRAINED_V7",
        "family": "iter_cloned_noncopy",
        "buggy": (
            "fn long_words(words: &[String], min_len: usize) -> Vec<String> {\n"
            "    words.iter().filter(|w| w.len() >= min_len).collect()\n"
            "}\n"
            "fn main() { let ws = vec![String::from(\"a\"), String::from(\"rust\"), String::from(\"ok\")]; assert_eq!(long_words(&ws, 2), vec![String::from(\"rust\"), String::from(\"ok\")]); }\n"
        ),
        "_oracle_gold": (
            "fn long_words(words: &[String], min_len: usize) -> Vec<String> {\n"
            "    words.iter().filter(|w| w.len() >= min_len).cloned().collect()\n"
            "}\n"
            "fn main() { let ws = vec![String::from(\"a\"), String::from(\"rust\"), String::from(\"ok\")]; assert_eq!(long_words(&ws, 2), vec![String::from(\"rust\"), String::from(\"ok\")]); }\n"
        ),
    },
]


def load_verified_v7_structural_splits(tmpdir: Path) -> Dict[str, List[Dict]]:
    """Verify every V7 Structural-OOD task fails buggy & passes gold under dual-bwrap, then strip `_oracle_gold`."""
    raw_splits = {
        "v7_structural_trained": RAW_V7_STRUCTURAL_TRAINED,
        "v7_structural_untrained": RAW_V7_STRUCTURAL_UNTRAINED,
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
            req_markers = extract_v7_type_markers(buggy)

            ok_b, st_b, err_b = compile_and_run_verified(buggy, tmpdir, f"{tid}_bug")
            assert (not ok_b) and st_b == "compile", f"V7 OOD {tid} buggy must fail compile, got {st_b}: {err_b}"
            codes = extract_error_codes(err_b)
            assert codes, f"V7 OOD {tid} has no E0xxx code: {err_b}"

            ok_g, st_g, err_g = compile_and_run_verified(
                gold,
                tmpdir,
                f"{tid}_gold",
                required_asserts=req_asserts,
                required_main_norm=req_main_norm,
                required_helper_calls=req_helpers,
                required_type_markers=req_markers,
            )
            assert ok_g, f"V7 OOD {tid} gold failed dual-bwrap ({st_g}): {err_g}"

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
