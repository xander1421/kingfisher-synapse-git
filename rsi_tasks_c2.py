"""Brand-New Out-Of-Family Cycle-2 Rust Benchmark (`rsi_tasks_c2.py`) — 10 New Families, 0% Overlap with Cycle 1.

Strictly 3-way split with disjoint struct/fn/var names & values:
  - CYCLE2_DISCOVER_1BUG (10 tasks): 10 brand-new Rust idioms NOT in Cycle 1's 15 families
  - CYCLE2_DISCOVER_2BUG (6 tasks): compositional 2-error tasks over Cycle-2 idioms
  - CYCLE2_GATE_VAL (10 tasks): independent Cycle-2 validation split for external PoM gate
  - CYCLE2_TEST_1BUG (10 tasks) + CYCLE2_TEST_2BUG (6 tasks) = 16 strictly unseen OOD tests

Every task has airtight behavioral assertions (`strong_count`, non-`Clone`/non-`Default` types,
wrapped `VecDeque`, twice-called `OnceLock`, locked `fn main()`). `_oracle_gold` is verified
once at startup under OS-sandboxed `rustc -F unsafe_code` + `bwrap`, then permanently stripped!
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
    extract_required_type_markers,
)


def extract_c2_type_markers(src: str) -> List[str]:
    base = extract_required_type_markers(src)
    for tok in ("Arc<", "RefCell<", "OnceLock<", "Cow<", "Mutex<", "Rc<", "VecDeque<"):
        if tok in src and tok not in base:
            base.append(tok)
    return base


# 10 Brand-New Rust Error Families (ZERO overlap with Cycle 1's 15!)
RAW_C2_DISCOVER_1BUG: List[Dict[str, str]] = [
    {
        "id": "c2_d1_01_arc_thread",
        "family": "arc_thread_clone",
        "buggy": (
            "use std::sync::Arc;\n"
            "fn sum_parallel(nums: Arc<Vec<i32>>) -> i32 {\n"
            "    let h = std::thread::spawn(move || nums.iter().sum::<i32>());\n"
            "    h.join().unwrap() + nums.len() as i32\n"
            "}\n"
            "fn main() { let v = Arc::new(vec![4, 6]); assert_eq!(sum_parallel(v), 12); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Arc;\n"
            "fn sum_parallel(nums: Arc<Vec<i32>>) -> i32 {\n"
            "    let shared = Arc::clone(&nums);\n"
            "    let h = std::thread::spawn(move || shared.iter().sum::<i32>());\n"
            "    h.join().unwrap() + nums.len() as i32\n"
            "}\n"
            "fn main() { let v = Arc::new(vec![4, 6]); assert_eq!(sum_parallel(v), 12); }\n"
        ),
    },
    {
        "id": "c2_d1_02_refcell_mut",
        "family": "refcell_borrow_mut",
        "buggy": (
            "use std::cell::RefCell;\n"
            "fn append_item(bag: &RefCell<Vec<i32>>, v: i32) {\n"
            "    bag.push(v);\n"
            "}\n"
            "fn main() { let b = RefCell::new(vec![1]); append_item(&b, 9); assert_eq!(*b.borrow(), vec![1, 9]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "fn append_item(bag: &RefCell<Vec<i32>>, v: i32) {\n"
            "    bag.borrow_mut().push(v);\n"
            "}\n"
            "fn main() { let b = RefCell::new(vec![1]); append_item(&b, 9); assert_eq!(*b.borrow(), vec![1, 9]); }\n"
        ),
    },
    {
        "id": "c2_d1_03_iter_copied",
        "family": "iter_copied_collect",
        "buggy": (
            "fn positive_vals(xs: &[i32]) -> Vec<i32> {\n"
            "    xs.iter().filter(|x| **x > 0).collect()\n"
            "}\n"
            "fn main() { assert_eq!(positive_vals(&[-2, 5, 0, 8]), vec![5, 8]); }\n"
        ),
        "_oracle_gold": (
            "fn positive_vals(xs: &[i32]) -> Vec<i32> {\n"
            "    xs.iter().copied().filter(|x| *x > 0).collect()\n"
            "}\n"
            "fn main() { assert_eq!(positive_vals(&[-2, 5, 0, 8]), vec![5, 8]); }\n"
        ),
    },
    {
        "id": "c2_d1_04_map_err",
        "family": "result_map_err",
        "buggy": (
            "fn parse_port(raw: &str) -> Result<u16, String> {\n"
            "    let p: u16 = raw.parse()?;\n"
            "    Ok(p)\n"
            "}\n"
            "fn main() { assert_eq!(parse_port(\"8080\"), Ok(8080)); assert!(parse_port(\"bad\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn parse_port(raw: &str) -> Result<u16, String> {\n"
            "    let p: u16 = raw.parse().map_err(|e: std::num::ParseIntError| e.to_string())?;\n"
            "    Ok(p)\n"
            "}\n"
            "fn main() { assert_eq!(parse_port(\"8080\"), Ok(8080)); assert!(parse_port(\"bad\").is_err()); }\n"
        ),
    },
    {
        "id": "c2_d1_05_oncelock",
        "family": "oncelock_get_or_init",
        "buggy": (
            "use std::sync::OnceLock;\n"
            "fn cached_seed(slot: &OnceLock<i32>) -> i32 {\n"
            "    *slot = 77;\n"
            "    *slot.get().unwrap()\n"
            "}\n"
            "fn main() { let s = OnceLock::new(); assert_eq!(cached_seed(&s), 77); assert_eq!(cached_seed(&s), 77); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::OnceLock;\n"
            "fn cached_seed(slot: &OnceLock<i32>) -> i32 {\n"
            "    *slot.get_or_init(|| 77)\n"
            "}\n"
            "fn main() { let s = OnceLock::new(); assert_eq!(cached_seed(&s), 77); assert_eq!(cached_seed(&s), 77); }\n"
        ),
    },
    {
        "id": "c2_d1_06_cow_owned",
        "family": "cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "fn take_text(c: Cow<'_, str>) -> String {\n"
            "    c\n"
            "}\n"
            "fn main() { assert_eq!(take_text(Cow::Borrowed(\"hi\")), \"hi\"); assert_eq!(take_text(Cow::Owned(String::from(\"yo\"))), \"yo\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "fn take_text(c: Cow<'_, str>) -> String {\n"
            "    c.into_owned()\n"
            "}\n"
            "fn main() { assert_eq!(take_text(Cow::Borrowed(\"hi\")), \"hi\"); assert_eq!(take_text(Cow::Owned(String::from(\"yo\"))), \"yo\"); }\n"
        ),
    },
    {
        "id": "c2_d1_07_mutex_lock",
        "family": "mutex_lock_guard",
        "buggy": (
            "use std::sync::Mutex;\n"
            "fn add_counter(cnt: &Mutex<i32>, delta: i32) {\n"
            "    *cnt += delta;\n"
            "}\n"
            "fn main() { let m = Mutex::new(10); add_counter(&m, 5); assert_eq!(*m.lock().unwrap(), 15); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Mutex;\n"
            "fn add_counter(cnt: &Mutex<i32>, delta: i32) {\n"
            "    *cnt.lock().unwrap() += delta;\n"
            "}\n"
            "fn main() { let m = Mutex::new(10); add_counter(&m, 5); assert_eq!(*m.lock().unwrap(), 15); }\n"
        ),
    },
    {
        "id": "c2_d1_08_rc_clone",
        "family": "rc_clone_share",
        "buggy": (
            "use std::rc::Rc;\n"
            "fn pair_handles(tok: Rc<String>) -> (Rc<String>, Rc<String>) {\n"
            "    let a = tok;\n"
            "    let b = tok;\n"
            "    (a, b)\n"
            "}\n"
            "fn main() { let r = Rc::new(String::from(\"k\")); let (x, y) = pair_handles(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*x, *y); }\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "fn pair_handles(tok: Rc<String>) -> (Rc<String>, Rc<String>) {\n"
            "    let a = Rc::clone(&tok);\n"
            "    let b = tok;\n"
            "    (a, b)\n"
            "}\n"
            "fn main() { let r = Rc::new(String::from(\"k\")); let (x, y) = pair_handles(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*x, *y); }\n"
        ),
    },
    {
        "id": "c2_d1_09_vecdeque_contig",
        "family": "vecdeque_make_contiguous",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "fn slice_sum(xs: &[i32]) -> i32 { xs.iter().sum() }\n"
            "fn deque_sum(q: &mut VecDeque<i32>) -> i32 {\n"
            "    slice_sum(q)\n"
            "}\n"
            "fn main() { let mut q = VecDeque::new(); q.push_back(4); q.push_front(2); assert_eq!(deque_sum(&mut q), 6); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "fn slice_sum(xs: &[i32]) -> i32 { xs.iter().sum() }\n"
            "fn deque_sum(q: &mut VecDeque<i32>) -> i32 {\n"
            "    slice_sum(q.make_contiguous())\n"
            "}\n"
            "fn main() { let mut q = VecDeque::new(); q.push_back(4); q.push_front(2); assert_eq!(deque_sum(&mut q), 6); }\n"
        ),
    },
    {
        "id": "c2_d1_10_mem_replace",
        "family": "mem_replace_nondefault",
        "buggy": (
            "struct Token(i32);\n"
            "fn swap_token(slot: &mut Token, fresh: Token) -> Token {\n"
            "    let old = *slot;\n"
            "    *slot = fresh;\n"
            "    old\n"
            "}\n"
            "fn main() { let mut s = Token(10); let prev = swap_token(&mut s, Token(25)); assert_eq!(prev.0, 10); assert_eq!(s.0, 25); }\n"
        ),
        "_oracle_gold": (
            "struct Token(i32);\n"
            "fn swap_token(slot: &mut Token, fresh: Token) -> Token {\n"
            "    std::mem::replace(slot, fresh)\n"
            "}\n"
            "fn main() { let mut s = Token(10); let prev = swap_token(&mut s, Token(25)); assert_eq!(prev.0, 10); assert_eq!(s.0, 25); }\n"
        ),
    },
]

# 6 Compositional 2-Bug Cycle-2 Discovery Tasks
RAW_C2_DISCOVER_2BUG: List[Dict[str, str]] = [
    {
        "id": "c2_d2_01_refcell_copied",
        "family": "refcell_borrow_mut+iter_copied_collect",
        "buggy": (
            "use std::cell::RefCell;\n"
            "fn push_and_evens(log: &RefCell<Vec<i32>>, v: i32) -> Vec<i32> {\n"
            "    log.push(v);\n"
            "    log.borrow().iter().filter(|n| **n % 2 == 0).collect()\n"
            "}\n"
            "fn main() { let r = RefCell::new(vec![2, 3]); assert_eq!(push_and_evens(&r, 4), vec![2, 4]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "fn push_and_evens(log: &RefCell<Vec<i32>>, v: i32) -> Vec<i32> {\n"
            "    log.borrow_mut().push(v);\n"
            "    log.borrow().iter().copied().filter(|n| *n % 2 == 0).collect()\n"
            "}\n"
            "fn main() { let r = RefCell::new(vec![2, 3]); assert_eq!(push_and_evens(&r, 4), vec![2, 4]); }\n"
        ),
    },
    {
        "id": "c2_d2_02_mutex_oncelock",
        "family": "mutex_lock_guard+oncelock_get_or_init",
        "buggy": (
            "use std::sync::{Mutex, OnceLock};\n"
            "fn bump_with_base(m: &Mutex<i32>, base: &OnceLock<i32>) {\n"
            "    *base = 5;\n"
            "    *m += *base.get().unwrap();\n"
            "}\n"
            "fn main() { let m = Mutex::new(1); let b = OnceLock::new(); bump_with_base(&m, &b); bump_with_base(&m, &b); assert_eq!(*m.lock().unwrap(), 11); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::{Mutex, OnceLock};\n"
            "fn bump_with_base(m: &Mutex<i32>, base: &OnceLock<i32>) {\n"
            "    let step = *base.get_or_init(|| 5);\n"
            "    *m.lock().unwrap() += step;\n"
            "}\n"
            "fn main() { let m = Mutex::new(1); let b = OnceLock::new(); bump_with_base(&m, &b); bump_with_base(&m, &b); assert_eq!(*m.lock().unwrap(), 11); }\n"
        ),
    },
    {
        "id": "c2_d2_03_cow_maperr",
        "family": "cow_into_owned+result_map_err",
        "buggy": (
            "use std::borrow::Cow;\n"
            "fn parse_tagged(lbl: Cow<'_, str>, num: &str) -> Result<(String, i32), String> {\n"
            "    let n: i32 = num.parse()?;\n"
            "    let s: String = lbl;\n"
            "    Ok((s, n))\n"
            "}\n"
            "fn main() { assert_eq!(parse_tagged(Cow::Borrowed(\"k\"), \"9\"), Ok((String::from(\"k\"), 9))); assert!(parse_tagged(Cow::Borrowed(\"k\"), \"x\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "fn parse_tagged(lbl: Cow<'_, str>, num: &str) -> Result<(String, i32), String> {\n"
            "    let n: i32 = num.parse().map_err(|e: std::num::ParseIntError| e.to_string())?;\n"
            "    let s: String = lbl.into_owned();\n"
            "    Ok((s, n))\n"
            "}\n"
            "fn main() { assert_eq!(parse_tagged(Cow::Borrowed(\"k\"), \"9\"), Ok((String::from(\"k\"), 9))); assert!(parse_tagged(Cow::Borrowed(\"k\"), \"x\").is_err()); }\n"
        ),
    },
    {
        "id": "c2_d2_04_deque_replace",
        "family": "vecdeque_make_contiguous+mem_replace_nondefault",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "struct Acc(i32);\n"
            "fn sum_buf(b: &[i32]) -> i32 { b.iter().sum() }\n"
            "fn roll(acc: &mut Acc, q: &mut VecDeque<i32>) -> Acc {\n"
            "    let next = Acc(sum_buf(q));\n"
            "    let prev = *acc;\n"
            "    *acc = next;\n"
            "    prev\n"
            "}\n"
            "fn main() { let mut a = Acc(1); let mut q = VecDeque::new(); q.push_back(3); q.push_front(4); let old = roll(&mut a, &mut q); assert_eq!(old.0, 1); assert_eq!(a.0, 7); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "struct Acc(i32);\n"
            "fn sum_buf(b: &[i32]) -> i32 { b.iter().sum() }\n"
            "fn roll(acc: &mut Acc, q: &mut VecDeque<i32>) -> Acc {\n"
            "    let next = Acc(sum_buf(q.make_contiguous()));\n"
            "    std::mem::replace(acc, next)\n"
            "}\n"
            "fn main() { let mut a = Acc(1); let mut q = VecDeque::new(); q.push_back(3); q.push_front(4); let old = roll(&mut a, &mut q); assert_eq!(old.0, 1); assert_eq!(a.0, 7); }\n"
        ),
    },
    {
        "id": "c2_d2_05_arc_mutex",
        "family": "arc_thread_clone+mutex_lock_guard",
        "buggy": (
            "use std::sync::{Arc, Mutex};\n"
            "fn spawn_inc(shared: Arc<Mutex<i32>>) -> i32 {\n"
            "    let h = std::thread::spawn(move || { *shared += 4; });\n"
            "    h.join().unwrap();\n"
            "    *shared.lock().unwrap()\n"
            "}\n"
            "fn main() { let s = Arc::new(Mutex::new(3)); assert_eq!(spawn_inc(s), 7); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::{Arc, Mutex};\n"
            "fn spawn_inc(shared: Arc<Mutex<i32>>) -> i32 {\n"
            "    let c = Arc::clone(&shared);\n"
            "    let h = std::thread::spawn(move || { *c.lock().unwrap() += 4; });\n"
            "    h.join().unwrap();\n"
            "    *shared.lock().unwrap()\n"
            "}\n"
            "fn main() { let s = Arc::new(Mutex::new(3)); assert_eq!(spawn_inc(s), 7); }\n"
        ),
    },
    {
        "id": "c2_d2_06_rc_refcell",
        "family": "rc_clone_share+refcell_borrow_mut",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::rc::Rc;\n"
            "fn share_and_push(node: Rc<RefCell<Vec<i32>>>, x: i32) -> (Rc<RefCell<Vec<i32>>>, Rc<RefCell<Vec<i32>>>) {\n"
            "    node.push(x);\n"
            "    let u = node;\n"
            "    let v = node;\n"
            "    (u, v)\n"
            "}\n"
            "fn main() { let r = Rc::new(RefCell::new(vec![1])); let (a, b) = share_and_push(Rc::clone(&r), 8); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*a.borrow(), vec![1, 8]); assert_eq!(*b.borrow(), vec![1, 8]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::rc::Rc;\n"
            "fn share_and_push(node: Rc<RefCell<Vec<i32>>>, x: i32) -> (Rc<RefCell<Vec<i32>>>, Rc<RefCell<Vec<i32>>>) {\n"
            "    node.borrow_mut().push(x);\n"
            "    let u = Rc::clone(&node);\n"
            "    let v = node;\n"
            "    (u, v)\n"
            "}\n"
            "fn main() { let r = Rc::new(RefCell::new(vec![1])); let (a, b) = share_and_push(Rc::clone(&r), 8); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*a.borrow(), vec![1, 8]); assert_eq!(*b.borrow(), vec![1, 8]); }\n"
        ),
    },
]

# 10 Disjoint Cycle-2 PoM Validation Tasks (NEVER in DISCOVER or TEST!)
RAW_C2_GATE_VAL: List[Dict[str, str]] = [
    {
        "id": "c2_gv_01_arc",
        "family": "arc_thread_clone",
        "buggy": (
            "use std::sync::Arc;\n"
            "fn worker_max(buf: Arc<Vec<i32>>) -> i32 {\n"
            "    let t = std::thread::spawn(move || *buf.iter().max().unwrap());\n"
            "    t.join().unwrap() + buf[0]\n"
            "}\n"
            "fn main() { let a = Arc::new(vec![3, 9, 5]); assert_eq!(worker_max(a), 12); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Arc;\n"
            "fn worker_max(buf: Arc<Vec<i32>>) -> i32 {\n"
            "    let b = Arc::clone(&buf);\n"
            "    let t = std::thread::spawn(move || *b.iter().max().unwrap());\n"
            "    t.join().unwrap() + buf[0]\n"
            "}\n"
            "fn main() { let a = Arc::new(vec![3, 9, 5]); assert_eq!(worker_max(a), 12); }\n"
        ),
    },
    {
        "id": "c2_gv_02_refcell",
        "family": "refcell_borrow_mut",
        "buggy": (
            "use std::cell::RefCell;\n"
            "fn record_val(hist: &RefCell<Vec<u8>>, x: u8) {\n"
            "    hist.push(x);\n"
            "}\n"
            "fn main() { let h = RefCell::new(vec![7u8]); record_val(&h, 3); assert_eq!(*h.borrow(), vec![7, 3]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "fn record_val(hist: &RefCell<Vec<u8>>, x: u8) {\n"
            "    hist.borrow_mut().push(x);\n"
            "}\n"
            "fn main() { let h = RefCell::new(vec![7u8]); record_val(&h, 3); assert_eq!(*h.borrow(), vec![7, 3]); }\n"
        ),
    },
    {
        "id": "c2_gv_03_copied",
        "family": "iter_copied_collect",
        "buggy": (
            "fn big_nums(src: &[i32]) -> Vec<i32> {\n"
            "    src.iter().filter(|n| **n >= 10).collect()\n"
            "}\n"
            "fn main() { assert_eq!(big_nums(&[3, 12, 9, 20]), vec![12, 20]); }\n"
        ),
        "_oracle_gold": (
            "fn big_nums(src: &[i32]) -> Vec<i32> {\n"
            "    src.iter().copied().filter(|n| *n >= 10).collect()\n"
            "}\n"
            "fn main() { assert_eq!(big_nums(&[3, 12, 9, 20]), vec![12, 20]); }\n"
        ),
    },
    {
        "id": "c2_gv_04_maperr",
        "family": "result_map_err",
        "buggy": (
            "fn read_count(txt: &str) -> Result<usize, String> {\n"
            "    let c: usize = txt.parse()?;\n"
            "    Ok(c)\n"
            "}\n"
            "fn main() { assert_eq!(read_count(\"42\"), Ok(42)); assert!(read_count(\"zz\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn read_count(txt: &str) -> Result<usize, String> {\n"
            "    let c: usize = txt.parse().map_err(|e: std::num::ParseIntError| e.to_string())?;\n"
            "    Ok(c)\n"
            "}\n"
            "fn main() { assert_eq!(read_count(\"42\"), Ok(42)); assert!(read_count(\"zz\").is_err()); }\n"
        ),
    },
    {
        "id": "c2_gv_05_oncelock",
        "family": "oncelock_get_or_init",
        "buggy": (
            "use std::sync::OnceLock;\n"
            "fn init_limit(cell: &OnceLock<usize>) -> usize {\n"
            "    *cell = 64;\n"
            "    *cell.get().unwrap()\n"
            "}\n"
            "fn main() { let c = OnceLock::new(); assert_eq!(init_limit(&c), 64); assert_eq!(init_limit(&c), 64); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::OnceLock;\n"
            "fn init_limit(cell: &OnceLock<usize>) -> usize {\n"
            "    *cell.get_or_init(|| 64)\n"
            "}\n"
            "fn main() { let c = OnceLock::new(); assert_eq!(init_limit(&c), 64); assert_eq!(init_limit(&c), 64); }\n"
        ),
    },
    {
        "id": "c2_gv_06_cow",
        "family": "cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "fn materialize(s: Cow<'_, str>) -> String {\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(materialize(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(materialize(Cow::Owned(String::from(\"go\"))), \"go\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "fn materialize(s: Cow<'_, str>) -> String {\n"
            "    s.into_owned()\n"
            "}\n"
            "fn main() { assert_eq!(materialize(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(materialize(Cow::Owned(String::from(\"go\"))), \"go\"); }\n"
        ),
    },
    {
        "id": "c2_gv_07_mutex",
        "family": "mutex_lock_guard",
        "buggy": (
            "use std::sync::Mutex;\n"
            "fn add_score(sc: &Mutex<i32>, pts: i32) {\n"
            "    *sc += pts;\n"
            "}\n"
            "fn main() { let m = Mutex::new(2); add_score(&m, 9); assert_eq!(*m.lock().unwrap(), 11); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Mutex;\n"
            "fn add_score(sc: &Mutex<i32>, pts: i32) {\n"
            "    *sc.lock().unwrap() += pts;\n"
            "}\n"
            "fn main() { let m = Mutex::new(2); add_score(&m, 9); assert_eq!(*m.lock().unwrap(), 11); }\n"
        ),
    },
    {
        "id": "c2_gv_08_deque",
        "family": "vecdeque_make_contiguous",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "fn first_val(sl: &[i32]) -> i32 { sl[0] }\n"
            "fn peek_head(d: &mut VecDeque<i32>) -> i32 {\n"
            "    first_val(d)\n"
            "}\n"
            "fn main() { let mut d = VecDeque::new(); d.push_back(8); d.push_front(3); assert_eq!(peek_head(&mut d), 3); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "fn first_val(sl: &[i32]) -> i32 { sl[0] }\n"
            "fn peek_head(d: &mut VecDeque<i32>) -> i32 {\n"
            "    first_val(d.make_contiguous())\n"
            "}\n"
            "fn main() { let mut d = VecDeque::new(); d.push_back(8); d.push_front(3); assert_eq!(peek_head(&mut d), 3); }\n"
        ),
    },
    {
        "id": "c2_gv_09_replace",
        "family": "mem_replace_nondefault",
        "buggy": (
            "struct Ticket(u32);\n"
            "fn rotate(cur: &mut Ticket, nxt: Ticket) -> Ticket {\n"
            "    let old = *cur;\n"
            "    *cur = nxt;\n"
            "    old\n"
            "}\n"
            "fn main() { let mut t = Ticket(5); let p = rotate(&mut t, Ticket(9)); assert_eq!(p.0, 5); assert_eq!(t.0, 9); }\n"
        ),
        "_oracle_gold": (
            "struct Ticket(u32);\n"
            "fn rotate(cur: &mut Ticket, nxt: Ticket) -> Ticket {\n"
            "    std::mem::replace(cur, nxt)\n"
            "}\n"
            "fn main() { let mut t = Ticket(5); let p = rotate(&mut t, Ticket(9)); assert_eq!(p.0, 5); assert_eq!(t.0, 9); }\n"
        ),
    },
    {
        "id": "c2_gv_10_2bug_mutex_oncelock",
        "family": "mutex_lock_guard+oncelock_get_or_init",
        "buggy": (
            "use std::sync::{Mutex, OnceLock};\n"
            "fn apply_step(cnt: &Mutex<i32>, cfg: &OnceLock<i32>) {\n"
            "    *cfg = 4;\n"
            "    *cnt += *cfg.get().unwrap();\n"
            "}\n"
            "fn main() { let m = Mutex::new(2); let c = OnceLock::new(); apply_step(&m, &c); apply_step(&m, &c); assert_eq!(*m.lock().unwrap(), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::{Mutex, OnceLock};\n"
            "fn apply_step(cnt: &Mutex<i32>, cfg: &OnceLock<i32>) {\n"
            "    let v = *cfg.get_or_init(|| 4);\n"
            "    *cnt.lock().unwrap() += v;\n"
            "}\n"
            "fn main() { let m = Mutex::new(2); let c = OnceLock::new(); apply_step(&m, &c); apply_step(&m, &c); assert_eq!(*m.lock().unwrap(), 10); }\n"
        ),
    },
]

# 16 Strictly Unseen Cycle-2 Held-Out Test Tasks (10 1-bug + 6 2-bug; completely different names/values!)
RAW_C2_TEST_1BUG: List[Dict[str, str]] = [
    {
        "id": "c2_t1_01_arc_thread",
        "family": "arc_thread_clone",
        "buggy": (
            "use std::sync::Arc;\n"
            "fn parallel_prod(vals: Arc<Vec<i32>>) -> i32 {\n"
            "    let j = std::thread::spawn(move || vals.iter().product::<i32>());\n"
            "    j.join().unwrap() + vals[0]\n"
            "}\n"
            "fn main() { let a = Arc::new(vec![2, 3, 4]); assert_eq!(parallel_prod(a), 26); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Arc;\n"
            "fn parallel_prod(vals: Arc<Vec<i32>>) -> i32 {\n"
            "    let v2 = Arc::clone(&vals);\n"
            "    let j = std::thread::spawn(move || v2.iter().product::<i32>());\n"
            "    j.join().unwrap() + vals[0]\n"
            "}\n"
            "fn main() { let a = Arc::new(vec![2, 3, 4]); assert_eq!(parallel_prod(a), 26); }\n"
        ),
    },
    {
        "id": "c2_t1_02_refcell_mut",
        "family": "refcell_borrow_mut",
        "buggy": (
            "use std::cell::RefCell;\n"
            "fn log_code(sink: &RefCell<Vec<i32>>, code: i32) {\n"
            "    sink.push(code);\n"
            "}\n"
            "fn main() { let s = RefCell::new(vec![10]); log_code(&s, 20); assert_eq!(*s.borrow(), vec![10, 20]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "fn log_code(sink: &RefCell<Vec<i32>>, code: i32) {\n"
            "    sink.borrow_mut().push(code);\n"
            "}\n"
            "fn main() { let s = RefCell::new(vec![10]); log_code(&s, 20); assert_eq!(*s.borrow(), vec![10, 20]); }\n"
        ),
    },
    {
        "id": "c2_t1_03_iter_copied",
        "family": "iter_copied_collect",
        "buggy": (
            "fn odd_items(arr: &[i32]) -> Vec<i32> {\n"
            "    arr.iter().filter(|k| **k % 2 != 0).collect()\n"
            "}\n"
            "fn main() { assert_eq!(odd_items(&[4, 7, 2, 9]), vec![7, 9]); }\n"
        ),
        "_oracle_gold": (
            "fn odd_items(arr: &[i32]) -> Vec<i32> {\n"
            "    arr.iter().copied().filter(|k| *k % 2 != 0).collect()\n"
            "}\n"
            "fn main() { assert_eq!(odd_items(&[4, 7, 2, 9]), vec![7, 9]); }\n"
        ),
    },
    {
        "id": "c2_t1_04_map_err",
        "family": "result_map_err",
        "buggy": (
            "fn decode_id(inp: &str) -> Result<u32, String> {\n"
            "    let id: u32 = inp.parse()?;\n"
            "    Ok(id)\n"
            "}\n"
            "fn main() { assert_eq!(decode_id(\"123\"), Ok(123)); assert!(decode_id(\"nope\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn decode_id(inp: &str) -> Result<u32, String> {\n"
            "    let id: u32 = inp.parse().map_err(|e: std::num::ParseIntError| e.to_string())?;\n"
            "    Ok(id)\n"
            "}\n"
            "fn main() { assert_eq!(decode_id(\"123\"), Ok(123)); assert!(decode_id(\"nope\").is_err()); }\n"
        ),
    },
    {
        "id": "c2_t1_05_oncelock",
        "family": "oncelock_get_or_init",
        "buggy": (
            "use std::sync::OnceLock;\n"
            "fn get_magic(box_val: &OnceLock<u32>) -> u32 {\n"
            "    *box_val = 99;\n"
            "    *box_val.get().unwrap()\n"
            "}\n"
            "fn main() { let b = OnceLock::new(); assert_eq!(get_magic(&b), 99); assert_eq!(get_magic(&b), 99); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::OnceLock;\n"
            "fn get_magic(box_val: &OnceLock<u32>) -> u32 {\n"
            "    *box_val.get_or_init(|| 99)\n"
            "}\n"
            "fn main() { let b = OnceLock::new(); assert_eq!(get_magic(&b), 99); assert_eq!(get_magic(&b), 99); }\n"
        ),
    },
    {
        "id": "c2_t1_06_cow_owned",
        "family": "cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "fn own_label(msg: Cow<'_, str>) -> String {\n"
            "    msg\n"
            "}\n"
            "fn main() { assert_eq!(own_label(Cow::Borrowed(\"abc\")), \"abc\"); assert_eq!(own_label(Cow::Owned(String::from(\"xyz\"))), \"xyz\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "fn own_label(msg: Cow<'_, str>) -> String {\n"
            "    msg.into_owned()\n"
            "}\n"
            "fn main() { assert_eq!(own_label(Cow::Borrowed(\"abc\")), \"abc\"); assert_eq!(own_label(Cow::Owned(String::from(\"xyz\"))), \"xyz\"); }\n"
        ),
    },
    {
        "id": "c2_t1_07_mutex_lock",
        "family": "mutex_lock_guard",
        "buggy": (
            "use std::sync::Mutex;\n"
            "fn bump_total(tot: &Mutex<i32>, inc: i32) {\n"
            "    *tot += inc;\n"
            "}\n"
            "fn main() { let t = Mutex::new(20); bump_total(&t, 7); assert_eq!(*t.lock().unwrap(), 27); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Mutex;\n"
            "fn bump_total(tot: &Mutex<i32>, inc: i32) {\n"
            "    *tot.lock().unwrap() += inc;\n"
            "}\n"
            "fn main() { let t = Mutex::new(20); bump_total(&t, 7); assert_eq!(*t.lock().unwrap(), 27); }\n"
        ),
    },
    {
        "id": "c2_t1_08_rc_clone",
        "family": "rc_clone_share",
        "buggy": (
            "use std::rc::Rc;\n"
            "fn dup_ref(name: Rc<String>) -> (Rc<String>, Rc<String>) {\n"
            "    let left = name;\n"
            "    let right = name;\n"
            "    (left, right)\n"
            "}\n"
            "fn main() { let s = Rc::new(String::from(\"node\")); let (p, q) = dup_ref(Rc::clone(&s)); assert_eq!(Rc::strong_count(&s), 3); assert_eq!(*p, *q); }\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "fn dup_ref(name: Rc<String>) -> (Rc<String>, Rc<String>) {\n"
            "    let left = Rc::clone(&name);\n"
            "    let right = name;\n"
            "    (left, right)\n"
            "}\n"
            "fn main() { let s = Rc::new(String::from(\"node\")); let (p, q) = dup_ref(Rc::clone(&s)); assert_eq!(Rc::strong_count(&s), 3); assert_eq!(*p, *q); }\n"
        ),
    },
    {
        "id": "c2_t1_09_vecdeque_contig",
        "family": "vecdeque_make_contiguous",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "fn calc_len(xs: &[i32]) -> usize { xs.len() }\n"
            "fn ring_len(ring: &mut VecDeque<i32>) -> usize {\n"
            "    calc_len(ring)\n"
            "}\n"
            "fn main() { let mut r = VecDeque::new(); r.push_back(1); r.push_front(2); r.push_front(3); assert_eq!(ring_len(&mut r), 3); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "fn calc_len(xs: &[i32]) -> usize { xs.len() }\n"
            "fn ring_len(ring: &mut VecDeque<i32>) -> usize {\n"
            "    calc_len(ring.make_contiguous())\n"
            "}\n"
            "fn main() { let mut r = VecDeque::new(); r.push_back(1); r.push_front(2); r.push_front(3); assert_eq!(ring_len(&mut r), 3); }\n"
        ),
    },
    {
        "id": "c2_t1_10_mem_replace",
        "family": "mem_replace_nondefault",
        "buggy": (
            "struct Lease(u64);\n"
            "fn renew_lease(held: &mut Lease, next: Lease) -> Lease {\n"
            "    let prev = *held;\n"
            "    *held = next;\n"
            "    prev\n"
            "}\n"
            "fn main() { let mut l = Lease(100); let old = renew_lease(&mut l, Lease(200)); assert_eq!(old.0, 100); assert_eq!(l.0, 200); }\n"
        ),
        "_oracle_gold": (
            "struct Lease(u64);\n"
            "fn renew_lease(held: &mut Lease, next: Lease) -> Lease {\n"
            "    std::mem::replace(held, next)\n"
            "}\n"
            "fn main() { let mut l = Lease(100); let old = renew_lease(&mut l, Lease(200)); assert_eq!(old.0, 100); assert_eq!(l.0, 200); }\n"
        ),
    },
]

# 6 Unseen Compositional 2-Bug Cycle-2 Test Tasks (novel pairings not in C2_DISCOVER_2BUG!)
RAW_C2_TEST_2BUG: List[Dict[str, str]] = [
    {
        "id": "c2_t2_01_refcell_cow",
        "family": "refcell_borrow_mut+cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "use std::cell::RefCell;\n"
            "fn store_msg(out: &RefCell<Vec<String>>, m: Cow<'_, str>) {\n"
            "    let owned: String = m;\n"
            "    out.push(owned);\n"
            "}\n"
            "fn main() { let o = RefCell::new(Vec::new()); store_msg(&o, Cow::Borrowed(\"ok\")); assert_eq!(*o.borrow(), vec![String::from(\"ok\")]); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "use std::cell::RefCell;\n"
            "fn store_msg(out: &RefCell<Vec<String>>, m: Cow<'_, str>) {\n"
            "    let owned: String = m.into_owned();\n"
            "    out.borrow_mut().push(owned);\n"
            "}\n"
            "fn main() { let o = RefCell::new(Vec::new()); store_msg(&o, Cow::Borrowed(\"ok\")); assert_eq!(*o.borrow(), vec![String::from(\"ok\")]); }\n"
        ),
    },
    {
        "id": "c2_t2_02_mutex_maperr",
        "family": "mutex_lock_guard+result_map_err",
        "buggy": (
            "use std::sync::Mutex;\n"
            "fn parse_and_add(acc: &Mutex<i32>, s: &str) -> Result<(), String> {\n"
            "    let v: i32 = s.parse()?;\n"
            "    *acc += v;\n"
            "    Ok(())\n"
            "}\n"
            "fn main() { let m = Mutex::new(10); assert!(parse_and_add(&m, \"5\").is_ok()); assert!(parse_and_add(&m, \"no\").is_err()); assert_eq!(*m.lock().unwrap(), 15); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::Mutex;\n"
            "fn parse_and_add(acc: &Mutex<i32>, s: &str) -> Result<(), String> {\n"
            "    let v: i32 = s.parse().map_err(|e: std::num::ParseIntError| e.to_string())?;\n"
            "    *acc.lock().unwrap() += v;\n"
            "    Ok(())\n"
            "}\n"
            "fn main() { let m = Mutex::new(10); assert!(parse_and_add(&m, \"5\").is_ok()); assert!(parse_and_add(&m, \"no\").is_err()); assert_eq!(*m.lock().unwrap(), 15); }\n"
        ),
    },
    {
        "id": "c2_t2_03_deque_copied",
        "family": "vecdeque_make_contiguous+iter_copied_collect",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "fn above_two(sl: &[i32]) -> Vec<i32> { sl.iter().filter(|x| **x > 2).collect() }\n"
            "fn filter_ring(q: &mut VecDeque<i32>) -> Vec<i32> {\n"
            "    above_two(q)\n"
            "}\n"
            "fn main() { let mut q = VecDeque::new(); q.push_back(5); q.push_front(1); q.push_back(4); assert_eq!(filter_ring(&mut q), vec![5, 4]); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "fn above_two(sl: &[i32]) -> Vec<i32> { sl.iter().copied().filter(|x| *x > 2).collect() }\n"
            "fn filter_ring(q: &mut VecDeque<i32>) -> Vec<i32> {\n"
            "    above_two(q.make_contiguous())\n"
            "}\n"
            "fn main() { let mut q = VecDeque::new(); q.push_back(5); q.push_front(1); q.push_back(4); assert_eq!(filter_ring(&mut q), vec![5, 4]); }\n"
        ),
    },
    {
        "id": "c2_t2_04_oncelock_replace",
        "family": "oncelock_get_or_init+mem_replace_nondefault",
        "buggy": (
            "use std::sync::OnceLock;\n"
            "struct Epoch(i32);\n"
            "fn advance(cur: &mut Epoch, step: &OnceLock<i32>) -> Epoch {\n"
            "    *step = 3;\n"
            "    let nxt = Epoch(cur.0 + *step.get().unwrap());\n"
            "    let old = *cur;\n"
            "    *cur = nxt;\n"
            "    old\n"
            "}\n"
            "fn main() { let mut e = Epoch(1); let st = OnceLock::new(); let p1 = advance(&mut e, &st); let p2 = advance(&mut e, &st); assert_eq!(p1.0, 1); assert_eq!(p2.0, 4); assert_eq!(e.0, 7); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::OnceLock;\n"
            "struct Epoch(i32);\n"
            "fn advance(cur: &mut Epoch, step: &OnceLock<i32>) -> Epoch {\n"
            "    let d = *step.get_or_init(|| 3);\n"
            "    let nxt = Epoch(cur.0 + d);\n"
            "    std::mem::replace(cur, nxt)\n"
            "}\n"
            "fn main() { let mut e = Epoch(1); let st = OnceLock::new(); let p1 = advance(&mut e, &st); let p2 = advance(&mut e, &st); assert_eq!(p1.0, 1); assert_eq!(p2.0, 4); assert_eq!(e.0, 7); }\n"
        ),
    },
    {
        "id": "c2_t2_05_arc_oncelock",
        "family": "arc_thread_clone+oncelock_get_or_init",
        "buggy": (
            "use std::sync::{Arc, OnceLock};\n"
            "fn run_init(cell: Arc<OnceLock<i32>>) -> i32 {\n"
            "    let h = std::thread::spawn(move || { *cell = 33; *cell.get().unwrap() });\n"
            "    h.join().unwrap() + *cell.get().unwrap()\n"
            "}\n"
            "fn main() { let c = Arc::new(OnceLock::new()); assert_eq!(run_init(c), 66); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::{Arc, OnceLock};\n"
            "fn run_init(cell: Arc<OnceLock<i32>>) -> i32 {\n"
            "    let c2 = Arc::clone(&cell);\n"
            "    let h = std::thread::spawn(move || *c2.get_or_init(|| 33));\n"
            "    h.join().unwrap() + *cell.get().unwrap()\n"
            "}\n"
            "fn main() { let c = Arc::new(OnceLock::new()); assert_eq!(run_init(c), 66); }\n"
        ),
    },
    {
        "id": "c2_t2_06_rc_cow",
        "family": "rc_clone_share+cow_into_owned",
        "buggy": (
            "use std::borrow::Cow;\n"
            "use std::rc::Rc;\n"
            "fn wrap_pair(raw: Cow<'_, str>) -> (Rc<String>, Rc<String>) {\n"
            "    let owned: String = raw;\n"
            "    let r = Rc::new(owned);\n"
            "    let a = r;\n"
            "    let b = r;\n"
            "    (a, b)\n"
            "}\n"
            "fn main() { let (x, y) = wrap_pair(Cow::Borrowed(\"ok\")); assert_eq!(Rc::strong_count(&x), 2); assert_eq!(*x, *y); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "use std::rc::Rc;\n"
            "fn wrap_pair(raw: Cow<'_, str>) -> (Rc<String>, Rc<String>) {\n"
            "    let owned: String = raw.into_owned();\n"
            "    let r = Rc::new(owned);\n"
            "    let a = Rc::clone(&r);\n"
            "    let b = r;\n"
            "    (a, b)\n"
            "}\n"
            "fn main() { let (x, y) = wrap_pair(Cow::Borrowed(\"ok\")); assert_eq!(Rc::strong_count(&x), 2); assert_eq!(*x, *y); }\n"
        ),
    },
]


def load_verified_c2_splits(tmpdir: Path) -> Dict[str, List[Dict]]:
    """Verify every Cycle-2 task under OS-sandboxed `rustc -F unsafe_code` + `bwrap`, then STRIP `_oracle_gold`."""
    raw_splits = {
        "c2_discover_1bug": RAW_C2_DISCOVER_1BUG,
        "c2_discover_2bug": RAW_C2_DISCOVER_2BUG,
        "c2_gate_val": RAW_C2_GATE_VAL,
        "c2_test_1bug": RAW_C2_TEST_1BUG,
        "c2_test_2bug": RAW_C2_TEST_2BUG,
    }
    clean_splits: Dict[str, List[Dict]] = {}
    for split_name, items in raw_splits.items():
        verified = []
        for t in items:
            asserts = extract_main_asserts(t["buggy"])
            assert asserts, f"{t['id']} has no executable assert in fn main()"
            main_norm = extract_main_body_norm(t["buggy"])
            req_calls = extract_required_helper_calls(t["buggy"])
            req_markers = extract_c2_type_markers(t["buggy"])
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
                f"C2 oracle check failed on {t['id']}: buggy_ok={b_ok}, "
                f"gold_ok={g_ok} ({g_st}: {g_err[:140]})"
            )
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
