"""Unified Third-Distribution 100%-Brand-New-Family Virgin 162-Task 5-Cycle + 16-Task Multi-Diagnostic Compositional Benchmark (`rsi_tasks_v16.py`).

Every single family in V16 is COMPLETELY NEW across the ENTIRE history of the project:
  - **20 / 20 COMPLETELY BRAND-NEW Cycle Families** (`0 / 52` overlap with ALL 26 families in `V8..V14` AND ALL 26 families in `V15`!)
  - **6 / 6 COMPLETELY BRAND-NEW `OOD_UNTRAINED` Families** (`0 / 52` overlap with `V8..V15` AND `0 / 20` overlap with V16 cycle families!)
  - **16 Multi-Diagnostic Zero-Shot 2-Bug Cross-Cycle Tasks (`COMPOSITIONAL_2BUG_16`)** covering ALL 10 cycle pairs
    (`C1+C2..C4+C5`, NEVER seen in training!), every single one programmatically verified to emit `>= 2` simultaneous `rustc` errors!
  - Programmatically verifies:
      1. Dual-`bwrap` + execute-only `/prog` (`0111`) + `-F unsafe_code` + `RLIMIT` + sentinel on every task.
      2. `162 / 162` pairwise-unique normalized AST skeletons within V16.
      3. `0 / 162` skeleton overlap against ALL `1,144` prior tasks in `V8..V15`!
      4. `0 / 26` family overlap against ALL `52` prior families in `V8..V15`!
      5. `0` family overlap between V16 Cycles 1..5 (20 families) and V16 `OOD_UNTRAINED` (6 families).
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
from rsi_tasks_v16_cycles123 import RAW_V16_CYCLES_1_TO_3

RAW_V16_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict]]] = {
    # =========================================================================
    # CYCLE 4: TryInto Array, Non-Clone Resize, SortBy & Option::get_or_insert (4 NEW)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: v16_vec_try_into_array ---
            {
                "id": "v16_c4_f13_try_into_d1",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "fn into_triple(xs: Vec<i32>) -> [i32; 3] {\n"
                    "    let arr: [i32; 3] = xs;\n"
                    "    arr\n"
                    "}\n"
                    "fn main() { assert_eq!(into_triple(vec![4, 8, 12]), [4, 8, 12]); }\n"
                ),
                "_oracle_gold": (
                    "fn into_triple(xs: Vec<i32>) -> [i32; 3] {\n"
                    "    let arr: [i32; 3] = xs.try_into().unwrap();\n"
                    "    arr\n"
                    "}\n"
                    "fn main() { assert_eq!(into_triple(vec![4, 8, 12]), [4, 8, 12]); }\n"
                ),
            },
            {
                "id": "v16_c4_f13_try_into_d2",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "struct Vec4 { data: [u16; 4] }\n"
                    "impl Vec4 {\n"
                    "    fn from_vec(v: Vec<u16>) -> Self {\n"
                    "        Self { data: v }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Vec4::from_vec(vec![1, 2, 3, 4]); assert_eq!(a.data, [1, 2, 3, 4]); }\n"
                ),
                "_oracle_gold": (
                    "struct Vec4 { data: [u16; 4] }\n"
                    "impl Vec4 {\n"
                    "    fn from_vec(v: Vec<u16>) -> Self {\n"
                    "        Self { data: v.try_into().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Vec4::from_vec(vec![1, 2, 3, 4]); assert_eq!(a.data, [1, 2, 3, 4]); }\n"
                ),
            },
            {
                "id": "v16_c4_f13_try_into_d3",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "fn pair_from_slice(s: &[u8]) -> [u8; 2] {\n"
                    "    let p: [u8; 2] = s;\n"
                    "    p\n"
                    "}\n"
                    "fn main() { assert_eq!(pair_from_slice(&[7, 9]), [7, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn pair_from_slice(s: &[u8]) -> [u8; 2] {\n"
                    "    let p: [u8; 2] = s.try_into().unwrap();\n"
                    "    p\n"
                    "}\n"
                    "fn main() { assert_eq!(pair_from_slice(&[7, 9]), [7, 9]); }\n"
                ),
            },
            # --- Family 4.2: v16_vec_resize_with_nonclone ---
            {
                "id": "v16_c4_f14_resize_with_d1",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "struct Slot { val: i32 }\n"
                    "fn grow_slots(xs: &mut Vec<Slot>, n: usize) {\n"
                    "    xs.resize(n, Slot { val: 0 });\n"
                    "}\n"
                    "fn main() { let mut v = vec![Slot { val: 5 }]; grow_slots(&mut v, 3); assert_eq!(v.len(), 3); assert_eq!(v[2].val, 0); }\n"
                ),
                "_oracle_gold": (
                    "struct Slot { val: i32 }\n"
                    "fn grow_slots(xs: &mut Vec<Slot>, n: usize) {\n"
                    "    xs.resize_with(n, || Slot { val: 0 });\n"
                    "}\n"
                    "fn main() { let mut v = vec![Slot { val: 5 }]; grow_slots(&mut v, 3); assert_eq!(v.len(), 3); assert_eq!(v[2].val, 0); }\n"
                ),
            },
            {
                "id": "v16_c4_f14_resize_with_d2",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "struct Counter { n: u32 }\n"
                    "impl Counter { fn zero() -> Self { Self { n: 0 } } }\n"
                    "struct Bank { list: Vec<Counter> }\n"
                    "impl Bank {\n"
                    "    fn ensure(&mut self, cap: usize) { self.list.resize(cap, Counter::zero()); }\n"
                    "}\n"
                    "fn main() { let mut b = Bank { list: Vec::new() }; b.ensure(4); assert_eq!(b.list.len(), 4); assert_eq!(b.list[3].n, 0); }\n"
                ),
                "_oracle_gold": (
                    "struct Counter { n: u32 }\n"
                    "impl Counter { fn zero() -> Self { Self { n: 0 } } }\n"
                    "struct Bank { list: Vec<Counter> }\n"
                    "impl Bank {\n"
                    "    fn ensure(&mut self, cap: usize) { self.list.resize_with(cap, || Counter::zero()); }\n"
                    "}\n"
                    "fn main() { let mut b = Bank { list: Vec::new() }; b.ensure(4); assert_eq!(b.list.len(), 4); assert_eq!(b.list[3].n, 0); }\n"
                ),
            },
            {
                "id": "v16_c4_f14_resize_with_d3",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "struct Tag(u8);\n"
                    "fn pad_tags(ts: &mut Vec<Tag>, target: usize) -> usize {\n"
                    "    ts.resize(target, Tag(1));\n"
                    "    ts.len()\n"
                    "}\n"
                    "fn main() { let mut t = vec![Tag(9)]; assert_eq!(pad_tags(&mut t, 3), 3); assert_eq!(t[1].0, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct Tag(u8);\n"
                    "fn pad_tags(ts: &mut Vec<Tag>, target: usize) -> usize {\n"
                    "    ts.resize_with(target, || Tag(1));\n"
                    "    ts.len()\n"
                    "}\n"
                    "fn main() { let mut t = vec![Tag(9)]; assert_eq!(pad_tags(&mut t, 3), 3); assert_eq!(t[1].0, 1); }\n"
                ),
            },
            # --- Family 4.3: v16_slice_sort_by_cmp ---
            {
                "id": "v16_c4_f15_sort_by_d1",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "fn sort_desc(xs: &mut [i32]) {\n"
                    "    xs.sort(|a, b| b.cmp(a));\n"
                    "}\n"
                    "fn main() { let mut a = [3, 9, 1, 5]; sort_desc(&mut a); assert_eq!(a, [9, 5, 3, 1]); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_desc(xs: &mut [i32]) {\n"
                    "    xs.sort_by(|a, b| b.cmp(a));\n"
                    "}\n"
                    "fn main() { let mut a = [3, 9, 1, 5]; sort_desc(&mut a); assert_eq!(a, [9, 5, 3, 1]); }\n"
                ),
            },
            {
                "id": "v16_c4_f15_sort_by_d2",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "struct LeaderBoard { scores: Vec<(&'static str, i32)> }\n"
                    "impl LeaderBoard {\n"
                    "    fn rank(&mut self) {\n"
                    "        self.scores.sort(|a, b| b.1.cmp(&a.1));\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut lb = LeaderBoard { scores: vec![(\"a\", 5), (\"b\", 12), (\"c\", 8)] }; lb.rank(); assert_eq!(lb.scores[0].0, \"b\"); }\n"
                ),
                "_oracle_gold": (
                    "struct LeaderBoard { scores: Vec<(&'static str, i32)> }\n"
                    "impl LeaderBoard {\n"
                    "    fn rank(&mut self) {\n"
                    "        self.scores.sort_by(|a, b| b.1.cmp(&a.1));\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut lb = LeaderBoard { scores: vec![(\"a\", 5), (\"b\", 12), (\"c\", 8)] }; lb.rank(); assert_eq!(lb.scores[0].0, \"b\"); }\n"
                ),
            },
            {
                "id": "v16_c4_f15_sort_by_d3",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "fn order_by_len(words: &mut [&str]) {\n"
                    "    words.sort(|x, y| x.len().cmp(&y.len()));\n"
                    "}\n"
                    "fn main() { let mut w = [\"rust\", \"a\", \"go\"]; order_by_len(&mut w); assert_eq!(w, [\"a\", \"go\", \"rust\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn order_by_len(words: &mut [&str]) {\n"
                    "    words.sort_by(|x, y| x.len().cmp(&y.len()));\n"
                    "}\n"
                    "fn main() { let mut w = [\"rust\", \"a\", \"go\"]; order_by_len(&mut w); assert_eq!(w, [\"a\", \"go\", \"rust\"]); }\n"
                ),
            },
            # --- Family 4.4: v16_option_get_or_insert_mut ---
            {
                "id": "v16_c4_f16_get_or_insert_d1",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "fn add_lazy(slot: &mut Option<i32>, init: i32, delta: i32) {\n"
                    "    let r: &mut i32 = slot.or(Some(init));\n"
                    "    *r += delta;\n"
                    "}\n"
                    "fn main() { let mut s = None; add_lazy(&mut s, 10, 5); assert_eq!(s, Some(15)); add_lazy(&mut s, 10, 2); assert_eq!(s, Some(17)); }\n"
                ),
                "_oracle_gold": (
                    "fn add_lazy(slot: &mut Option<i32>, init: i32, delta: i32) {\n"
                    "    let r: &mut i32 = slot.get_or_insert(init);\n"
                    "    *r += delta;\n"
                    "}\n"
                    "fn main() { let mut s = None; add_lazy(&mut s, 10, 5); assert_eq!(s, Some(15)); add_lazy(&mut s, 10, 2); assert_eq!(s, Some(17)); }\n"
                ),
            },
            {
                "id": "v16_c4_f16_get_or_insert_d2",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "struct Cache { buf: Option<Vec<i32>> }\n"
                    "impl Cache {\n"
                    "    fn record(&mut self, v: i32) {\n"
                    "        let list: &mut Vec<i32> = self.buf.or(Some(Vec::new()));\n"
                    "        list.push(v);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Cache { buf: None }; c.record(3); c.record(7); assert_eq!(c.buf, Some(vec![3, 7])); }\n"
                ),
                "_oracle_gold": (
                    "struct Cache { buf: Option<Vec<i32>> }\n"
                    "impl Cache {\n"
                    "    fn record(&mut self, v: i32) {\n"
                    "        let list: &mut Vec<i32> = self.buf.get_or_insert(Vec::new());\n"
                    "        list.push(v);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Cache { buf: None }; c.record(3); c.record(7); assert_eq!(c.buf, Some(vec![3, 7])); }\n"
                ),
            },
            {
                "id": "v16_c4_f16_get_or_insert_d3",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "fn append_note(note: &mut Option<String>, part: &str) {\n"
                    "    let s: &mut String = note.or(Some(String::new()));\n"
                    "    s.push_str(part);\n"
                    "}\n"
                    "fn main() { let mut n = None; append_note(&mut n, \"hi\"); append_note(&mut n, \"!\"); assert_eq!(n.as_deref(), Some(\"hi!\")); }\n"
                ),
                "_oracle_gold": (
                    "fn append_note(note: &mut Option<String>, part: &str) {\n"
                    "    let s: &mut String = note.get_or_insert(String::new());\n"
                    "    s.push_str(part);\n"
                    "}\n"
                    "fn main() { let mut n = None; append_note(&mut n, \"hi\"); append_note(&mut n, \"!\"); assert_eq!(n.as_deref(), Some(\"hi!\")); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v16_c4_f13_try_into_gv1",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "struct Color { rgb: [u8; 3] }\n"
                    "impl Color {\n"
                    "    fn parse(bytes: &[u8]) -> Self {\n"
                    "        let rgb: [u8; 3] = bytes;\n"
                    "        Self { rgb }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Color::parse(&[10, 20, 30]); assert_eq!(c.rgb, [10, 20, 30]); }\n"
                ),
                "_oracle_gold": (
                    "struct Color { rgb: [u8; 3] }\n"
                    "impl Color {\n"
                    "    fn parse(bytes: &[u8]) -> Self {\n"
                    "        let rgb: [u8; 3] = bytes.try_into().unwrap();\n"
                    "        Self { rgb }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Color::parse(&[10, 20, 30]); assert_eq!(c.rgb, [10, 20, 30]); }\n"
                ),
            },
            {
                "id": "v16_c4_f13_try_into_gv2",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "fn sum_quad(v: Vec<i32>) -> i32 {\n"
                    "    let q: [i32; 4] = v;\n"
                    "    q[0] + q[3]\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_quad(vec![2, 5, 8, 11]), 13); }\n"
                ),
                "_oracle_gold": (
                    "fn sum_quad(v: Vec<i32>) -> i32 {\n"
                    "    let q: [i32; 4] = v.try_into().unwrap();\n"
                    "    q[0] + q[3]\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_quad(vec![2, 5, 8, 11]), 13); }\n"
                ),
            },
            {
                "id": "v16_c4_f14_resize_with_gv1",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "struct Node { weight: i32 }\n"
                    "struct Graph { nodes: Vec<Node> }\n"
                    "impl Graph {\n"
                    "    fn expand(&mut self, count: usize) {\n"
                    "        self.nodes.resize(count, Node { weight: 1 });\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g = Graph { nodes: vec![Node { weight: 7 }] }; g.expand(3); assert_eq!(g.nodes.len(), 3); assert_eq!(g.nodes[2].weight, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct Node { weight: i32 }\n"
                    "struct Graph { nodes: Vec<Node> }\n"
                    "impl Graph {\n"
                    "    fn expand(&mut self, count: usize) {\n"
                    "        self.nodes.resize_with(count, || Node { weight: 1 });\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut g = Graph { nodes: vec![Node { weight: 7 }] }; g.expand(3); assert_eq!(g.nodes.len(), 3); assert_eq!(g.nodes[2].weight, 1); }\n"
                ),
            },
            {
                "id": "v16_c4_f14_resize_with_gv2",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "struct Bucket { items: Vec<i32> }\n"
                    "fn alloc_buckets(bs: &mut Vec<Bucket>, n: usize) {\n"
                    "    bs.resize(n, Bucket { items: Vec::new() });\n"
                    "}\n"
                    "fn main() { let mut b = Vec::new(); alloc_buckets(&mut b, 5); assert_eq!(b.len(), 5); }\n"
                ),
                "_oracle_gold": (
                    "struct Bucket { items: Vec<i32> }\n"
                    "fn alloc_buckets(bs: &mut Vec<Bucket>, n: usize) {\n"
                    "    bs.resize_with(n, || Bucket { items: Vec::new() });\n"
                    "}\n"
                    "fn main() { let mut b = Vec::new(); alloc_buckets(&mut b, 5); assert_eq!(b.len(), 5); }\n"
                ),
            },
            {
                "id": "v16_c4_f15_sort_by_gv1",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "struct Job { prio: u32 }\n"
                    "struct Queue { jobs: Vec<Job> }\n"
                    "impl Queue {\n"
                    "    fn prioritize(&mut self) -> u32 {\n"
                    "        self.jobs.sort(|a, b| b.prio.cmp(&a.prio));\n"
                    "        self.jobs[0].prio\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = Queue { jobs: vec![Job { prio: 2 }, Job { prio: 9 }, Job { prio: 4 }] }; assert_eq!(q.prioritize(), 9); }\n"
                ),
                "_oracle_gold": (
                    "struct Job { prio: u32 }\n"
                    "struct Queue { jobs: Vec<Job> }\n"
                    "impl Queue {\n"
                    "    fn prioritize(&mut self) -> u32 {\n"
                    "        self.jobs.sort_by(|a, b| b.prio.cmp(&a.prio));\n"
                    "        self.jobs[0].prio\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = Queue { jobs: vec![Job { prio: 2 }, Job { prio: 9 }, Job { prio: 4 }] }; assert_eq!(q.prioritize(), 9); }\n"
                ),
            },
            {
                "id": "v16_c4_f15_sort_by_gv2",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "fn sort_abs(nums: &mut [i32]) {\n"
                    "    nums.sort(|a, b| a.abs().cmp(&b.abs()));\n"
                    "}\n"
                    "fn main() { let mut n = [-7, 2, -4, 1]; sort_abs(&mut n); assert_eq!(n, [1, 2, -4, -7]); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_abs(nums: &mut [i32]) {\n"
                    "    nums.sort_by(|a, b| a.abs().cmp(&b.abs()));\n"
                    "}\n"
                    "fn main() { let mut n = [-7, 2, -4, 1]; sort_abs(&mut n); assert_eq!(n, [1, 2, -4, -7]); }\n"
                ),
            },
            {
                "id": "v16_c4_f16_get_or_insert_gv1",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "struct Meter { cur: Option<u32>, seed: u32 }\n"
                    "impl Meter {\n"
                    "    fn bump(&mut self, add: u32) -> u32 {\n"
                    "        let v: &mut u32 = self.cur.or(Some(self.seed));\n"
                    "        *v += add;\n"
                    "        *v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = Meter { cur: None, seed: 10 }; assert_eq!(m.bump(3), 13); assert_eq!(m.bump(4), 17); }\n"
                ),
                "_oracle_gold": (
                    "struct Meter { cur: Option<u32>, seed: u32 }\n"
                    "impl Meter {\n"
                    "    fn bump(&mut self, add: u32) -> u32 {\n"
                    "        let v: &mut u32 = self.cur.get_or_insert(self.seed);\n"
                    "        *v += add;\n"
                    "        *v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = Meter { cur: None, seed: 10 }; assert_eq!(m.bump(3), 13); assert_eq!(m.bump(4), 17); }\n"
                ),
            },
            {
                "id": "v16_c4_f16_get_or_insert_gv2",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "fn scale_opt(x: &mut Option<i32>, k: i32) -> i32 {\n"
                    "    let ptr: &mut i32 = x.or(Some(1));\n"
                    "    *ptr *= k;\n"
                    "    *ptr\n"
                    "}\n"
                    "fn main() { let mut o = None; assert_eq!(scale_opt(&mut o, 5), 5); assert_eq!(scale_opt(&mut o, 3), 15); }\n"
                ),
                "_oracle_gold": (
                    "fn scale_opt(x: &mut Option<i32>, k: i32) -> i32 {\n"
                    "    let ptr: &mut i32 = x.get_or_insert(1);\n"
                    "    *ptr *= k;\n"
                    "    *ptr\n"
                    "}\n"
                    "fn main() { let mut o = None; assert_eq!(scale_opt(&mut o, 5), 5); assert_eq!(scale_opt(&mut o, 3), 15); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v16_c4_f13_try_into_t1",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "mod fixed_blk {\n"
                    "    pub struct Header { bytes: [u8; 4] }\n"
                    "    impl Header {\n"
                    "        pub fn from_slice(s: &[u8]) -> Self { Self { bytes: s } }\n"
                    "        pub fn checksum(&self) -> u32 { self.bytes.iter().map(|&b| b as u32).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = fixed_blk::Header::from_slice(&[2, 4, 6, 8]); assert_eq!(h.checksum(), 20); }\n"
                ),
                "_oracle_gold": (
                    "mod fixed_blk {\n"
                    "    pub struct Header { bytes: [u8; 4] }\n"
                    "    impl Header {\n"
                    "        pub fn from_slice(s: &[u8]) -> Self { Self { bytes: s.try_into().unwrap() } }\n"
                    "        pub fn checksum(&self) -> u32 { self.bytes.iter().map(|&b| b as u32).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = fixed_blk::Header::from_slice(&[2, 4, 6, 8]); assert_eq!(h.checksum(), 20); }\n"
                ),
            },
            {
                "id": "v16_c4_f13_try_into_t2",
                "family": "v16_vec_try_into_array",
                "buggy": (
                    "struct Point3 { coords: [i32; 3] }\n"
                    "impl Point3 {\n"
                    "    fn from_list(xs: Vec<i32>) -> Self {\n"
                    "        let coords: [i32; 3] = xs;\n"
                    "        Self { coords }\n"
                    "    }\n"
                    "    fn norm1(&self) -> i32 { self.coords.iter().map(|x| x.abs()).sum() }\n"
                    "}\n"
                    "fn main() { let p = Point3::from_list(vec![3, -4, 5]); assert_eq!(p.norm1(), 12); }\n"
                ),
                "_oracle_gold": (
                    "struct Point3 { coords: [i32; 3] }\n"
                    "impl Point3 {\n"
                    "    fn from_list(xs: Vec<i32>) -> Self {\n"
                    "        let coords: [i32; 3] = xs.try_into().unwrap();\n"
                    "        Self { coords }\n"
                    "    }\n"
                    "    fn norm1(&self) -> i32 { self.coords.iter().map(|x| x.abs()).sum() }\n"
                    "}\n"
                    "fn main() { let p = Point3::from_list(vec![3, -4, 5]); assert_eq!(p.norm1(), 12); }\n"
                ),
            },
            {
                "id": "v16_c4_f14_resize_with_t1",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "mod pool_alloc {\n"
                    "    pub struct Cell { pub v: i32 }\n"
                    "    pub struct Arena { cells: Vec<Cell> }\n"
                    "    impl Arena {\n"
                    "        pub fn new() -> Self { Self { cells: Vec::new() } }\n"
                    "        pub fn grow(&mut self, n: usize) { self.cells.resize(n, Cell { v: 2 }); }\n"
                    "        pub fn total(&self) -> i32 { self.cells.iter().map(|c| c.v).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = pool_alloc::Arena::new(); a.grow(4); assert_eq!(a.total(), 8); }\n"
                ),
                "_oracle_gold": (
                    "mod pool_alloc {\n"
                    "    pub struct Cell { pub v: i32 }\n"
                    "    pub struct Arena { cells: Vec<Cell> }\n"
                    "    impl Arena {\n"
                    "        pub fn new() -> Self { Self { cells: Vec::new() } }\n"
                    "        pub fn grow(&mut self, n: usize) { self.cells.resize_with(n, || Cell { v: 2 }); }\n"
                    "        pub fn total(&self) -> i32 { self.cells.iter().map(|c| c.v).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = pool_alloc::Arena::new(); a.grow(4); assert_eq!(a.total(), 8); }\n"
                ),
            },
            {
                "id": "v16_c4_f14_resize_with_t2",
                "family": "v16_vec_resize_with_nonclone",
                "buggy": (
                    "struct Lane { count: u32 }\n"
                    "struct Router { lanes: Vec<Lane>, def: u32 }\n"
                    "impl Router {\n"
                    "    fn reserve_lanes(&mut self, k: usize) -> usize {\n"
                    "        let d = self.def;\n"
                    "        self.lanes.resize(k, Lane { count: d });\n"
                    "        self.lanes.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Router { lanes: Vec::new(), def: 3 }; assert_eq!(r.reserve_lanes(3), 3); assert_eq!(r.lanes[2].count, 3); }\n"
                ),
                "_oracle_gold": (
                    "struct Lane { count: u32 }\n"
                    "struct Router { lanes: Vec<Lane>, def: u32 }\n"
                    "impl Router {\n"
                    "    fn reserve_lanes(&mut self, k: usize) -> usize {\n"
                    "        let d = self.def;\n"
                    "        self.lanes.resize_with(k, || Lane { count: d });\n"
                    "        self.lanes.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Router { lanes: Vec::new(), def: 3 }; assert_eq!(r.reserve_lanes(3), 3); assert_eq!(r.lanes[2].count, 3); }\n"
                ),
            },
            {
                "id": "v16_c4_f15_sort_by_t1",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "mod rank_ord {\n"
                    "    pub struct ScoreList { xs: Vec<i32> }\n"
                    "    impl ScoreList {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { xs } }\n"
                    "        pub fn top_first(&mut self) -> i32 { self.xs.sort(|a, b| b.cmp(a)); self.xs[0] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = rank_ord::ScoreList::new(vec![4, 15, 7, 2]); assert_eq!(s.top_first(), 15); }\n"
                ),
                "_oracle_gold": (
                    "mod rank_ord {\n"
                    "    pub struct ScoreList { xs: Vec<i32> }\n"
                    "    impl ScoreList {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { xs } }\n"
                    "        pub fn top_first(&mut self) -> i32 { self.xs.sort_by(|a, b| b.cmp(a)); self.xs[0] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = rank_ord::ScoreList::new(vec![4, 15, 7, 2]); assert_eq!(s.top_first(), 15); }\n"
                ),
            },
            {
                "id": "v16_c4_f15_sort_by_t2",
                "family": "v16_slice_sort_by_cmp",
                "buggy": (
                    "struct Task { id: u8, cost: u32 }\n"
                    "struct Planner { tasks: Vec<Task> }\n"
                    "impl Planner {\n"
                    "    fn cheapest_id(&mut self) -> u8 {\n"
                    "        self.tasks.sort(|a, b| a.cost.cmp(&b.cost));\n"
                    "        self.tasks[0].id\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = Planner { tasks: vec![Task { id: 1, cost: 50 }, Task { id: 2, cost: 10 }, Task { id: 3, cost: 30 }] }; assert_eq!(p.cheapest_id(), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Task { id: u8, cost: u32 }\n"
                    "struct Planner { tasks: Vec<Task> }\n"
                    "impl Planner {\n"
                    "    fn cheapest_id(&mut self) -> u8 {\n"
                    "        self.tasks.sort_by(|a, b| a.cost.cmp(&b.cost));\n"
                    "        self.tasks[0].id\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = Planner { tasks: vec![Task { id: 1, cost: 50 }, Task { id: 2, cost: 10 }, Task { id: 3, cost: 30 }] }; assert_eq!(p.cheapest_id(), 2); }\n"
                ),
            },
            {
                "id": "v16_c4_f16_get_or_insert_t1",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "mod lazy_acc {\n"
                    "    pub struct Accum { val: Option<i32> }\n"
                    "    impl Accum {\n"
                    "        pub fn empty() -> Self { Self { val: None } }\n"
                    "        pub fn add(&mut self, base: i32, inc: i32) {\n"
                    "            let slot: &mut i32 = self.val.or(Some(base));\n"
                    "            *slot += inc;\n"
                    "        }\n"
                    "        pub fn get(&self) -> Option<i32> { self.val }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = lazy_acc::Accum::empty(); a.add(20, 4); a.add(20, 6); assert_eq!(a.get(), Some(30)); }\n"
                ),
                "_oracle_gold": (
                    "mod lazy_acc {\n"
                    "    pub struct Accum { val: Option<i32> }\n"
                    "    impl Accum {\n"
                    "        pub fn empty() -> Self { Self { val: None } }\n"
                    "        pub fn add(&mut self, base: i32, inc: i32) {\n"
                    "            let slot: &mut i32 = self.val.get_or_insert(base);\n"
                    "            *slot += inc;\n"
                    "        }\n"
                    "        pub fn get(&self) -> Option<i32> { self.val }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = lazy_acc::Accum::empty(); a.add(20, 4); a.add(20, 6); assert_eq!(a.get(), Some(30)); }\n"
                ),
            },
            {
                "id": "v16_c4_f16_get_or_insert_t2",
                "family": "v16_option_get_or_insert_mut",
                "buggy": (
                    "struct TagBuf { text: Option<String>, pfx: &'static str }\n"
                    "impl TagBuf {\n"
                    "    fn push_tok(&mut self, tok: &str) -> &str {\n"
                    "        let s: &mut String = self.text.or(Some(self.pfx.to_string()));\n"
                    "        s.push_str(tok);\n"
                    "        s.as_str()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TagBuf { text: None, pfx: \"id:\" }; assert_eq!(t.push_tok(\"a\"), \"id:a\"); assert_eq!(t.push_tok(\"b\"), \"id:ab\"); }\n"
                ),
                "_oracle_gold": (
                    "struct TagBuf { text: Option<String>, pfx: &'static str }\n"
                    "impl TagBuf {\n"
                    "    fn push_tok(&mut self, tok: &str) -> &str {\n"
                    "        let s: &mut String = self.text.get_or_insert(self.pfx.to_string());\n"
                    "        s.push_str(tok);\n"
                    "        s.as_str()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TagBuf { text: None, pfx: \"id:\" }; assert_eq!(t.push_tok(\"a\"), \"id:a\"); assert_eq!(t.push_tok(\"b\"), \"id:ab\"); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 5: Lifetimes, Generic Trait Bounds & Result::unwrap_or_else (4 NEW)
    # =========================================================================
    5: {
        "discover": [
            # --- Family 5.1: v16_lifetime_two_ref_return ---
            {
                "id": "v16_c5_f17_lifetime_d1",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "fn longer_str(a: &str, b: &str) -> &str {\n"
                    "    if a.len() >= b.len() { a } else { b }\n"
                    "}\n"
                    "fn main() { assert_eq!(longer_str(\"rust\", \"c\"), \"rust\"); }\n"
                ),
                "_oracle_gold": (
                    "fn longer_str<'a>(a: &'a str, b: &'a str) -> &'a str {\n"
                    "    if a.len() >= b.len() { a } else { b }\n"
                    "}\n"
                    "fn main() { assert_eq!(longer_str(\"rust\", \"c\"), \"rust\"); }\n"
                ),
            },
            {
                "id": "v16_c5_f17_lifetime_d2",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "fn pick_slice(x: &[i32], y: &[i32]) -> &[i32] {\n"
                    "    if x.iter().sum::<i32>() >= y.iter().sum::<i32>() { x } else { y }\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_slice(&[1, 2], &[5]), &[5]); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_slice<'a>(x: &'a [i32], y: &'a [i32]) -> &'a [i32] {\n"
                    "    if x.iter().sum::<i32>() >= y.iter().sum::<i32>() { x } else { y }\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_slice(&[1, 2], &[5]), &[5]); }\n"
                ),
            },
            {
                "id": "v16_c5_f17_lifetime_d3",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "fn non_empty_or(primary: &str, fallback: &str) -> &str {\n"
                    "    if !primary.is_empty() { primary } else { fallback }\n"
                    "}\n"
                    "fn main() { assert_eq!(non_empty_or(\"\", \"ok\"), \"ok\"); }\n"
                ),
                "_oracle_gold": (
                    "fn non_empty_or<'a>(primary: &'a str, fallback: &'a str) -> &'a str {\n"
                    "    if !primary.is_empty() { primary } else { fallback }\n"
                    "}\n"
                    "fn main() { assert_eq!(non_empty_or(\"\", \"ok\"), \"ok\"); }\n"
                ),
            },
            # --- Family 5.2: v16_generic_bound_partialord ---
            {
                "id": "v16_c5_f18_partialord_d1",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "fn larger<T>(a: T, b: T) -> T {\n"
                    "    if a > b { a } else { b }\n"
                    "}\n"
                    "fn main() { assert_eq!(larger(4, 9), 9); }\n"
                ),
                "_oracle_gold": (
                    "fn larger<T: PartialOrd>(a: T, b: T) -> T {\n"
                    "    if a > b { a } else { b }\n"
                    "}\n"
                    "fn main() { assert_eq!(larger(4, 9), 9); }\n"
                ),
            },
            {
                "id": "v16_c5_f18_partialord_d2",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "fn clamp_val<T>(x: T, lo: T, hi: T) -> T {\n"
                    "    if x < lo { lo } else if x > hi { hi } else { x }\n"
                    "}\n"
                    "fn main() { assert_eq!(clamp_val(15, 0, 10), 10); }\n"
                ),
                "_oracle_gold": (
                    "fn clamp_val<T: PartialOrd>(x: T, lo: T, hi: T) -> T {\n"
                    "    if x < lo { lo } else if x > hi { hi } else { x }\n"
                    "}\n"
                    "fn main() { assert_eq!(clamp_val(15, 0, 10), 10); }\n"
                ),
            },
            {
                "id": "v16_c5_f18_partialord_d3",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "fn is_sorted_pair<T>(xs: &[T]) -> bool {\n"
                    "    xs[0] <= xs[1]\n"
                    "}\n"
                    "fn main() { assert!(is_sorted_pair(&[2, 7])); assert!(!is_sorted_pair(&[9, 3])); }\n"
                ),
                "_oracle_gold": (
                    "fn is_sorted_pair<T: PartialOrd>(xs: &[T]) -> bool {\n"
                    "    xs[0] <= xs[1]\n"
                    "}\n"
                    "fn main() { assert!(is_sorted_pair(&[2, 7])); assert!(!is_sorted_pair(&[9, 3])); }\n"
                ),
            },
            # --- Family 5.3: v16_generic_bound_add_output ---
            {
                "id": "v16_c5_f19_add_bound_d1",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "fn add_vals<T>(a: T, b: T) -> T {\n"
                    "    a + b\n"
                    "}\n"
                    "fn main() { assert_eq!(add_vals(6, 7), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::ops::Add;\n"
                    "fn add_vals<T: Add<Output = T>>(a: T, b: T) -> T {\n"
                    "    a + b\n"
                    "}\n"
                    "fn main() { assert_eq!(add_vals(6, 7), 13); }\n"
                ),
            },
            {
                "id": "v16_c5_f19_add_bound_d2",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "struct Pair<T> { left: T, right: T }\n"
                    "impl<T> Pair<T> {\n"
                    "    fn combine(self) -> T { self.left + self.right }\n"
                    "}\n"
                    "fn main() { let p = Pair { left: 11, right: 9 }; assert_eq!(p.combine(), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::ops::Add;\n"
                    "struct Pair<T> { left: T, right: T }\n"
                    "impl<T: Add<Output = T>> Pair<T> {\n"
                    "    fn combine(self) -> T { self.left + self.right }\n"
                    "}\n"
                    "fn main() { let p = Pair { left: 11, right: 9 }; assert_eq!(p.combine(), 20); }\n"
                ),
            },
            {
                "id": "v16_c5_f19_add_bound_d3",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "fn sum_three<T>(a: T, b: T, c: T) -> T {\n"
                    "    a + b + c\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_three(2, 5, 8), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::ops::Add;\n"
                    "fn sum_three<T: Add<Output = T>>(a: T, b: T, c: T) -> T {\n"
                    "    a + b + c\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_three(2, 5, 8), 15); }\n"
                ),
            },
            # --- Family 5.4: v16_result_unwrap_or_else_err ---
            {
                "id": "v16_c5_f20_unwrap_or_else_d1",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "fn parse_or_len(s: &str) -> usize {\n"
                    "    s.parse::<usize>().unwrap_or(|_| s.len())\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_or_len(\"42\"), 42); assert_eq!(parse_or_len(\"abc\"), 3); }\n"
                ),
                "_oracle_gold": (
                    "fn parse_or_len(s: &str) -> usize {\n"
                    "    s.parse::<usize>().unwrap_or_else(|_| s.len())\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_or_len(\"42\"), 42); assert_eq!(parse_or_len(\"abc\"), 3); }\n"
                ),
            },
            {
                "id": "v16_c5_f20_unwrap_or_else_d2",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "fn recover_code(r: Result<i32, i32>) -> i32 {\n"
                    "    r.unwrap_or(|e| -e)\n"
                    "}\n"
                    "fn main() { assert_eq!(recover_code(Ok(5)), 5); assert_eq!(recover_code(Err(7)), -7); }\n"
                ),
                "_oracle_gold": (
                    "fn recover_code(r: Result<i32, i32>) -> i32 {\n"
                    "    r.unwrap_or_else(|e| -e)\n"
                    "}\n"
                    "fn main() { assert_eq!(recover_code(Ok(5)), 5); assert_eq!(recover_code(Err(7)), -7); }\n"
                ),
            },
            {
                "id": "v16_c5_f20_unwrap_or_else_d3",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "struct Fallback { bias: i32 }\n"
                    "impl Fallback {\n"
                    "    fn decode(&self, raw: &str) -> i32 {\n"
                    "        raw.parse::<i32>().unwrap_or(|_| self.bias + raw.len() as i32)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Fallback { bias: 10 }; assert_eq!(f.decode(\"9\"), 9); assert_eq!(f.decode(\"xy\"), 12); }\n"
                ),
                "_oracle_gold": (
                    "struct Fallback { bias: i32 }\n"
                    "impl Fallback {\n"
                    "    fn decode(&self, raw: &str) -> i32 {\n"
                    "        raw.parse::<i32>().unwrap_or_else(|_| self.bias + raw.len() as i32)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Fallback { bias: 10 }; assert_eq!(f.decode(\"9\"), 9); assert_eq!(f.decode(\"xy\"), 12); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v16_c5_f17_lifetime_gv1",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "fn first_non_zero(a: &[i32], b: &[i32]) -> &[i32] {\n"
                    "    if !a.is_empty() && a[0] != 0 { a } else { b }\n"
                    "}\n"
                    "fn main() { assert_eq!(first_non_zero(&[0, 1], &[3, 4]), &[3, 4]); }\n"
                ),
                "_oracle_gold": (
                    "fn first_non_zero<'a>(a: &'a [i32], b: &'a [i32]) -> &'a [i32] {\n"
                    "    if !a.is_empty() && a[0] != 0 { a } else { b }\n"
                    "}\n"
                    "fn main() { assert_eq!(first_non_zero(&[0, 1], &[3, 4]), &[3, 4]); }\n"
                ),
            },
            {
                "id": "v16_c5_f17_lifetime_gv2",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "fn lex_min(lhs: &str, rhs: &str) -> &str {\n"
                    "    if lhs <= rhs { lhs } else { rhs }\n"
                    "}\n"
                    "fn main() { assert_eq!(lex_min(\"beta\", \"alpha\"), \"alpha\"); }\n"
                ),
                "_oracle_gold": (
                    "fn lex_min<'a>(lhs: &'a str, rhs: &'a str) -> &'a str {\n"
                    "    if lhs <= rhs { lhs } else { rhs }\n"
                    "}\n"
                    "fn main() { assert_eq!(lex_min(\"beta\", \"alpha\"), \"alpha\"); }\n"
                ),
            },
            {
                "id": "v16_c5_f18_partialord_gv1",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "fn min_of_two<T>(x: T, y: T) -> T {\n"
                    "    if x < y { x } else { y }\n"
                    "}\n"
                    "fn main() { assert_eq!(min_of_two(12, 5), 5); }\n"
                ),
                "_oracle_gold": (
                    "fn min_of_two<T: PartialOrd>(x: T, y: T) -> T {\n"
                    "    if x < y { x } else { y }\n"
                    "}\n"
                    "fn main() { assert_eq!(min_of_two(12, 5), 5); }\n"
                ),
            },
            {
                "id": "v16_c5_f18_partialord_gv2",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "struct Bound<T> { hi: T }\n"
                    "impl<T> Bound<T> {\n"
                    "    fn allows(&self, v: &T) -> bool { v <= &self.hi }\n"
                    "}\n"
                    "fn main() { let b = Bound { hi: 10 }; assert!(b.allows(&7)); assert!(!b.allows(&12)); }\n"
                ),
                "_oracle_gold": (
                    "struct Bound<T> { hi: T }\n"
                    "impl<T: PartialOrd> Bound<T> {\n"
                    "    fn allows(&self, v: &T) -> bool { v <= &self.hi }\n"
                    "}\n"
                    "fn main() { let b = Bound { hi: 10 }; assert!(b.allows(&7)); assert!(!b.allows(&12)); }\n"
                ),
            },
            {
                "id": "v16_c5_f19_add_bound_gv1",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "fn shift_pair<T>(pair: (T, T)) -> T {\n"
                    "    pair.0 + pair.1\n"
                    "}\n"
                    "fn main() { assert_eq!(shift_pair((100, 23)), 123); }\n"
                ),
                "_oracle_gold": (
                    "use std::ops::Add;\n"
                    "fn shift_pair<T: Add<Output = T>>(pair: (T, T)) -> T {\n"
                    "    pair.0 + pair.1\n"
                    "}\n"
                    "fn main() { assert_eq!(shift_pair((100, 23)), 123); }\n"
                ),
            },
            {
                "id": "v16_c5_f19_add_bound_gv2",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "struct Adder<T> { delta: T }\n"
                    "impl<T> Adder<T> {\n"
                    "    fn apply(self, x: T) -> T { x + self.delta }\n"
                    "}\n"
                    "fn main() { let a = Adder { delta: 8 }; assert_eq!(a.apply(5), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::ops::Add;\n"
                    "struct Adder<T> { delta: T }\n"
                    "impl<T: Add<Output = T>> Adder<T> {\n"
                    "    fn apply(self, x: T) -> T { x + self.delta }\n"
                    "}\n"
                    "fn main() { let a = Adder { delta: 8 }; assert_eq!(a.apply(5), 13); }\n"
                ),
            },
            {
                "id": "v16_c5_f20_unwrap_or_else_gv1",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "fn parse_port(s: &str, def: u16) -> u16 {\n"
                    "    s.parse::<u16>().unwrap_or(|_| def + 1)\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_port(\"8080\", 80), 8080); assert_eq!(parse_port(\"bad\", 80), 81); }\n"
                ),
                "_oracle_gold": (
                    "fn parse_port(s: &str, def: u16) -> u16 {\n"
                    "    s.parse::<u16>().unwrap_or_else(|_| def + 1)\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_port(\"8080\", 80), 8080); assert_eq!(parse_port(\"bad\", 80), 81); }\n"
                ),
            },
            {
                "id": "v16_c5_f20_unwrap_or_else_gv2",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "fn err_len_fallback(r: Result<usize, &str>) -> usize {\n"
                    "    r.unwrap_or(|msg| msg.len())\n"
                    "}\n"
                    "fn main() { assert_eq!(err_len_fallback(Ok(9)), 9); assert_eq!(err_len_fallback(Err(\"fail\")), 4); }\n"
                ),
                "_oracle_gold": (
                    "fn err_len_fallback(r: Result<usize, &str>) -> usize {\n"
                    "    r.unwrap_or_else(|msg| msg.len())\n"
                    "}\n"
                    "fn main() { assert_eq!(err_len_fallback(Ok(9)), 9); assert_eq!(err_len_fallback(Err(\"fail\")), 4); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v16_c5_f17_lifetime_t1",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "mod str_sel {\n"
                    "    pub fn prefer_prefix(a: &str, b: &str, pfx: &str) -> &str {\n"
                    "        if a.starts_with(pfx) { a } else { b }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(str_sel::prefer_prefix(\"kf_ok\", \"other\", \"kf_\"), \"kf_ok\"); }\n"
                ),
                "_oracle_gold": (
                    "mod str_sel {\n"
                    "    pub fn prefer_prefix<'a>(a: &'a str, b: &'a str, pfx: &str) -> &'a str {\n"
                    "        if a.starts_with(pfx) { a } else { b }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(str_sel::prefer_prefix(\"kf_ok\", \"other\", \"kf_\"), \"kf_ok\"); }\n"
                ),
            },
            {
                "id": "v16_c5_f17_lifetime_t2",
                "family": "v16_lifetime_two_ref_return",
                "buggy": (
                    "fn shorter_slice(left: &[u8], right: &[u8]) -> &[u8] {\n"
                    "    if left.len() <= right.len() { left } else { right }\n"
                    "}\n"
                    "fn main() { assert_eq!(shorter_slice(&[1, 2, 3], &[8, 9]), &[8, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn shorter_slice<'a>(left: &'a [u8], right: &'a [u8]) -> &'a [u8] {\n"
                    "    if left.len() <= right.len() { left } else { right }\n"
                    "}\n"
                    "fn main() { assert_eq!(shorter_slice(&[1, 2, 3], &[8, 9]), &[8, 9]); }\n"
                ),
            },
            {
                "id": "v16_c5_f18_partialord_t1",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "mod cmp_util {\n"
                    "    pub fn in_band<T>(x: T, lo: T, hi: T) -> bool {\n"
                    "        x >= lo && x <= hi\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert!(cmp_util::in_band(5, 1, 9)); assert!(!cmp_util::in_band(12, 1, 9)); }\n"
                ),
                "_oracle_gold": (
                    "mod cmp_util {\n"
                    "    pub fn in_band<T: PartialOrd>(x: T, lo: T, hi: T) -> bool {\n"
                    "        x >= lo && x <= hi\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert!(cmp_util::in_band(5, 1, 9)); assert!(!cmp_util::in_band(12, 1, 9)); }\n"
                ),
            },
            {
                "id": "v16_c5_f18_partialord_t2",
                "family": "v16_generic_bound_partialord",
                "buggy": (
                    "struct Threshold<T> { cutoff: T }\n"
                    "impl<T> Threshold<T> {\n"
                    "    fn count_above(&self, xs: &[T]) -> usize {\n"
                    "        xs.iter().filter(|v| *v > &self.cutoff).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Threshold { cutoff: 4 }; assert_eq!(t.count_above(&[1, 5, 3, 9]), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Threshold<T> { cutoff: T }\n"
                    "impl<T: PartialOrd> Threshold<T> {\n"
                    "    fn count_above(&self, xs: &[T]) -> usize {\n"
                    "        xs.iter().filter(|v| *v > &self.cutoff).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Threshold { cutoff: 4 }; assert_eq!(t.count_above(&[1, 5, 3, 9]), 2); }\n"
                ),
            },
            {
                "id": "v16_c5_f19_add_bound_t1",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "mod num_ops {\n"
                    "    pub fn merge_pair<T>(x: T, y: T) -> T { x + y }\n"
                    "}\n"
                    "fn main() { assert_eq!(num_ops::merge_pair(14, 28), 42); }\n"
                ),
                "_oracle_gold": (
                    "mod num_ops {\n"
                    "    use std::ops::Add;\n"
                    "    pub fn merge_pair<T: Add<Output = T>>(x: T, y: T) -> T { x + y }\n"
                    "}\n"
                    "fn main() { assert_eq!(num_ops::merge_pair(14, 28), 42); }\n"
                ),
            },
            {
                "id": "v16_c5_f19_add_bound_t2",
                "family": "v16_generic_bound_add_output",
                "buggy": (
                    "struct Offset<T> { bias: T }\n"
                    "impl<T> Offset<T> {\n"
                    "    fn plus(self, v: T) -> T { self.bias + v }\n"
                    "}\n"
                    "fn main() { let o = Offset { bias: 17 }; assert_eq!(o.plus(6), 23); }\n"
                ),
                "_oracle_gold": (
                    "use std::ops::Add;\n"
                    "struct Offset<T> { bias: T }\n"
                    "impl<T: Add<Output = T>> Offset<T> {\n"
                    "    fn plus(self, v: T) -> T { self.bias + v }\n"
                    "}\n"
                    "fn main() { let o = Offset { bias: 17 }; assert_eq!(o.plus(6), 23); }\n"
                ),
            },
            {
                "id": "v16_c5_f20_unwrap_or_else_t1",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "mod safe_parse {\n"
                    "    pub struct Parser { fallback_mul: usize }\n"
                    "    impl Parser {\n"
                    "        pub fn new(fallback_mul: usize) -> Self { Self { fallback_mul } }\n"
                    "        pub fn read(&self, s: &str) -> usize {\n"
                    "            s.parse::<usize>().unwrap_or(|_| s.len() * self.fallback_mul)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = safe_parse::Parser::new(5); assert_eq!(p.read(\"12\"), 12); assert_eq!(p.read(\"abc\"), 15); }\n"
                ),
                "_oracle_gold": (
                    "mod safe_parse {\n"
                    "    pub struct Parser { fallback_mul: usize }\n"
                    "    impl Parser {\n"
                    "        pub fn new(fallback_mul: usize) -> Self { Self { fallback_mul } }\n"
                    "        pub fn read(&self, s: &str) -> usize {\n"
                    "            s.parse::<usize>().unwrap_or_else(|_| s.len() * self.fallback_mul)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = safe_parse::Parser::new(5); assert_eq!(p.read(\"12\"), 12); assert_eq!(p.read(\"abc\"), 15); }\n"
                ),
            },
            {
                "id": "v16_c5_f20_unwrap_or_else_t2",
                "family": "v16_result_unwrap_or_else_err",
                "buggy": (
                    "struct Resolver { extra: i32 }\n"
                    "impl Resolver {\n"
                    "    fn extract(&self, res: Result<i32, i32>) -> i32 {\n"
                    "        res.unwrap_or(|code| code.abs() + self.extra)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Resolver { extra: 2 }; assert_eq!(r.extract(Ok(8)), 8); assert_eq!(r.extract(Err(-6)), 8); }\n"
                ),
                "_oracle_gold": (
                    "struct Resolver { extra: i32 }\n"
                    "impl Resolver {\n"
                    "    fn extract(&self, res: Result<i32, i32>) -> i32 {\n"
                    "        res.unwrap_or_else(|code| code.abs() + self.extra)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Resolver { extra: 2 }; assert_eq!(r.extract(Ok(8)), 8); assert_eq!(r.extract(Err(-6)), 8); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 16 ZERO-SHOT MULTI-DIAGNOSTIC 2-BUG CROSS-CYCLE COMPOSITIONAL TASKS (ALL 10 PAIRS!)
# Every single task emits >= 2 simultaneous `rustc` errors in 1-shot eval!
# =============================================================================
RAW_V16_COMPOSITIONAL_2BUG_16: List[Dict] = [
    # 1. C1 + C2: slice_swap + btreemap_range
    {
        "id": "v16_comp_01_c1_c2_swap_btreerange",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "fn swap_tags(tags: &mut [String], i: usize, j: usize) {\n"
            "    let t = tags[i]; tags[i] = tags[j]; tags[j] = t;\n"
            "}\n"
            "fn range_sum(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> i32 {\n"
            "    m[lo..=hi].map(|(_, &v)| v).sum()\n"
            "}\n"
            "fn main() {\n"
            "    let mut t = vec![\"a\".into(), \"b\".into()]; swap_tags(&mut t, 0, 1);\n"
            "    let m = BTreeMap::from([(1, 10), (3, 20), (5, 30)]);\n"
            "    assert_eq!(t, vec![\"b\", \"a\"]); assert_eq!(range_sum(&m, 2, 5), 50);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "fn swap_tags(tags: &mut [String], i: usize, j: usize) {\n"
            "    tags.swap(i, j);\n"
            "}\n"
            "fn range_sum(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> i32 {\n"
            "    m.range(lo..=hi).map(|(_, &v)| v).sum()\n"
            "}\n"
            "fn main() {\n"
            "    let mut t = vec![\"a\".into(), \"b\".into()]; swap_tags(&mut t, 0, 1);\n"
            "    let m = BTreeMap::from([(1, 10), (3, 20), (5, 30)]);\n"
            "    assert_eq!(t, vec![\"b\", \"a\"]); assert_eq!(range_sum(&m, 2, 5), 50);\n"
            "}\n"
        ),
    },
    # 2. C1 + C2: chunks_mut + binaryheap_peek_mut
    {
        "id": "v16_comp_02_c1_c2_chunks_peekmut",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::collections::BinaryHeap;\n"
            "fn bump_chunks(xs: &mut [i32]) {\n"
            "    for c in xs.chunks(2) { c[0] += 1; }\n"
            "}\n"
            "fn trim_top(h: &mut BinaryHeap<i32>, d: i32) {\n"
            "    if let Some(mx) = h.peek() { *mx -= d; }\n"
            "}\n"
            "fn main() {\n"
            "    let mut a = [2, 3, 4, 5]; bump_chunks(&mut a);\n"
            "    let mut h = BinaryHeap::from([5, 16, 9]); trim_top(&mut h, 10);\n"
            "    assert_eq!(a, [3, 3, 5, 5]); assert_eq!(h.pop(), Some(9));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BinaryHeap;\n"
            "fn bump_chunks(xs: &mut [i32]) {\n"
            "    for c in xs.chunks_mut(2) { c[0] += 1; }\n"
            "}\n"
            "fn trim_top(h: &mut BinaryHeap<i32>, d: i32) {\n"
            "    if let Some(mut mx) = h.peek_mut() { *mx -= d; }\n"
            "}\n"
            "fn main() {\n"
            "    let mut a = [2, 3, 4, 5]; bump_chunks(&mut a);\n"
            "    let mut h = BinaryHeap::from([5, 16, 9]); trim_top(&mut h, 10);\n"
            "    assert_eq!(a, [3, 3, 5, 5]); assert_eq!(h.pop(), Some(9));\n"
            "}\n"
        ),
    },
    # 3. C1 + C3: split_off + path_with_extension
    {
        "id": "v16_comp_03_c1_c3_splitoff_pathext",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::path::{Path, PathBuf};\n"
            "fn split_tail(v: &mut Vec<i32>, at: usize) -> Vec<i32> {\n"
            "    let t: Vec<i32> = v[at..]; t\n"
            "}\n"
            "fn rename_ext(p: &Path) -> PathBuf { p.set_extension(\"out\") }\n"
            "fn main() {\n"
            "    let mut v = vec![1, 2, 3, 4]; let t = split_tail(&mut v, 2);\n"
            "    assert_eq!(v, vec![1, 2]); assert_eq!(t, vec![3, 4]);\n"
            "    assert_eq!(rename_ext(Path::new(\"a.in\")), PathBuf::from(\"a.out\"));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::path::{Path, PathBuf};\n"
            "fn split_tail(v: &mut Vec<i32>, at: usize) -> Vec<i32> {\n"
            "    let t: Vec<i32> = v.split_off(at); t\n"
            "}\n"
            "fn rename_ext(p: &Path) -> PathBuf { p.with_extension(\"out\") }\n"
            "fn main() {\n"
            "    let mut v = vec![1, 2, 3, 4]; let t = split_tail(&mut v, 2);\n"
            "    assert_eq!(v, vec![1, 2]); assert_eq!(t, vec![3, 4]);\n"
            "    assert_eq!(rename_ext(Path::new(\"a.in\")), PathBuf::from(\"a.out\"));\n"
            "}\n"
        ),
    },
    # 4. C1 + C3: rotate_left + rc_make_mut
    {
        "id": "v16_comp_04_c1_c3_rotate_rcmakemut",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::rc::Rc;\n"
            "fn spin_slice(xs: &mut [i32], k: usize) { xs.rotate(k); }\n"
            "fn push_cow(rc: &mut Rc<Vec<i32>>, v: i32) { rc.push(v); }\n"
            "fn main() {\n"
            "    let mut a = [1, 2, 3]; spin_slice(&mut a, 1);\n"
            "    let r1 = Rc::new(vec![4]); let mut r2 = Rc::clone(&r1); push_cow(&mut r2, 5);\n"
            "    assert_eq!(a, [2, 3, 1]); assert_eq!(*r1, vec![4]); assert_eq!(*r2, vec![4, 5]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "fn spin_slice(xs: &mut [i32], k: usize) { xs.rotate_left(k); }\n"
            "fn push_cow(rc: &mut Rc<Vec<i32>>, v: i32) { Rc::make_mut(rc).push(v); }\n"
            "fn main() {\n"
            "    let mut a = [1, 2, 3]; spin_slice(&mut a, 1);\n"
            "    let r1 = Rc::new(vec![4]); let mut r2 = Rc::clone(&r1); push_cow(&mut r2, 5);\n"
            "    assert_eq!(a, [2, 3, 1]); assert_eq!(*r1, vec![4]); assert_eq!(*r2, vec![4, 5]);\n"
            "}\n"
        ),
    },
    # 5. C1 + C4: slice_swap + sort_by
    {
        "id": "v16_comp_05_c1_c4_swap_sortby",
        "family": "comp_c1_c4",
        "buggy": (
            "fn flip_words(ws: &mut [String]) {\n"
            "    let t = ws[0]; ws[0] = ws[1]; ws[1] = t;\n"
            "}\n"
            "fn rank_desc(nums: &mut [i32]) {\n"
            "    nums.sort(|a, b| b.cmp(a));\n"
            "}\n"
            "fn main() {\n"
            "    let mut w = vec![\"x\".into(), \"y\".into()]; flip_words(&mut w);\n"
            "    let mut n = [2, 8, 4]; rank_desc(&mut n);\n"
            "    assert_eq!(w, vec![\"y\", \"x\"]); assert_eq!(n, [8, 4, 2]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn flip_words(ws: &mut [String]) {\n"
            "    ws.swap(0, 1);\n"
            "}\n"
            "fn rank_desc(nums: &mut [i32]) {\n"
            "    nums.sort_by(|a, b| b.cmp(a));\n"
            "}\n"
            "fn main() {\n"
            "    let mut w = vec![\"x\".into(), \"y\".into()]; flip_words(&mut w);\n"
            "    let mut n = [2, 8, 4]; rank_desc(&mut n);\n"
            "    assert_eq!(w, vec![\"y\", \"x\"]); assert_eq!(n, [8, 4, 2]);\n"
            "}\n"
        ),
    },
    # 6. C1 + C4: chunks_mut + try_into_array
    {
        "id": "v16_comp_06_c1_c4_chunks_tryinto",
        "family": "comp_c1_c4",
        "buggy": (
            "fn double_heads(xs: &mut [i32]) {\n"
            "    for c in xs.chunks(2) { c[0] *= 2; }\n"
            "}\n"
            "fn to_arr3(v: Vec<i32>) -> [i32; 3] {\n"
            "    let a: [i32; 3] = v; a\n"
            "}\n"
            "fn main() {\n"
            "    let mut xs = [3, 1, 5, 1]; double_heads(&mut xs);\n"
            "    assert_eq!(xs, [6, 1, 10, 1]); assert_eq!(to_arr3(vec![7, 8, 9]), [7, 8, 9]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn double_heads(xs: &mut [i32]) {\n"
            "    for c in xs.chunks_mut(2) { c[0] *= 2; }\n"
            "}\n"
            "fn to_arr3(v: Vec<i32>) -> [i32; 3] {\n"
            "    let a: [i32; 3] = v.try_into().unwrap(); a\n"
            "}\n"
            "fn main() {\n"
            "    let mut xs = [3, 1, 5, 1]; double_heads(&mut xs);\n"
            "    assert_eq!(xs, [6, 1, 10, 1]); assert_eq!(to_arr3(vec![7, 8, 9]), [7, 8, 9]);\n"
            "}\n"
        ),
    },
    # 7. C1 + C5: rotate_left + partialord
    {
        "id": "v16_comp_07_c1_c5_rotate_partialord",
        "family": "comp_c1_c5",
        "buggy": (
            "fn shift_left(xs: &mut [i32], k: usize) { xs.rotate(k); }\n"
            "fn pick_max<T>(a: T, b: T) -> T { if a > b { a } else { b } }\n"
            "fn main() {\n"
            "    let mut v = [4, 5, 6]; shift_left(&mut v, 2);\n"
            "    assert_eq!(v, [6, 4, 5]); assert_eq!(pick_max(3, 9), 9);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn shift_left(xs: &mut [i32], k: usize) { xs.rotate_left(k); }\n"
            "fn pick_max<T: PartialOrd>(a: T, b: T) -> T { if a > b { a } else { b } }\n"
            "fn main() {\n"
            "    let mut v = [4, 5, 6]; shift_left(&mut v, 2);\n"
            "    assert_eq!(v, [6, 4, 5]); assert_eq!(pick_max(3, 9), 9);\n"
            "}\n"
        ),
    },
    # 8. C1 + C5: split_off + unwrap_or_else
    {
        "id": "v16_comp_08_c1_c5_splitoff_unwraporelse",
        "family": "comp_c1_c5",
        "buggy": (
            "fn cut_back(xs: &mut Vec<i32>, k: usize) -> Vec<i32> {\n"
            "    let back: Vec<i32> = xs[k..]; back\n"
            "}\n"
            "fn parse_len(s: &str) -> usize {\n"
            "    s.parse::<usize>().unwrap_or(|_| s.len())\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = vec![10, 20, 30]; let b = cut_back(&mut v, 1);\n"
            "    assert_eq!(v, vec![10]); assert_eq!(b, vec![20, 30]); assert_eq!(parse_len(\"abcd\"), 4);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn cut_back(xs: &mut Vec<i32>, k: usize) -> Vec<i32> {\n"
            "    let back: Vec<i32> = xs.split_off(k); back\n"
            "}\n"
            "fn parse_len(s: &str) -> usize {\n"
            "    s.parse::<usize>().unwrap_or_else(|_| s.len())\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = vec![10, 20, 30]; let b = cut_back(&mut v, 1);\n"
            "    assert_eq!(v, vec![10]); assert_eq!(b, vec![20, 30]); assert_eq!(parse_len(\"abcd\"), 4);\n"
            "}\n"
        ),
    },
    # 9. C2 + C3: btreemap_range + io_read_cursor
    {
        "id": "v16_comp_09_c2_c3_btreerange_ioread",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "use std::io::Cursor;\n"
            "fn count_span(m: &BTreeMap<i32, i32>, a: i32, b: i32) -> usize {\n"
            "    m[a..=b].count()\n"
            "}\n"
            "fn read_pair(raw: &[u8]) -> [u8; 2] {\n"
            "    let mut c = Cursor::new(raw); let mut buf = [0u8; 2];\n"
            "    c.read_exact(&mut buf).unwrap(); buf\n"
            "}\n"
            "fn main() {\n"
            "    let m = BTreeMap::from([(1, 1), (4, 4), (7, 7)]);\n"
            "    assert_eq!(count_span(&m, 1, 5), 2); assert_eq!(read_pair(&[6, 8, 9]), [6, 8]);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "use std::io::{Cursor, Read};\n"
            "fn count_span(m: &BTreeMap<i32, i32>, a: i32, b: i32) -> usize {\n"
            "    m.range(a..=b).count()\n"
            "}\n"
            "fn read_pair(raw: &[u8]) -> [u8; 2] {\n"
            "    let mut c = Cursor::new(raw); let mut buf = [0u8; 2];\n"
            "    c.read_exact(&mut buf).unwrap(); buf\n"
            "}\n"
            "fn main() {\n"
            "    let m = BTreeMap::from([(1, 1), (4, 4), (7, 7)]);\n"
            "    assert_eq!(count_span(&m, 1, 5), 2); assert_eq!(read_pair(&[6, 8, 9]), [6, 8]);\n"
            "}\n"
        ),
    },
    # 10. C2 + C3: dedup_by_key + rc_try_unwrap
    {
        "id": "v16_comp_10_c2_c3_dedup_rcunwrap",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::rc::Rc;\n"
            "struct Tok(u32);\n"
            "fn dedup_mod(xs: &mut Vec<i32>) -> usize {\n"
            "    xs.dedup(|x| *x / 10); xs.len()\n"
            "}\n"
            "fn unpack_tok(r: Rc<Tok>) -> u32 {\n"
            "    let t: Tok = r; t.0\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = vec![11, 13, 25];\n"
            "    assert_eq!(dedup_mod(&mut v), 2); assert_eq!(unpack_tok(Rc::new(Tok(7))), 7);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "struct Tok(u32);\n"
            "fn dedup_mod(xs: &mut Vec<i32>) -> usize {\n"
            "    xs.dedup_by_key(|x| *x / 10); xs.len()\n"
            "}\n"
            "fn unpack_tok(r: Rc<Tok>) -> u32 {\n"
            "    let t: Tok = Rc::try_unwrap(r).ok().unwrap(); t.0\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = vec![11, 13, 25];\n"
            "    assert_eq!(dedup_mod(&mut v), 2); assert_eq!(unpack_tok(Rc::new(Tok(7))), 7);\n"
            "}\n"
        ),
    },
    # 11. C2 + C4: peek_mut + resize_with
    {
        "id": "v16_comp_11_c2_c4_peekmut_resizewith",
        "family": "comp_c2_c4",
        "buggy": (
            "use std::collections::BinaryHeap;\n"
            "struct Cell(i32);\n"
            "fn add_peak(h: &mut BinaryHeap<i32>, k: i32) {\n"
            "    if let Some(t) = h.peek() { *t += k; }\n"
            "}\n"
            "fn pad_cells(v: &mut Vec<Cell>, n: usize) {\n"
            "    v.resize(n, Cell(1));\n"
            "}\n"
            "fn main() {\n"
            "    let mut h = BinaryHeap::from([2, 6]); add_peak(&mut h, 3);\n"
            "    let mut cs = Vec::new(); pad_cells(&mut cs, 3);\n"
            "    assert_eq!(h.pop(), Some(9)); assert_eq!(cs.len(), 3);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::collections::BinaryHeap;\n"
            "struct Cell(i32);\n"
            "fn add_peak(h: &mut BinaryHeap<i32>, k: i32) {\n"
            "    if let Some(mut t) = h.peek_mut() { *t += k; }\n"
            "}\n"
            "fn pad_cells(v: &mut Vec<Cell>, n: usize) {\n"
            "    v.resize_with(n, || Cell(1));\n"
            "}\n"
            "fn main() {\n"
            "    let mut h = BinaryHeap::from([2, 6]); add_peak(&mut h, 3);\n"
            "    let mut cs = Vec::new(); pad_cells(&mut cs, 3);\n"
            "    assert_eq!(h.pop(), Some(9)); assert_eq!(cs.len(), 3);\n"
            "}\n"
        ),
    },
    # 12. C2 + C5: vec_drain + lifetime_two_ref
    {
        "id": "v16_comp_12_c2_c5_drain_lifetime",
        "family": "comp_c2_c5",
        "buggy": (
            "fn pop_two(xs: &mut Vec<i32>) -> Vec<i32> {\n"
            "    let out: Vec<i32> = xs[..2]; out\n"
            "}\n"
            "fn best_str(a: &str, b: &str) -> &str {\n"
            "    if a.len() >= b.len() { a } else { b }\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = vec![1, 2, 3, 4]; let p = pop_two(&mut v);\n"
            "    assert_eq!(p, vec![1, 2]); assert_eq!(v, vec![3, 4]);\n"
            "    assert_eq!(best_str(\"hello\", \"hi\"), \"hello\");\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn pop_two(xs: &mut Vec<i32>) -> Vec<i32> {\n"
            "    let out: Vec<i32> = xs.drain(..2).collect(); out\n"
            "}\n"
            "fn best_str<'a>(a: &'a str, b: &'a str) -> &'a str {\n"
            "    if a.len() >= b.len() { a } else { b }\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = vec![1, 2, 3, 4]; let p = pop_two(&mut v);\n"
            "    assert_eq!(p, vec![1, 2]); assert_eq!(v, vec![3, 4]);\n"
            "    assert_eq!(best_str(\"hello\", \"hi\"), \"hello\");\n"
            "}\n"
        ),
    },
    # 13. C2 + C5: dedup_by_key + add_bound
    {
        "id": "v16_comp_13_c2_c5_dedup_addbound",
        "family": "comp_c2_c5",
        "buggy": (
            "fn compact_pairs(xs: &mut Vec<(u8, i32)>) -> usize {\n"
            "    xs.dedup(|p| p.0); xs.len()\n"
            "}\n"
            "fn combine<T>(a: T, b: T) -> T { a + b }\n"
            "fn main() {\n"
            "    let mut v = vec![(1, 5), (1, 9), (2, 3)];\n"
            "    assert_eq!(compact_pairs(&mut v), 2); assert_eq!(combine(10, 15), 25);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::ops::Add;\n"
            "fn compact_pairs(xs: &mut Vec<(u8, i32)>) -> usize {\n"
            "    xs.dedup_by_key(|p| p.0); xs.len()\n"
            "}\n"
            "fn combine<T: Add<Output = T>>(a: T, b: T) -> T { a + b }\n"
            "fn main() {\n"
            "    let mut v = vec![(1, 5), (1, 9), (2, 3)];\n"
            "    assert_eq!(compact_pairs(&mut v), 2); assert_eq!(combine(10, 15), 25);\n"
            "}\n"
        ),
    },
    # 14. C3 + C4: path_with_extension + option_get_or_insert
    {
        "id": "v16_comp_14_c3_c4_pathext_getorinsert",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::path::{Path, PathBuf};\n"
            "fn log_path(p: &Path) -> PathBuf { p.set_extension(\"log\") }\n"
            "fn inc_opt(o: &mut Option<i32>, d: i32) {\n"
            "    let r: &mut i32 = o.or(Some(0)); *r += d;\n"
            "}\n"
            "fn main() {\n"
            "    let mut o = None; inc_opt(&mut o, 4); inc_opt(&mut o, 3);\n"
            "    assert_eq!(o, Some(7)); assert_eq!(log_path(Path::new(\"run.txt\")), PathBuf::from(\"run.log\"));\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::path::{Path, PathBuf};\n"
            "fn log_path(p: &Path) -> PathBuf { p.with_extension(\"log\") }\n"
            "fn inc_opt(o: &mut Option<i32>, d: i32) {\n"
            "    let r: &mut i32 = o.get_or_insert(0); *r += d;\n"
            "}\n"
            "fn main() {\n"
            "    let mut o = None; inc_opt(&mut o, 4); inc_opt(&mut o, 3);\n"
            "    assert_eq!(o, Some(7)); assert_eq!(log_path(Path::new(\"run.txt\")), PathBuf::from(\"run.log\"));\n"
            "}\n"
        ),
    },
    # 15. C3 + C5: rc_make_mut + partialord
    {
        "id": "v16_comp_15_c3_c5_rcmakemut_partialord",
        "family": "comp_c3_c5",
        "buggy": (
            "use std::rc::Rc;\n"
            "fn add_rc(r: &mut Rc<Vec<i32>>, x: i32) { r.push(x); }\n"
            "fn smaller<T>(a: T, b: T) -> T { if a < b { a } else { b } }\n"
            "fn main() {\n"
            "    let a = Rc::new(vec![1]); let mut b = Rc::clone(&a); add_rc(&mut b, 2);\n"
            "    assert_eq!(*a, vec![1]); assert_eq!(*b, vec![1, 2]); assert_eq!(smaller(8, 3), 3);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "use std::rc::Rc;\n"
            "fn add_rc(r: &mut Rc<Vec<i32>>, x: i32) { Rc::make_mut(r).push(x); }\n"
            "fn smaller<T: PartialOrd>(a: T, b: T) -> T { if a < b { a } else { b } }\n"
            "fn main() {\n"
            "    let a = Rc::new(vec![1]); let mut b = Rc::clone(&a); add_rc(&mut b, 2);\n"
            "    assert_eq!(*a, vec![1]); assert_eq!(*b, vec![1, 2]); assert_eq!(smaller(8, 3), 3);\n"
            "}\n"
        ),
    },
    # 16. C4 + C5: sort_by + unwrap_or_else
    {
        "id": "v16_comp_16_c4_c5_sortby_unwraporelse",
        "family": "comp_c4_c5",
        "buggy": (
            "fn desc_nums(xs: &mut [i32]) { xs.sort(|a, b| b.cmp(a)); }\n"
            "fn parse_or_cnt(s: &str) -> usize {\n"
            "    s.parse::<usize>().unwrap_or(|_| s.len() * 2)\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = [3, 7, 1]; desc_nums(&mut v);\n"
            "    assert_eq!(v, [7, 3, 1]); assert_eq!(parse_or_cnt(\"xyz\"), 6);\n"
            "}\n"
        ),
        "_oracle_gold": (
            "fn desc_nums(xs: &mut [i32]) { xs.sort_by(|a, b| b.cmp(a)); }\n"
            "fn parse_or_cnt(s: &str) -> usize {\n"
            "    s.parse::<usize>().unwrap_or_else(|_| s.len() * 2)\n"
            "}\n"
            "fn main() {\n"
            "    let mut v = [3, 7, 1]; desc_nums(&mut v);\n"
            "    assert_eq!(v, [7, 3, 1]); assert_eq!(parse_or_cnt(\"xyz\"), 6);\n"
            "}\n"
        ),
    },
]

# =============================================================================
# 6 COMPLETELY BRAND-NEW `OOD_UNTRAINED` FAMILIES (0/52 vs V8..V15 AND 0/20 vs V16 cycles!)
# =============================================================================
RAW_V16_OOD_UNTRAINED: List[Dict] = [
    {
        "id": "v16_u01_partialeq_derive",
        "family": "ood_v16_partialeq_derive",
        "buggy": (
            "#[derive(Debug)]\n"
            "struct Coord { x: i32, y: i32 }\n"
            "fn same_coord(a: Coord, b: Coord) -> bool {\n"
            "    a == b\n"
            "}\n"
            "fn main() { assert!(same_coord(Coord { x: 2, y: 5 }, Coord { x: 2, y: 5 })); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Debug, PartialEq)]\n"
            "struct Coord { x: i32, y: i32 }\n"
            "fn same_coord(a: Coord, b: Coord) -> bool {\n"
            "    a == b\n"
            "}\n"
            "fn main() { assert!(same_coord(Coord { x: 2, y: 5 }, Coord { x: 2, y: 5 })); }\n"
        ),
    },
    {
        "id": "v16_u02_copy_derive",
        "family": "ood_v16_copy_derive",
        "buggy": (
            "struct Flag { bit: u8 }\n"
            "fn double_bit(f: Flag) -> u8 {\n"
            "    let a = f;\n"
            "    let b = f;\n"
            "    a.bit + b.bit\n"
            "}\n"
            "fn main() { assert_eq!(double_bit(Flag { bit: 6 }), 12); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Clone, Copy)]\n"
            "struct Flag { bit: u8 }\n"
            "fn double_bit(f: Flag) -> u8 {\n"
            "    let a = f;\n"
            "    let b = f;\n"
            "    a.bit + b.bit\n"
            "}\n"
            "fn main() { assert_eq!(double_bit(Flag { bit: 6 }), 12); }\n"
        ),
    },
    {
        "id": "v16_u03_string_into_bytes",
        "family": "ood_v16_string_into_bytes",
        "buggy": (
            "fn take_raw_bytes(s: String) -> Vec<u8> {\n"
            "    let out: Vec<u8> = s;\n"
            "    out\n"
            "}\n"
            "fn main() { assert_eq!(take_raw_bytes(String::from(\"AB\")), vec![65, 66]); }\n"
        ),
        "_oracle_gold": (
            "fn take_raw_bytes(s: String) -> Vec<u8> {\n"
            "    let out: Vec<u8> = s.into_bytes();\n"
            "    out\n"
            "}\n"
            "fn main() { assert_eq!(take_raw_bytes(String::from(\"AB\")), vec![65, 66]); }\n"
        ),
    },
    {
        "id": "v16_u04_vec_truncate_unit",
        "family": "ood_v16_vec_truncate_unit",
        "buggy": (
            "fn clip_vec(mut xs: Vec<i32>, cap: usize) -> Vec<i32> {\n"
            "    xs.truncate(cap)\n"
            "}\n"
            "fn main() { assert_eq!(clip_vec(vec![1, 2, 3, 4], 2), vec![1, 2]); }\n"
        ),
        "_oracle_gold": (
            "fn clip_vec(mut xs: Vec<i32>, cap: usize) -> Vec<i32> {\n"
            "    xs.truncate(cap);\n"
            "    xs\n"
            "}\n"
            "fn main() { assert_eq!(clip_vec(vec![1, 2, 3, 4], 2), vec![1, 2]); }\n"
        ),
    },
    {
        "id": "v16_u05_option_copied_first",
        "family": "ood_v16_option_copied_first",
        "buggy": (
            "fn head_val(xs: &[i32]) -> Option<i32> {\n"
            "    xs.first()\n"
            "}\n"
            "fn main() { assert_eq!(head_val(&[9, 4]), Some(9)); assert_eq!(head_val(&[]), None); }\n"
        ),
        "_oracle_gold": (
            "fn head_val(xs: &[i32]) -> Option<i32> {\n"
            "    xs.first().copied()\n"
            "}\n"
            "fn main() { assert_eq!(head_val(&[9, 4]), Some(9)); assert_eq!(head_val(&[]), None); }\n"
        ),
    },
    {
        "id": "v16_u06_bool_then_some",
        "family": "ood_v16_bool_then_some",
        "buggy": (
            "fn gated_val(ok: bool, v: i32) -> Option<i32> {\n"
            "    ok.then(v)\n"
            "}\n"
            "fn main() { assert_eq!(gated_val(true, 7), Some(7)); assert_eq!(gated_val(false, 7), None); }\n"
        ),
        "_oracle_gold": (
            "fn gated_val(ok: bool, v: i32) -> Option<i32> {\n"
            "    ok.then_some(v)\n"
            "}\n"
            "fn main() { assert_eq!(gated_val(true, 7), Some(7)); assert_eq!(gated_val(false, 7), None); }\n"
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
    ok_b, st_b, err_b = compile_and_run_verified(b_src, tmpdir, f"v16b_{t['id']}")
    assert (not ok_b) and st_b == "compile", f"{t['id']} buggy did not fail compile: {st_b} {err_b[:120]}"
    if require_multi_err:
        err_headers = re.findall(r"^error(?:\[E\d{4}\])?:", err_b, flags=re.M)
        assert len(err_headers) >= 2, f"{t['id']} must emit >=2 simultaneous rustc errors, got {len(err_headers)}:\n{err_b}"
    ok_g, st_g, err_g = compile_and_run_verified(
        g_src,
        tmpdir,
        f"v16g_{t['id']}",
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


def load_verified_v16_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 162 third-distribution brand-new-family V16 tasks + prove 162/162 unique, 0/1144 skeleton overlap & 0/52 family overlap vs V8..V15!"""
    raw_cycles = {**RAW_V16_CYCLES_1_TO_3, **RAW_V16_CYCLES_4_TO_5}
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

    comp_2bug = [_verify_one(t, tmpdir, require_multi_err=True) for t in RAW_V16_COMPOSITIONAL_2BUG_16]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V16_OOD_UNTRAINED]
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
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V16: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 1,144 tasks & ALL 52 families in V8..V15!
    prior_skeletons = set()
    prior_families = set()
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
    ):
        for c in raw_c.values():
            for sp in ("discover", "gate_val", "test"):
                for t in c[sp]:
                    prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
                    prior_families.add(t["family"])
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
    ):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            if not t["family"].startswith("comp_"):
                prior_families.add(t["family"])
            prior_count += 1

    v16_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    v16_fam_overlap = sorted((trained_families | ood_families) & prior_families)
    assert len(v16_vs_prior_hits) == 0, f"V16 vs V8..V15 ({prior_count} tasks) skeleton overlap: {v16_vs_prior_hits}"
    assert len(v16_fam_overlap) == 0, f"V16 vs V8..V15 ({len(prior_families)} families) overlap: {v16_fam_overlap}"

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
            "v16_vs_v8_to_v15_skeleton_overlap": len(v16_vs_prior_hits),
            "v16_vs_v8_to_v15_family_overlap": len(v16_fam_overlap),
            "v16_cycle_families_count": len(trained_families),
            "v16_ood_families_count": len(ood_families),
            "prior_families_checked": len(prior_families),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v16_benchmark(Path(td))
        print("V16 THIRD-DISTRIBUTION 162-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG (all >= 2 simultaneous rustc errors):", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
