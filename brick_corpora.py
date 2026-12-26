"""Curated Rust compiler-verified corpora for forging new `.kfbrick` domain experts.

Strictly non-overlapping with V21 Brick A (slice/vec/map mutability) and Brick B (RefCell/Cow/OnceCell/Cell):
  - `concurrency`      (Brick C): Arc<Mutex<T>>, mpsc channels, std::thread::scope, AtomicUsize/AtomicBool
  - `traits_lifetimes` (Brick D): explicit 'a lifetimes, Box<dyn Trait> dispatch, From/? error conversion, generic bounds

Every task is validated live by `sandbox_v2.compile_and_run_verified_v2` (must fail `rustc` cleanly before discovery).
"""
from __future__ import annotations

from typing import Dict, List

CONCURRENCY_CORPUS: Dict[str, List[Dict[str, str]]] = {
    "discover": [
        # --- c1_arc_mutex (3 discover) ---
        {
            "id": "fc_c1_arc_mutex_d1",
            "family": "fc_c1_arc_mutex",
            "buggy": """use std::sync::{Arc, Mutex};
use std::thread;

pub fn parallel_accumulate(n: usize) -> usize {
    let total = Mutex::new(0usize);
    let mut handles = Vec::new();
    for i in 1..=n {
        handles.push(thread::spawn(move || {
            let mut g = total.lock().unwrap();
            *g += i;
        }));
    }
    for h in handles { h.join().unwrap(); }
    *total.lock().unwrap()
}

fn main() {
    assert_eq!(parallel_accumulate(5), 15);
    assert_eq!(parallel_accumulate(10), 55);
}
""",
        },
        {
            "id": "fc_c1_arc_mutex_d2",
            "family": "fc_c1_arc_mutex",
            "buggy": """use std::sync::{Arc, Mutex};
use std::thread;

pub fn collect_squares(nums: Vec<i32>) -> Vec<i32> {
    let out = Arc::new(Mutex::new(Vec::new()));
    let mut handles = Vec::new();
    for x in nums {
        handles.push(thread::spawn(move || {
            out.lock().unwrap().push(x * x);
        }));
    }
    for h in handles { h.join().unwrap(); }
    let mut v = out.lock().unwrap().clone();
    v.sort();
    v
}

fn main() {
    assert_eq!(collect_squares(vec![3, 1, 2]), vec![1, 4, 9]);
}
""",
        },
        {
            "id": "fc_c1_arc_mutex_d3",
            "family": "fc_c1_arc_mutex",
            "buggy": """use std::collections::BTreeMap;
use std::sync::{Arc, Mutex};
use std::thread;

pub fn count_lengths(words: Vec<String>) -> BTreeMap<usize, usize> {
    let map = Arc::new(Mutex::new(BTreeMap::new()));
    let mut handles = Vec::new();
    for w in words {
        handles.push(thread::spawn(move || {
            let mut m = map.lock().unwrap();
            *m.entry(w.len()).or_insert(0) += 1;
        }));
    }
    for h in handles { h.join().unwrap(); }
    map.lock().unwrap().clone()
}

fn main() {
    let m = count_lengths(vec!["a".into(), "bb".into(), "c".into()]);
    assert_eq!(m.get(&1), Some(&2));
    assert_eq!(m.get(&2), Some(&1));
}
""",
        },
        # --- c2_mpsc_channel (3 discover) ---
        {
            "id": "fc_c2_mpsc_d1",
            "family": "fc_c2_mpsc",
            "buggy": """use std::sync::mpsc;
use std::thread;

pub fn fan_in_sum(chunks: Vec<Vec<i32>>) -> i32 {
    let (tx, rx) = mpsc::channel();
    for chunk in chunks {
        thread::spawn(move || {
            let s: i32 = chunk.into_iter().sum();
            tx.send(s).unwrap();
        });
    }
    drop(tx);
    rx.iter().sum()
}

fn main() {
    assert_eq!(fan_in_sum(vec![vec![1, 2], vec![3, 4], vec![5]]), 15);
}
""",
        },
        {
            "id": "fc_c2_mpsc_d2",
            "family": "fc_c2_mpsc",
            "buggy": """use std::sync::mpsc;
use std::thread;

pub fn gather_labels(n: usize) -> Vec<String> {
    let (tx, rx) = mpsc::channel();
    let mut handles = Vec::new();
    for i in 0..n {
        handles.push(thread::spawn(move || {
            tx.send(format!("w{}", i)).unwrap();
        }));
    }
    for h in handles { h.join().unwrap(); }
    drop(tx);
    let mut out: Vec<String> = rx.iter().collect();
    out.sort();
    out
}

fn main() {
    assert_eq!(gather_labels(3), vec!["w0", "w1", "w2"]);
}
""",
        },
        {
            "id": "fc_c2_mpsc_d3",
            "family": "fc_c2_mpsc",
            "buggy": """use std::sync::mpsc;
use std::thread;

pub fn parallel_max(groups: Vec<Vec<i32>>) -> Option<i32> {
    let (tx, rx) = mpsc::channel();
    for g in groups {
        thread::spawn(move || {
            if let Some(m) = g.into_iter().max() {
                tx.send(m).unwrap();
            }
        });
    }
    drop(tx);
    rx.iter().max()
}

fn main() {
    assert_eq!(parallel_max(vec![vec![2, 9], vec![4, 1], vec![7]]), Some(9));
}
""",
        },
        # --- c3_thread_scope (3 discover) ---
        {
            "id": "fc_c3_scope_d1",
            "family": "fc_c3_scope",
            "buggy": """use std::thread;

pub fn split_sum(data: &[i32]) -> i32 {
    let mid = data.len() / 2;
    let (left, right) = data.split_at(mid);
    let h1 = thread::spawn(|| left.iter().sum::<i32>());
    let h2 = thread::spawn(|| right.iter().sum::<i32>());
    h1.join().unwrap() + h2.join().unwrap()
}

fn main() {
    assert_eq!(split_sum(&[1, 2, 3, 4, 5, 6]), 21);
}
""",
        },
        {
            "id": "fc_c3_scope_d2",
            "family": "fc_c3_scope",
            "buggy": """use std::thread;

pub fn count_matching(items: &[String], needle: &str) -> usize {
    let mid = items.len() / 2;
    let (a, b) = items.split_at(mid);
    let h1 = thread::spawn(|| a.iter().filter(|s| s.contains(needle)).count());
    let h2 = thread::spawn(|| b.iter().filter(|s| s.contains(needle)).count());
    h1.join().unwrap() + h2.join().unwrap()
}

fn main() {
    let v = vec!["rust".into(), "cargo".into(), "rustc".into(), "clippy".into()];
    assert_eq!(count_matching(&v, "rust"), 2);
}
""",
        },
        {
            "id": "fc_c3_scope_d3",
            "family": "fc_c3_scope",
            "buggy": """use std::thread;

pub fn parallel_scale_in_place(vals: &mut [i32], factor: i32) {
    let mid = vals.len() / 2;
    let (left, right) = vals.split_at_mut(mid);
    let h1 = thread::spawn(|| {
        for x in left.iter_mut() { *x *= factor; }
    });
    let h2 = thread::spawn(|| {
        for x in right.iter_mut() { *x *= factor; }
    });
    h1.join().unwrap();
    h2.join().unwrap();
}

fn main() {
    let mut v = vec![1, 2, 3, 4];
    parallel_scale_in_place(&mut v, 3);
    assert_eq!(v, vec![3, 6, 9, 12]);
}
""",
        },
        # --- c4_atomic_ops (3 discover) ---
        {
            "id": "fc_c4_atomic_d1",
            "family": "fc_c4_atomic",
            "buggy": """use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

pub fn atomic_hits(workers: usize, per_worker: usize) -> usize {
    let counter = Arc::new(AtomicUsize::new(0));
    let mut handles = Vec::new();
    for _ in 0..workers {
        handles.push(thread::spawn(move || {
            for _ in 0..per_worker {
                counter.fetch_add(1, Ordering::SeqCst);
            }
        }));
    }
    for h in handles { h.join().unwrap(); }
    counter.load(Ordering::SeqCst)
}

fn main() {
    assert_eq!(atomic_hits(4, 25), 100);
}
""",
        },
        {
            "id": "fc_c4_atomic_d2",
            "family": "fc_c4_atomic",
            "buggy": """use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;

pub fn any_negative(chunks: Vec<Vec<i32>>) -> bool {
    let found = Arc::new(AtomicBool::new(false));
    let mut handles = Vec::new();
    for c in chunks {
        handles.push(thread::spawn(move || {
            if c.iter().any(|&v| v < 0) {
                found.store(true, Ordering::SeqCst);
            }
        }));
    }
    for h in handles { h.join().unwrap(); }
    found.load(Ordering::SeqCst)
}

fn main() {
    assert!(any_negative(vec![vec![1, 2], vec![3, -1]]));
    assert!(!any_negative(vec![vec![1, 2], vec![3, 4]]));
}
""",
        },
        {
            "id": "fc_c4_atomic_d3",
            "family": "fc_c4_atomic",
            "buggy": """use std::sync::Arc;
use std::sync::atomic::{AtomicI64, Ordering};
use std::thread;

pub fn atomic_balance(deltas: Vec<i64>) -> i64 {
    let bal = Arc::new(AtomicI64::new(0));
    let mut handles = Vec::new();
    for d in deltas {
        handles.push(thread::spawn(move || {
            bal.fetch_add(d, Ordering::SeqCst);
        }));
    }
    for h in handles { h.join().unwrap(); }
    bal.load(Ordering::SeqCst)
}

fn main() {
    assert_eq!(atomic_balance(vec![10, -3, 5, -2]), 10);
}
""",
        },
    ],
    "test": [
        {
            "id": "fc_c1_arc_mutex_t1",
            "family": "fc_c1_arc_mutex",
            "buggy": """use std::sync::{Arc, Mutex};
use std::thread;

pub fn parallel_product_sum(pairs: Vec<(i32, i32)>) -> i32 {
    let acc = Mutex::new(0i32);
    let mut handles = Vec::new();
    for (a, b) in pairs {
        handles.push(thread::spawn(move || {
            *acc.lock().unwrap() += a * b;
        }));
    }
    for h in handles { h.join().unwrap(); }
    *acc.lock().unwrap()
}

fn main() {
    assert_eq!(parallel_product_sum(vec![(2, 3), (4, 5), (1, 7)]), 33);
}
""",
        },
        {
            "id": "fc_c1_arc_mutex_t2",
            "family": "fc_c1_arc_mutex",
            "buggy": """use std::sync::{Arc, Mutex};
use std::thread;

pub fn append_doubled(nums: Vec<i32>) -> Vec<i32> {
    let buf = Arc::new(Mutex::new(Vec::new()));
    let mut handles = Vec::new();
    for n in nums {
        handles.push(thread::spawn(move || {
            buf.lock().unwrap().push(n * 2);
        }));
    }
    for h in handles { h.join().unwrap(); }
    let mut v = buf.lock().unwrap().clone();
    v.sort();
    v
}

fn main() {
    assert_eq!(append_doubled(vec![5, 2, 4]), vec![4, 8, 10]);
}
""",
        },
        {
            "id": "fc_c2_mpsc_t1",
            "family": "fc_c2_mpsc",
            "buggy": """use std::sync::mpsc;
use std::thread;

pub fn collect_cubes(vals: Vec<i32>) -> Vec<i32> {
    let (tx, rx) = mpsc::channel();
    for v in vals {
        thread::spawn(move || {
            tx.send(v * v * v).unwrap();
        });
    }
    drop(tx);
    let mut out: Vec<i32> = rx.iter().collect();
    out.sort();
    out
}

fn main() {
    assert_eq!(collect_cubes(vec![3, 1, 2]), vec![1, 8, 27]);
}
""",
        },
        {
            "id": "fc_c2_mpsc_t2",
            "family": "fc_c2_mpsc",
            "buggy": """use std::sync::mpsc;
use std::thread;

pub fn channel_char_count(lines: Vec<String>) -> usize {
    let (tx, rx) = mpsc::channel();
    for line in lines {
        thread::spawn(move || {
            tx.send(line.chars().count()).unwrap();
        });
    }
    drop(tx);
    rx.iter().sum()
}

fn main() {
    assert_eq!(channel_char_count(vec!["rust".into(), "mcp".into(), "kf".into()]), 9);
}
""",
        },
        {
            "id": "fc_c3_scope_t1",
            "family": "fc_c3_scope",
            "buggy": """use std::thread;

pub fn parallel_min_max(nums: &[i32]) -> (i32, i32) {
    let h1 = thread::spawn(|| *nums.iter().min().unwrap());
    let h2 = thread::spawn(|| *nums.iter().max().unwrap());
    (h1.join().unwrap(), h2.join().unwrap())
}

fn main() {
    assert_eq!(parallel_min_max(&[7, 2, 19, -4, 8]), (-4, 19));
}
""",
        },
        {
            "id": "fc_c3_scope_t2",
            "family": "fc_c3_scope",
            "buggy": """use std::thread;

pub fn parallel_add_offset(nums: &mut [i32], delta: i32) {
    let mid = nums.len() / 2;
    let (a, b) = nums.split_at_mut(mid);
    let h1 = thread::spawn(|| { for x in a.iter_mut() { *x += delta; } });
    let h2 = thread::spawn(|| { for x in b.iter_mut() { *x += delta; } });
    h1.join().unwrap();
    h2.join().unwrap();
}

fn main() {
    let mut v = vec![10, 20, 30, 40];
    parallel_add_offset(&mut v, 5);
    assert_eq!(v, vec![15, 25, 35, 45]);
}
""",
        },
        {
            "id": "fc_c4_atomic_t1",
            "family": "fc_c4_atomic",
            "buggy": """use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

pub fn count_evens_atomic(chunks: Vec<Vec<i32>>) -> usize {
    let evens = Arc::new(AtomicUsize::new(0));
    let mut handles = Vec::new();
    for c in chunks {
        handles.push(thread::spawn(move || {
            let k = c.iter().filter(|&&x| x % 2 == 0).count();
            evens.fetch_add(k, Ordering::SeqCst);
        }));
    }
    for h in handles { h.join().unwrap(); }
    evens.load(Ordering::SeqCst)
}

fn main() {
    assert_eq!(count_evens_atomic(vec![vec![1, 2, 4], vec![5, 6]]), 3);
}
""",
        },
        {
            "id": "fc_c4_atomic_t2",
            "family": "fc_c4_atomic",
            "buggy": """use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;

pub fn all_positive_atomic(chunks: Vec<Vec<i32>>) -> bool {
    let ok = Arc::new(AtomicBool::new(true));
    let mut handles = Vec::new();
    for c in chunks {
        handles.push(thread::spawn(move || {
            if c.iter().any(|&x| x <= 0) {
                ok.store(false, Ordering::SeqCst);
            }
        }));
    }
    for h in handles { h.join().unwrap(); }
    ok.load(Ordering::SeqCst)
}

fn main() {
    assert!(all_positive_atomic(vec![vec![1, 2], vec![3]]));
    assert!(!all_positive_atomic(vec![vec![1, 0], vec![3]]));
}
""",
        },
    ],
}


TRAITS_LIFETIMES_CORPUS: Dict[str, List[Dict[str, str]]] = {
    "discover": [
        # --- d1_lifetime_struct (3 discover) ---
        {
            "id": "fd_d1_life_d1",
            "family": "fd_d1_lifetime",
            "buggy": """pub fn longer(a: &str, b: &str) -> &str {
    if a.len() >= b.len() { a } else { b }
}

fn main() {
    assert_eq!(longer("kingfisher", "rust"), "kingfisher");
    assert_eq!(longer("hi", "world"), "world");
}
""",
        },
        {
            "id": "fd_d1_life_d2",
            "family": "fd_d1_lifetime",
            "buggy": """pub struct SpanView {
    pub label: &str,
    pub body: &str,
}

impl SpanView {
    pub fn total_len(&self) -> usize {
        self.label.len() + self.body.len()
    }
}

fn main() {
    let s = SpanView { label: "k", body: "brick" };
    assert_eq!(s.total_len(), 6);
}
""",
        },
        {
            "id": "fd_d1_life_d3",
            "family": "fd_d1_lifetime",
            "buggy": """pub fn pick_non_empty(primary: &str, fallback: &str) -> &str {
    if !primary.is_empty() { primary } else { fallback }
}

fn main() {
    assert_eq!(pick_non_empty("", "default"), "default");
    assert_eq!(pick_non_empty("live", "default"), "live");
}
""",
        },
        # --- d2_dyn_trait (3 discover) ---
        {
            "id": "fd_d2_dyn_d1",
            "family": "fd_d2_dyn_trait",
            "buggy": """pub trait Cost {
    fn cost(&self) -> u32;
}

pub struct CpuJob(pub u32);
pub struct GpuJob(pub u32);

impl Cost for CpuJob { fn cost(&self) -> u32 { self.0 } }
impl Cost for GpuJob { fn cost(&self) -> u32 { self.0 * 4 } }

pub fn total_cost() -> u32 {
    let jobs: Vec<dyn Cost> = vec![CpuJob(3), GpuJob(2)];
    jobs.iter().map(|j| j.cost()).sum()
}

fn main() {
    assert_eq!(total_cost(), 11);
}
""",
        },
        {
            "id": "fd_d2_dyn_d2",
            "family": "fd_d2_dyn_trait",
            "buggy": """pub trait Formatter {
    fn render(&self, x: i32) -> String;
}

pub struct HexFmt;
pub struct DecFmt;

impl Formatter for HexFmt { fn render(&self, x: i32) -> String { format!("{:x}", x) } }
impl Formatter for DecFmt { fn render(&self, x: i32) -> String { format!("{}", x) } }

pub fn make_formatter(hex: bool) -> impl Formatter {
    if hex { HexFmt } else { DecFmt }
}

fn main() {
    assert_eq!(make_formatter(true).render(255), "ff");
    assert_eq!(make_formatter(false).render(255), "255");
}
""",
        },
        {
            "id": "fd_d2_dyn_d3",
            "family": "fd_d2_dyn_trait",
            "buggy": """pub trait Rule {
    fn check(&self, s: &str) -> bool;
}

pub struct MinLen(pub usize);
pub struct StartsWith(pub char);

impl Rule for MinLen { fn check(&self, s: &str) -> bool { s.len() >= self.0 } }
impl Rule for StartsWith { fn check(&self, s: &str) -> bool { s.starts_with(self.0) } }

pub fn passes_all(s: &str) -> bool {
    let rules = vec![MinLen(3), StartsWith('k')];
    rules.iter().all(|r| r.check(s))
}

fn main() {
    assert!(passes_all("kfbrick"));
    assert!(!passes_all("ab"));
}
""",
        },
        # --- d3_from_error (3 discover) ---
        {
            "id": "fd_d3_from_d1",
            "family": "fd_d3_from_error",
            "buggy": """use std::num::ParseIntError;

#[derive(Debug, PartialEq)]
pub enum CfgErr {
    Empty,
    BadInt(ParseIntError),
}

pub fn parse_port(raw: &str) -> Result<u16, CfgErr> {
    if raw.trim().is_empty() {
        return Err(CfgErr::Empty);
    }
    let port: u16 = raw.trim().parse()?;
    Ok(port)
}

fn main() {
    assert_eq!(parse_port("8765"), Ok(8765));
    assert_eq!(parse_port("  "), Err(CfgErr::Empty));
    assert!(matches!(parse_port("abc"), Err(CfgErr::BadInt(_))));
}
""",
        },
        {
            "id": "fd_d3_from_d2",
            "family": "fd_d3_from_error",
            "buggy": """use std::num::ParseIntError;

#[derive(Debug)]
pub enum SumErr {
    Parse(ParseIntError),
    Overflow,
}

pub fn sum_csv(s: &str) -> Result<i32, SumErr> {
    let mut acc: i32 = 0;
    for part in s.split(',') {
        let v: i32 = part.trim().parse()?;
        acc = acc.checked_add(v).ok_or(SumErr::Overflow)?;
    }
    Ok(acc)
}

fn main() {
    assert_eq!(sum_csv("10, 20, 30").unwrap(), 60);
    assert!(matches!(sum_csv("10, xx"), Err(SumErr::Parse(_))));
}
""",
        },
        {
            "id": "fd_d3_from_d3",
            "family": "fd_d3_from_error",
            "buggy": """use std::num::ParseFloatError;

#[derive(Debug)]
pub enum RateErr {
    BadFloat(ParseFloatError),
    Negative,
}

pub fn parse_positive_rate(s: &str) -> Result<f64, RateErr> {
    let v: f64 = s.trim().parse()?;
    if v < 0.0 { return Err(RateErr::Negative); }
    Ok(v)
}

fn main() {
    assert!((parse_positive_rate("2.5").unwrap() - 2.5).abs() < 1e-9);
    assert!(matches!(parse_positive_rate("-1.0"), Err(RateErr::Negative)));
    assert!(matches!(parse_positive_rate("nope"), Err(RateErr::BadFloat(_))));
}
""",
        },
        # --- d4_generic_bounds (3 discover) ---
        {
            "id": "fd_d4_bound_d1",
            "family": "fd_d4_generic_bounds",
            "buggy": """pub fn max_clone<T>(items: &[T]) -> Option<T> {
    let mut best = items.first()?.clone();
    for x in &items[1..] {
        if x > &best {
            best = x.clone();
        }
    }
    Some(best)
}

fn main() {
    assert_eq!(max_clone(&[3, 9, 4]), Some(9));
    assert_eq!(max_clone(&["a", "z", "m"]), Some("z"));
}
""",
        },
        {
            "id": "fd_d4_bound_d2",
            "family": "fd_d4_generic_bounds",
            "buggy": """use std::ops::Add;

pub fn pair_sum<T>(a: T, b: T) -> T {
    a + b
}

fn main() {
    assert_eq!(pair_sum(4i32, 9i32), 13);
    assert_eq!(pair_sum(1.5f64, 2.5f64), 4.0);
}
""",
        },
        {
            "id": "fd_d4_bound_d3",
            "family": "fd_d4_generic_bounds",
            "buggy": """use std::collections::HashMap;

pub fn frequencies<T>(items: &[T]) -> HashMap<T, usize> {
    let mut map = HashMap::new();
    for x in items {
        *map.entry(x.clone()).or_insert(0) += 1;
    }
    map
}

fn main() {
    let m = frequencies(&["a", "b", "a"]);
    assert_eq!(m.get("a"), Some(&2));
    assert_eq!(m.get("b"), Some(&1));
}
""",
        },
    ],
    "test": [
        {
            "id": "fd_d1_life_t1",
            "family": "fd_d1_lifetime",
            "buggy": """pub fn shorter(a: &str, b: &str) -> &str {
    if a.len() <= b.len() { a } else { b }
}

fn main() {
    assert_eq!(shorter("brick", "kf"), "kf");
    assert_eq!(shorter("a", "bcd"), "a");
}
""",
        },
        {
            "id": "fd_d1_life_t2",
            "family": "fd_d1_lifetime",
            "buggy": """pub struct KvPair {
    pub key: &str,
    pub val: &str,
}

impl KvPair {
    pub fn format_kv(&self) -> String {
        format!("{}={}", self.key, self.val)
    }
}

fn main() {
    let kv = KvPair { key: "mode", val: "zero_fp" };
    assert_eq!(kv.format_kv(), "mode=zero_fp");
}
""",
        },
        {
            "id": "fd_d2_dyn_t1",
            "family": "fd_d2_dyn_trait",
            "buggy": """pub trait Scorer {
    fn score(&self, x: i32) -> i32;
}

pub struct AddOne;
pub struct Double;

impl Scorer for AddOne { fn score(&self, x: i32) -> i32 { x + 1 } }
impl Scorer for Double { fn score(&self, x: i32) -> i32 { x * 2 } }

pub fn sum_scores(x: i32) -> i32 {
    let scorers: Vec<dyn Scorer> = vec![AddOne, Double];
    scorers.iter().map(|s| s.score(x)).sum()
}

fn main() {
    assert_eq!(sum_scores(5), 16);
}
""",
        },
        {
            "id": "fd_d2_dyn_t2",
            "family": "fd_d2_dyn_trait",
            "buggy": """pub trait Step {
    fn apply(&self, v: i32) -> i32;
}

pub struct Inc(pub i32);
pub struct Mul(pub i32);

impl Step for Inc { fn apply(&self, v: i32) -> i32 { v + self.0 } }
impl Step for Mul { fn apply(&self, v: i32) -> i32 { v * self.0 } }

pub fn build_step(mul: bool) -> impl Step {
    if mul { Mul(3) } else { Inc(3) }
}

fn main() {
    assert_eq!(build_step(true).apply(4), 12);
    assert_eq!(build_step(false).apply(4), 7);
}
""",
        },
        {
            "id": "fd_d3_from_t1",
            "family": "fd_d3_from_error",
            "buggy": """use std::num::ParseIntError;

#[derive(Debug, PartialEq)]
pub enum IdErr {
    Missing,
    Invalid(ParseIntError),
}

pub fn parse_id(s: &str) -> Result<u64, IdErr> {
    let stripped = s.strip_prefix("id:").ok_or(IdErr::Missing)?;
    let n: u64 = stripped.parse()?;
    Ok(n)
}

fn main() {
    assert_eq!(parse_id("id:42"), Ok(42));
    assert_eq!(parse_id("nope"), Err(IdErr::Missing));
    assert!(matches!(parse_id("id:xyz"), Err(IdErr::Invalid(_))));
}
""",
        },
        {
            "id": "fd_d3_from_t2",
            "family": "fd_d3_from_error",
            "buggy": """use std::num::ParseIntError;

#[derive(Debug)]
pub enum PairErr {
    NoColon,
    Int(ParseIntError),
}

pub fn parse_pair(s: &str) -> Result<(i32, i32), PairErr> {
    let (a, b) = s.split_once(':').ok_or(PairErr::NoColon)?;
    Ok((a.parse()?, b.parse()?))
}

fn main() {
    assert_eq!(parse_pair("3:7").unwrap(), (3, 7));
    assert!(matches!(parse_pair("37"), Err(PairErr::NoColon)));
    assert!(matches!(parse_pair("3:x"), Err(PairErr::Int(_))));
}
""",
        },
        {
            "id": "fd_d4_bound_t1",
            "family": "fd_d4_generic_bounds",
            "buggy": """pub fn min_clone<T>(items: &[T]) -> Option<T> {
    let mut best = items.first()?.clone();
    for x in &items[1..] {
        if x < &best {
            best = x.clone();
        }
    }
    Some(best)
}

fn main() {
    assert_eq!(min_clone(&[8, 2, 5]), Some(2));
    assert_eq!(min_clone(&["k", "a", "z"]), Some("a"));
}
""",
        },
        {
            "id": "fd_d4_bound_t2",
            "family": "fd_d4_generic_bounds",
            "buggy": """use std::collections::BTreeSet;

pub fn unique_sorted<T>(items: &[T]) -> Vec<T> {
    let mut set = BTreeSet::new();
    for x in items {
        set.insert(x.clone());
    }
    set.into_iter().collect()
}

fn main() {
    assert_eq!(unique_sorted(&[3, 1, 2, 1, 3]), vec![1, 2, 3]);
}
""",
        },
    ],
}

BUILTIN_CORPORA: Dict[str, Dict[str, List[Dict[str, str]]]] = {
    "concurrency": CONCURRENCY_CORPUS,
    "traits_lifetimes": TRAITS_LIFETIMES_CORPUS,
}
