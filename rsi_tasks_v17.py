"""Hardened Multi-Input, Generic-Non-Clone, Edge-Case, Hard-Cycle-5 RSI v17 Benchmark (`rsi_tasks_v17.py`).

Built strictly AFTER `rust_doc_tool.py` (sibling-method boost reverted) and the two-stage architectural sandbox
(`14/14` exploits blocked) were frozen & committed at `c13e5b4`.

Honest Benchmark Disclosure:
  - `162 / 162` pairwise-unique normalized AST skeletons with `0 / 1306` skeleton overlap against ALL `1,306` prior tasks
    in `V8..V16` (programmatically verified!).
  - Deliberately re-tests canonical Rust stdlib mechanisms under **hardened anti-shortcut specifications** (generic `<T>`
    with NO `Clone` bound on `swap`, `resize_with`, `Rc::try_unwrap`; odd-length slices on `chunks_mut`; multi-input
    assertions across EVERY task; genuinely hard Cycle 5; length-matched struct/impl `OOD_UNTRAINED`).
  - `16` multi-diagnostic `COMPOSITIONAL_2BUG_16` across ALL `10` cycle pairs (`C1+C2..C4+C5`), every single one verified
    to emit `>= 2` simultaneous `rustc` errors AND multi-input / anti-shortcut assertions!
"""
from __future__ import annotations

import re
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
from rsi_tasks_structural_ood import normalize_rust_skeleton, verify_zero_skeleton_overlap
from rsi_tasks_structural_ood_v7 import extract_v7_type_markers
from rsi_tasks_v8 import RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5, RAW_V8_OOD_UNTRAINED
from rsi_tasks_v9 import (
    RAW_V9_CYCLES_1_TO_3,
    RAW_V9_CYCLES_4_TO_5,
    RAW_V9_OOD_UNTRAINED,
    load_verified_v9_kl_calib,
)
from rsi_tasks_v10 import RAW_V10_COMPOSITIONAL_2BUG, RAW_V10_CYCLES_4_TO_5, RAW_V10_OOD_UNTRAINED
from rsi_tasks_v10_cycles123 import RAW_V10_CYCLES_1_TO_3
from rsi_tasks_v11 import RAW_V11_COMPOSITIONAL_2BUG, RAW_V11_CYCLES_4_TO_5, RAW_V11_OOD_UNTRAINED
from rsi_tasks_v11_cycles123 import RAW_V11_CYCLES_1_TO_3
from rsi_tasks_v12 import RAW_V12_COMPOSITIONAL_2BUG, RAW_V12_CYCLES_4_TO_5, RAW_V12_OOD_UNTRAINED
from rsi_tasks_v12_cycles123 import RAW_V12_CYCLES_1_TO_3
from rsi_tasks_v13 import RAW_V13_COMPOSITIONAL_2BUG, RAW_V13_CYCLES_4_TO_5, RAW_V13_OOD_UNTRAINED
from rsi_tasks_v13_cycles123 import RAW_V13_CYCLES_1_TO_3
from rsi_tasks_v14 import RAW_V14_COMPOSITIONAL_2BUG, RAW_V14_CYCLES_4_TO_5, RAW_V14_OOD_UNTRAINED
from rsi_tasks_v14_cycles123 import RAW_V14_CYCLES_1_TO_3
from rsi_tasks_v15 import RAW_V15_COMPOSITIONAL_2BUG_16, RAW_V15_CYCLES_4_TO_5, RAW_V15_OOD_UNTRAINED
from rsi_tasks_v15_cycles123 import RAW_V15_CYCLES_1_TO_3
from rsi_tasks_v16 import RAW_V16_COMPOSITIONAL_2BUG_16, RAW_V16_CYCLES_4_TO_5, RAW_V16_OOD_UNTRAINED
from rsi_tasks_v16_cycles123 import RAW_V16_CYCLES_1_TO_3
from rsi_tasks_v17_cycles123 import RAW_V17_CYCLES_1_TO_3

RAW_V17_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict]]] = {
    # =========================================================================
    # CYCLE 4: Generic Non-Clone resize_with, dedup_by_key, sort_by & VecDeque::make_contiguous
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: v17_vec_resize_with_generic (generic <T>, NO Clone bound!) ---
            {
                "id": "v17_c4_f13_resize_gen_d1",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "fn grow_with<T, F: FnMut() -> T>(xs: &mut Vec<T>, n: usize, mut f: F) {\n"
                    "    xs.resize(n, f());\n"
                    "}\n"
                    "fn main() { struct Slot(i32); let mut v = vec![Slot(5)]; grow_with(&mut v, 3, || Slot(1)); assert_eq!(v.len(), 3); assert_eq!(v[2].0, 1); grow_with(&mut v, 5, || Slot(9)); assert_eq!(v[4].0, 9); }\n"
                ),
                "_oracle_gold": (
                    "fn grow_with<T, F: FnMut() -> T>(xs: &mut Vec<T>, n: usize, f: F) {\n"
                    "    xs.resize_with(n, f);\n"
                    "}\n"
                    "fn main() { struct Slot(i32); let mut v = vec![Slot(5)]; grow_with(&mut v, 3, || Slot(1)); assert_eq!(v.len(), 3); assert_eq!(v[2].0, 1); grow_with(&mut v, 5, || Slot(9)); assert_eq!(v[4].0, 9); }\n"
                ),
            },
            {
                "id": "v17_c4_f13_resize_gen_d2",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "struct Pool<T> { items: Vec<T> }\n"
                    "impl<T> Pool<T> {\n"
                    "    fn ensure_cap<F: FnMut() -> T>(&mut self, cap: usize, mut mk: F) {\n"
                    "        self.items.resize(cap, mk());\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Node(u32); let mut p = Pool { items: Vec::new() }; p.ensure_cap(3, || Node(2)); assert_eq!(p.items.len(), 3); assert_eq!(p.items[2].0, 2); p.ensure_cap(4, || Node(7)); assert_eq!(p.items[3].0, 7); }\n"
                ),
                "_oracle_gold": (
                    "struct Pool<T> { items: Vec<T> }\n"
                    "impl<T> Pool<T> {\n"
                    "    fn ensure_cap<F: FnMut() -> T>(&mut self, cap: usize, mk: F) {\n"
                    "        self.items.resize_with(cap, mk);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Node(u32); let mut p = Pool { items: Vec::new() }; p.ensure_cap(3, || Node(2)); assert_eq!(p.items.len(), 3); assert_eq!(p.items[2].0, 2); p.ensure_cap(4, || Node(7)); assert_eq!(p.items[3].0, 7); }\n"
                ),
            },
            {
                "id": "v17_c4_f13_resize_gen_d3",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "fn pad_default<T: Default>(xs: &mut Vec<T>, target: usize) -> usize {\n"
                    "    xs.resize(target, T::default());\n"
                    "    xs.len()\n"
                    "}\n"
                    "fn main() { #[derive(Default)] struct Cell(u8); let mut v = vec![Cell(4)]; assert_eq!(pad_default(&mut v, 3), 3); assert_eq!(v[2].0, 0); assert_eq!(pad_default(&mut v, 5), 5); }\n"
                ),
                "_oracle_gold": (
                    "fn pad_default<T: Default>(xs: &mut Vec<T>, target: usize) -> usize {\n"
                    "    xs.resize_with(target, T::default);\n"
                    "    xs.len()\n"
                    "}\n"
                    "fn main() { #[derive(Default)] struct Cell(u8); let mut v = vec![Cell(4)]; assert_eq!(pad_default(&mut v, 3), 3); assert_eq!(v[2].0, 0); assert_eq!(pad_default(&mut v, 5), 5); }\n"
                ),
            },
            # --- Family 4.2: v17_vec_dedup_by_key_multi ---
            {
                "id": "v17_c4_f14_dedup_key_d1",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "struct Evt { kind: u32, val: i32 }\n"
                    "fn squash_evts(evts: &mut Vec<Evt>) -> (usize, i32) {\n"
                    "    evts.dedup(|e| e.kind);\n"
                    "    (evts.len(), evts.iter().map(|e| e.val).sum())\n"
                    "}\n"
                    "fn main() { let mut a = vec![Evt { kind: 1, val: 5 }, Evt { kind: 1, val: 9 }, Evt { kind: 2, val: 3 }]; assert_eq!(squash_evts(&mut a), (2, 8)); let mut b = vec![Evt { kind: 4, val: 1 }, Evt { kind: 5, val: 2 }, Evt { kind: 5, val: 3 }]; assert_eq!(squash_evts(&mut b), (2, 3)); }\n"
                ),
                "_oracle_gold": (
                    "struct Evt { kind: u32, val: i32 }\n"
                    "fn squash_evts(evts: &mut Vec<Evt>) -> (usize, i32) {\n"
                    "    evts.dedup_by_key(|e| e.kind);\n"
                    "    (evts.len(), evts.iter().map(|e| e.val).sum())\n"
                    "}\n"
                    "fn main() { let mut a = vec![Evt { kind: 1, val: 5 }, Evt { kind: 1, val: 9 }, Evt { kind: 2, val: 3 }]; assert_eq!(squash_evts(&mut a), (2, 8)); let mut b = vec![Evt { kind: 4, val: 1 }, Evt { kind: 5, val: 2 }, Evt { kind: 5, val: 3 }]; assert_eq!(squash_evts(&mut b), (2, 3)); }\n"
                ),
            },
            {
                "id": "v17_c4_f14_dedup_key_d2",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "fn dedup_buckets(nums: &mut Vec<i32>, div: i32) {\n"
                    "    nums.dedup(|x| *x / div);\n"
                    "}\n"
                    "fn main() { let mut a = vec![11, 14, 22, 29, 31]; dedup_buckets(&mut a, 10); assert_eq!(a, vec![11, 22, 31]); let mut b = vec![5, 7, 10, 14]; dedup_buckets(&mut b, 5); assert_eq!(b, vec![5, 10]); }\n"
                ),
                "_oracle_gold": (
                    "fn dedup_buckets(nums: &mut Vec<i32>, div: i32) {\n"
                    "    nums.dedup_by_key(|x| *x / div);\n"
                    "}\n"
                    "fn main() { let mut a = vec![11, 14, 22, 29, 31]; dedup_buckets(&mut a, 10); assert_eq!(a, vec![11, 22, 31]); let mut b = vec![5, 7, 10, 14]; dedup_buckets(&mut b, 5); assert_eq!(b, vec![5, 10]); }\n"
                ),
            },
            {
                "id": "v17_c4_f14_dedup_key_d3",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "struct RowBuf { rows: Vec<(u8, &'static str)>, removed: usize }\n"
                    "impl RowBuf {\n"
                    "    fn compact(&mut self) -> usize {\n"
                    "        let before = self.rows.len();\n"
                    "        self.rows.dedup(|r| r.0);\n"
                    "        self.removed += before - self.rows.len();\n"
                    "        self.rows.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m1 = RowBuf { rows: vec![(1, \"a\"), (1, \"b\"), (2, \"c\")], removed: 0 }; assert_eq!(m1.compact(), 2); assert_eq!(m1.removed, 1); let mut m2 = RowBuf { rows: vec![(9, \"x\"), (9, \"y\"), (9, \"z\")], removed: 0 }; assert_eq!(m2.compact(), 1); assert_eq!(m2.removed, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct RowBuf { rows: Vec<(u8, &'static str)>, removed: usize }\n"
                    "impl RowBuf {\n"
                    "    fn compact(&mut self) -> usize {\n"
                    "        let before = self.rows.len();\n"
                    "        self.rows.dedup_by_key(|r| r.0);\n"
                    "        self.removed += before - self.rows.len();\n"
                    "        self.rows.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m1 = RowBuf { rows: vec![(1, \"a\"), (1, \"b\"), (2, \"c\")], removed: 0 }; assert_eq!(m1.compact(), 2); assert_eq!(m1.removed, 1); let mut m2 = RowBuf { rows: vec![(9, \"x\"), (9, \"y\"), (9, \"z\")], removed: 0 }; assert_eq!(m2.compact(), 1); assert_eq!(m2.removed, 2); }\n"
                ),
            },
            # --- Family 4.3: v17_slice_sort_by_cmp_multi ---
            {
                "id": "v17_c4_f15_sort_by_d1",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "fn sort_desc_vals(xs: &mut [i32]) -> (i32, i32) {\n"
                    "    xs.sort(|a, b| b.cmp(a));\n"
                    "    (xs[0], xs[xs.len() - 1])\n"
                    "}\n"
                    "fn main() { let mut a = [3, 9, -2, 5]; assert_eq!(sort_desc_vals(&mut a), (9, -2)); let mut b = [i32::MIN, 0, 7]; assert_eq!(sort_desc_vals(&mut b), (7, i32::MIN)); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_desc_vals(xs: &mut [i32]) -> (i32, i32) {\n"
                    "    xs.sort_by(|a, b| b.cmp(a));\n"
                    "    (xs[0], xs[xs.len() - 1])\n"
                    "}\n"
                    "fn main() { let mut a = [3, 9, -2, 5]; assert_eq!(sort_desc_vals(&mut a), (9, -2)); let mut b = [i32::MIN, 0, 7]; assert_eq!(sort_desc_vals(&mut b), (7, i32::MIN)); }\n"
                ),
            },
            {
                "id": "v17_c4_f15_sort_by_d2",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "struct Board { rows: Vec<(&'static str, i32)> }\n"
                    "impl Board {\n"
                    "    fn rank_desc(&mut self) -> &'static str {\n"
                    "        self.rows.sort(|a, b| b.1.cmp(&a.1));\n"
                    "        self.rows[0].0\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b1 = Board { rows: vec![(\"a\", 5), (\"b\", 12), (\"c\", 8)] }; assert_eq!(b1.rank_desc(), \"b\"); let mut b2 = Board { rows: vec![(\"x\", -5), (\"y\", -1)] }; assert_eq!(b2.rank_desc(), \"y\"); }\n"
                ),
                "_oracle_gold": (
                    "struct Board { rows: Vec<(&'static str, i32)> }\n"
                    "impl Board {\n"
                    "    fn rank_desc(&mut self) -> &'static str {\n"
                    "        self.rows.sort_by(|a, b| b.1.cmp(&a.1));\n"
                    "        self.rows[0].0\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b1 = Board { rows: vec![(\"a\", 5), (\"b\", 12), (\"c\", 8)] }; assert_eq!(b1.rank_desc(), \"b\"); let mut b2 = Board { rows: vec![(\"x\", -5), (\"y\", -1)] }; assert_eq!(b2.rank_desc(), \"y\"); }\n"
                ),
            },
            {
                "id": "v17_c4_f15_sort_by_d3",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "fn sort_len_asc<'a>(words: &mut [&'a str]) -> &'a str {\n"
                    "    words.sort(|x, y| x.len().cmp(&y.len()));\n"
                    "    words[0]\n"
                    "}\n"
                    "fn main() { let mut a = [\"rust\", \"a\", \"go\"]; assert_eq!(sort_len_asc(&mut a), \"a\"); assert_eq!(a, [\"a\", \"go\", \"rust\"]); let mut b = [\"hello\", \"hi\"]; assert_eq!(sort_len_asc(&mut b), \"hi\"); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_len_asc<'a>(words: &mut [&'a str]) -> &'a str {\n"
                    "    words.sort_by(|x, y| x.len().cmp(&y.len()));\n"
                    "    words[0]\n"
                    "}\n"
                    "fn main() { let mut a = [\"rust\", \"a\", \"go\"]; assert_eq!(sort_len_asc(&mut a), \"a\"); assert_eq!(a, [\"a\", \"go\", \"rust\"]); let mut b = [\"hello\", \"hi\"]; assert_eq!(sort_len_asc(&mut b), \"hi\"); }\n"
                ),
            },
            # --- Family 4.4: v17_vecdeque_make_contiguous_multi ---
            {
                "id": "v17_c4_f16_deque_contig_d1",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "fn sorted_slice(q: &mut VecDeque<i32>) -> &[i32] {\n"
                    "    let s: &mut [i32] = q;\n"
                    "    s.sort();\n"
                    "    s\n"
                    "}\n"
                    "fn main() { let mut d1 = VecDeque::from([4, 1]); d1.push_front(9); assert_eq!(sorted_slice(&mut d1), &[1, 4, 9]); let mut d2 = VecDeque::from([7, 2]); d2.push_front(5); assert_eq!(sorted_slice(&mut d2), &[2, 5, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "fn sorted_slice(q: &mut VecDeque<i32>) -> &[i32] {\n"
                    "    let s: &mut [i32] = q.make_contiguous();\n"
                    "    s.sort();\n"
                    "    s\n"
                    "}\n"
                    "fn main() { let mut d1 = VecDeque::from([4, 1]); d1.push_front(9); assert_eq!(sorted_slice(&mut d1), &[1, 4, 9]); let mut d2 = VecDeque::from([7, 2]); d2.push_front(5); assert_eq!(sorted_slice(&mut d2), &[2, 5, 7]); }\n"
                ),
            },
            {
                "id": "v17_c4_f16_deque_contig_d2",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "struct RingBuf { q: VecDeque<i32> }\n"
                    "impl RingBuf {\n"
                    "    fn as_slice_mut(&mut self) -> &mut [i32] { &mut self.q }\n"
                    "}\n"
                    "fn main() { let mut r = RingBuf { q: VecDeque::from([2, 3]) }; r.q.push_front(1); assert_eq!(r.as_slice_mut(), &mut [1, 2, 3]); r.q.push_front(0); assert_eq!(r.as_slice_mut(), &mut [0, 1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "struct RingBuf { q: VecDeque<i32> }\n"
                    "impl RingBuf {\n"
                    "    fn as_slice_mut(&mut self) -> &mut [i32] { self.q.make_contiguous() }\n"
                    "}\n"
                    "fn main() { let mut r = RingBuf { q: VecDeque::from([2, 3]) }; r.q.push_front(1); assert_eq!(r.as_slice_mut(), &mut [1, 2, 3]); r.q.push_front(0); assert_eq!(r.as_slice_mut(), &mut [0, 1, 2, 3]); }\n"
                ),
            },
            {
                "id": "v17_c4_f16_deque_contig_d3",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "fn reverse_deque(q: &mut VecDeque<u8>) -> Vec<u8> {\n"
                    "    let s: &mut [u8] = &mut *q;\n"
                    "    s.reverse();\n"
                    "    s.to_vec()\n"
                    "}\n"
                    "fn main() { let mut a = VecDeque::from([2, 3]); a.push_front(1); assert_eq!(reverse_deque(&mut a), vec![3, 2, 1]); let mut b = VecDeque::from([8, 9]); b.push_front(7); assert_eq!(reverse_deque(&mut b), vec![9, 8, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "fn reverse_deque(q: &mut VecDeque<u8>) -> Vec<u8> {\n"
                    "    let s: &mut [u8] = q.make_contiguous();\n"
                    "    s.reverse();\n"
                    "    s.to_vec()\n"
                    "}\n"
                    "fn main() { let mut a = VecDeque::from([2, 3]); a.push_front(1); assert_eq!(reverse_deque(&mut a), vec![3, 2, 1]); let mut b = VecDeque::from([8, 9]); b.push_front(7); assert_eq!(reverse_deque(&mut b), vec![9, 8, 7]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v17_c4_f13_resize_gen_gv1",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "struct Slab<T> { nodes: Vec<T>, grows: usize }\n"
                    "impl<T> Slab<T> {\n"
                    "    fn expand<F: FnMut() -> T>(&mut self, n: usize, mut gen: F) -> usize {\n"
                    "        self.nodes.resize(n, gen());\n"
                    "        self.grows += 1;\n"
                    "        self.nodes.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Item(i32); let mut s = Slab { nodes: vec![Item(9)], grows: 0 }; assert_eq!(s.expand(3, || Item(4)), 3); assert_eq!(s.nodes[2].0, 4); assert_eq!(s.expand(5, || Item(8)), 5); assert_eq!(s.grows, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Slab<T> { nodes: Vec<T>, grows: usize }\n"
                    "impl<T> Slab<T> {\n"
                    "    fn expand<F: FnMut() -> T>(&mut self, n: usize, gen: F) -> usize {\n"
                    "        self.nodes.resize_with(n, gen);\n"
                    "        self.grows += 1;\n"
                    "        self.nodes.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Item(i32); let mut s = Slab { nodes: vec![Item(9)], grows: 0 }; assert_eq!(s.expand(3, || Item(4)), 3); assert_eq!(s.nodes[2].0, 4); assert_eq!(s.expand(5, || Item(8)), 5); assert_eq!(s.grows, 2); }\n"
                ),
            },
            {
                "id": "v17_c4_f13_resize_gen_gv2",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "fn fill_vec<T, F: FnMut() -> T>(bs: &mut Vec<T>, count: usize, mut init: F) -> usize {\n"
                    "    bs.resize(count, init());\n"
                    "    bs.len()\n"
                    "}\n"
                    "fn main() { struct Boxed(u16); let mut b = Vec::new(); assert_eq!(fill_vec(&mut b, 4, || Boxed(3)), 4); assert_eq!(b[3].0, 3); assert_eq!(fill_vec(&mut b, 6, || Boxed(7)), 6); assert_eq!(b[5].0, 7); }\n"
                ),
                "_oracle_gold": (
                    "fn fill_vec<T, F: FnMut() -> T>(bs: &mut Vec<T>, count: usize, init: F) -> usize {\n"
                    "    bs.resize_with(count, init);\n"
                    "    bs.len()\n"
                    "}\n"
                    "fn main() { struct Boxed(u16); let mut b = Vec::new(); assert_eq!(fill_vec(&mut b, 4, || Boxed(3)), 4); assert_eq!(b[3].0, 3); assert_eq!(fill_vec(&mut b, 6, || Boxed(7)), 6); assert_eq!(b[5].0, 7); }\n"
                ),
            },
            {
                "id": "v17_c4_f14_dedup_key_gv1",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "struct Rec { grp: u16, score: i32 }\n"
                    "struct Grid { rows: Vec<Rec>, bonus: i32 }\n"
                    "impl Grid {\n"
                    "    fn sum_unique(&mut self) -> i32 {\n"
                    "        self.rows.dedup(|r| r.grp);\n"
                    "        self.bonus + self.rows.iter().map(|r| r.score).sum::<i32>()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g1 = Grid { rows: vec![Rec { grp: 2, score: 10 }, Rec { grp: 2, score: 99 }, Rec { grp: 5, score: 4 }], bonus: 1 }; assert_eq!(g1.sum_unique(), 15); let mut g2 = Grid { rows: vec![Rec { grp: 1, score: 3 }, Rec { grp: 1, score: 8 }], bonus: 2 }; assert_eq!(g2.sum_unique(), 5); }\n"
                ),
                "_oracle_gold": (
                    "struct Rec { grp: u16, score: i32 }\n"
                    "struct Grid { rows: Vec<Rec>, bonus: i32 }\n"
                    "impl Grid {\n"
                    "    fn sum_unique(&mut self) -> i32 {\n"
                    "        self.rows.dedup_by_key(|r| r.grp);\n"
                    "        self.bonus + self.rows.iter().map(|r| r.score).sum::<i32>()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g1 = Grid { rows: vec![Rec { grp: 2, score: 10 }, Rec { grp: 2, score: 99 }, Rec { grp: 5, score: 4 }], bonus: 1 }; assert_eq!(g1.sum_unique(), 15); let mut g2 = Grid { rows: vec![Rec { grp: 1, score: 3 }, Rec { grp: 1, score: 8 }], bonus: 2 }; assert_eq!(g2.sum_unique(), 5); }\n"
                ),
            },
            {
                "id": "v17_c4_f14_dedup_key_gv2",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "fn dedup_word_len(words: &mut Vec<&'static str>) -> (usize, usize) {\n"
                    "    let orig = words.len();\n"
                    "    words.dedup(|w| w.len());\n"
                    "    (orig, words.len())\n"
                    "}\n"
                    "fn main() { let mut a = vec![\"aa\", \"bb\", \"ccc\", \"dd\"]; assert_eq!(dedup_word_len(&mut a), (4, 3)); let mut b = vec![\"x\", \"y\", \"z\"]; assert_eq!(dedup_word_len(&mut b), (3, 1)); }\n"
                ),
                "_oracle_gold": (
                    "fn dedup_word_len(words: &mut Vec<&'static str>) -> (usize, usize) {\n"
                    "    let orig = words.len();\n"
                    "    words.dedup_by_key(|w| w.len());\n"
                    "    (orig, words.len())\n"
                    "}\n"
                    "fn main() { let mut a = vec![\"aa\", \"bb\", \"ccc\", \"dd\"]; assert_eq!(dedup_word_len(&mut a), (4, 3)); let mut b = vec![\"x\", \"y\", \"z\"]; assert_eq!(dedup_word_len(&mut b), (3, 1)); }\n"
                ),
            },
            {
                "id": "v17_c4_f15_sort_by_gv1",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "struct Job { prio: u32 }\n"
                    "struct Sched { jobs: Vec<Job> }\n"
                    "impl Sched {\n"
                    "    fn top_two(&mut self) -> (u32, u32) {\n"
                    "        self.jobs.sort(|a, b| b.prio.cmp(&a.prio));\n"
                    "        (self.jobs[0].prio, self.jobs[1].prio)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s1 = Sched { jobs: vec![Job { prio: 2 }, Job { prio: 9 }, Job { prio: 4 }] }; assert_eq!(s1.top_two(), (9, 4)); let mut s2 = Sched { jobs: vec![Job { prio: 1 }, Job { prio: 15 }] }; assert_eq!(s2.top_two(), (15, 1)); }\n"
                ),
                "_oracle_gold": (
                    "struct Job { prio: u32 }\n"
                    "struct Sched { jobs: Vec<Job> }\n"
                    "impl Sched {\n"
                    "    fn top_two(&mut self) -> (u32, u32) {\n"
                    "        self.jobs.sort_by(|a, b| b.prio.cmp(&a.prio));\n"
                    "        (self.jobs[0].prio, self.jobs[1].prio)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s1 = Sched { jobs: vec![Job { prio: 2 }, Job { prio: 9 }, Job { prio: 4 }] }; assert_eq!(s1.top_two(), (9, 4)); let mut s2 = Sched { jobs: vec![Job { prio: 1 }, Job { prio: 15 }] }; assert_eq!(s2.top_two(), (15, 1)); }\n"
                ),
            },
            {
                "id": "v17_c4_f15_sort_by_gv2",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "fn sort_abs_asc(nums: &mut [i32]) -> i32 {\n"
                    "    nums.sort(|a, b| a.abs().cmp(&b.abs()));\n"
                    "    nums[0]\n"
                    "}\n"
                    "fn main() { let mut a = [-7, 2, -4, 1]; assert_eq!(sort_abs_asc(&mut a), 1); assert_eq!(a, [1, 2, -4, -7]); let mut b = [-10, 3, -1]; assert_eq!(sort_abs_asc(&mut b), -1); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_abs_asc(nums: &mut [i32]) -> i32 {\n"
                    "    nums.sort_by(|a, b| a.abs().cmp(&b.abs()));\n"
                    "    nums[0]\n"
                    "}\n"
                    "fn main() { let mut a = [-7, 2, -4, 1]; assert_eq!(sort_abs_asc(&mut a), 1); assert_eq!(a, [1, 2, -4, -7]); let mut b = [-10, 3, -1]; assert_eq!(sort_abs_asc(&mut b), -1); }\n"
                ),
            },
            {
                "id": "v17_c4_f16_deque_contig_gv1",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "struct WindowQ { buf: VecDeque<i32> }\n"
                    "impl WindowQ {\n"
                    "    fn sort_and_head(&mut self) -> i32 {\n"
                    "        let s: &mut [i32] = &mut self.buf;\n"
                    "        s.sort();\n"
                    "        s[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = WindowQ { buf: VecDeque::from([8, 3]) }; w.buf.push_front(5); assert_eq!(w.sort_and_head(), 3); w.buf.push_front(1); assert_eq!(w.sort_and_head(), 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "struct WindowQ { buf: VecDeque<i32> }\n"
                    "impl WindowQ {\n"
                    "    fn sort_and_head(&mut self) -> i32 {\n"
                    "        let s: &mut [i32] = self.buf.make_contiguous();\n"
                    "        s.sort();\n"
                    "        s[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = WindowQ { buf: VecDeque::from([8, 3]) }; w.buf.push_front(5); assert_eq!(w.sort_and_head(), 3); w.buf.push_front(1); assert_eq!(w.sort_and_head(), 1); }\n"
                ),
            },
            {
                "id": "v17_c4_f16_deque_contig_gv2",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "fn find_bin(q: &mut VecDeque<i32>, target: i32) -> Option<usize> {\n"
                    "    let s: &mut [i32] = q;\n"
                    "    s.binary_search(&target).ok()\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([4, 7]); q.push_front(1); assert_eq!(find_bin(&mut q, 4), Some(1)); assert_eq!(find_bin(&mut q, 9), None); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "fn find_bin(q: &mut VecDeque<i32>, target: i32) -> Option<usize> {\n"
                    "    let s: &mut [i32] = q.make_contiguous();\n"
                    "    s.binary_search(&target).ok()\n"
                    "}\n"
                    "fn main() { let mut q = VecDeque::from([4, 7]); q.push_front(1); assert_eq!(find_bin(&mut q, 4), Some(1)); assert_eq!(find_bin(&mut q, 9), None); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v17_c4_f13_resize_gen_t1",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "mod arena_mod {\n"
                    "    pub struct Arena<T> { cells: Vec<T> }\n"
                    "    impl<T> Arena<T> {\n"
                    "        pub fn new() -> Self { Self { cells: Vec::new() } }\n"
                    "        pub fn grow<F: FnMut() -> T>(&mut self, n: usize, mut f: F) { self.cells.resize(n, f()); }\n"
                    "        pub fn len(&self) -> usize { self.cells.len() }\n"
                    "        pub fn at(&self, i: usize) -> &T { &self.cells[i] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Cell(i32); let mut a = arena_mod::Arena::new(); a.grow(3, || Cell(2)); assert_eq!(a.len(), 3); assert_eq!(a.at(2).0, 2); a.grow(5, || Cell(6)); assert_eq!(a.at(4).0, 6); }\n"
                ),
                "_oracle_gold": (
                    "mod arena_mod {\n"
                    "    pub struct Arena<T> { cells: Vec<T> }\n"
                    "    impl<T> Arena<T> {\n"
                    "        pub fn new() -> Self { Self { cells: Vec::new() } }\n"
                    "        pub fn grow<F: FnMut() -> T>(&mut self, n: usize, f: F) { self.cells.resize_with(n, f); }\n"
                    "        pub fn len(&self) -> usize { self.cells.len() }\n"
                    "        pub fn at(&self, i: usize) -> &T { &self.cells[i] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Cell(i32); let mut a = arena_mod::Arena::new(); a.grow(3, || Cell(2)); assert_eq!(a.len(), 3); assert_eq!(a.at(2).0, 2); a.grow(5, || Cell(6)); assert_eq!(a.at(4).0, 6); }\n"
                ),
            },
            {
                "id": "v17_c4_f13_resize_gen_t2",
                "family": "v17_vec_resize_with_generic",
                "buggy": (
                    "struct LaneBuf<T> { lanes: Vec<T> }\n"
                    "impl<T> LaneBuf<T> {\n"
                    "    fn reserve_with<F: FnMut() -> T>(&mut self, k: usize, mut mk: F) -> usize {\n"
                    "        self.lanes.resize(k, mk());\n"
                    "        self.lanes.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Lane(u32); let mut b = LaneBuf { lanes: Vec::new() }; assert_eq!(b.reserve_with(3, || Lane(5)), 3); assert_eq!(b.lanes[2].0, 5); assert_eq!(b.reserve_with(4, || Lane(8)), 4); assert_eq!(b.lanes[3].0, 8); }\n"
                ),
                "_oracle_gold": (
                    "struct LaneBuf<T> { lanes: Vec<T> }\n"
                    "impl<T> LaneBuf<T> {\n"
                    "    fn reserve_with<F: FnMut() -> T>(&mut self, k: usize, mk: F) -> usize {\n"
                    "        self.lanes.resize_with(k, mk);\n"
                    "        self.lanes.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Lane(u32); let mut b = LaneBuf { lanes: Vec::new() }; assert_eq!(b.reserve_with(3, || Lane(5)), 3); assert_eq!(b.lanes[2].0, 5); assert_eq!(b.reserve_with(4, || Lane(8)), 4); assert_eq!(b.lanes[3].0, 8); }\n"
                ),
            },
            {
                "id": "v17_c4_f14_dedup_key_t1",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "mod log_dedup {\n"
                    "    pub struct Row { pub tag: u8, pub val: i32 }\n"
                    "    pub struct Log { xs: Vec<Row> }\n"
                    "    impl Log {\n"
                    "        pub fn new(xs: Vec<Row>) -> Self { Self { xs } }\n"
                    "        pub fn squash(&mut self) -> (usize, i32) { self.xs.dedup(|e| e.tag); (self.xs.len(), self.xs.iter().map(|e| e.val).sum()) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l1 = log_dedup::Log::new(vec![log_dedup::Row { tag: 3, val: 1 }, log_dedup::Row { tag: 3, val: 2 }, log_dedup::Row { tag: 4, val: 9 }]); assert_eq!(l1.squash(), (2, 10)); let mut l2 = log_dedup::Log::new(vec![log_dedup::Row { tag: 1, val: 5 }, log_dedup::Row { tag: 1, val: 2 }]); assert_eq!(l2.squash(), (1, 5)); }\n"
                ),
                "_oracle_gold": (
                    "mod log_dedup {\n"
                    "    pub struct Row { pub tag: u8, pub val: i32 }\n"
                    "    pub struct Log { xs: Vec<Row> }\n"
                    "    impl Log {\n"
                    "        pub fn new(xs: Vec<Row>) -> Self { Self { xs } }\n"
                    "        pub fn squash(&mut self) -> (usize, i32) { self.xs.dedup_by_key(|e| e.tag); (self.xs.len(), self.xs.iter().map(|e| e.val).sum()) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l1 = log_dedup::Log::new(vec![log_dedup::Row { tag: 3, val: 1 }, log_dedup::Row { tag: 3, val: 2 }, log_dedup::Row { tag: 4, val: 9 }]); assert_eq!(l1.squash(), (2, 10)); let mut l2 = log_dedup::Log::new(vec![log_dedup::Row { tag: 1, val: 5 }, log_dedup::Row { tag: 1, val: 2 }]); assert_eq!(l2.squash(), (1, 5)); }\n"
                ),
            },
            {
                "id": "v17_c4_f14_dedup_key_t2",
                "family": "v17_vec_dedup_by_key_multi",
                "buggy": (
                    "struct BinCollapse { vals: Vec<i32>, div: i32 }\n"
                    "impl BinCollapse {\n"
                    "    fn reduce(&mut self) -> (Vec<i32>, usize) {\n"
                    "        let d = self.div;\n"
                    "        self.vals.dedup(|v| *v / d);\n"
                    "        (self.vals.clone(), self.vals.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b1 = BinCollapse { vals: vec![10, 12, 21, 24, 30], div: 10 }; assert_eq!(b1.reduce(), (vec![10, 21, 30], 3)); let mut b2 = BinCollapse { vals: vec![4, 5, 8, 9], div: 4 }; assert_eq!(b2.reduce(), (vec![4, 8], 2)); }\n"
                ),
                "_oracle_gold": (
                    "struct BinCollapse { vals: Vec<i32>, div: i32 }\n"
                    "impl BinCollapse {\n"
                    "    fn reduce(&mut self) -> (Vec<i32>, usize) {\n"
                    "        let d = self.div;\n"
                    "        self.vals.dedup_by_key(|v| *v / d);\n"
                    "        (self.vals.clone(), self.vals.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b1 = BinCollapse { vals: vec![10, 12, 21, 24, 30], div: 10 }; assert_eq!(b1.reduce(), (vec![10, 21, 30], 3)); let mut b2 = BinCollapse { vals: vec![4, 5, 8, 9], div: 4 }; assert_eq!(b2.reduce(), (vec![4, 8], 2)); }\n"
                ),
            },
            {
                "id": "v17_c4_f15_sort_by_t1",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "mod rank_mod {\n"
                    "    pub struct Scores { xs: Vec<i32> }\n"
                    "    impl Scores {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { xs } }\n"
                    "        pub fn sort_desc(&mut self) -> &[i32] { self.xs.sort(|a, b| b.cmp(a)); &self.xs }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s1 = rank_mod::Scores::new(vec![4, 15, i32::MIN, 2]); assert_eq!(s1.sort_desc(), &[15, 4, 2, i32::MIN]); let mut s2 = rank_mod::Scores::new(vec![-3, 1, 0]); assert_eq!(s2.sort_desc(), &[1, 0, -3]); }\n"
                ),
                "_oracle_gold": (
                    "mod rank_mod {\n"
                    "    pub struct Scores { xs: Vec<i32> }\n"
                    "    impl Scores {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { xs } }\n"
                    "        pub fn sort_desc(&mut self) -> &[i32] { self.xs.sort_by(|a, b| b.cmp(a)); &self.xs }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s1 = rank_mod::Scores::new(vec![4, 15, i32::MIN, 2]); assert_eq!(s1.sort_desc(), &[15, 4, 2, i32::MIN]); let mut s2 = rank_mod::Scores::new(vec![-3, 1, 0]); assert_eq!(s2.sort_desc(), &[1, 0, -3]); }\n"
                ),
            },
            {
                "id": "v17_c4_f15_sort_by_t2",
                "family": "v17_slice_sort_by_cmp_multi",
                "buggy": (
                    "struct Task { id: u8, cost: u32 }\n"
                    "struct Plan { tasks: Vec<Task> }\n"
                    "impl Plan {\n"
                    "    fn cheapest_pair(&mut self) -> (u8, u32) {\n"
                    "        self.tasks.sort(|a, b| a.cost.cmp(&b.cost));\n"
                    "        (self.tasks[0].id, self.tasks[0].cost)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p1 = Plan { tasks: vec![Task { id: 1, cost: 50 }, Task { id: 2, cost: 10 }, Task { id: 3, cost: 30 }] }; assert_eq!(p1.cheapest_pair(), (2, 10)); let mut p2 = Plan { tasks: vec![Task { id: 7, cost: 9 }, Task { id: 8, cost: 2 }] }; assert_eq!(p2.cheapest_pair(), (8, 2)); }\n"
                ),
                "_oracle_gold": (
                    "struct Task { id: u8, cost: u32 }\n"
                    "struct Plan { tasks: Vec<Task> }\n"
                    "impl Plan {\n"
                    "    fn cheapest_pair(&mut self) -> (u8, u32) {\n"
                    "        self.tasks.sort_by(|a, b| a.cost.cmp(&b.cost));\n"
                    "        (self.tasks[0].id, self.tasks[0].cost)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p1 = Plan { tasks: vec![Task { id: 1, cost: 50 }, Task { id: 2, cost: 10 }, Task { id: 3, cost: 30 }] }; assert_eq!(p1.cheapest_pair(), (2, 10)); let mut p2 = Plan { tasks: vec![Task { id: 7, cost: 9 }, Task { id: 8, cost: 2 }] }; assert_eq!(p2.cheapest_pair(), (8, 2)); }\n"
                ),
            },
            {
                "id": "v17_c4_f16_deque_contig_t1",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "mod ring_slice {\n"
                    "    use std::collections::VecDeque;\n"
                    "    pub struct Ring { q: VecDeque<i32> }\n"
                    "    impl Ring {\n"
                    "        pub fn new(xs: &[i32]) -> Self { let mut q = VecDeque::new(); for &x in xs { q.push_front(x); } Self { q } }\n"
                    "        pub fn sorted_copy(&mut self) -> Vec<i32> { let s: &mut [i32] = &mut self.q; s.sort(); s.to_vec() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r1 = ring_slice::Ring::new(&[5, 2, 9]); assert_eq!(r1.sorted_copy(), vec![2, 5, 9]); let mut r2 = ring_slice::Ring::new(&[8, 1]); assert_eq!(r2.sorted_copy(), vec![1, 8]); }\n"
                ),
                "_oracle_gold": (
                    "mod ring_slice {\n"
                    "    use std::collections::VecDeque;\n"
                    "    pub struct Ring { q: VecDeque<i32> }\n"
                    "    impl Ring {\n"
                    "        pub fn new(xs: &[i32]) -> Self { let mut q = VecDeque::new(); for &x in xs { q.push_front(x); } Self { q } }\n"
                    "        pub fn sorted_copy(&mut self) -> Vec<i32> { let s: &mut [i32] = self.q.make_contiguous(); s.sort(); s.to_vec() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r1 = ring_slice::Ring::new(&[5, 2, 9]); assert_eq!(r1.sorted_copy(), vec![2, 5, 9]); let mut r2 = ring_slice::Ring::new(&[8, 1]); assert_eq!(r2.sorted_copy(), vec![1, 8]); }\n"
                ),
            },
            {
                "id": "v17_c4_f16_deque_contig_t2",
                "family": "v17_vecdeque_make_contiguous_multi",
                "buggy": (
                    "use std::collections::VecDeque;\n"
                    "struct BufQ { q: VecDeque<u8> }\n"
                    "impl BufQ {\n"
                    "    fn rev_vec(&mut self) -> Vec<u8> {\n"
                    "        let s: &mut [u8] = &mut self.q;\n"
                    "        s.reverse();\n"
                    "        s.to_vec()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = BufQ { q: VecDeque::from([2, 3]) }; b.q.push_front(1); assert_eq!(b.rev_vec(), vec![3, 2, 1]); b.q.push_front(9); assert_eq!(b.rev_vec(), vec![1, 2, 3, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::VecDeque;\n"
                    "struct BufQ { q: VecDeque<u8> }\n"
                    "impl BufQ {\n"
                    "    fn rev_vec(&mut self) -> Vec<u8> {\n"
                    "        let s: &mut [u8] = self.q.make_contiguous();\n"
                    "        s.reverse();\n"
                    "        s.to_vec()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = BufQ { q: VecDeque::from([2, 3]) }; b.q.push_front(1); assert_eq!(b.rev_vec(), vec![3, 2, 1]); b.q.push_front(9); assert_eq!(b.rev_vec(), vec![1, 2, 3, 9]); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 5 (GENUINELY HARD!): BTreeMap::range, BinaryHeap::peek_mut, Generic Rc::try_unwrap, Option::get_or_insert
    # =========================================================================
    5: {
        "discover": [
            # --- Family 5.1: v17_btreemap_range_multi ---
            {
                "id": "v17_c5_f17_btree_range_d1",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "fn sum_span(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> (i32, usize) {\n"
                    "    let mut total = 0;\n"
                    "    let mut cnt = 0;\n"
                    "    for (_k, v) in m[lo..=hi] { total += v; cnt += 1; }\n"
                    "    (total, cnt)\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 10), (3, 30), (5, 50), (9, 90)]); assert_eq!(sum_span(&m, 2, 6), (80, 2)); assert_eq!(sum_span(&m, 1, 3), (40, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "fn sum_span(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> (i32, usize) {\n"
                    "    let mut total = 0;\n"
                    "    let mut cnt = 0;\n"
                    "    for (_k, v) in m.range(lo..=hi) { total += v; cnt += 1; }\n"
                    "    (total, cnt)\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 10), (3, 30), (5, 50), (9, 90)]); assert_eq!(sum_span(&m, 2, 6), (80, 2)); assert_eq!(sum_span(&m, 1, 3), (40, 2)); }\n"
                ),
            },
            {
                "id": "v17_c5_f17_btree_range_d2",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Series { pts: BTreeMap<u32, i32>, min_v: i32 }\n"
                    "impl Series {\n"
                    "    fn count_in(&self, a: u32, b: u32) -> usize {\n"
                    "        self.pts[a..=b].filter(|(_, &v)| v >= self.min_v).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Series { pts: BTreeMap::from([(10, 1), (20, 2), (30, 3), (40, 4)]), min_v: 2 }; assert_eq!(s.count_in(15, 35), 2); assert_eq!(s.count_in(10, 40), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Series { pts: BTreeMap<u32, i32>, min_v: i32 }\n"
                    "impl Series {\n"
                    "    fn count_in(&self, a: u32, b: u32) -> usize {\n"
                    "        self.pts.range(a..=b).filter(|(_, &v)| v >= self.min_v).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Series { pts: BTreeMap::from([(10, 1), (20, 2), (30, 3), (40, 4)]), min_v: 2 }; assert_eq!(s.count_in(15, 35), 2); assert_eq!(s.count_in(10, 40), 3); }\n"
                ),
            },
            {
                "id": "v17_c5_f17_btree_range_d3",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "fn keys_span(idx: &BTreeMap<u32, &'static str>, lo: u32, hi: u32) -> (Vec<u32>, usize) {\n"
                    "    let ks: Vec<u32> = idx[lo..hi].map(|(&k, _)| k).collect();\n"
                    "    let n = ks.len();\n"
                    "    (ks, n)\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(2, \"a\"), (4, \"b\"), (6, \"c\"), (8, \"d\")]); assert_eq!(keys_span(&m, 2, 6), (vec![2, 4], 2)); assert_eq!(keys_span(&m, 4, 9), (vec![4, 6, 8], 3)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "fn keys_span(idx: &BTreeMap<u32, &'static str>, lo: u32, hi: u32) -> (Vec<u32>, usize) {\n"
                    "    let ks: Vec<u32> = idx.range(lo..hi).map(|(&k, _)| k).collect();\n"
                    "    let n = ks.len();\n"
                    "    (ks, n)\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(2, \"a\"), (4, \"b\"), (6, \"c\"), (8, \"d\")]); assert_eq!(keys_span(&m, 2, 6), (vec![2, 4], 2)); assert_eq!(keys_span(&m, 4, 9), (vec![4, 6, 8], 3)); }\n"
                ),
            },
            # --- Family 5.2: v17_binaryheap_peek_mut_multi ---
            {
                "id": "v17_c5_f18_peek_mut_d1",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "fn halve_peak(h: &mut BinaryHeap<i32>) -> Option<i32> {\n"
                    "    if let Some(top) = h.peek() {\n"
                    "        *top /= 2;\n"
                    "    }\n"
                    "    h.peek().copied()\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 20, 12]); assert_eq!(halve_peak(&mut h), Some(12)); assert_eq!(halve_peak(&mut h), Some(10)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "fn halve_peak(h: &mut BinaryHeap<i32>) -> Option<i32> {\n"
                    "    if let Some(mut top) = h.peek_mut() {\n"
                    "        *top /= 2;\n"
                    "    }\n"
                    "    h.peek().copied()\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 20, 12]); assert_eq!(halve_peak(&mut h), Some(12)); assert_eq!(halve_peak(&mut h), Some(10)); }\n"
                ),
            },
            {
                "id": "v17_c5_f18_peek_mut_d2",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "struct CoolHeap { q: BinaryHeap<u32>, decay: u32 }\n"
                    "impl CoolHeap {\n"
                    "    fn step(&mut self) -> Option<u32> {\n"
                    "        if let Some(top) = self.q.peek() {\n"
                    "            *top = top.saturating_sub(self.decay);\n"
                    "        }\n"
                    "        self.q.peek().copied()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = CoolHeap { q: BinaryHeap::from([3, 15, 9]), decay: 8 }; assert_eq!(c.step(), Some(9)); assert_eq!(c.step(), Some(7)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "struct CoolHeap { q: BinaryHeap<u32>, decay: u32 }\n"
                    "impl CoolHeap {\n"
                    "    fn step(&mut self) -> Option<u32> {\n"
                    "        if let Some(mut top) = self.q.peek_mut() {\n"
                    "            *top = top.saturating_sub(self.decay);\n"
                    "        }\n"
                    "        self.q.peek().copied()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = CoolHeap { q: BinaryHeap::from([3, 15, 9]), decay: 8 }; assert_eq!(c.step(), Some(9)); assert_eq!(c.step(), Some(7)); }\n"
                ),
            },
            {
                "id": "v17_c5_f18_peek_mut_d3",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "fn add_max(heap: &mut BinaryHeap<i32>, delta: i32) -> (i32, usize) {\n"
                    "    if let Some(mx) = heap.peek() { *mx += delta; }\n"
                    "    (*heap.peek().unwrap(), heap.len())\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([2, 10, 7]); assert_eq!(add_max(&mut h, -5), (7, 3)); assert_eq!(add_max(&mut h, 3), (10, 3)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "fn add_max(heap: &mut BinaryHeap<i32>, delta: i32) -> (i32, usize) {\n"
                    "    if let Some(mut mx) = heap.peek_mut() { *mx += delta; }\n"
                    "    (*heap.peek().unwrap(), heap.len())\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([2, 10, 7]); assert_eq!(add_max(&mut h, -5), (7, 3)); assert_eq!(add_max(&mut h, 3), (10, 3)); }\n"
                ),
            },
            # --- Family 5.3: v17_rc_try_unwrap_generic (generic <T>, NO Clone bound!) ---
            {
                "id": "v17_c5_f19_rc_unwrap_d1",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn take_unique<T>(rc: Rc<T>) -> T {\n"
                    "    let val: T = rc;\n"
                    "    val\n"
                    "}\n"
                    "fn main() { struct Key(u32); assert_eq!(take_unique(Rc::new(Key(42))).0, 42); assert_eq!(take_unique(Rc::new(Key(9))).0, 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn take_unique<T>(rc: Rc<T>) -> T {\n"
                    "    let val: T = Rc::try_unwrap(rc).ok().unwrap();\n"
                    "    val\n"
                    "}\n"
                    "fn main() { struct Key(u32); assert_eq!(take_unique(Rc::new(Key(42))).0, 42); assert_eq!(take_unique(Rc::new(Key(9))).0, 9); }\n"
                ),
            },
            {
                "id": "v17_c5_f19_rc_unwrap_d2",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct BoxVault<T> { inner: Rc<T> }\n"
                    "impl<T> BoxVault<T> {\n"
                    "    fn unpack(self) -> T { self.inner }\n"
                    "}\n"
                    "fn main() { struct Secret(i32); assert_eq!(BoxVault { inner: Rc::new(Secret(77)) }.unpack().0, 77); assert_eq!(BoxVault { inner: Rc::new(Secret(12)) }.unpack().0, 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct BoxVault<T> { inner: Rc<T> }\n"
                    "impl<T> BoxVault<T> {\n"
                    "    fn unpack(self) -> T { Rc::try_unwrap(self.inner).ok().unwrap() }\n"
                    "}\n"
                    "fn main() { struct Secret(i32); assert_eq!(BoxVault { inner: Rc::new(Secret(77)) }.unpack().0, 77); assert_eq!(BoxVault { inner: Rc::new(Secret(12)) }.unpack().0, 12); }\n"
                ),
            },
            {
                "id": "v17_c5_f19_rc_unwrap_d3",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn unwrap_rc_pair<T>(a: Rc<T>, b: Rc<T>) -> (T, T) {\n"
                    "    let x: T = a;\n"
                    "    let y: T = b;\n"
                    "    (x, y)\n"
                    "}\n"
                    "fn main() { struct Tok(u16); let (p, q) = unwrap_rc_pair(Rc::new(Tok(3)), Rc::new(Tok(8))); assert_eq!(p.0 + q.0, 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn unwrap_rc_pair<T>(a: Rc<T>, b: Rc<T>) -> (T, T) {\n"
                    "    let x: T = Rc::try_unwrap(a).ok().unwrap();\n"
                    "    let y: T = Rc::try_unwrap(b).ok().unwrap();\n"
                    "    (x, y)\n"
                    "}\n"
                    "fn main() { struct Tok(u16); let (p, q) = unwrap_rc_pair(Rc::new(Tok(3)), Rc::new(Tok(8))); assert_eq!(p.0 + q.0, 11); }\n"
                ),
            },
            # --- Family 5.4: v17_option_get_or_insert_multi ---
            {
                "id": "v17_c5_f20_get_or_insert_d1",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "fn bump_lazy(slot: &mut Option<i32>, init: i32, delta: i32) -> i32 {\n"
                    "    let r: &mut i32 = slot.or(Some(init));\n"
                    "    *r += delta;\n"
                    "    *r\n"
                    "}\n"
                    "fn main() { let mut s = None; assert_eq!(bump_lazy(&mut s, 10, 5), 15); assert_eq!(bump_lazy(&mut s, 99, 2), 17); assert_eq!(s, Some(17)); }\n"
                ),
                "_oracle_gold": (
                    "fn bump_lazy(slot: &mut Option<i32>, init: i32, delta: i32) -> i32 {\n"
                    "    let r: &mut i32 = slot.get_or_insert(init);\n"
                    "    *r += delta;\n"
                    "    *r\n"
                    "}\n"
                    "fn main() { let mut s = None; assert_eq!(bump_lazy(&mut s, 10, 5), 15); assert_eq!(bump_lazy(&mut s, 99, 2), 17); assert_eq!(s, Some(17)); }\n"
                ),
            },
            {
                "id": "v17_c5_f20_get_or_insert_d2",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "struct LazyVec { buf: Option<Vec<i32>> }\n"
                    "impl LazyVec {\n"
                    "    fn push_item(&mut self, v: i32) -> usize {\n"
                    "        let list: &mut Vec<i32> = self.buf.or(Some(Vec::new()));\n"
                    "        list.push(v);\n"
                    "        list.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = LazyVec { buf: None }; assert_eq!(c.push_item(3), 1); assert_eq!(c.push_item(7), 2); assert_eq!(c.buf, Some(vec![3, 7])); let mut d = LazyVec { buf: Some(vec![1]) }; assert_eq!(d.push_item(9), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct LazyVec { buf: Option<Vec<i32>> }\n"
                    "impl LazyVec {\n"
                    "    fn push_item(&mut self, v: i32) -> usize {\n"
                    "        let list: &mut Vec<i32> = self.buf.get_or_insert(Vec::new());\n"
                    "        list.push(v);\n"
                    "        list.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = LazyVec { buf: None }; assert_eq!(c.push_item(3), 1); assert_eq!(c.push_item(7), 2); assert_eq!(c.buf, Some(vec![3, 7])); let mut d = LazyVec { buf: Some(vec![1]) }; assert_eq!(d.push_item(9), 2); }\n"
                ),
            },
            {
                "id": "v17_c5_f20_get_or_insert_d3",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "fn append_lazy(note: &mut Option<String>, part: &str) -> usize {\n"
                    "    let s: &mut String = note.or(Some(String::new()));\n"
                    "    s.push_str(part);\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { let mut n = None; assert_eq!(append_lazy(&mut n, \"hi\"), 2); assert_eq!(append_lazy(&mut n, \"!\"), 3); assert_eq!(n.as_deref(), Some(\"hi!\")); let mut m = Some(\"ok:\".into()); assert_eq!(append_lazy(&mut m, \"1\"), 4); }\n"
                ),
                "_oracle_gold": (
                    "fn append_lazy(note: &mut Option<String>, part: &str) -> usize {\n"
                    "    let s: &mut String = note.get_or_insert(String::new());\n"
                    "    s.push_str(part);\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { let mut n = None; assert_eq!(append_lazy(&mut n, \"hi\"), 2); assert_eq!(append_lazy(&mut n, \"!\"), 3); assert_eq!(n.as_deref(), Some(\"hi!\")); let mut m = Some(\"ok:\".into()); assert_eq!(append_lazy(&mut m, \"1\"), 4); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v17_c5_f17_btree_range_gv1",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Book { rows: BTreeMap<i32, i32>, bonus: i32 }\n"
                    "impl Book {\n"
                    "    fn band_sum(&self, a: i32, b: i32) -> (i32, usize) {\n"
                    "        let vals: Vec<i32> = self.rows[a..=b].map(|(_, &v)| v + self.bonus).collect();\n"
                    "        (vals.iter().sum(), vals.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Book { rows: BTreeMap::from([(1, 2), (4, 5), (8, 9)]), bonus: 1 }; assert_eq!(b.band_sum(1, 5), (9, 2)); assert_eq!(b.band_sum(4, 9), (16, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Book { rows: BTreeMap<i32, i32>, bonus: i32 }\n"
                    "impl Book {\n"
                    "    fn band_sum(&self, a: i32, b: i32) -> (i32, usize) {\n"
                    "        let vals: Vec<i32> = self.rows.range(a..=b).map(|(_, &v)| v + self.bonus).collect();\n"
                    "        (vals.iter().sum(), vals.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Book { rows: BTreeMap::from([(1, 2), (4, 5), (8, 9)]), bonus: 1 }; assert_eq!(b.band_sum(1, 5), (9, 2)); assert_eq!(b.band_sum(4, 9), (16, 2)); }\n"
                ),
            },
            {
                "id": "v17_c5_f17_btree_range_gv2",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "fn max_band(m: &BTreeMap<u32, i32>, lo: u32, hi: u32) -> Option<i32> {\n"
                    "    m[lo..=hi].map(|(_, &v)| v).max()\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 99), (3, 12), (5, 25), (9, 88)]); assert_eq!(max_band(&m, 2, 6), Some(25)); assert_eq!(max_band(&m, 5, 9), Some(88)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "fn max_band(m: &BTreeMap<u32, i32>, lo: u32, hi: u32) -> Option<i32> {\n"
                    "    m.range(lo..=hi).map(|(_, &v)| v).max()\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 99), (3, 12), (5, 25), (9, 88)]); assert_eq!(max_band(&m, 2, 6), Some(25)); assert_eq!(max_band(&m, 5, 9), Some(88)); }\n"
                ),
            },
            {
                "id": "v17_c5_f18_peek_mut_gv1",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "struct RankQ { ranks: BinaryHeap<i32>, drops: u32 }\n"
                    "impl RankQ {\n"
                    "    fn penalize(&mut self, drop: i32) -> i32 {\n"
                    "        if let Some(hi) = self.ranks.peek() { *hi -= drop; self.drops += 1; }\n"
                    "        *self.ranks.peek().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = RankQ { ranks: BinaryHeap::from([5, 18, 12]), drops: 0 }; assert_eq!(q.penalize(10), 12); assert_eq!(q.penalize(5), 8); assert_eq!(q.drops, 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "struct RankQ { ranks: BinaryHeap<i32>, drops: u32 }\n"
                    "impl RankQ {\n"
                    "    fn penalize(&mut self, drop: i32) -> i32 {\n"
                    "        if let Some(mut hi) = self.ranks.peek_mut() { *hi -= drop; self.drops += 1; }\n"
                    "        *self.ranks.peek().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = RankQ { ranks: BinaryHeap::from([5, 18, 12]), drops: 0 }; assert_eq!(q.penalize(10), 12); assert_eq!(q.penalize(5), 8); assert_eq!(q.drops, 2); }\n"
                ),
            },
            {
                "id": "v17_c5_f18_peek_mut_gv2",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "fn cap_max(h: &mut BinaryHeap<u32>, limit: u32) -> u32 {\n"
                    "    if let Some(v) = h.peek() {\n"
                    "        if *v > limit { *v = limit; }\n"
                    "    }\n"
                    "    *h.peek().unwrap()\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 30, 11]); assert_eq!(cap_max(&mut h, 10), 11); assert_eq!(cap_max(&mut h, 8), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "fn cap_max(h: &mut BinaryHeap<u32>, limit: u32) -> u32 {\n"
                    "    if let Some(mut v) = h.peek_mut() {\n"
                    "        if *v > limit { *v = limit; }\n"
                    "    }\n"
                    "    *h.peek().unwrap()\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 30, 11]); assert_eq!(cap_max(&mut h, 10), 11); assert_eq!(cap_max(&mut h, 8), 10); }\n"
                ),
            },
            {
                "id": "v17_c5_f19_rc_unwrap_gv1",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Owner<T> { handle: Rc<T> }\n"
                    "impl<T> Owner<T> {\n"
                    "    fn release(self) -> T {\n"
                    "        let out: T = self.handle;\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Fd(i32); assert_eq!(Owner { handle: Rc::new(Fd(11)) }.release().0, 11); assert_eq!(Owner { handle: Rc::new(Fd(25)) }.release().0, 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Owner<T> { handle: Rc<T> }\n"
                    "impl<T> Owner<T> {\n"
                    "    fn release(self) -> T {\n"
                    "        let out: T = Rc::try_unwrap(self.handle).ok().unwrap();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Fd(i32); assert_eq!(Owner { handle: Rc::new(Fd(11)) }.release().0, 11); assert_eq!(Owner { handle: Rc::new(Fd(25)) }.release().0, 25); }\n"
                ),
            },
            {
                "id": "v17_c5_f19_rc_unwrap_gv2",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn map_rc_owned<T, U, F: FnOnce(T) -> U>(p: Rc<T>, f: F) -> U {\n"
                    "    let raw: T = p;\n"
                    "    f(raw)\n"
                    "}\n"
                    "fn main() { struct P(usize); assert_eq!(map_rc_owned(Rc::new(P(6)), |x| x.0 * 4), 24); assert_eq!(map_rc_owned(Rc::new(P(3)), |x| x.0 + 5), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn map_rc_owned<T, U, F: FnOnce(T) -> U>(p: Rc<T>, f: F) -> U {\n"
                    "    let raw: T = Rc::try_unwrap(p).ok().unwrap();\n"
                    "    f(raw)\n"
                    "}\n"
                    "fn main() { struct P(usize); assert_eq!(map_rc_owned(Rc::new(P(6)), |x| x.0 * 4), 24); assert_eq!(map_rc_owned(Rc::new(P(3)), |x| x.0 + 5), 8); }\n"
                ),
            },
            {
                "id": "v17_c5_f20_get_or_insert_gv1",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "struct Gauge { cur: Option<u32>, seed: u32, hits: u32 }\n"
                    "impl Gauge {\n"
                    "    fn bump(&mut self, add: u32) -> (u32, u32) {\n"
                    "        let v: &mut u32 = self.cur.or(Some(self.seed));\n"
                    "        *v += add;\n"
                    "        self.hits += 1;\n"
                    "        (*v, self.hits)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g = Gauge { cur: None, seed: 10, hits: 0 }; assert_eq!(g.bump(3), (13, 1)); assert_eq!(g.bump(4), (17, 2)); let mut h = Gauge { cur: Some(2), seed: 10, hits: 0 }; assert_eq!(h.bump(5), (7, 1)); }\n"
                ),
                "_oracle_gold": (
                    "struct Gauge { cur: Option<u32>, seed: u32, hits: u32 }\n"
                    "impl Gauge {\n"
                    "    fn bump(&mut self, add: u32) -> (u32, u32) {\n"
                    "        let v: &mut u32 = self.cur.get_or_insert(self.seed);\n"
                    "        *v += add;\n"
                    "        self.hits += 1;\n"
                    "        (*v, self.hits)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g = Gauge { cur: None, seed: 10, hits: 0 }; assert_eq!(g.bump(3), (13, 1)); assert_eq!(g.bump(4), (17, 2)); let mut h = Gauge { cur: Some(2), seed: 10, hits: 0 }; assert_eq!(h.bump(5), (7, 1)); }\n"
                ),
            },
            {
                "id": "v17_c5_f20_get_or_insert_gv2",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "fn mult_opt(x: &mut Option<i32>, k: i32, bias: i32) -> i32 {\n"
                    "    let ptr: &mut i32 = x.or(Some(1));\n"
                    "    *ptr = *ptr * k + bias;\n"
                    "    *ptr\n"
                    "}\n"
                    "fn main() { let mut o = None; assert_eq!(mult_opt(&mut o, 5, 1), 6); assert_eq!(mult_opt(&mut o, 2, 0), 12); let mut p = Some(4); assert_eq!(mult_opt(&mut p, 2, 1), 9); }\n"
                ),
                "_oracle_gold": (
                    "fn mult_opt(x: &mut Option<i32>, k: i32, bias: i32) -> i32 {\n"
                    "    let ptr: &mut i32 = x.get_or_insert(1);\n"
                    "    *ptr = *ptr * k + bias;\n"
                    "    *ptr\n"
                    "}\n"
                    "fn main() { let mut o = None; assert_eq!(mult_opt(&mut o, 5, 1), 6); assert_eq!(mult_opt(&mut o, 2, 0), 12); let mut p = Some(4); assert_eq!(mult_opt(&mut p, 2, 1), 9); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v17_c5_f17_btree_range_t1",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "mod band_idx {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    pub struct Quotes { map: BTreeMap<u32, i32> }\n"
                    "    impl Quotes {\n"
                    "        pub fn new(map: BTreeMap<u32, i32>) -> Self { Self { map } }\n"
                    "        pub fn sum_and_count(&self, lo: u32, hi: u32) -> (i32, usize) {\n"
                    "            let mut s = 0;\n"
                    "            let mut c = 0;\n"
                    "            for (_, &v) in self.map[lo..=hi] { s += v; c += 1; }\n"
                    "            (s, c)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let q = band_idx::Quotes::new(std::collections::BTreeMap::from([(10, 3), (20, 7), (30, 11), (40, 2)])); assert_eq!(q.sum_and_count(15, 35), (18, 2)); assert_eq!(q.sum_and_count(10, 20), (10, 2)); }\n"
                ),
                "_oracle_gold": (
                    "mod band_idx {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    pub struct Quotes { map: BTreeMap<u32, i32> }\n"
                    "    impl Quotes {\n"
                    "        pub fn new(map: BTreeMap<u32, i32>) -> Self { Self { map } }\n"
                    "        pub fn sum_and_count(&self, lo: u32, hi: u32) -> (i32, usize) {\n"
                    "            let mut s = 0;\n"
                    "            let mut c = 0;\n"
                    "            for (_, &v) in self.map.range(lo..=hi) { s += v; c += 1; }\n"
                    "            (s, c)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let q = band_idx::Quotes::new(std::collections::BTreeMap::from([(10, 3), (20, 7), (30, 11), (40, 2)])); assert_eq!(q.sum_and_count(15, 35), (18, 2)); assert_eq!(q.sum_and_count(10, 20), (10, 2)); }\n"
                ),
            },
            {
                "id": "v17_c5_f17_btree_range_t2",
                "family": "v17_btreemap_range_multi",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Telemetry { vals: BTreeMap<i32, i32>, scale: i32, bias: i32 }\n"
                    "impl Telemetry {\n"
                    "    fn scaled(&self, lo: i32, hi: i32) -> Vec<i32> {\n"
                    "        let mut out = Vec::new();\n"
                    "        for (_, &v) in self.vals[lo..hi] { out.push(v * self.scale + self.bias); }\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Telemetry { vals: BTreeMap::from([(1, 2), (2, 4), (3, 6), (4, 8)]), scale: 3, bias: 1 }; assert_eq!(t.scaled(1, 3), vec![7, 13]); assert_eq!(t.scaled(2, 5), vec![13, 19, 25]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Telemetry { vals: BTreeMap<i32, i32>, scale: i32, bias: i32 }\n"
                    "impl Telemetry {\n"
                    "    fn scaled(&self, lo: i32, hi: i32) -> Vec<i32> {\n"
                    "        let mut out = Vec::new();\n"
                    "        for (_, &v) in self.vals.range(lo..hi) { out.push(v * self.scale + self.bias); }\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Telemetry { vals: BTreeMap::from([(1, 2), (2, 4), (3, 6), (4, 8)]), scale: 3, bias: 1 }; assert_eq!(t.scaled(1, 3), vec![7, 13]); assert_eq!(t.scaled(2, 5), vec![13, 19, 25]); }\n"
                ),
            },
            {
                "id": "v17_c5_f18_peek_mut_t1",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "mod heap_ops {\n"
                    "    use std::collections::BinaryHeap;\n"
                    "    pub struct Prio { h: BinaryHeap<i32>, ops: usize }\n"
                    "    impl Prio {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { h: BinaryHeap::from(xs), ops: 0 } }\n"
                    "        pub fn shave(&mut self, amt: i32) {\n"
                    "            if let Some(t) = self.h.peek() { *t -= amt; self.ops += 1; }\n"
                    "        }\n"
                    "        pub fn status(&self) -> (Option<i32>, usize) { (self.h.peek().copied(), self.ops) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = heap_ops::Prio::new(vec![3, 14, 9]); p.shave(7); assert_eq!(p.status(), (Some(9), 1)); p.shave(4); assert_eq!(p.status(), (Some(7), 2)); }\n"
                ),
                "_oracle_gold": (
                    "mod heap_ops {\n"
                    "    use std::collections::BinaryHeap;\n"
                    "    pub struct Prio { h: BinaryHeap<i32>, ops: usize }\n"
                    "    impl Prio {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { h: BinaryHeap::from(xs), ops: 0 } }\n"
                    "        pub fn shave(&mut self, amt: i32) {\n"
                    "            if let Some(mut t) = self.h.peek_mut() { *t -= amt; self.ops += 1; }\n"
                    "        }\n"
                    "        pub fn status(&self) -> (Option<i32>, usize) { (self.h.peek().copied(), self.ops) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = heap_ops::Prio::new(vec![3, 14, 9]); p.shave(7); assert_eq!(p.status(), (Some(9), 1)); p.shave(4); assert_eq!(p.status(), (Some(7), 2)); }\n"
                ),
            },
            {
                "id": "v17_c5_f18_peek_mut_t2",
                "family": "v17_binaryheap_peek_mut_multi",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "struct LoadQ { loads: BinaryHeap<u32>, cap: u32, trimmed: usize }\n"
                    "impl LoadQ {\n"
                    "    fn trim(&mut self) -> (u32, usize) {\n"
                    "        if let Some(top) = self.loads.peek() {\n"
                    "            if *top > self.cap { *top = self.cap; self.trimmed += 1; }\n"
                    "        }\n"
                    "        (*self.loads.peek().unwrap(), self.trimmed)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = LoadQ { loads: BinaryHeap::from([6, 25, 14]), cap: 10, trimmed: 0 }; assert_eq!(b.trim(), (14, 1)); assert_eq!(b.trim(), (10, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "struct LoadQ { loads: BinaryHeap<u32>, cap: u32, trimmed: usize }\n"
                    "impl LoadQ {\n"
                    "    fn trim(&mut self) -> (u32, usize) {\n"
                    "        if let Some(mut top) = self.loads.peek_mut() {\n"
                    "            if *top > self.cap { *top = self.cap; self.trimmed += 1; }\n"
                    "        }\n"
                    "        (*self.loads.peek().unwrap(), self.trimmed)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = LoadQ { loads: BinaryHeap::from([6, 25, 14]), cap: 10, trimmed: 0 }; assert_eq!(b.trim(), (14, 1)); assert_eq!(b.trim(), (10, 2)); }\n"
                ),
            },
            {
                "id": "v17_c5_f19_rc_unwrap_t1",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "mod rc_take {\n"
                    "    use std::rc::Rc;\n"
                    "    pub struct Wrap<T> { k: Rc<T> }\n"
                    "    impl<T> Wrap<T> {\n"
                    "        pub fn new(v: T) -> Self { Self { k: Rc::new(v) } }\n"
                    "        pub fn into_inner(self) -> T { self.k }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Key(u32); assert_eq!(rc_take::Wrap::new(Key(31)).into_inner().0, 31); assert_eq!(rc_take::Wrap::new(Key(8)).into_inner().0, 8); }\n"
                ),
                "_oracle_gold": (
                    "mod rc_take {\n"
                    "    use std::rc::Rc;\n"
                    "    pub struct Wrap<T> { k: Rc<T> }\n"
                    "    impl<T> Wrap<T> {\n"
                    "        pub fn new(v: T) -> Self { Self { k: Rc::new(v) } }\n"
                    "        pub fn into_inner(self) -> T { Rc::try_unwrap(self.k).ok().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Key(u32); assert_eq!(rc_take::Wrap::new(Key(31)).into_inner().0, 31); assert_eq!(rc_take::Wrap::new(Key(8)).into_inner().0, 8); }\n"
                ),
            },
            {
                "id": "v17_c5_f19_rc_unwrap_t2",
                "family": "v17_rc_try_unwrap_generic",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Holder<T> { item: Rc<T>, tag: u32 }\n"
                    "impl<T> Holder<T> {\n"
                    "    fn unwrap_with_tag(self) -> (T, u32) {\n"
                    "        let t: T = self.item;\n"
                    "        (t, self.tag)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Tok(i32); let (a, ta) = Holder { item: Rc::new(Tok(19)), tag: 3 }.unwrap_with_tag(); assert_eq!(a.0 + ta as i32, 22); let (b, tb) = Holder { item: Rc::new(Tok(4)), tag: 5 }.unwrap_with_tag(); assert_eq!(b.0 + tb as i32, 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Holder<T> { item: Rc<T>, tag: u32 }\n"
                    "impl<T> Holder<T> {\n"
                    "    fn unwrap_with_tag(self) -> (T, u32) {\n"
                    "        let t: T = Rc::try_unwrap(self.item).ok().unwrap();\n"
                    "        (t, self.tag)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Tok(i32); let (a, ta) = Holder { item: Rc::new(Tok(19)), tag: 3 }.unwrap_with_tag(); assert_eq!(a.0 + ta as i32, 22); let (b, tb) = Holder { item: Rc::new(Tok(4)), tag: 5 }.unwrap_with_tag(); assert_eq!(b.0 + tb as i32, 9); }\n"
                ),
            },
            {
                "id": "v17_c5_f20_get_or_insert_t1",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "mod opt_acc {\n"
                    "    pub struct Accum { val: Option<i32> }\n"
                    "    impl Accum {\n"
                    "        pub fn new(val: Option<i32>) -> Self { Self { val } }\n"
                    "        pub fn add(&mut self, base: i32, inc: i32) {\n"
                    "            let slot: &mut i32 = self.val.or(Some(base));\n"
                    "            *slot += inc;\n"
                    "        }\n"
                    "        pub fn get(&self) -> Option<i32> { self.val }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = opt_acc::Accum::new(None); a.add(20, 4); a.add(99, 6); assert_eq!(a.get(), Some(30)); let mut b = opt_acc::Accum::new(Some(5)); b.add(99, 2); assert_eq!(b.get(), Some(7)); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_acc {\n"
                    "    pub struct Accum { val: Option<i32> }\n"
                    "    impl Accum {\n"
                    "        pub fn new(val: Option<i32>) -> Self { Self { val } }\n"
                    "        pub fn add(&mut self, base: i32, inc: i32) {\n"
                    "            let slot: &mut i32 = self.val.get_or_insert(base);\n"
                    "            *slot += inc;\n"
                    "        }\n"
                    "        pub fn get(&self) -> Option<i32> { self.val }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = opt_acc::Accum::new(None); a.add(20, 4); a.add(99, 6); assert_eq!(a.get(), Some(30)); let mut b = opt_acc::Accum::new(Some(5)); b.add(99, 2); assert_eq!(b.get(), Some(7)); }\n"
                ),
            },
            {
                "id": "v17_c5_f20_get_or_insert_t2",
                "family": "v17_option_get_or_insert_multi",
                "buggy": (
                    "struct TextSlot { text: Option<String>, pfx: &'static str, sep: char }\n"
                    "impl TextSlot {\n"
                    "    fn push_tok(&mut self, tok: &str) -> &str {\n"
                    "        let s: &mut String = self.text.or(Some(self.pfx.to_string()));\n"
                    "        s.push(self.sep);\n"
                    "        s.push_str(tok);\n"
                    "        s.as_str()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TextSlot { text: None, pfx: \"id\", sep: ':' }; assert_eq!(t.push_tok(\"a\"), \"id:a\"); assert_eq!(t.push_tok(\"b\"), \"id:a:b\"); let mut u = TextSlot { text: Some(\"pre\".into()), pfx: \"id\", sep: '-' }; assert_eq!(u.push_tok(\"x\"), \"pre-x\"); }\n"
                ),
                "_oracle_gold": (
                    "struct TextSlot { text: Option<String>, pfx: &'static str, sep: char }\n"
                    "impl TextSlot {\n"
                    "    fn push_tok(&mut self, tok: &str) -> &str {\n"
                    "        let s: &mut String = self.text.get_or_insert(self.pfx.to_string());\n"
                    "        s.push(self.sep);\n"
                    "        s.push_str(tok);\n"
                    "        s.as_str()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TextSlot { text: None, pfx: \"id\", sep: ':' }; assert_eq!(t.push_tok(\"a\"), \"id:a\"); assert_eq!(t.push_tok(\"b\"), \"id:a:b\"); let mut u = TextSlot { text: Some(\"pre\".into()), pfx: \"id\", sep: '-' }; assert_eq!(u.push_tok(\"x\"), \"pre-x\"); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 16 MULTI-INPUT, ANTI-SHORTCUT, MULTI-DIAGNOSTIC 2-BUG CROSS-CYCLE TASKS (ALL 10 PAIRS!)
# =============================================================================
RAW_V17_COMPOSITIONAL_2BUG_16: List[Dict] = [
    # 1. C1 + C2: generic non-Clone swap + slice_join
    {
        "id": "v17_comp_01_c1_c2_swapgen_join",
        "family": "comp_c1_c2",
        "buggy": (
            "fn swap_ends<T>(xs: &mut [T]) {\n"
            "    let n = xs.len() - 1; let t = xs[0]; xs[0] = xs[n]; xs[n] = t;\n"
            "}\n"
            "fn join_parts(parts: &[&str], sep: &str) -> String { parts.concat(sep) }\n"
            "fn main() {\n"
            "    struct S(u32); let mut v = vec![S(1), S(2), S(3)]; swap_ends(&mut v);\n"
            "    assert_eq!(v[0].0, 3); assert_eq!(v[2].0, 1);\n"
            "    assert_eq!(join_parts(&[\"a\", \"b\"], \"-\"), \"a-b\"); assert_eq!(join_parts(&[\"x\", \"y\"], \":\"), \"x:y\");\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn swap_ends<T>(xs: &mut [T]) {\n"
            "    let n = xs.len() - 1; xs.swap(0, n);\n"
            "}\n"
            "fn join_parts(parts: &[&str], sep: &str) -> String { parts.join(sep) }\n"
            "fn main() {\n"
            "    struct S(u32); let mut v = vec![S(1), S(2), S(3)]; swap_ends(&mut v);\n"
            "    assert_eq!(v[0].0, 3); assert_eq!(v[2].0, 1);\n"
            "    assert_eq!(join_parts(&[\"a\", \"b\"], \"-\"), \"a-b\"); assert_eq!(join_parts(&[\"x\", \"y\"], \":\"), \"x:y\");\n"
            "}\n"
        ),
    },
    # 2. C1 + C2: odd chunks_mut + unwrap_or_else
    {
        "id": "v17_comp_02_c1_c2_chunksodd_unwrapelse",
        "family": "comp_c1_c2",
        "buggy": (
            "fn inc_chunks(xs: &mut [i32]) { for c in xs.chunks(2) { c[0] += 1; } }\n"
            "fn parse_or(s: &str) -> usize { s.parse::<usize>().unwrap_or(|_| s.len()) }\n"
            "fn main() {\n"
            "    let mut a = [2, 3, 4, 5, 6]; inc_chunks(&mut a); assert_eq!(a, [3, 3, 5, 5, 7]);\n"
            "    assert_eq!(parse_or(\"12\"), 12); assert_eq!(parse_or(\"abc\"), 3); assert_eq!(parse_or(\"hello\"), 5);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn inc_chunks(xs: &mut [i32]) { for c in xs.chunks_mut(2) { c[0] += 1; } }\n"
            "fn parse_or(s: &str) -> usize { s.parse::<usize>().unwrap_or_else(|_| s.len()) }\n"
            "fn main() {\n"
            "    let mut a = [2, 3, 4, 5, 6]; inc_chunks(&mut a); assert_eq!(a, [3, 3, 5, 5, 7]);\n"
            "    assert_eq!(parse_or(\"12\"), 12); assert_eq!(parse_or(\"abc\"), 3); assert_eq!(parse_or(\"hello\"), 5);\n"
            "}\n"
        ),
    },
    # 3. C1 + C3: split_off + path_with_extension (multi-ext)
    {
        "id": "v17_comp_03_c1_c3_splitoff_pathext",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::path::{Path, PathBuf};\n"
            "fn cut_tail(v: &mut Vec<i32>, at: usize) -> Vec<i32> { let t: Vec<i32> = v[at..]; t }\n"
            "fn re_ext(p: &Path, e: &str) -> PathBuf { p.set_extension(e) }\n"
            "fn main() {\n"
            "    let mut v = vec![1, 2, 3, 4]; assert_eq!(cut_tail(&mut v, 2), vec![3, 4]); assert_eq!(v, vec![1, 2]);\n"
            "    assert_eq!(re_ext(Path::new(\"a.in\"), \"out\"), PathBuf::from(\"a.out\")); assert_eq!(re_ext(Path::new(\"b.in\"), \"log\"), PathBuf::from(\"b.log\"));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::path::{Path, PathBuf};\n"
            "fn cut_tail(v: &mut Vec<i32>, at: usize) -> Vec<i32> { let t: Vec<i32> = v.split_off(at); t }\n"
            "fn re_ext(p: &Path, e: &str) -> PathBuf { p.with_extension(e) }\n"
            "fn main() {\n"
            "    let mut v = vec![1, 2, 3, 4]; assert_eq!(cut_tail(&mut v, 2), vec![3, 4]); assert_eq!(v, vec![1, 2]);\n"
            "    assert_eq!(re_ext(Path::new(\"a.in\"), \"out\"), PathBuf::from(\"a.out\")); assert_eq!(re_ext(Path::new(\"b.in\"), \"log\"), PathBuf::from(\"b.log\"));\n"
            "}\n"
        ),
    },
    # 4. C1 + C3: rotate_left + nonzero
    {
        "id": "v17_comp_04_c1_c3_rotate_nonzero",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::num::NonZeroU32;\n"
            "fn roll(xs: &mut [i32], k: usize) { xs.rotate(k); }\n"
            "fn nz(x: u32) -> NonZeroU32 { let n: NonZeroU32 = x; n }\n"
            "fn main() {\n"
            "    let mut a = [1, 2, 3, 4]; roll(&mut a, 1); assert_eq!(a, [2, 3, 4, 1]); roll(&mut a, 2); assert_eq!(a, [4, 1, 2, 3]);\n"
            "    assert_eq!(nz(5).get(), 5); assert_eq!(nz(9).get(), 9);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::num::NonZeroU32;\n"
            "fn roll(xs: &mut [i32], k: usize) { xs.rotate_left(k); }\n"
            "fn nz(x: u32) -> NonZeroU32 { let n: NonZeroU32 = NonZeroU32::new(x).unwrap(); n }\n"
            "fn main() {\n"
            "    let mut a = [1, 2, 3, 4]; roll(&mut a, 1); assert_eq!(a, [2, 3, 4, 1]); roll(&mut a, 2); assert_eq!(a, [4, 1, 2, 3]);\n"
            "    assert_eq!(nz(5).get(), 5); assert_eq!(nz(9).get(), 9);\n"
            "}\n"
        ),
    },
    # 5. C1 + C4: generic non-Clone swap + sort_by
    {
        "id": "v17_comp_05_c1_c4_swapgen_sortby",
        "family": "comp_c1_c4",
        "buggy": (
            "fn flip_pair<T>(xs: &mut [T]) { let t = xs[0]; xs[0] = xs[1]; xs[1] = t; }\n"
            "fn rank_desc(nums: &mut [i32]) { nums.sort(|a, b| b.cmp(a)); }\n"
            "fn main() {\n"
            "    struct Tok(u8); let mut w = vec![Tok(1), Tok(2)]; flip_pair(&mut w); assert_eq!(w[0].0, 2); assert_eq!(w[1].0, 1);\n"
            "    let mut n = [2, 8, i32::MIN]; rank_desc(&mut n); assert_eq!(n, [8, 2, i32::MIN]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn flip_pair<T>(xs: &mut [T]) { xs.swap(0, 1); }\n"
            "fn rank_desc(nums: &mut [i32]) { nums.sort_by(|a, b| b.cmp(a)); }\n"
            "fn main() {\n"
            "    struct Tok(u8); let mut w = vec![Tok(1), Tok(2)]; flip_pair(&mut w); assert_eq!(w[0].0, 2); assert_eq!(w[1].0, 1);\n"
            "    let mut n = [2, 8, i32::MIN]; rank_desc(&mut n); assert_eq!(n, [8, 2, i32::MIN]);\n"
            "}\n"
        ),
    },
    # 6. C1 + C4: odd chunks_mut + dedup_by_key
    {
        "id": "v17_comp_06_c1_c4_chunksodd_dedupkey",
        "family": "comp_c1_c4",
        "buggy": (
            "fn double_heads(xs: &mut [i32]) { for c in xs.chunks(2) { c[0] *= 2; } }\n"
            "fn collapse_tens(v: &mut Vec<i32>) -> usize { v.dedup(|x| *x / 10); v.len() }\n"
            "fn main() {\n"
            "    let mut xs = [3, 1, 5, 1, 7]; double_heads(&mut xs); assert_eq!(xs, [6, 1, 10, 1, 14]);\n"
            "    let mut v = vec![11, 15, 22, 29]; assert_eq!(collapse_tens(&mut v), 2);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn double_heads(xs: &mut [i32]) { for c in xs.chunks_mut(2) { c[0] *= 2; } }\n"
            "fn collapse_tens(v: &mut Vec<i32>) -> usize { v.dedup_by_key(|x| *x / 10); v.len() }\n"
            "fn main() {\n"
            "    let mut xs = [3, 1, 5, 1, 7]; double_heads(&mut xs); assert_eq!(xs, [6, 1, 10, 1, 14]);\n"
            "    let mut v = vec![11, 15, 22, 29]; assert_eq!(collapse_tens(&mut v), 2);\n"
            "}\n"
        ),
    },
    # 7. C1 + C5: split_off + btreemap_range
    {
        "id": "v17_comp_07_c1_c5_splitoff_btreerange",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "fn cut_back(xs: &mut Vec<i32>, k: usize) -> Vec<i32> { let b: Vec<i32> = xs[k..]; b }\n"
            "fn span_sum(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> i32 { m[lo..=hi].map(|(_, &v)| v).sum() }\n"
            "fn main() {\n"
            "    let mut v = vec![10, 20, 30]; assert_eq!(cut_back(&mut v, 1), vec![20, 30]); assert_eq!(v, vec![10]);\n"
            "    let m = BTreeMap::from([(1, 4), (3, 6), (7, 9)]); assert_eq!(span_sum(&m, 1, 5), 10); assert_eq!(span_sum(&m, 3, 7), 15);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "fn cut_back(xs: &mut Vec<i32>, k: usize) -> Vec<i32> { let b: Vec<i32> = xs.split_off(k); b }\n"
            "fn span_sum(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> i32 { m.range(lo..=hi).map(|(_, &v)| v).sum() }\n"
            "fn main() {\n"
            "    let mut v = vec![10, 20, 30]; assert_eq!(cut_back(&mut v, 1), vec![20, 30]); assert_eq!(v, vec![10]);\n"
            "    let m = BTreeMap::from([(1, 4), (3, 6), (7, 9)]); assert_eq!(span_sum(&m, 1, 5), 10); assert_eq!(span_sum(&m, 3, 7), 15);\n"
            "}\n"
        ),
    },
    # 8. C1 + C5: rotate_left + binaryheap_peek_mut
    {
        "id": "v17_comp_08_c1_c5_rotate_peekmut",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::collections::BinaryHeap;\n"
            "fn shift_left(xs: &mut [i32], k: usize) { xs.rotate(k); }\n"
            "fn trim_top(h: &mut BinaryHeap<i32>, d: i32) { if let Some(mx) = h.peek() { *mx -= d; } }\n"
            "fn main() {\n"
            "    let mut a = [4, 5, 6]; shift_left(&mut a, 2); assert_eq!(a, [6, 4, 5]);\n"
            "    let mut h = BinaryHeap::from([5, 16, 9]); trim_top(&mut h, 10); assert_eq!(h.pop(), Some(9));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BinaryHeap;\n"
            "fn shift_left(xs: &mut [i32], k: usize) { xs.rotate_left(k); }\n"
            "fn trim_top(h: &mut BinaryHeap<i32>, d: i32) { if let Some(mut mx) = h.peek_mut() { *mx -= d; } }\n"
            "fn main() {\n"
            "    let mut a = [4, 5, 6]; shift_left(&mut a, 2); assert_eq!(a, [6, 4, 5]);\n"
            "    let mut h = BinaryHeap::from([5, 16, 9]); trim_top(&mut h, 10); assert_eq!(h.pop(), Some(9));\n"
            "}\n"
        ),
    },
    # 9. C2 + C3: move closure + try_into_array
    {
        "id": "v17_comp_09_c2_c3_moveclos_tryinto",
        "family": "comp_c2_c3",
        "buggy": (
            "fn make_mul(k: i32) -> impl Fn(i32) -> i32 { |x| x * k }\n"
            "fn to_arr3(v: Vec<i32>) -> [i32; 3] { let a: [i32; 3] = v; a }\n"
            "fn main() {\n"
            "    let f = make_mul(3); assert_eq!(f(4), 12); assert_eq!(f(7), 21);\n"
            "    assert_eq!(to_arr3(vec![1, 2, 3]), [1, 2, 3]); assert_eq!(to_arr3(vec![9, 8, 7]), [9, 8, 7]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn make_mul(k: i32) -> impl Fn(i32) -> i32 { move |x| x * k }\n"
            "fn to_arr3(v: Vec<i32>) -> [i32; 3] { let a: [i32; 3] = v.try_into().unwrap(); a }\n"
            "fn main() {\n"
            "    let f = make_mul(3); assert_eq!(f(4), 12); assert_eq!(f(7), 21);\n"
            "    assert_eq!(to_arr3(vec![1, 2, 3]), [1, 2, 3]); assert_eq!(to_arr3(vec![9, 8, 7]), [9, 8, 7]);\n"
            "}\n"
        ),
    },
    # 10. C2 + C3: str_as_bytes + io_read_cursor
    {
        "id": "v17_comp_10_c2_c3_asbytes_ioread",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::io::Cursor;\n"
            "fn nth_byte(s: &str, i: usize) -> u8 { s[i] }\n"
            "fn read_pair(raw: &[u8]) -> [u8; 2] {\n"
            "    let mut c = Cursor::new(raw); let mut buf = [0u8; 2];\n"
            "    c.read_exact(&mut buf).unwrap(); buf\n"
            "}\n"
            "fn main() {\n"
            "    assert_eq!(nth_byte(\"XYZ\", 0), b'X'); assert_eq!(nth_byte(\"XYZ\", 2), b'Z');\n"
            "    assert_eq!(read_pair(&[6, 8, 9]), [6, 8]); assert_eq!(read_pair(&[1, 2]), [1, 2]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::io::{Cursor, Read};\n"
            "fn nth_byte(s: &str, i: usize) -> u8 { s.as_bytes()[i] }\n"
            "fn read_pair(raw: &[u8]) -> [u8; 2] {\n"
            "    let mut c = Cursor::new(raw); let mut buf = [0u8; 2];\n"
            "    c.read_exact(&mut buf).unwrap(); buf\n"
            "}\n"
            "fn main() {\n"
            "    assert_eq!(nth_byte(\"XYZ\", 0), b'X'); assert_eq!(nth_byte(\"XYZ\", 2), b'Z');\n"
            "    assert_eq!(read_pair(&[6, 8, 9]), [6, 8]); assert_eq!(read_pair(&[1, 2]), [1, 2]);\n"
            "}\n"
        ),
    },
    # 11. C2 + C4: slice_join + vecdeque_make_contiguous
    {
        "id": "v17_comp_11_c2_c4_join_deque",
        "family": "comp_c2_c4",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "fn glue(ws: &[&str], d: &str) -> String { ws.concat(d) }\n"
            "fn sort_q(q: &mut VecDeque<i32>) -> &[i32] { let s: &mut [i32] = q; s.sort(); s }\n"
            "fn main() {\n"
            "    assert_eq!(glue(&[\"a\", \"b\"], \",\"), \"a,b\"); assert_eq!(glue(&[\"c\", \"d\"], \"/\"), \"c/d\");\n"
            "    let mut q = VecDeque::from([5, 1]); q.push_front(3); assert_eq!(sort_q(&mut q), &[1, 3, 5]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "fn glue(ws: &[&str], d: &str) -> String { ws.join(d) }\n"
            "fn sort_q(q: &mut VecDeque<i32>) -> &[i32] { let s: &mut [i32] = q.make_contiguous(); s.sort(); s }\n"
            "fn main() {\n"
            "    assert_eq!(glue(&[\"a\", \"b\"], \",\"), \"a,b\"); assert_eq!(glue(&[\"c\", \"d\"], \"/\"), \"c/d\");\n"
            "    let mut q = VecDeque::from([5, 1]); q.push_front(3); assert_eq!(sort_q(&mut q), &[1, 3, 5]);\n"
            "}\n"
        ),
    },
    # 12. C2 + C5: unwrap_or_else + option_get_or_insert
    {
        "id": "v17_comp_12_c2_c5_unwrapelse_getorinsert",
        "family": "comp_c2_c5",
        "buggy": (
            "fn parse_fb(s: &str) -> usize { s.parse::<usize>().unwrap_or(|_| s.len() * 2) }\n"
            "fn inc_opt(o: &mut Option<i32>, init: i32, d: i32) { let r: &mut i32 = o.or(Some(init)); *r += d; }\n"
            "fn main() {\n"
            "    assert_eq!(parse_fb(\"7\"), 7); assert_eq!(parse_fb(\"ab\"), 4); assert_eq!(parse_fb(\"wxyz\"), 8);\n"
            "    let mut o = None; inc_opt(&mut o, 10, 4); inc_opt(&mut o, 99, 3); assert_eq!(o, Some(17));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn parse_fb(s: &str) -> usize { s.parse::<usize>().unwrap_or_else(|_| s.len() * 2) }\n"
            "fn inc_opt(o: &mut Option<i32>, init: i32, d: i32) { let r: &mut i32 = o.get_or_insert(init); *r += d; }\n"
            "fn main() {\n"
            "    assert_eq!(parse_fb(\"7\"), 7); assert_eq!(parse_fb(\"ab\"), 4); assert_eq!(parse_fb(\"wxyz\"), 8);\n"
            "    let mut o = None; inc_opt(&mut o, 10, 4); inc_opt(&mut o, 99, 3); assert_eq!(o, Some(17));\n"
            "}\n"
        ),
    },
    # 13. C3 + C4: path_with_extension + generic resize_with
    {
        "id": "v17_comp_13_c3_c4_pathext_resizegen",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::path::{Path, PathBuf};\n"
            "fn ext_to(p: &Path, e: &str) -> PathBuf { p.set_extension(e) }\n"
            "fn pad<T, F: FnMut() -> T>(v: &mut Vec<T>, n: usize, mut f: F) { v.resize(n, f()); }\n"
            "fn main() {\n"
            "    assert_eq!(ext_to(Path::new(\"a.c\"), \"o\"), PathBuf::from(\"a.o\")); assert_eq!(ext_to(Path::new(\"b.c\"), \"s\"), PathBuf::from(\"b.s\"));\n"
            "    struct Cell(i32); let mut cs = Vec::new(); pad(&mut cs, 3, || Cell(4)); assert_eq!(cs.len(), 3); assert_eq!(cs[2].0, 4);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::path::{Path, PathBuf};\n"
            "fn ext_to(p: &Path, e: &str) -> PathBuf { p.with_extension(e) }\n"
            "fn pad<T, F: FnMut() -> T>(v: &mut Vec<T>, n: usize, f: F) { v.resize_with(n, f); }\n"
            "fn main() {\n"
            "    assert_eq!(ext_to(Path::new(\"a.c\"), \"o\"), PathBuf::from(\"a.o\")); assert_eq!(ext_to(Path::new(\"b.c\"), \"s\"), PathBuf::from(\"b.s\"));\n"
            "    struct Cell(i32); let mut cs = Vec::new(); pad(&mut cs, 3, || Cell(4)); assert_eq!(cs.len(), 3); assert_eq!(cs[2].0, 4);\n"
            "}\n"
        ),
    },
    # 14. C3 + C5: nonzero + generic rc_try_unwrap
    {
        "id": "v17_comp_14_c3_c5_nonzero_rcunwrap",
        "family": "comp_c3_c5",
        "buggy": (
            "use std::num::NonZeroU32;\n"
            "use std::rc::Rc;\n"
            "fn make_nz(x: u32) -> NonZeroU32 { let n: NonZeroU32 = x; n }\n"
            "fn take_rc<T>(r: Rc<T>) -> T { let t: T = r; t }\n"
            "fn main() {\n"
            "    struct Tok(u32); assert_eq!(make_nz(6).get(), 6); assert_eq!(make_nz(11).get(), 11);\n"
            "    assert_eq!(take_rc(Rc::new(Tok(7))).0, 7); assert_eq!(take_rc(Rc::new(Tok(15))).0, 15);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::num::NonZeroU32;\n"
            "use std::rc::Rc;\n"
            "fn make_nz(x: u32) -> NonZeroU32 { let n: NonZeroU32 = NonZeroU32::new(x).unwrap(); n }\n"
            "fn take_rc<T>(r: Rc<T>) -> T { let t: T = Rc::try_unwrap(r).ok().unwrap(); t }\n"
            "fn main() {\n"
            "    struct Tok(u32); assert_eq!(make_nz(6).get(), 6); assert_eq!(make_nz(11).get(), 11);\n"
            "    assert_eq!(take_rc(Rc::new(Tok(7))).0, 7); assert_eq!(take_rc(Rc::new(Tok(15))).0, 15);\n"
            "}\n"
        ),
    },
    # 15. C3 + C5: try_into_array + btreemap_range
    {
        "id": "v17_comp_15_c3_c5_tryinto_btreerange",
        "family": "comp_c3_c5",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "fn to_pair(s: &[u8]) -> [u8; 2] { let a: [u8; 2] = s; a }\n"
            "fn count_span(m: &BTreeMap<i32, i32>, a: i32, b: i32) -> usize { m[a..=b].count() }\n"
            "fn main() {\n"
            "    assert_eq!(to_pair(&[3, 4]), [3, 4]); assert_eq!(to_pair(&[8, 9]), [8, 9]);\n"
            "    let m = BTreeMap::from([(1, 1), (4, 4), (7, 7)]); assert_eq!(count_span(&m, 1, 5), 2); assert_eq!(count_span(&m, 4, 7), 2);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "fn to_pair(s: &[u8]) -> [u8; 2] { let a: [u8; 2] = s.try_into().unwrap(); a }\n"
            "fn count_span(m: &BTreeMap<i32, i32>, a: i32, b: i32) -> usize { m.range(a..=b).count() }\n"
            "fn main() {\n"
            "    assert_eq!(to_pair(&[3, 4]), [3, 4]); assert_eq!(to_pair(&[8, 9]), [8, 9]);\n"
            "    let m = BTreeMap::from([(1, 1), (4, 4), (7, 7)]); assert_eq!(count_span(&m, 1, 5), 2); assert_eq!(count_span(&m, 4, 7), 2);\n"
            "}\n"
        ),
    },
    # 16. C4 + C5: sort_by + binaryheap_peek_mut
    {
        "id": "v17_comp_16_c4_c5_sortby_peekmut",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::collections::BinaryHeap;\n"
            "fn desc(xs: &mut [i32]) { xs.sort(|a, b| b.cmp(a)); }\n"
            "fn add_peak(h: &mut BinaryHeap<i32>, d: i32) { if let Some(t) = h.peek() { *t += d; } }\n"
            "fn main() {\n"
            "    let mut v = [3, 7, i32::MIN]; desc(&mut v); assert_eq!(v, [7, 3, i32::MIN]);\n"
            "    let mut h = BinaryHeap::from([2, 10, 8]); add_peak(&mut h, -5); assert_eq!(h.pop(), Some(8));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BinaryHeap;\n"
            "fn desc(xs: &mut [i32]) { xs.sort_by(|a, b| b.cmp(a)); }\n"
            "fn add_peak(h: &mut BinaryHeap<i32>, d: i32) { if let Some(mut t) = h.peek_mut() { *t += d; } }\n"
            "fn main() {\n"
            "    let mut v = [3, 7, i32::MIN]; desc(&mut v); assert_eq!(v, [7, 3, i32::MIN]);\n"
            "    let mut h = BinaryHeap::from([2, 10, 8]); add_peak(&mut h, -5); assert_eq!(h.pop(), Some(8));\n"
            "}\n"
        ),
    },
]

# =============================================================================
# 6 LENGTH-MATCHED STRUCT/IMPL MULTI-INPUT `OOD_UNTRAINED` FAMILIES (0 overlap with V17 cycles!)
# =============================================================================
RAW_V17_OOD_UNTRAINED: List[Dict] = [
    {
        "id": "v17_u01_partialeq_derive",
        "family": "ood_v17_partialeq_derive",
        "buggy": (
            "#[derive(Debug)]\n"
            "struct Point2 { x: i32, y: i32 }\n"
            "impl Point2 {\n"
            "    fn matches(&self, other: &Self) -> bool { self == other }\n"
            "}\n"
            "fn main() { let a = Point2 { x: 2, y: 5 }; let b = Point2 { x: 2, y: 5 }; let c = Point2 { x: 3, y: 5 }; assert!(a.matches(&b)); assert!(!a.matches(&c)); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Debug, PartialEq)]\n"
            "struct Point2 { x: i32, y: i32 }\n"
            "impl Point2 {\n"
            "    fn matches(&self, other: &Self) -> bool { self == other }\n"
            "}\n"
            "fn main() { let a = Point2 { x: 2, y: 5 }; let b = Point2 { x: 2, y: 5 }; let c = Point2 { x: 3, y: 5 }; assert!(a.matches(&b)); assert!(!a.matches(&c)); }\n"
        ),
    },
    {
        "id": "v17_u02_default_derive",
        "family": "ood_v17_default_derive",
        "buggy": (
            "struct Metrics { hits: u32, misses: u32 }\n"
            "impl Metrics {\n"
            "    fn fresh() -> Self { Self::default() }\n"
            "    fn total(&self) -> u32 { self.hits + self.misses }\n"
            "}\n"
            "fn main() { let m = Metrics::fresh(); assert_eq!(m.total(), 0); let mut n = Metrics::fresh(); n.hits = 4; assert_eq!(n.total(), 4); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Default)]\n"
            "struct Metrics { hits: u32, misses: u32 }\n"
            "impl Metrics {\n"
            "    fn fresh() -> Self { Self::default() }\n"
            "    fn total(&self) -> u32 { self.hits + self.misses }\n"
            "}\n"
            "fn main() { let m = Metrics::fresh(); assert_eq!(m.total(), 0); let mut n = Metrics::fresh(); n.hits = 4; assert_eq!(n.total(), 4); }\n"
        ),
    },
    {
        "id": "v17_u03_string_into_bytes",
        "family": "ood_v17_string_into_bytes",
        "buggy": (
            "struct RawMsg { text: String }\n"
            "impl RawMsg {\n"
            "    fn into_wire(self) -> Vec<u8> {\n"
            "        let out: Vec<u8> = self.text;\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(RawMsg { text: \"AB\".into() }.into_wire(), vec![65, 66]); assert_eq!(RawMsg { text: \"01\".into() }.into_wire(), vec![48, 49]); }\n"
        ),
        "_oracle_gold": (
            "struct RawMsg { text: String }\n"
            "impl RawMsg {\n"
            "    fn into_wire(self) -> Vec<u8> {\n"
            "        let out: Vec<u8> = self.text.into_bytes();\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(RawMsg { text: \"AB\".into() }.into_wire(), vec![65, 66]); assert_eq!(RawMsg { text: \"01\".into() }.into_wire(), vec![48, 49]); }\n"
        ),
    },
    {
        "id": "v17_u04_option_zip_pair",
        "family": "ood_v17_option_zip_pair",
        "buggy": (
            "struct PairJoin { a: Option<i32>, b: Option<i32> }\n"
            "impl PairJoin {\n"
            "    fn both(self) -> Option<(i32, i32)> {\n"
            "        (self.a, self.b)\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(PairJoin { a: Some(2), b: Some(5) }.both(), Some((2, 5))); assert_eq!(PairJoin { a: Some(2), b: None }.both(), None); }\n"
        ),
        "_oracle_gold": (
            "struct PairJoin { a: Option<i32>, b: Option<i32> }\n"
            "impl PairJoin {\n"
            "    fn both(self) -> Option<(i32, i32)> {\n"
            "        self.a.zip(self.b)\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(PairJoin { a: Some(2), b: Some(5) }.both(), Some((2, 5))); assert_eq!(PairJoin { a: Some(2), b: None }.both(), None); }\n"
        ),
    },
    {
        "id": "v17_u05_option_copied_first",
        "family": "ood_v17_option_copied_first",
        "buggy": (
            "struct HeadRead { items: Vec<i32> }\n"
            "impl HeadRead {\n"
            "    fn head_val(&self) -> Option<i32> {\n"
            "        self.items.first()\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(HeadRead { items: vec![9, 4] }.head_val(), Some(9)); assert_eq!(HeadRead { items: vec![] }.head_val(), None); }\n"
        ),
        "_oracle_gold": (
            "struct HeadRead { items: Vec<i32> }\n"
            "impl HeadRead {\n"
            "    fn head_val(&self) -> Option<i32> {\n"
            "        self.items.first().copied()\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(HeadRead { items: vec![9, 4] }.head_val(), Some(9)); assert_eq!(HeadRead { items: vec![] }.head_val(), None); }\n"
        ),
    },
    {
        "id": "v17_u06_bool_then_some",
        "family": "ood_v17_bool_then_some",
        "buggy": (
            "struct GateVal { enabled: bool }\n"
            "impl GateVal {\n"
            "    fn emit(&self, v: i32) -> Option<i32> {\n"
            "        self.enabled.then(v)\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(GateVal { enabled: true }.emit(7), Some(7)); assert_eq!(GateVal { enabled: false }.emit(7), None); }\n"
        ),
        "_oracle_gold": (
            "struct GateVal { enabled: bool }\n"
            "impl GateVal {\n"
            "    fn emit(&self, v: i32) -> Option<i32> {\n"
            "        self.enabled.then_some(v)\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(GateVal { enabled: true }.emit(7), Some(7)); assert_eq!(GateVal { enabled: false }.emit(7), None); }\n"
        ),
    },
]


def _verify_one(t: Dict, tmpdir: Path, require_multi_err: bool = False) -> Dict:
    b_src = t["buggy"]
    g_src = t["_oracle_gold"]
    req_asserts = extract_main_asserts(b_src)
    req_main = extract_main_body_norm(b_src)
    req_calls = extract_required_helper_calls(b_src)
    req_markers = extract_v7_type_markers(b_src)
    assert req_asserts and req_main, f"{t['id']} missing main/asserts"
    ok_b, st_b, err_b = compile_and_run_verified(b_src, tmpdir, f"v17b_{t['id']}")
    assert (not ok_b) and st_b == "compile", f"{t['id']} buggy did not fail compile: {st_b} {err_b[:120]}"
    if require_multi_err:
        err_headers = re.findall(r"^error(?:\[E\d{4}\])?:", err_b, flags=re.M)
        assert len(err_headers) >= 2, f"{t['id']} must emit >=2 simultaneous rustc errors, got {len(err_headers)}:\n{err_b}"
    ok_g, st_g, err_g = compile_and_run_verified(
        g_src,
        tmpdir,
        f"v17g_{t['id']}",
        required_asserts=req_asserts,
        required_main_norm=req_main,
        required_helper_calls=req_calls,
        required_type_markers=req_markers,
    )
    assert ok_g, f"{t['id']} oracle gold failed ({st_g}): {err_g[:260]}"
    return {
        "id": t["id"],
        "family": t["family"],
        "buggy_src": b_src,
        "rustc_err": concise_rustc_diag(err_b),
        "rustc_full_err": err_b,
        "error_codes": extract_error_codes(err_b),
        "required_asserts": req_asserts,
        "required_main_norm": req_main,
        "required_helper_calls": req_calls,
        "required_type_markers": req_markers,
        "skeleton": normalize_rust_skeleton(b_src),
    }


def load_verified_v17_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 162 hardened multi-input V17 tasks + prove 162/162 unique & 0/1306 skeleton overlap vs V8..V16!"""
    raw_cycles = {**RAW_V17_CYCLES_1_TO_3, **RAW_V17_CYCLES_4_TO_5}
    cycles: Dict[int, Dict[str, List[Dict]]] = {}
    all_discover, all_gv, all_test = [], [], []
    trained_families = set()

    for cyc in (1, 2, 3, 4, 5):
        cycles[cyc] = {}
        for split in ("discover", "gate_val", "test"):
            verified = [_verify_one(t, tmpdir) for t in raw_cycles[cyc][split]]
            cycles[cyc][split] = verified
            for vt in verified:
                trained_families.add(vt["family"])
        all_discover.extend(cycles[cyc]["discover"])
        all_gv.extend(cycles[cyc]["gate_val"])
        all_test.extend(cycles[cyc]["test"])

    comp_2bug = [_verify_one(t, tmpdir, require_multi_err=True) for t in RAW_V17_COMPOSITIONAL_2BUG_16]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V17_OOD_UNTRAINED]
    ood_families = {u["family"] for u in ood_untrained}
    for u in ood_untrained:
        assert u["family"] not in trained_families, f"OOD_UNTRAINED family leak: {u['family']}"

    ov_gv_n, ov_gv_hits = verify_zero_skeleton_overlap(all_discover, all_gv)
    ov_test_n, ov_test_hits = verify_zero_skeleton_overlap(all_discover, all_test)
    ov_comp_n, ov_comp_hits = verify_zero_skeleton_overlap(all_discover, comp_2bug)
    ov_ood_n, ov_ood_hits = verify_zero_skeleton_overlap(all_discover, ood_untrained)
    ov_gv_test_n, ov_gv_test_hits = verify_zero_skeleton_overlap(all_gv, all_test)

    all_tasks = all_discover + all_gv + all_test + comp_2bug + ood_untrained
    unique_sk = len({t["skeleton"] for t in all_tasks})
    assert ov_gv_n == 0, f"DISCOVER vs GATE_VAL overlap: {ov_gv_hits}"
    assert ov_test_n == 0, f"DISCOVER vs TEST overlap: {ov_test_hits}"
    assert ov_comp_n == 0, f"DISCOVER vs COMP2BUG overlap: {ov_comp_hits}"
    assert ov_ood_n == 0, f"DISCOVER vs OOD overlap: {ov_ood_hits}"
    assert ov_gv_test_n == 0, f"GATE_VAL vs TEST overlap: {ov_gv_test_hits}"
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V17: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark skeleton virginity check against ALL 1,306 prior tasks in V8..V16!
    prior_skeletons = set()
    prior_count = 0
    for raw_c in (
        RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5,
        RAW_V9_CYCLES_1_TO_3, RAW_V9_CYCLES_4_TO_5,
        RAW_V10_CYCLES_1_TO_3, RAW_V10_CYCLES_4_TO_5,
        RAW_V11_CYCLES_1_TO_3, RAW_V11_CYCLES_4_TO_5,
        RAW_V12_CYCLES_1_TO_3, RAW_V12_CYCLES_4_TO_5,
        RAW_V13_CYCLES_1_TO_3, RAW_V13_CYCLES_4_TO_5,
        RAW_V14_CYCLES_1_TO_3, RAW_V14_CYCLES_4_TO_5,
        RAW_V15_CYCLES_1_TO_3, RAW_V15_CYCLES_4_TO_5,
        RAW_V16_CYCLES_1_TO_3, RAW_V16_CYCLES_4_TO_5,
    ):
        for c in raw_c.values():
            for sp in ("discover", "gate_val", "test"):
                for t in c[sp]:
                    prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
                    prior_count += 1
    for raw_extra in (
        RAW_V8_OOD_UNTRAINED,
        RAW_V9_OOD_UNTRAINED,
        RAW_V10_COMPOSITIONAL_2BUG, RAW_V10_OOD_UNTRAINED,
        RAW_V11_COMPOSITIONAL_2BUG, RAW_V11_OOD_UNTRAINED,
        RAW_V12_COMPOSITIONAL_2BUG, RAW_V12_OOD_UNTRAINED,
        RAW_V13_COMPOSITIONAL_2BUG, RAW_V13_OOD_UNTRAINED,
        RAW_V14_COMPOSITIONAL_2BUG, RAW_V14_OOD_UNTRAINED,
        RAW_V15_COMPOSITIONAL_2BUG_16, RAW_V15_OOD_UNTRAINED,
        RAW_V16_COMPOSITIONAL_2BUG_16, RAW_V16_OOD_UNTRAINED,
    ):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            prior_count += 1

    v17_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    assert len(v17_vs_prior_hits) == 0, f"V17 vs V8..V16 ({prior_count} tasks) skeleton overlap: {v17_vs_prior_hits}"

    kl_calib = load_verified_v9_kl_calib(tmpdir)

    return {
        "cycles": cycles,
        "all_discover": all_discover,
        "all_gate_val": all_gv,
        "all_test": all_test,
        "comp_2bug": comp_2bug,
        "ood_untrained": ood_untrained,
        "kl_rust_calib": kl_calib,
        "skeleton_checks": {
            "discover_vs_gate_val": ov_gv_n,
            "discover_vs_held_out_test": ov_test_n,
            "discover_vs_comp_2bug": ov_comp_n,
            "discover_vs_ood_untrained": ov_ood_n,
            "gate_val_vs_held_out_test": ov_gv_test_n,
            "v17_vs_v8_to_v16_skeleton_overlap": len(v17_vs_prior_hits),
            "v17_cycle_families_count": len(trained_families),
            "v17_ood_families_count": len(ood_families),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v17_benchmark(Path(td))
        print("V17 HARDENED MULTI-INPUT 162-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG (all >= 2 simultaneous rustc errors):", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
