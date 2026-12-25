"""100% Brand-New-Family Virgin 5-Cycle Benchmark — Cycles 1 to 3 (`rsi_tasks_v15_cycles123.py`).

12 COMPLETELY NEW Rust error families (0/12 overlap with V8..V14's 20 families!) across Cycles 1, 2, 3:
  - Cycle 1: `v15_mem_take_field`, `v15_slice_split_at_mut`, `v15_rc_weak_upgrade`, `v15_closure_move_return`
  - Cycle 2: `v15_vecdeque_make_contiguous`, `v15_hashmap_get_mut_deref`, `v15_vec_retain_mut`, `v15_hashmap_values_mut`
  - Cycle 3: `v15_str_as_bytes_index`, `v15_slice_join_str`, `v15_fmt_write_import`, `v15_from_str_import`

84 tasks here (36 DISCOVER, 24 GATE_VAL [8/cycle], 24 HELD_OUT_TEST).
"""
from __future__ import annotations

from typing import Dict, List

RAW_V15_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Ownership, Split Borrows, Weak Pointers & Closures (4 NEW families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: v15_mem_take_field ---
            {
                "id": "v15_c1_f01_mem_take_d1",
                "family": "v15_mem_take_field",
                "buggy": (
                    "struct Batch { items: Vec<i32>, scale: i32 }\n"
                    "impl Batch {\n"
                    "    fn drain_sum(&mut self) -> i32 {\n"
                    "        let moved: Vec<i32> = self.items;\n"
                    "        moved.into_iter().sum::<i32>() * self.scale\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Batch { items: vec![2, 5, 3], scale: 2 }; assert_eq!(b.drain_sum(), 20); assert!(b.items.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "struct Batch { items: Vec<i32>, scale: i32 }\n"
                    "impl Batch {\n"
                    "    fn drain_sum(&mut self) -> i32 {\n"
                    "        let moved: Vec<i32> = std::mem::take(&mut self.items);\n"
                    "        moved.into_iter().sum::<i32>() * self.scale\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Batch { items: vec![2, 5, 3], scale: 2 }; assert_eq!(b.drain_sum(), 20); assert!(b.items.is_empty()); }\n"
                ),
            },
            {
                "id": "v15_c1_f01_mem_take_d2",
                "family": "v15_mem_take_field",
                "buggy": (
                    "struct LineBuf { text: String, count: usize }\n"
                    "impl LineBuf {\n"
                    "    fn flush(&mut self) -> String {\n"
                    "        self.count += 1;\n"
                    "        self.text\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = LineBuf { text: String::from(\"kf15\"), count: 0 }; assert_eq!(l.flush(), \"kf15\"); assert!(l.text.is_empty()); assert_eq!(l.count, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct LineBuf { text: String, count: usize }\n"
                    "impl LineBuf {\n"
                    "    fn flush(&mut self) -> String {\n"
                    "        self.count += 1;\n"
                    "        std::mem::take(&mut self.text)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = LineBuf { text: String::from(\"kf15\"), count: 0 }; assert_eq!(l.flush(), \"kf15\"); assert!(l.text.is_empty()); assert_eq!(l.count, 1); }\n"
                ),
            },
            {
                "id": "v15_c1_f01_mem_take_d3",
                "family": "v15_mem_take_field",
                "buggy": (
                    "fn take_vec_len(slot: &mut Vec<u8>) -> Vec<u8> {\n"
                    "    let out: Vec<u8> = *slot;\n"
                    "    out\n"
                    "}\n"
                    "fn main() { let mut v = vec![3, 6, 9]; assert_eq!(take_vec_len(&mut v), vec![3, 6, 9]); assert!(v.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "fn take_vec_len(slot: &mut Vec<u8>) -> Vec<u8> {\n"
                    "    let out: Vec<u8> = std::mem::take(slot);\n"
                    "    out\n"
                    "}\n"
                    "fn main() { let mut v = vec![3, 6, 9]; assert_eq!(take_vec_len(&mut v), vec![3, 6, 9]); assert!(v.is_empty()); }\n"
                ),
            },
            # --- Family 1.2: v15_slice_split_at_mut ---
            {
                "id": "v15_c1_f02_split_at_mut_d1",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "fn swap_halves_add(xs: &mut [i32], mid: usize) {\n"
                    "    let left = &mut xs[..mid];\n"
                    "    let right = &mut xs[mid..];\n"
                    "    for (a, b) in left.iter_mut().zip(right.iter_mut()) { *a += *b; }\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 10, 20]; swap_halves_add(&mut v, 2); assert_eq!(v, vec![11, 22, 10, 20]); }\n"
                ),
                "_oracle_gold": (
                    "fn swap_halves_add(xs: &mut [i32], mid: usize) {\n"
                    "    let (left, right) = xs.split_at_mut(mid);\n"
                    "    for (a, b) in left.iter_mut().zip(right.iter_mut()) { *a += *b; }\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 10, 20]; swap_halves_add(&mut v, 2); assert_eq!(v, vec![11, 22, 10, 20]); }\n"
                ),
            },
            {
                "id": "v15_c1_f02_split_at_mut_d2",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "struct SplitBuf { data: Vec<u32>, cut: usize }\n"
                    "impl SplitBuf {\n"
                    "    fn cross_swap(&mut self) {\n"
                    "        let a = &mut self.data[..self.cut];\n"
                    "        let b = &mut self.data[self.cut..];\n"
                    "        std::mem::swap(&mut a[0], &mut b[0]);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = SplitBuf { data: vec![1, 2, 8, 9], cut: 2 }; s.cross_swap(); assert_eq!(s.data, vec![8, 2, 1, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct SplitBuf { data: Vec<u32>, cut: usize }\n"
                    "impl SplitBuf {\n"
                    "    fn cross_swap(&mut self) {\n"
                    "        let (a, b) = self.data.split_at_mut(self.cut);\n"
                    "        std::mem::swap(&mut a[0], &mut b[0]);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = SplitBuf { data: vec![1, 2, 8, 9], cut: 2 }; s.cross_swap(); assert_eq!(s.data, vec![8, 2, 1, 9]); }\n"
                ),
            },
            {
                "id": "v15_c1_f02_split_at_mut_d3",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "fn copy_tail_into_head(xs: &mut [u8], n: usize) {\n"
                    "    let head = &mut xs[..n];\n"
                    "    let tail = &mut xs[n..];\n"
                    "    head.copy_from_slice(&tail[..n]);\n"
                    "    tail[0] = 0;\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 7, 8]; copy_tail_into_head(&mut v, 2); assert_eq!(v, vec![7, 8, 0, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn copy_tail_into_head(xs: &mut [u8], n: usize) {\n"
                    "    let (head, tail) = xs.split_at_mut(n);\n"
                    "    head.copy_from_slice(&tail[..n]);\n"
                    "    tail[0] = 0;\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 7, 8]; copy_tail_into_head(&mut v, 2); assert_eq!(v, vec![7, 8, 0, 8]); }\n"
                ),
            },
            # --- Family 1.3: v15_rc_weak_upgrade ---
            {
                "id": "v15_c1_f03_weak_upgrade_d1",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "use std::rc::{Rc, Weak};\n"
                    "fn weak_sum(w: &Weak<Vec<i32>>) -> i32 {\n"
                    "    w.iter().sum()\n"
                    "}\n"
                    "fn main() { let r = Rc::new(vec![3, 7, 5]); let w = Rc::downgrade(&r); assert_eq!(weak_sum(&w), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::{Rc, Weak};\n"
                    "fn weak_sum(w: &Weak<Vec<i32>>) -> i32 {\n"
                    "    w.upgrade().unwrap().iter().sum()\n"
                    "}\n"
                    "fn main() { let r = Rc::new(vec![3, 7, 5]); let w = Rc::downgrade(&r); assert_eq!(weak_sum(&w), 15); }\n"
                ),
            },
            {
                "id": "v15_c1_f03_weak_upgrade_d2",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "use std::rc::{Rc, Weak};\n"
                    "struct WeakView { target: Weak<String>, bias: usize }\n"
                    "impl WeakView {\n"
                    "    fn live_len(&self) -> usize { self.target.len() + self.bias }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"rust\")); let v = WeakView { target: Rc::downgrade(&r), bias: 2 }; assert_eq!(v.live_len(), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::{Rc, Weak};\n"
                    "struct WeakView { target: Weak<String>, bias: usize }\n"
                    "impl WeakView {\n"
                    "    fn live_len(&self) -> usize { self.target.upgrade().unwrap().len() + self.bias }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"rust\")); let v = WeakView { target: Rc::downgrade(&r), bias: 2 }; assert_eq!(v.live_len(), 6); }\n"
                ),
            },
            {
                "id": "v15_c1_f03_weak_upgrade_d3",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "use std::rc::{Rc, Weak};\n"
                    "fn weak_starts(w: &Weak<String>, pfx: &str) -> bool {\n"
                    "    w.starts_with(pfx)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"kf15\")); let w = Rc::downgrade(&r); assert!(weak_starts(&w, \"kf\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::{Rc, Weak};\n"
                    "fn weak_starts(w: &Weak<String>, pfx: &str) -> bool {\n"
                    "    w.upgrade().unwrap().starts_with(pfx)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"kf15\")); let w = Rc::downgrade(&r); assert!(weak_starts(&w, \"kf\")); }\n"
                ),
            },
            # --- Family 1.4: v15_closure_move_return ---
            {
                "id": "v15_c1_f04_closure_move_d1",
                "family": "v15_closure_move_return",
                "buggy": (
                    "fn make_adder(bias: i32) -> impl Fn(i32) -> i32 {\n"
                    "    |x| x + bias\n"
                    "}\n"
                    "fn main() { let f = make_adder(7); assert_eq!(f(5), 12); assert_eq!(f(10), 17); }\n"
                ),
                "_oracle_gold": (
                    "fn make_adder(bias: i32) -> impl Fn(i32) -> i32 {\n"
                    "    move |x| x + bias\n"
                    "}\n"
                    "fn main() { let f = make_adder(7); assert_eq!(f(5), 12); assert_eq!(f(10), 17); }\n"
                ),
            },
            {
                "id": "v15_c1_f04_closure_move_d2",
                "family": "v15_closure_move_return",
                "buggy": (
                    "fn make_checker(lo: i32, hi: i32) -> Box<dyn Fn(i32) -> bool> {\n"
                    "    Box::new(|v| v >= lo && v <= hi)\n"
                    "}\n"
                    "fn main() { let chk = make_checker(3, 8); assert!(chk(5)); assert!(!chk(9)); }\n"
                ),
                "_oracle_gold": (
                    "fn make_checker(lo: i32, hi: i32) -> Box<dyn Fn(i32) -> bool> {\n"
                    "    Box::new(move |v| v >= lo && v <= hi)\n"
                    "}\n"
                    "fn main() { let chk = make_checker(3, 8); assert!(chk(5)); assert!(!chk(9)); }\n"
                ),
            },
            {
                "id": "v15_c1_f04_closure_move_d3",
                "family": "v15_closure_move_return",
                "buggy": (
                    "fn make_prefixer(pfx: String) -> impl Fn(&str) -> String {\n"
                    "    |s| format!(\"{}{}\", pfx, s)\n"
                    "}\n"
                    "fn main() { let f = make_prefixer(String::from(\"v15_\")); assert_eq!(f(\"ok\"), \"v15_ok\"); }\n"
                ),
                "_oracle_gold": (
                    "fn make_prefixer(pfx: String) -> impl Fn(&str) -> String {\n"
                    "    move |s| format!(\"{}{}\", pfx, s)\n"
                    "}\n"
                    "fn main() { let f = make_prefixer(String::from(\"v15_\")); assert_eq!(f(\"ok\"), \"v15_ok\"); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v15_c1_f01_mem_take_gv1",
                "family": "v15_mem_take_field",
                "buggy": (
                    "struct Queue { buf: Vec<u32>, flushed: usize }\n"
                    "impl Queue {\n"
                    "    fn take_all(&mut self) -> Vec<u32> {\n"
                    "        self.flushed += self.buf.len();\n"
                    "        self.buf\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = Queue { buf: vec![4, 8], flushed: 0 }; assert_eq!(q.take_all(), vec![4, 8]); assert!(q.buf.is_empty()); assert_eq!(q.flushed, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Queue { buf: Vec<u32>, flushed: usize }\n"
                    "impl Queue {\n"
                    "    fn take_all(&mut self) -> Vec<u32> {\n"
                    "        self.flushed += self.buf.len();\n"
                    "        std::mem::take(&mut self.buf)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = Queue { buf: vec![4, 8], flushed: 0 }; assert_eq!(q.take_all(), vec![4, 8]); assert!(q.buf.is_empty()); assert_eq!(q.flushed, 2); }\n"
                ),
            },
            {
                "id": "v15_c1_f01_mem_take_gv2",
                "family": "v15_mem_take_field",
                "buggy": (
                    "fn steal_string(s: &mut String, tail: &str) -> String {\n"
                    "    let mut owned: String = *s;\n"
                    "    owned.push_str(tail);\n"
                    "    owned\n"
                    "}\n"
                    "fn main() { let mut s = String::from(\"kf\"); assert_eq!(steal_string(&mut s, \"15\"), \"kf15\"); assert!(s.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "fn steal_string(s: &mut String, tail: &str) -> String {\n"
                    "    let mut owned: String = std::mem::take(s);\n"
                    "    owned.push_str(tail);\n"
                    "    owned\n"
                    "}\n"
                    "fn main() { let mut s = String::from(\"kf\"); assert_eq!(steal_string(&mut s, \"15\"), \"kf15\"); assert!(s.is_empty()); }\n"
                ),
            },
            {
                "id": "v15_c1_f02_split_at_mut_gv1",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "fn sub_halves(xs: &mut [i32], mid: usize) {\n"
                    "    let lo = &mut xs[..mid];\n"
                    "    let hi = &mut xs[mid..];\n"
                    "    for (x, y) in lo.iter_mut().zip(hi.iter_mut()) { *y -= *x; }\n"
                    "}\n"
                    "fn main() { let mut v = vec![3, 4, 10, 9]; sub_halves(&mut v, 2); assert_eq!(v, vec![3, 4, 7, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn sub_halves(xs: &mut [i32], mid: usize) {\n"
                    "    let (lo, hi) = xs.split_at_mut(mid);\n"
                    "    for (x, y) in lo.iter_mut().zip(hi.iter_mut()) { *y -= *x; }\n"
                    "}\n"
                    "fn main() { let mut v = vec![3, 4, 10, 9]; sub_halves(&mut v, 2); assert_eq!(v, vec![3, 4, 7, 5]); }\n"
                ),
            },
            {
                "id": "v15_c1_f02_split_at_mut_gv2",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "struct PairSlice { xs: Vec<i32>, pivot: usize }\n"
                    "impl PairSlice {\n"
                    "    fn rotate_edge(&mut self) {\n"
                    "        let a = &mut self.xs[..self.pivot];\n"
                    "        let b = &mut self.xs[self.pivot..];\n"
                    "        a[0] += b[0];\n"
                    "        b[0] *= 2;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PairSlice { xs: vec![2, 3, 5, 6], pivot: 2 }; p.rotate_edge(); assert_eq!(p.xs, vec![7, 3, 10, 6]); }\n"
                ),
                "_oracle_gold": (
                    "struct PairSlice { xs: Vec<i32>, pivot: usize }\n"
                    "impl PairSlice {\n"
                    "    fn rotate_edge(&mut self) {\n"
                    "        let (a, b) = self.xs.split_at_mut(self.pivot);\n"
                    "        a[0] += b[0];\n"
                    "        b[0] *= 2;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PairSlice { xs: vec![2, 3, 5, 6], pivot: 2 }; p.rotate_edge(); assert_eq!(p.xs, vec![7, 3, 10, 6]); }\n"
                ),
            },
            {
                "id": "v15_c1_f03_weak_upgrade_gv1",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "use std::rc::{Rc, Weak};\n"
                    "fn weak_max(w: &Weak<Vec<u32>>) -> u32 {\n"
                    "    w.iter().copied().max().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(vec![4, 11, 2]); let w = Rc::downgrade(&r); assert_eq!(weak_max(&w), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::{Rc, Weak};\n"
                    "fn weak_max(w: &Weak<Vec<u32>>) -> u32 {\n"
                    "    w.upgrade().unwrap().iter().copied().max().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let r = Rc::new(vec![4, 11, 2]); let w = Rc::downgrade(&r); assert_eq!(weak_max(&w), 11); }\n"
                ),
            },
            {
                "id": "v15_c1_f03_weak_upgrade_gv2",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "use std::rc::{Rc, Weak};\n"
                    "struct WeakProbe { src: Weak<Vec<i32>>, gain: i32 }\n"
                    "impl WeakProbe {\n"
                    "    fn first_scaled(&self) -> i32 { self.src.first().copied().unwrap_or(0) * self.gain }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(vec![6, 9]); let p = WeakProbe { src: Rc::downgrade(&r), gain: 3 }; assert_eq!(p.first_scaled(), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::{Rc, Weak};\n"
                    "struct WeakProbe { src: Weak<Vec<i32>>, gain: i32 }\n"
                    "impl WeakProbe {\n"
                    "    fn first_scaled(&self) -> i32 { self.src.upgrade().unwrap().first().copied().unwrap_or(0) * self.gain }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(vec![6, 9]); let p = WeakProbe { src: Rc::downgrade(&r), gain: 3 }; assert_eq!(p.first_scaled(), 18); }\n"
                ),
            },
            {
                "id": "v15_c1_f04_closure_move_gv1",
                "family": "v15_closure_move_return",
                "buggy": (
                    "fn make_scaler(k: u32, add: u32) -> impl Fn(u32) -> u32 {\n"
                    "    |x| x * k + add\n"
                    "}\n"
                    "fn main() { let s = make_scaler(3, 2); assert_eq!(s(4), 14); }\n"
                ),
                "_oracle_gold": (
                    "fn make_scaler(k: u32, add: u32) -> impl Fn(u32) -> u32 {\n"
                    "    move |x| x * k + add\n"
                    "}\n"
                    "fn main() { let s = make_scaler(3, 2); assert_eq!(s(4), 14); }\n"
                ),
            },
            {
                "id": "v15_c1_f04_closure_move_gv2",
                "family": "v15_closure_move_return",
                "buggy": (
                    "fn make_suffixer(sfx: String) -> Box<dyn Fn(&str) -> String> {\n"
                    "    Box::new(|a| format!(\"{}{}\", a, sfx))\n"
                    "}\n"
                    "fn main() { let f = make_suffixer(String::from(\".rs\")); assert_eq!(f(\"mod\"), \"mod.rs\"); }\n"
                ),
                "_oracle_gold": (
                    "fn make_suffixer(sfx: String) -> Box<dyn Fn(&str) -> String> {\n"
                    "    Box::new(move |a| format!(\"{}{}\", a, sfx))\n"
                    "}\n"
                    "fn main() { let f = make_suffixer(String::from(\".rs\")); assert_eq!(f(\"mod\"), \"mod.rs\"); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v15_c1_f01_mem_take_t1",
                "family": "v15_mem_take_field",
                "buggy": (
                    "mod drain_mod {\n"
                    "    pub struct Spool { data: Vec<i32>, mult: i32 }\n"
                    "    impl Spool {\n"
                    "        pub fn new(data: Vec<i32>, mult: i32) -> Self { Self { data, mult } }\n"
                    "        pub fn consume(&mut self) -> i32 {\n"
                    "            let owned: Vec<i32> = self.data;\n"
                    "            owned.into_iter().sum::<i32>() * self.mult\n"
                    "        }\n"
                    "        pub fn is_empty(&self) -> bool { self.data.is_empty() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = drain_mod::Spool::new(vec![2, 4, 6], 3); assert_eq!(s.consume(), 36); assert!(s.is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "mod drain_mod {\n"
                    "    pub struct Spool { data: Vec<i32>, mult: i32 }\n"
                    "    impl Spool {\n"
                    "        pub fn new(data: Vec<i32>, mult: i32) -> Self { Self { data, mult } }\n"
                    "        pub fn consume(&mut self) -> i32 {\n"
                    "            let owned: Vec<i32> = std::mem::take(&mut self.data);\n"
                    "            owned.into_iter().sum::<i32>() * self.mult\n"
                    "        }\n"
                    "        pub fn is_empty(&self) -> bool { self.data.is_empty() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = drain_mod::Spool::new(vec![2, 4, 6], 3); assert_eq!(s.consume(), 36); assert!(s.is_empty()); }\n"
                ),
            },
            {
                "id": "v15_c1_f01_mem_take_t2",
                "family": "v15_mem_take_field",
                "buggy": (
                    "struct TextSpool { pending: String, emitted: usize }\n"
                    "impl TextSpool {\n"
                    "    fn push(&mut self, s: &str) { self.pending.push_str(s); }\n"
                    "    fn emit(&mut self) -> String {\n"
                    "        self.emitted += 1;\n"
                    "        let out: String = self.pending;\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TextSpool { pending: String::new(), emitted: 0 }; t.push(\"v15\"); assert_eq!(t.emit(), \"v15\"); assert!(t.pending.is_empty()); assert_eq!(t.emitted, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct TextSpool { pending: String, emitted: usize }\n"
                    "impl TextSpool {\n"
                    "    fn push(&mut self, s: &str) { self.pending.push_str(s); }\n"
                    "    fn emit(&mut self) -> String {\n"
                    "        self.emitted += 1;\n"
                    "        let out: String = std::mem::take(&mut self.pending);\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TextSpool { pending: String::new(), emitted: 0 }; t.push(\"v15\"); assert_eq!(t.emit(), \"v15\"); assert!(t.pending.is_empty()); assert_eq!(t.emitted, 1); }\n"
                ),
            },
            {
                "id": "v15_c1_f02_split_at_mut_t1",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "mod split_ops {\n"
                    "    pub struct ArrayPair { vals: Vec<i32>, mid: usize }\n"
                    "    impl ArrayPair {\n"
                    "        pub fn new(vals: Vec<i32>, mid: usize) -> Self { Self { vals, mid } }\n"
                    "        pub fn fold_right_into_left(&mut self) {\n"
                    "            let l = &mut self.vals[..self.mid];\n"
                    "            let r = &mut self.vals[self.mid..];\n"
                    "            for (a, b) in l.iter_mut().zip(r.iter_mut()) { *a += *b * 2; *b = 0; }\n"
                    "        }\n"
                    "        pub fn snapshot(&self) -> &[i32] { &self.vals }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = split_ops::ArrayPair::new(vec![1, 2, 3, 4], 2); p.fold_right_into_left(); assert_eq!(p.snapshot(), &[7, 10, 0, 0]); }\n"
                ),
                "_oracle_gold": (
                    "mod split_ops {\n"
                    "    pub struct ArrayPair { vals: Vec<i32>, mid: usize }\n"
                    "    impl ArrayPair {\n"
                    "        pub fn new(vals: Vec<i32>, mid: usize) -> Self { Self { vals, mid } }\n"
                    "        pub fn fold_right_into_left(&mut self) {\n"
                    "            let (l, r) = self.vals.split_at_mut(self.mid);\n"
                    "            for (a, b) in l.iter_mut().zip(r.iter_mut()) { *a += *b * 2; *b = 0; }\n"
                    "        }\n"
                    "        pub fn snapshot(&self) -> &[i32] { &self.vals }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = split_ops::ArrayPair::new(vec![1, 2, 3, 4], 2); p.fold_right_into_left(); assert_eq!(p.snapshot(), &[7, 10, 0, 0]); }\n"
                ),
            },
            {
                "id": "v15_c1_f02_split_at_mut_t2",
                "family": "v15_slice_split_at_mut",
                "buggy": (
                    "struct SwapBand { xs: Vec<u16>, k: usize }\n"
                    "impl SwapBand {\n"
                    "    fn swap_blocks(&mut self) {\n"
                    "        let a = &mut self.xs[..self.k];\n"
                    "        let b = &mut self.xs[self.k..];\n"
                    "        a.swap_with_slice(&mut b[..self.k]);\n"
                    "    }\n"
                    "    fn head(&self) -> u16 { self.xs[0] }\n"
                    "}\n"
                    "fn main() { let mut s = SwapBand { xs: vec![1, 2, 8, 9], k: 2 }; s.swap_blocks(); assert_eq!(s.xs, vec![8, 9, 1, 2]); assert_eq!(s.head(), 8); }\n"
                ),
                "_oracle_gold": (
                    "struct SwapBand { xs: Vec<u16>, k: usize }\n"
                    "impl SwapBand {\n"
                    "    fn swap_blocks(&mut self) {\n"
                    "        let (a, b) = self.xs.split_at_mut(self.k);\n"
                    "        a.swap_with_slice(&mut b[..self.k]);\n"
                    "    }\n"
                    "    fn head(&self) -> u16 { self.xs[0] }\n"
                    "}\n"
                    "fn main() { let mut s = SwapBand { xs: vec![1, 2, 8, 9], k: 2 }; s.swap_blocks(); assert_eq!(s.xs, vec![8, 9, 1, 2]); assert_eq!(s.head(), 8); }\n"
                ),
            },
            {
                "id": "v15_c1_f03_weak_upgrade_t1",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "mod weak_mod {\n"
                    "    use std::rc::{Rc, Weak};\n"
                    "    pub struct Watcher { ptr: Weak<Vec<i32>>, offset: i32 }\n"
                    "    impl Watcher {\n"
                    "        pub fn new(r: &Rc<Vec<i32>>, offset: i32) -> Self { Self { ptr: Rc::downgrade(r), offset } }\n"
                    "        pub fn total(&self) -> i32 { self.ptr.iter().sum::<i32>() + self.offset }\n"
                    "        pub fn alive(&self) -> bool { self.ptr.strong_count() > 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::rc::Rc; let r = Rc::new(vec![2, 5, 7]); let w = weak_mod::Watcher::new(&r, 4); assert!(w.alive()); assert_eq!(w.total(), 18); }\n"
                ),
                "_oracle_gold": (
                    "mod weak_mod {\n"
                    "    use std::rc::{Rc, Weak};\n"
                    "    pub struct Watcher { ptr: Weak<Vec<i32>>, offset: i32 }\n"
                    "    impl Watcher {\n"
                    "        pub fn new(r: &Rc<Vec<i32>>, offset: i32) -> Self { Self { ptr: Rc::downgrade(r), offset } }\n"
                    "        pub fn total(&self) -> i32 { self.ptr.upgrade().unwrap().iter().sum::<i32>() + self.offset }\n"
                    "        pub fn alive(&self) -> bool { self.ptr.strong_count() > 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::rc::Rc; let r = Rc::new(vec![2, 5, 7]); let w = weak_mod::Watcher::new(&r, 4); assert!(w.alive()); assert_eq!(w.total(), 18); }\n"
                ),
            },
            {
                "id": "v15_c1_f03_weak_upgrade_t2",
                "family": "v15_rc_weak_upgrade",
                "buggy": (
                    "use std::rc::{Rc, Weak};\n"
                    "struct WeakName { name: Weak<String>, pat: &'static str }\n"
                    "impl WeakName {\n"
                    "    fn matches(&self) -> bool { self.name.contains(self.pat) }\n"
                    "    fn count(&self) -> usize { self.name.strong_count() }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"synapse_v15\")); let n = WeakName { name: Rc::downgrade(&r), pat: \"v15\" }; assert!(n.matches()); assert_eq!(n.count(), 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::{Rc, Weak};\n"
                    "struct WeakName { name: Weak<String>, pat: &'static str }\n"
                    "impl WeakName {\n"
                    "    fn matches(&self) -> bool { self.name.upgrade().unwrap().contains(self.pat) }\n"
                    "    fn count(&self) -> usize { self.name.strong_count() }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"synapse_v15\")); let n = WeakName { name: Rc::downgrade(&r), pat: \"v15\" }; assert!(n.matches()); assert_eq!(n.count(), 1); }\n"
                ),
            },
            {
                "id": "v15_c1_f04_closure_move_t1",
                "family": "v15_closure_move_return",
                "buggy": (
                    "mod fn_factory {\n"
                    "    pub fn linear(slope: i32, intercept: i32) -> impl Fn(i32) -> i32 {\n"
                    "        |x| x * slope + intercept\n"
                    "    }\n"
                    "    pub fn eval_sum(f: &dyn Fn(i32) -> i32, xs: &[i32]) -> i32 {\n"
                    "        xs.iter().map(|&x| f(x)).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = fn_factory::linear(2, 3); assert_eq!(fn_factory::eval_sum(&f, &[1, 4]), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod fn_factory {\n"
                    "    pub fn linear(slope: i32, intercept: i32) -> impl Fn(i32) -> i32 {\n"
                    "        move |x| x * slope + intercept\n"
                    "    }\n"
                    "    pub fn eval_sum(f: &dyn Fn(i32) -> i32, xs: &[i32]) -> i32 {\n"
                    "        xs.iter().map(|&x| f(x)).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = fn_factory::linear(2, 3); assert_eq!(fn_factory::eval_sum(&f, &[1, 4]), 16); }\n"
                ),
            },
            {
                "id": "v15_c1_f04_closure_move_t2",
                "family": "v15_closure_move_return",
                "buggy": (
                    "struct FilterMaker { min_v: i32, max_v: i32 }\n"
                    "impl FilterMaker {\n"
                    "    fn build(&self) -> Box<dyn Fn(i32) -> bool> {\n"
                    "        let lo = self.min_v;\n"
                    "        let hi = self.max_v;\n"
                    "        Box::new(|v| v >= lo && v <= hi)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = FilterMaker { min_v: 2, max_v: 6 }; let f = m.build(); assert!(f(4)); assert!(!f(9)); }\n"
                ),
                "_oracle_gold": (
                    "struct FilterMaker { min_v: i32, max_v: i32 }\n"
                    "impl FilterMaker {\n"
                    "    fn build(&self) -> Box<dyn Fn(i32) -> bool> {\n"
                    "        let lo = self.min_v;\n"
                    "        let hi = self.max_v;\n"
                    "        Box::new(move |v| v >= lo && v <= hi)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = FilterMaker { min_v: 2, max_v: 6 }; let f = m.build(); assert!(f(4)); assert!(!f(9)); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 2: Collections, Deques & Mutable Iterators (4 NEW families)
    # =========================================================================
    2: {
        "discover": [
            # --- Family 2.1: v15_vecdeque_make_contiguous ---
            {
                "id": "v15_c2_f05_deque_contig_d1",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "fn deque_slice(q: &mut VecDeque<i32>) -> &[i32] {\n"
                    "    q\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([2, 3]); q.push_front(1); assert_eq!(deque_slice(&mut q), &[1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "fn deque_slice(q: &mut VecDeque<i32>) -> &[i32] {\n"
                    "    q.make_contiguous()\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([2, 3]); q.push_front(1); assert_eq!(deque_slice(&mut q), &[1, 2, 3]); }\n"
                ),
            },
            {
                "id": "v15_c2_f05_deque_contig_d2",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "struct Ring { q: VecDeque<u32>, cap: usize }\n"
                    "impl Ring {\n"
                    "    fn view_sorted(&mut self) -> &[u32] {\n"
                    "        let s: &mut [u32] = &mut self.q;\n"
                    "        s.sort();\n"
                    "        s\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Ring { q: VecDeque::from([5, 1, 3]), cap: 4 }; assert_eq!(r.view_sorted(), &[1, 3, 5]); assert_eq!(r.cap, 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "struct Ring { q: VecDeque<u32>, cap: usize }\n"
                    "impl Ring {\n"
                    "    fn view_sorted(&mut self) -> &[u32] {\n"
                    "        let s: &mut [u32] = self.q.make_contiguous();\n"
                    "        s.sort();\n"
                    "        s\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Ring { q: VecDeque::from([5, 1, 3]), cap: 4 }; assert_eq!(r.view_sorted(), &[1, 3, 5]); assert_eq!(r.cap, 4); }\n"
                ),
            },
            {
                "id": "v15_c2_f05_deque_contig_d3",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "fn reverse_deque_slice(q: &mut VecDeque<u8>) -> &[u8] {\n"
                    "    let s: &mut [u8] = &mut *q;\n"
                    "    s.reverse();\n"
                    "    s\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([2, 4]); q.push_front(1); assert_eq!(reverse_deque_slice(&mut q), &[4, 2, 1]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "fn reverse_deque_slice(q: &mut VecDeque<u8>) -> &[u8] {\n"
                    "    let s: &mut [u8] = q.make_contiguous();\n"
                    "    s.reverse();\n"
                    "    s\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([2, 4]); q.push_front(1); assert_eq!(reverse_deque_slice(&mut q), &[4, 2, 1]); }\n"
                ),
            },
            # --- Family 2.2: v15_hashmap_get_mut_deref ---
            {
                "id": "v15_c2_f06_get_mut_d1",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn bump_if_present(m: &mut HashMap<u8, i32>, k: u8, d: i32) {\n"
                    "    if let Some(v) = m.get(&k) { *v += d; }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, 10), (2, 20)]); bump_if_present(&mut m, 1, 5); assert_eq!(m[&1], 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn bump_if_present(m: &mut HashMap<u8, i32>, k: u8, d: i32) {\n"
                    "    if let Some(v) = m.get_mut(&k) { *v += d; }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, 10), (2, 20)]); bump_if_present(&mut m, 1, 5); assert_eq!(m[&1], 15); }\n"
                ),
            },
            {
                "id": "v15_c2_f06_get_mut_d2",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Scores { tbl: HashMap<&'static str, u32>, bonus: u32 }\n"
                    "impl Scores {\n"
                    "    fn reward(&mut self, k: &str) {\n"
                    "        if let Some(val) = self.tbl.get(k) { *val += self.bonus; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Scores { tbl: HashMap::from([(\"a\", 4)]), bonus: 3 }; s.reward(\"a\"); assert_eq!(s.tbl[\"a\"], 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Scores { tbl: HashMap<&'static str, u32>, bonus: u32 }\n"
                    "impl Scores {\n"
                    "    fn reward(&mut self, k: &str) {\n"
                    "        if let Some(val) = self.tbl.get_mut(k) { *val += self.bonus; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Scores { tbl: HashMap::from([(\"a\", 4)]), bonus: 3 }; s.reward(\"a\"); assert_eq!(s.tbl[\"a\"], 7); }\n"
                ),
            },
            {
                "id": "v15_c2_f06_get_mut_d3",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn append_to_key(m: &mut HashMap<u32, Vec<i32>>, k: u32, x: i32) {\n"
                    "    if let Some(xs) = m.get(&k) { xs.push(x); }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(7, vec![1, 2])]); append_to_key(&mut m, 7, 9); assert_eq!(m[&7], vec![1, 2, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn append_to_key(m: &mut HashMap<u32, Vec<i32>>, k: u32, x: i32) {\n"
                    "    if let Some(xs) = m.get_mut(&k) { xs.push(x); }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(7, vec![1, 2])]); append_to_key(&mut m, 7, 9); assert_eq!(m[&7], vec![1, 2, 9]); }\n"
                ),
            },
            # --- Family 2.3: v15_vec_retain_mut ---
            {
                "id": "v15_c2_f07_retain_mut_d1",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "fn dec_and_keep_pos(xs: &mut Vec<i32>) {\n"
                    "    xs.retain(|x| { *x -= 1; *x > 0 });\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 3, 2, 5]; dec_and_keep_pos(&mut v); assert_eq!(v, vec![2, 1, 4]); }\n"
                ),
                "_oracle_gold": (
                    "fn dec_and_keep_pos(xs: &mut Vec<i32>) {\n"
                    "    xs.retain_mut(|x| { *x -= 1; *x > 0 });\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 3, 2, 5]; dec_and_keep_pos(&mut v); assert_eq!(v, vec![2, 1, 4]); }\n"
                ),
            },
            {
                "id": "v15_c2_f07_retain_mut_d2",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "struct CapList { vals: Vec<i32>, max_v: i32 }\n"
                    "impl CapList {\n"
                    "    fn clamp_positive(&mut self) {\n"
                    "        self.vals.retain(|x| { if *x > self.max_v { *x = self.max_v; } *x > 0 });\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = CapList { vals: vec![-2, 4, 15, 0], max_v: 10 }; c.clamp_positive(); assert_eq!(c.vals, vec![4, 10]); }\n"
                ),
                "_oracle_gold": (
                    "struct CapList { vals: Vec<i32>, max_v: i32 }\n"
                    "impl CapList {\n"
                    "    fn clamp_positive(&mut self) {\n"
                    "        self.vals.retain_mut(|x| { if *x > self.max_v { *x = self.max_v; } *x > 0 });\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = CapList { vals: vec![-2, 4, 15, 0], max_v: 10 }; c.clamp_positive(); assert_eq!(c.vals, vec![4, 10]); }\n"
                ),
            },
            {
                "id": "v15_c2_f07_retain_mut_d3",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "fn double_evens_only(xs: &mut Vec<u32>) {\n"
                    "    xs.retain(|v| if *v % 2 == 0 { *v *= 2; true } else { false });\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 3, 4]; double_evens_only(&mut v); assert_eq!(v, vec![4, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn double_evens_only(xs: &mut Vec<u32>) {\n"
                    "    xs.retain_mut(|v| if *v % 2 == 0 { *v *= 2; true } else { false });\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 3, 4]; double_evens_only(&mut v); assert_eq!(v, vec![4, 8]); }\n"
                ),
            },
            # --- Family 2.4: v15_hashmap_values_mut ---
            {
                "id": "v15_c2_f08_values_mut_d1",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn scale_all(m: &mut HashMap<u8, i32>, k: i32) {\n"
                    "    for v in m.values() { *v *= k; }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, 3), (2, 5)]); scale_all(&mut m, 4); assert_eq!(m[&1] + m[&2], 32); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn scale_all(m: &mut HashMap<u8, i32>, k: i32) {\n"
                    "    for v in m.values_mut() { *v *= k; }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, 3), (2, 5)]); scale_all(&mut m, 4); assert_eq!(m[&1] + m[&2], 32); }\n"
                ),
            },
            {
                "id": "v15_c2_f08_values_mut_d2",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct WeightMap { map: HashMap<u16, u32>, bias: u32 }\n"
                    "impl WeightMap {\n"
                    "    fn shift_all(&mut self) { for v in self.map.values() { *v += self.bias; } }\n"
                    "}\n"
                    "fn main() { let mut w = WeightMap { map: HashMap::from([(1, 2), (2, 8)]), bias: 5 }; w.shift_all(); assert_eq!(w.map[&1] + w.map[&2], 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct WeightMap { map: HashMap<u16, u32>, bias: u32 }\n"
                    "impl WeightMap {\n"
                    "    fn shift_all(&mut self) { for v in self.map.values_mut() { *v += self.bias; } }\n"
                    "}\n"
                    "fn main() { let mut w = WeightMap { map: HashMap::from([(1, 2), (2, 8)]), bias: 5 }; w.shift_all(); assert_eq!(w.map[&1] + w.map[&2], 20); }\n"
                ),
            },
            {
                "id": "v15_c2_f08_values_mut_d3",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn append_tag_all(m: &mut HashMap<u8, String>, tag: &str) {\n"
                    "    for s in m.values() { s.push_str(tag); }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, String::from(\"a\"))]); append_tag_all(&mut m, \"_x\"); assert_eq!(m[&1], \"a_x\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn append_tag_all(m: &mut HashMap<u8, String>, tag: &str) {\n"
                    "    for s in m.values_mut() { s.push_str(tag); }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, String::from(\"a\"))]); append_tag_all(&mut m, \"_x\"); assert_eq!(m[&1], \"a_x\"); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v15_c2_f05_deque_contig_gv1",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "fn sum_front_two(q: &mut VecDeque<i32>) -> i32 {\n"
                    "    let s: &[i32] = q;\n"
                    "    s[0] + s[1]\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([5, 9]); q.push_front(3); assert_eq!(sum_front_two(&mut q), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "fn sum_front_two(q: &mut VecDeque<i32>) -> i32 {\n"
                    "    let s: &[i32] = q.make_contiguous();\n"
                    "    s[0] + s[1]\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([5, 9]); q.push_front(3); assert_eq!(sum_front_two(&mut q), 8); }\n"
                ),
            },
            {
                "id": "v15_c2_f05_deque_contig_gv2",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "struct DequeBuf { items: VecDeque<i32>, scale: i32 }\n"
                    "impl DequeBuf {\n"
                    "    fn as_flat(&mut self) -> &[i32] { &self.items }\n"
                    "}\n"
                    "fn main() { let mut d = DequeBuf { items: VecDeque::from([4, 6]), scale: 2 }; d.items.push_front(2); assert_eq!(d.as_flat(), &[2, 4, 6]); assert_eq!(d.scale, 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "struct DequeBuf { items: VecDeque<i32>, scale: i32 }\n"
                    "impl DequeBuf {\n"
                    "    fn as_flat(&mut self) -> &[i32] { self.items.make_contiguous() }\n"
                    "}\n"
                    "fn main() { let mut d = DequeBuf { items: VecDeque::from([4, 6]), scale: 2 }; d.items.push_front(2); assert_eq!(d.as_flat(), &[2, 4, 6]); assert_eq!(d.scale, 2); }\n"
                ),
            },
            {
                "id": "v15_c2_f06_get_mut_gv1",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn mul_key(m: &mut HashMap<u16, i32>, k: u16, f: i32) -> i32 {\n"
                    "    if let Some(v) = m.get(&k) { *v *= f; return *v; }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(4, 6)]); assert_eq!(mul_key(&mut m, 4, 3), 18); assert_eq!(m[&4], 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn mul_key(m: &mut HashMap<u16, i32>, k: u16, f: i32) -> i32 {\n"
                    "    if let Some(v) = m.get_mut(&k) { *v *= f; return *v; }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(4, 6)]); assert_eq!(mul_key(&mut m, 4, 3), 18); assert_eq!(m[&4], 18); }\n"
                ),
            },
            {
                "id": "v15_c2_f06_get_mut_gv2",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct TagMap { map: HashMap<u8, String>, sep: char }\n"
                    "impl TagMap {\n"
                    "    fn extend_key(&mut self, k: u8, s: &str) {\n"
                    "        if let Some(v) = self.map.get(&k) { v.push(self.sep); v.push_str(s); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TagMap { map: HashMap::from([(1, String::from(\"a\"))]), sep: '-' }; t.extend_key(1, \"b\"); assert_eq!(t.map[&1], \"a-b\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct TagMap { map: HashMap<u8, String>, sep: char }\n"
                    "impl TagMap {\n"
                    "    fn extend_key(&mut self, k: u8, s: &str) {\n"
                    "        if let Some(v) = self.map.get_mut(&k) { v.push(self.sep); v.push_str(s); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TagMap { map: HashMap::from([(1, String::from(\"a\"))]), sep: '-' }; t.extend_key(1, \"b\"); assert_eq!(t.map[&1], \"a-b\"); }\n"
                ),
            },
            {
                "id": "v15_c2_f07_retain_mut_gv1",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "fn add_and_filter(xs: &mut Vec<i32>, add: i32, lo: i32) {\n"
                    "    xs.retain(|x| { *x += add; *x >= lo });\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 4, 2, 7]; add_and_filter(&mut v, 2, 5); assert_eq!(v, vec![6, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn add_and_filter(xs: &mut Vec<i32>, add: i32, lo: i32) {\n"
                    "    xs.retain_mut(|x| { *x += add; *x >= lo });\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 4, 2, 7]; add_and_filter(&mut v, 2, 5); assert_eq!(v, vec![6, 9]); }\n"
                ),
            },
            {
                "id": "v15_c2_f07_retain_mut_gv2",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "struct FilterMut { items: Vec<String>, min_len: usize }\n"
                    "impl FilterMut {\n"
                    "    fn trim_and_keep(&mut self) {\n"
                    "        self.items.retain(|s| { *s = s.trim().to_string(); s.len() >= self.min_len });\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut f = FilterMut { items: vec![\" a \".into(), \" rust \".into()], min_len: 3 }; f.trim_and_keep(); assert_eq!(f.items, vec![\"rust\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct FilterMut { items: Vec<String>, min_len: usize }\n"
                    "impl FilterMut {\n"
                    "    fn trim_and_keep(&mut self) {\n"
                    "        self.items.retain_mut(|s| { *s = s.trim().to_string(); s.len() >= self.min_len });\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut f = FilterMut { items: vec![\" a \".into(), \" rust \".into()], min_len: 3 }; f.trim_and_keep(); assert_eq!(f.items, vec![\"rust\"]); }\n"
                ),
            },
            {
                "id": "v15_c2_f08_values_mut_gv1",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn clamp_map(m: &mut HashMap<u8, i32>, hi: i32) {\n"
                    "    for v in m.values() { if *v > hi { *v = hi; } }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, 4), (2, 12)]); clamp_map(&mut m, 8); assert_eq!(m[&1] + m[&2], 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn clamp_map(m: &mut HashMap<u8, i32>, hi: i32) {\n"
                    "    for v in m.values_mut() { if *v > hi { *v = hi; } }\n"
                    "}\n"
                    "fn main() { let mut m = HashMap::from([(1, 4), (2, 12)]); clamp_map(&mut m, 8); assert_eq!(m[&1] + m[&2], 12); }\n"
                ),
            },
            {
                "id": "v15_c2_f08_values_mut_gv2",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Buckets { map: HashMap<char, Vec<u32>> }\n"
                    "impl Buckets {\n"
                    "    fn sort_all(&mut self) { for v in self.map.values() { v.sort(); } }\n"
                    "}\n"
                    "fn main() { let mut b = Buckets { map: HashMap::from([('a', vec![3, 1, 2])]) }; b.sort_all(); assert_eq!(b.map[&'a'], vec![1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Buckets { map: HashMap<char, Vec<u32>> }\n"
                    "impl Buckets {\n"
                    "    fn sort_all(&mut self) { for v in self.map.values_mut() { v.sort(); } }\n"
                    "}\n"
                    "fn main() { let mut b = Buckets { map: HashMap::from([('a', vec![3, 1, 2])]) }; b.sort_all(); assert_eq!(b.map[&'a'], vec![1, 2, 3]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v15_c2_f05_deque_contig_t1",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "mod deque_mod {\n"
                    "    use std::collections::VecDeque;\n"
                    "    pub struct Window { q: VecDeque<i32>, bias: i32 }\n"
                    "    impl Window {\n"
                    "        pub fn new(bias: i32) -> Self { Self { q: VecDeque::new(), bias } }\n"
                    "        pub fn push_ends(&mut self, a: i32, b: i32) { self.q.push_front(a); self.q.push_back(b); }\n"
                    "        pub fn flat(&mut self) -> &[i32] { &self.q }\n"
                    "        pub fn head_plus(&mut self) -> i32 { self.flat()[0] + self.bias }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = deque_mod::Window::new(5); w.push_ends(3, 9); assert_eq!(w.flat(), &[3, 9]); assert_eq!(w.head_plus(), 8); }\n"
                ),
                "_oracle_gold": (
                    "mod deque_mod {\n"
                    "    use std::collections::VecDeque;\n"
                    "    pub struct Window { q: VecDeque<i32>, bias: i32 }\n"
                    "    impl Window {\n"
                    "        pub fn new(bias: i32) -> Self { Self { q: VecDeque::new(), bias } }\n"
                    "        pub fn push_ends(&mut self, a: i32, b: i32) { self.q.push_front(a); self.q.push_back(b); }\n"
                    "        pub fn flat(&mut self) -> &[i32] { self.q.make_contiguous() }\n"
                    "        pub fn head_plus(&mut self) -> i32 { self.flat()[0] + self.bias }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = deque_mod::Window::new(5); w.push_ends(3, 9); assert_eq!(w.flat(), &[3, 9]); assert_eq!(w.head_plus(), 8); }\n"
                ),
            },
            {
                "id": "v15_c2_f05_deque_contig_t2",
                "family": "v15_vecdeque_make_contiguous",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "struct SortRing { buf: VecDeque<u16> }\n"
                    "impl SortRing {\n"
                    "    fn add_front(&mut self, v: u16) { self.buf.push_front(v); }\n"
                    "    fn sort_and_slice(&mut self) -> &[u16] {\n"
                    "        let s: &mut [u16] = &mut self.buf;\n"
                    "        s.sort();\n"
                    "        s\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = SortRing { buf: VecDeque::from([7, 2]) }; r.add_front(5); assert_eq!(r.sort_and_slice(), &[2, 5, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "struct SortRing { buf: VecDeque<u16> }\n"
                    "impl SortRing {\n"
                    "    fn add_front(&mut self, v: u16) { self.buf.push_front(v); }\n"
                    "    fn sort_and_slice(&mut self) -> &[u16] {\n"
                    "        let s: &mut [u16] = self.buf.make_contiguous();\n"
                    "        s.sort();\n"
                    "        s\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = SortRing { buf: VecDeque::from([7, 2]) }; r.add_front(5); assert_eq!(r.sort_and_slice(), &[2, 5, 7]); }\n"
                ),
            },
            {
                "id": "v15_c2_f06_get_mut_t1",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "mod acct_map {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Ledger { bals: HashMap<u32, i32> }\n"
                    "    impl Ledger {\n"
                    "        pub fn new(init: &[(u32, i32)]) -> Self { Self { bals: init.iter().copied().collect() } }\n"
                    "        pub fn credit(&mut self, id: u32, amt: i32) { if let Some(b) = self.bals.get(&id) { *b += amt; } }\n"
                    "        pub fn read(&self, id: u32) -> i32 { *self.bals.get(&id).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = acct_map::Ledger::new(&[(1, 10), (2, 20)]); l.credit(1, 7); l.credit(9, 5); assert_eq!(l.read(1), 17); assert_eq!(l.read(9), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod acct_map {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Ledger { bals: HashMap<u32, i32> }\n"
                    "    impl Ledger {\n"
                    "        pub fn new(init: &[(u32, i32)]) -> Self { Self { bals: init.iter().copied().collect() } }\n"
                    "        pub fn credit(&mut self, id: u32, amt: i32) { if let Some(b) = self.bals.get_mut(&id) { *b += amt; } }\n"
                    "        pub fn read(&self, id: u32) -> i32 { *self.bals.get(&id).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = acct_map::Ledger::new(&[(1, 10), (2, 20)]); l.credit(1, 7); l.credit(9, 5); assert_eq!(l.read(1), 17); assert_eq!(l.read(9), 0); }\n"
                ),
            },
            {
                "id": "v15_c2_f06_get_mut_t2",
                "family": "v15_hashmap_get_mut_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct GroupStore { groups: HashMap<u8, Vec<u32>> }\n"
                    "impl GroupStore {\n"
                    "    fn push_existing(&mut self, g: u8, v: u32) { if let Some(xs) = self.groups.get(&g) { xs.push(v); } }\n"
                    "    fn sum(&self, g: u8) -> u32 { self.groups.get(&g).map(|xs| xs.iter().sum()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut s = GroupStore { groups: HashMap::from([(2, vec![3, 4])]) }; s.push_existing(2, 8); assert_eq!(s.sum(2), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct GroupStore { groups: HashMap<u8, Vec<u32>> }\n"
                    "impl GroupStore {\n"
                    "    fn push_existing(&mut self, g: u8, v: u32) { if let Some(xs) = self.groups.get_mut(&g) { xs.push(v); } }\n"
                    "    fn sum(&self, g: u8) -> u32 { self.groups.get(&g).map(|xs| xs.iter().sum()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut s = GroupStore { groups: HashMap::from([(2, vec![3, 4])]) }; s.push_existing(2, 8); assert_eq!(s.sum(2), 15); }\n"
                ),
            },
            {
                "id": "v15_c2_f07_retain_mut_t1",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "mod ttl_mod {\n"
                    "    pub struct Pool { ttls: Vec<i32>, decay: i32 }\n"
                    "    impl Pool {\n"
                    "        pub fn new(ttls: Vec<i32>, decay: i32) -> Self { Self { ttls, decay } }\n"
                    "        pub fn step(&mut self) { self.ttls.retain(|t| { *t -= self.decay; *t > 0 }); }\n"
                    "        pub fn live(&self) -> &[i32] { &self.ttls }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = ttl_mod::Pool::new(vec![2, 5, 1, 7], 2); p.step(); assert_eq!(p.live(), &[3, 5]); }\n"
                ),
                "_oracle_gold": (
                    "mod ttl_mod {\n"
                    "    pub struct Pool { ttls: Vec<i32>, decay: i32 }\n"
                    "    impl Pool {\n"
                    "        pub fn new(ttls: Vec<i32>, decay: i32) -> Self { Self { ttls, decay } }\n"
                    "        pub fn step(&mut self) { self.ttls.retain_mut(|t| { *t -= self.decay; *t > 0 }); }\n"
                    "        pub fn live(&self) -> &[i32] { &self.ttls }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = ttl_mod::Pool::new(vec![2, 5, 1, 7], 2); p.step(); assert_eq!(p.live(), &[3, 5]); }\n"
                ),
            },
            {
                "id": "v15_c2_f07_retain_mut_t2",
                "family": "v15_vec_retain_mut",
                "buggy": (
                    "struct ScaleKeep { vals: Vec<u32>, mult: u32, min_v: u32 }\n"
                    "impl ScaleKeep {\n"
                    "    fn run(&mut self) { self.vals.retain(|x| { *x *= self.mult; *x >= self.min_v }); }\n"
                    "    fn sum(&self) -> u32 { self.vals.iter().sum() }\n"
                    "}\n"
                    "fn main() { let mut s = ScaleKeep { vals: vec![1, 3, 2, 5], mult: 3, min_v: 7 }; s.run(); assert_eq!(s.vals, vec![9, 15]); assert_eq!(s.sum(), 24); }\n"
                ),
                "_oracle_gold": (
                    "struct ScaleKeep { vals: Vec<u32>, mult: u32, min_v: u32 }\n"
                    "impl ScaleKeep {\n"
                    "    fn run(&mut self) { self.vals.retain_mut(|x| { *x *= self.mult; *x >= self.min_v }); }\n"
                    "    fn sum(&self) -> u32 { self.vals.iter().sum() }\n"
                    "}\n"
                    "fn main() { let mut s = ScaleKeep { vals: vec![1, 3, 2, 5], mult: 3, min_v: 7 }; s.run(); assert_eq!(s.vals, vec![9, 15]); assert_eq!(s.sum(), 24); }\n"
                ),
            },
            {
                "id": "v15_c2_f08_values_mut_t1",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "mod norm_map {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Table { rows: HashMap<u8, i32>, gain: i32 }\n"
                    "    impl Table {\n"
                    "        pub fn new(rows: &[(u8, i32)], gain: i32) -> Self { Self { rows: rows.iter().copied().collect(), gain } }\n"
                    "        pub fn amplify(&mut self) { for v in self.rows.values() { *v *= self.gain; } }\n"
                    "        pub fn total(&self) -> i32 { self.rows.values().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = norm_map::Table::new(&[(1, 3), (2, 7)], 2); t.amplify(); assert_eq!(t.total(), 20); }\n"
                ),
                "_oracle_gold": (
                    "mod norm_map {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Table { rows: HashMap<u8, i32>, gain: i32 }\n"
                    "    impl Table {\n"
                    "        pub fn new(rows: &[(u8, i32)], gain: i32) -> Self { Self { rows: rows.iter().copied().collect(), gain } }\n"
                    "        pub fn amplify(&mut self) { for v in self.rows.values_mut() { *v *= self.gain; } }\n"
                    "        pub fn total(&self) -> i32 { self.rows.values().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = norm_map::Table::new(&[(1, 3), (2, 7)], 2); t.amplify(); assert_eq!(t.total(), 20); }\n"
                ),
            },
            {
                "id": "v15_c2_f08_values_mut_t2",
                "family": "v15_hashmap_values_mut",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct NameMap { names: HashMap<u8, String>, sfx: &'static str }\n"
                    "impl NameMap {\n"
                    "    fn tag_all(&mut self) { for s in self.names.values() { s.push_str(self.sfx); } }\n"
                    "    fn get(&self, k: u8) -> &str { self.names[&k].as_str() }\n"
                    "}\n"
                    "fn main() { let mut n = NameMap { names: HashMap::from([(1, \"kf\".into())]), sfx: \"15\" }; n.tag_all(); assert_eq!(n.get(1), \"kf15\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct NameMap { names: HashMap<u8, String>, sfx: &'static str }\n"
                    "impl NameMap {\n"
                    "    fn tag_all(&mut self) { for s in self.names.values_mut() { s.push_str(self.sfx); } }\n"
                    "    fn get(&self, k: u8) -> &str { self.names[&k].as_str() }\n"
                    "}\n"
                    "fn main() { let mut n = NameMap { names: HashMap::from([(1, \"kf\".into())]), sfx: \"15\" }; n.tag_all(); assert_eq!(n.get(1), \"kf15\"); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 3: Strings, Join, fmt::Write & str::FromStr (4 NEW families)
    # =========================================================================
    3: {
        "discover": [
            # --- Family 3.1: v15_str_as_bytes_index ---
            {
                "id": "v15_c3_f09_as_bytes_d1",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "fn byte_at(s: &str, idx: usize) -> u8 {\n"
                    "    s[idx]\n"
                    "}\n"
                    "fn main() { assert_eq!(byte_at(\"rust\", 1), b'u'); }\n"
                ),
                "_oracle_gold": (
                    "fn byte_at(s: &str, idx: usize) -> u8 {\n"
                    "    s.as_bytes()[idx]\n"
                    "}\n"
                    "fn main() { assert_eq!(byte_at(\"rust\", 1), b'u'); }\n"
                ),
            },
            {
                "id": "v15_c3_f09_as_bytes_d2",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "struct AsciiScan { text: String, pos: usize }\n"
                    "impl AsciiScan {\n"
                    "    fn peek(&self) -> u8 { self.text[self.pos] }\n"
                    "}\n"
                    "fn main() { let a = AsciiScan { text: String::from(\"kf15\"), pos: 2 }; assert_eq!(a.peek(), b'1'); }\n"
                ),
                "_oracle_gold": (
                    "struct AsciiScan { text: String, pos: usize }\n"
                    "impl AsciiScan {\n"
                    "    fn peek(&self) -> u8 { self.text.as_bytes()[self.pos] }\n"
                    "}\n"
                    "fn main() { let a = AsciiScan { text: String::from(\"kf15\"), pos: 2 }; assert_eq!(a.peek(), b'1'); }\n"
                ),
            },
            {
                "id": "v15_c3_f09_as_bytes_d3",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "fn first_xor_last(s: &str) -> u8 {\n"
                    "    let n = s.len();\n"
                    "    s[0] ^ s[n - 1]\n"
                    "}\n"
                    "fn main() { assert_eq!(first_xor_last(\"abca\"), 0); assert_eq!(first_xor_last(\"az\"), b'a' ^ b'z'); }\n"
                ),
                "_oracle_gold": (
                    "fn first_xor_last(s: &str) -> u8 {\n"
                    "    let n = s.len();\n"
                    "    s.as_bytes()[0] ^ s.as_bytes()[n - 1]\n"
                    "}\n"
                    "fn main() { assert_eq!(first_xor_last(\"abca\"), 0); assert_eq!(first_xor_last(\"az\"), b'a' ^ b'z'); }\n"
                ),
            },
            # --- Family 3.2: v15_slice_join_str ---
            {
                "id": "v15_c3_f10_slice_join_d1",
                "family": "v15_slice_join_str",
                "buggy": (
                    "fn csv_line(cols: &[&str]) -> String {\n"
                    "    cols.concat(\",\")\n"
                    "}\n"
                    "fn main() { assert_eq!(csv_line(&[\"a\", \"b\", \"c\"]), \"a,b,c\"); }\n"
                ),
                "_oracle_gold": (
                    "fn csv_line(cols: &[&str]) -> String {\n"
                    "    cols.join(\",\")\n"
                    "}\n"
                    "fn main() { assert_eq!(csv_line(&[\"a\", \"b\", \"c\"]), \"a,b,c\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f10_slice_join_d2",
                "family": "v15_slice_join_str",
                "buggy": (
                    "struct PathParts { segs: Vec<String>, sep: &'static str }\n"
                    "impl PathParts {\n"
                    "    fn render(&self) -> String { self.segs.concat(self.sep) }\n"
                    "}\n"
                    "fn main() { let p = PathParts { segs: vec![\"usr\".into(), \"bin\".into()], sep: \"/\" }; assert_eq!(p.render(), \"usr/bin\"); }\n"
                ),
                "_oracle_gold": (
                    "struct PathParts { segs: Vec<String>, sep: &'static str }\n"
                    "impl PathParts {\n"
                    "    fn render(&self) -> String { self.segs.join(self.sep) }\n"
                    "}\n"
                    "fn main() { let p = PathParts { segs: vec![\"usr\".into(), \"bin\".into()], sep: \"/\" }; assert_eq!(p.render(), \"usr/bin\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f10_slice_join_d3",
                "family": "v15_slice_join_str",
                "buggy": (
                    "fn join_nonempty(parts: &[&str], delim: &str) -> String {\n"
                    "    let kept: Vec<&str> = parts.iter().copied().filter(|s| !s.is_empty()).collect();\n"
                    "    kept.concat(delim)\n"
                    "}\n"
                    "fn main() { assert_eq!(join_nonempty(&[\"k\", \"\", \"15\"], \"-\"), \"k-15\"); }\n"
                ),
                "_oracle_gold": (
                    "fn join_nonempty(parts: &[&str], delim: &str) -> String {\n"
                    "    let kept: Vec<&str> = parts.iter().copied().filter(|s| !s.is_empty()).collect();\n"
                    "    kept.join(delim)\n"
                    "}\n"
                    "fn main() { assert_eq!(join_nonempty(&[\"k\", \"\", \"15\"], \"-\"), \"k-15\"); }\n"
                ),
            },
            # --- Family 3.3: v15_fmt_write_import ---
            {
                "id": "v15_c3_f11_fmt_write_d1",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "fn fmt_pair(k: &str, v: i32) -> String {\n"
                    "    let mut buf = String::new();\n"
                    "    write!(&mut buf, \"{}={}\", k, v).unwrap();\n"
                    "    buf\n"
                    "}\n"
                    "fn main() { assert_eq!(fmt_pair(\"x\", 7), \"x=7\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::fmt::Write;\n"
                    "fn fmt_pair(k: &str, v: i32) -> String {\n"
                    "    let mut buf = String::new();\n"
                    "    write!(&mut buf, \"{}={}\", k, v).unwrap();\n"
                    "    buf\n"
                    "}\n"
                    "fn main() { assert_eq!(fmt_pair(\"x\", 7), \"x=7\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f11_fmt_write_d2",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "struct HexLog { out: String }\n"
                    "impl HexLog {\n"
                    "    fn push_hex(&mut self, b: u8) { write!(&mut self.out, \"{:02x}\", b).unwrap(); }\n"
                    "}\n"
                    "fn main() { let mut h = HexLog { out: String::new() }; h.push_hex(15); h.push_hex(255); assert_eq!(h.out, \"0fff\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::fmt::Write;\n"
                    "struct HexLog { out: String }\n"
                    "impl HexLog {\n"
                    "    fn push_hex(&mut self, b: u8) { write!(&mut self.out, \"{:02x}\", b).unwrap(); }\n"
                    "}\n"
                    "fn main() { let mut h = HexLog { out: String::new() }; h.push_hex(15); h.push_hex(255); assert_eq!(h.out, \"0fff\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f11_fmt_write_d3",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "fn fmt_list(xs: &[u32]) -> String {\n"
                    "    let mut s = String::new();\n"
                    "    for (i, x) in xs.iter().enumerate() {\n"
                    "        if i > 0 { s.push(','); }\n"
                    "        write!(&mut s, \"{}\", x).unwrap();\n"
                    "    }\n"
                    "    s\n"
                    "}\n"
                    "fn main() { assert_eq!(fmt_list(&[2, 5, 9]), \"2,5,9\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::fmt::Write;\n"
                    "fn fmt_list(xs: &[u32]) -> String {\n"
                    "    let mut s = String::new();\n"
                    "    for (i, x) in xs.iter().enumerate() {\n"
                    "        if i > 0 { s.push(','); }\n"
                    "        write!(&mut s, \"{}\", x).unwrap();\n"
                    "    }\n"
                    "    s\n"
                    "}\n"
                    "fn main() { assert_eq!(fmt_list(&[2, 5, 9]), \"2,5,9\"); }\n"
                ),
            },
            # --- Family 3.4: v15_from_str_import ---
            {
                "id": "v15_c3_f12_from_str_d1",
                "family": "v15_from_str_import",
                "buggy": (
                    "fn parse_u32_add(s: &str, add: u32) -> u32 {\n"
                    "    u32::from_str(s).unwrap() + add\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_u32_add(\"40\", 2), 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::str::FromStr;\n"
                    "fn parse_u32_add(s: &str, add: u32) -> u32 {\n"
                    "    u32::from_str(s).unwrap() + add\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_u32_add(\"40\", 2), 42); }\n"
                ),
            },
            {
                "id": "v15_c3_f12_from_str_d2",
                "family": "v15_from_str_import",
                "buggy": (
                    "struct NumParser { scale: i32 }\n"
                    "impl NumParser {\n"
                    "    fn parse_scaled(&self, raw: &str) -> i32 { i32::from_str(raw).unwrap_or(0) * self.scale }\n"
                    "}\n"
                    "fn main() { let p = NumParser { scale: 3 }; assert_eq!(p.parse_scaled(\"7\"), 21); assert_eq!(p.parse_scaled(\"x\"), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::str::FromStr;\n"
                    "struct NumParser { scale: i32 }\n"
                    "impl NumParser {\n"
                    "    fn parse_scaled(&self, raw: &str) -> i32 { i32::from_str(raw).unwrap_or(0) * self.scale }\n"
                    "}\n"
                    "fn main() { let p = NumParser { scale: 3 }; assert_eq!(p.parse_scaled(\"7\"), 21); assert_eq!(p.parse_scaled(\"x\"), 0); }\n"
                ),
            },
            {
                "id": "v15_c3_f12_from_str_d3",
                "family": "v15_from_str_import",
                "buggy": (
                    "fn sum_u16_strs(xs: &[&str]) -> u16 {\n"
                    "    xs.iter().map(|s| u16::from_str(s).unwrap_or(0)).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_u16_strs(&[\"5\", \"bad\", \"9\"]), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::str::FromStr;\n"
                    "fn sum_u16_strs(xs: &[&str]) -> u16 {\n"
                    "    xs.iter().map(|s| u16::from_str(s).unwrap_or(0)).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_u16_strs(&[\"5\", \"bad\", \"9\"]), 14); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v15_c3_f09_as_bytes_gv1",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "fn sum_edge_bytes(s: &str) -> u16 {\n"
                    "    s[0] as u16 + s[s.len() - 1] as u16\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_edge_bytes(\"AB\"), b'A' as u16 + b'B' as u16); }\n"
                ),
                "_oracle_gold": (
                    "fn sum_edge_bytes(s: &str) -> u16 {\n"
                    "    s.as_bytes()[0] as u16 + s.as_bytes()[s.len() - 1] as u16\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_edge_bytes(\"AB\"), b'A' as u16 + b'B' as u16); }\n"
                ),
            },
            {
                "id": "v15_c3_f09_as_bytes_gv2",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "struct ByteCheck { s: String, target: u8 }\n"
                    "impl ByteCheck {\n"
                    "    fn starts_byte(&self) -> bool { !self.s.is_empty() && self.s[0] == self.target }\n"
                    "}\n"
                    "fn main() { let b = ByteCheck { s: String::from(\"kf\"), target: b'k' }; assert!(b.starts_byte()); }\n"
                ),
                "_oracle_gold": (
                    "struct ByteCheck { s: String, target: u8 }\n"
                    "impl ByteCheck {\n"
                    "    fn starts_byte(&self) -> bool { !self.s.is_empty() && self.s.as_bytes()[0] == self.target }\n"
                    "}\n"
                    "fn main() { let b = ByteCheck { s: String::from(\"kf\"), target: b'k' }; assert!(b.starts_byte()); }\n"
                ),
            },
            {
                "id": "v15_c3_f10_slice_join_gv1",
                "family": "v15_slice_join_str",
                "buggy": (
                    "fn dash_join(words: &[&str], prefix: &str) -> String {\n"
                    "    let body = words.concat(\"-\");\n"
                    "    format!(\"{}{}\", prefix, body)\n"
                    "}\n"
                    "fn main() { assert_eq!(dash_join(&[\"v15\", \"ok\"], \"#\"), \"#v15-ok\"); }\n"
                ),
                "_oracle_gold": (
                    "fn dash_join(words: &[&str], prefix: &str) -> String {\n"
                    "    let body = words.join(\"-\");\n"
                    "    format!(\"{}{}\", prefix, body)\n"
                    "}\n"
                    "fn main() { assert_eq!(dash_join(&[\"v15\", \"ok\"], \"#\"), \"#v15-ok\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f10_slice_join_gv2",
                "family": "v15_slice_join_str",
                "buggy": (
                    "struct TagJoiner { tags: Vec<String>, sep: &'static str, pfx: &'static str }\n"
                    "impl TagJoiner {\n"
                    "    fn build(&self) -> String { format!(\"{}{}\", self.pfx, self.tags.concat(self.sep)) }\n"
                    "}\n"
                    "fn main() { let j = TagJoiner { tags: vec![\"a\".into(), \"b\".into()], sep: \":\", pfx: \"#\" }; assert_eq!(j.build(), \"#a:b\"); }\n"
                ),
                "_oracle_gold": (
                    "struct TagJoiner { tags: Vec<String>, sep: &'static str, pfx: &'static str }\n"
                    "impl TagJoiner {\n"
                    "    fn build(&self) -> String { format!(\"{}{}\", self.pfx, self.tags.join(self.sep)) }\n"
                    "}\n"
                    "fn main() { let j = TagJoiner { tags: vec![\"a\".into(), \"b\".into()], sep: \":\", pfx: \"#\" }; assert_eq!(j.build(), \"#a:b\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f11_fmt_write_gv1",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "fn fmt_tag(prefix: &str, id: u32) -> String {\n"
                    "    let mut out = String::from(prefix);\n"
                    "    write!(&mut out, \"#{}\", id).unwrap();\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(fmt_tag(\"kf\", 15), \"kf#15\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::fmt::Write;\n"
                    "fn fmt_tag(prefix: &str, id: u32) -> String {\n"
                    "    let mut out = String::from(prefix);\n"
                    "    write!(&mut out, \"#{}\", id).unwrap();\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(fmt_tag(\"kf\", 15), \"kf#15\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f11_fmt_write_gv2",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "struct KvBuf { text: String }\n"
                    "impl KvBuf {\n"
                    "    fn put(&mut self, k: &str, v: u32) { writeln!(&mut self.text, \"{}:{}\", k, v).unwrap(); }\n"
                    "}\n"
                    "fn main() { let mut b = KvBuf { text: String::new() }; b.put(\"a\", 1); assert_eq!(b.text, \"a:1\\n\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::fmt::Write;\n"
                    "struct KvBuf { text: String }\n"
                    "impl KvBuf {\n"
                    "    fn put(&mut self, k: &str, v: u32) { writeln!(&mut self.text, \"{}:{}\", k, v).unwrap(); }\n"
                    "}\n"
                    "fn main() { let mut b = KvBuf { text: String::new() }; b.put(\"a\", 1); assert_eq!(b.text, \"a:1\\n\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f12_from_str_gv1",
                "family": "v15_from_str_import",
                "buggy": (
                    "fn parse_pair_sum(a: &str, b: &str) -> i32 {\n"
                    "    i32::from_str(a).unwrap() + i32::from_str(b).unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_pair_sum(\"12\", \"30\"), 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::str::FromStr;\n"
                    "fn parse_pair_sum(a: &str, b: &str) -> i32 {\n"
                    "    i32::from_str(a).unwrap() + i32::from_str(b).unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_pair_sum(\"12\", \"30\"), 42); }\n"
                ),
            },
            {
                "id": "v15_c3_f12_from_str_gv2",
                "family": "v15_from_str_import",
                "buggy": (
                    "struct PortRead { def: u16 }\n"
                    "impl PortRead {\n"
                    "    fn parse_port(&self, s: &str) -> u16 { u16::from_str(s).unwrap_or(self.def) }\n"
                    "}\n"
                    "fn main() { let p = PortRead { def: 80 }; assert_eq!(p.parse_port(\"8080\"), 8080); assert_eq!(p.parse_port(\"no\"), 80); }\n"
                ),
                "_oracle_gold": (
                    "use std::str::FromStr;\n"
                    "struct PortRead { def: u16 }\n"
                    "impl PortRead {\n"
                    "    fn parse_port(&self, s: &str) -> u16 { u16::from_str(s).unwrap_or(self.def) }\n"
                    "}\n"
                    "fn main() { let p = PortRead { def: 80 }; assert_eq!(p.parse_port(\"8080\"), 8080); assert_eq!(p.parse_port(\"no\"), 80); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v15_c3_f09_as_bytes_t1",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "mod ascii_mod {\n"
                    "    pub struct Cursor { buf: String, idx: usize }\n"
                    "    impl Cursor {\n"
                    "        pub fn new(s: &str) -> Self { Self { buf: s.to_string(), idx: 0 } }\n"
                    "        pub fn advance(&mut self, n: usize) { self.idx += n; }\n"
                    "        pub fn current(&self) -> u8 { self.buf[self.idx] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = ascii_mod::Cursor::new(\"kf15\"); c.advance(3); assert_eq!(c.current(), b'5'); }\n"
                ),
                "_oracle_gold": (
                    "mod ascii_mod {\n"
                    "    pub struct Cursor { buf: String, idx: usize }\n"
                    "    impl Cursor {\n"
                    "        pub fn new(s: &str) -> Self { Self { buf: s.to_string(), idx: 0 } }\n"
                    "        pub fn advance(&mut self, n: usize) { self.idx += n; }\n"
                    "        pub fn current(&self) -> u8 { self.buf.as_bytes()[self.idx] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = ascii_mod::Cursor::new(\"kf15\"); c.advance(3); assert_eq!(c.current(), b'5'); }\n"
                ),
            },
            {
                "id": "v15_c3_f09_as_bytes_t2",
                "family": "v15_str_as_bytes_index",
                "buggy": (
                    "struct Header { raw: String, offset: usize }\n"
                    "impl Header {\n"
                    "    fn tag_pair(&self) -> (u8, u8) { (self.raw[self.offset], self.raw[self.offset + 1]) }\n"
                    "    fn len(&self) -> usize { self.raw.len() }\n"
                    "}\n"
                    "fn main() { let h = Header { raw: String::from(\"abXY\"), offset: 2 }; assert_eq!(h.tag_pair(), (b'X', b'Y')); assert_eq!(h.len(), 4); }\n"
                ),
                "_oracle_gold": (
                    "struct Header { raw: String, offset: usize }\n"
                    "impl Header {\n"
                    "    fn tag_pair(&self) -> (u8, u8) { (self.raw.as_bytes()[self.offset], self.raw.as_bytes()[self.offset + 1]) }\n"
                    "    fn len(&self) -> usize { self.raw.len() }\n"
                    "}\n"
                    "fn main() { let h = Header { raw: String::from(\"abXY\"), offset: 2 }; assert_eq!(h.tag_pair(), (b'X', b'Y')); assert_eq!(h.len(), 4); }\n"
                ),
            },
            {
                "id": "v15_c3_f10_slice_join_t1",
                "family": "v15_slice_join_str",
                "buggy": (
                    "mod fmt_path {\n"
                    "    pub struct Breadcrumb { parts: Vec<String>, sep: &'static str }\n"
                    "    impl Breadcrumb {\n"
                    "        pub fn new(sep: &'static str) -> Self { Self { parts: Vec::new(), sep } }\n"
                    "        pub fn push(&mut self, seg: &str) { self.parts.push(seg.to_string()); }\n"
                    "        pub fn render(&self) -> String { self.parts.concat(self.sep) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = fmt_path::Breadcrumb::new(\"::\"); b.push(\"std\"); b.push(\"vec\"); assert_eq!(b.render(), \"std::vec\"); }\n"
                ),
                "_oracle_gold": (
                    "mod fmt_path {\n"
                    "    pub struct Breadcrumb { parts: Vec<String>, sep: &'static str }\n"
                    "    impl Breadcrumb {\n"
                    "        pub fn new(sep: &'static str) -> Self { Self { parts: Vec::new(), sep } }\n"
                    "        pub fn push(&mut self, seg: &str) { self.parts.push(seg.to_string()); }\n"
                    "        pub fn render(&self) -> String { self.parts.join(self.sep) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = fmt_path::Breadcrumb::new(\"::\"); b.push(\"std\"); b.push(\"vec\"); assert_eq!(b.render(), \"std::vec\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f10_slice_join_t2",
                "family": "v15_slice_join_str",
                "buggy": (
                    "struct CsvRow { cols: Vec<&'static str>, sep: &'static str }\n"
                    "impl CsvRow {\n"
                    "    fn add(&mut self, c: &'static str) { self.cols.push(c); }\n"
                    "    fn line(&self) -> String { self.cols.concat(self.sep) }\n"
                    "}\n"
                    "fn main() { let mut r = CsvRow { cols: Vec::new(), sep: \"|\" }; r.add(\"kf\"); r.add(\"15\"); assert_eq!(r.line(), \"kf|15\"); }\n"
                ),
                "_oracle_gold": (
                    "struct CsvRow { cols: Vec<&'static str>, sep: &'static str }\n"
                    "impl CsvRow {\n"
                    "    fn add(&mut self, c: &'static str) { self.cols.push(c); }\n"
                    "    fn line(&self) -> String { self.cols.join(self.sep) }\n"
                    "}\n"
                    "fn main() { let mut r = CsvRow { cols: Vec::new(), sep: \"|\" }; r.add(\"kf\"); r.add(\"15\"); assert_eq!(r.line(), \"kf|15\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f11_fmt_write_t1",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "mod log_fmt {\n"
                    "    pub struct Report { body: String }\n"
                    "    impl Report {\n"
                    "        pub fn new() -> Self { Self { body: String::new() } }\n"
                    "        pub fn add_metric(&mut self, name: &str, v: i32) { write!(&mut self.body, \"[{}={}]\", name, v).unwrap(); }\n"
                    "        pub fn text(&self) -> &str { &self.body }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = log_fmt::Report::new(); r.add_metric(\"a\", 3); r.add_metric(\"b\", 9); assert_eq!(r.text(), \"[a=3][b=9]\"); }\n"
                ),
                "_oracle_gold": (
                    "mod log_fmt {\n"
                    "    use std::fmt::Write;\n"
                    "    pub struct Report { body: String }\n"
                    "    impl Report {\n"
                    "        pub fn new() -> Self { Self { body: String::new() } }\n"
                    "        pub fn add_metric(&mut self, name: &str, v: i32) { write!(&mut self.body, \"[{}={}]\", name, v).unwrap(); }\n"
                    "        pub fn text(&self) -> &str { &self.body }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = log_fmt::Report::new(); r.add_metric(\"a\", 3); r.add_metric(\"b\", 9); assert_eq!(r.text(), \"[a=3][b=9]\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f11_fmt_write_t2",
                "family": "v15_fmt_write_import",
                "buggy": (
                    "struct HexDump { buf: String, sep: char }\n"
                    "impl HexDump {\n"
                    "    fn feed(&mut self, xs: &[u8]) {\n"
                    "        for (i, &b) in xs.iter().enumerate() {\n"
                    "            if i > 0 { self.buf.push(self.sep); }\n"
                    "            write!(&mut self.buf, \"{:02x}\", b).unwrap();\n"
                    "        }\n"
                    "    }\n"
                    "    fn as_str(&self) -> &str { &self.buf }\n"
                    "}\n"
                    "fn main() { let mut d = HexDump { buf: String::new(), sep: ':' }; d.feed(&[10, 255]); assert_eq!(d.as_str(), \"0a:ff\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::fmt::Write;\n"
                    "struct HexDump { buf: String, sep: char }\n"
                    "impl HexDump {\n"
                    "    fn feed(&mut self, xs: &[u8]) {\n"
                    "        for (i, &b) in xs.iter().enumerate() {\n"
                    "            if i > 0 { self.buf.push(self.sep); }\n"
                    "            write!(&mut self.buf, \"{:02x}\", b).unwrap();\n"
                    "        }\n"
                    "    }\n"
                    "    fn as_str(&self) -> &str { &self.buf }\n"
                    "}\n"
                    "fn main() { let mut d = HexDump { buf: String::new(), sep: ':' }; d.feed(&[10, 255]); assert_eq!(d.as_str(), \"0a:ff\"); }\n"
                ),
            },
            {
                "id": "v15_c3_f12_from_str_t1",
                "family": "v15_from_str_import",
                "buggy": (
                    "mod cfg_parse {\n"
                    "    pub struct Reader { bias: i32 }\n"
                    "    impl Reader {\n"
                    "        pub fn new(bias: i32) -> Self { Self { bias } }\n"
                    "        pub fn parse_i32(&self, raw: &str) -> i32 { i32::from_str(raw).unwrap_or(0) + self.bias }\n"
                    "        pub fn sum_strs(&self, xs: &[&str]) -> i32 { xs.iter().map(|s| self.parse_i32(s)).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = cfg_parse::Reader::new(2); assert_eq!(r.sum_strs(&[\"5\", \"10\"]), 19); }\n"
                ),
                "_oracle_gold": (
                    "mod cfg_parse {\n"
                    "    use std::str::FromStr;\n"
                    "    pub struct Reader { bias: i32 }\n"
                    "    impl Reader {\n"
                    "        pub fn new(bias: i32) -> Self { Self { bias } }\n"
                    "        pub fn parse_i32(&self, raw: &str) -> i32 { i32::from_str(raw).unwrap_or(0) + self.bias }\n"
                    "        pub fn sum_strs(&self, xs: &[&str]) -> i32 { xs.iter().map(|s| self.parse_i32(s)).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = cfg_parse::Reader::new(2); assert_eq!(r.sum_strs(&[\"5\", \"10\"]), 19); }\n"
                ),
            },
            {
                "id": "v15_c3_f12_from_str_t2",
                "family": "v15_from_str_import",
                "buggy": (
                    "struct BatchParse { mult: u32 }\n"
                    "impl BatchParse {\n"
                    "    fn eval(&self, s: &str) -> u32 { u32::from_str(s).unwrap_or(1) * self.mult }\n"
                    "    fn total(&self, xs: &[&str]) -> u32 { xs.iter().map(|s| self.eval(s)).sum() }\n"
                    "}\n"
                    "fn main() { let b = BatchParse { mult: 4 }; assert_eq!(b.total(&[\"3\", \"bad\", \"2\"]), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::str::FromStr;\n"
                    "struct BatchParse { mult: u32 }\n"
                    "impl BatchParse {\n"
                    "    fn eval(&self, s: &str) -> u32 { u32::from_str(s).unwrap_or(1) * self.mult }\n"
                    "    fn total(&self, xs: &[&str]) -> u32 { xs.iter().map(|s| self.eval(s)).sum() }\n"
                    "}\n"
                    "fn main() { let b = BatchParse { mult: 4 }; assert_eq!(b.total(&[\"3\", \"bad\", \"2\"]), 24); }\n"
                ),
            },
        ],
    },
}
