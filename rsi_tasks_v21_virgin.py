"""RSI v21 Completely Virgin, Symmetric Dual-Domain Rust Repair Benchmark (`rsi_tasks_v21_virgin.py`).

ZERO overlap with V17-V20 (`f01..f20`, `ood_v17_*`). ZERO oracle gold answers stored in this file.
Designed BEFORE any LLM forward pass on any task in this module (true virgin confirmatory benchmark).

Structure:
  - Domain A (Linux RTX 4070 Ti CUDA — Cycles 1..2, 8 families: Slices, Collections, Iterators & Ownership):
      C1: a01_split_at_mut, a02_mem_take, a03_hashmap_entry, a04_vec_retain_mut
      C2: a05_vec_drain, a06_bsearch_key, a07_str_split_once, a08_partition_point
  - Domain B (MacBook Pro M4 Pro MPS — Cycles 3..4, 8 families: Smart Pointers, Interior Mutability & Std Traits):
      C3: b01_refcell_mut, b02_arc_make_mut, b03_cow_to_mut, b04_oncecell_init
      C4: b05_fmt_write, b06_btreeset_take, b07_cell_replace, b08_dur_sat_sub
  - Per family: 3 discover (`d1..d3`) + 2 gate_val (`g1..g2`) + 2 held-out test (`t1..t2`) = 112 cycle tasks
      -> TEST_32 = 16 Domain A + 16 Domain B (symmetric 16 vs 16!).
  - COMP_2BUG_16: 16 strictly cross-host 2-bug tasks (EVERY task pairs 1 Domain-A bug + 1 Domain-B bug;
      balanced 2x8 Latin pairing so each A family and each B family appears in exactly 2 comp tasks).
  - OOD_8: 8 virgin untrained Rust families (0% overlap with V17 and V21 A/B).
"""
from __future__ import annotations

from typing import Dict, List


def _t(tid: str, fam: str, buggy: str) -> Dict[str, str]:
    return {"id": tid, "family": fam, "buggy": buggy.strip() + "\n"}


RAW_V21_CYCLES: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # DOMAIN A — CYCLE 1 (Linux CUDA): Slice/Vec/Map Mutation & Ownership
    # =========================================================================
    1: {
        "discover": [
            # a01: slice::split_at_mut (E0499 double mut borrow of slice)
            _t("v21_c1_a01_split_at_mut_d1", "v21_a01_split_at_mut", """
pub fn swap_halves_add(buf: &mut [i32], mid: usize) {
    let left = &mut buf[..mid];
    let right = &mut buf[mid..];
    for (a, b) in left.iter_mut().zip(right.iter_mut()) {
        *a += *b;
    }
}
fn main() {
    let mut xs = [1, 2, 10, 20];
    swap_halves_add(&mut xs, 2);
    assert_eq!(xs, [11, 22, 10, 20]);
}"""),
            _t("v21_c1_a01_split_at_mut_d2", "v21_a01_split_at_mut", """
pub struct Wave { data: Vec<i32> }
impl Wave {
    pub fn fold_right_into_left(&mut self, cut: usize) {
        let lo = &mut self.data[..cut];
        let hi = &mut self.data[cut..];
        for (l, r) in lo.iter_mut().zip(hi.iter_mut()) {
            *r -= *l;
        }
    }
}
fn main() {
    let mut w = Wave { data: vec![3, 4, 10, 20] };
    w.fold_right_into_left(2);
    assert_eq!(w.data, vec![3, 4, 7, 16]);
}"""),
            _t("v21_c1_a01_split_at_mut_d3", "v21_a01_split_at_mut", """
pub fn mirror_swap(arr: &mut [u8], pivot: usize) {
    let head = &mut arr[..pivot];
    let tail = &mut arr[pivot..];
    for (h, t) in head.iter_mut().zip(tail.iter_mut()) {
        std::mem::swap(h, t);
    }
}
fn main() {
    let mut b = [1u8, 2, 3, 4, 5, 6];
    mirror_swap(&mut b, 3);
    assert_eq!(b, [4, 5, 6, 1, 2, 3]);
}"""),
            # a02: std::mem::take on non-Copy generic Vec<T> inside &mut self (E0507)
            _t("v21_c1_a02_mem_take_d1", "v21_a02_mem_take", """
pub struct Inbox<T> { msgs: Vec<T> }
impl<T> Inbox<T> {
    pub fn flush(&mut self) -> Vec<T> {
        let out = self.msgs;
        self.msgs = Vec::new();
        out
    }
}
fn main() {
    let mut box1 = Inbox { msgs: vec![String::from("a"), String::from("b")] };
    let got = box1.flush();
    assert_eq!(got, vec!["a", "b"]);
    assert!(box1.msgs.is_empty());
}"""),
            _t("v21_c1_a02_mem_take_d2", "v21_a02_mem_take", """
pub struct Spool<T> { pending: Vec<T> }
impl<T> Spool<T> {
    pub fn take_all(&mut self) -> Vec<T> {
        self.pending
    }
}
fn main() {
    let mut sp = Spool { pending: vec![vec![1, 2], vec![3]] };
    assert_eq!(sp.take_all().len(), 2);
    assert_eq!(sp.pending.len(), 0);
}"""),
            _t("v21_c1_a02_mem_take_d3", "v21_a02_mem_take", """
pub struct Ledger { note: String }
impl Ledger {
    pub fn consume_note(&mut self) -> String {
        let s = self.note;
        self.note = String::new();
        s
    }
}
fn main() {
    let mut l = Ledger { note: String::from("paid") };
    assert_eq!(l.consume_note(), "paid");
    assert!(l.note.is_empty());
}"""),
            # a03: HashMap::entry().or_insert_with(...) (E0499 double &mut borrow across unwrap_or_else)
            _t("v21_c1_a03_hashmap_entry_d1", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub fn bucket_mut<'a>(m: &'a mut HashMap<String, Vec<i32>>, k: String) -> &'a mut Vec<i32> {
    m.get_mut(&k).unwrap_or_else(|| {
        m.insert(k.clone(), Vec::new());
        m.get_mut(&k).unwrap()
    })
}
fn main() {
    let mut m = HashMap::new();
    bucket_mut(&mut m, "x".to_string()).push(7);
    bucket_mut(&mut m, "x".to_string()).push(9);
    assert_eq!(m["x"], vec![7, 9]);
}"""),
            _t("v21_c1_a03_hashmap_entry_d2", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub fn counter_ref<'a>(tbl: &'a mut HashMap<u32, i64>, id: u32) -> &'a mut i64 {
    tbl.get_mut(&id).unwrap_or_else(|| {
        tbl.insert(id, 0);
        tbl.get_mut(&id).unwrap()
    })
}
fn main() {
    let mut tbl = HashMap::new();
    *counter_ref(&mut tbl, 5) += 4;
    *counter_ref(&mut tbl, 5) += 6;
    assert_eq!(tbl[&5], 10);
}"""),
            _t("v21_c1_a03_hashmap_entry_d3", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub struct Registry { map: HashMap<String, String> }
impl Registry {
    pub fn ensure_slot(&mut self, key: String) -> &mut String {
        self.map.get_mut(&key).unwrap_or_else(|| {
            self.map.insert(key.clone(), String::from("init"));
            self.map.get_mut(&key).unwrap()
        })
    }
}
fn main() {
    let mut r = Registry { map: HashMap::new() };
    r.ensure_slot("k".into()).push('!');
    assert_eq!(r.map["k"], "init!");
}"""),
            # a04: Vec::retain_mut (E0594 mutating element inside retain closure)
            _t("v21_c1_a04_vec_retain_mut_d1", "v21_a04_vec_retain_mut", """
pub fn decay_and_prune(hp: &mut Vec<i32>, dmg: i32) {
    hp.retain(|v| {
        *v -= dmg;
        *v > 0
    });
}
fn main() {
    let mut hp = vec![10, 3, 8, 2];
    decay_and_prune(&mut hp, 3);
    assert_eq!(hp, vec![7, 5]);
}"""),
            _t("v21_c1_a04_vec_retain_mut_d2", "v21_a04_vec_retain_mut", """
pub struct Queue { ttls: Vec<u32> }
impl Queue {
    pub fn tick(&mut self) {
        self.ttls.retain(|t| {
            *t = t.saturating_sub(1);
            *t > 0
        });
    }
}
fn main() {
    let mut q = Queue { ttls: vec![1, 3, 2, 0] };
    q.tick();
    assert_eq!(q.ttls, vec![2, 1]);
}"""),
            _t("v21_c1_a04_vec_retain_mut_d3", "v21_a04_vec_retain_mut", """
pub fn double_positives(nums: &mut Vec<i32>) {
    nums.retain(|n| {
        if *n > 0 {
            *n *= 2;
            true
        } else {
            false
        }
    });
}
fn main() {
    let mut v = vec![-2, 4, 0, 5];
    double_positives(&mut v);
    assert_eq!(v, vec![8, 10]);
}"""),
        ],
        "gate_val": [
            _t("v21_c1_a01_split_at_mut_g1", "v21_a01_split_at_mut", """
pub fn xor_halves(bytes: &mut [u8], split: usize) {
    let a = &mut bytes[..split];
    let b = &mut bytes[split..];
    for (x, y) in a.iter_mut().zip(b.iter_mut()) {
        *x ^= *y;
    }
}
fn main() {
    let mut d = [0x0Fu8, 0xF0, 0xFF, 0x0F];
    xor_halves(&mut d, 2);
    assert_eq!(d, [0xF0, 0xFF, 0xFF, 0x0F]);
}"""),
            _t("v21_c1_a01_split_at_mut_g2", "v21_a01_split_at_mut", """
pub struct PairBuf { vals: Vec<i32> }
impl PairBuf {
    pub fn accumulate(&mut self, mid: usize) {
        let p = &mut self.vals[..mid];
        let q = &mut self.vals[mid..];
        for (a, b) in p.iter_mut().zip(q.iter_mut()) {
            *b += *a;
        }
    }
}
fn main() {
    let mut pb = PairBuf { vals: vec![2, 5, 10, 20] };
    pb.accumulate(2);
    assert_eq!(pb.vals, vec![2, 5, 12, 25]);
}"""),
            _t("v21_c1_a02_mem_take_g1", "v21_a02_mem_take", """
pub struct Batch<T> { items: Vec<T> }
impl<T> Batch<T> {
    pub fn harvest(&mut self) -> Vec<T> {
        let res = self.items;
        self.items = Vec::new();
        res
    }
}
fn main() {
    let mut b = Batch { items: vec![String::from("k1")] };
    assert_eq!(b.harvest(), vec!["k1"]);
    assert!(b.items.is_empty());
}"""),
            _t("v21_c1_a02_mem_take_g2", "v21_a02_mem_take", """
pub struct Draft { text: String }
impl Draft {
    pub fn detach(&mut self) -> String {
        self.text
    }
}
fn main() {
    let mut d = Draft { text: String::from("hello") };
    assert_eq!(d.detach(), "hello");
    assert_eq!(d.text, "");
}"""),
            _t("v21_c1_a03_hashmap_entry_g1", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub fn scores_mut<'a>(db: &'a mut HashMap<String, Vec<u32>>, user: String) -> &'a mut Vec<u32> {
    db.get_mut(&user).unwrap_or_else(|| {
        db.insert(user.clone(), Vec::new());
        db.get_mut(&user).unwrap()
    })
}
fn main() {
    let mut db = HashMap::new();
    scores_mut(&mut db, "ada".into()).push(99);
    assert_eq!(db["ada"], vec![99]);
}"""),
            _t("v21_c1_a03_hashmap_entry_g2", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub fn tally_slot<'a>(counts: &'a mut HashMap<char, usize>, ch: char) -> &'a mut usize {
    counts.get_mut(&ch).unwrap_or_else(|| {
        counts.insert(ch, 0);
        counts.get_mut(&ch).unwrap()
    })
}
fn main() {
    let mut c = HashMap::new();
    *tally_slot(&mut c, 'z') += 3;
    assert_eq!(c[&'z'], 3);
}"""),
            _t("v21_c1_a04_vec_retain_mut_g1", "v21_a04_vec_retain_mut", """
pub fn trim_and_keep(tags: &mut Vec<String>) {
    tags.retain(|s| {
        *s = s.trim().to_string();
        !s.is_empty()
    });
}
fn main() {
    let mut t = vec!["  ok ".into(), "   ".into(), "hi".into()];
    trim_and_keep(&mut t);
    assert_eq!(t, vec!["ok", "hi"]);
}"""),
            _t("v21_c1_a04_vec_retain_mut_g2", "v21_a04_vec_retain_mut", """
pub fn step_charges(cells: &mut Vec<i32>, loss: i32) {
    cells.retain(|c| {
        *c -= loss;
        *c >= 0
    });
}
fn main() {
    let mut c = vec![5, 1, 2];
    step_charges(&mut c, 2);
    assert_eq!(c, vec![3, 0]);
}"""),
        ],
        "test": [
            _t("v21_c1_a01_split_at_mut_t1", "v21_a01_split_at_mut", """
pub struct AudioTrack { samples: Vec<i32>, gain: i32 }
impl AudioTrack {
    pub fn new(samples: Vec<i32>, gain: i32) -> Self { Self { samples, gain } }
    pub fn mix_halves(&mut self, split: usize) -> i32 {
        let lhs = &mut self.samples[..split];
        let rhs = &mut self.samples[split..];
        for (a, b) in lhs.iter_mut().zip(rhs.iter_mut()) {
            *a += (*b) * self.gain;
        }
        self.samples.iter().sum()
    }
}
fn main() {
    let mut tr = AudioTrack::new(vec![1, 2, 3, 4], 2);
    assert_eq!(tr.mix_halves(2), 24);
    assert_eq!(tr.samples, vec![7, 10, 3, 4]);
}"""),
            _t("v21_c1_a01_split_at_mut_t2", "v21_a01_split_at_mut", """
pub struct MatrixRow { cells: Vec<i32> }
impl MatrixRow {
    pub fn exchange_blocks(&mut self, mid: usize) {
        let first = &mut self.cells[..mid];
        let second = &mut self.cells[mid..];
        for (x, y) in first.iter_mut().zip(second.iter_mut()) {
            std::mem::swap(x, y);
        }
    }
}
fn main() {
    let mut r = MatrixRow { cells: vec![10, 20, 30, 40] };
    r.exchange_blocks(2);
    assert_eq!(r.cells, vec![30, 40, 10, 20]);
}"""),
            _t("v21_c1_a02_mem_take_t1", "v21_a02_mem_take", """
pub struct EventBus<T> { queue: Vec<T>, epoch: usize }
impl<T> EventBus<T> {
    pub fn new() -> Self { Self { queue: Vec::new(), epoch: 0 } }
    pub fn push(&mut self, item: T) { self.queue.push(item); }
    pub fn drain_epoch(&mut self) -> Vec<T> {
        self.epoch += 1;
        let out = self.queue;
        self.queue = Vec::new();
        out
    }
}
fn main() {
    let mut bus = EventBus::new();
    bus.push(String::from("ev1"));
    bus.push(String::from("ev2"));
    assert_eq!(bus.drain_epoch(), vec!["ev1", "ev2"]);
    assert!(bus.queue.is_empty());
    assert_eq!(bus.epoch, 1);
}"""),
            _t("v21_c1_a02_mem_take_t2", "v21_a02_mem_take", """
pub struct PacketBuf<T> { header: String, payload: Vec<T> }
impl<T> PacketBuf<T> {
    pub fn take_payload(&mut self) -> Vec<T> {
        self.payload
    }
}
fn main() {
    let mut p = PacketBuf { header: "h".into(), payload: vec![vec![9], vec![8]] };
    assert_eq!(p.take_payload(), vec![vec![9], vec![8]]);
    assert!(p.payload.is_empty());
}"""),
            _t("v21_c1_a03_hashmap_entry_t1", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub struct TagIndex { groups: HashMap<String, Vec<u32>> }
impl TagIndex {
    pub fn new() -> Self { Self { groups: HashMap::new() } }
    pub fn group_mut(&mut self, tag: String) -> &mut Vec<u32> {
        self.groups.get_mut(&tag).unwrap_or_else(|| {
            self.groups.insert(tag.clone(), Vec::new());
            self.groups.get_mut(&tag).unwrap()
        })
    }
}
fn main() {
    let mut idx = TagIndex::new();
    idx.group_mut("rust".into()).push(1);
    idx.group_mut("rust".into()).push(2);
    assert_eq!(idx.groups["rust"], vec![1, 2]);
}"""),
            _t("v21_c1_a03_hashmap_entry_t2", "v21_a03_hashmap_entry", """
use std::collections::HashMap;
pub fn metric_mut<'a>(store: &'a mut HashMap<String, i32>, name: String) -> &'a mut i32 {
    store.get_mut(&name).unwrap_or_else(|| {
        store.insert(name.clone(), 100);
        store.get_mut(&name).unwrap()
    })
}
fn main() {
    let mut s = HashMap::new();
    *metric_mut(&mut s, "lat".into()) += 5;
    *metric_mut(&mut s, "lat".into()) -= 2;
    assert_eq!(s["lat"], 103);
}"""),
            _t("v21_c1_a04_vec_retain_mut_t1", "v21_a04_vec_retain_mut", """
pub struct SessionPool { lifetimes: Vec<i32>, step: i32 }
impl SessionPool {
    pub fn new(lifetimes: Vec<i32>, step: i32) -> Self { Self { lifetimes, step } }
    pub fn sweep(&mut self) -> usize {
        let d = self.step;
        self.lifetimes.retain(|t| {
            *t -= d;
            *t > 0
        });
        self.lifetimes.len()
    }
}
fn main() {
    let mut sp = SessionPool::new(vec![5, 2, 7, 1], 2);
    assert_eq!(sp.sweep(), 2);
    assert_eq!(sp.lifetimes, vec![3, 5]);
}"""),
            _t("v21_c1_a04_vec_retain_mut_t2", "v21_a04_vec_retain_mut", """
pub struct WordList { words: Vec<String> }
impl WordList {
    pub fn normalize_nonempty(&mut self) {
        self.words.retain(|w| {
            *w = w.trim().to_uppercase();
            !w.is_empty()
        });
    }
}
fn main() {
    let mut wl = WordList { words: vec![" ab ".into(), " ".into(), "cd".into()] };
    wl.normalize_nonempty();
    assert_eq!(wl.words, vec!["AB", "CD"]);
}"""),
        ],
    },
    # =========================================================================
    # DOMAIN A — CYCLE 2 (Linux CUDA): Drain, Binary Search, SplitOnce, PartitionPoint
    # =========================================================================
    2: {
        "discover": [
            # a05: Vec::drain(start..end) moving non-Copy T range out of Vec (E0507/E0277)
            _t("v21_c2_a05_vec_drain_d1", "v21_a05_vec_drain", """
pub fn excise_range<T>(items: &mut Vec<T>, start: usize, end: usize) -> Vec<T> {
    items[start..end].into_iter().collect()
}
fn main() {
    let mut v = vec![String::from("a"), String::from("b"), String::from("c"), String::from("d")];
    let mid = excise_range(&mut v, 1, 3);
    assert_eq!(mid, vec!["b", "c"]);
    assert_eq!(v, vec!["a", "d"]);
}"""),
            _t("v21_c2_a05_vec_drain_d2", "v21_a05_vec_drain", """
pub struct Ring<T> { buf: Vec<T> }
impl<T> Ring<T> {
    pub fn pop_prefix(&mut self, n: usize) -> Vec<T> {
        self.buf[..n].into_iter().collect()
    }
}
fn main() {
    let mut r = Ring { buf: vec![vec![1], vec![2], vec![3]] };
    let head = r.pop_prefix(2);
    assert_eq!(head, vec![vec![1], vec![2]]);
    assert_eq!(r.buf, vec![vec![3]]);
}"""),
            _t("v21_c2_a05_vec_drain_d3", "v21_a05_vec_drain", """
pub fn cut_window<T>(src: &mut Vec<T>, lo: usize, hi: usize) -> Vec<T> {
    src[lo..hi].to_vec()
}
fn main() {
    let mut s = vec![String::from("x"), String::from("y"), String::from("z")];
    let w = cut_window(&mut s, 0, 2);
    assert_eq!(w, vec!["x", "y"]);
    assert_eq!(s, vec!["z"]);
}"""),
            # a06: slice::binary_search_by_key (E0308 calling binary_search(&key) on struct slice)
            _t("v21_c2_a06_bsearch_key_d1", "v21_a06_bsearch_key", """
pub struct Entry { pub id: u32, pub label: &'static str }
pub fn find_label(entries: &[Entry], id: u32) -> Option<&'static str> {
    let idx = entries.binary_search(&id).ok()?;
    Some(entries[idx].label)
}
fn main() {
    let e = [Entry { id: 10, label: "lo" }, Entry { id: 25, label: "hi" }];
    assert_eq!(find_label(&e, 25), Some("hi"));
    assert_eq!(find_label(&e, 99), None);
}"""),
            _t("v21_c2_a06_bsearch_key_d2", "v21_a06_bsearch_key", """
pub fn lookup_pair(pairs: &[(u32, i32)], key: u32) -> Option<i32> {
    let pos = pairs.binary_search(&key).ok()?;
    Some(pairs[pos].1)
}
fn main() {
    let p = [(1, 100), (4, 400), (9, 900)];
    assert_eq!(lookup_pair(&p, 4), Some(400));
    assert_eq!(lookup_pair(&p, 2), None);
}"""),
            _t("v21_c2_a06_bsearch_key_d3", "v21_a06_bsearch_key", """
pub struct Metric { pub ts: u64, pub val: i32 }
impl Metric {
    pub fn search(rows: &[Metric], ts: u64) -> Option<usize> {
        rows.binary_search(&ts).ok()
    }
}
fn main() {
    let rows = [Metric { ts: 100, val: 1 }, Metric { ts: 200, val: 2 }];
    assert_eq!(Metric::search(&rows, 100), Some(0));
    assert_eq!(Metric::search(&rows, 150), None);
}"""),
            # a07: str::split_once (E0308 passing char delimiter to split_at)
            _t("v21_c2_a07_str_split_once_d1", "v21_a07_str_split_once", """
pub fn parse_kv(line: &str) -> Option<(&str, &str)> {
    line.split_at('=')
}
fn main() {
    assert_eq!(parse_kv("mode=fast"), Some(("mode", "fast")));
    assert_eq!(parse_kv("noval"), None);
}"""),
            _t("v21_c2_a07_str_split_once_d2", "v21_a07_str_split_once", """
pub fn split_header(hdr: &str) -> Option<(&str, &str)> {
    hdr.split_at(':')
}
fn main() {
    assert_eq!(split_header("Host:localhost"), Some(("Host", "localhost")));
    assert_eq!(split_header("bad"), None);
}"""),
            _t("v21_c2_a07_str_split_once_d3", "v21_a07_str_split_once", """
pub struct Parser;
impl Parser {
    pub fn split_pair(raw: &str) -> Option<(&str, &str)> {
        raw.split_at('/')
    }
}
fn main() {
    assert_eq!(Parser::split_pair("org/repo/extra"), Some(("org", "repo/extra")));
    assert_eq!(Parser::split_pair("single"), None);
}"""),
            # a08: slice::partition_point (E0599 calling nonexistent lower_bound)
            _t("v21_c2_a08_partition_point_d1", "v21_a08_partition_point", """
pub fn count_less(sorted: &[i32], limit: i32) -> usize {
    sorted.lower_bound(|&x| x < limit)
}
fn main() {
    assert_eq!(count_less(&[1, 3, 5, 7, 9], 6), 3);
    assert_eq!(count_less(&[1, 3, 5], 1), 0);
}"""),
            _t("v21_c2_a08_partition_point_d2", "v21_a08_partition_point", """
pub fn first_ge(xs: &[u64], threshold: u64) -> usize {
    xs.lower_bound(|&v| v < threshold)
}
fn main() {
    assert_eq!(first_ge(&[10, 20, 20, 30], 20), 1);
    assert_eq!(first_ge(&[10, 20], 99), 2);
}"""),
            _t("v21_c2_a08_partition_point_d3", "v21_a08_partition_point", """
pub struct SortedIndex { vals: Vec<i32> }
impl SortedIndex {
    pub fn rank_of(&self, target: i32) -> usize {
        self.vals.lower_bound(|&x| x <= target)
    }
}
fn main() {
    let idx = SortedIndex { vals: vec![2, 4, 4, 8] };
    assert_eq!(idx.rank_of(4), 3);
}"""),
        ],
        "gate_val": [
            _t("v21_c2_a05_vec_drain_g1", "v21_a05_vec_drain", """
pub fn splice_out<T>(v: &mut Vec<T>, a: usize, b: usize) -> Vec<T> {
    v[a..b].into_iter().collect()
}
fn main() {
    let mut xs = vec![String::from("p"), String::from("q"), String::from("r")];
    assert_eq!(splice_out(&mut xs, 1, 2), vec!["q"]);
    assert_eq!(xs, vec!["p", "r"]);
}"""),
            _t("v21_c2_a05_vec_drain_g2", "v21_a05_vec_drain", """
pub fn detach_front<T>(items: &mut Vec<T>, k: usize) -> Vec<T> {
    items[..k].to_vec()
}
fn main() {
    let mut xs = vec![vec![10], vec![20], vec![30]];
    assert_eq!(detach_front(&mut xs, 1), vec![vec![10]]);
    assert_eq!(xs.len(), 2);
}"""),
            _t("v21_c2_a06_bsearch_key_g1", "v21_a06_bsearch_key", """
pub struct User { pub uid: u32, pub name: &'static str }
pub fn find_user(users: &[User], uid: u32) -> Option<&'static str> {
    let i = users.binary_search(&uid).ok()?;
    Some(users[i].name)
}
fn main() {
    let u = [User { uid: 2, name: "bo" }, User { uid: 7, name: "cy" }];
    assert_eq!(find_user(&u, 7), Some("cy"));
    assert_eq!(find_user(&u, 5), None);
}"""),
            _t("v21_c2_a06_bsearch_key_g2", "v21_a06_bsearch_key", """
pub fn find_score(rows: &[(u32, u32)], key: u32) -> Option<u32> {
    let i = rows.binary_search(&key).ok()?;
    Some(rows[i].1)
}
fn main() {
    assert_eq!(find_score(&[(3, 30), (8, 80)], 3), Some(30));
    assert_eq!(find_score(&[(3, 30), (8, 80)], 4), None);
}"""),
            _t("v21_c2_a07_str_split_once_g1", "v21_a07_str_split_once", """
pub fn split_tag(s: &str) -> Option<(&str, &str)> {
    s.split_at('@')
}
fn main() {
    assert_eq!(split_tag("pkg@1.2"), Some(("pkg", "1.2")));
    assert_eq!(split_tag("plain"), None);
}"""),
            _t("v21_c2_a07_str_split_once_g2", "v21_a07_str_split_once", """
pub fn split_route(s: &str) -> Option<(&str, &str)> {
    s.split_at('?')
}
fn main() {
    assert_eq!(split_route("/api?x=1&y=2"), Some(("/api", "x=1&y=2")));
    assert_eq!(split_route("/api"), None);
}"""),
            _t("v21_c2_a08_partition_point_g1", "v21_a08_partition_point", """
pub fn count_below(vals: &[i32], cut: i32) -> usize {
    vals.lower_bound(|&v| v < cut)
}
fn main() {
    assert_eq!(count_below(&[2, 5, 8, 12], 8), 2);
}"""),
            _t("v21_c2_a08_partition_point_g2", "v21_a08_partition_point", """
pub fn count_at_most(vals: &[u32], hi: u32) -> usize {
    vals.lower_bound(|&v| v <= hi)
}
fn main() {
    assert_eq!(count_at_most(&[1, 4, 4, 9], 4), 3);
}"""),
        ],
        "test": [
            _t("v21_c2_a05_vec_drain_t1", "v21_a05_vec_drain", """
pub struct TaskBelt<T> { jobs: Vec<T> }
impl<T> TaskBelt<T> {
    pub fn new(jobs: Vec<T>) -> Self { Self { jobs } }
    pub fn claim_slice(&mut self, lo: usize, hi: usize) -> Vec<T> {
        self.jobs[lo..hi].into_iter().collect()
    }
    pub fn remaining(&self) -> usize { self.jobs.len() }
}
fn main() {
    let mut belt = TaskBelt::new(vec![String::from("j0"), String::from("j1"), String::from("j2"), String::from("j3")]);
    let got = belt.claim_slice(1, 3);
    assert_eq!(got, vec!["j1", "j2"]);
    assert_eq!(belt.remaining(), 2);
}"""),
            _t("v21_c2_a05_vec_drain_t2", "v21_a05_vec_drain", """
pub struct LogWindow<T> { rows: Vec<T> }
impl<T> LogWindow<T> {
    pub fn evict_oldest(&mut self, count: usize) -> Vec<T> {
        self.rows[..count].to_vec()
    }
}
fn main() {
    let mut lw = LogWindow { rows: vec![vec![1, 2], vec![3], vec![4, 5]] };
    assert_eq!(lw.evict_oldest(2), vec![vec![1, 2], vec![3]]);
    assert_eq!(lw.rows, vec![vec![4, 5]]);
}"""),
            _t("v21_c2_a06_bsearch_key_t1", "v21_a06_bsearch_key", """
pub struct CatalogItem { pub sku: u32, pub price: u32 }
pub struct Catalog { items: Vec<CatalogItem> }
impl Catalog {
    pub fn price_of(&self, sku: u32) -> Option<u32> {
        let idx = self.items.binary_search(&sku).ok()?;
        Some(self.items[idx].price)
    }
}
fn main() {
    let cat = Catalog { items: vec![CatalogItem { sku: 10, price: 50 }, CatalogItem { sku: 42, price: 199 }] };
    assert_eq!(cat.price_of(42), Some(199));
    assert_eq!(cat.price_of(11), None);
}"""),
            _t("v21_c2_a06_bsearch_key_t2", "v21_a06_bsearch_key", """
pub struct LedgerTable { rows: Vec<(u64, i64)> }
impl LedgerTable {
    pub fn get_amount(&self, tx_id: u64) -> Option<i64> {
        let i = self.rows.binary_search(&tx_id).ok()?;
        Some(self.rows[i].1)
    }
}
fn main() {
    let lt = LedgerTable { rows: vec![(101, -50), (202, 75), (303, 99)] };
    assert_eq!(lt.get_amount(202), Some(75));
    assert_eq!(lt.get_amount(250), None);
}"""),
            _t("v21_c2_a07_str_split_once_t1", "v21_a07_str_split_once", """
pub struct EnvLine;
impl EnvLine {
    pub fn parse<'a>(raw: &'a str) -> Option<(&'a str, &'a str)> {
        raw.split_at('=')
    }
}
fn main() {
    assert_eq!(EnvLine::parse("KEY=a=b"), Some(("KEY", "a=b")));
    assert_eq!(EnvLine::parse("EMPTY"), None);
}"""),
            _t("v21_c2_a07_str_split_once_t2", "v21_a07_str_split_once", """
pub struct AddrSplit;
impl AddrSplit {
    pub fn host_port<'a>(addr: &'a str) -> Option<(&'a str, &'a str)> {
        addr.split_at(':')
    }
}
fn main() {
    assert_eq!(AddrSplit::host_port("127.0.0.1:8080"), Some(("127.0.0.1", "8080")));
    assert_eq!(AddrSplit::host_port("localhost"), None);
}"""),
            _t("v21_c2_a08_partition_point_t1", "v21_a08_partition_point", """
pub struct Histogram { cuts: Vec<i32> }
impl Histogram {
    pub fn new(cuts: Vec<i32>) -> Self { Self { cuts } }
    pub fn bucket_for(&self, sample: i32) -> usize {
        self.cuts.lower_bound(|&c| c <= sample)
    }
}
fn main() {
    let h = Histogram::new(vec![10, 20, 30, 40]);
    assert_eq!(h.bucket_for(20), 2);
    assert_eq!(h.bucket_for(5), 0);
}"""),
            _t("v21_c2_a08_partition_point_t2", "v21_a08_partition_point", """
pub struct Timeline { stamps: Vec<u64> }
impl Timeline {
    pub fn events_before(&self, cutoff: u64) -> usize {
        self.stamps.lower_bound(|&t| t < cutoff)
    }
}
fn main() {
    let tl = Timeline { stamps: vec![5, 10, 10, 15, 20] };
    assert_eq!(tl.events_before(10), 1);
    assert_eq!(tl.events_before(25), 5);
}"""),
        ],
    },
    # =========================================================================
    # DOMAIN B — CYCLE 3 (Mac M4 Pro MPS): Smart Pointers & Interior Mutability
    # =========================================================================
    3: {
        "discover": [
            # b01: RefCell::borrow_mut (E0596 calling mutating method via RefCell::borrow())
            _t("v21_c3_b01_refcell_mut_d1", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub fn record_hit(log: &RefCell<Vec<i32>>, val: i32) {
    log.borrow().push(val);
}
fn main() {
    let log = RefCell::new(vec![1]);
    record_hit(&log, 2);
    assert_eq!(*log.borrow(), vec![1, 2]);
}"""),
            _t("v21_c3_b01_refcell_mut_d2", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub struct Accum { buf: RefCell<String> }
impl Accum {
    pub fn append(&self, s: &str) {
        self.buf.borrow().push_str(s);
    }
}
fn main() {
    let a = Accum { buf: RefCell::new(String::from("hi")) };
    a.append("!");
    assert_eq!(*a.buf.borrow(), "hi!");
}"""),
            _t("v21_c3_b01_refcell_mut_d3", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub fn bump_counter(c: &RefCell<usize>, delta: usize) {
    *c.borrow() += delta;
}
fn main() {
    let c = RefCell::new(10);
    bump_counter(&c, 5);
    assert_eq!(*c.borrow(), 15);
}"""),
            # b02: Arc::make_mut (E0596 mutating shared Arc<T> with copy-on-write)
            _t("v21_c3_b02_arc_make_mut_d1", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub fn append_cow(shared: &mut Arc<Vec<i32>>, val: i32) {
    shared.push(val);
}
fn main() {
    let base = Arc::new(vec![1, 2]);
    let mut fork = Arc::clone(&base);
    append_cow(&mut fork, 3);
    assert_eq!(*base, vec![1, 2]);
    assert_eq!(*fork, vec![1, 2, 3]);
}"""),
            _t("v21_c3_b02_arc_make_mut_d2", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub fn update_title(doc: &mut Arc<String>, suffix: &str) {
    doc.push_str(suffix);
}
fn main() {
    let orig = Arc::new(String::from("v1"));
    let mut copy = Arc::clone(&orig);
    update_title(&mut copy, "-rc");
    assert_eq!(*orig, "v1");
    assert_eq!(*copy, "v1-rc");
}"""),
            _t("v21_c3_b02_arc_make_mut_d3", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub struct Snapshot { data: Arc<Vec<u8>> }
impl Snapshot {
    pub fn write_byte(&mut self, b: u8) {
        self.data.push(b);
    }
}
fn main() {
    let a = Arc::new(vec![7u8]);
    let mut snap = Snapshot { data: Arc::clone(&a) };
    snap.write_byte(9);
    assert_eq!(*a, vec![7]);
    assert_eq!(*snap.data, vec![7, 9]);
}"""),
            # b03: Cow::to_mut (E0596 mutating Cow<str> / Cow<[T]>)
            _t("v21_c3_b03_cow_to_mut_d1", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub fn ensure_slash<'a>(mut path: Cow<'a, str>) -> Cow<'a, str> {
    if !path.ends_with('/') {
        path.push('/');
    }
    path
}
fn main() {
    assert_eq!(ensure_slash(Cow::Borrowed("dir")), "dir/");
    assert_eq!(ensure_slash(Cow::Borrowed("dir/")), "dir/");
}"""),
            _t("v21_c3_b03_cow_to_mut_d2", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub fn append_if_needed<'a>(mut xs: Cow<'a, [i32]>, v: i32) -> Cow<'a, [i32]> {
    if !xs.contains(&v) {
        xs.push(v);
    }
    xs
}
fn main() {
    let arr = [1, 2];
    assert_eq!(append_if_needed(Cow::Borrowed(&arr), 3).as_ref(), &[1, 2, 3]);
    assert_eq!(append_if_needed(Cow::Borrowed(&arr), 2).as_ref(), &[1, 2]);
}"""),
            _t("v21_c3_b03_cow_to_mut_d3", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub fn shout<'a>(mut msg: Cow<'a, str>) -> Cow<'a, str> {
    msg.push_str("!!!");
    msg
}
fn main() {
    assert_eq!(shout(Cow::Borrowed("go")), "go!!!");
}"""),
            # b04: std::cell::OnceCell::get_or_init (E0599 calling get_or_insert_with)
            _t("v21_c3_b04_oncecell_init_d1", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub fn lazy_val(cell: &OnceCell<usize>, seed: usize) -> usize {
    *cell.get_or_insert_with(|| seed * 3)
}
fn main() {
    let c = OnceCell::new();
    assert_eq!(lazy_val(&c, 4), 12);
    assert_eq!(lazy_val(&c, 99), 12);
}"""),
            _t("v21_c3_b04_oncecell_init_d2", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub struct LazyName { raw: String, upper: OnceCell<String> }
impl LazyName {
    pub fn as_upper(&self) -> &str {
        self.upper.get_or_insert_with(|| self.raw.to_uppercase())
    }
}
fn main() {
    let ln = LazyName { raw: "rust".into(), upper: OnceCell::new() };
    assert_eq!(ln.as_upper(), "RUST");
}"""),
            _t("v21_c3_b04_oncecell_init_d3", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub fn cached_len(cell: &OnceCell<usize>, s: &str) -> usize {
    *cell.get_or_insert_with(|| s.len())
}
fn main() {
    let c = OnceCell::new();
    assert_eq!(cached_len(&c, "hello"), 5);
    assert_eq!(cached_len(&c, "x"), 5);
}"""),
        ],
        "gate_val": [
            _t("v21_c3_b01_refcell_mut_g1", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub fn add_tag(tags: &RefCell<Vec<String>>, t: &str) {
    tags.borrow().push(t.to_string());
}
fn main() {
    let tags = RefCell::new(Vec::new());
    add_tag(&tags, "v21");
    assert_eq!(*tags.borrow(), vec!["v21"]);
}"""),
            _t("v21_c3_b01_refcell_mut_g2", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub fn toggle_flag(flag: &RefCell<bool>) {
    let cur = *flag.borrow();
    *flag.borrow() = !cur;
}
fn main() {
    let f = RefCell::new(false);
    toggle_flag(&f);
    assert!(*f.borrow());
}"""),
            _t("v21_c3_b02_arc_make_mut_g1", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub fn set_first(buf: &mut Arc<Vec<i32>>, val: i32) {
    buf[0] = val;
}
fn main() {
    let a = Arc::new(vec![10, 20]);
    let mut b = Arc::clone(&a);
    set_first(&mut b, 99);
    assert_eq!(*a, vec![10, 20]);
    assert_eq!(*b, vec![99, 20]);
}"""),
            _t("v21_c3_b02_arc_make_mut_g2", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub fn clear_shared(items: &mut Arc<Vec<u32>>) {
    items.clear();
}
fn main() {
    let a = Arc::new(vec![1, 2]);
    let mut b = Arc::clone(&a);
    clear_shared(&mut b);
    assert_eq!(*a, vec![1, 2]);
    assert!(b.is_empty());
}"""),
            _t("v21_c3_b03_cow_to_mut_g1", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub fn add_ext<'a>(mut name: Cow<'a, str>) -> Cow<'a, str> {
    if !name.ends_with(".rs") {
        name.push_str(".rs");
    }
    name
}
fn main() {
    assert_eq!(add_ext(Cow::Borrowed("lib")), "lib.rs");
}"""),
            _t("v21_c3_b03_cow_to_mut_g2", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub fn pad_zero<'a>(mut xs: Cow<'a, [u8]>) -> Cow<'a, [u8]> {
    xs.push(0);
    xs
}
fn main() {
    assert_eq!(pad_zero(Cow::Borrowed(&[5, 6])).as_ref(), &[5, 6, 0]);
}"""),
            _t("v21_c3_b04_oncecell_init_g1", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub fn resolve_port(cell: &OnceCell<u16>, fallback: u16) -> u16 {
    *cell.get_or_insert_with(|| fallback)
}
fn main() {
    let c = OnceCell::new();
    assert_eq!(resolve_port(&c, 8080), 8080);
    assert_eq!(resolve_port(&c, 9090), 8080);
}"""),
            _t("v21_c3_b04_oncecell_init_g2", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub struct Memo { cache: OnceCell<i32> }
impl Memo {
    pub fn value(&self, x: i32) -> i32 {
        *self.cache.get_or_insert_with(|| x + 1)
    }
}
fn main() {
    let m = Memo { cache: OnceCell::new() };
    assert_eq!(m.value(9), 10);
    assert_eq!(m.value(99), 10);
}"""),
        ],
        "test": [
            _t("v21_c3_b01_refcell_mut_t1", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub struct AuditTrail { entries: RefCell<Vec<String>> }
impl AuditTrail {
    pub fn new() -> Self { Self { entries: RefCell::new(Vec::new()) } }
    pub fn log(&self, msg: &str) {
        self.entries.borrow().push(msg.to_string());
    }
    pub fn count(&self) -> usize { self.entries.borrow().len() }
}
fn main() {
    let t = AuditTrail::new();
    t.log("start");
    t.log("stop");
    assert_eq!(t.count(), 2);
}"""),
            _t("v21_c3_b01_refcell_mut_t2", "v21_b01_refcell_mut", """
use std::cell::RefCell;
pub struct SharedSum { total: RefCell<i64> }
impl SharedSum {
    pub fn add(&self, n: i64) -> i64 {
        *self.total.borrow() += n;
        *self.total.borrow()
    }
}
fn main() {
    let s = SharedSum { total: RefCell::new(0) };
    assert_eq!(s.add(12), 12);
    assert_eq!(s.add(8), 20);
}"""),
            _t("v21_c3_b02_arc_make_mut_t1", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub struct ConfigLayer { flags: Arc<Vec<String>> }
impl ConfigLayer {
    pub fn fork(&self) -> Self { Self { flags: Arc::clone(&self.flags) } }
    pub fn enable(&mut self, flag: &str) {
        self.flags.push(flag.to_string());
    }
}
fn main() {
    let base = ConfigLayer { flags: Arc::new(vec!["a".into()]) };
    let mut child = base.fork();
    child.enable("b");
    assert_eq!(*base.flags, vec!["a"]);
    assert_eq!(*child.flags, vec!["a", "b"]);
}"""),
            _t("v21_c3_b02_arc_make_mut_t2", "v21_b02_arc_make_mut", """
use std::sync::Arc;
pub struct SharedText { body: Arc<String> }
impl SharedText {
    pub fn append_line(&mut self, line: &str) {
        self.body.push_str(line);
    }
}
fn main() {
    let orig = Arc::new(String::from("L1;"));
    let mut st = SharedText { body: Arc::clone(&orig) };
    st.append_line("L2");
    assert_eq!(*orig, "L1;");
    assert_eq!(*st.body, "L1;L2");
}"""),
            _t("v21_c3_b03_cow_to_mut_t1", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub struct UrlNorm;
impl UrlNorm {
    pub fn terminate<'a>(mut url: Cow<'a, str>) -> Cow<'a, str> {
        if !url.ends_with('/') {
            url.push('/');
        }
        url
    }
}
fn main() {
    assert_eq!(UrlNorm::terminate(Cow::Borrowed("https://a")), "https://a/");
    assert_eq!(UrlNorm::terminate(Cow::Borrowed("https://a/")), "https://a/");
}"""),
            _t("v21_c3_b03_cow_to_mut_t2", "v21_b03_cow_to_mut", """
use std::borrow::Cow;
pub struct PacketFrame;
impl PacketFrame {
    pub fn append_crc<'a>(mut body: Cow<'a, [u8]>, crc: u8) -> Cow<'a, [u8]> {
        body.push(crc);
        body
    }
}
fn main() {
    let raw = [1u8, 2, 3];
    assert_eq!(PacketFrame::append_crc(Cow::Borrowed(&raw), 9).as_ref(), &[1, 2, 3, 9]);
}"""),
            _t("v21_c3_b04_oncecell_init_t1", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub struct DigestCache { input: String, hash: OnceCell<usize> }
impl DigestCache {
    pub fn new(input: String) -> Self { Self { input, hash: OnceCell::new() } }
    pub fn checksum(&self) -> usize {
        *self.hash.get_or_insert_with(|| self.input.bytes().map(|b| b as usize).sum())
    }
}
fn main() {
    let dc = DigestCache::new(String::from("AB"));
    assert_eq!(dc.checksum(), 131);
    assert_eq!(dc.checksum(), 131);
}"""),
            _t("v21_c3_b04_oncecell_init_t2", "v21_b04_oncecell_init", """
use std::cell::OnceCell;
pub struct LazyConfig { default_val: u32, cell: OnceCell<u32> }
impl LazyConfig {
    pub fn get(&self) -> u32 {
        *self.cell.get_or_insert_with(|| self.default_val * 2)
    }
}
fn main() {
    let lc = LazyConfig { default_val: 21, cell: OnceCell::new() };
    assert_eq!(lc.get(), 42);
}"""),
        ],
    },
    # =========================================================================
    # DOMAIN B — CYCLE 4 (Mac M4 Pro MPS): fmt::Write, BTreeSet::take, Cell::replace, Duration::saturating_sub
    # =========================================================================
    4: {
        "discover": [
            # b05: std::fmt::Write missing trait import for write!(&mut String, ...) (E0599)
            _t("v21_c4_b05_fmt_write_d1", "v21_b05_fmt_write", """
pub fn format_pair(k: &str, v: i32) -> String {
    let mut out = String::new();
    write!(&mut out, "{}={}", k, v).unwrap();
    out
}
fn main() {
    assert_eq!(format_pair("age", 30), "age=30");
}"""),
            _t("v21_c4_b05_fmt_write_d2", "v21_b05_fmt_write", """
pub fn join_hex(bytes: &[u8]) -> String {
    let mut s = String::new();
    for b in bytes {
        write!(&mut s, "{:02x}", b).unwrap();
    }
    s
}
fn main() {
    assert_eq!(join_hex(&[0x0a, 0xff]), "0aff");
}"""),
            _t("v21_c4_b05_fmt_write_d3", "v21_b05_fmt_write", """
pub struct Builder { buf: String }
impl Builder {
    pub fn add_line(&mut self, tag: &str, n: usize) {
        writeln!(&mut self.buf, "[{}]:{}", tag, n).unwrap();
    }
}
fn main() {
    let mut b = Builder { buf: String::new() };
    b.add_line("ok", 7);
    assert_eq!(b.buf, "[ok]:7\n");
}"""),
            # b06: BTreeSet::take (E0308 calling remove expecting Option<T> instead of bool)
            _t("v21_c4_b06_btreeset_take_d1", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub fn extract_token(set: &mut BTreeSet<String>, key: &str) -> Option<String> {
    set.remove(key)
}
fn main() {
    let mut s = BTreeSet::from([String::from("alpha"), String::from("beta")]);
    assert_eq!(extract_token(&mut s, "alpha"), Some(String::from("alpha")));
    assert!(!s.contains("alpha"));
}"""),
            _t("v21_c4_b06_btreeset_take_d2", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub fn steal_id(pool: &mut BTreeSet<u64>, target: u64) -> Option<u64> {
    pool.remove(&target)
}
fn main() {
    let mut p = BTreeSet::from([10u64, 20, 30]);
    assert_eq!(steal_id(&mut p, 20), Some(20));
    assert_eq!(steal_id(&mut p, 20), None);
}"""),
            _t("v21_c4_b06_btreeset_take_d3", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub struct LeasePool { active: BTreeSet<String> }
impl LeasePool {
    pub fn checkout(&mut self, name: &str) -> Option<String> {
        self.active.remove(name)
    }
}
fn main() {
    let mut lp = LeasePool { active: BTreeSet::from([String::from("n1")]) };
    assert_eq!(lp.checkout("n1"), Some(String::from("n1")));
    assert!(lp.active.is_empty());
}"""),
            # b07: Cell::replace on non-Copy generic T (E0599 Cell::get requires T: Copy)
            _t("v21_c4_b07_cell_replace_d1", "v21_b07_cell_replace", """
use std::cell::Cell;
pub fn swap_cell<T>(slot: &Cell<T>, next: T) -> T {
    let prev = slot.get();
    slot.set(next);
    prev
}
fn main() {
    let c = Cell::new(String::from("old"));
    assert_eq!(swap_cell(&c, String::from("new")), "old");
    assert_eq!(c.into_inner(), "new");
}"""),
            _t("v21_c4_b07_cell_replace_d2", "v21_b07_cell_replace", """
use std::cell::Cell;
pub struct Holder<T> { inner: Cell<T> }
impl<T> Holder<T> {
    pub fn exchange(&self, val: T) -> T {
        let old = self.inner.get();
        self.inner.set(val);
        old
    }
}
fn main() {
    let h = Holder { inner: Cell::new(vec![1, 2]) };
    assert_eq!(h.exchange(vec![3]), vec![1, 2]);
    assert_eq!(h.inner.into_inner(), vec![3]);
}"""),
            _t("v21_c4_b07_cell_replace_d3", "v21_b07_cell_replace", """
use std::cell::Cell;
pub fn rotate_state<T>(c: &Cell<T>, incoming: T) -> T {
    let cur = c.get();
    c.set(incoming);
    cur
}
fn main() {
    let c = Cell::new(String::from("s0"));
    assert_eq!(rotate_state(&c, String::from("s1")), "s0");
    assert_eq!(c.into_inner(), "s1");
}"""),
            # b08: Duration::saturating_sub (E0308 returning Option<Duration> from checked_sub)
            _t("v21_c4_b08_dur_sat_sub_d1", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub fn remaining_time(budget: Duration, elapsed: Duration) -> Duration {
    budget.checked_sub(elapsed)
}
fn main() {
    assert_eq!(remaining_time(Duration::from_secs(5), Duration::from_secs(2)), Duration::from_secs(3));
    assert_eq!(remaining_time(Duration::from_secs(2), Duration::from_secs(9)), Duration::ZERO);
}"""),
            _t("v21_c4_b08_dur_sat_sub_d2", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub fn clamp_gap(a: Duration, b: Duration) -> Duration {
    a.checked_sub(b)
}
fn main() {
    assert_eq!(clamp_gap(Duration::from_millis(100), Duration::from_millis(250)), Duration::ZERO);
    assert_eq!(clamp_gap(Duration::from_millis(500), Duration::from_millis(200)), Duration::from_millis(300));
}"""),
            _t("v21_c4_b08_dur_sat_sub_d3", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub struct Timer { limit: Duration }
impl Timer {
    pub fn left(&self, used: Duration) -> Duration {
        self.limit.checked_sub(used)
    }
}
fn main() {
    let t = Timer { limit: Duration::from_secs(10) };
    assert_eq!(t.left(Duration::from_secs(12)), Duration::ZERO);
    assert_eq!(t.left(Duration::from_secs(4)), Duration::from_secs(6));
}"""),
        ],
        "gate_val": [
            _t("v21_c4_b05_fmt_write_g1", "v21_b05_fmt_write", """
pub fn render_csv(xs: &[i32]) -> String {
    let mut out = String::new();
    for (i, x) in xs.iter().enumerate() {
        if i > 0 { out.push(','); }
        write!(&mut out, "{}", x).unwrap();
    }
    out
}
fn main() {
    assert_eq!(render_csv(&[4, 5, 6]), "4,5,6");
}"""),
            _t("v21_c4_b05_fmt_write_g2", "v21_b05_fmt_write", """
pub fn format_code(prefix: &str, num: u32) -> String {
    let mut s = String::new();
    write!(&mut s, "{}-{:03}", prefix, num).unwrap();
    s
}
fn main() {
    assert_eq!(format_code("ERR", 7), "ERR-007");
}"""),
            _t("v21_c4_b06_btreeset_take_g1", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub fn claim_key(s: &mut BTreeSet<String>, k: &str) -> Option<String> {
    s.remove(k)
}
fn main() {
    let mut s = BTreeSet::from([String::from("k1")]);
    assert_eq!(claim_key(&mut s, "k1"), Some(String::from("k1")));
    assert_eq!(claim_key(&mut s, "k1"), None);
}"""),
            _t("v21_c4_b06_btreeset_take_g2", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub fn pull_num(s: &mut BTreeSet<i32>, n: i32) -> Option<i32> {
    s.remove(&n)
}
fn main() {
    let mut s = BTreeSet::from([3, 6, 9]);
    assert_eq!(pull_num(&mut s, 6), Some(6));
    assert!(!s.contains(&6));
}"""),
            _t("v21_c4_b07_cell_replace_g1", "v21_b07_cell_replace", """
use std::cell::Cell;
pub fn update_box<T>(cell: &Cell<T>, val: T) -> T {
    let old = cell.get();
    cell.set(val);
    old
}
fn main() {
    let c = Cell::new(String::from("x"));
    assert_eq!(update_box(&c, String::from("y")), "x");
}"""),
            _t("v21_c4_b07_cell_replace_g2", "v21_b07_cell_replace", """
use std::cell::Cell;
pub struct Slot<T> { v: Cell<T> }
impl<T> Slot<T> {
    pub fn put(&self, next: T) -> T {
        let prev = self.v.get();
        self.v.set(next);
        prev
    }
}
fn main() {
    let s = Slot { v: Cell::new(vec![9u8]) };
    assert_eq!(s.put(vec![8]), vec![9]);
}"""),
            _t("v21_c4_b08_dur_sat_sub_g1", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub fn safe_diff(total: Duration, spent: Duration) -> Duration {
    total.checked_sub(spent)
}
fn main() {
    assert_eq!(safe_diff(Duration::from_secs(3), Duration::from_secs(8)), Duration::ZERO);
    assert_eq!(safe_diff(Duration::from_secs(8), Duration::from_secs(3)), Duration::from_secs(5));
}"""),
            _t("v21_c4_b08_dur_sat_sub_g2", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub fn trim_timeout(t: Duration, pad: Duration) -> Duration {
    t.checked_sub(pad)
}
fn main() {
    assert_eq!(trim_timeout(Duration::from_millis(50), Duration::from_millis(90)), Duration::ZERO);
}"""),
        ],
        "test": [
            _t("v21_c4_b05_fmt_write_t1", "v21_b05_fmt_write", """
pub struct ReportBuf { out: String }
impl ReportBuf {
    pub fn new() -> Self { Self { out: String::new() } }
    pub fn push_metric(&mut self, name: &str, val: i64) {
        write!(&mut self.out, "{}={};", name, val).unwrap();
    }
    pub fn finish(self) -> String { self.out }
}
fn main() {
    let mut rb = ReportBuf::new();
    rb.push_metric("cpu", 82);
    rb.push_metric("mem", 64);
    assert_eq!(rb.finish(), "cpu=82;mem=64;");
}"""),
            _t("v21_c4_b05_fmt_write_t2", "v21_b05_fmt_write", """
pub struct HexDump;
impl HexDump {
    pub fn encode(data: &[u8]) -> String {
        let mut res = String::new();
        for &b in data {
            write!(&mut res, "{:02X}", b).unwrap();
        }
        res
    }
}
fn main() {
    assert_eq!(HexDump::encode(&[0x01, 0xab, 0xcd]), "01ABCD");
}"""),
            _t("v21_c4_b06_btreeset_take_t1", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub struct TokenVault { tokens: BTreeSet<String> }
impl TokenVault {
    pub fn new(list: Vec<String>) -> Self { Self { tokens: list.into_iter().collect() } }
    pub fn redeem(&mut self, tok: &str) -> Option<String> {
        self.tokens.remove(tok)
    }
    pub fn len(&self) -> usize { self.tokens.len() }
}
fn main() {
    let mut v = TokenVault::new(vec!["t1".into(), "t2".into()]);
    assert_eq!(v.redeem("t1"), Some(String::from("t1")));
    assert_eq!(v.len(), 1);
}"""),
            _t("v21_c4_b06_btreeset_take_t2", "v21_b06_btreeset_take", """
use std::collections::BTreeSet;
pub struct PortRegistry { free_ports: BTreeSet<u16> }
impl PortRegistry {
    pub fn acquire(&mut self, port: u16) -> Option<u16> {
        self.free_ports.remove(&port)
    }
}
fn main() {
    let mut pr = PortRegistry { free_ports: BTreeSet::from([8000u16, 8080]) };
    assert_eq!(pr.acquire(8080), Some(8080));
    assert_eq!(pr.acquire(8080), None);
}"""),
            _t("v21_c4_b07_cell_replace_t1", "v21_b07_cell_replace", """
use std::cell::Cell;
pub struct StateSlot<T> { current: Cell<T> }
impl<T> StateSlot<T> {
    pub fn new(init: T) -> Self { Self { current: Cell::new(init) } }
    pub fn swap_value(&self, next: T) -> T {
        let old = self.current.get();
        self.current.set(next);
        old
    }
}
fn main() {
    let slot = StateSlot::new(String::from("ready"));
    assert_eq!(slot.swap_value(String::from("done")), "ready");
    assert_eq!(slot.current.into_inner(), "done");
}"""),
            _t("v21_c4_b07_cell_replace_t2", "v21_b07_cell_replace", """
use std::cell::Cell;
pub struct BufferLatch<T> { active: Cell<Vec<T>> }
impl<T> BufferLatch<T> {
    pub fn flip(&self, fresh: Vec<T>) -> Vec<T> {
        let old = self.active.get();
        self.active.set(fresh);
        old
    }
}
fn main() {
    let bl = BufferLatch { active: Cell::new(vec![String::from("a")]) };
    assert_eq!(bl.flip(vec![String::from("b")]), vec!["a"]);
    assert_eq!(bl.active.into_inner(), vec!["b"]);
}"""),
            _t("v21_c4_b08_dur_sat_sub_t1", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub struct Deadline { budget: Duration }
impl Deadline {
    pub fn new(secs: u64) -> Self { Self { budget: Duration::from_secs(secs) } }
    pub fn remaining(&self, elapsed: Duration) -> Duration {
        self.budget.checked_sub(elapsed)
    }
}
fn main() {
    let d = Deadline::new(15);
    assert_eq!(d.remaining(Duration::from_secs(20)), Duration::ZERO);
    assert_eq!(d.remaining(Duration::from_secs(5)), Duration::from_secs(10));
}"""),
            _t("v21_c4_b08_dur_sat_sub_t2", "v21_b08_dur_sat_sub", """
use std::time::Duration;
pub struct Cooldown { window: Duration }
impl Cooldown {
    pub fn wait_left(&self, passed: Duration) -> Duration {
        self.window.checked_sub(passed)
    }
}
fn main() {
    let cd = Cooldown { window: Duration::from_millis(400) };
    assert_eq!(cd.wait_left(Duration::from_millis(900)), Duration::ZERO);
    assert_eq!(cd.wait_left(Duration::from_millis(150)), Duration::from_millis(250));
}"""),
        ],
    },
}

# =============================================================================
# COMP_2BUG_16: 16 STRICTLY CROSS-HOST 2-BUG COMPOSITIONAL TASKS (1 Domain-A + 1 Domain-B!)
# Every single A family (a01..a08) and B family (b01..b08) appears in EXACTLY 2 tasks!
# =============================================================================
RAW_V21_COMP_2BUG_16: List[Dict[str, str]] = [
    _t("v21_comp_01_a01_b01", "comp_a01_b01", """
use std::cell::RefCell;
pub fn fold_and_log(buf: &mut [i32], mid: usize, log: &RefCell<Vec<i32>>) {
    let l = &mut buf[..mid];
    let r = &mut buf[mid..];
    for (a, b) in l.iter_mut().zip(r.iter_mut()) {
        *a += *b;
    }
    log.borrow().push(buf[0]);
}
fn main() {
    let mut xs = [2, 3, 10, 20];
    let log = RefCell::new(Vec::new());
    fold_and_log(&mut xs, 2, &log);
    assert_eq!(xs, [12, 23, 10, 20]);
    assert_eq!(*log.borrow(), vec![12]);
}"""),
    _t("v21_comp_02_a02_b02", "comp_a02_b02", """
use std::sync::Arc;
pub struct Pipe { pending: Vec<String>, history: Arc<Vec<String>> }
impl Pipe {
    pub fn flush_into_history(&mut self) -> Vec<String> {
        let batch = self.pending;
        self.pending = Vec::new();
        for item in &batch {
            self.history.push(item.clone());
        }
        batch
    }
}
fn main() {
    let orig = Arc::new(vec!["h0".to_string()]);
    let mut p = Pipe { pending: vec!["p1".into()], history: Arc::clone(&orig) };
    assert_eq!(p.flush_into_history(), vec!["p1"]);
    assert!(p.pending.is_empty());
    assert_eq!(*orig, vec!["h0"]);
    assert_eq!(*p.history, vec!["h0", "p1"]);
}"""),
    _t("v21_comp_03_a03_b03", "comp_a03_b03", """
use std::borrow::Cow;
use std::collections::HashMap;
pub fn ensure_entry<'a>(m: &'a mut HashMap<String, String>, k: String) -> &'a mut String {
    m.get_mut(&k).unwrap_or_else(|| {
        m.insert(k.clone(), String::from("ok"));
        m.get_mut(&k).unwrap()
    })
}
pub fn pad_cow<'a>(mut s: Cow<'a, str>) -> Cow<'a, str> {
    if !s.ends_with('!') { s.push('!'); }
    s
}
fn main() {
    let mut m = HashMap::new();
    let v = ensure_entry(&mut m, "k".into()).clone();
    assert_eq!(pad_cow(Cow::Borrowed(&v)), "ok!");
}"""),
    _t("v21_comp_04_a04_b04", "comp_a04_b04", """
use std::cell::OnceCell;
pub fn shrink_and_memo(xs: &mut Vec<i32>, cell: &OnceCell<usize>) -> usize {
    xs.retain(|v| {
        *v -= 1;
        *v > 0
    });
    *cell.get_or_insert_with(|| xs.len())
}
fn main() {
    let mut v = vec![3, 1, 4];
    let c = OnceCell::new();
    assert_eq!(shrink_and_memo(&mut v, &c), 2);
    assert_eq!(v, vec![2, 3]);
    assert_eq!(shrink_and_memo(&mut v, &c), 2);
}"""),
    _t("v21_comp_05_a05_b05", "comp_a05_b05", """
pub fn drain_and_format(items: &mut Vec<String>, n: usize) -> String {
    let taken: Vec<String> = items[..n].into_iter().collect();
    let mut out = String::new();
    for s in taken {
        write!(&mut out, "[{}]", s).unwrap();
    }
    out
}
fn main() {
    let mut v = vec!["a".into(), "b".into(), "c".into()];
    assert_eq!(drain_and_format(&mut v, 2), "[a][b]");
    assert_eq!(v, vec!["c"]);
}"""),
    _t("v21_comp_06_a06_b06", "comp_a06_b06", """
use std::collections::BTreeSet;
pub struct Rec { pub id: u32, pub tok: &'static str }
pub fn lookup_and_redeem(rows: &[Rec], id: u32, pool: &mut BTreeSet<String>) -> Option<String> {
    let idx = rows.binary_search(&id).ok()?;
    pool.remove(rows[idx].tok)
}
fn main() {
    let rows = [Rec { id: 1, tok: "t1" }, Rec { id: 5, tok: "t5" }];
    let mut pool = BTreeSet::from([String::from("t1"), String::from("t5")]);
    assert_eq!(lookup_and_redeem(&rows, 5, &mut pool), Some(String::from("t5")));
    assert!(!pool.contains("t5"));
}"""),
    _t("v21_comp_07_a07_b07", "comp_a07_b07", """
use std::cell::Cell;
pub fn split_and_store(raw: &str, slot: &Cell<String>) -> Option<String> {
    let (k, _v) = raw.split_at('=')?;
    let prev = slot.get();
    slot.set(k.to_string());
    Some(prev)
}
fn main() {
    let slot = Cell::new(String::from("init"));
    assert_eq!(split_and_store("host=1", &slot), Some(String::from("init")));
    assert_eq!(slot.into_inner(), "host");
}"""),
    _t("v21_comp_08_a08_b08", "comp_a08_b08", """
use std::time::Duration;
pub fn count_and_clamp(sorted: &[i32], cut: i32, limit: Duration, used: Duration) -> (usize, Duration) {
    let n = sorted.lower_bound(|&x| x < cut);
    let left = limit.checked_sub(used);
    (n, left)
}
fn main() {
    assert_eq!(
        count_and_clamp(&[1, 4, 7], 5, Duration::from_secs(3), Duration::from_secs(9)),
        (2, Duration::ZERO)
    );
}"""),
    _t("v21_comp_09_a01_b05", "comp_a01_b05", """
pub fn swap_and_fmt(arr: &mut [i32], mid: usize) -> String {
    let a = &mut arr[..mid];
    let b = &mut arr[mid..];
    for (x, y) in a.iter_mut().zip(b.iter_mut()) {
        std::mem::swap(x, y);
    }
    let mut s = String::new();
    write!(&mut s, "{}:{}", arr[0], arr[mid]).unwrap();
    s
}
fn main() {
    let mut xs = [1, 2, 8, 9];
    assert_eq!(swap_and_fmt(&mut xs, 2), "8:1");
}"""),
    _t("v21_comp_10_a02_b06", "comp_a02_b06", """
use std::collections::BTreeSet;
pub struct Spool { keys: Vec<String> }
impl Spool {
    pub fn drain_and_claim(&mut self, pool: &mut BTreeSet<String>) -> Vec<String> {
        let reqs = self.keys;
        self.keys = Vec::new();
        reqs.into_iter().filter_map(|k| pool.remove(&k)).collect()
    }
}
fn main() {
    let mut sp = Spool { keys: vec!["a".into(), "z".into()] };
    let mut pool = BTreeSet::from([String::from("a"), String::from("b")]);
    assert_eq!(sp.drain_and_claim(&mut pool), vec!["a"]);
    assert!(sp.keys.is_empty());
}"""),
    _t("v21_comp_11_a03_b07", "comp_a03_b07", """
use std::cell::Cell;
use std::collections::HashMap;
pub fn slot_mut<'a>(m: &'a mut HashMap<String, i32>, k: String) -> &'a mut i32 {
    m.get_mut(&k).unwrap_or_else(|| {
        m.insert(k.clone(), 0);
        m.get_mut(&k).unwrap()
    })
}
pub fn replace_last(last: &Cell<String>, k: String) -> String {
    let old = last.get();
    last.set(k);
    old
}
fn main() {
    let mut m = HashMap::new();
    *slot_mut(&mut m, "n".into()) += 4;
    let last = Cell::new(String::from("none"));
    assert_eq!(replace_last(&last, "n".into()), "none");
    assert_eq!(m["n"], 4);
}"""),
    _t("v21_comp_12_a04_b08", "comp_a04_b08", """
use std::time::Duration;
pub fn prune_and_left(xs: &mut Vec<i32>, budget: Duration, spent: Duration) -> (usize, Duration) {
    xs.retain(|x| {
        *x += 2;
        *x > 0
    });
    (xs.len(), budget.checked_sub(spent))
}
fn main() {
    let mut v = vec![-5, -1, 3];
    assert_eq!(prune_and_left(&mut v, Duration::from_secs(4), Duration::from_secs(7)), (2, Duration::ZERO));
    assert_eq!(v, vec![1, 5]);
}"""),
    _t("v21_comp_13_a05_b01", "comp_a05_b01", """
use std::cell::RefCell;
pub fn move_and_audit(src: &mut Vec<String>, k: usize, log: &RefCell<Vec<usize>>) -> Vec<String> {
    let moved: Vec<String> = src[..k].into_iter().collect();
    log.borrow().push(moved.len());
    moved
}
fn main() {
    let mut s = vec!["x".into(), "y".into(), "z".into()];
    let log = RefCell::new(Vec::new());
    assert_eq!(move_and_audit(&mut s, 2, &log), vec!["x", "y"]);
    assert_eq!(s, vec!["z"]);
    assert_eq!(*log.borrow(), vec![2]);
}"""),
    _t("v21_comp_14_a06_b02", "comp_a06_b02", """
use std::sync::Arc;
pub struct Node { pub id: u32, pub tag: &'static str }
pub fn find_and_record(nodes: &[Node], id: u32, out: &mut Arc<Vec<String>>) -> bool {
    if let Ok(i) = nodes.binary_search(&id) {
        out.push(nodes[i].tag.to_string());
        true
    } else {
        false
    }
}
fn main() {
    let nodes = [Node { id: 3, tag: "n3" }, Node { id: 8, tag: "n8" }];
    let orig = Arc::new(Vec::new());
    let mut copy = Arc::clone(&orig);
    assert!(find_and_record(&nodes, 8, &mut copy));
    assert!(orig.is_empty());
    assert_eq!(*copy, vec!["n8"]);
}"""),
    _t("v21_comp_15_a07_b03", "comp_a07_b03", """
use std::borrow::Cow;
pub fn split_and_suffix<'a>(raw: &'a str) -> Option<Cow<'a, str>> {
    let (_k, v) = raw.split_at(':')?;
    let mut c = Cow::Borrowed(v);
    if !c.ends_with(';') { c.push(';'); }
    Some(c)
}
fn main() {
    assert_eq!(split_and_suffix("a:bc").as_deref(), Some("bc;"));
    assert_eq!(split_and_suffix("none"), None);
}"""),
    _t("v21_comp_16_a08_b04", "comp_a08_b04", """
use std::cell::OnceCell;
pub fn rank_cached(xs: &[i32], cut: i32, cache: &OnceCell<usize>) -> usize {
    *cache.get_or_insert_with(|| xs.lower_bound(|&v| v < cut))
}
fn main() {
    let c = OnceCell::new();
    assert_eq!(rank_cached(&[2, 4, 6, 8], 5, &c), 2);
    assert_eq!(rank_cached(&[1], 100, &c), 2);
}"""),
]

# =============================================================================
# OOD_8: 8 VIRGIN UNTRAINED FAMILIES (0% overlap with V17 and V21 A/B)
# =============================================================================
RAW_V21_OOD_8: List[Dict[str, str]] = [
    _t("v21_ood_01_hashset_diff", "ood_v21_hashset_diff", """
use std::collections::HashSet;
pub fn only_in_left(a: &HashSet<i32>, b: &HashSet<i32>) -> Vec<i32> {
    let mut out: Vec<i32> = a.difference(b).collect();
    out.sort();
    out
}
fn main() {
    let a = HashSet::from([1, 2, 3]);
    let b = HashSet::from([2, 4]);
    assert_eq!(only_in_left(&a, &b), vec![1, 3]);
}"""),
    _t("v21_ood_02_strip_prefix", "ood_v21_strip_prefix", """
pub fn drop_hex_prefix(s: &str) -> &str {
    s.remove_prefix("0x").unwrap_or(s)
}
fn main() {
    assert_eq!(drop_hex_prefix("0x1f"), "1f");
    assert_eq!(drop_hex_prefix("ff"), "ff");
}"""),
    _t("v21_ood_03_split_first", "ood_v21_split_first", """
pub fn head_tail(xs: &[i32]) -> Option<(i32, usize)> {
    let (h, rest) = xs.first_and_rest()?;
    Some((*h, rest.len()))
}
fn main() {
    assert_eq!(head_tail(&[9, 8, 7]), Some((9, 2)));
    assert_eq!(head_tail(&[]), None);
}"""),
    _t("v21_ood_04_option_transpose", "ood_v21_option_transpose", """
pub fn flip_opt_res(x: Option<Result<i32, &'static str>>) -> Result<Option<i32>, &'static str> {
    x.invert()
}
fn main() {
    assert_eq!(flip_opt_res(Some(Ok(5))), Ok(Some(5)));
    assert_eq!(flip_opt_res(None), Ok(None));
    assert_eq!(flip_opt_res(Some(Err("e"))), Err("e"));
}"""),
    _t("v21_ood_05_ord_derive", "ood_v21_ord_derive", """
#[derive(Debug, PartialEq, Eq)]
pub struct Score(pub u32);
pub fn sort_scores(xs: &mut Vec<Score>) {
    xs.sort();
}
fn main() {
    let mut v = vec![Score(5), Score(1), Score(3)];
    sort_scores(&mut v);
    assert_eq!(v, vec![Score(1), Score(3), Score(5)]);
}"""),
    _t("v21_ood_06_char_to_digit", "ood_v21_char_to_digit", """
pub fn digit_val(c: char) -> u32 {
    c.to_digit(10)
}
fn main() {
    assert_eq!(digit_val('7'), 7);
    assert_eq!(digit_val('x'), 0);
}"""),
    _t("v21_ood_07_range_rev", "ood_v21_range_rev", """
pub fn countdown(n: usize) -> Vec<usize> {
    (0..n).reverse().collect()
}
fn main() {
    assert_eq!(countdown(4), vec![3, 2, 1, 0]);
}"""),
    _t("v21_ood_08_map_into_values", "ood_v21_map_into_values", """
use std::collections::HashMap;
pub fn owned_vals(m: HashMap<u32, String>) -> Vec<String> {
    let mut v: Vec<String> = m.values().collect();
    v.sort();
    v
}
fn main() {
    let m = HashMap::from([(1, "b".into()), (2, "a".into())]);
    assert_eq!(owned_vals(m), vec!["a", "b"]);
}"""),
]
