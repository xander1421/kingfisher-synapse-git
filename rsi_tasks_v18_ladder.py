"""RSI v18 Vertical Recursive Capability Ladder — Tier 3 (36 3-bug multi-function pipelines), OOD_UNTRAINED (6), KL_CALIB (12), and full verifier.

Every Tier-3 task couples 3 distinct bugs across 3 helper functions in ONE cohesive pipeline:
  - 1 Tier-1 bug (`retain_mut` / `mem::take` non-Clone / `rchunks_mut` odd / `Option::as_deref`)
  - 1 Tier-2 bug (`try_fold` / `BTreeSet::split_off` / `HashSet::take` non-Clone / `slice::split_at_mut`)
  - 1 BRAND-NEW Tier-3-only bug (NEVER seen in Tier 1 or Tier 2!):
      * `T3_I`: `RefCell::borrow_mut` on `Rc<RefCell<...>>`
      * `T3_J`: `std::borrow::Cow::to_mut` in-place copy-on-write mutation
      * `T3_K`: `BTreeMap::entry(...).and_modify(...).or_insert(...)`
      * `T3_L`: Explicit lifetime `<'a, T>` on borrowed-slice helper/struct (NO `Clone` bound!)

Verifies:
  - 106/106 unique normalized AST skeletons, 0/1468 overlap vs V8..V17!
  - Every Tier-2 task emits >= 2 simultaneous `rustc` errors in a single pass!
  - Every Tier-3 task emits >= 3 simultaneous `rustc` errors in a single pass!
  - Every gold passes the frozen two-stage architectural sandbox (`c13e5b4`).
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Set, Tuple

SYNAPSE_ROOT = Path("/home/alex/synapse-git")
if str(SYNAPSE_ROOT) not in sys.path:
    sys.path.insert(0, str(SYNAPSE_ROOT))

from rsi_tasks import (
    compile_and_run_verified,
    concise_rustc_diag,
    extract_error_codes,
    extract_main_asserts,
    extract_main_body_norm,
    extract_required_helper_calls,
)
from rsi_tasks_structural_ood import normalize_rust_skeleton
from rsi_tasks_structural_ood_v7 import extract_v7_type_markers
from rsi_tasks_v9 import load_verified_v9_kl_calib
from rsi_tasks_v18_tiers12 import RAW_V18_TIER1, RAW_V18_TIER2


RAW_V18_TIER3: Dict[str, List[Dict]] = {
    "discover": [
        # --- T3_I (3 discover): T1_A retain_mut + T2_E try_fold + NEW T3_I RefCell::borrow_mut ---
        {
            "id": "v18_t3_i_refcell_pipe_d1",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::{cell::RefCell, rc::Rc};
fn step_prune(xs: &mut Vec<i32>, add: i32) { xs.retain(|v| { *v += add; *v > 0 }); }
fn step_sum(xs: &[i32], cap: i32) -> Result<i32, &'static str> {
    xs.iter().fold(0i32, |a, &v| if a + v > cap { Err("cap") } else { Ok(a + v) })
}
fn rec_tot(log: &Rc<RefCell<Vec<i32>>>, val: i32) { log.borrow().push(val); }
fn main() {
    let log = Rc::new(RefCell::new(vec![]));
    let mut a = vec![-2, 3, 5];
    step_prune(&mut a, 1);
    rec_tot(&log, step_sum(&a, 20).unwrap());
    assert_eq!(step_sum(&a, 5), Err("cap"));
    assert_eq!(*log.borrow(), vec![10]);
}
""",
            "_oracle_gold": """use std::{cell::RefCell, rc::Rc};
fn step_prune(xs: &mut Vec<i32>, add: i32) { xs.retain_mut(|v| { *v += add; *v > 0 }); }
fn step_sum(xs: &[i32], cap: i32) -> Result<i32, &'static str> {
    xs.iter().try_fold(0i32, |a, &v| if a + v > cap { Err("cap") } else { Ok(a + v) })
}
fn rec_tot(log: &Rc<RefCell<Vec<i32>>>, val: i32) { log.borrow_mut().push(val); }
fn main() {
    let log = Rc::new(RefCell::new(vec![]));
    let mut a = vec![-2, 3, 5];
    step_prune(&mut a, 1);
    rec_tot(&log, step_sum(&a, 20).unwrap());
    assert_eq!(step_sum(&a, 5), Err("cap"));
    assert_eq!(*log.borrow(), vec![10]);
}
""",
        },
        {
            "id": "v18_t3_i_refcell_pipe_d2",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn shift_keep(nums: &mut Vec<i32>, d: i32) {
    nums.retain(|n| { *n -= d; *n >= 2 });
}
fn checked_mul_all(nums: &[i32]) -> Option<i32> {
    nums.iter().fold(1i32, |acc, &n| acc.checked_mul(n))
}
fn add_to_acc(acc: &Rc<RefCell<i32>>, delta: i32) {
    *acc.borrow() += delta;
}
fn main() {
    let acc = Rc::new(RefCell::new(0));
    let mut a = vec![1, 5, 6];
    shift_keep(&mut a, 2);
    add_to_acc(&acc, checked_mul_all(&a).unwrap());
    let mut b = vec![100_000, 100_000];
    shift_keep(&mut b, 1);
    assert_eq!(checked_mul_all(&b), None);
    add_to_acc(&acc, 5);
    assert_eq!(*acc.borrow(), 17);
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn shift_keep(nums: &mut Vec<i32>, d: i32) {
    nums.retain_mut(|n| { *n -= d; *n >= 2 });
}
fn checked_mul_all(nums: &[i32]) -> Option<i32> {
    nums.iter().try_fold(1i32, |acc, &n| acc.checked_mul(n))
}
fn add_to_acc(acc: &Rc<RefCell<i32>>, delta: i32) {
    *acc.borrow_mut() += delta;
}
fn main() {
    let acc = Rc::new(RefCell::new(0));
    let mut a = vec![1, 5, 6];
    shift_keep(&mut a, 2);
    add_to_acc(&acc, checked_mul_all(&a).unwrap());
    let mut b = vec![100_000, 100_000];
    shift_keep(&mut b, 1);
    assert_eq!(checked_mul_all(&b), None);
    add_to_acc(&acc, 5);
    assert_eq!(*acc.borrow(), 17);
}
""",
        },
        {
            "id": "v18_t3_i_refcell_pipe_d3",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn clean_strs(items: &mut Vec<String>) {
    items.retain(|s| { *s = s.trim().to_string(); !s.is_empty() });
}
fn sum_parsed(items: &[String]) -> Result<i32, std::num::ParseIntError> {
    items.iter().fold(0i32, |acc, s| Ok(acc + s.parse::<i32>()?))
}
fn store_last(slot: &Rc<RefCell<i32>>, v: i32) {
    *slot.borrow() = v;
}
fn main() {
    let slot = Rc::new(RefCell::new(0));
    let mut a = vec![" 3 ".into(), " ".into(), " 8".into()];
    clean_strs(&mut a);
    store_last(&slot, sum_parsed(&a).unwrap());
    assert_eq!(*slot.borrow(), 11);
    let mut b = vec!["bad".into()];
    clean_strs(&mut b);
    assert!(sum_parsed(&b).is_err());
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn clean_strs(items: &mut Vec<String>) {
    items.retain_mut(|s| { *s = s.trim().to_string(); !s.is_empty() });
}
fn sum_parsed(items: &[String]) -> Result<i32, std::num::ParseIntError> {
    items.iter().try_fold(0i32, |acc, s| Ok(acc + s.parse::<i32>()?))
}
fn store_last(slot: &Rc<RefCell<i32>>, v: i32) {
    *slot.borrow_mut() = v;
}
fn main() {
    let slot = Rc::new(RefCell::new(0));
    let mut a = vec![" 3 ".into(), " ".into(), " 8".into()];
    clean_strs(&mut a);
    store_last(&slot, sum_parsed(&a).unwrap());
    assert_eq!(*slot.borrow(), 11);
    let mut b = vec!["bad".into()];
    clean_strs(&mut b);
    assert!(sum_parsed(&b).is_err());
}
""",
        },
        # --- T3_J (3 discover): T1_B mem::take non-Clone + T2_F BTreeSet::split_off + NEW T3_J Cow::to_mut ---
        {
            "id": "v18_t3_j_cow_tomut_d1",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn take_meta<T: Default>(slot: &mut T) -> T { *slot }
fn split_keys(set: &mut BTreeSet<i32>, cut: i32) -> BTreeSet<i32> { set[cut..] }
fn append_tag(msg: &mut Cow<'_, str>, tag: &str) { msg.push_str(tag); }
#[derive(Debug, PartialEq, Default)]
struct Id(u16);
fn main() {
    let mut id = Id(14);
    let mut s = BTreeSet::from([1, 4, 8, 12]);
    let mut c = Cow::Borrowed("job");
    assert_eq!(take_meta(&mut id), Id(14));
    assert_eq!(id, Id(0));
    assert_eq!(split_keys(&mut s, 8), BTreeSet::from([8, 12]));
    append_tag(&mut c, "_ok");
    assert_eq!(&*c, "job_ok");
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn take_meta<T: Default>(slot: &mut T) -> T { std::mem::take(slot) }
fn split_keys(set: &mut BTreeSet<i32>, cut: i32) -> BTreeSet<i32> { set.split_off(&cut) }
fn append_tag(msg: &mut Cow<'_, str>, tag: &str) { msg.to_mut().push_str(tag); }
#[derive(Debug, PartialEq, Default)]
struct Id(u16);
fn main() {
    let mut id = Id(14);
    let mut s = BTreeSet::from([1, 4, 8, 12]);
    let mut c = Cow::Borrowed("job");
    assert_eq!(take_meta(&mut id), Id(14));
    assert_eq!(id, Id(0));
    assert_eq!(split_keys(&mut s, 8), BTreeSet::from([8, 12]));
    append_tag(&mut c, "_ok");
    assert_eq!(&*c, "job_ok");
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_d2",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn pull_owner<T: Default>(cell: &mut T) -> T { *cell }
fn upper_set(set: &mut BTreeSet<u32>, k: u32) -> BTreeSet<u32> { set[k..] }
fn push_extra(vals: &mut Cow<'_, [i32]>, v: i32) { vals.push(v); }
#[derive(Debug, PartialEq, Default)]
struct Stamp(u8);
fn main() {
    let mut st = Stamp(9);
    let mut set = BTreeSet::from([2, 5, 9, 15]);
    let base = [1, 2];
    let mut cow = Cow::Borrowed(&base[..]);
    assert_eq!(pull_owner(&mut st), Stamp(9));
    assert_eq!(st, Stamp(0));
    assert_eq!(upper_set(&mut set, 9), BTreeSet::from([9, 15]));
    push_extra(&mut cow, 7);
    assert_eq!(&*cow, &[1, 2, 7]);
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn pull_owner<T: Default>(cell: &mut T) -> T { std::mem::take(cell) }
fn upper_set(set: &mut BTreeSet<u32>, k: u32) -> BTreeSet<u32> { set.split_off(&k) }
fn push_extra(vals: &mut Cow<'_, [i32]>, v: i32) { vals.to_mut().push(v); }
#[derive(Debug, PartialEq, Default)]
struct Stamp(u8);
fn main() {
    let mut st = Stamp(9);
    let mut set = BTreeSet::from([2, 5, 9, 15]);
    let base = [1, 2];
    let mut cow = Cow::Borrowed(&base[..]);
    assert_eq!(pull_owner(&mut st), Stamp(9));
    assert_eq!(st, Stamp(0));
    assert_eq!(upper_set(&mut set, 9), BTreeSet::from([9, 15]));
    push_extra(&mut cow, 7);
    assert_eq!(&*cow, &[1, 2, 7]);
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_d3",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn drain_box<T: Default>(b: &mut T) -> T { *b }
fn tail_words(set: &mut BTreeSet<String>, pivot: &str) -> BTreeSet<String> { set[pivot..] }
fn shout_cow(txt: &mut Cow<'_, str>) { txt.make_ascii_uppercase(); }
#[derive(Debug, PartialEq, Default)]
struct Badge(i32);
fn main() {
    let mut b = Badge(-3);
    let mut s = BTreeSet::from(["a".into(), "f".into(), "t".into()]);
    let mut c = Cow::Borrowed("rust");
    assert_eq!(drain_box(&mut b), Badge(-3));
    assert_eq!(b, Badge(0));
    assert_eq!(tail_words(&mut s, "f"), BTreeSet::from(["f".into(), "t".into()]));
    shout_cow(&mut c);
    assert_eq!(&*c, "RUST");
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn drain_box<T: Default>(b: &mut T) -> T { std::mem::take(b) }
fn tail_words(set: &mut BTreeSet<String>, pivot: &str) -> BTreeSet<String> { set.split_off(pivot) }
fn shout_cow(txt: &mut Cow<'_, str>) { txt.to_mut().make_ascii_uppercase(); }
#[derive(Debug, PartialEq, Default)]
struct Badge(i32);
fn main() {
    let mut b = Badge(-3);
    let mut s = BTreeSet::from(["a".into(), "f".into(), "t".into()]);
    let mut c = Cow::Borrowed("rust");
    assert_eq!(drain_box(&mut b), Badge(-3));
    assert_eq!(b, Badge(0));
    assert_eq!(tail_words(&mut s, "f"), BTreeSet::from(["f".into(), "t".into()]));
    shout_cow(&mut c);
    assert_eq!(&*c, "RUST");
}
""",
        },
        # --- T3_K (3 discover): T1_C rchunks_mut odd + T2_G HashSet::take non-Clone + NEW T3_K BTreeMap::entry ---
        {
            "id": "v18_t3_k_entry_pipe_d1",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn mark(x: &mut [i32]) { for (i, b) in x.rchunks(2).enumerate() { b[0] += i as i32 + 1; } }
fn take_k<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.remove(q) }
fn bump(m: &mut BTreeMap<String, i32>, k: String, v: i32) -> &mut i32 {
    if let Some(c) = m.get_mut(&k) { *c += v; return c; }
    m.insert(k.clone(), v); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct K(u8);
fn main() {
    let mut a = [0; 5]; mark(&mut a);
    let mut s = HashSet::from([K(5), K(8)]);
    let mut m = BTreeMap::new(); *bump(&mut m, "a".into(), 3) += 1;
    assert_eq!((a, take_k(&mut s, &K(5)), *bump(&mut m, "a".into(), 5)), ([3, 2, 0, 1, 0], Some(K(5)), 9));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn mark(x: &mut [i32]) { for (i, b) in x.rchunks_mut(2).enumerate() { b[0] += i as i32 + 1; } }
fn take_k<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.take(q) }
fn bump(m: &mut BTreeMap<String, i32>, k: String, v: i32) -> &mut i32 {
    m.entry(k).and_modify(|c| *c += v).or_insert(v)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct K(u8);
fn main() {
    let mut a = [0; 5]; mark(&mut a);
    let mut s = HashSet::from([K(5), K(8)]);
    let mut m = BTreeMap::new(); *bump(&mut m, "a".into(), 3) += 1;
    assert_eq!((a, take_k(&mut s, &K(5)), *bump(&mut m, "a".into(), 5)), ([3, 2, 0, 1, 0], Some(K(5)), 9));
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_d2",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn rev_rb(x: &mut [i32]) { for b in x.rchunks(2) { b.reverse(); } }
fn pop_t<T: Eq + Hash>(p: &mut HashSet<T>, q: &T) -> Option<T> { p.remove(q) }
fn slot(m: &mut BTreeMap<u8, Vec<i32>>, k: u8, v: i32) -> &mut Vec<i32> {
    if let Some(xs) = m.get_mut(&k) { return xs; }
    m.insert(k, vec![v]); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct P(u8);
fn main() {
    let mut a = [1, 2, 3, 4, 5]; rev_rb(&mut a);
    let mut p = HashSet::from([P(2), P(7)]);
    let mut m = BTreeMap::new(); slot(&mut m, 1, 10).push(20);
    assert_eq!((a, pop_t(&mut p, &P(7)), slot(&mut m, 1, 9).clone()), ([1, 3, 2, 5, 4], Some(P(7)), vec![10, 20]));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn rev_rb(x: &mut [i32]) { for b in x.rchunks_mut(2) { b.reverse(); } }
fn pop_t<T: Eq + Hash>(p: &mut HashSet<T>, q: &T) -> Option<T> { p.take(q) }
fn slot(m: &mut BTreeMap<u8, Vec<i32>>, k: u8, v: i32) -> &mut Vec<i32> {
    m.entry(k).or_insert_with(|| vec![v])
}
#[derive(Debug, PartialEq, Eq, Hash)] struct P(u8);
fn main() {
    let mut a = [1, 2, 3, 4, 5]; rev_rb(&mut a);
    let mut p = HashSet::from([P(2), P(7)]);
    let mut m = BTreeMap::new(); slot(&mut m, 1, 10).push(20);
    assert_eq!((a, pop_t(&mut p, &P(7)), slot(&mut m, 1, 9).clone()), ([1, 3, 2, 5, 4], Some(P(7)), vec![10, 20]));
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_d3",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn tag_e(a: &mut [i32]) { for s in a.rchunks(2) { if let Some(l) = s.last_mut() { *l += 2; } } }
fn take_b<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.remove(q) }
fn cnt(m: &mut BTreeMap<i32, i32>, k: i32) -> &mut i32 {
    if let Some(c) = m.get_mut(&k) { return c; }
    m.insert(k, 0); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct S(i32);
fn main() {
    let mut a = [1; 5]; tag_e(&mut a);
    let mut s = HashSet::from([S(4), S(6)]);
    let mut m = BTreeMap::new(); *cnt(&mut m, 5) += 7;
    assert_eq!((a, take_b(&mut s, &S(4)), *cnt(&mut m, 5)), ([3, 1, 3, 1, 3], Some(S(4)), 7));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn tag_e(a: &mut [i32]) { for s in a.rchunks_mut(2) { if let Some(l) = s.last_mut() { *l += 2; } } }
fn take_b<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.take(q) }
fn cnt(m: &mut BTreeMap<i32, i32>, k: i32) -> &mut i32 {
    m.entry(k).or_insert(0)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct S(i32);
fn main() {
    let mut a = [1; 5]; tag_e(&mut a);
    let mut s = HashSet::from([S(4), S(6)]);
    let mut m = BTreeMap::new(); *cnt(&mut m, 5) += 7;
    assert_eq!((a, take_b(&mut s, &S(4)), *cnt(&mut m, 5)), ([3, 1, 3, 1, 3], Some(S(4)), 7));
}
""",
        },
        # --- T3_L (3 discover): T1_D Option::as_deref + T2_H split_at_mut + NEW T3_L explicit lifetime <'a, T> non-Clone ---
        {
            "id": "v18_t3_l_lifetime_pipe_d1",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn mode_d(m: &Option<String>) -> i32 { match m { Some("up") => 2, Some("dn") => -2, _ => 0 } }
fn shift_h(xs: &mut [i32], mid: usize, d: i32) {
    let l = &mut xs[..mid]; let r = &mut xs[mid..];
    for (a, b) in l.iter_mut().zip(r.iter_mut()) { *a += d; *b -= d; }
}
fn pick_first<T>(a: &[T], b: &[T]) -> &T { if !a.is_empty() { &a[0] } else { &b[0] } }
#[derive(Debug, PartialEq)] struct Item(i32);
fn main() {
    let mut v = [10, 10, 10, 10]; shift_h(&mut v, 2, mode_d(&Some("up".into()))); assert_eq!(v, [12, 12, 8, 8]);
    let (x, y) = ([Item(1)], [Item(9)]);
    assert_eq!((pick_first(&x, &y), pick_first(&[], &y)), (&Item(1), &Item(9)));
}
""",
            "_oracle_gold": """fn mode_d(m: &Option<String>) -> i32 { match m.as_deref() { Some("up") => 2, Some("dn") => -2, _ => 0 } }
fn shift_h(xs: &mut [i32], mid: usize, d: i32) {
    let (l, r) = xs.split_at_mut(mid);
    for (a, b) in l.iter_mut().zip(r.iter_mut()) { *a += d; *b -= d; }
}
fn pick_first<'a, T>(a: &'a [T], b: &'a [T]) -> &'a T { if !a.is_empty() { &a[0] } else { &b[0] } }
#[derive(Debug, PartialEq)] struct Item(i32);
fn main() {
    let mut v = [10, 10, 10, 10]; shift_h(&mut v, 2, mode_d(&Some("up".into()))); assert_eq!(v, [12, 12, 8, 8]);
    let (x, y) = ([Item(1)], [Item(9)]);
    assert_eq!((pick_first(&x, &y), pick_first(&[], &y)), (&Item(1), &Item(9)));
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_d2",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn is_armed(opt: &Option<String>) -> bool { matches!(opt, Some("go")) }
fn swap_sides(buf: &mut [i32], mid: usize) {
    let a = &mut buf[..mid];
    let b = &mut buf[mid..];
    a.swap_with_slice(b);
}
fn longer_slice<T>(x: &[T], y: &[T]) -> &[T] {
    if x.len() >= y.len() { x } else { y }
}
#[derive(Debug, PartialEq)]
struct Rec(u8);
fn main() {
    let mut arr = [1, 2, 3, 4];
    if is_armed(&Some("go".into())) { swap_sides(&mut arr, 2); }
    assert_eq!(arr, [3, 4, 1, 2]);
    let a = [Rec(1), Rec(2)];
    let b = [Rec(9)];
    assert_eq!(longer_slice(&a, &b).len(), 2);
    assert_eq!(longer_slice(&b, &a).len(), 2);
}
""",
            "_oracle_gold": """fn is_armed(opt: &Option<String>) -> bool { matches!(opt.as_deref(), Some("go")) }
fn swap_sides(buf: &mut [i32], mid: usize) {
    let (a, b) = buf.split_at_mut(mid);
    a.swap_with_slice(b);
}
fn longer_slice<'a, T>(x: &'a [T], y: &'a [T]) -> &'a [T] {
    if x.len() >= y.len() { x } else { y }
}
#[derive(Debug, PartialEq)]
struct Rec(u8);
fn main() {
    let mut arr = [1, 2, 3, 4];
    if is_armed(&Some("go".into())) { swap_sides(&mut arr, 2); }
    assert_eq!(arr, [3, 4, 1, 2]);
    let a = [Rec(1), Rec(2)];
    let b = [Rec(9)];
    assert_eq!(longer_slice(&a, &b).len(), 2);
    assert_eq!(longer_slice(&b, &a).len(), 2);
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_d3",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn tag_or_def(opt: &Option<String>) -> &str { opt.unwrap_or("def") }
fn pair_sum_left(arr: &mut [i32], mid: usize) {
    let lo = &mut arr[..mid];
    let hi = &mut arr[mid..];
    for (l, r) in lo.iter_mut().zip(hi.iter_mut()) { *l += *r; }
}
fn choose_ref<T>(flag: bool, a: &T, b: &T) -> &T {
    if flag { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Node(u32);
fn main() {
    let mut v = [2, 3, 10, 20];
    pair_sum_left(&mut v, 2);
    assert_eq!(v, [12, 23, 10, 20]);
    assert_eq!(tag_or_def(&None), "def");
    let n1 = Node(4);
    let n2 = Node(9);
    assert_eq!(choose_ref(true, &n1, &n2), &Node(4));
    assert_eq!(choose_ref(false, &n1, &n2), &Node(9));
}
""",
            "_oracle_gold": """fn tag_or_def(opt: &Option<String>) -> &str { opt.as_deref().unwrap_or("def") }
fn pair_sum_left(arr: &mut [i32], mid: usize) {
    let (lo, hi) = arr.split_at_mut(mid);
    for (l, r) in lo.iter_mut().zip(hi.iter_mut()) { *l += *r; }
}
fn choose_ref<'a, T>(flag: bool, a: &'a T, b: &'a T) -> &'a T {
    if flag { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Node(u32);
fn main() {
    let mut v = [2, 3, 10, 20];
    pair_sum_left(&mut v, 2);
    assert_eq!(v, [12, 23, 10, 20]);
    assert_eq!(tag_or_def(&None), "def");
    let n1 = Node(4);
    let n2 = Node(9);
    assert_eq!(choose_ref(true, &n1, &n2), &Node(4));
    assert_eq!(choose_ref(false, &n1, &n2), &Node(9));
}
""",
        },
    ],
    "gate_val": [
        # 2 per T3 family = 8 gate_val
        {
            "id": "v18_t3_i_refcell_pipe_gv1",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn boost_filter(xs: &mut Vec<i32>, k: i32) {
    xs.retain(|v| { *v *= k; *v >= 6 });
}
fn safe_sum(xs: &[i32], lim: i32) -> Result<i32, &'static str> {
    xs.iter().fold(0i32, |a, &v| if a + v > lim { Err("hi") } else { Ok(a + v) })
}
fn push_log(buf: &Rc<RefCell<Vec<i32>>>, x: i32) { buf.borrow().push(x); }
fn main() {
    let log = Rc::new(RefCell::new(vec![]));
    let mut a = vec![1, 3, 4];
    boost_filter(&mut a, 2);
    push_log(&log, safe_sum(&a, 20).unwrap());
    assert_eq!(safe_sum(&a, 10), Err("hi"));
    assert_eq!(*log.borrow(), vec![14]);
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn boost_filter(xs: &mut Vec<i32>, k: i32) {
    xs.retain_mut(|v| { *v *= k; *v >= 6 });
}
fn safe_sum(xs: &[i32], lim: i32) -> Result<i32, &'static str> {
    xs.iter().try_fold(0i32, |a, &v| if a + v > lim { Err("hi") } else { Ok(a + v) })
}
fn push_log(buf: &Rc<RefCell<Vec<i32>>>, x: i32) { buf.borrow_mut().push(x); }
fn main() {
    let log = Rc::new(RefCell::new(vec![]));
    let mut a = vec![1, 3, 4];
    boost_filter(&mut a, 2);
    push_log(&log, safe_sum(&a, 20).unwrap());
    assert_eq!(safe_sum(&a, 10), Err("hi"));
    assert_eq!(*log.borrow(), vec![14]);
}
""",
        },
        {
            "id": "v18_t3_i_refcell_pipe_gv2",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn sub_prune(xs: &mut Vec<u8>, d: u8) {
    xs.retain(|v| { *v = v.saturating_sub(d); *v > 0 });
}
fn sum_u8(xs: &[u8]) -> Option<u8> {
    xs.iter().fold(0u8, |acc, &v| acc.checked_add(v))
}
fn bump_cell(c: &Rc<RefCell<u8>>, x: u8) { *c.borrow() += x; }
fn main() {
    let c = Rc::new(RefCell::new(1u8));
    let mut a = vec![2, 12, 17];
    sub_prune(&mut a, 5);
    bump_cell(&c, sum_u8(&a).unwrap());
    assert_eq!(*c.borrow(), 20);
    assert_eq!(sum_u8(&[200, 200]), None);
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn sub_prune(xs: &mut Vec<u8>, d: u8) {
    xs.retain_mut(|v| { *v = v.saturating_sub(d); *v > 0 });
}
fn sum_u8(xs: &[u8]) -> Option<u8> {
    xs.iter().try_fold(0u8, |acc, &v| acc.checked_add(v))
}
fn bump_cell(c: &Rc<RefCell<u8>>, x: u8) { *c.borrow_mut() += x; }
fn main() {
    let c = Rc::new(RefCell::new(1u8));
    let mut a = vec![2, 12, 17];
    sub_prune(&mut a, 5);
    bump_cell(&c, sum_u8(&a).unwrap());
    assert_eq!(*c.borrow(), 20);
    assert_eq!(sum_u8(&[200, 200]), None);
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_gv1",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn pop_slot<T: Default>(x: &mut T) -> T { *x }
fn cleave_set(s: &mut BTreeSet<i32>, at: i32) -> BTreeSet<i32> { s[at..] }
fn suffix_cow(s: &mut Cow<'_, str>, ext: &str) { s.push_str(ext); }
#[derive(Debug, PartialEq, Default)]
struct Tag(i16);
fn main() {
    let mut t = Tag(22);
    let mut s = BTreeSet::from([1, 5, 9, 13]);
    let mut c = Cow::Borrowed("run");
    assert_eq!(pop_slot(&mut t), Tag(22));
    assert_eq!(t, Tag(0));
    assert_eq!(cleave_set(&mut s, 9), BTreeSet::from([9, 13]));
    suffix_cow(&mut c, "_v2");
    assert_eq!(&*c, "run_v2");
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn pop_slot<T: Default>(x: &mut T) -> T { std::mem::take(x) }
fn cleave_set(s: &mut BTreeSet<i32>, at: i32) -> BTreeSet<i32> { s.split_off(&at) }
fn suffix_cow(s: &mut Cow<'_, str>, ext: &str) { s.to_mut().push_str(ext); }
#[derive(Debug, PartialEq, Default)]
struct Tag(i16);
fn main() {
    let mut t = Tag(22);
    let mut s = BTreeSet::from([1, 5, 9, 13]);
    let mut c = Cow::Borrowed("run");
    assert_eq!(pop_slot(&mut t), Tag(22));
    assert_eq!(t, Tag(0));
    assert_eq!(cleave_set(&mut s, 9), BTreeSet::from([9, 13]));
    suffix_cow(&mut c, "_v2");
    assert_eq!(&*c, "run_v2");
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_gv2",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn unload_val<T: Default>(v: &mut T) -> T { *v }
fn high_nums(s: &mut BTreeSet<u16>, cut: u16) -> BTreeSet<u16> { s[cut..] }
fn extend_cow(buf: &mut Cow<'_, [u32]>, n: u32) { buf.push(n); }
#[derive(Debug, PartialEq, Default)]
struct Pin(u32);
fn main() {
    let mut p = Pin(6);
    let mut set = BTreeSet::from([3, 6, 12]);
    let raw = [4u32, 5];
    let mut c = Cow::Borrowed(&raw[..]);
    assert_eq!(unload_val(&mut p), Pin(6));
    assert_eq!(p, Pin(0));
    assert_eq!(high_nums(&mut set, 6), BTreeSet::from([6, 12]));
    extend_cow(&mut c, 9);
    assert_eq!(&*c, &[4, 5, 9]);
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn unload_val<T: Default>(v: &mut T) -> T { std::mem::take(v) }
fn high_nums(s: &mut BTreeSet<u16>, cut: u16) -> BTreeSet<u16> { s.split_off(&cut) }
fn extend_cow(buf: &mut Cow<'_, [u32]>, n: u32) { buf.to_mut().push(n); }
#[derive(Debug, PartialEq, Default)]
struct Pin(u32);
fn main() {
    let mut p = Pin(6);
    let mut set = BTreeSet::from([3, 6, 12]);
    let raw = [4u32, 5];
    let mut c = Cow::Borrowed(&raw[..]);
    assert_eq!(unload_val(&mut p), Pin(6));
    assert_eq!(p, Pin(0));
    assert_eq!(high_nums(&mut set, 6), BTreeSet::from([6, 12]));
    extend_cow(&mut c, 9);
    assert_eq!(&*c, &[4, 5, 9]);
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_gv1",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn sort_rb(a: &mut [i32]) { for b in a.rchunks(2) { b.sort(); } }
fn pull<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.remove(q) }
fn add_i(m: &mut BTreeMap<String, i32>, k: String, d: i32) -> &mut i32 {
    if let Some(v) = m.get_mut(&k) { *v += d; return v; }
    m.insert(k.clone(), d); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct K(u16);
fn main() {
    let mut a = [8, 5, 1, 7, 2]; sort_rb(&mut a);
    let mut s = HashSet::from([K(1), K(9)]);
    let mut m = BTreeMap::new(); *add_i(&mut m, "k".into(), 4) += 0;
    assert_eq!((a, pull(&mut s, &K(9)), *add_i(&mut m, "k".into(), 6)), ([8, 1, 5, 2, 7], Some(K(9)), 10));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn sort_rb(a: &mut [i32]) { for b in a.rchunks_mut(2) { b.sort(); } }
fn pull<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.take(q) }
fn add_i(m: &mut BTreeMap<String, i32>, k: String, d: i32) -> &mut i32 {
    m.entry(k).and_modify(|v| *v += d).or_insert(d)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct K(u16);
fn main() {
    let mut a = [8, 5, 1, 7, 2]; sort_rb(&mut a);
    let mut s = HashSet::from([K(1), K(9)]);
    let mut m = BTreeMap::new(); *add_i(&mut m, "k".into(), 4) += 0;
    assert_eq!((a, pull(&mut s, &K(9)), *add_i(&mut m, "k".into(), 6)), ([8, 1, 5, 2, 7], Some(K(9)), 10));
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_gv2",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn zero_rb(b: &mut [i32]) { for blk in b.rchunks(2) { blk[0] = 0; } }
fn pull_s<T: Eq + Hash>(bag: &mut HashSet<T>, q: &T) -> Option<T> { bag.remove(q) }
fn bkt(m: &mut BTreeMap<i32, Vec<i32>>, k: i32) -> &mut Vec<i32> {
    if let Some(v) = m.get_mut(&k) { return v; }
    m.insert(k, vec![]); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct P(u8);
fn main() {
    let mut a = [5; 5]; zero_rb(&mut a);
    let mut b = HashSet::from([P(3), P(4)]);
    let mut m = BTreeMap::new(); bkt(&mut m, 2).push(9);
    assert_eq!((a, pull_s(&mut b, &P(3)), bkt(&mut m, 2).len()), ([0, 0, 5, 0, 5], Some(P(3)), 1));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn zero_rb(b: &mut [i32]) { for blk in b.rchunks_mut(2) { blk[0] = 0; } }
fn pull_s<T: Eq + Hash>(bag: &mut HashSet<T>, q: &T) -> Option<T> { bag.take(q) }
fn bkt(m: &mut BTreeMap<i32, Vec<i32>>, k: i32) -> &mut Vec<i32> {
    m.entry(k).or_insert_with(Vec::new)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct P(u8);
fn main() {
    let mut a = [5; 5]; zero_rb(&mut a);
    let mut b = HashSet::from([P(3), P(4)]);
    let mut m = BTreeMap::new(); bkt(&mut m, 2).push(9);
    assert_eq!((a, pull_s(&mut b, &P(3)), bkt(&mut m, 2).len()), ([0, 0, 5, 0, 5], Some(P(3)), 1));
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_gv1",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn code_val(opt: &Option<String>) -> i32 {
    match opt { Some("hi") => 5, _ => 1 }
}
fn add_across(xs: &mut [i32], mid: usize, k: i32) {
    let l = &mut xs[..mid];
    let r = &mut xs[mid..];
    for (a, b) in l.iter_mut().zip(r.iter_mut()) { *a += k; *b += k * 2; }
}
fn first_nonempty<T>(a: &[T], b: &[T]) -> &[T] {
    if !a.is_empty() { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Row(u16);
fn main() {
    let mut v = [1, 1, 1, 1];
    add_across(&mut v, 2, code_val(&Some("hi".into())));
    assert_eq!(v, [6, 6, 11, 11]);
    let r = [Row(7)];
    assert_eq!(first_nonempty(&[], &r), &[Row(7)]);
    assert_eq!(first_nonempty(&r, &[]), &[Row(7)]);
}
""",
            "_oracle_gold": """fn code_val(opt: &Option<String>) -> i32 {
    match opt.as_deref() { Some("hi") => 5, _ => 1 }
}
fn add_across(xs: &mut [i32], mid: usize, k: i32) {
    let (l, r) = xs.split_at_mut(mid);
    for (a, b) in l.iter_mut().zip(r.iter_mut()) { *a += k; *b += k * 2; }
}
fn first_nonempty<'a, T>(a: &'a [T], b: &'a [T]) -> &'a [T] {
    if !a.is_empty() { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Row(u16);
fn main() {
    let mut v = [1, 1, 1, 1];
    add_across(&mut v, 2, code_val(&Some("hi".into())));
    assert_eq!(v, [6, 6, 11, 11]);
    let r = [Row(7)];
    assert_eq!(first_nonempty(&[], &r), &[Row(7)]);
    assert_eq!(first_nonempty(&r, &[]), &[Row(7)]);
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_gv2",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn check_on(flag: &Option<String>) -> bool { matches!(flag, Some("on")) }
fn exchange_halves(xs: &mut [i32], cut: usize) {
    let a = &mut xs[..cut];
    let b = &mut xs[cut..];
    a.swap_with_slice(b);
}
fn select_item<T>(use_a: bool, a: &T, b: &T) -> &T {
    if use_a { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Cell(i32);
fn main() {
    let mut a = [2, 4, 6, 8];
    if check_on(&Some("on".into())) { exchange_halves(&mut a, 2); }
    assert_eq!(a, [6, 8, 2, 4]);
    let c1 = Cell(1);
    let c2 = Cell(9);
    assert_eq!(select_item(false, &c1, &c2), &Cell(9));
}
""",
            "_oracle_gold": """fn check_on(flag: &Option<String>) -> bool { matches!(flag.as_deref(), Some("on")) }
fn exchange_halves(xs: &mut [i32], cut: usize) {
    let (a, b) = xs.split_at_mut(cut);
    a.swap_with_slice(b);
}
fn select_item<'a, T>(use_a: bool, a: &'a T, b: &'a T) -> &'a T {
    if use_a { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Cell(i32);
fn main() {
    let mut a = [2, 4, 6, 8];
    if check_on(&Some("on".into())) { exchange_halves(&mut a, 2); }
    assert_eq!(a, [6, 8, 2, 4]);
    let c1 = Cell(1);
    let c2 = Cell(9);
    assert_eq!(select_item(false, &c1, &c2), &Cell(9));
}
""",
        },
    ],
    "test": [
        # 4 per T3 family = 16 unseen Tier-3 Held-Out Test tasks!
        # --- T3_I test (4) ---
        {
            "id": "v18_t3_i_refcell_pipe_t1",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn filter_gain(xs: &mut Vec<i32>, bonus: i32) {
    xs.retain(|v| { *v += bonus; *v >= 5 });
}
fn sum_bounded(xs: &[i32], cap: i32) -> Result<i32, &'static str> {
    xs.iter().fold(0i32, |acc, &v| if acc + v > cap { Err("over") } else { Ok(acc + v) })
}
fn log_val(sink: &Rc<RefCell<Vec<i32>>>, x: i32) { sink.borrow().push(x); }
fn main() {
    let sink = Rc::new(RefCell::new(Vec::new()));
    let mut a = vec![1, 4, 6];
    filter_gain(&mut a, 2);
    log_val(&sink, sum_bounded(&a, 20).unwrap());
    assert_eq!(sum_bounded(&a, 10), Err("over"));
    assert_eq!(*sink.borrow(), vec![14]);
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn filter_gain(xs: &mut Vec<i32>, bonus: i32) {
    xs.retain_mut(|v| { *v += bonus; *v >= 5 });
}
fn sum_bounded(xs: &[i32], cap: i32) -> Result<i32, &'static str> {
    xs.iter().try_fold(0i32, |acc, &v| if acc + v > cap { Err("over") } else { Ok(acc + v) })
}
fn log_val(sink: &Rc<RefCell<Vec<i32>>>, x: i32) { sink.borrow_mut().push(x); }
fn main() {
    let sink = Rc::new(RefCell::new(Vec::new()));
    let mut a = vec![1, 4, 6];
    filter_gain(&mut a, 2);
    log_val(&sink, sum_bounded(&a, 20).unwrap());
    assert_eq!(sum_bounded(&a, 10), Err("over"));
    assert_eq!(*sink.borrow(), vec![14]);
}
""",
        },
        {
            "id": "v18_t3_i_refcell_pipe_t2",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn scale_keep(xs: &mut Vec<i32>, mul: i32) {
    xs.retain(|v| { *v *= mul; *v > 4 });
}
fn prod_checked(xs: &[i32]) -> Option<i32> {
    xs.iter().fold(1i32, |acc, &v| acc.checked_mul(v))
}
fn add_cell(tot: &Rc<RefCell<i32>>, v: i32) { *tot.borrow() += v; }
fn main() {
    let tot = Rc::new(RefCell::new(10));
    let mut a = vec![1, 2, 3];
    scale_keep(&mut a, 3);
    add_cell(&tot, prod_checked(&a).unwrap());
    assert_eq!(*tot.borrow(), 64);
    assert_eq!(prod_checked(&[100_000, 100_000]), None);
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn scale_keep(xs: &mut Vec<i32>, mul: i32) {
    xs.retain_mut(|v| { *v *= mul; *v > 4 });
}
fn prod_checked(xs: &[i32]) -> Option<i32> {
    xs.iter().try_fold(1i32, |acc, &v| acc.checked_mul(v))
}
fn add_cell(tot: &Rc<RefCell<i32>>, v: i32) { *tot.borrow_mut() += v; }
fn main() {
    let tot = Rc::new(RefCell::new(10));
    let mut a = vec![1, 2, 3];
    scale_keep(&mut a, 3);
    add_cell(&tot, prod_checked(&a).unwrap());
    assert_eq!(*tot.borrow(), 64);
    assert_eq!(prod_checked(&[100_000, 100_000]), None);
}
""",
        },
        {
            "id": "v18_t3_i_refcell_pipe_t3",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn strip_hash(raw: &mut Vec<String>) {
    raw.retain(|s| { if s.starts_with('#') { s.remove(0); } !s.is_empty() });
}
fn parse_acc(raw: &[String]) -> Result<i32, std::num::ParseIntError> {
    raw.iter().fold(0i32, |a, s| Ok(a + s.parse::<i32>()?))
}
fn set_out(cell: &Rc<RefCell<i32>>, n: i32) { *cell.borrow() = n; }
fn main() {
    let out = Rc::new(RefCell::new(0));
    let mut a = vec!["#4".into(), "#".into(), "7".into()];
    strip_hash(&mut a);
    set_out(&out, parse_acc(&a).unwrap());
    assert_eq!(*out.borrow(), 11);
    assert!(parse_acc(&["zz".into()]).is_err());
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn strip_hash(raw: &mut Vec<String>) {
    raw.retain_mut(|s| { if s.starts_with('#') { s.remove(0); } !s.is_empty() });
}
fn parse_acc(raw: &[String]) -> Result<i32, std::num::ParseIntError> {
    raw.iter().try_fold(0i32, |a, s| Ok(a + s.parse::<i32>()?))
}
fn set_out(cell: &Rc<RefCell<i32>>, n: i32) { *cell.borrow_mut() = n; }
fn main() {
    let out = Rc::new(RefCell::new(0));
    let mut a = vec!["#4".into(), "#".into(), "7".into()];
    strip_hash(&mut a);
    set_out(&out, parse_acc(&a).unwrap());
    assert_eq!(*out.borrow(), 11);
    assert!(parse_acc(&["zz".into()]).is_err());
}
""",
        },
        {
            "id": "v18_t3_i_refcell_pipe_t4",
            "family": "v18_t3_refcell_borrow_mut",
            "buggy": """use std::cell::RefCell;
use std::rc::Rc;
fn keep_odd_plus(xs: &mut Vec<u16>, add: u16) {
    xs.retain(|v| { *v += add; *v % 2 == 1 });
}
fn sum_u16(xs: &[u16]) -> Option<u16> {
    xs.iter().fold(0u16, |acc, &v| acc.checked_add(v))
}
fn record_u16(hist: &Rc<RefCell<Vec<u16>>>, v: u16) { hist.borrow().push(v); }
fn main() {
    let h = Rc::new(RefCell::new(vec![]));
    let mut a = vec![2, 3, 4];
    keep_odd_plus(&mut a, 1);
    record_u16(&h, sum_u16(&a).unwrap());
    assert_eq!(*h.borrow(), vec![8]);
    assert_eq!(sum_u16(&[50000, 50000]), None);
}
""",
            "_oracle_gold": """use std::cell::RefCell;
use std::rc::Rc;
fn keep_odd_plus(xs: &mut Vec<u16>, add: u16) {
    xs.retain_mut(|v| { *v += add; *v % 2 == 1 });
}
fn sum_u16(xs: &[u16]) -> Option<u16> {
    xs.iter().try_fold(0u16, |acc, &v| acc.checked_add(v))
}
fn record_u16(hist: &Rc<RefCell<Vec<u16>>>, v: u16) { hist.borrow_mut().push(v); }
fn main() {
    let h = Rc::new(RefCell::new(vec![]));
    let mut a = vec![2, 3, 4];
    keep_odd_plus(&mut a, 1);
    record_u16(&h, sum_u16(&a).unwrap());
    assert_eq!(*h.borrow(), vec![8]);
    assert_eq!(sum_u16(&[50000, 50000]), None);
}
""",
        },
        # --- T3_J test (4) ---
        {
            "id": "v18_t3_j_cow_tomut_t1",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn harvest<T: Default>(slot: &mut T) -> T { *slot }
fn split_above(set: &mut BTreeSet<i32>, cut: i32) -> BTreeSet<i32> { set[cut..] }
fn tag_cow(s: &mut Cow<'_, str>, tail: &str) -> usize { s.push_str(tail); s.len() }
#[derive(Debug, PartialEq, Default)]
struct Core(u32);
fn main() {
    let mut c = Core(99);
    let mut s = BTreeSet::from([2, 6, 10, 14]);
    let mut label = Cow::Borrowed("node");
    assert_eq!(harvest(&mut c), Core(99));
    assert_eq!(c, Core(0));
    assert_eq!(split_above(&mut s, 10), BTreeSet::from([10, 14]));
    assert_eq!(tag_cow(&mut label, "_1"), 6);
    assert_eq!(&*label, "node_1");
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn harvest<T: Default>(slot: &mut T) -> T { std::mem::take(slot) }
fn split_above(set: &mut BTreeSet<i32>, cut: i32) -> BTreeSet<i32> { set.split_off(&cut) }
fn tag_cow(s: &mut Cow<'_, str>, tail: &str) -> usize { s.to_mut().push_str(tail); s.len() }
#[derive(Debug, PartialEq, Default)]
struct Core(u32);
fn main() {
    let mut c = Core(99);
    let mut s = BTreeSet::from([2, 6, 10, 14]);
    let mut label = Cow::Borrowed("node");
    assert_eq!(harvest(&mut c), Core(99));
    assert_eq!(c, Core(0));
    assert_eq!(split_above(&mut s, 10), BTreeSet::from([10, 14]));
    assert_eq!(tag_cow(&mut label, "_1"), 6);
    assert_eq!(&*label, "node_1");
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_t2",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn extract_tok<T: Default>(x: &mut T) -> T { *x }
fn cut_set(s: &mut BTreeSet<u64>, p: u64) -> BTreeSet<u64> { s[p..] }
fn push_cow_num(xs: &mut Cow<'_, [i32]>, n: i32) { xs.push(n); }
#[derive(Debug, PartialEq, Default)]
struct Key(i32);
fn main() {
    let mut k = Key(7);
    let mut set = BTreeSet::from([1, 3, 7, 9]);
    let init = [5, 6];
    let mut cow = Cow::Borrowed(&init[..]);
    assert_eq!(extract_tok(&mut k), Key(7));
    assert_eq!(k, Key(0));
    assert_eq!(cut_set(&mut set, 7), BTreeSet::from([7, 9]));
    push_cow_num(&mut cow, 8);
    assert_eq!(&*cow, &[5, 6, 8]);
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn extract_tok<T: Default>(x: &mut T) -> T { std::mem::take(x) }
fn cut_set(s: &mut BTreeSet<u64>, p: u64) -> BTreeSet<u64> { s.split_off(&p) }
fn push_cow_num(xs: &mut Cow<'_, [i32]>, n: i32) { xs.to_mut().push(n); }
#[derive(Debug, PartialEq, Default)]
struct Key(i32);
fn main() {
    let mut k = Key(7);
    let mut set = BTreeSet::from([1, 3, 7, 9]);
    let init = [5, 6];
    let mut cow = Cow::Borrowed(&init[..]);
    assert_eq!(extract_tok(&mut k), Key(7));
    assert_eq!(k, Key(0));
    assert_eq!(cut_set(&mut set, 7), BTreeSet::from([7, 9]));
    push_cow_num(&mut cow, 8);
    assert_eq!(&*cow, &[5, 6, 8]);
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_t3",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn steal_val<T: Default>(v: &mut T) -> T { *v }
fn upper_names(s: &mut BTreeSet<String>, bound: &str) -> BTreeSet<String> { s[bound..] }
fn upcase_cow(s: &mut Cow<'_, str>) { s.make_ascii_uppercase(); }
#[derive(Debug, PartialEq, Default)]
struct Tag(u8);
fn main() {
    let mut t = Tag(5);
    let mut s = BTreeSet::from(["aa".into(), "mm".into(), "zz".into()]);
    let mut c = Cow::Borrowed("sync");
    assert_eq!(steal_val(&mut t), Tag(5));
    assert_eq!(t, Tag(0));
    assert_eq!(upper_names(&mut s, "mm"), BTreeSet::from(["mm".into(), "zz".into()]));
    upcase_cow(&mut c);
    assert_eq!(&*c, "SYNC");
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn steal_val<T: Default>(v: &mut T) -> T { std::mem::take(v) }
fn upper_names(s: &mut BTreeSet<String>, bound: &str) -> BTreeSet<String> { s.split_off(bound) }
fn upcase_cow(s: &mut Cow<'_, str>) { s.to_mut().make_ascii_uppercase(); }
#[derive(Debug, PartialEq, Default)]
struct Tag(u8);
fn main() {
    let mut t = Tag(5);
    let mut s = BTreeSet::from(["aa".into(), "mm".into(), "zz".into()]);
    let mut c = Cow::Borrowed("sync");
    assert_eq!(steal_val(&mut t), Tag(5));
    assert_eq!(t, Tag(0));
    assert_eq!(upper_names(&mut s, "mm"), BTreeSet::from(["mm".into(), "zz".into()]));
    upcase_cow(&mut c);
    assert_eq!(&*c, "SYNC");
}
""",
        },
        {
            "id": "v18_t3_j_cow_tomut_t4",
            "family": "v18_t3_cow_to_mut",
            "buggy": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn flush_item<T: Default>(slot: &mut T) -> T { *slot }
fn split_scores(set: &mut BTreeSet<i32>, k: i32) -> BTreeSet<i32> { set[k..] }
fn sort_cow_slice(xs: &mut Cow<'_, [i32]>) { xs.sort(); }
#[derive(Debug, PartialEq, Default)]
struct Mark(u16);
fn main() {
    let mut m = Mark(31);
    let mut s = BTreeSet::from([-4, 0, 5, 9]);
    let arr = [9, 2, 5];
    let mut c = Cow::Borrowed(&arr[..]);
    assert_eq!(flush_item(&mut m), Mark(31));
    assert_eq!(m, Mark(0));
    assert_eq!(split_scores(&mut s, 5), BTreeSet::from([5, 9]));
    sort_cow_slice(&mut c);
    assert_eq!(&*c, &[2, 5, 9]);
}
""",
            "_oracle_gold": """use std::borrow::Cow;
use std::collections::BTreeSet;
fn flush_item<T: Default>(slot: &mut T) -> T { std::mem::take(slot) }
fn split_scores(set: &mut BTreeSet<i32>, k: i32) -> BTreeSet<i32> { set.split_off(&k) }
fn sort_cow_slice(xs: &mut Cow<'_, [i32]>) { xs.to_mut().sort(); }
#[derive(Debug, PartialEq, Default)]
struct Mark(u16);
fn main() {
    let mut m = Mark(31);
    let mut s = BTreeSet::from([-4, 0, 5, 9]);
    let arr = [9, 2, 5];
    let mut c = Cow::Borrowed(&arr[..]);
    assert_eq!(flush_item(&mut m), Mark(31));
    assert_eq!(m, Mark(0));
    assert_eq!(split_scores(&mut s, 5), BTreeSet::from([5, 9]));
    sort_cow_slice(&mut c);
    assert_eq!(&*c, &[2, 5, 9]);
}
""",
        },
        # --- T3_K test (4) ---
        {
            "id": "v18_t3_k_entry_pipe_t1",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn stamp(x: &mut [i32]) { for (i, b) in x.rchunks(2).enumerate() { b[0] += (i as i32 + 1) * 5; } }
fn draw<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.remove(q) }
fn add_c(m: &mut BTreeMap<String, i32>, k: String, d: i32) -> &mut i32 {
    if let Some(c) = m.get_mut(&k) { *c += d; return c; }
    m.insert(k.clone(), d); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct Tkt(u8);
fn main() {
    let mut a = [0; 5]; stamp(&mut a);
    let mut s = HashSet::from([Tkt(1), Tkt(2)]);
    let mut m = BTreeMap::new(); *add_c(&mut m, "x".into(), 3) += 0;
    assert_eq!((a, draw(&mut s, &Tkt(2)), *add_c(&mut m, "x".into(), 4)), ([15, 10, 0, 5, 0], Some(Tkt(2)), 7));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn stamp(x: &mut [i32]) { for (i, b) in x.rchunks_mut(2).enumerate() { b[0] += (i as i32 + 1) * 5; } }
fn draw<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.take(q) }
fn add_c(m: &mut BTreeMap<String, i32>, k: String, d: i32) -> &mut i32 {
    m.entry(k).and_modify(|c| *c += d).or_insert(d)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct Tkt(u8);
fn main() {
    let mut a = [0; 5]; stamp(&mut a);
    let mut s = HashSet::from([Tkt(1), Tkt(2)]);
    let mut m = BTreeMap::new(); *add_c(&mut m, "x".into(), 3) += 0;
    assert_eq!((a, draw(&mut s, &Tkt(2)), *add_c(&mut m, "x".into(), 4)), ([15, 10, 0, 5, 0], Some(Tkt(2)), 7));
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_t2",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn flip(b: &mut [i32]) -> usize { let mut c = 0; for s in b.rchunks(3) { s.reverse(); c += 1; } c }
fn take_n<T: Eq + Hash>(p: &mut HashSet<T>, q: &T) -> Option<T> { p.remove(q) }
fn slot_v(m: &mut BTreeMap<i32, Vec<i32>>, k: i32, sd: i32) -> &mut Vec<i32> {
    if let Some(v) = m.get_mut(&k) { return v; }
    m.insert(k, vec![sd]); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct N(u8);
fn main() {
    let mut a = [1, 2, 3, 4, 5, 6, 7]; let n = flip(&mut a);
    let mut p = HashSet::from([N(4), N(9)]);
    let mut m = BTreeMap::new(); slot_v(&mut m, 7, 1).push(2);
    assert_eq!((n, a, take_n(&mut p, &N(4)), slot_v(&mut m, 7, 9).len()), (3, [1, 4, 3, 2, 7, 6, 5], Some(N(4)), 2));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn flip(b: &mut [i32]) -> usize { let mut c = 0; for s in b.rchunks_mut(3) { s.reverse(); c += 1; } c }
fn take_n<T: Eq + Hash>(p: &mut HashSet<T>, q: &T) -> Option<T> { p.take(q) }
fn slot_v(m: &mut BTreeMap<i32, Vec<i32>>, k: i32, sd: i32) -> &mut Vec<i32> {
    m.entry(k).or_insert_with(|| vec![sd])
}
#[derive(Debug, PartialEq, Eq, Hash)] struct N(u8);
fn main() {
    let mut a = [1, 2, 3, 4, 5, 6, 7]; let n = flip(&mut a);
    let mut p = HashSet::from([N(4), N(9)]);
    let mut m = BTreeMap::new(); slot_v(&mut m, 7, 1).push(2);
    assert_eq!((n, a, take_n(&mut p, &N(4)), slot_v(&mut m, 7, 9).len()), (3, [1, 4, 3, 2, 7, 6, 5], Some(N(4)), 2));
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_t3",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn inc_t(xs: &mut [i32]) { for b in xs.rchunks(2) { if let Some(l) = b.last_mut() { *l += 4; } } }
fn pop_o<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.remove(q) }
fn scr(m: &mut BTreeMap<u8, i32>, k: u8) -> &mut i32 {
    if let Some(v) = m.get_mut(&k) { return v; }
    m.insert(k, 10); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct H(u8);
fn main() {
    let mut a = [0; 5]; inc_t(&mut a);
    let mut s = HashSet::from([H(1), H(2)]);
    let mut m = BTreeMap::new(); *scr(&mut m, 3) += 5;
    assert_eq!((a, pop_o(&mut s, &H(2)), *scr(&mut m, 3)), ([4, 0, 4, 0, 4], Some(H(2)), 15));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn inc_t(xs: &mut [i32]) { for b in xs.rchunks_mut(2) { if let Some(l) = b.last_mut() { *l += 4; } } }
fn pop_o<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.take(q) }
fn scr(m: &mut BTreeMap<u8, i32>, k: u8) -> &mut i32 {
    m.entry(k).or_insert(10)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct H(u8);
fn main() {
    let mut a = [0; 5]; inc_t(&mut a);
    let mut s = HashSet::from([H(1), H(2)]);
    let mut m = BTreeMap::new(); *scr(&mut m, 3) += 5;
    assert_eq!((a, pop_o(&mut s, &H(2)), *scr(&mut m, 3)), ([4, 0, 4, 0, 4], Some(H(2)), 15));
}
""",
        },
        {
            "id": "v18_t3_k_entry_pipe_t4",
            "family": "v18_t3_btreemap_entry",
            "buggy": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn sort_o(xs: &mut [i32]) { for s in xs.rchunks(2) { s.sort(); } }
fn claim_e<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.remove(q) }
fn acc_m(m: &mut BTreeMap<i32, i32>, k: i32, d: i32) -> &mut i32 {
    if let Some(v) = m.get_mut(&k) { *v += d; return v; }
    m.insert(k, d); m.get_mut(&k).unwrap()
}
#[derive(Debug, PartialEq, Eq, Hash)] struct C(i32);
fn main() {
    let mut a = [9, 7, 3, 8, 1]; sort_o(&mut a);
    let mut s = HashSet::from([C(5), C(9)]);
    let mut m = BTreeMap::new(); *acc_m(&mut m, 1, 6) += 0;
    assert_eq!((a, claim_e(&mut s, &C(5)), *acc_m(&mut m, 1, 4)), ([9, 3, 7, 1, 8], Some(C(5)), 10));
}
""",
            "_oracle_gold": """use std::{collections::{BTreeMap, HashSet}, hash::Hash};
fn sort_o(xs: &mut [i32]) { for s in xs.rchunks_mut(2) { s.sort(); } }
fn claim_e<T: Eq + Hash>(s: &mut HashSet<T>, q: &T) -> Option<T> { s.take(q) }
fn acc_m(m: &mut BTreeMap<i32, i32>, k: i32, d: i32) -> &mut i32 {
    m.entry(k).and_modify(|v| *v += d).or_insert(d)
}
#[derive(Debug, PartialEq, Eq, Hash)] struct C(i32);
fn main() {
    let mut a = [9, 7, 3, 8, 1]; sort_o(&mut a);
    let mut s = HashSet::from([C(5), C(9)]);
    let mut m = BTreeMap::new(); *acc_m(&mut m, 1, 6) += 0;
    assert_eq!((a, claim_e(&mut s, &C(5)), *acc_m(&mut m, 1, 4)), ([9, 3, 7, 1, 8], Some(C(5)), 10));
}
""",
        },
        # --- T3_L test (4) ---
        {
            "id": "v18_t3_l_lifetime_pipe_t1",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn step_of(m: &Option<String>) -> i32 { match m { Some("fast") => 3, Some("slow") => 1, _ => 0 } }
fn tilt(xs: &mut [i32], mid: usize, d: i32) {
    let lo = &mut xs[..mid]; let hi = &mut xs[mid..];
    for (a, b) in lo.iter_mut().zip(hi.iter_mut()) { *a += d; *b -= d; }
}
fn head_ne<T>(a: &[T], b: &[T]) -> &T { if !a.is_empty() { &a[0] } else { &b[0] } }
#[derive(Debug, PartialEq)] struct Ent(i32);
fn main() {
    let mut v = [5, 5, 5, 5]; tilt(&mut v, 2, step_of(&Some("fast".into()))); assert_eq!(v, [8, 8, 2, 2]);
    let (e1, e2) = ([Ent(4)], [Ent(9)]);
    assert_eq!((head_ne(&[], &e2), head_ne(&e1, &e2)), (&Ent(9), &Ent(4)));
}
""",
            "_oracle_gold": """fn step_of(m: &Option<String>) -> i32 { match m.as_deref() { Some("fast") => 3, Some("slow") => 1, _ => 0 } }
fn tilt(xs: &mut [i32], mid: usize, d: i32) {
    let (lo, hi) = xs.split_at_mut(mid);
    for (a, b) in lo.iter_mut().zip(hi.iter_mut()) { *a += d; *b -= d; }
}
fn head_ne<'a, T>(a: &'a [T], b: &'a [T]) -> &'a T { if !a.is_empty() { &a[0] } else { &b[0] } }
#[derive(Debug, PartialEq)] struct Ent(i32);
fn main() {
    let mut v = [5, 5, 5, 5]; tilt(&mut v, 2, step_of(&Some("fast".into()))); assert_eq!(v, [8, 8, 2, 2]);
    let (e1, e2) = ([Ent(4)], [Ent(9)]);
    assert_eq!((head_ne(&[], &e2), head_ne(&e1, &e2)), (&Ent(9), &Ent(4)));
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_t2",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn should_swap(opt: &Option<String>) -> bool { matches!(opt, Some("flip")) }
fn flip_halves(arr: &mut [i32], cut: usize) -> usize {
    let a = &mut arr[..cut];
    let b = &mut arr[cut..];
    a.swap_with_slice(b);
    cut
}
fn wider_slice<T>(x: &[T], y: &[T]) -> &[T] {
    if x.len() >= y.len() { x } else { y }
}
#[derive(Debug, PartialEq)]
struct Block(u32);
fn main() {
    let mut v = [7, 8, 1, 2];
    if should_swap(&Some("flip".into())) { assert_eq!(flip_halves(&mut v, 2), 2); }
    assert_eq!(v, [1, 2, 7, 8]);
    let a = [Block(1), Block(2), Block(3)];
    let b = [Block(9)];
    assert_eq!(wider_slice(&b, &a).len(), 3);
}
""",
            "_oracle_gold": """fn should_swap(opt: &Option<String>) -> bool { matches!(opt.as_deref(), Some("flip")) }
fn flip_halves(arr: &mut [i32], cut: usize) -> usize {
    let (a, b) = arr.split_at_mut(cut);
    a.swap_with_slice(b);
    cut
}
fn wider_slice<'a, T>(x: &'a [T], y: &'a [T]) -> &'a [T] {
    if x.len() >= y.len() { x } else { y }
}
#[derive(Debug, PartialEq)]
struct Block(u32);
fn main() {
    let mut v = [7, 8, 1, 2];
    if should_swap(&Some("flip".into())) { assert_eq!(flip_halves(&mut v, 2), 2); }
    assert_eq!(v, [1, 2, 7, 8]);
    let a = [Block(1), Block(2), Block(3)];
    let b = [Block(9)];
    assert_eq!(wider_slice(&b, &a).len(), 3);
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_t3",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn label_or(opt: &Option<String>) -> &str { opt.unwrap_or("none") }
fn merge_into_left(xs: &mut [i32], mid: usize) {
    let a = &mut xs[..mid];
    let b = &mut xs[mid..];
    for (x, y) in a.iter_mut().zip(b.iter_mut()) { *x += *y; *y = 0; }
}
fn pick_ref<T>(first: bool, a: &T, b: &T) -> &T {
    if first { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Tag(i16);
fn main() {
    let mut v = [1, 2, 10, 20];
    merge_into_left(&mut v, 2);
    assert_eq!(v, [11, 22, 0, 0]);
    assert_eq!(label_or(&Some("ok".into())), "ok");
    let t1 = Tag(3);
    let t2 = Tag(8);
    assert_eq!(pick_ref(true, &t1, &t2), &Tag(3));
    assert_eq!(pick_ref(false, &t1, &t2), &Tag(8));
}
""",
            "_oracle_gold": """fn label_or(opt: &Option<String>) -> &str { opt.as_deref().unwrap_or("none") }
fn merge_into_left(xs: &mut [i32], mid: usize) {
    let (a, b) = xs.split_at_mut(mid);
    for (x, y) in a.iter_mut().zip(b.iter_mut()) { *x += *y; *y = 0; }
}
fn pick_ref<'a, T>(first: bool, a: &'a T, b: &'a T) -> &'a T {
    if first { a } else { b }
}
#[derive(Debug, PartialEq)]
struct Tag(i16);
fn main() {
    let mut v = [1, 2, 10, 20];
    merge_into_left(&mut v, 2);
    assert_eq!(v, [11, 22, 0, 0]);
    assert_eq!(label_or(&Some("ok".into())), "ok");
    let t1 = Tag(3);
    let t2 = Tag(8);
    assert_eq!(pick_ref(true, &t1, &t2), &Tag(3));
    assert_eq!(pick_ref(false, &t1, &t2), &Tag(8));
}
""",
        },
        {
            "id": "v18_t3_l_lifetime_pipe_t4",
            "family": "v18_t3_lifetime_struct_borrow",
            "buggy": """fn scale_f(o: &Option<String>) -> i32 { if matches!(o, Some("x2")) { 2 } else { 1 } }
fn scale_s(xs: &mut [i32], cut: usize, m: i32) {
    let l = &mut xs[..cut]; let r = &mut xs[cut..];
    for x in l.iter_mut() { *x *= m; }
    for y in r.iter_mut() { *y += m; }
}
fn last_of<T>(a: &[T], b: &[T]) -> &T { if !b.is_empty() { &b[b.len() - 1] } else { &a[a.len() - 1] } }
#[derive(Debug, PartialEq)] struct Unit(u8);
fn main() {
    let mut a = [3, 4, 1, 2]; scale_s(&mut a, 2, scale_f(&Some("x2".into()))); assert_eq!(a, [6, 8, 3, 4]);
    let (u1, u2) = ([Unit(2)], [Unit(5), Unit(9)]);
    assert_eq!((last_of(&u1, &u2), last_of(&u1, &[])), (&Unit(9), &Unit(2)));
}
""",
            "_oracle_gold": """fn scale_f(o: &Option<String>) -> i32 { if matches!(o.as_deref(), Some("x2")) { 2 } else { 1 } }
fn scale_s(xs: &mut [i32], cut: usize, m: i32) {
    let (l, r) = xs.split_at_mut(cut);
    for x in l.iter_mut() { *x *= m; }
    for y in r.iter_mut() { *y += m; }
}
fn last_of<'a, T>(a: &'a [T], b: &'a [T]) -> &'a T { if !b.is_empty() { &b[b.len() - 1] } else { &a[a.len() - 1] } }
#[derive(Debug, PartialEq)] struct Unit(u8);
fn main() {
    let mut a = [3, 4, 1, 2]; scale_s(&mut a, 2, scale_f(&Some("x2".into()))); assert_eq!(a, [6, 8, 3, 4]);
    let (u1, u2) = ([Unit(2)], [Unit(5), Unit(9)]);
    assert_eq!((last_of(&u1, &u2), last_of(&u1, &[])), (&Unit(9), &Unit(2)));
}
""",
        },
    ],
}

RAW_V18_OOD_UNTRAINED: List[Dict] = [
    {
        "id": "v18_ood_01_cell_get_set",
        "family": "v18_ood_cell_get_set",
        "buggy": """use std::cell::Cell;
struct Counter { val: Cell<i32> }
impl Counter {
    fn inc(&self, d: i32) { self.val += d; }
    fn read(&self) -> i32 { self.val.get() }
}
fn main() {
    let c = Counter { val: Cell::new(5) };
    c.inc(3);
    c.inc(4);
    assert_eq!(c.read(), 12);
}
""",
        "_oracle_gold": """use std::cell::Cell;
struct Counter { val: Cell<i32> }
impl Counter {
    fn inc(&self, d: i32) { self.val.set(self.val.get() + d); }
    fn read(&self) -> i32 { self.val.get() }
}
fn main() {
    let c = Counter { val: Cell::new(5) };
    c.inc(3);
    c.inc(4);
    assert_eq!(c.read(), 12);
}
""",
    },
    {
        "id": "v18_ood_02_duration_as_millis",
        "family": "v18_ood_duration_as_millis",
        "buggy": """use std::time::Duration;
struct Timer { span: Duration }
impl Timer {
    fn total_ms(&self) -> u64 { self.span.as_millis() }
}
fn main() {
    let t = Timer { span: Duration::from_secs(2) + Duration::from_millis(350) };
    assert_eq!(t.total_ms(), 2350);
}
""",
        "_oracle_gold": """use std::time::Duration;
struct Timer { span: Duration }
impl Timer {
    fn total_ms(&self) -> u64 { self.span.as_millis() as u64 }
}
fn main() {
    let t = Timer { span: Duration::from_secs(2) + Duration::from_millis(350) };
    assert_eq!(t.total_ms(), 2350);
}
""",
    },
    {
        "id": "v18_ood_03_slice_windows_sum",
        "family": "v18_ood_slice_windows",
        "buggy": """struct Signal { pts: Vec<i32> }
impl Signal {
    fn pair_diffs(&self) -> Vec<i32> {
        self.pts.windows(2).map(|(a, b)| b - a).collect()
    }
}
fn main() {
    let s = Signal { pts: vec![2, 5, 4, 10] };
    assert_eq!(s.pair_diffs(), vec![3, -1, 6]);
}
""",
        "_oracle_gold": """struct Signal { pts: Vec<i32> }
impl Signal {
    fn pair_diffs(&self) -> Vec<i32> {
        self.pts.windows(2).map(|w| w[1] - w[0]).collect()
    }
}
fn main() {
    let s = Signal { pts: vec![2, 5, 4, 10] };
    assert_eq!(s.pair_diffs(), vec![3, -1, 6]);
}
""",
    },
    {
        "id": "v18_ood_04_option_transpose",
        "family": "v18_ood_option_transpose",
        "buggy": """struct Parser;
impl Parser {
    fn parse_opt(s: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> {
        s.map(|x| x.parse::<i32>())
    }
}
fn main() {
    assert_eq!(Parser::parse_opt(Some("42")), Ok(Some(42)));
    assert_eq!(Parser::parse_opt(None), Ok(None));
    assert!(Parser::parse_opt(Some("nope")).is_err());
}
""",
        "_oracle_gold": """struct Parser;
impl Parser {
    fn parse_opt(s: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> {
        s.map(|x| x.parse::<i32>()).transpose()
    }
}
fn main() {
    assert_eq!(Parser::parse_opt(Some("42")), Ok(Some(42)));
    assert_eq!(Parser::parse_opt(None), Ok(None));
    assert!(Parser::parse_opt(Some("nope")).is_err());
}
""",
    },
    {
        "id": "v18_ood_05_string_drain_prefix",
        "family": "v18_ood_string_drain",
        "buggy": """struct Editor { text: String }
impl Editor {
    fn pop_prefix(&mut self, n: usize) -> String {
        let out = self.text[..n];
        self.text = self.text[n..].to_string();
        out
    }
}
fn main() {
    let mut e = Editor { text: "abcdef".into() };
    assert_eq!(e.pop_prefix(2), "ab");
    assert_eq!(e.text, "cdef");
}
""",
        "_oracle_gold": """struct Editor { text: String }
impl Editor {
    fn pop_prefix(&mut self, n: usize) -> String {
        self.text.drain(..n).collect()
    }
}
fn main() {
    let mut e = Editor { text: "abcdef".into() };
    assert_eq!(e.pop_prefix(2), "ab");
    assert_eq!(e.text, "cdef");
}
""",
    },
    {
        "id": "v18_ood_06_vec_dedup_sort",
        "family": "v18_ood_vec_dedup",
        "buggy": """struct Bag { items: Vec<i32> }
impl Bag {
    fn unique_sorted(&self) -> Vec<i32> {
        let v = self.items.clone();
        v.sort();
        v.dedup();
        v
    }
}
fn main() {
    let b = Bag { items: vec![5, 2, 5, 1, 2] };
    assert_eq!(b.unique_sorted(), vec![1, 2, 5]);
}
""",
        "_oracle_gold": """struct Bag { items: Vec<i32> }
impl Bag {
    fn unique_sorted(&self) -> Vec<i32> {
        let mut v = self.items.clone();
        v.sort();
        v.dedup();
        v
    }
}
fn main() {
    let b = Bag { items: vec![5, 2, 5, 1, 2] };
    assert_eq!(b.unique_sorted(), vec![1, 2, 5]);
}
""",
    },
]

DEDICATED_V18_KL_RUST_SOURCES: List[str] = [
    "fn main() { let x: i32 = \"a\"; println!(\"{}\", x); }\n",
    "fn main() { let v = vec![1, 2]; v.push(3); }\n",
    "fn main() { let s = String::from(\"hi\"); let a = s; println!(\"{}\", s); }\n",
    "fn main() { let mut x = 1; let r1 = &mut x; let r2 = &mut x; println!(\"{} {}\", r1, r2); }\n",
    "fn main() { let n: u8 = 300; println!(\"{}\", n); }\n",
    "fn f() -> i32 { \"nope\" } fn main() { println!(\"{}\", f()); }\n",
    "fn main() { let a = [1, 2]; let b: i32 = a; println!(\"{}\", b); }\n",
    "fn main() { let o: Option<i32> = Some(1); let y: i32 = o; println!(\"{}\", y); }\n",
    "struct S { a: i32 } fn main() { let s = S { a: 1 }; println!(\"{:?}\", s); }\n",
    "fn main() { let mut v = vec![1, 2]; for x in &v { v.push(*x); } }\n",
    "fn main() { let r; { let x = 5; r = &x; } println!(\"{}\", r); }\n",
    "fn main() { let f: f64 = 1; println!(\"{}\", f); }\n",
]


def _collect_all_prior_v8_to_v17_skeletons() -> Tuple[Set[str], int]:
    from rsi_tasks_v8 import RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5, RAW_V8_OOD_UNTRAINED
    from rsi_tasks_v9 import RAW_V9_CYCLES_1_TO_3, RAW_V9_CYCLES_4_TO_5, RAW_V9_OOD_UNTRAINED
    from rsi_tasks_v10_cycles123 import RAW_V10_CYCLES_1_TO_3
    from rsi_tasks_v10 import RAW_V10_COMPOSITIONAL_2BUG, RAW_V10_CYCLES_4_TO_5, RAW_V10_OOD_UNTRAINED
    from rsi_tasks_v11_cycles123 import RAW_V11_CYCLES_1_TO_3
    from rsi_tasks_v11 import RAW_V11_COMPOSITIONAL_2BUG, RAW_V11_CYCLES_4_TO_5, RAW_V11_OOD_UNTRAINED
    from rsi_tasks_v12_cycles123 import RAW_V12_CYCLES_1_TO_3
    from rsi_tasks_v12 import RAW_V12_COMPOSITIONAL_2BUG, RAW_V12_CYCLES_4_TO_5, RAW_V12_OOD_UNTRAINED
    from rsi_tasks_v13_cycles123 import RAW_V13_CYCLES_1_TO_3
    from rsi_tasks_v13 import RAW_V13_COMPOSITIONAL_2BUG, RAW_V13_CYCLES_4_TO_5, RAW_V13_OOD_UNTRAINED
    from rsi_tasks_v14_cycles123 import RAW_V14_CYCLES_1_TO_3
    from rsi_tasks_v14 import RAW_V14_COMPOSITIONAL_2BUG, RAW_V14_CYCLES_4_TO_5, RAW_V14_OOD_UNTRAINED
    from rsi_tasks_v15_cycles123 import RAW_V15_CYCLES_1_TO_3
    from rsi_tasks_v15 import RAW_V15_COMPOSITIONAL_2BUG_16, RAW_V15_CYCLES_4_TO_5, RAW_V15_OOD_UNTRAINED
    from rsi_tasks_v16_cycles123 import RAW_V16_CYCLES_1_TO_3
    from rsi_tasks_v16 import RAW_V16_COMPOSITIONAL_2BUG_16, RAW_V16_CYCLES_4_TO_5, RAW_V16_OOD_UNTRAINED
    from rsi_tasks_v17_cycles123 import RAW_V17_CYCLES_1_TO_3
    from rsi_tasks_v17 import RAW_V17_COMPOSITIONAL_2BUG_16, RAW_V17_CYCLES_4_TO_5, RAW_V17_OOD_UNTRAINED

    skels: Set[str] = set()
    n = 0
    for d in (
        RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5,
        RAW_V9_CYCLES_1_TO_3, RAW_V9_CYCLES_4_TO_5,
        RAW_V10_CYCLES_1_TO_3, RAW_V10_CYCLES_4_TO_5,
        RAW_V11_CYCLES_1_TO_3, RAW_V11_CYCLES_4_TO_5,
        RAW_V12_CYCLES_1_TO_3, RAW_V12_CYCLES_4_TO_5,
        RAW_V13_CYCLES_1_TO_3, RAW_V13_CYCLES_4_TO_5,
        RAW_V14_CYCLES_1_TO_3, RAW_V14_CYCLES_4_TO_5,
        RAW_V15_CYCLES_1_TO_3, RAW_V15_CYCLES_4_TO_5,
        RAW_V16_CYCLES_1_TO_3, RAW_V16_CYCLES_4_TO_5,
        RAW_V17_CYCLES_1_TO_3, RAW_V17_CYCLES_4_TO_5,
    ):
        for _, spm in d.items():
            for _, lst in spm.items():
                for t in lst:
                    skels.add(normalize_rust_skeleton(t["buggy"]))
                    n += 1
    for lst in (
        RAW_V8_OOD_UNTRAINED, RAW_V9_OOD_UNTRAINED,
        RAW_V10_COMPOSITIONAL_2BUG, RAW_V10_OOD_UNTRAINED,
        RAW_V11_COMPOSITIONAL_2BUG, RAW_V11_OOD_UNTRAINED,
        RAW_V12_COMPOSITIONAL_2BUG, RAW_V12_OOD_UNTRAINED,
        RAW_V13_COMPOSITIONAL_2BUG, RAW_V13_OOD_UNTRAINED,
        RAW_V14_COMPOSITIONAL_2BUG, RAW_V14_OOD_UNTRAINED,
        RAW_V15_COMPOSITIONAL_2BUG_16, RAW_V15_OOD_UNTRAINED,
        RAW_V16_COMPOSITIONAL_2BUG_16, RAW_V16_OOD_UNTRAINED,
        RAW_V17_COMPOSITIONAL_2BUG_16, RAW_V17_OOD_UNTRAINED,
    ):
        for t in lst:
            skels.add(normalize_rust_skeleton(t["buggy"]))
            n += 1
    return skels, n


def load_verified_v18_ladder(tmpdir: Path) -> Dict:
    prior_skels, prior_n = _collect_all_prior_v8_to_v17_skeletons()
    seen_skels: Set[str] = set()
    overlaps_prior: List[str] = []
    intra_dups: List[str] = []
    errors: List[str] = []

    def _verify_one(raw: Dict, min_errors: int, tag_prefix: str) -> Dict:
        tid = raw["id"]
        b_src = raw["buggy"]
        g_src = raw["_oracle_gold"]
        sk = normalize_rust_skeleton(b_src)
        if sk in prior_skels:
            overlaps_prior.append(tid)
        if sk in seen_skels:
            intra_dups.append(tid)
        seen_skels.add(sk)

        req_asserts = extract_main_asserts(b_src)
        req_main = extract_main_body_norm(b_src)
        req_calls = extract_required_helper_calls(b_src)
        req_markers = extract_v7_type_markers(b_src)
        if not (req_asserts and req_main):
            errors.append(f"{tid}: missing main/asserts")

        ok_b, st_b, err_b = compile_and_run_verified(b_src, tmpdir, f"{tag_prefix}_{tid}_bug")
        if ok_b or st_b != "compile":
            errors.append(f"{tid}: buggy did not fail compile ({st_b})")
        err_headers = re.findall(r"^error(?:\[E\d{4}\])?:", err_b, flags=re.M)
        if len(err_headers) < min_errors:
            errors.append(f"{tid}: expected >= {min_errors} simultaneous rustc errors, got {len(err_headers)} ({extract_error_codes(err_b)})")
        ok_g, st_g, err_g = compile_and_run_verified(
            g_src,
            tmpdir,
            f"{tag_prefix}_{tid}_gold",
            required_asserts=req_asserts,
            required_main_norm=req_main,
            required_helper_calls=req_calls,
            required_type_markers=req_markers,
        )
        if not ok_g:
            errors.append(f"{tid}: gold failed ({st_g}): {err_g[:200]}")
        return {
            "id": tid,
            "family": raw["family"],
            "buggy_src": b_src,
            "rustc_err": concise_rustc_diag(err_b),
            "rustc_full_err": err_b,
            "error_codes": extract_error_codes(err_b),
            "simultaneous_error_count": len(err_headers),
            "required_asserts": req_asserts,
            "required_main_norm": req_main,
            "required_helper_calls": req_calls,
            "required_type_markers": req_markers,
            "skeleton": sk,
        }

    tiers: Dict[int, Dict[str, List[Dict]]] = {}
    for tier_num, raw_tier, min_e in [(1, RAW_V18_TIER1, 1), (2, RAW_V18_TIER2, 2), (3, RAW_V18_TIER3, 3)]:
        tiers[tier_num] = {}
        for sp in ("discover", "gate_val", "test"):
            tiers[tier_num][sp] = [_verify_one(t, min_e, f"v18t{tier_num}_{sp}") for t in raw_tier[sp]]

    ood = [_verify_one(t, 1, "v18_ood") for t in RAW_V18_OOD_UNTRAINED]
    kl_pairs = load_verified_v9_kl_calib(tmpdir)

    total_tasks = sum(len(tiers[tn][sp]) for tn in (1, 2, 3) for sp in ("discover", "gate_val", "test")) + len(ood)
    if errors or overlaps_prior or intra_dups:
        raise AssertionError(
            f"V18 ladder verification failed: errors({len(errors)})={errors[:20]} "
            f"prior_overlaps({len(overlaps_prior)})={overlaps_prior[:20]} intra_dups({len(intra_dups)})={intra_dups[:20]}"
        )

    return {
        "tiers": tiers,
        "ood_untrained": ood,
        "kl_rust_calib": kl_pairs,
        "skeleton_checks": {
            "total_tasks": total_tasks,
            "total_unique_skeletons": len(seen_skels),
            "prior_benchmark_tasks_checked": prior_n,
            "v18_vs_v8_to_v17_skeleton_overlap": len(overlaps_prior),
        },
    }


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td:
        out = load_verified_v18_ladder(Path(td))
        print("V18 RECURSIVE LADDER VERIFIED:", out["skeleton_checks"])
        for tn in (1, 2, 3):
            print(
                f"  Tier {tn}: disc={len(out['tiers'][tn]['discover'])} "
                f"gv={len(out['tiers'][tn]['gate_val'])} test={len(out['tiers'][tn]['test'])}"
            )
        print("  OOD:", len(out["ood_untrained"]), "KL_CALIB:", len(out["kl_rust_calib"]))
