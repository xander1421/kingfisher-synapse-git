"""Unified Virgin 134-Task 5-Cycle + Zero-Shot 2-Bug Compositional Benchmark (`rsi_tasks_v10.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v10_cycles123.py`, 12 families)
  - Cycles 4–5 (below, 8 families) -> 20 distinct families across 5 sequential cycles:
      * 60 DISCOVER (3 diverse contexts × 20 families)
      * 20 GATE_VAL (1 distinct context × 20 families)
      * 40 HELD_OUT_TEST (2 multi-method / multi-module contexts × 20 families)
  - `COMPOSITIONAL_2BUG_8` (8 brand-new multi-method/multi-module programs containing TWO distinct bugs
    from TWO DIFFERENT CYCLES simultaneously — NEVER seen during any single-cycle training!)
  - `OOD_UNTRAINED` (6 zero-mechanism-overlap families — 100% untouched!)
  - `DEDICATED_V9_KL_RUST_SOURCES` (12 dedicated unlabeled generic Rust programs compiled via REAL `rustc`).

Programmatically enforces:
  1. Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel on every task.
  2. `134 / 134` pairwise-unique normalized AST skeletons within V10.
  3. `0 / 134` normalized AST skeleton overlap against ALL 252 tasks in V8 (`rsi_tasks_v8.py`) + V9 (`rsi_tasks_v9.py`)!
  4. `0` family overlap between Cycles 1..5 (20 families) and `OOD_UNTRAINED` (6 families).
  5. `_oracle_gold` stripped completely before returning verified task dicts.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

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
    DEDICATED_V9_KL_RUST_SOURCES,
    RAW_V9_CYCLES_1_TO_3,
    RAW_V9_CYCLES_4_TO_5,
    RAW_V9_OOD_UNTRAINED,
    load_verified_v9_kl_calib,
)
from rsi_tasks_v10_cycles123 import RAW_V10_CYCLES_1_TO_3

RAW_V10_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Iterators, Option, Cow & Boxed Slices (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: iter_copied_collect ---
            {
                "id": "v10_c4_f13_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn keep_gt(xs: &[i32], lo: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x > lo).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_gt(&[1, 5, 2, 8], 3), vec![5, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn keep_gt(xs: &[i32], lo: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x > lo).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_gt(&[1, 5, 2, 8], 3), vec![5, 8]); }\n"
                ),
            },
            {
                "id": "v10_c4_f13_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct FilterBox { vals: Vec<i32>, mod_k: i32 }\n"
                    "impl FilterBox {\n"
                    "    fn multiples(&self) -> Vec<i32> {\n"
                    "        self.vals.iter().filter(|v| **v % self.mod_k == 0).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FilterBox { vals: vec![3, 5, 6, 9], mod_k: 3 }; assert_eq!(f.multiples(), vec![3, 6, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct FilterBox { vals: Vec<i32>, mod_k: i32 }\n"
                    "impl FilterBox {\n"
                    "    fn multiples(&self) -> Vec<i32> {\n"
                    "        self.vals.iter().filter(|v| **v % self.mod_k == 0).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FilterBox { vals: vec![3, 5, 6, 9], mod_k: 3 }; assert_eq!(f.multiples(), vec![3, 6, 9]); }\n"
                ),
            },
            {
                "id": "v10_c4_f13_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "enum Parity { Even, Odd }\n"
                    "fn pick_parity(xs: &[i32], p: Parity, skip_n: usize) -> Vec<i32> {\n"
                    "    let rem = match p { Parity::Even => 0, Parity::Odd => 1 };\n"
                    "    xs.iter().skip(skip_n).filter(|v| (**v).rem_euclid(2) == rem).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_parity(&[2, 3, 4, 7, 9], Parity::Odd, 1), vec![3, 7, 9]); }\n"
                ),
                "_oracle_gold": (
                    "enum Parity { Even, Odd }\n"
                    "fn pick_parity(xs: &[i32], p: Parity, skip_n: usize) -> Vec<i32> {\n"
                    "    let rem = match p { Parity::Even => 0, Parity::Odd => 1 };\n"
                    "    xs.iter().skip(skip_n).filter(|v| (**v).rem_euclid(2) == rem).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_parity(&[2, 3, 4, 7, 9], Parity::Odd, 1), vec![3, 7, 9]); }\n"
                ),
            },
            # --- Family 4.2: option_as_mut_modify ---
            {
                "id": "v10_c4_f14_opt_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn append_tag_opt(opt: &mut Option<String>, tag: &str) {\n"
                    "    if opt.is_some() { opt.unwrap().push_str(tag); }\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"a\")); append_tag_opt(&mut s, \"_b\"); assert_eq!(s.as_deref(), Some(\"a_b\")); }\n"
                ),
                "_oracle_gold": (
                    "fn append_tag_opt(opt: &mut Option<String>, tag: &str) {\n"
                    "    if opt.is_some() { opt.as_mut().unwrap().push_str(tag); }\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"a\")); append_tag_opt(&mut s, \"_b\"); assert_eq!(s.as_deref(), Some(\"a_b\")); }\n"
                ),
            },
            {
                "id": "v10_c4_f14_opt_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct PacketBuf { data: Option<Vec<u8>>, live: bool }\n"
                    "impl PacketBuf {\n"
                    "    fn push_if(&mut self, b: u8) {\n"
                    "        if self.live && self.data.is_some() { self.data.unwrap().push(b); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PacketBuf { data: Some(vec![3]), live: true }; p.push_if(7); assert_eq!(p.data, Some(vec![3, 7])); }\n"
                ),
                "_oracle_gold": (
                    "struct PacketBuf { data: Option<Vec<u8>>, live: bool }\n"
                    "impl PacketBuf {\n"
                    "    fn push_if(&mut self, b: u8) {\n"
                    "        if self.live && self.data.is_some() { self.data.as_mut().unwrap().push(b); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PacketBuf { data: Some(vec![3]), live: true }; p.push_if(7); assert_eq!(p.data, Some(vec![3, 7])); }\n"
                ),
            },
            {
                "id": "v10_c4_f14_opt_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn push_pos_opt(xs: &[i32], dst: &mut Option<Vec<i32>>) {\n"
                    "    if dst.is_some() {\n"
                    "        for &x in xs { if x > 0 { dst.unwrap().push(x); } }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Some(vec![1]); push_pos_opt(&[-2, 4, 6], &mut d); assert_eq!(d, Some(vec![1, 4, 6])); }\n"
                ),
                "_oracle_gold": (
                    "fn push_pos_opt(xs: &[i32], dst: &mut Option<Vec<i32>>) {\n"
                    "    if dst.is_some() {\n"
                    "        for &x in xs { if x > 0 { dst.as_mut().unwrap().push(x); } }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Some(vec![1]); push_pos_opt(&[-2, 4, 6], &mut d); assert_eq!(d, Some(vec![1, 4, 6])); }\n"
                ),
            },
            # --- Family 4.3: cow_into_owned ---
            {
                "id": "v10_c4_f15_cow_d1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn wrap_cow(c: Cow<'_, str>, tag: &str) -> String {\n"
                    "    let mut s: String = c;\n"
                    "    s.push_str(tag);\n"
                    "    s\n"
                    "}\n"
                    "fn main() { assert_eq!(wrap_cow(Cow::Borrowed(\"k\"), \"10\"), String::from(\"k10\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn wrap_cow(c: Cow<'_, str>, tag: &str) -> String {\n"
                    "    let mut s: String = c.into_owned();\n"
                    "    s.push_str(tag);\n"
                    "    s\n"
                    "}\n"
                    "fn main() { assert_eq!(wrap_cow(Cow::Borrowed(\"k\"), \"10\"), String::from(\"k10\")); }\n"
                ),
            },
            {
                "id": "v10_c4_f15_cow_d2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct Labeler { prefix: &'static str, lower: bool }\n"
                    "impl Labeler {\n"
                    "    fn format(&self, txt: Cow<'_, str>) -> String {\n"
                    "        if self.lower { txt.to_lowercase() } else { txt }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = Labeler { prefix: \"x\", lower: false }; assert_eq!(l.format(Cow::Borrowed(\"Ab\")), \"Ab\"); assert_eq!(l.prefix, \"x\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct Labeler { prefix: &'static str, lower: bool }\n"
                    "impl Labeler {\n"
                    "    fn format(&self, txt: Cow<'_, str>) -> String {\n"
                    "        if self.lower { txt.to_lowercase() } else { txt.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = Labeler { prefix: \"x\", lower: false }; assert_eq!(l.format(Cow::Borrowed(\"Ab\")), \"Ab\"); assert_eq!(l.prefix, \"x\"); }\n"
                ),
            },
            {
                "id": "v10_c4_f15_cow_d3",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn shift_cow(src: Cow<'_, [i32]>, shift: i32) -> Vec<i32> {\n"
                    "    if shift != 0 { src.iter().map(|x| x + shift).collect() } else { src }\n"
                    "}\n"
                    "fn main() { assert_eq!(shift_cow(Cow::Borrowed(&[1, 5]), 0), vec![1, 5]); assert_eq!(shift_cow(Cow::Borrowed(&[1, 5]), 2), vec![3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn shift_cow(src: Cow<'_, [i32]>, shift: i32) -> Vec<i32> {\n"
                    "    if shift != 0 { src.iter().map(|x| x + shift).collect() } else { src.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(shift_cow(Cow::Borrowed(&[1, 5]), 0), vec![1, 5]); assert_eq!(shift_cow(Cow::Borrowed(&[1, 5]), 2), vec![3, 7]); }\n"
                ),
            },
            # --- Family 4.4: vec_into_boxed_slice ---
            {
                "id": "v10_c4_f16_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn seal_pair(mut v: Vec<i32>, tail: i32) -> Box<[i32]> {\n"
                    "    v.push(tail);\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(&*seal_pair(vec![3, 4], 5), &[3, 4, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn seal_pair(mut v: Vec<i32>, tail: i32) -> Box<[i32]> {\n"
                    "    v.push(tail);\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*seal_pair(vec![3, 4], 5), &[3, 4, 5]); }\n"
                ),
            },
            {
                "id": "v10_c4_f16_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct Frame { bytes: Vec<u8>, crc: u8, active: bool }\n"
                    "impl Frame {\n"
                    "    fn finish(mut self) -> Box<[u8]> {\n"
                    "        if self.active { self.bytes.push(self.crc); }\n"
                    "        self.bytes\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Frame { bytes: vec![1, 2], crc: 9, active: true }; assert_eq!(&*f.finish(), &[1, 2, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct Frame { bytes: Vec<u8>, crc: u8, active: bool }\n"
                    "impl Frame {\n"
                    "    fn finish(mut self) -> Box<[u8]> {\n"
                    "        if self.active { self.bytes.push(self.crc); }\n"
                    "        self.bytes.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Frame { bytes: vec![1, 2], crc: 9, active: true }; assert_eq!(&*f.finish(), &[1, 2, 9]); }\n"
                ),
            },
            {
                "id": "v10_c4_f16_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn make_cubes(n: i32, bias: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for i in 1..=n { out.push(i * i * i + bias); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_cubes(3, 1), &[2, 9, 28]); }\n"
                ),
                "_oracle_gold": (
                    "fn make_cubes(n: i32, bias: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for i in 1..=n { out.push(i * i * i + bias); }\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_cubes(3, 1), &[2, 9, 28]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v10_c4_f13_iter_copied_gv",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Gate { lo: i32, hi: i32 }\n"
                    "impl Gate {\n"
                    "    fn filter(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = Gate { lo: 3, hi: 8 }; assert_eq!(g.filter(&[1, 3, 7, 10]), vec![3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "struct Gate { lo: i32, hi: i32 }\n"
                    "impl Gate {\n"
                    "    fn filter(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = Gate { lo: 3, hi: 8 }; assert_eq!(g.filter(&[1, 3, 7, 10]), vec![3, 7]); }\n"
                ),
            },
            {
                "id": "v10_c4_f14_opt_mut_gv",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct SlotBuf { text: Option<String>, end: &'static str, live: bool }\n"
                    "impl SlotBuf {\n"
                    "    fn seal(&mut self) {\n"
                    "        if self.live && self.text.is_some() { self.text.unwrap().push_str(self.end); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = SlotBuf { text: Some(String::from(\"run\")), end: \"_ok\", live: true }; s.seal(); assert_eq!(s.text.as_deref(), Some(\"run_ok\")); }\n"
                ),
                "_oracle_gold": (
                    "struct SlotBuf { text: Option<String>, end: &'static str, live: bool }\n"
                    "impl SlotBuf {\n"
                    "    fn seal(&mut self) {\n"
                    "        if self.live && self.text.is_some() { self.text.as_mut().unwrap().push_str(self.end); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = SlotBuf { text: Some(String::from(\"run\")), end: \"_ok\", live: true }; s.seal(); assert_eq!(s.text.as_deref(), Some(\"run_ok\")); }\n"
                ),
            },
            {
                "id": "v10_c4_f15_cow_gv",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct Norm { trim: bool, upper: bool }\n"
                    "impl Norm {\n"
                    "    fn run(&self, s: Cow<'_, str>) -> String {\n"
                    "        if self.upper { s.to_uppercase() } else if self.trim { s.trim().to_string() } else { s }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Norm { trim: false, upper: false }; assert_eq!(n.run(Cow::Borrowed(\"hi\")), \"hi\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct Norm { trim: bool, upper: bool }\n"
                    "impl Norm {\n"
                    "    fn run(&self, s: Cow<'_, str>) -> String {\n"
                    "        if self.upper { s.to_uppercase() } else if self.trim { s.trim().to_string() } else { s.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Norm { trim: false, upper: false }; assert_eq!(n.run(Cow::Borrowed(\"hi\")), \"hi\"); }\n"
                ),
            },
            {
                "id": "v10_c4_f16_boxed_slice_gv",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn scaled_box(xs: &[i32], k: i32) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().map(|x| x * k).collect();\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(&*scaled_box(&[2, 7], 3), &[6, 21]); }\n"
                ),
                "_oracle_gold": (
                    "fn scaled_box(xs: &[i32], k: i32) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().map(|x| x * k).collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*scaled_box(&[2, 7], 3), &[6, 21]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v10_c4_f13_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Sieve { lo: i32, step: i32 }\n"
                    "impl Sieve {\n"
                    "    fn new(lo: i32, step: i32) -> Self { Self { lo, step } }\n"
                    "    fn extract(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.lo && **x % self.step == 0).collect()\n"
                    "    }\n"
                    "    fn sum(&self, xs: &[i32]) -> i32 { self.extract(xs).iter().sum() }\n"
                    "}\n"
                    "fn main() { let s = Sieve::new(4, 2); assert_eq!(s.extract(&[2, 4, 5, 8]), vec![4, 8]); assert_eq!(s.sum(&[2, 4, 5, 8]), 12); }\n"
                ),
                "_oracle_gold": (
                    "struct Sieve { lo: i32, step: i32 }\n"
                    "impl Sieve {\n"
                    "    fn new(lo: i32, step: i32) -> Self { Self { lo, step } }\n"
                    "    fn extract(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.lo && **x % self.step == 0).copied().collect()\n"
                    "    }\n"
                    "    fn sum(&self, xs: &[i32]) -> i32 { self.extract(xs).iter().sum() }\n"
                    "}\n"
                    "fn main() { let s = Sieve::new(4, 2); assert_eq!(s.extract(&[2, 4, 5, 8]), vec![4, 8]); assert_eq!(s.sum(&[2, 4, 5, 8]), 12); }\n"
                ),
            },
            {
                "id": "v10_c4_f13_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod slice_ops {\n"
                    "    pub fn above_limit(xs: &[i32], lo: i32, take_n: usize) -> Vec<i32> {\n"
                    "        xs.iter().filter(|n| **n > lo).take(take_n).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(slice_ops::above_limit(&[1, 5, 3, 9, 12], 4, 2), vec![5, 9]); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_ops {\n"
                    "    pub fn above_limit(xs: &[i32], lo: i32, take_n: usize) -> Vec<i32> {\n"
                    "        xs.iter().filter(|n| **n > lo).take(take_n).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(slice_ops::above_limit(&[1, 5, 3, 9, 12], 4, 2), vec![5, 9]); }\n"
                ),
            },
            {
                "id": "v10_c4_f14_opt_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct JournalOpt { entry: Option<String>, suffix: &'static str, active: bool }\n"
                    "impl JournalOpt {\n"
                    "    fn new(entry: Option<String>, suffix: &'static str) -> Self { Self { entry, suffix, active: true } }\n"
                    "    fn append_suffix(&mut self) {\n"
                    "        if self.active && self.entry.is_some() { self.entry.unwrap().push_str(self.suffix); }\n"
                    "    }\n"
                    "    fn get(&self) -> Option<&str> { self.entry.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut j = JournalOpt::new(Some(String::from(\"tx\")), \"_10\"); j.append_suffix(); assert_eq!(j.get(), Some(\"tx_10\")); }\n"
                ),
                "_oracle_gold": (
                    "struct JournalOpt { entry: Option<String>, suffix: &'static str, active: bool }\n"
                    "impl JournalOpt {\n"
                    "    fn new(entry: Option<String>, suffix: &'static str) -> Self { Self { entry, suffix, active: true } }\n"
                    "    fn append_suffix(&mut self) {\n"
                    "        if self.active && self.entry.is_some() { self.entry.as_mut().unwrap().push_str(self.suffix); }\n"
                    "    }\n"
                    "    fn get(&self) -> Option<&str> { self.entry.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut j = JournalOpt::new(Some(String::from(\"tx\")), \"_10\"); j.append_suffix(); assert_eq!(j.get(), Some(\"tx_10\")); }\n"
                ),
            },
            {
                "id": "v10_c4_f14_opt_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod editor {\n"
                    "    pub fn extend_if_present(slot: &mut Option<Vec<i32>>, xs: &[i32]) -> i32 {\n"
                    "        if slot.is_some() {\n"
                    "            for &x in xs { slot.unwrap().push(x); }\n"
                    "        }\n"
                    "        slot.as_ref().map_or(0, |v| v.iter().sum())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Some(vec![2]); assert_eq!(editor::extend_if_present(&mut s, &[3, 5]), 10); assert_eq!(s, Some(vec![2, 3, 5])); }\n"
                ),
                "_oracle_gold": (
                    "mod editor {\n"
                    "    pub fn extend_if_present(slot: &mut Option<Vec<i32>>, xs: &[i32]) -> i32 {\n"
                    "        if slot.is_some() {\n"
                    "            for &x in xs { slot.as_mut().unwrap().push(x); }\n"
                    "        }\n"
                    "        slot.as_ref().map_or(0, |v| v.iter().sum())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Some(vec![2]); assert_eq!(editor::extend_if_present(&mut s, &[3, 5]), 10); assert_eq!(s, Some(vec![2, 3, 5])); }\n"
                ),
            },
            {
                "id": "v10_c4_f15_cow_t1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct TextPipe { shout: bool, tag: &'static str }\n"
                    "impl TextPipe {\n"
                    "    fn new(shout: bool, tag: &'static str) -> Self { Self { shout, tag } }\n"
                    "    fn process(&self, s: Cow<'_, str>) -> String {\n"
                    "        if self.shout { s.to_uppercase() } else { s }\n"
                    "    }\n"
                    "    fn tag(&self) -> &'static str { self.tag }\n"
                    "}\n"
                    "fn main() { let p = TextPipe::new(false, \"v10\"); assert_eq!(p.process(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(p.tag(), \"v10\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct TextPipe { shout: bool, tag: &'static str }\n"
                    "impl TextPipe {\n"
                    "    fn new(shout: bool, tag: &'static str) -> Self { Self { shout, tag } }\n"
                    "    fn process(&self, s: Cow<'_, str>) -> String {\n"
                    "        if self.shout { s.to_uppercase() } else { s.into_owned() }\n"
                    "    }\n"
                    "    fn tag(&self) -> &'static str { self.tag }\n"
                    "}\n"
                    "fn main() { let p = TextPipe::new(false, \"v10\"); assert_eq!(p.process(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(p.tag(), \"v10\"); }\n"
                ),
            },
            {
                "id": "v10_c4_f15_cow_t2",
                "family": "cow_into_owned",
                "buggy": (
                    "mod wire {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub fn finalize_bytes(buf: Cow<'_, [u8]>, trail: Option<u8>) -> Vec<u8> {\n"
                    "        match trail {\n"
                    "            Some(b) => { let mut v = buf.into_owned(); v.push(b); v }\n"
                    "            None => buf,\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(wire::finalize_bytes(std::borrow::Cow::Borrowed(&[4, 5]), None), vec![4, 5]); assert_eq!(wire::finalize_bytes(std::borrow::Cow::Borrowed(&[4]), Some(9)), vec![4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "mod wire {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub fn finalize_bytes(buf: Cow<'_, [u8]>, trail: Option<u8>) -> Vec<u8> {\n"
                    "        match trail {\n"
                    "            Some(b) => { let mut v = buf.into_owned(); v.push(b); v }\n"
                    "            None => buf.into_owned(),\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(wire::finalize_bytes(std::borrow::Cow::Borrowed(&[4, 5]), None), vec![4, 5]); assert_eq!(wire::finalize_bytes(std::borrow::Cow::Borrowed(&[4]), Some(9)), vec![4, 9]); }\n"
                ),
            },
            {
                "id": "v10_c4_f16_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct BatchPack { nums: Vec<i32>, bias: i32, mult: i32 }\n"
                    "impl BatchPack {\n"
                    "    fn new(nums: Vec<i32>, bias: i32, mult: i32) -> Self { Self { nums, bias, mult } }\n"
                    "    fn freeze(self) -> Box<[i32]> {\n"
                    "        let out: Vec<i32> = self.nums.into_iter().map(|x| x * self.mult + self.bias).collect();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = BatchPack::new(vec![2, 4], 1, 3); assert_eq!(&*p.freeze(), &[7, 13]); }\n"
                ),
                "_oracle_gold": (
                    "struct BatchPack { nums: Vec<i32>, bias: i32, mult: i32 }\n"
                    "impl BatchPack {\n"
                    "    fn new(nums: Vec<i32>, bias: i32, mult: i32) -> Self { Self { nums, bias, mult } }\n"
                    "    fn freeze(self) -> Box<[i32]> {\n"
                    "        let out: Vec<i32> = self.nums.into_iter().map(|x| x * self.mult + self.bias).collect();\n"
                    "        out.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = BatchPack::new(vec![2, 4], 1, 3); assert_eq!(&*p.freeze(), &[7, 13]); }\n"
                ),
            },
            {
                "id": "v10_c4_f16_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod packer {\n"
                    "    pub fn odd_box(lo: i32, hi: i32) -> Box<[i32]> {\n"
                    "        let v: Vec<i32> = (lo..=hi).filter(|x| x % 2 != 0).collect();\n"
                    "        v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(&*packer::odd_box(1, 6), &[1, 3, 5]); }\n"
                ),
                "_oracle_gold": (
                    "mod packer {\n"
                    "    pub fn odd_box(lo: i32, hi: i32) -> Box<[i32]> {\n"
                    "        let v: Vec<i32> = (lo..=hi).filter(|x| x % 2 != 0).collect();\n"
                    "        v.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(&*packer::odd_box(1, 6), &[1, 3, 5]); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 5: Lazy Init, Float Ordering, Threads & Option Deref (4 families)
    # =========================================================================
    5: {
        "discover": [
            # --- Family 5.1: oncelock_get_or_init ---
            {
                "id": "v10_c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn lazy_double(cell: &OnceLock<i32>, x: i32) -> i32 {\n"
                    "    *cell = x * 2;\n"
                    "    *cell.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(lazy_double(&c, 6), 12); assert_eq!(lazy_double(&c, 50), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn lazy_double(cell: &OnceLock<i32>, x: i32) -> i32 {\n"
                    "    *cell.get_or_init(|| x * 2)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(lazy_double(&c, 6), 12); assert_eq!(lazy_double(&c, 50), 12); }\n"
                ),
            },
            {
                "id": "v10_c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyCalc { cell: OnceLock<i32>, bias: i32, mult: i32 }\n"
                    "impl LazyCalc {\n"
                    "    fn eval(&self, x: i32) -> i32 {\n"
                    "        *self.cell = x * self.mult + self.bias;\n"
                    "        *self.cell.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = LazyCalc { cell: OnceLock::new(), bias: 1, mult: 3 }; assert_eq!(c.eval(4), 13); assert_eq!(c.eval(99), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyCalc { cell: OnceLock<i32>, bias: i32, mult: i32 }\n"
                    "impl LazyCalc {\n"
                    "    fn eval(&self, x: i32) -> i32 {\n"
                    "        *self.cell.get_or_init(|| x * self.mult + self.bias)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = LazyCalc { cell: OnceLock::new(), bias: 1, mult: 3 }; assert_eq!(c.eval(4), 13); assert_eq!(c.eval(99), 13); }\n"
                ),
            },
            {
                "id": "v10_c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn first_even_cached(xs: &[i32], slot: &OnceLock<i32>) -> i32 {\n"
                    "    for &x in xs {\n"
                    "        if x % 2 == 0 { return *slot = x; }\n"
                    "    }\n"
                    "    -1\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_even_cached(&[1, 8, 4], &s), 8); assert_eq!(first_even_cached(&[22], &s), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn first_even_cached(xs: &[i32], slot: &OnceLock<i32>) -> i32 {\n"
                    "    for &x in xs {\n"
                    "        if x % 2 == 0 { return *slot.get_or_init(|| x); }\n"
                    "    }\n"
                    "    -1\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_even_cached(&[1, 8, 4], &s), 8); assert_eq!(first_even_cached(&[22], &s), 8); }\n"
                ),
            },
            # --- Family 5.2: f64_total_cmp_sort ---
            {
                "id": "v10_c5_f18_f64_sort_d1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn max_float(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort();\n"
                    "    *xs.last().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(max_float(vec![1.5, 8.2, 3.1]), 8.2); }\n"
                ),
                "_oracle_gold": (
                    "fn max_float(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    *xs.last().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(max_float(vec![1.5, 8.2, 3.1]), 8.2); }\n"
                ),
            },
            {
                "id": "v10_c5_f18_f64_sort_d2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Curve { ys: Vec<f64>, active: bool }\n"
                    "impl Curve {\n"
                    "    fn lowest(&mut self) -> f64 {\n"
                    "        if self.active { self.ys.sort(); }\n"
                    "        self.ys[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Curve { ys: vec![7.5, 2.2, 5.0], active: true }; assert_eq!(c.lowest(), 2.2); }\n"
                ),
                "_oracle_gold": (
                    "struct Curve { ys: Vec<f64>, active: bool }\n"
                    "impl Curve {\n"
                    "    fn lowest(&mut self) -> f64 {\n"
                    "        if self.active { self.ys.sort_by(f64::total_cmp); }\n"
                    "        self.ys[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Curve { ys: vec![7.5, 2.2, 5.0], active: true }; assert_eq!(c.lowest(), 2.2); }\n"
                ),
            },
            {
                "id": "v10_c5_f18_f64_sort_d3",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn sorted_top2(xs: &[f64]) -> (f64, f64) {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort();\n"
                    "    (v[v.len() - 2], v[v.len() - 1])\n"
                    "}\n"
                    "fn main() { assert_eq!(sorted_top2(&[3.0, 9.5, 1.0, 6.2]), (6.2, 9.5)); }\n"
                ),
                "_oracle_gold": (
                    "fn sorted_top2(xs: &[f64]) -> (f64, f64) {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort_by(f64::total_cmp);\n"
                    "    (v[v.len() - 2], v[v.len() - 1])\n"
                    "}\n"
                    "fn main() { assert_eq!(sorted_top2(&[3.0, 9.5, 1.0, 6.2]), (6.2, 9.5)); }\n"
                ),
            },
            # --- Family 5.3: arc_thread_clone ---
            {
                "id": "v10_c5_f19_arc_thread_d1",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn spawn_min(xs: Arc<Vec<i32>>) -> (i32, usize) {\n"
                    "    let h = std::thread::spawn(move || *xs.iter().min().unwrap());\n"
                    "    (h.join().unwrap(), xs.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![9, 2, 7]); assert_eq!(spawn_min(a), (2, 3)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn spawn_min(xs: Arc<Vec<i32>>) -> (i32, usize) {\n"
                    "    let c = Arc::clone(&xs);\n"
                    "    let h = std::thread::spawn(move || *c.iter().min().unwrap());\n"
                    "    (h.join().unwrap(), xs.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![9, 2, 7]); assert_eq!(spawn_min(a), (2, 3)); }\n"
                ),
            },
            {
                "id": "v10_c5_f19_arc_thread_d2",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "struct Runner { vals: Arc<Vec<i32>>, scale: i32 }\n"
                    "impl Runner {\n"
                    "    fn compute(&self) -> (i32, usize) {\n"
                    "        let s = self.scale;\n"
                    "        let h = std::thread::spawn(move || self.vals.iter().sum::<i32>() * s);\n"
                    "        (h.join().unwrap(), self.vals.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Runner { vals: Arc::new(vec![2, 3]), scale: 4 }; assert_eq!(r.compute(), (20, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "struct Runner { vals: Arc<Vec<i32>>, scale: i32 }\n"
                    "impl Runner {\n"
                    "    fn compute(&self) -> (i32, usize) {\n"
                    "        let s = self.scale;\n"
                    "        let v = Arc::clone(&self.vals);\n"
                    "        let h = std::thread::spawn(move || v.iter().sum::<i32>() * s);\n"
                    "        (h.join().unwrap(), self.vals.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Runner { vals: Arc::new(vec![2, 3]), scale: 4 }; assert_eq!(r.compute(), (20, 2)); }\n"
                ),
            },
            {
                "id": "v10_c5_f19_arc_thread_d3",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn spawn_even_count(v: Arc<Vec<i32>>) -> (usize, i32) {\n"
                    "    let h = std::thread::spawn(move || v.iter().filter(|&&x| x % 2 == 0).count());\n"
                    "    (h.join().unwrap(), v[v.len() - 1])\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![2, 3, 8, 5]); assert_eq!(spawn_even_count(a), (2, 5)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn spawn_even_count(v: Arc<Vec<i32>>) -> (usize, i32) {\n"
                    "    let vc = Arc::clone(&v);\n"
                    "    let h = std::thread::spawn(move || vc.iter().filter(|&&x| x % 2 == 0).count());\n"
                    "    (h.join().unwrap(), v[v.len() - 1])\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![2, 3, 8, 5]); assert_eq!(spawn_even_count(a), (2, 5)); }\n"
                ),
            },
            # --- Family 5.4: option_as_deref ---
            {
                "id": "v10_c5_f20_as_deref_d1",
                "family": "option_as_deref",
                "buggy": (
                    "fn label_or_alt<'a>(opt: &'a Option<String>, alt: &'a str) -> &'a str {\n"
                    "    let s: Option<&str> = opt;\n"
                    "    s.unwrap_or(alt)\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"rx\")); assert_eq!(label_or_alt(&s, \"na\"), \"rx\"); assert_eq!(label_or_alt(&None, \"na\"), \"na\"); }\n"
                ),
                "_oracle_gold": (
                    "fn label_or_alt<'a>(opt: &'a Option<String>, alt: &'a str) -> &'a str {\n"
                    "    let s: Option<&str> = opt.as_deref();\n"
                    "    s.unwrap_or(alt)\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"rx\")); assert_eq!(label_or_alt(&s, \"na\"), \"rx\"); assert_eq!(label_or_alt(&None, \"na\"), \"na\"); }\n"
                ),
            },
            {
                "id": "v10_c5_f20_as_deref_d2",
                "family": "option_as_deref",
                "buggy": (
                    "struct Handle { name: Option<String>, id: u16, active: bool }\n"
                    "impl Handle {\n"
                    "    fn view(&self) -> Option<&str> {\n"
                    "        if self.active { self.name } else { None }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = Handle { name: Some(String::from(\"io\")), id: 9, active: true }; assert_eq!(h.view(), Some(\"io\")); assert_eq!(h.id, 9); }\n"
                ),
                "_oracle_gold": (
                    "struct Handle { name: Option<String>, id: u16, active: bool }\n"
                    "impl Handle {\n"
                    "    fn view(&self) -> Option<&str> {\n"
                    "        if self.active { self.name.as_deref() } else { None }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = Handle { name: Some(String::from(\"io\")), id: 9, active: true }; assert_eq!(h.view(), Some(\"io\")); assert_eq!(h.id, 9); }\n"
                ),
            },
            {
                "id": "v10_c5_f20_as_deref_d3",
                "family": "option_as_deref",
                "buggy": (
                    "fn first_byte_or(opt: &Option<String>, def: u8) -> u8 {\n"
                    "    let s: Option<&str> = opt;\n"
                    "    match s { Some(t) => t.as_bytes()[0], None => def }\n"
                    "}\n"
                    "fn main() { assert_eq!(first_byte_or(&Some(String::from(\"ok\")), 0), b'o'); assert_eq!(first_byte_or(&None, 9), 9); }\n"
                ),
                "_oracle_gold": (
                    "fn first_byte_or(opt: &Option<String>, def: u8) -> u8 {\n"
                    "    let s: Option<&str> = opt.as_deref();\n"
                    "    match s { Some(t) => t.as_bytes()[0], None => def }\n"
                    "}\n"
                    "fn main() { assert_eq!(first_byte_or(&Some(String::from(\"ok\")), 0), b'o'); assert_eq!(first_byte_or(&None, 9), 9); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v10_c5_f17_oncelock_gv",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct MemoSeed { slot: OnceLock<i32>, step: i32, bias: i32 }\n"
                    "impl MemoSeed {\n"
                    "    fn get_val(&self, x: i32) -> i32 {\n"
                    "        *self.slot = x * self.step + self.bias;\n"
                    "        *self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = MemoSeed { slot: OnceLock::new(), step: 2, bias: 3 }; assert_eq!(m.get_val(5), 13); assert_eq!(m.get_val(80), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct MemoSeed { slot: OnceLock<i32>, step: i32, bias: i32 }\n"
                    "impl MemoSeed {\n"
                    "    fn get_val(&self, x: i32) -> i32 {\n"
                    "        *self.slot.get_or_init(|| x * self.step + self.bias)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = MemoSeed { slot: OnceLock::new(), step: 2, bias: 3 }; assert_eq!(m.get_val(5), 13); assert_eq!(m.get_val(80), 13); }\n"
                ),
            },
            {
                "id": "v10_c5_f18_f64_sort_gv",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct MeterF { vals: Vec<f64>, tag: u8 }\n"
                    "impl MeterF {\n"
                    "    fn second(&mut self) -> f64 {\n"
                    "        self.vals.sort();\n"
                    "        self.vals[1]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = MeterF { vals: vec![8.0, 2.5, 5.5], tag: 1 }; assert_eq!(m.second(), 5.5); assert_eq!(m.tag, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct MeterF { vals: Vec<f64>, tag: u8 }\n"
                    "impl MeterF {\n"
                    "    fn second(&mut self) -> f64 {\n"
                    "        self.vals.sort_by(f64::total_cmp);\n"
                    "        self.vals[1]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = MeterF { vals: vec![8.0, 2.5, 5.5], tag: 1 }; assert_eq!(m.second(), 5.5); assert_eq!(m.tag, 1); }\n"
                ),
            },
            {
                "id": "v10_c5_f19_arc_thread_gv",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn spawn_prod_len(v: Arc<Vec<i32>>, mult: i32) -> (i32, usize) {\n"
                    "    let h = std::thread::spawn(move || v.iter().sum::<i32>() * mult);\n"
                    "    (h.join().unwrap(), v.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![3, 7]); assert_eq!(spawn_prod_len(a, 2), (20, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn spawn_prod_len(v: Arc<Vec<i32>>, mult: i32) -> (i32, usize) {\n"
                    "    let vc = Arc::clone(&v);\n"
                    "    let h = std::thread::spawn(move || vc.iter().sum::<i32>() * mult);\n"
                    "    (h.join().unwrap(), v.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![3, 7]); assert_eq!(spawn_prod_len(a, 2), (20, 2)); }\n"
                ),
            },
            {
                "id": "v10_c5_f20_as_deref_gv",
                "family": "option_as_deref",
                "buggy": (
                    "struct Header { title: Option<String>, fallback: &'static str }\n"
                    "impl Header {\n"
                    "    fn label_len(&self) -> usize {\n"
                    "        let t: Option<&str> = self.title;\n"
                    "        t.unwrap_or(self.fallback).len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Header { title: Some(String::from(\"doc\")), fallback: \"empty\" }; let b = Header { title: None, fallback: \"empty\" }; assert_eq!(a.label_len(), 3); assert_eq!(b.label_len(), 5); }\n"
                ),
                "_oracle_gold": (
                    "struct Header { title: Option<String>, fallback: &'static str }\n"
                    "impl Header {\n"
                    "    fn label_len(&self) -> usize {\n"
                    "        let t: Option<&str> = self.title.as_deref();\n"
                    "        t.unwrap_or(self.fallback).len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Header { title: Some(String::from(\"doc\")), fallback: \"empty\" }; let b = Header { title: None, fallback: \"empty\" }; assert_eq!(a.label_len(), 3); assert_eq!(b.label_len(), 5); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v10_c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyToken { cell: OnceLock<i32>, bias: i32, mult: i32 }\n"
                    "impl LazyToken {\n"
                    "    fn new(bias: i32, mult: i32) -> Self { Self { cell: OnceLock::new(), bias, mult } }\n"
                    "    fn resolve(&self, x: i32) -> i32 {\n"
                    "        *self.cell = x * self.mult + self.bias;\n"
                    "        *self.cell.get().unwrap()\n"
                    "    }\n"
                    "    fn ready(&self) -> bool { self.cell.get().is_some() }\n"
                    "}\n"
                    "fn main() { let l = LazyToken::new(2, 3); assert_eq!(l.resolve(5), 17); assert_eq!(l.resolve(99), 17); assert!(l.ready()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyToken { cell: OnceLock<i32>, bias: i32, mult: i32 }\n"
                    "impl LazyToken {\n"
                    "    fn new(bias: i32, mult: i32) -> Self { Self { cell: OnceLock::new(), bias, mult } }\n"
                    "    fn resolve(&self, x: i32) -> i32 {\n"
                    "        *self.cell.get_or_init(|| x * self.mult + self.bias)\n"
                    "    }\n"
                    "    fn ready(&self) -> bool { self.cell.get().is_some() }\n"
                    "}\n"
                    "fn main() { let l = LazyToken::new(2, 3); assert_eq!(l.resolve(5), 17); assert_eq!(l.resolve(99), 17); assert!(l.ready()); }\n"
                ),
            },
            {
                "id": "v10_c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod memo {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub fn cached_score(slot: &OnceLock<usize>, s: &str, bias: usize) -> usize {\n"
                    "        *slot = s.len() + bias;\n"
                    "        *slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::sync::OnceLock::new(); assert_eq!(memo::cached_score(&s, \"rust\", 3), 7); assert_eq!(memo::cached_score(&s, \"longer_text\", 9), 7); }\n"
                ),
                "_oracle_gold": (
                    "mod memo {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub fn cached_score(slot: &OnceLock<usize>, s: &str, bias: usize) -> usize {\n"
                    "        *slot.get_or_init(|| s.len() + bias)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::sync::OnceLock::new(); assert_eq!(memo::cached_score(&s, \"rust\", 3), 7); assert_eq!(memo::cached_score(&s, \"longer_text\", 9), 7); }\n"
                ),
            },
            {
                "id": "v10_c5_f18_f64_sort_t1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Wave { pts: Vec<f64>, active: bool, id: u8 }\n"
                    "impl Wave {\n"
                    "    fn new(pts: Vec<f64>, id: u8) -> Self { Self { pts, active: true, id } }\n"
                    "    fn sorted(&mut self) -> &[f64] {\n"
                    "        if self.active { self.pts.sort(); }\n"
                    "        &self.pts\n"
                    "    }\n"
                    "    fn id(&self) -> u8 { self.id }\n"
                    "}\n"
                    "fn main() { let mut w = Wave::new(vec![4.5, 0.5, 2.5], 6); assert_eq!(w.sorted(), &[0.5, 2.5, 4.5]); assert_eq!(w.id(), 6); }\n"
                ),
                "_oracle_gold": (
                    "struct Wave { pts: Vec<f64>, active: bool, id: u8 }\n"
                    "impl Wave {\n"
                    "    fn new(pts: Vec<f64>, id: u8) -> Self { Self { pts, active: true, id } }\n"
                    "    fn sorted(&mut self) -> &[f64] {\n"
                    "        if self.active { self.pts.sort_by(f64::total_cmp); }\n"
                    "        &self.pts\n"
                    "    }\n"
                    "    fn id(&self) -> u8 { self.id }\n"
                    "}\n"
                    "fn main() { let mut w = Wave::new(vec![4.5, 0.5, 2.5], 6); assert_eq!(w.sorted(), &[0.5, 2.5, 4.5]); assert_eq!(w.id(), 6); }\n"
                ),
            },
            {
                "id": "v10_c5_f18_f64_sort_t2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "mod quant {\n"
                    "    pub fn range_mid(xs: &[f64]) -> (f64, f64) {\n"
                    "        let mut v = xs.to_vec();\n"
                    "        v.sort();\n"
                    "        (v[0], v[v.len() - 1])\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(quant::range_mid(&[8.5, 2.0, 5.5]), (2.0, 8.5)); }\n"
                ),
                "_oracle_gold": (
                    "mod quant {\n"
                    "    pub fn range_mid(xs: &[f64]) -> (f64, f64) {\n"
                    "        let mut v = xs.to_vec();\n"
                    "        v.sort_by(f64::total_cmp);\n"
                    "        (v[0], v[v.len() - 1])\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(quant::range_mid(&[8.5, 2.0, 5.5]), (2.0, 8.5)); }\n"
                ),
            },
            {
                "id": "v10_c5_f19_arc_thread_t1",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "struct ComputeJob { nums: Arc<Vec<i32>>, bias: i32 }\n"
                    "impl ComputeJob {\n"
                    "    fn new(v: Vec<i32>, bias: i32) -> Self { Self { nums: Arc::new(v), bias } }\n"
                    "    fn run(&self) -> (i32, usize) {\n"
                    "        let b = self.bias;\n"
                    "        let h = std::thread::spawn(move || self.nums.iter().sum::<i32>() + b);\n"
                    "        (h.join().unwrap(), self.nums.len())\n"
                    "    }\n"
                    "    fn bias(&self) -> i32 { self.bias }\n"
                    "}\n"
                    "fn main() { let j = ComputeJob::new(vec![3, 5, 7], 4); assert_eq!(j.run(), (19, 3)); assert_eq!(j.bias(), 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "struct ComputeJob { nums: Arc<Vec<i32>>, bias: i32 }\n"
                    "impl ComputeJob {\n"
                    "    fn new(v: Vec<i32>, bias: i32) -> Self { Self { nums: Arc::new(v), bias } }\n"
                    "    fn run(&self) -> (i32, usize) {\n"
                    "        let b = self.bias;\n"
                    "        let n = Arc::clone(&self.nums);\n"
                    "        let h = std::thread::spawn(move || n.iter().sum::<i32>() + b);\n"
                    "        (h.join().unwrap(), self.nums.len())\n"
                    "    }\n"
                    "    fn bias(&self) -> i32 { self.bias }\n"
                    "}\n"
                    "fn main() { let j = ComputeJob::new(vec![3, 5, 7], 4); assert_eq!(j.run(), (19, 3)); assert_eq!(j.bias(), 4); }\n"
                ),
            },
            {
                "id": "v10_c5_f19_arc_thread_t2",
                "family": "arc_thread_clone",
                "buggy": (
                    "mod worker {\n"
                    "    use std::sync::Arc;\n"
                    "    pub fn min_and_last(xs: Arc<Vec<i32>>) -> (i32, i32) {\n"
                    "        let h = std::thread::spawn(move || *xs.iter().min().unwrap());\n"
                    "        (h.join().unwrap(), xs[xs.len() - 1])\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::Arc::new(vec![8, 2, 11]); assert_eq!(worker::min_and_last(v), (2, 11)); }\n"
                ),
                "_oracle_gold": (
                    "mod worker {\n"
                    "    use std::sync::Arc;\n"
                    "    pub fn min_and_last(xs: Arc<Vec<i32>>) -> (i32, i32) {\n"
                    "        let c = Arc::clone(&xs);\n"
                    "        let h = std::thread::spawn(move || *c.iter().min().unwrap());\n"
                    "        (h.join().unwrap(), xs[xs.len() - 1])\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::Arc::new(vec![8, 2, 11]); assert_eq!(worker::min_and_last(v), (2, 11)); }\n"
                ),
            },
            {
                "id": "v10_c5_f20_as_deref_t1",
                "family": "option_as_deref",
                "buggy": (
                    "struct TagBox { label: Option<String>, ver: u8, active: bool }\n"
                    "impl TagBox {\n"
                    "    fn new(label: Option<String>, ver: u8) -> Self { Self { label, ver, active: true } }\n"
                    "    fn text(&self) -> Option<&str> {\n"
                    "        if self.active { self.label } else { None }\n"
                    "    }\n"
                    "    fn ver(&self) -> u8 { self.ver }\n"
                    "}\n"
                    "fn main() { let t = TagBox::new(Some(String::from(\"core\")), 9); assert_eq!(t.text(), Some(\"core\")); assert_eq!(t.ver(), 9); }\n"
                ),
                "_oracle_gold": (
                    "struct TagBox { label: Option<String>, ver: u8, active: bool }\n"
                    "impl TagBox {\n"
                    "    fn new(label: Option<String>, ver: u8) -> Self { Self { label, ver, active: true } }\n"
                    "    fn text(&self) -> Option<&str> {\n"
                    "        if self.active { self.label.as_deref() } else { None }\n"
                    "    }\n"
                    "    fn ver(&self) -> u8 { self.ver }\n"
                    "}\n"
                    "fn main() { let t = TagBox::new(Some(String::from(\"core\")), 9); assert_eq!(t.text(), Some(\"core\")); assert_eq!(t.ver(), 9); }\n"
                ),
            },
            {
                "id": "v10_c5_f20_as_deref_t2",
                "family": "option_as_deref",
                "buggy": (
                    "mod display {\n"
                    "    pub fn prefix_or_len(opt: &Option<String>, pat: &str) -> bool {\n"
                    "        let s: Option<&str> = opt;\n"
                    "        s.map_or(false, |v| v.starts_with(pat))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Some(String::from(\"alpha_1\")); assert!(display::prefix_or_len(&n, \"alpha\")); assert!(!display::prefix_or_len(&None, \"alpha\")); }\n"
                ),
                "_oracle_gold": (
                    "mod display {\n"
                    "    pub fn prefix_or_len(opt: &Option<String>, pat: &str) -> bool {\n"
                    "        let s: Option<&str> = opt.as_deref();\n"
                    "        s.map_or(false, |v| v.starts_with(pat))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Some(String::from(\"alpha_1\")); assert!(display::prefix_or_len(&n, \"alpha\")); assert!(!display::prefix_or_len(&None, \"alpha\")); }\n"
                ),
            },
        ],
    },
}

# =========================================================================
# 8 ZERO-SHOT 2-BUG CROSS-CYCLE COMPOSITIONAL TESTS (NEVER TRAINED ON 2-BUG FILES!)
# =========================================================================
RAW_V10_COMPOSITIONAL_2BUG: List[Dict[str, str]] = [
    {
        "id": "v10_comp_01_c1_c2_cell_btree",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::cell::Cell;\n"
            "use std::collections::BTreeMap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct RankId(u16);\n"
            "struct RankBook { map: BTreeMap<RankId, i32>, writes: Cell<i32> }\n"
            "impl RankBook {\n"
            "    fn add(&mut self, k: u16, v: i32) { self.map.insert(RankId(k), v); *self.writes += 1; }\n"
            "    fn top(&self) -> i32 { *self.map.values().last().unwrap() }\n"
            "}\n"
            "fn main() { let mut b = RankBook { map: BTreeMap::new(), writes: Cell::new(0) }; b.add(2, 20); b.add(5, 50); assert_eq!(b.top(), 50); assert_eq!(b.writes.get(), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "use std::collections::BTreeMap;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct RankId(u16);\n"
            "struct RankBook { map: BTreeMap<RankId, i32>, writes: Cell<i32> }\n"
            "impl RankBook {\n"
            "    fn add(&mut self, k: u16, v: i32) { self.map.insert(RankId(k), v); self.writes.set(self.writes.get() + 1); }\n"
            "    fn top(&self) -> i32 { *self.map.values().last().unwrap() }\n"
            "}\n"
            "fn main() { let mut b = RankBook { map: BTreeMap::new(), writes: Cell::new(0) }; b.add(2, 20); b.add(5, 50); assert_eq!(b.top(), 50); assert_eq!(b.writes.get(), 2); }\n"
        ),
    },
    {
        "id": "v10_comp_02_c2_c3_entry_mutex",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct SyncHist { counts: HashMap<u8, i32>, total: Mutex<i32> }\n"
            "impl SyncHist {\n"
            "    fn record(&mut self, k: u8, n: i32) {\n"
            "        self.counts.entry(k).or_insert(0) += n;\n"
            "        *self.total += n;\n"
            "    }\n"
            "}\n"
            "fn main() { let mut h = SyncHist { counts: HashMap::new(), total: Mutex::new(0) }; h.record(1, 4); h.record(1, 6); assert_eq!(h.counts[&1], 10); assert_eq!(*h.total.lock().unwrap(), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct SyncHist { counts: HashMap<u8, i32>, total: Mutex<i32> }\n"
            "impl SyncHist {\n"
            "    fn record(&mut self, k: u8, n: i32) {\n"
            "        *self.counts.entry(k).or_insert(0) += n;\n"
            "        *self.total.lock().unwrap() += n;\n"
            "    }\n"
            "}\n"
            "fn main() { let mut h = SyncHist { counts: HashMap::new(), total: Mutex::new(0) }; h.record(1, 4); h.record(1, 6); assert_eq!(h.counts[&1], 10); assert_eq!(*h.total.lock().unwrap(), 10); }\n"
        ),
    },
    {
        "id": "v10_comp_03_c3_c4_rwlock_iter",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::sync::RwLock;\n"
            "struct SyncFilter { rows: RwLock<Vec<i32>> }\n"
            "impl SyncFilter {\n"
            "    fn push(&self, v: i32) { self.rows.push(v); }\n"
            "    fn positives(&self) -> Vec<i32> {\n"
            "        self.rows.read().unwrap().iter().filter(|x| **x > 0).collect()\n"
            "    }\n"
            "}\n"
            "fn main() { let f = SyncFilter { rows: RwLock::new(vec![-2, 3]) }; f.push(7); assert_eq!(f.positives(), vec![3, 7]); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::RwLock;\n"
            "struct SyncFilter { rows: RwLock<Vec<i32>> }\n"
            "impl SyncFilter {\n"
            "    fn push(&self, v: i32) { self.rows.write().unwrap().push(v); }\n"
            "    fn positives(&self) -> Vec<i32> {\n"
            "        self.rows.read().unwrap().iter().filter(|x| **x > 0).copied().collect()\n"
            "    }\n"
            "}\n"
            "fn main() { let f = SyncFilter { rows: RwLock::new(vec![-2, 3]) }; f.push(7); assert_eq!(f.positives(), vec![3, 7]); }\n"
        ),
    },
    {
        "id": "v10_comp_04_c4_c5_cow_f64",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::borrow::Cow;\n"
            "struct Report { vals: Vec<f64> }\n"
            "impl Report {\n"
            "    fn label(&self, tag: Cow<'_, str>) -> String { tag }\n"
            "    fn peak(&mut self) -> f64 { self.vals.sort(); *self.vals.last().unwrap() }\n"
            "}\n"
            "fn main() { let mut r = Report { vals: vec![4.2, 1.1, 7.8] }; assert_eq!(r.label(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(r.peak(), 7.8); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "struct Report { vals: Vec<f64> }\n"
            "impl Report {\n"
            "    fn label(&self, tag: Cow<'_, str>) -> String { tag.into_owned() }\n"
            "    fn peak(&mut self) -> f64 { self.vals.sort_by(f64::total_cmp); *self.vals.last().unwrap() }\n"
            "}\n"
            "fn main() { let mut r = Report { vals: vec![4.2, 1.1, 7.8] }; assert_eq!(r.label(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(r.peak(), 7.8); }\n"
        ),
    },
    {
        "id": "v10_comp_05_c1_c3_refcell_atomic",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::sync::atomic::{AtomicUsize, Ordering};\n"
            "struct Audit { items: RefCell<Vec<i32>>, count: AtomicUsize }\n"
            "impl Audit {\n"
            "    fn record(&self, v: i32) { self.items.push(v); *self.count += 1; }\n"
            "}\n"
            "fn main() { let a = Audit { items: RefCell::new(Vec::new()), count: AtomicUsize::new(0) }; a.record(9); a.record(4); assert_eq!(&*a.items.borrow(), &[9, 4]); assert_eq!(a.count.load(Ordering::SeqCst), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::sync::atomic::{AtomicUsize, Ordering};\n"
            "struct Audit { items: RefCell<Vec<i32>>, count: AtomicUsize }\n"
            "impl Audit {\n"
            "    fn record(&self, v: i32) { self.items.borrow_mut().push(v); self.count.fetch_add(1, Ordering::SeqCst); }\n"
            "}\n"
            "fn main() { let a = Audit { items: RefCell::new(Vec::new()), count: AtomicUsize::new(0) }; a.record(9); a.record(4); assert_eq!(&*a.items.borrow(), &[9, 4]); assert_eq!(a.count.load(Ordering::SeqCst), 2); }\n"
        ),
    },
    {
        "id": "v10_comp_06_c1_c4_sliceref_boxed",
        "family": "comp_c1_c4",
        "buggy": (
            "struct Wrap { head: i32, rest: Vec<i32> }\n"
            "impl Wrap {\n"
            "    fn head_slice(&self) -> &[i32] { &self.head }\n"
            "    fn freeze_rest(self) -> Box<[i32]> { self.rest }\n"
            "}\n"
            "fn main() { let w = Wrap { head: 5, rest: vec![6, 7] }; assert_eq!(w.head_slice(), &[5]); assert_eq!(&*w.freeze_rest(), &[6, 7]); }\n"
        ),
        "_oracle_gold": (
            "struct Wrap { head: i32, rest: Vec<i32> }\n"
            "impl Wrap {\n"
            "    fn head_slice(&self) -> &[i32] { std::slice::from_ref(&self.head) }\n"
            "    fn freeze_rest(self) -> Box<[i32]> { self.rest.into_boxed_slice() }\n"
            "}\n"
            "fn main() { let w = Wrap { head: 5, rest: vec![6, 7] }; assert_eq!(w.head_slice(), &[5]); assert_eq!(&*w.freeze_rest(), &[6, 7]); }\n"
        ),
    },
    {
        "id": "v10_comp_07_c2_c5_hash_f64",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::HashSet;\n"
            "struct PointId(u8, u8);\n"
            "fn summarize(ids: &[(u8, u8)], mut scores: Vec<f64>) -> (usize, f64) {\n"
            "    let mut seen = HashSet::new();\n"
            "    for &(a, b) in ids { seen.insert(PointId(a, b)); }\n"
            "    scores.sort();\n"
            "    (seen.len(), scores[0])\n"
            "}\n"
            "fn main() { assert_eq!(summarize(&[(1, 2), (1, 2), (3, 4)], vec![5.0, 1.5, 3.0]), (2, 1.5)); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashSet;\n"
            "#[derive(Hash, Eq, PartialEq)]\n"
            "struct PointId(u8, u8);\n"
            "fn summarize(ids: &[(u8, u8)], mut scores: Vec<f64>) -> (usize, f64) {\n"
            "    let mut seen = HashSet::new();\n"
            "    for &(a, b) in ids { seen.insert(PointId(a, b)); }\n"
            "    scores.sort_by(f64::total_cmp);\n"
            "    (seen.len(), scores[0])\n"
            "}\n"
            "fn main() { assert_eq!(summarize(&[(1, 2), (1, 2), (3, 4)], vec![5.0, 1.5, 3.0]), (2, 1.5)); }\n"
        ),
    },
    {
        "id": "v10_comp_08_c1_c5_refcellread_oncelock",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct CachedList { vals: RefCell<Vec<i32>>, cached: OnceLock<usize> }\n"
            "impl CachedList {\n"
            "    fn live_len(&self) -> usize { self.vals.len() }\n"
            "    fn frozen_len(&self) -> usize { *self.cached = self.live_len(); *self.cached.get().unwrap() }\n"
            "}\n"
            "fn main() { let c = CachedList { vals: RefCell::new(vec![1, 2, 3]), cached: OnceLock::new() }; assert_eq!(c.frozen_len(), 3); c.vals.borrow_mut().push(4); assert_eq!(c.live_len(), 4); assert_eq!(c.frozen_len(), 3); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct CachedList { vals: RefCell<Vec<i32>>, cached: OnceLock<usize> }\n"
            "impl CachedList {\n"
            "    fn live_len(&self) -> usize { self.vals.borrow().len() }\n"
            "    fn frozen_len(&self) -> usize { *self.cached.get_or_init(|| self.live_len()) }\n"
            "}\n"
            "fn main() { let c = CachedList { vals: RefCell::new(vec![1, 2, 3]), cached: OnceLock::new() }; assert_eq!(c.frozen_len(), 3); c.vals.borrow_mut().push(4); assert_eq!(c.live_len(), 4); assert_eq!(c.frozen_len(), 3); }\n"
        ),
    },
]

# 6 brand-new zero-mechanism-overlap UNTRAINED OOD families (0 overlap vs V8+V9!)
RAW_V10_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v10_u01_option_ok_or",
        "family": "ood_option_ok_or",
        "buggy": (
            "struct ConfigOpt { port: Option<u16>, tag: u8 }\n"
            "impl ConfigOpt {\n"
            "    fn need_port(&self) -> Result<u16, &'static str> {\n"
            "        self.port\n"
            "    }\n"
            "}\n"
            "fn main() { let a = ConfigOpt { port: Some(80), tag: 1 }; let b = ConfigOpt { port: None, tag: 2 }; assert_eq!(a.need_port(), Ok(80)); assert!(b.need_port().is_err()); assert_eq!(a.tag, 1); }\n"
        ),
        "_oracle_gold": (
            "struct ConfigOpt { port: Option<u16>, tag: u8 }\n"
            "impl ConfigOpt {\n"
            "    fn need_port(&self) -> Result<u16, &'static str> {\n"
            "        self.port.ok_or(\"unset\")\n"
            "    }\n"
            "}\n"
            "fn main() { let a = ConfigOpt { port: Some(80), tag: 1 }; let b = ConfigOpt { port: None, tag: 2 }; assert_eq!(a.need_port(), Ok(80)); assert!(b.need_port().is_err()); assert_eq!(a.tag, 1); }\n"
        ),
    },
    {
        "id": "v10_u02_string_push_str",
        "family": "ood_string_push_str",
        "buggy": (
            "mod fmt_join {\n"
            "    pub fn concat3(a: &str, b: &str, c: &str) -> String {\n"
            "        let mut s = String::from(a);\n"
            "        s.push(b);\n"
            "        s.push_str(c);\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(fmt_join::concat3(\"k\", \"f\", \"10\"), \"kf10\"); }\n"
        ),
        "_oracle_gold": (
            "mod fmt_join {\n"
            "    pub fn concat3(a: &str, b: &str, c: &str) -> String {\n"
            "        let mut s = String::from(a);\n"
            "        s.push_str(b);\n"
            "        s.push_str(c);\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(fmt_join::concat3(\"k\", \"f\", \"10\"), \"kf10\"); }\n"
        ),
    },
    {
        "id": "v10_u03_str_parse_turbofish",
        "family": "ood_str_parse_turbofish",
        "buggy": (
            "struct NumReader { bias: i32, mult: i32 }\n"
            "impl NumReader {\n"
            "    fn decode(&self, txt: &str) -> i32 {\n"
            "        txt.parse().unwrap() * self.mult + self.bias\n"
            "    }\n"
            "}\n"
            "fn main() { let r = NumReader { bias: 2, mult: 5 }; assert_eq!(r.decode(\"8\"), 42); }\n"
        ),
        "_oracle_gold": (
            "struct NumReader { bias: i32, mult: i32 }\n"
            "impl NumReader {\n"
            "    fn decode(&self, txt: &str) -> i32 {\n"
            "        txt.parse::<i32>().unwrap() * self.mult + self.bias\n"
            "    }\n"
            "}\n"
            "fn main() { let r = NumReader { bias: 2, mult: 5 }; assert_eq!(r.decode(\"8\"), 42); }\n"
        ),
    },
    {
        "id": "v10_u04_vec_extend_from_slice",
        "family": "ood_vec_extend_from_slice",
        "buggy": (
            "fn merge_tail(dst: &mut Vec<i32>, tail: &[i32]) -> usize {\n"
            "    dst.push(tail);\n"
            "    dst.len()\n"
            "}\n"
            "fn main() { let mut v = vec![4]; assert_eq!(merge_tail(&mut v, &[5, 6]), 3); assert_eq!(v, vec![4, 5, 6]); }\n"
        ),
        "_oracle_gold": (
            "fn merge_tail(dst: &mut Vec<i32>, tail: &[i32]) -> usize {\n"
            "    dst.extend_from_slice(tail);\n"
            "    dst.len()\n"
            "}\n"
            "fn main() { let mut v = vec![4]; assert_eq!(merge_tail(&mut v, &[5, 6]), 3); assert_eq!(v, vec![4, 5, 6]); }\n"
        ),
    },
    {
        "id": "v10_u05_option_take_noncopy",
        "family": "ood_option_take_noncopy",
        "buggy": (
            "struct Key(u16);\n"
            "struct Locker { slot: Option<Key>, id: u8 }\n"
            "impl Locker {\n"
            "    fn claim(&mut self) -> Key {\n"
            "        self.slot.unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut l = Locker { slot: Some(Key(44)), id: 2 }; assert_eq!(l.claim().0, 44); assert!(l.slot.is_none()); assert_eq!(l.id, 2); }\n"
        ),
        "_oracle_gold": (
            "struct Key(u16);\n"
            "struct Locker { slot: Option<Key>, id: u8 }\n"
            "impl Locker {\n"
            "    fn claim(&mut self) -> Key {\n"
            "        self.slot.take().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut l = Locker { slot: Some(Key(44)), id: 2 }; assert_eq!(l.claim().0, 44); assert!(l.slot.is_none()); assert_eq!(l.id, 2); }\n"
        ),
    },
    {
        "id": "v10_u06_result_map_err",
        "family": "ood_result_map_err",
        "buggy": (
            "fn parse_id(s: &str, bias: u32) -> Result<u32, String> {\n"
            "    let r: Result<u32, &str> = s.parse::<u32>().map(|v| v + bias).map_err(|_| \"bad_id\");\n"
            "    r\n"
            "}\n"
            "fn main() { assert_eq!(parse_id(\"10\", 5), Ok(15)); assert!(parse_id(\"nope\", 5).is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn parse_id(s: &str, bias: u32) -> Result<u32, String> {\n"
            "    let r: Result<u32, &str> = s.parse::<u32>().map(|v| v + bias).map_err(|_| \"bad_id\");\n"
            "    r.map_err(|e| e.to_string())\n"
            "}\n"
            "fn main() { assert_eq!(parse_id(\"10\", 5), Ok(15)); assert!(parse_id(\"nope\", 5).is_err()); }\n"
        ),
    },
]


def _verify_one(raw: Dict[str, str], tmpdir: Path) -> Dict:
    tid = raw["id"]
    b_src = raw["buggy"]
    g_src = raw["_oracle_gold"]
    req_asserts = extract_main_asserts(b_src)
    req_main = extract_main_body_norm(b_src)
    req_calls = extract_required_helper_calls(b_src)
    req_markers = extract_v7_type_markers(b_src)

    ok_b, st_b, err_b = compile_and_run_verified(b_src, tmpdir, f"{tid}_bug")
    assert (not ok_b) and st_b == "compile", f"{tid} buggy must fail compile: ok={ok_b} st={st_b}\n{err_b}"

    ok_g, st_g, err_g = compile_and_run_verified(
        g_src,
        tmpdir,
        f"{tid}_gold",
        required_asserts=req_asserts,
        required_main_norm=req_main,
        required_helper_calls=req_calls,
        required_type_markers=req_markers,
    )
    assert ok_g, f"{tid} gold failed: st={st_g}\n{err_g}"

    return {
        "id": tid,
        "family": raw["family"],
        "buggy_src": b_src,
        "rustc_full_err": concise_rustc_diag(err_b, max_lines=16),
        "error_codes": extract_error_codes(err_b),
        "required_asserts": req_asserts,
        "required_main_norm": req_main,
        "required_helper_calls": req_calls,
        "required_type_markers": req_markers,
        "skeleton": normalize_rust_skeleton(b_src),
    }


def load_verified_v10_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 134 virgin V10 tasks + prove 134/134 unique & 0 overlap against V8+V9!"""
    raw_cycles = {**RAW_V10_CYCLES_1_TO_3, **RAW_V10_CYCLES_4_TO_5}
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

    comp_2bug = [_verify_one(t, tmpdir) for t in RAW_V10_COMPOSITIONAL_2BUG]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V10_OOD_UNTRAINED]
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
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V10: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 252 tasks in V8 + V9!
    prior_skeletons = set()
    for raw_c in (RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5, RAW_V9_CYCLES_1_TO_3, RAW_V9_CYCLES_4_TO_5):
        for c in raw_c.values():
            for sp in ("discover", "gate_val", "test"):
                for t in c[sp]:
                    prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
    for raw_ood in (RAW_V8_OOD_UNTRAINED, RAW_V9_OOD_UNTRAINED):
        for t in raw_ood:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))

    v10_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    assert len(v10_vs_prior_hits) == 0, f"V10 vs V8+V9 skeleton overlap: {v10_vs_prior_hits}"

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
            "v10_vs_v8_v9_overlap": len(v10_vs_prior_hits),
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v10_benchmark(Path(td))
        print("V10 VIRGIN 134-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG:", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
