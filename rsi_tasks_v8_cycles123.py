"""Cycles 1–3 of the 5-Cycle Zero-Skeleton-Overlap Multi-Context Rust Benchmark (`rsi_tasks_v8_cycles123.py`).

Each family has 6 structurally distinct programs (ZERO normalized AST/token-skeleton overlap):
  - `d1`, `d2`, `d3` (DISCOVER): standalone fn, struct+impl method, control-flow/loop/match context
  - `gv` (GATE_VAL): disjoint validation structure for external PoM gate
  - `t1`, `t2` (HELD_OUT_TEST): multi-method struct/impl + multi-module `mod` / enum / composition programs

Strict anti-shortcut behavioral assertions throughout (e.g. `assert!(...is_empty())` on every
`mem_take_strict` task so `.clone()` fails; `Rc::strong_count` on every `rc_clone_share` task).
"""
from __future__ import annotations

from typing import Dict, List

RAW_V8_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Ownership, Slices & Moves (4 families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: mem_take_strict (STRICT `.is_empty()` on EVERY task!) ---
            {
                "id": "c1_f01_mem_take_d1",
                "family": "mem_take_strict",
                "buggy": (
                    "struct Packet { body: String }\n"
                    "fn extract_body(p: &mut Packet) -> String {\n"
                    "    p.body\n"
                    "}\n"
                    "fn main() { let mut p = Packet { body: String::from(\"msg\") }; assert_eq!(extract_body(&mut p), \"msg\"); assert!(p.body.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "struct Packet { body: String }\n"
                    "fn extract_body(p: &mut Packet) -> String {\n"
                    "    std::mem::take(&mut p.body)\n"
                    "}\n"
                    "fn main() { let mut p = Packet { body: String::from(\"msg\") }; assert_eq!(extract_body(&mut p), \"msg\"); assert!(p.body.is_empty()); }\n"
                ),
            },
            {
                "id": "c1_f01_mem_take_d2",
                "family": "mem_take_strict",
                "buggy": (
                    "struct Spool { items: Vec<i32>, count: usize }\n"
                    "impl Spool {\n"
                    "    fn flush(&mut self) -> Vec<i32> {\n"
                    "        self.count += 1;\n"
                    "        self.items\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Spool { items: vec![4, 9], count: 0 }; assert_eq!(s.flush(), vec![4, 9]); assert!(s.items.is_empty()); assert_eq!(s.count, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct Spool { items: Vec<i32>, count: usize }\n"
                    "impl Spool {\n"
                    "    fn flush(&mut self) -> Vec<i32> {\n"
                    "        self.count += 1;\n"
                    "        std::mem::take(&mut self.items)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Spool { items: vec![4, 9], count: 0 }; assert_eq!(s.flush(), vec![4, 9]); assert!(s.items.is_empty()); assert_eq!(s.count, 1); }\n"
                ),
            },
            {
                "id": "c1_f01_mem_take_d3",
                "family": "mem_take_strict",
                "buggy": (
                    "struct Buffer { text: String, ready: bool }\n"
                    "fn pop_if_ready(b: &mut Buffer) -> Option<String> {\n"
                    "    if b.ready {\n"
                    "        b.ready = false;\n"
                    "        Some(b.text)\n"
                    "    } else {\n"
                    "        None\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Buffer { text: String::from(\"ok\"), ready: true }; assert_eq!(pop_if_ready(&mut b), Some(String::from(\"ok\"))); assert!(b.text.is_empty()); assert!(!b.ready); }\n"
                ),
                "_oracle_gold": (
                    "struct Buffer { text: String, ready: bool }\n"
                    "fn pop_if_ready(b: &mut Buffer) -> Option<String> {\n"
                    "    if b.ready {\n"
                    "        b.ready = false;\n"
                    "        Some(std::mem::take(&mut b.text))\n"
                    "    } else {\n"
                    "        None\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Buffer { text: String::from(\"ok\"), ready: true }; assert_eq!(pop_if_ready(&mut b), Some(String::from(\"ok\"))); assert!(b.text.is_empty()); assert!(!b.ready); }\n"
                ),
            },
            # --- Family 1.2: split_at_mut_slice ---
            {
                "id": "c1_f02_split_at_mut_d1",
                "family": "split_at_mut_slice",
                "buggy": (
                    "fn add_pair(xs: &mut [i32]) {\n"
                    "    let a = &mut xs[0];\n"
                    "    let b = &mut xs[1];\n"
                    "    *a += 3;\n"
                    "    *b += 5;\n"
                    "}\n"
                    "fn main() { let mut v = [1, 2]; add_pair(&mut v); assert_eq!(v, [4, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn add_pair(xs: &mut [i32]) {\n"
                    "    let (left, right) = xs.split_at_mut(1);\n"
                    "    left[0] += 3;\n"
                    "    right[0] += 5;\n"
                    "}\n"
                    "fn main() { let mut v = [1, 2]; add_pair(&mut v); assert_eq!(v, [4, 7]); }\n"
                ),
            },
            {
                "id": "c1_f02_split_at_mut_d2",
                "family": "split_at_mut_slice",
                "buggy": (
                    "struct Grid { cells: Vec<i32> }\n"
                    "impl Grid {\n"
                    "    fn swap_split(&mut self, mid: usize) {\n"
                    "        let p = &mut self.cells[0];\n"
                    "        let q = &mut self.cells[mid];\n"
                    "        std::mem::swap(p, q);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g = Grid { cells: vec![10, 20, 30, 40] }; g.swap_split(2); assert_eq!(g.cells, vec![30, 20, 10, 40]); }\n"
                ),
                "_oracle_gold": (
                    "struct Grid { cells: Vec<i32> }\n"
                    "impl Grid {\n"
                    "    fn swap_split(&mut self, mid: usize) {\n"
                    "        let (lo, hi) = self.cells.split_at_mut(mid);\n"
                    "        std::mem::swap(&mut lo[0], &mut hi[0]);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g = Grid { cells: vec![10, 20, 30, 40] }; g.swap_split(2); assert_eq!(g.cells, vec![30, 20, 10, 40]); }\n"
                ),
            },
            {
                "id": "c1_f02_split_at_mut_d3",
                "family": "split_at_mut_slice",
                "buggy": (
                    "fn shift_if_big(buf: &mut [i32], idx: usize, delta: i32) {\n"
                    "    let head = &mut buf[0];\n"
                    "    let tail = &mut buf[idx];\n"
                    "    if *head >= delta {\n"
                    "        *head -= delta;\n"
                    "        *tail += delta;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = [15, 0, 5]; shift_if_big(&mut a, 2, 6); assert_eq!(a, [9, 0, 11]); }\n"
                ),
                "_oracle_gold": (
                    "fn shift_if_big(buf: &mut [i32], idx: usize, delta: i32) {\n"
                    "    let (l, r) = buf.split_at_mut(idx);\n"
                    "    if l[0] >= delta {\n"
                    "        l[0] -= delta;\n"
                    "        r[0] += delta;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = [15, 0, 5]; shift_if_big(&mut a, 2, 6); assert_eq!(a, [9, 0, 11]); }\n"
                ),
            },
            # --- Family 1.3: slice_from_ref_single ---
            {
                "id": "c1_f03_slice_from_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn sum_slice(xs: &[i32]) -> i32 { xs.iter().sum() }\n"
                    "fn sum_one(v: &i32) -> i32 {\n"
                    "    sum_slice(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_one(&14), 14); }\n"
                ),
                "_oracle_gold": (
                    "fn sum_slice(xs: &[i32]) -> i32 { xs.iter().sum() }\n"
                    "fn sum_one(v: &i32) -> i32 {\n"
                    "    sum_slice(std::slice::from_ref(v))\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_one(&14), 14); }\n"
                ),
            },
            {
                "id": "c1_f03_slice_from_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn byte_xor(bs: &[u8]) -> u8 { bs.iter().fold(0, |a, &b| a ^ b) }\n"
                    "struct Frame { hdr: u8, pad: u8 }\n"
                    "impl Frame {\n"
                    "    fn digest(&self) -> u8 {\n"
                    "        byte_xor(&self.hdr) ^ self.pad\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Frame { hdr: 0b1010, pad: 0b0101 }; assert_eq!(f.digest(), 0b1111); }\n"
                ),
                "_oracle_gold": (
                    "fn byte_xor(bs: &[u8]) -> u8 { bs.iter().fold(0, |a, &b| a ^ b) }\n"
                    "struct Frame { hdr: u8, pad: u8 }\n"
                    "impl Frame {\n"
                    "    fn digest(&self) -> u8 {\n"
                    "        byte_xor(std::slice::from_ref(&self.hdr)) ^ self.pad\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Frame { hdr: 0b1010, pad: 0b0101 }; assert_eq!(f.digest(), 0b1111); }\n"
                ),
            },
            {
                "id": "c1_f03_slice_from_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn max_in(xs: &[i32]) -> i32 { xs.iter().copied().max().unwrap_or(0) }\n"
                    "fn clamp_ref(x: &i32, cap: i32) -> i32 {\n"
                    "    let m = max_in(x);\n"
                    "    if m > cap { cap } else { m }\n"
                    "}\n"
                    "fn main() { assert_eq!(clamp_ref(&25, 10), 10); assert_eq!(clamp_ref(&4, 10), 4); }\n"
                ),
                "_oracle_gold": (
                    "fn max_in(xs: &[i32]) -> i32 { xs.iter().copied().max().unwrap_or(0) }\n"
                    "fn clamp_ref(x: &i32, cap: i32) -> i32 {\n"
                    "    let m = max_in(std::slice::from_ref(x));\n"
                    "    if m > cap { cap } else { m }\n"
                    "}\n"
                    "fn main() { assert_eq!(clamp_ref(&25, 10), 10); assert_eq!(clamp_ref(&4, 10), 4); }\n"
                ),
            },
            # --- Family 1.4: vec_into_boxed_slice ---
            {
                "id": "c1_f04_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn freeze_nums(v: Vec<i32>) -> Box<[i32]> {\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(&*freeze_nums(vec![3, 7]), &[3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn freeze_nums(v: Vec<i32>) -> Box<[i32]> {\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*freeze_nums(vec![3, 7]), &[3, 7]); }\n"
                ),
            },
            {
                "id": "c1_f04_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct Collector { data: Vec<u16> }\n"
                    "impl Collector {\n"
                    "    fn add(&mut self, x: u16) { self.data.push(x); }\n"
                    "    fn build(self) -> Box<[u16]> {\n"
                    "        self.data\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Collector { data: Vec::new() }; c.add(5); c.add(8); assert_eq!(&*c.build(), &[5, 8]); }\n"
                ),
                "_oracle_gold": (
                    "struct Collector { data: Vec<u16> }\n"
                    "impl Collector {\n"
                    "    fn add(&mut self, x: u16) { self.data.push(x); }\n"
                    "    fn build(self) -> Box<[u16]> {\n"
                    "        self.data.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Collector { data: Vec::new() }; c.add(5); c.add(8); assert_eq!(&*c.build(), &[5, 8]); }\n"
                ),
            },
            {
                "id": "c1_f04_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn positive_scaled(xs: &[i32], mult: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for &x in xs {\n"
                    "        if x > 0 { out.push(x * mult); }\n"
                    "    }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(&*positive_scaled(&[-2, 3, 0, 4], 2), &[6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn positive_scaled(xs: &[i32], mult: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for &x in xs {\n"
                    "        if x > 0 { out.push(x * mult); }\n"
                    "    }\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*positive_scaled(&[-2, 3, 0, 4], 2), &[6, 8]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "c1_f01_mem_take_gv",
                "family": "mem_take_strict",
                "buggy": (
                    "struct Inbox { lines: Vec<String> }\n"
                    "impl Inbox {\n"
                    "    fn take_and_count(&mut self) -> (Vec<String>, usize) {\n"
                    "        let n = self.lines.len();\n"
                    "        let out = self.lines;\n"
                    "        (out, n)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut i = Inbox { lines: vec![String::from(\"a\"), String::from(\"b\")] }; let (v, n) = i.take_and_count(); assert_eq!(n, 2); assert_eq!(v.len(), 2); assert!(i.lines.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "struct Inbox { lines: Vec<String> }\n"
                    "impl Inbox {\n"
                    "    fn take_and_count(&mut self) -> (Vec<String>, usize) {\n"
                    "        let n = self.lines.len();\n"
                    "        let out = std::mem::take(&mut self.lines);\n"
                    "        (out, n)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut i = Inbox { lines: vec![String::from(\"a\"), String::from(\"b\")] }; let (v, n) = i.take_and_count(); assert_eq!(n, 2); assert_eq!(v.len(), 2); assert!(i.lines.is_empty()); }\n"
                ),
            },
            {
                "id": "c1_f02_split_at_mut_gv",
                "family": "split_at_mut_slice",
                "buggy": (
                    "fn rebalance(arr: &mut [i32], cut: usize) -> i32 {\n"
                    "    let a = &mut arr[0];\n"
                    "    let b = &mut arr[cut];\n"
                    "    let diff = (*a - *b) / 2;\n"
                    "    *a -= diff;\n"
                    "    *b += diff;\n"
                    "    *a + *b\n"
                    "}\n"
                    "fn main() { let mut d = [20, 5, 10]; assert_eq!(rebalance(&mut d, 2), 30); assert_eq!(d, [15, 5, 15]); }\n"
                ),
                "_oracle_gold": (
                    "fn rebalance(arr: &mut [i32], cut: usize) -> i32 {\n"
                    "    let (lo, hi) = arr.split_at_mut(cut);\n"
                    "    let diff = (lo[0] - hi[0]) / 2;\n"
                    "    lo[0] -= diff;\n"
                    "    hi[0] += diff;\n"
                    "    lo[0] + hi[0]\n"
                    "}\n"
                    "fn main() { let mut d = [20, 5, 10]; assert_eq!(rebalance(&mut d, 2), 30); assert_eq!(d, [15, 5, 15]); }\n"
                ),
            },
            {
                "id": "c1_f03_slice_from_ref_gv",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn count_even(xs: &[i32]) -> usize { xs.iter().filter(|x| **x % 2 == 0).count() }\n"
                    "fn score_item(v: &i32, bonus: usize) -> usize {\n"
                    "    let base = count_even(v);\n"
                    "    base * 10 + bonus\n"
                    "}\n"
                    "fn main() { assert_eq!(score_item(&8, 3), 13); assert_eq!(score_item(&7, 3), 3); }\n"
                ),
                "_oracle_gold": (
                    "fn count_even(xs: &[i32]) -> usize { xs.iter().filter(|x| **x % 2 == 0).count() }\n"
                    "fn score_item(v: &i32, bonus: usize) -> usize {\n"
                    "    let base = count_even(std::slice::from_ref(v));\n"
                    "    base * 10 + bonus\n"
                    "}\n"
                    "fn main() { assert_eq!(score_item(&8, 3), 13); assert_eq!(score_item(&7, 3), 3); }\n"
                ),
            },
            {
                "id": "c1_f04_boxed_slice_gv",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn reversed_box(src: &[i32]) -> Box<[i32]> {\n"
                    "    let mut v: Vec<i32> = src.to_vec();\n"
                    "    v.reverse();\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(&*reversed_box(&[1, 2, 3]), &[3, 2, 1]); }\n"
                ),
                "_oracle_gold": (
                    "fn reversed_box(src: &[i32]) -> Box<[i32]> {\n"
                    "    let mut v: Vec<i32> = src.to_vec();\n"
                    "    v.reverse();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*reversed_box(&[1, 2, 3]), &[3, 2, 1]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "c1_f01_mem_take_t1",
                "family": "mem_take_strict",
                "buggy": (
                    "struct Journal { entries: Vec<i32>, archived: usize }\n"
                    "impl Journal {\n"
                    "    fn push(&mut self, v: i32) { self.entries.push(v); }\n"
                    "    fn archive_sum(&mut self) -> i32 {\n"
                    "        let batch = self.entries;\n"
                    "        self.archived += batch.len();\n"
                    "        batch.into_iter().sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut j = Journal { entries: Vec::new(), archived: 0 }; j.push(6); j.push(9); assert_eq!(j.archive_sum(), 15); assert!(j.entries.is_empty()); assert_eq!(j.archived, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Journal { entries: Vec<i32>, archived: usize }\n"
                    "impl Journal {\n"
                    "    fn push(&mut self, v: i32) { self.entries.push(v); }\n"
                    "    fn archive_sum(&mut self) -> i32 {\n"
                    "        let batch = std::mem::take(&mut self.entries);\n"
                    "        self.archived += batch.len();\n"
                    "        batch.into_iter().sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut j = Journal { entries: Vec::new(), archived: 0 }; j.push(6); j.push(9); assert_eq!(j.archive_sum(), 15); assert!(j.entries.is_empty()); assert_eq!(j.archived, 2); }\n"
                ),
            },
            {
                "id": "c1_f01_mem_take_t2",
                "family": "mem_take_strict",
                "buggy": (
                    "mod queue {\n"
                    "    pub struct Stage { pub payload: String }\n"
                    "    pub fn drain_upper(st: &mut Stage) -> String {\n"
                    "        let s = st.payload;\n"
                    "        s.to_uppercase()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut st = queue::Stage { payload: String::from(\"go\") }; assert_eq!(queue::drain_upper(&mut st), \"GO\"); assert!(st.payload.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "mod queue {\n"
                    "    pub struct Stage { pub payload: String }\n"
                    "    pub fn drain_upper(st: &mut Stage) -> String {\n"
                    "        let s = std::mem::take(&mut st.payload);\n"
                    "        s.to_uppercase()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut st = queue::Stage { payload: String::from(\"go\") }; assert_eq!(queue::drain_upper(&mut st), \"GO\"); assert!(st.payload.is_empty()); }\n"
                ),
            },
            {
                "id": "c1_f02_split_at_mut_t1",
                "family": "split_at_mut_slice",
                "buggy": (
                    "struct Ledger { buckets: Vec<i32> }\n"
                    "impl Ledger {\n"
                    "    fn total(&self) -> i32 { self.buckets.iter().sum() }\n"
                    "    fn move_funds(&mut self, dst: usize, amt: i32) {\n"
                    "        let from = &mut self.buckets[0];\n"
                    "        let to = &mut self.buckets[dst];\n"
                    "        *from -= amt;\n"
                    "        *to += amt;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { buckets: vec![50, 10, 20] }; l.move_funds(2, 12); assert_eq!(l.buckets, vec![38, 10, 32]); assert_eq!(l.total(), 80); }\n"
                ),
                "_oracle_gold": (
                    "struct Ledger { buckets: Vec<i32> }\n"
                    "impl Ledger {\n"
                    "    fn total(&self) -> i32 { self.buckets.iter().sum() }\n"
                    "    fn move_funds(&mut self, dst: usize, amt: i32) {\n"
                    "        let (a, b) = self.buckets.split_at_mut(dst);\n"
                    "        a[0] -= amt;\n"
                    "        b[0] += amt;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { buckets: vec![50, 10, 20] }; l.move_funds(2, 12); assert_eq!(l.buckets, vec![38, 10, 32]); assert_eq!(l.total(), 80); }\n"
                ),
            },
            {
                "id": "c1_f02_split_at_mut_t2",
                "family": "split_at_mut_slice",
                "buggy": (
                    "mod ops {\n"
                    "    pub fn mirror_ends(xs: &mut [i32]) {\n"
                    "        let n = xs.len();\n"
                    "        let first = &mut xs[0];\n"
                    "        let last = &mut xs[n - 1];\n"
                    "        let avg = (*first + *last) / 2;\n"
                    "        *first = avg;\n"
                    "        *last = avg;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = [10, 99, 20]; ops::mirror_ends(&mut a); assert_eq!(a, [15, 99, 15]); }\n"
                ),
                "_oracle_gold": (
                    "mod ops {\n"
                    "    pub fn mirror_ends(xs: &mut [i32]) {\n"
                    "        let n = xs.len();\n"
                    "        let (lo, hi) = xs.split_at_mut(n - 1);\n"
                    "        let avg = (lo[0] + hi[0]) / 2;\n"
                    "        lo[0] = avg;\n"
                    "        hi[0] = avg;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = [10, 99, 20]; ops::mirror_ends(&mut a); assert_eq!(a, [15, 99, 15]); }\n"
                ),
            },
            {
                "id": "c1_f03_slice_from_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn dot_ones(xs: &[i32]) -> i32 { xs.iter().map(|v| v * 2).sum() }\n"
                    "struct Sensor { reading: i32, bias: i32 }\n"
                    "impl Sensor {\n"
                    "    fn raw(&self) -> i32 { self.reading }\n"
                    "    fn calibrated(&self) -> i32 {\n"
                    "        dot_ones(&self.reading) + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Sensor { reading: 9, bias: 3 }; assert_eq!(s.raw(), 9); assert_eq!(s.calibrated(), 21); }\n"
                ),
                "_oracle_gold": (
                    "fn dot_ones(xs: &[i32]) -> i32 { xs.iter().map(|v| v * 2).sum() }\n"
                    "struct Sensor { reading: i32, bias: i32 }\n"
                    "impl Sensor {\n"
                    "    fn raw(&self) -> i32 { self.reading }\n"
                    "    fn calibrated(&self) -> i32 {\n"
                    "        dot_ones(std::slice::from_ref(&self.reading)) + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Sensor { reading: 9, bias: 3 }; assert_eq!(s.raw(), 9); assert_eq!(s.calibrated(), 21); }\n"
                ),
            },
            {
                "id": "c1_f03_slice_from_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod crc {\n"
                    "    pub fn check_bytes(bs: &[u8]) -> usize { bs.iter().map(|&b| b as usize).sum() }\n"
                    "    pub fn single_tag(b: &u8, flag: bool) -> usize {\n"
                    "        let base = check_bytes(b);\n"
                    "        if flag { base + 1 } else { base }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(crc::single_tag(&10u8, true), 11); assert_eq!(crc::single_tag(&10u8, false), 10); }\n"
                ),
                "_oracle_gold": (
                    "mod crc {\n"
                    "    pub fn check_bytes(bs: &[u8]) -> usize { bs.iter().map(|&b| b as usize).sum() }\n"
                    "    pub fn single_tag(b: &u8, flag: bool) -> usize {\n"
                    "        let base = check_bytes(std::slice::from_ref(b));\n"
                    "        if flag { base + 1 } else { base }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(crc::single_tag(&10u8, true), 11); assert_eq!(crc::single_tag(&10u8, false), 10); }\n"
                ),
            },
            {
                "id": "c1_f04_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct Batch { vals: Vec<i32> }\n"
                    "impl Batch {\n"
                    "    fn push_abs(&mut self, x: i32) { self.vals.push(x.abs()); }\n"
                    "    fn len(&self) -> usize { self.vals.len() }\n"
                    "    fn seal(mut self) -> Box<[i32]> {\n"
                    "        self.vals.sort();\n"
                    "        self.vals\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Batch { vals: Vec::new() }; b.push_abs(-9); b.push_abs(2); assert_eq!(b.len(), 2); assert_eq!(&*b.seal(), &[2, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct Batch { vals: Vec<i32> }\n"
                    "impl Batch {\n"
                    "    fn push_abs(&mut self, x: i32) { self.vals.push(x.abs()); }\n"
                    "    fn len(&self) -> usize { self.vals.len() }\n"
                    "    fn seal(mut self) -> Box<[i32]> {\n"
                    "        self.vals.sort();\n"
                    "        self.vals.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Batch { vals: Vec::new() }; b.push_abs(-9); b.push_abs(2); assert_eq!(b.len(), 2); assert_eq!(&*b.seal(), &[2, 9]); }\n"
                ),
            },
            {
                "id": "c1_f04_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod pack {\n"
                    "    pub fn evens_only(raw: &[i32]) -> Box<[i32]> {\n"
                    "        let kept: Vec<i32> = raw.iter().copied().filter(|n| n % 2 == 0).collect();\n"
                    "        kept\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(&*pack::evens_only(&[1, 4, 7, 8]), &[4, 8]); }\n"
                ),
                "_oracle_gold": (
                    "mod pack {\n"
                    "    pub fn evens_only(raw: &[i32]) -> Box<[i32]> {\n"
                    "        let kept: Vec<i32> = raw.iter().copied().filter(|n| n % 2 == 0).collect();\n"
                    "        kept.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(&*pack::evens_only(&[1, 4, 7, 8]), &[4, 8]); }\n"
                ),
            },
        ],
    },

    # =========================================================================
    # CYCLE 2: Traits, Maps & Object Safety (4 families)
    # =========================================================================
    2: {
        "discover": [
            # --- Family 2.1: btreemap_ord_derive ---
            {
                "id": "c2_f05_btree_ord_d1",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Rank(u32);\n"
                    "fn store_rank(k: u32, v: i32) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    m.insert(Rank(k), v);\n"
                    "    m[&Rank(k)]\n"
                    "}\n"
                    "fn main() { assert_eq!(store_rank(3, 99), 99); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Rank(u32);\n"
                    "fn store_rank(k: u32, v: i32) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    m.insert(Rank(k), v);\n"
                    "    m[&Rank(k)]\n"
                    "}\n"
                    "fn main() { assert_eq!(store_rank(3, 99), 99); }\n"
                ),
            },
            {
                "id": "c2_f05_btree_ord_d2",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct SlotKey { group: u8, idx: u16 }\n"
                    "struct Table { map: BTreeMap<SlotKey, i32> }\n"
                    "impl Table {\n"
                    "    fn put(&mut self, group: u8, idx: u16, val: i32) {\n"
                    "        self.map.insert(SlotKey { group, idx }, val);\n"
                    "    }\n"
                    "    fn last_val(&self) -> i32 { *self.map.values().next_back().unwrap() }\n"
                    "}\n"
                    "fn main() { let mut t = Table { map: BTreeMap::new() }; t.put(1, 2, 10); t.put(2, 0, 50); assert_eq!(t.last_val(), 50); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct SlotKey { group: u8, idx: u16 }\n"
                    "struct Table { map: BTreeMap<SlotKey, i32> }\n"
                    "impl Table {\n"
                    "    fn put(&mut self, group: u8, idx: u16, val: i32) {\n"
                    "        self.map.insert(SlotKey { group, idx }, val);\n"
                    "    }\n"
                    "    fn last_val(&self) -> i32 { *self.map.values().next_back().unwrap() }\n"
                    "}\n"
                    "fn main() { let mut t = Table { map: BTreeMap::new() }; t.put(1, 2, 10); t.put(2, 0, 50); assert_eq!(t.last_val(), 50); }\n"
                ),
            },
            {
                "id": "c2_f05_btree_ord_d3",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Score(i32);\n"
                    "fn sorted_labels(pairs: &[(i32, &'static str)]) -> Vec<&'static str> {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(s, lbl) in pairs { m.insert(Score(s), lbl); }\n"
                    "    m.into_values().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(sorted_labels(&[(20, \"b\"), (10, \"a\")]), vec![\"a\", \"b\"]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Score(i32);\n"
                    "fn sorted_labels(pairs: &[(i32, &'static str)]) -> Vec<&'static str> {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(s, lbl) in pairs { m.insert(Score(s), lbl); }\n"
                    "    m.into_values().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(sorted_labels(&[(20, \"b\"), (10, \"a\")]), vec![\"a\", \"b\"]); }\n"
                ),
            },
            # --- Family 2.2: hashmap_hash_derive ---
            {
                "id": "c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct NodeId(u32);\n"
                    "fn insert_node(id: u32, v: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(NodeId(id), v);\n"
                    "    m[&NodeId(id)]\n"
                    "}\n"
                    "fn main() { assert_eq!(insert_node(7, 42), 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct NodeId(u32);\n"
                    "fn insert_node(id: u32, v: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(NodeId(id), v);\n"
                    "    m[&NodeId(id)]\n"
                    "}\n"
                    "fn main() { assert_eq!(insert_node(7, 42), 42); }\n"
                ),
            },
            {
                "id": "c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Coord { x: i32, y: i32 }\n"
                    "struct Board { tiles: HashMap<Coord, u8> }\n"
                    "impl Board {\n"
                    "    fn set(&mut self, x: i32, y: i32, v: u8) { self.tiles.insert(Coord { x, y }, v); }\n"
                    "    fn get(&self, x: i32, y: i32) -> u8 { *self.tiles.get(&Coord { x, y }).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut b = Board { tiles: HashMap::new() }; b.set(1, 2, 9); assert_eq!(b.get(1, 2), 9); assert_eq!(b.get(0, 0), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct Coord { x: i32, y: i32 }\n"
                    "struct Board { tiles: HashMap<Coord, u8> }\n"
                    "impl Board {\n"
                    "    fn set(&mut self, x: i32, y: i32, v: u8) { self.tiles.insert(Coord { x, y }, v); }\n"
                    "    fn get(&self, x: i32, y: i32) -> u8 { *self.tiles.get(&Coord { x, y }).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut b = Board { tiles: HashMap::new() }; b.set(1, 2, 9); assert_eq!(b.get(1, 2), 9); assert_eq!(b.get(0, 0), 0); }\n"
                ),
            },
            {
                "id": "c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct PairKey(u8, u8);\n"
                    "fn count_pairs(items: &[(u8, u8)]) -> usize {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(a, b) in items { *m.entry(PairKey(a, b)).or_insert(0usize) += 1; }\n"
                    "    m.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_pairs(&[(1, 2), (3, 4), (1, 2)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct PairKey(u8, u8);\n"
                    "fn count_pairs(items: &[(u8, u8)]) -> usize {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(a, b) in items { *m.entry(PairKey(a, b)).or_insert(0usize) += 1; }\n"
                    "    m.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_pairs(&[(1, 2), (3, 4), (1, 2)]), 2); }\n"
                ),
            },
            # --- Family 2.3: hashmap_entry_deref ---
            {
                "id": "c2_f07_entry_deref_d1",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn bump(m: &mut HashMap<&'static str, usize>, k: &'static str) {\n"
                    "    m.entry(k).or_insert(0) += 1;\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::new(); bump(&mut m, \"a\"); bump(&mut m, \"a\"); assert_eq!(m[\"a\"], 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn bump(m: &mut HashMap<&'static str, usize>, k: &'static str) {\n"
                    "    *m.entry(k).or_insert(0) += 1;\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::new(); bump(&mut m, \"a\"); bump(&mut m, \"a\"); assert_eq!(m[\"a\"], 2); }\n"
                ),
            },
            {
                "id": "c2_f07_entry_deref_d2",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Tally { map: HashMap<i32, i32> }\n"
                    "impl Tally {\n"
                    "    fn add_weight(&mut self, id: i32, w: i32) {\n"
                    "        self.map.entry(id).or_insert(0) += w;\n"
                    "    }\n"
                    "    fn get(&self, id: i32) -> i32 { *self.map.get(&id).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut t = Tally { map: HashMap::new() }; t.add_weight(3, 5); t.add_weight(3, 4); assert_eq!(t.get(3), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Tally { map: HashMap<i32, i32> }\n"
                    "impl Tally {\n"
                    "    fn add_weight(&mut self, id: i32, w: i32) {\n"
                    "        *self.map.entry(id).or_insert(0) += w;\n"
                    "    }\n"
                    "    fn get(&self, id: i32) -> i32 { *self.map.get(&id).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut t = Tally { map: HashMap::new() }; t.add_weight(3, 5); t.add_weight(3, 4); assert_eq!(t.get(3), 9); }\n"
                ),
            },
            {
                "id": "c2_f07_entry_deref_d3",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn char_freq(s: &str) -> HashMap<char, usize> {\n"
                    "    let mut out = HashMap::new();\n"
                    "    for c in s.chars() {\n"
                    "        out.entry(c).or_insert(0) += 1;\n"
                    "    }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { let h = char_freq(\"aba\"); assert_eq!(h[&'a'], 2); assert_eq!(h[&'b'], 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn char_freq(s: &str) -> HashMap<char, usize> {\n"
                    "    let mut out = HashMap::new();\n"
                    "    for c in s.chars() {\n"
                    "        *out.entry(c).or_insert(0) += 1;\n"
                    "    }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { let h = char_freq(\"aba\"); assert_eq!(h[&'a'], 2); assert_eq!(h[&'b'], 1); }\n"
                ),
            },
            # --- Family 2.4: dyn_trait_sized_bound ---
            {
                "id": "c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Metric {\n"
                    "    fn value(&self) -> i32;\n"
                    "    fn zero() -> Self;\n"
                    "}\n"
                    "struct Ping(i32);\n"
                    "impl Metric for Ping {\n"
                    "    fn value(&self) -> i32 { self.0 }\n"
                    "    fn zero() -> Self { Ping(0) }\n"
                    "}\n"
                    "fn read_metric(m: &dyn Metric) -> i32 { m.value() }\n"
                    "fn main() { let p = Ping(11); assert_eq!(read_metric(&p), 11); }\n"
                ),
                "_oracle_gold": (
                    "trait Metric {\n"
                    "    fn value(&self) -> i32;\n"
                    "    fn zero() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Ping(i32);\n"
                    "impl Metric for Ping {\n"
                    "    fn value(&self) -> i32 { self.0 }\n"
                    "    fn zero() -> Self { Ping(0) }\n"
                    "}\n"
                    "fn read_metric(m: &dyn Metric) -> i32 { m.value() }\n"
                    "fn main() { let p = Ping(11); assert_eq!(read_metric(&p), 11); }\n"
                ),
            },
            {
                "id": "c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Step {\n"
                    "    fn apply(&self, x: i32) -> i32;\n"
                    "    fn fresh() -> Self;\n"
                    "}\n"
                    "struct AddN(i32);\n"
                    "impl Step for AddN {\n"
                    "    fn apply(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    fn fresh() -> Self { AddN(1) }\n"
                    "}\n"
                    "struct Pipeline<'a> { steps: Vec<&'a dyn Step> }\n"
                    "impl<'a> Pipeline<'a> {\n"
                    "    fn run(&self, mut v: i32) -> i32 {\n"
                    "        for s in &self.steps { v = s.apply(v); }\n"
                    "        v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = AddN(3); let b = AddN(4); let p = Pipeline { steps: vec![&a, &b] }; assert_eq!(p.run(10), 17); }\n"
                ),
                "_oracle_gold": (
                    "trait Step {\n"
                    "    fn apply(&self, x: i32) -> i32;\n"
                    "    fn fresh() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct AddN(i32);\n"
                    "impl Step for AddN {\n"
                    "    fn apply(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    fn fresh() -> Self { AddN(1) }\n"
                    "}\n"
                    "struct Pipeline<'a> { steps: Vec<&'a dyn Step> }\n"
                    "impl<'a> Pipeline<'a> {\n"
                    "    fn run(&self, mut v: i32) -> i32 {\n"
                    "        for s in &self.steps { v = s.apply(v); }\n"
                    "        v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = AddN(3); let b = AddN(4); let p = Pipeline { steps: vec![&a, &b] }; assert_eq!(p.run(10), 17); }\n"
                ),
            },
            {
                "id": "c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Check {\n"
                    "    fn ok(&self, n: i32) -> bool;\n"
                    "    fn empty() -> Self;\n"
                    "}\n"
                    "struct Above(i32);\n"
                    "impl Check for Above {\n"
                    "    fn ok(&self, n: i32) -> bool { n > self.0 }\n"
                    "    fn empty() -> Self { Above(0) }\n"
                    "}\n"
                    "fn count_pass(cs: &[&dyn Check], x: i32) -> usize {\n"
                    "    cs.iter().filter(|c| c.ok(x)).count()\n"
                    "}\n"
                    "fn main() { let c1 = Above(2); let c2 = Above(9); assert_eq!(count_pass(&[&c1, &c2], 5), 1); }\n"
                ),
                "_oracle_gold": (
                    "trait Check {\n"
                    "    fn ok(&self, n: i32) -> bool;\n"
                    "    fn empty() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Above(i32);\n"
                    "impl Check for Above {\n"
                    "    fn ok(&self, n: i32) -> bool { n > self.0 }\n"
                    "    fn empty() -> Self { Above(0) }\n"
                    "}\n"
                    "fn count_pass(cs: &[&dyn Check], x: i32) -> usize {\n"
                    "    cs.iter().filter(|c| c.ok(x)).count()\n"
                    "}\n"
                    "fn main() { let c1 = Above(2); let c2 = Above(9); assert_eq!(count_pass(&[&c1, &c2], 5), 1); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "c2_f05_btree_ord_gv",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Ver(u8, u8);\n"
                    "fn min_entry(items: &[(u8, u8, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, v) in items { m.insert(Ver(a, b), v); }\n"
                    "    *m.values().next().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(min_entry(&[(2, 0, 50), (1, 3, 12)]), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Ver(u8, u8);\n"
                    "fn min_entry(items: &[(u8, u8, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, v) in items { m.insert(Ver(a, b), v); }\n"
                    "    *m.values().next().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(min_entry(&[(2, 0, 50), (1, 3, 12)]), 12); }\n"
                ),
            },
            {
                "id": "c2_f06_hashmap_hash_gv",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Endpoint { host_id: u16, port: u16 }\n"
                    "fn lookup_or_default(pairs: &[(u16, u16, i32)], q: (u16, u16)) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(h, p, v) in pairs { m.insert(Endpoint { host_id: h, port: p }, v); }\n"
                    "    *m.get(&Endpoint { host_id: q.0, port: q.1 }).unwrap_or(&-1)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_or_default(&[(1, 80, 5)], (1, 80)), 5); assert_eq!(lookup_or_default(&[(1, 80, 5)], (2, 80)), -1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct Endpoint { host_id: u16, port: u16 }\n"
                    "fn lookup_or_default(pairs: &[(u16, u16, i32)], q: (u16, u16)) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(h, p, v) in pairs { m.insert(Endpoint { host_id: h, port: p }, v); }\n"
                    "    *m.get(&Endpoint { host_id: q.0, port: q.1 }).unwrap_or(&-1)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_or_default(&[(1, 80, 5)], (1, 80)), 5); assert_eq!(lookup_or_default(&[(1, 80, 5)], (2, 80)), -1); }\n"
                ),
            },
            {
                "id": "c2_f07_entry_deref_gv",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn sum_by_mod(xs: &[i32], m: i32) -> HashMap<i32, i32> {\n"
                    "    let mut acc = HashMap::new();\n"
                    "    for &x in xs {\n"
                    "        acc.entry(x % m).or_insert(0) += x;\n"
                    "    }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let r = sum_by_mod(&[3, 5, 6, 8], 3); assert_eq!(r[&0], 9); assert_eq!(r[&2], 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn sum_by_mod(xs: &[i32], m: i32) -> HashMap<i32, i32> {\n"
                    "    let mut acc = HashMap::new();\n"
                    "    for &x in xs {\n"
                    "        *acc.entry(x % m).or_insert(0) += x;\n"
                    "    }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let r = sum_by_mod(&[3, 5, 6, 8], 3); assert_eq!(r[&0], 9); assert_eq!(r[&2], 13); }\n"
                ),
            },
            {
                "id": "c2_f08_dyn_sized_gv",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Cost {\n"
                    "    fn price(&self) -> usize;\n"
                    "    fn free() -> Self;\n"
                    "}\n"
                    "struct Item(usize);\n"
                    "impl Cost for Item {\n"
                    "    fn price(&self) -> usize { self.0 }\n"
                    "    fn free() -> Self { Item(0) }\n"
                    "}\n"
                    "fn sum_prices(xs: &[Box<dyn Cost>]) -> usize {\n"
                    "    xs.iter().map(|b| b.price()).sum()\n"
                    "}\n"
                    "fn main() { let xs: Vec<Box<dyn Cost>> = vec![Box::new(Item(4)), Box::new(Item(9))]; assert_eq!(sum_prices(&xs), 13); }\n"
                ),
                "_oracle_gold": (
                    "trait Cost {\n"
                    "    fn price(&self) -> usize;\n"
                    "    fn free() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Item(usize);\n"
                    "impl Cost for Item {\n"
                    "    fn price(&self) -> usize { self.0 }\n"
                    "    fn free() -> Self { Item(0) }\n"
                    "}\n"
                    "fn sum_prices(xs: &[Box<dyn Cost>]) -> usize {\n"
                    "    xs.iter().map(|b| b.price()).sum()\n"
                    "}\n"
                    "fn main() { let xs: Vec<Box<dyn Cost>> = vec![Box::new(Item(4)), Box::new(Item(9))]; assert_eq!(sum_prices(&xs), 13); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "c2_f05_btree_ord_t1",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Deadline { day: u16, seq: u16 }\n"
                    "struct Planner { jobs: BTreeMap<Deadline, &'static str> }\n"
                    "impl Planner {\n"
                    "    fn push(&mut self, day: u16, seq: u16, name: &'static str) {\n"
                    "        self.jobs.insert(Deadline { day, seq }, name);\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.jobs.len() }\n"
                    "    fn next_job(&self) -> &'static str { *self.jobs.values().next().unwrap() }\n"
                    "}\n"
                    "fn main() { let mut p = Planner { jobs: BTreeMap::new() }; p.push(5, 1, \"late\"); p.push(2, 9, \"early\"); assert_eq!(p.count(), 2); assert_eq!(p.next_job(), \"early\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Deadline { day: u16, seq: u16 }\n"
                    "struct Planner { jobs: BTreeMap<Deadline, &'static str> }\n"
                    "impl Planner {\n"
                    "    fn push(&mut self, day: u16, seq: u16, name: &'static str) {\n"
                    "        self.jobs.insert(Deadline { day, seq }, name);\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.jobs.len() }\n"
                    "    fn next_job(&self) -> &'static str { *self.jobs.values().next().unwrap() }\n"
                    "}\n"
                    "fn main() { let mut p = Planner { jobs: BTreeMap::new() }; p.push(5, 1, \"late\"); p.push(2, 9, \"early\"); assert_eq!(p.count(), 2); assert_eq!(p.next_job(), \"early\"); }\n"
                ),
            },
            {
                "id": "c2_f05_btree_ord_t2",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "mod idx {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq)]\n"
                    "    pub struct Priority(pub u8);\n"
                    "    pub fn max_key_val(xs: &[(u8, i32)]) -> i32 {\n"
                    "        let mut m = BTreeMap::new();\n"
                    "        for &(k, v) in xs {\n"
                    "            if v > 0 { m.insert(Priority(k), v); }\n"
                    "        }\n"
                    "        *m.values().next_back().unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(idx::max_key_val(&[(3, 10), (9, -1), (5, 77)]), 77); }\n"
                ),
                "_oracle_gold": (
                    "mod idx {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "    pub struct Priority(pub u8);\n"
                    "    pub fn max_key_val(xs: &[(u8, i32)]) -> i32 {\n"
                    "        let mut m = BTreeMap::new();\n"
                    "        for &(k, v) in xs {\n"
                    "            if v > 0 { m.insert(Priority(k), v); }\n"
                    "        }\n"
                    "        *m.values().next_back().unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(idx::max_key_val(&[(3, 10), (9, -1), (5, 77)]), 77); }\n"
                ),
            },
            {
                "id": "c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct SessionKey { tenant: u32, user: u32 }\n"
                    "struct Cache { store: HashMap<SessionKey, i32> }\n"
                    "impl Cache {\n"
                    "    fn put(&mut self, tenant: u32, user: u32, v: i32) { self.store.insert(SessionKey { tenant, user }, v); }\n"
                    "    fn has(&self, tenant: u32, user: u32) -> bool { self.store.contains_key(&SessionKey { tenant, user }) }\n"
                    "    fn total(&self) -> i32 { self.store.values().sum() }\n"
                    "}\n"
                    "fn main() { let mut c = Cache { store: HashMap::new() }; c.put(1, 2, 10); c.put(1, 3, 25); assert!(c.has(1, 2)); assert_eq!(c.total(), 35); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct SessionKey { tenant: u32, user: u32 }\n"
                    "struct Cache { store: HashMap<SessionKey, i32> }\n"
                    "impl Cache {\n"
                    "    fn put(&mut self, tenant: u32, user: u32, v: i32) { self.store.insert(SessionKey { tenant, user }, v); }\n"
                    "    fn has(&self, tenant: u32, user: u32) -> bool { self.store.contains_key(&SessionKey { tenant, user }) }\n"
                    "    fn total(&self) -> i32 { self.store.values().sum() }\n"
                    "}\n"
                    "fn main() { let mut c = Cache { store: HashMap::new() }; c.put(1, 2, 10); c.put(1, 3, 25); assert!(c.has(1, 2)); assert_eq!(c.total(), 35); }\n"
                ),
            },
            {
                "id": "c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod routing {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Route(pub &'static str, pub u16);\n"
                    "    pub fn resolve(table: &[(&'static str, u16, usize)], path: &'static str, port: u16) -> usize {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for &(p, pt, id) in table { m.insert(Route(p, pt), id); }\n"
                    "        *m.get(&Route(path, port)).unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(routing::resolve(&[(\"/api\", 80, 9)], \"/api\", 80), 9); assert_eq!(routing::resolve(&[(\"/api\", 80, 9)], \"/x\", 80), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod routing {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Hash)]\n"
                    "    pub struct Route(pub &'static str, pub u16);\n"
                    "    pub fn resolve(table: &[(&'static str, u16, usize)], path: &'static str, port: u16) -> usize {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for &(p, pt, id) in table { m.insert(Route(p, pt), id); }\n"
                    "        *m.get(&Route(path, port)).unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(routing::resolve(&[(\"/api\", 80, 9)], \"/api\", 80), 9); assert_eq!(routing::resolve(&[(\"/api\", 80, 9)], \"/x\", 80), 0); }\n"
                ),
            },
            {
                "id": "c2_f07_entry_deref_t1",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Histogram { bins: HashMap<i32, usize> }\n"
                    "impl Histogram {\n"
                    "    fn record(&mut self, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x >= 0 { self.bins.entry(x).or_insert(0) += 1; }\n"
                    "        }\n"
                    "    }\n"
                    "    fn distinct(&self) -> usize { self.bins.len() }\n"
                    "    fn count(&self, k: i32) -> usize { *self.bins.get(&k).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut h = Histogram { bins: HashMap::new() }; h.record(&[-1, 4, 4, 2]); assert_eq!(h.distinct(), 2); assert_eq!(h.count(4), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Histogram { bins: HashMap<i32, usize> }\n"
                    "impl Histogram {\n"
                    "    fn record(&mut self, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x >= 0 { *self.bins.entry(x).or_insert(0) += 1; }\n"
                    "        }\n"
                    "    }\n"
                    "    fn distinct(&self) -> usize { self.bins.len() }\n"
                    "    fn count(&self, k: i32) -> usize { *self.bins.get(&k).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut h = Histogram { bins: HashMap::new() }; h.record(&[-1, 4, 4, 2]); assert_eq!(h.distinct(), 2); assert_eq!(h.count(4), 2); }\n"
                ),
            },
            {
                "id": "c2_f07_entry_deref_t2",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "mod stats {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub fn total_lengths(words: &[&str]) -> HashMap<usize, usize> {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for w in words {\n"
                    "            let k = w.len();\n"
                    "            m.entry(k).or_insert(0) += k;\n"
                    "        }\n"
                    "        m\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = stats::total_lengths(&[\"hi\", \"yo\", \"rust\"]); assert_eq!(r[&2], 4); assert_eq!(r[&4], 4); }\n"
                ),
                "_oracle_gold": (
                    "mod stats {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub fn total_lengths(words: &[&str]) -> HashMap<usize, usize> {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for w in words {\n"
                    "            let k = w.len();\n"
                    "            *m.entry(k).or_insert(0) += k;\n"
                    "        }\n"
                    "        m\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = stats::total_lengths(&[\"hi\", \"yo\", \"rust\"]); assert_eq!(r[&2], 4); assert_eq!(r[&4], 4); }\n"
                ),
            },
            {
                "id": "c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Transform {\n"
                    "    fn map_val(&self, v: i32) -> i32;\n"
                    "    fn identity() -> Self;\n"
                    "}\n"
                    "struct Scale(i32);\n"
                    "impl Transform for Scale {\n"
                    "    fn map_val(&self, v: i32) -> i32 { v * self.0 }\n"
                    "    fn identity() -> Self { Scale(1) }\n"
                    "}\n"
                    "struct Runner<'a> { ops: Vec<&'a dyn Transform>, base: i32 }\n"
                    "impl<'a> Runner<'a> {\n"
                    "    fn eval_sum(&self) -> i32 {\n"
                    "        let mut total = 0;\n"
                    "        for op in &self.ops { total += op.map_val(self.base); }\n"
                    "        total\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s1 = Scale(2); let s2 = Scale(3); let r = Runner { ops: vec![&s1, &s2], base: 4 }; assert_eq!(r.eval_sum(), 20); }\n"
                ),
                "_oracle_gold": (
                    "trait Transform {\n"
                    "    fn map_val(&self, v: i32) -> i32;\n"
                    "    fn identity() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Scale(i32);\n"
                    "impl Transform for Scale {\n"
                    "    fn map_val(&self, v: i32) -> i32 { v * self.0 }\n"
                    "    fn identity() -> Self { Scale(1) }\n"
                    "}\n"
                    "struct Runner<'a> { ops: Vec<&'a dyn Transform>, base: i32 }\n"
                    "impl<'a> Runner<'a> {\n"
                    "    fn eval_sum(&self) -> i32 {\n"
                    "        let mut total = 0;\n"
                    "        for op in &self.ops { total += op.map_val(self.base); }\n"
                    "        total\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s1 = Scale(2); let s2 = Scale(3); let r = Runner { ops: vec![&s1, &s2], base: 4 }; assert_eq!(r.eval_sum(), 20); }\n"
                ),
            },
            {
                "id": "c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod plugins {\n"
                    "    pub trait Handler {\n"
                    "        fn weight(&self) -> i32;\n"
                    "        fn default_handler() -> Self;\n"
                    "    }\n"
                    "    pub struct Fixed(pub i32);\n"
                    "    impl Handler for Fixed {\n"
                    "        fn weight(&self) -> i32 { self.0 }\n"
                    "        fn default_handler() -> Self { Fixed(0) }\n"
                    "    }\n"
                    "    pub fn max_weight(hs: &[&dyn Handler]) -> i32 {\n"
                    "        hs.iter().map(|h| h.weight()).max().unwrap_or(0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = plugins::Fixed(5); let b = plugins::Fixed(12); assert_eq!(plugins::max_weight(&[&a, &b]), 12); }\n"
                ),
                "_oracle_gold": (
                    "mod plugins {\n"
                    "    pub trait Handler {\n"
                    "        fn weight(&self) -> i32;\n"
                    "        fn default_handler() -> Self where Self: Sized;\n"
                    "    }\n"
                    "    pub struct Fixed(pub i32);\n"
                    "    impl Handler for Fixed {\n"
                    "        fn weight(&self) -> i32 { self.0 }\n"
                    "        fn default_handler() -> Self { Fixed(0) }\n"
                    "    }\n"
                    "    pub fn max_weight(hs: &[&dyn Handler]) -> i32 {\n"
                    "        hs.iter().map(|h| h.weight()).max().unwrap_or(0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = plugins::Fixed(5); let b = plugins::Fixed(12); assert_eq!(plugins::max_weight(&[&a, &b]), 12); }\n"
                ),
            },
        ],
    },

    # =========================================================================
    # CYCLE 3: Interior Mutability & Smart Pointers (4 families)
    # =========================================================================
    3: {
        "discover": [
            # --- Family 3.1: refcell_borrow_mut ---
            {
                "id": "c3_f09_refcell_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn append_num(bag: &RefCell<Vec<i32>>, v: i32) {\n"
                    "    bag.push(v);\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1]); append_num(&b, 8); assert_eq!(*b.borrow(), vec![1, 8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn append_num(bag: &RefCell<Vec<i32>>, v: i32) {\n"
                    "    bag.borrow_mut().push(v);\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1]); append_num(&b, 8); assert_eq!(*b.borrow(), vec![1, 8]); }\n"
                ),
            },
            {
                "id": "c3_f09_refcell_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Recorder { items: RefCell<Vec<i32>> }\n"
                    "impl Recorder {\n"
                    "    fn clear_and_add(&self, v: i32) {\n"
                    "        self.items.clear();\n"
                    "        self.items.push(v);\n"
                    "    }\n"
                    "    fn first(&self) -> i32 { self.items.borrow()[0] }\n"
                    "}\n"
                    "fn main() { let r = Recorder { items: RefCell::new(vec![3, 4]) }; r.clear_and_add(9); assert_eq!(r.first(), 9); assert_eq!(r.items.borrow().len(), 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Recorder { items: RefCell<Vec<i32>> }\n"
                    "impl Recorder {\n"
                    "    fn clear_and_add(&self, v: i32) {\n"
                    "        self.items.borrow_mut().clear();\n"
                    "        self.items.borrow_mut().push(v);\n"
                    "    }\n"
                    "    fn first(&self) -> i32 { self.items.borrow()[0] }\n"
                    "}\n"
                    "fn main() { let r = Recorder { items: RefCell::new(vec![3, 4]) }; r.clear_and_add(9); assert_eq!(r.first(), 9); assert_eq!(r.items.borrow().len(), 1); }\n"
                ),
            },
            {
                "id": "c3_f09_refcell_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn collect_pos(dst: &RefCell<Vec<i32>>, xs: &[i32]) {\n"
                    "    for &x in xs {\n"
                    "        if x > 0 { dst.push(x); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); collect_pos(&d, &[-2, 5, 0, 7]); assert_eq!(*d.borrow(), vec![5, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn collect_pos(dst: &RefCell<Vec<i32>>, xs: &[i32]) {\n"
                    "    for &x in xs {\n"
                    "        if x > 0 { dst.borrow_mut().push(x); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); collect_pos(&d, &[-2, 5, 0, 7]); assert_eq!(*d.borrow(), vec![5, 7]); }\n"
                ),
            },
            # --- Family 3.2: mutex_lock_guard ---
            {
                "id": "c3_f10_mutex_d1",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn add_val(m: &Mutex<i32>, d: i32) {\n"
                    "    *m += d;\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(10); add_val(&m, 6); assert_eq!(*m.lock().unwrap(), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn add_val(m: &Mutex<i32>, d: i32) {\n"
                    "    *m.lock().unwrap() += d;\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(10); add_val(&m, 6); assert_eq!(*m.lock().unwrap(), 16); }\n"
                ),
            },
            {
                "id": "c3_f10_mutex_d2",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct Log { rows: Mutex<Vec<i32>> }\n"
                    "impl Log {\n"
                    "    fn write(&self, x: i32) { self.rows.push(x); }\n"
                    "    fn len(&self) -> usize { self.rows.lock().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let l = Log { rows: Mutex::new(Vec::new()) }; l.write(3); l.write(5); assert_eq!(l.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct Log { rows: Mutex<Vec<i32>> }\n"
                    "impl Log {\n"
                    "    fn write(&self, x: i32) { self.rows.lock().unwrap().push(x); }\n"
                    "    fn len(&self) -> usize { self.rows.lock().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let l = Log { rows: Mutex::new(Vec::new()) }; l.write(3); l.write(5); assert_eq!(l.len(), 2); }\n"
                ),
            },
            {
                "id": "c3_f10_mutex_d3",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn sum_positives(acc: &Mutex<i32>, xs: &[i32]) {\n"
                    "    for &x in xs {\n"
                    "        if x > 0 { *acc += x; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(1); sum_positives(&m, &[-3, 4, 5]); assert_eq!(*m.lock().unwrap(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn sum_positives(acc: &Mutex<i32>, xs: &[i32]) {\n"
                    "    for &x in xs {\n"
                    "        if x > 0 { *acc.lock().unwrap() += x; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(1); sum_positives(&m, &[-3, 4, 5]); assert_eq!(*m.lock().unwrap(), 10); }\n"
                ),
            },
            # --- Family 3.3: arc_thread_clone ---
            {
                "id": "c3_f11_arc_thread_d1",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn sum_with_len(nums: Arc<Vec<i32>>) -> i32 {\n"
                    "    let h = std::thread::spawn(move || nums.iter().sum::<i32>());\n"
                    "    h.join().unwrap() + nums.len() as i32\n"
                    "}\n"
                    "fn main() { let v = Arc::new(vec![4, 6]); assert_eq!(sum_with_len(v), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn sum_with_len(nums: Arc<Vec<i32>>) -> i32 {\n"
                    "    let c = Arc::clone(&nums);\n"
                    "    let h = std::thread::spawn(move || c.iter().sum::<i32>());\n"
                    "    h.join().unwrap() + nums.len() as i32\n"
                    "}\n"
                    "fn main() { let v = Arc::new(vec![4, 6]); assert_eq!(sum_with_len(v), 12); }\n"
                ),
            },
            {
                "id": "c3_f11_arc_thread_d2",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "struct Job { data: Arc<Vec<i32>>, offset: i32 }\n"
                    "impl Job {\n"
                    "    fn run(self) -> i32 {\n"
                    "        let h = std::thread::spawn(move || *self.data.iter().max().unwrap());\n"
                    "        h.join().unwrap() + self.data[0] + self.offset\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = Job { data: Arc::new(vec![2, 9, 5]), offset: 3 }; assert_eq!(j.run(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "struct Job { data: Arc<Vec<i32>>, offset: i32 }\n"
                    "impl Job {\n"
                    "    fn run(self) -> i32 {\n"
                    "        let d = Arc::clone(&self.data);\n"
                    "        let h = std::thread::spawn(move || *d.iter().max().unwrap());\n"
                    "        h.join().unwrap() + self.data[0] + self.offset\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = Job { data: Arc::new(vec![2, 9, 5]), offset: 3 }; assert_eq!(j.run(), 14); }\n"
                ),
            },
            {
                "id": "c3_f11_arc_thread_d3",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn two_workers(vals: Arc<Vec<i32>>) -> i32 {\n"
                    "    let t1 = std::thread::spawn(move || *vals.iter().min().unwrap());\n"
                    "    let t2 = std::thread::spawn(move || *vals.iter().max().unwrap());\n"
                    "    t1.join().unwrap() + t2.join().unwrap()\n"
                    "}\n"
                    "fn main() { let v = Arc::new(vec![7, 2, 10]); assert_eq!(two_workers(v), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn two_workers(vals: Arc<Vec<i32>>) -> i32 {\n"
                    "    let v1 = Arc::clone(&vals);\n"
                    "    let t1 = std::thread::spawn(move || *v1.iter().min().unwrap());\n"
                    "    let t2 = std::thread::spawn(move || *vals.iter().max().unwrap());\n"
                    "    t1.join().unwrap() + t2.join().unwrap()\n"
                    "}\n"
                    "fn main() { let v = Arc::new(vec![7, 2, 10]); assert_eq!(two_workers(v), 12); }\n"
                ),
            },
            # --- Family 3.4: rc_clone_share ---
            {
                "id": "c3_f12_rc_clone_d1",
                "family": "rc_clone_share",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn dup_rc(tok: Rc<String>) -> (Rc<String>, Rc<String>) {\n"
                    "    let a = tok;\n"
                    "    let b = tok;\n"
                    "    (a, b)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"k\")); let (x, y) = dup_rc(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*x, *y); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn dup_rc(tok: Rc<String>) -> (Rc<String>, Rc<String>) {\n"
                    "    let a = Rc::clone(&tok);\n"
                    "    let b = tok;\n"
                    "    (a, b)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"k\")); let (x, y) = dup_rc(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*x, *y); }\n"
                ),
            },
            {
                "id": "c3_f12_rc_clone_d2",
                "family": "rc_clone_share",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Twin { left: Rc<String>, right: Rc<String> }\n"
                    "impl Twin {\n"
                    "    fn from_shared(s: Rc<String>) -> Self {\n"
                    "        Twin { left: s, right: s }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"n\")); let t = Twin::from_shared(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*t.left, *t.right); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Twin { left: Rc<String>, right: Rc<String> }\n"
                    "impl Twin {\n"
                    "    fn from_shared(s: Rc<String>) -> Self {\n"
                    "        Twin { left: Rc::clone(&s), right: s }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"n\")); let t = Twin::from_shared(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(*t.left, *t.right); }\n"
                ),
            },
            {
                "id": "c3_f12_rc_clone_d3",
                "family": "rc_clone_share",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn fan_out(msg: Rc<String>, n: usize) -> Vec<Rc<String>> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for _ in 0..n { out.push(msg); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"m\")); let v = fan_out(Rc::clone(&r), 3); assert_eq!(Rc::strong_count(&r), 4); assert_eq!(v.len(), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn fan_out(msg: Rc<String>, n: usize) -> Vec<Rc<String>> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for _ in 0..n { out.push(Rc::clone(&msg)); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"m\")); let v = fan_out(Rc::clone(&r), 3); assert_eq!(Rc::strong_count(&r), 4); assert_eq!(v.len(), 3); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "c3_f09_refcell_gv",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn extend_doubled(buf: &RefCell<Vec<i32>>, xs: &[i32]) -> usize {\n"
                    "    for &x in xs { buf.push(x * 2); }\n"
                    "    buf.borrow().len()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1]); assert_eq!(extend_doubled(&b, &[3, 4]), 3); assert_eq!(*b.borrow(), vec![1, 6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn extend_doubled(buf: &RefCell<Vec<i32>>, xs: &[i32]) -> usize {\n"
                    "    for &x in xs { buf.borrow_mut().push(x * 2); }\n"
                    "    buf.borrow().len()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1]); assert_eq!(extend_doubled(&b, &[3, 4]), 3); assert_eq!(*b.borrow(), vec![1, 6, 8]); }\n"
                ),
            },
            {
                "id": "c3_f10_mutex_gv",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn bump_if(m: &Mutex<i32>, delta: i32, active: bool) -> i32 {\n"
                    "    if active { *m += delta; }\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(4); assert_eq!(bump_if(&m, 7, true), 11); assert_eq!(bump_if(&m, 9, false), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn bump_if(m: &Mutex<i32>, delta: i32, active: bool) -> i32 {\n"
                    "    if active { *m.lock().unwrap() += delta; }\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(4); assert_eq!(bump_if(&m, 7, true), 11); assert_eq!(bump_if(&m, 9, false), 11); }\n"
                ),
            },
            {
                "id": "c3_f11_arc_thread_gv",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn parallel_prod_plus_last(xs: Arc<Vec<i32>>) -> i32 {\n"
                    "    let h = std::thread::spawn(move || xs.iter().product::<i32>());\n"
                    "    let p = h.join().unwrap();\n"
                    "    p + *xs.last().unwrap()\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![2, 3, 5]); assert_eq!(parallel_prod_plus_last(a), 35); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn parallel_prod_plus_last(xs: Arc<Vec<i32>>) -> i32 {\n"
                    "    let c = Arc::clone(&xs);\n"
                    "    let h = std::thread::spawn(move || c.iter().product::<i32>());\n"
                    "    let p = h.join().unwrap();\n"
                    "    p + *xs.last().unwrap()\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![2, 3, 5]); assert_eq!(parallel_prod_plus_last(a), 35); }\n"
                ),
            },
            {
                "id": "c3_f12_rc_clone_gv",
                "family": "rc_clone_share",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn triple_tuple(s: Rc<String>) -> (Rc<String>, Rc<String>, Rc<String>) {\n"
                    "    let x = s;\n"
                    "    let y = s;\n"
                    "    let z = s;\n"
                    "    (x, y, z)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"q\")); let (_a, _b, _c) = triple_tuple(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn triple_tuple(s: Rc<String>) -> (Rc<String>, Rc<String>, Rc<String>) {\n"
                    "    let x = Rc::clone(&s);\n"
                    "    let y = Rc::clone(&s);\n"
                    "    let z = s;\n"
                    "    (x, y, z)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"q\")); let (_a, _b, _c) = triple_tuple(Rc::clone(&r)); assert_eq!(Rc::strong_count(&r), 4); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "c3_f09_refcell_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Stack { data: RefCell<Vec<i32>> }\n"
                    "impl Stack {\n"
                    "    fn push_all(&self, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x % 2 == 0 { self.data.push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.data.borrow().iter().sum() }\n"
                    "}\n"
                    "fn main() { let s = Stack { data: RefCell::new(Vec::new()) }; s.push_all(&[1, 4, 3, 6]); assert_eq!(s.sum(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Stack { data: RefCell<Vec<i32>> }\n"
                    "impl Stack {\n"
                    "    fn push_all(&self, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x % 2 == 0 { self.data.borrow_mut().push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.data.borrow().iter().sum() }\n"
                    "}\n"
                    "fn main() { let s = Stack { data: RefCell::new(Vec::new()) }; s.push_all(&[1, 4, 3, 6]); assert_eq!(s.sum(), 10); }\n"
                ),
            },
            {
                "id": "c3_f09_refcell_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod sink {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Sink { pub buf: RefCell<String> }\n"
                    "    pub fn write_tag(s: &Sink, tag: &str) {\n"
                    "        s.buf.push_str(tag);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = sink::Sink { buf: std::cell::RefCell::new(String::from(\"[\")) }; sink::write_tag(&s, \"ok]\"); assert_eq!(*s.buf.borrow(), \"[ok]\"); }\n"
                ),
                "_oracle_gold": (
                    "mod sink {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Sink { pub buf: RefCell<String> }\n"
                    "    pub fn write_tag(s: &Sink, tag: &str) {\n"
                    "        s.buf.borrow_mut().push_str(tag);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = sink::Sink { buf: std::cell::RefCell::new(String::from(\"[\")) }; sink::write_tag(&s, \"ok]\"); assert_eq!(*s.buf.borrow(), \"[ok]\"); }\n"
                ),
            },
            {
                "id": "c3_f10_mutex_t1",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct Meter { sum: Mutex<i32>, scale: i32 }\n"
                    "impl Meter {\n"
                    "    fn feed(&self, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x > 0 { *self.sum += x * self.scale; }\n"
                    "        }\n"
                    "    }\n"
                    "    fn value(&self) -> i32 { *self.sum.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let m = Meter { sum: Mutex::new(2), scale: 3 }; m.feed(&[-1, 4, 2]); assert_eq!(m.value(), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct Meter { sum: Mutex<i32>, scale: i32 }\n"
                    "impl Meter {\n"
                    "    fn feed(&self, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x > 0 { *self.sum.lock().unwrap() += x * self.scale; }\n"
                    "        }\n"
                    "    }\n"
                    "    fn value(&self) -> i32 { *self.sum.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let m = Meter { sum: Mutex::new(2), scale: 3 }; m.feed(&[-1, 4, 2]); assert_eq!(m.value(), 20); }\n"
                ),
            },
            {
                "id": "c3_f10_mutex_t2",
                "family": "mutex_lock_guard",
                "buggy": (
                    "mod audit {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Store { pub items: Mutex<Vec<u32>> }\n"
                    "    pub fn append_even(st: &Store, xs: &[u32]) {\n"
                    "        for &x in xs {\n"
                    "            if x % 2 == 0 { st.items.push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = audit::Store { items: std::sync::Mutex::new(Vec::new()) }; audit::append_even(&s, &[1, 2, 5, 8]); assert_eq!(*s.items.lock().unwrap(), vec![2, 8]); }\n"
                ),
                "_oracle_gold": (
                    "mod audit {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Store { pub items: Mutex<Vec<u32>> }\n"
                    "    pub fn append_even(st: &Store, xs: &[u32]) {\n"
                    "        for &x in xs {\n"
                    "            if x % 2 == 0 { st.items.lock().unwrap().push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = audit::Store { items: std::sync::Mutex::new(Vec::new()) }; audit::append_even(&s, &[1, 2, 5, 8]); assert_eq!(*s.items.lock().unwrap(), vec![2, 8]); }\n"
                ),
            },
            {
                "id": "c3_f11_arc_thread_t1",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "struct Task { nums: Arc<Vec<i32>>, bias: i32 }\n"
                    "impl Task {\n"
                    "    fn count(&self) -> usize { self.nums.len() }\n"
                    "    fn compute(self) -> i32 {\n"
                    "        let h = std::thread::spawn(move || self.nums.iter().filter(|x| **x > 0).sum::<i32>());\n"
                    "        h.join().unwrap() + self.nums.len() as i32 + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Task { nums: Arc::new(vec![-2, 5, 6]), bias: 1 }; assert_eq!(t.count(), 3); assert_eq!(t.compute(), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "struct Task { nums: Arc<Vec<i32>>, bias: i32 }\n"
                    "impl Task {\n"
                    "    fn count(&self) -> usize { self.nums.len() }\n"
                    "    fn compute(self) -> i32 {\n"
                    "        let shared = Arc::clone(&self.nums);\n"
                    "        let h = std::thread::spawn(move || shared.iter().filter(|x| **x > 0).sum::<i32>());\n"
                    "        h.join().unwrap() + self.nums.len() as i32 + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Task { nums: Arc::new(vec![-2, 5, 6]), bias: 1 }; assert_eq!(t.count(), 3); assert_eq!(t.compute(), 15); }\n"
                ),
            },
            {
                "id": "c3_f11_arc_thread_t2",
                "family": "arc_thread_clone",
                "buggy": (
                    "mod pool {\n"
                    "    use std::sync::Arc;\n"
                    "    pub fn parallel_range(xs: Arc<Vec<i32>>) -> i32 {\n"
                    "        let lo_h = std::thread::spawn(move || *xs.iter().min().unwrap());\n"
                    "        let hi_h = std::thread::spawn(move || *xs.iter().max().unwrap());\n"
                    "        hi_h.join().unwrap() - lo_h.join().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::Arc::new(vec![3, 14, 7]); assert_eq!(pool::parallel_range(v), 11); }\n"
                ),
                "_oracle_gold": (
                    "mod pool {\n"
                    "    use std::sync::Arc;\n"
                    "    pub fn parallel_range(xs: Arc<Vec<i32>>) -> i32 {\n"
                    "        let xs1 = Arc::clone(&xs);\n"
                    "        let lo_h = std::thread::spawn(move || *xs1.iter().min().unwrap());\n"
                    "        let hi_h = std::thread::spawn(move || *xs.iter().max().unwrap());\n"
                    "        hi_h.join().unwrap() - lo_h.join().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::Arc::new(vec![3, 14, 7]); assert_eq!(pool::parallel_range(v), 11); }\n"
                ),
            },
            {
                "id": "c3_f12_rc_clone_t1",
                "family": "rc_clone_share",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Graph { src: Rc<String>, dst: Rc<String>, weight: i32 }\n"
                    "impl Graph {\n"
                    "    fn self_loop(lbl: Rc<String>, weight: i32) -> Self {\n"
                    "        let a = lbl;\n"
                    "        let b = lbl;\n"
                    "        Self { src: a, dst: b, weight }\n"
                    "    }\n"
                    "    fn weight(&self) -> i32 { self.weight }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"v\")); let g = Graph::self_loop(Rc::clone(&r), 7); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(g.weight(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Graph { src: Rc<String>, dst: Rc<String>, weight: i32 }\n"
                    "impl Graph {\n"
                    "    fn self_loop(lbl: Rc<String>, weight: i32) -> Self {\n"
                    "        let a = Rc::clone(&lbl);\n"
                    "        let b = lbl;\n"
                    "        Self { src: a, dst: b, weight }\n"
                    "    }\n"
                    "    fn weight(&self) -> i32 { self.weight }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"v\")); let g = Graph::self_loop(Rc::clone(&r), 7); assert_eq!(Rc::strong_count(&r), 3); assert_eq!(g.weight(), 7); }\n"
                ),
            },
            {
                "id": "c3_f12_rc_clone_t2",
                "family": "rc_clone_share",
                "buggy": (
                    "mod share {\n"
                    "    use std::rc::Rc;\n"
                    "    pub fn repeat_tag(tag: Rc<String>, times: usize) -> (Vec<Rc<String>>, usize) {\n"
                    "        let mut v = Vec::new();\n"
                    "        for _ in 0..times { v.push(tag); }\n"
                    "        let n = v.len();\n"
                    "        (v, n)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = std::rc::Rc::new(String::from(\"t\")); let (v, n) = share::repeat_tag(std::rc::Rc::clone(&r), 2); assert_eq!(n, 2); assert_eq!(std::rc::Rc::strong_count(&r), 3); assert_eq!(v.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod share {\n"
                    "    use std::rc::Rc;\n"
                    "    pub fn repeat_tag(tag: Rc<String>, times: usize) -> (Vec<Rc<String>>, usize) {\n"
                    "        let mut v = Vec::new();\n"
                    "        for _ in 0..times { v.push(Rc::clone(&tag)); }\n"
                    "        let n = v.len();\n"
                    "        (v, n)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = std::rc::Rc::new(String::from(\"t\")); let (v, n) = share::repeat_tag(std::rc::Rc::clone(&r), 2); assert_eq!(n, 2); assert_eq!(std::rc::Rc::strong_count(&r), 3); assert_eq!(v.len(), 2); }\n"
                ),
            },
        ],
    },
}
