"""Unified Virgin 154-Task 5-Cycle + Zero-Shot 2-Bug Compositional Benchmark (`rsi_tasks_v12.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v12_cycles123.py`, 12 families)
  - Cycles 4–5 (below, 8 families) -> 20 distinct families across 5 sequential cycles:
      * 60 DISCOVER (3 diverse contexts × 20 families)
      * 40 GATE_VAL (2 distinct contexts × 20 families = 8/cycle for 2× external PoM statistical power!)
      * 40 HELD_OUT_TEST (2 multi-method / multi-module contexts × 20 families)
  - `COMPOSITIONAL_2BUG_8` (8 brand-new multi-method/multi-module programs containing TWO distinct bugs
    from TWO DIFFERENT CYCLES simultaneously — NEVER seen during any single-cycle training!)
  - `OOD_UNTRAINED` (6 zero-mechanism-overlap families — 100% untouched!)
  - `DEDICATED_V9_KL_RUST_SOURCES` (12 dedicated unlabeled generic Rust programs compiled via REAL `rustc`).

Programmatically enforces:
  1. Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel on every task.
  2. `154 / 154` pairwise-unique normalized AST skeletons within V12.
  3. `0 / 154` normalized AST skeleton overlap against ALL `520` tasks in `V8 + V9 + V10 + V11`!
  4. `0` family overlap between Cycles 1..5 (20 families) and `OOD_UNTRAINED` (6 families).
  5. `_oracle_gold` stripped completely before returning verified task dicts.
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
from rsi_tasks_structural_ood import normalize_rust_skeleton, verify_zero_skeleton_overlap
from rsi_tasks_structural_ood_v7 import extract_v7_type_markers
from rsi_tasks_v8 import RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5, RAW_V8_OOD_UNTRAINED
from rsi_tasks_v9 import (
    RAW_V9_CYCLES_1_TO_3,
    RAW_V9_CYCLES_4_TO_5,
    RAW_V9_OOD_UNTRAINED,
    load_verified_v9_kl_calib,
)
from rsi_tasks_v10 import (
    RAW_V10_COMPOSITIONAL_2BUG,
    RAW_V10_CYCLES_1_TO_3,
    RAW_V10_CYCLES_4_TO_5,
    RAW_V10_OOD_UNTRAINED,
)
from rsi_tasks_v11 import (
    RAW_V11_COMPOSITIONAL_2BUG,
    RAW_V11_CYCLES_1_TO_3,
    RAW_V11_CYCLES_4_TO_5,
    RAW_V11_OOD_UNTRAINED,
)
from rsi_tasks_v12_cycles123 import RAW_V12_CYCLES_1_TO_3

RAW_V12_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Iterators, Option, Cow & Boxed Slices (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: iter_copied_collect ---
            {
                "id": "v12_c4_f13_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn pick_negatives(xs: &[i32], lim: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x < 0 && **x >= lim).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_negatives(&[-9, -4, 0, -2, 5], -5), vec![-4, -2]); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_negatives(xs: &[i32], lim: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x < 0 && **x >= lim).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_negatives(&[-9, -4, 0, -2, 5], -5), vec![-4, -2]); }\n"
                ),
            },
            {
                "id": "v12_c4_f13_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct SliceFilter { data: Vec<u32>, rem: u32, div: u32 }\n"
                    "impl SliceFilter {\n"
                    "    fn pick(&self) -> Vec<u32> { self.data.iter().filter(|v| **v % self.div == self.rem).collect() }\n"
                    "}\n"
                    "fn main() { let s = SliceFilter { data: vec![1, 4, 7, 8], rem: 1, div: 3 }; assert_eq!(s.pick(), vec![1, 4, 7]); }\n"
                ),
                "_oracle_gold": (
                    "struct SliceFilter { data: Vec<u32>, rem: u32, div: u32 }\n"
                    "impl SliceFilter {\n"
                    "    fn pick(&self) -> Vec<u32> { self.data.iter().filter(|v| **v % self.div == self.rem).copied().collect() }\n"
                    "}\n"
                    "fn main() { let s = SliceFilter { data: vec![1, 4, 7, 8], rem: 1, div: 3 }; assert_eq!(s.pick(), vec![1, 4, 7]); }\n"
                ),
            },
            {
                "id": "v12_c4_f13_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn skip_and_gt(xs: &[i32], skip_n: usize, cut: i32) -> Vec<i32> {\n"
                    "    xs.iter().skip(skip_n).filter(|v| **v > cut).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(skip_and_gt(&[9, 2, 7, 1, 8], 1, 5), vec![7, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn skip_and_gt(xs: &[i32], skip_n: usize, cut: i32) -> Vec<i32> {\n"
                    "    xs.iter().skip(skip_n).filter(|v| **v > cut).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(skip_and_gt(&[9, 2, 7, 1, 8], 1, 5), vec![7, 8]); }\n"
                ),
            },
            # --- Family 4.2: option_as_mut_modify ---
            {
                "id": "v12_c4_f14_opt_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn extend_opt_vec(opt: &mut Option<Vec<u8>>, tail: &[u8]) {\n"
                    "    if opt.is_some() { opt.unwrap().extend_from_slice(tail); }\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1]); extend_opt_vec(&mut o, &[2, 3]); assert_eq!(o, Some(vec![1, 2, 3])); }\n"
                ),
                "_oracle_gold": (
                    "fn extend_opt_vec(opt: &mut Option<Vec<u8>>, tail: &[u8]) {\n"
                    "    if opt.is_some() { opt.as_mut().unwrap().extend_from_slice(tail); }\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1]); extend_opt_vec(&mut o, &[2, 3]); assert_eq!(o, Some(vec![1, 2, 3])); }\n"
                ),
            },
            {
                "id": "v12_c4_f14_opt_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptBuf { line: Option<String>, tag: &'static str, count: usize }\n"
                    "impl OptBuf {\n"
                    "    fn append_tag(&mut self) {\n"
                    "        if self.line.is_some() { self.line.unwrap().push_str(self.tag); self.count += 1; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = OptBuf { line: Some(String::from(\"a\")), tag: \"_z\", count: 0 }; b.append_tag(); assert_eq!(b.line.as_deref(), Some(\"a_z\")); assert_eq!(b.count, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct OptBuf { line: Option<String>, tag: &'static str, count: usize }\n"
                    "impl OptBuf {\n"
                    "    fn append_tag(&mut self) {\n"
                    "        if self.line.is_some() { self.line.as_mut().unwrap().push_str(self.tag); self.count += 1; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = OptBuf { line: Some(String::from(\"a\")), tag: \"_z\", count: 0 }; b.append_tag(); assert_eq!(b.line.as_deref(), Some(\"a_z\")); assert_eq!(b.count, 1); }\n"
                ),
            },
            {
                "id": "v12_c4_f14_opt_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn rev_opt_vec(slot: &mut Option<Vec<i32>>) -> usize {\n"
                    "    if slot.is_some() { slot.unwrap().reverse(); return slot.as_ref().unwrap().len(); }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![1, 2, 3]); assert_eq!(rev_opt_vec(&mut v), 3); assert_eq!(v, Some(vec![3, 2, 1])); }\n"
                ),
                "_oracle_gold": (
                    "fn rev_opt_vec(slot: &mut Option<Vec<i32>>) -> usize {\n"
                    "    if slot.is_some() { slot.as_mut().unwrap().reverse(); return slot.as_ref().unwrap().len(); }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![1, 2, 3]); assert_eq!(rev_opt_vec(&mut v), 3); assert_eq!(v, Some(vec![3, 2, 1])); }\n"
                ),
            },
            # --- Family 4.3: cow_into_owned ---
            {
                "id": "v12_c4_f15_cow_d1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn own_with_prefix(c: Cow<'_, str>, pfx: &str) -> String {\n"
                    "    let s: String = c;\n"
                    "    format!(\"{}{}\", pfx, s)\n"
                    "}\n"
                    "fn main() { assert_eq!(own_with_prefix(Cow::Borrowed(\"rs\"), \"kf_\"), \"kf_rs\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn own_with_prefix(c: Cow<'_, str>, pfx: &str) -> String {\n"
                    "    let s: String = c.into_owned();\n"
                    "    format!(\"{}{}\", pfx, s)\n"
                    "}\n"
                    "fn main() { assert_eq!(own_with_prefix(Cow::Borrowed(\"rs\"), \"kf_\"), \"kf_rs\"); }\n"
                ),
            },
            {
                "id": "v12_c4_f15_cow_d2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct TextNorm { min_len: usize, fallback: &'static str }\n"
                    "impl TextNorm {\n"
                    "    fn normalize(&self, raw: Cow<'_, str>) -> String {\n"
                    "        if raw.len() < self.min_len { self.fallback.to_string() } else { raw }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = TextNorm { min_len: 3, fallback: \"def\" }; assert_eq!(n.normalize(Cow::Borrowed(\"rust\")), \"rust\"); assert_eq!(n.normalize(Cow::Borrowed(\"a\")), \"def\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct TextNorm { min_len: usize, fallback: &'static str }\n"
                    "impl TextNorm {\n"
                    "    fn normalize(&self, raw: Cow<'_, str>) -> String {\n"
                    "        if raw.len() < self.min_len { self.fallback.to_string() } else { raw.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = TextNorm { min_len: 3, fallback: \"def\" }; assert_eq!(n.normalize(Cow::Borrowed(\"rust\")), \"rust\"); assert_eq!(n.normalize(Cow::Borrowed(\"a\")), \"def\"); }\n"
                ),
            },
            {
                "id": "v12_c4_f15_cow_d3",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn take_bytes(src: Cow<'_, [u8]>, pad: u8) -> Vec<u8> {\n"
                    "    let mut v: Vec<u8> = src;\n"
                    "    v.push(pad);\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(take_bytes(Cow::Borrowed(&[2, 4]), 9), vec![2, 4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn take_bytes(src: Cow<'_, [u8]>, pad: u8) -> Vec<u8> {\n"
                    "    let mut v: Vec<u8> = src.into_owned();\n"
                    "    v.push(pad);\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(take_bytes(Cow::Borrowed(&[2, 4]), 9), vec![2, 4, 9]); }\n"
                ),
            },
            # --- Family 4.4: vec_into_boxed_slice ---
            {
                "id": "v12_c4_f16_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn make_ramp(start: i32, len: usize) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = (0..len as i32).map(|i| start + i * 2).collect();\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_ramp(3, 3), &[3, 5, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn make_ramp(start: i32, len: usize) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = (0..len as i32).map(|i| start + i * 2).collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_ramp(3, 3), &[3, 5, 7]); }\n"
                ),
            },
            {
                "id": "v12_c4_f16_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct FramePack { hdr: u8, payload: Vec<u8>, tail: u8 }\n"
                    "impl FramePack {\n"
                    "    fn pack(mut self) -> Box<[u8]> {\n"
                    "        self.payload.insert(0, self.hdr);\n"
                    "        self.payload.push(self.tail);\n"
                    "        Box::new(self.payload)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FramePack { hdr: 1, payload: vec![5, 6], tail: 9 }; assert_eq!(&*f.pack(), &[1, 5, 6, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct FramePack { hdr: u8, payload: Vec<u8>, tail: u8 }\n"
                    "impl FramePack {\n"
                    "    fn pack(mut self) -> Box<[u8]> {\n"
                    "        self.payload.insert(0, self.hdr);\n"
                    "        self.payload.push(self.tail);\n"
                    "        self.payload.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FramePack { hdr: 1, payload: vec![5, 6], tail: 9 }; assert_eq!(&*f.pack(), &[1, 5, 6, 9]); }\n"
                ),
            },
            {
                "id": "v12_c4_f16_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn slice_doubled(xs: &[u32], extra: u32) -> Box<[u32]> {\n"
                    "    let mut out: Vec<u32> = xs.iter().map(|&x| x * 2).collect();\n"
                    "    out.push(extra);\n"
                    "    Box::new(out)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*slice_doubled(&[2, 5], 9), &[4, 10, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn slice_doubled(xs: &[u32], extra: u32) -> Box<[u32]> {\n"
                    "    let mut out: Vec<u32> = xs.iter().map(|&x| x * 2).collect();\n"
                    "    out.push(extra);\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*slice_doubled(&[2, 5], 9), &[4, 10, 9]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v12_c4_f13_iter_copied_gv1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn keep_lt(xs: &[i32], hi: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x < hi).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_lt(&[9, 2, 5, 1], 4), vec![2, 1]); }\n"
                ),
                "_oracle_gold": (
                    "fn keep_lt(xs: &[i32], hi: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x < hi).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_lt(&[9, 2, 5, 1], 4), vec![2, 1]); }\n"
                ),
            },
            {
                "id": "v12_c4_f13_iter_copied_gv2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct OddPick { nums: Vec<i32>, cap: usize }\n"
                    "impl OddPick {\n"
                    "    fn first_odds(&self) -> Vec<i32> { self.nums.iter().filter(|v| **v % 2 != 0).take(self.cap).collect() }\n"
                    "}\n"
                    "fn main() { let o = OddPick { nums: vec![2, 3, 5, 7], cap: 2 }; assert_eq!(o.first_odds(), vec![3, 5]); }\n"
                ),
                "_oracle_gold": (
                    "struct OddPick { nums: Vec<i32>, cap: usize }\n"
                    "impl OddPick {\n"
                    "    fn first_odds(&self) -> Vec<i32> { self.nums.iter().filter(|v| **v % 2 != 0).take(self.cap).copied().collect() }\n"
                    "}\n"
                    "fn main() { let o = OddPick { nums: vec![2, 3, 5, 7], cap: 2 }; assert_eq!(o.first_odds(), vec![3, 5]); }\n"
                ),
            },
            {
                "id": "v12_c4_f14_opt_mut_gv1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptVec { xs: Option<Vec<i32>>, bias: i32 }\n"
                    "impl OptVec {\n"
                    "    fn add(&mut self, x: i32) { if self.xs.is_some() { self.xs.unwrap().push(x + self.bias); } }\n"
                    "}\n"
                    "fn main() { let mut o = OptVec { xs: Some(vec![1]), bias: 2 }; o.add(5); assert_eq!(o.xs, Some(vec![1, 7])); }\n"
                ),
                "_oracle_gold": (
                    "struct OptVec { xs: Option<Vec<i32>>, bias: i32 }\n"
                    "impl OptVec {\n"
                    "    fn add(&mut self, x: i32) { if self.xs.is_some() { self.xs.as_mut().unwrap().push(x + self.bias); } }\n"
                    "}\n"
                    "fn main() { let mut o = OptVec { xs: Some(vec![1]), bias: 2 }; o.add(5); assert_eq!(o.xs, Some(vec![1, 7])); }\n"
                ),
            },
            {
                "id": "v12_c4_f14_opt_mut_gv2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn push_char_opt(s: &mut Option<String>, ch: char) -> bool {\n"
                    "    if s.is_some() { s.unwrap().push(ch); return true; }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"k\")); assert!(push_char_opt(&mut s, 'f')); assert_eq!(s.as_deref(), Some(\"kf\")); }\n"
                ),
                "_oracle_gold": (
                    "fn push_char_opt(s: &mut Option<String>, ch: char) -> bool {\n"
                    "    if s.is_some() { s.as_mut().unwrap().push(ch); return true; }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"k\")); assert!(push_char_opt(&mut s, 'f')); assert_eq!(s.as_deref(), Some(\"kf\")); }\n"
                ),
            },
            {
                "id": "v12_c4_f15_cow_gv1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "enum CaseMode { Keep, Upper }\n"
                    "fn materialize(c: Cow<'_, str>, mode: CaseMode) -> String {\n"
                    "    match mode { CaseMode::Upper => c.to_uppercase(), CaseMode::Keep => c }\n"
                    "}\n"
                    "fn main() { assert_eq!(materialize(Cow::Borrowed(\"ok\"), CaseMode::Keep), \"ok\"); assert_eq!(materialize(Cow::Borrowed(\"ok\"), CaseMode::Upper), \"OK\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "enum CaseMode { Keep, Upper }\n"
                    "fn materialize(c: Cow<'_, str>, mode: CaseMode) -> String {\n"
                    "    match mode { CaseMode::Upper => c.to_uppercase(), CaseMode::Keep => c.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(materialize(Cow::Borrowed(\"ok\"), CaseMode::Keep), \"ok\"); assert_eq!(materialize(Cow::Borrowed(\"ok\"), CaseMode::Upper), \"OK\"); }\n"
                ),
            },
            {
                "id": "v12_c4_f15_cow_gv2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn own_or_neg(xs: Cow<'_, [i32]>, neg: bool) -> Vec<i32> {\n"
                    "    if neg { xs.iter().map(|&x| -x).collect() } else { xs }\n"
                    "}\n"
                    "fn main() { assert_eq!(own_or_neg(Cow::Borrowed(&[1, 2]), false), vec![1, 2]); assert_eq!(own_or_neg(Cow::Borrowed(&[1, 2]), true), vec![-1, -2]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn own_or_neg(xs: Cow<'_, [i32]>, neg: bool) -> Vec<i32> {\n"
                    "    if neg { xs.iter().map(|&x| -x).collect() } else { xs.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(own_or_neg(Cow::Borrowed(&[1, 2]), false), vec![1, 2]); assert_eq!(own_or_neg(Cow::Borrowed(&[1, 2]), true), vec![-1, -2]); }\n"
                ),
            },
            {
                "id": "v12_c4_f16_boxed_slice_gv1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn freeze_rev(xs: &[i32]) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().copied().rev().collect();\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*freeze_rev(&[1, 2, 3]), &[3, 2, 1]); }\n"
                ),
                "_oracle_gold": (
                    "fn freeze_rev(xs: &[i32]) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().copied().rev().collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*freeze_rev(&[1, 2, 3]), &[3, 2, 1]); }\n"
                ),
            },
            {
                "id": "v12_c4_f16_boxed_slice_gv2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct FixedList { vals: Vec<i32>, scale: i32 }\n"
                    "impl FixedList {\n"
                    "    fn into_scaled(self) -> Box<[i32]> {\n"
                    "        let v: Vec<i32> = self.vals.into_iter().map(|x| x * self.scale).collect();\n"
                    "        Box::new(v)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FixedList { vals: vec![2, 4], scale: 3 }; assert_eq!(&*f.into_scaled(), &[6, 12]); }\n"
                ),
                "_oracle_gold": (
                    "struct FixedList { vals: Vec<i32>, scale: i32 }\n"
                    "impl FixedList {\n"
                    "    fn into_scaled(self) -> Box<[i32]> {\n"
                    "        let v: Vec<i32> = self.vals.into_iter().map(|x| x * self.scale).collect();\n"
                    "        v.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FixedList { vals: vec![2, 4], scale: 3 }; assert_eq!(&*f.into_scaled(), &[6, 12]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v12_c4_f13_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod slice_sel {\n"
                    "    pub struct Gate { vals: Vec<i32>, cut: i32 }\n"
                    "    impl Gate {\n"
                    "        pub fn new(vals: Vec<i32>, cut: i32) -> Self { Self { vals, cut } }\n"
                    "        pub fn pass(&self) -> Vec<i32> { self.vals.iter().filter(|x| **x >= self.cut).collect() }\n"
                    "        pub fn sum_pass(&self) -> i32 { self.pass().into_iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = slice_sel::Gate::new(vec![1, 5, 3, 8], 5); assert_eq!(g.pass(), vec![5, 8]); assert_eq!(g.sum_pass(), 13); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_sel {\n"
                    "    pub struct Gate { vals: Vec<i32>, cut: i32 }\n"
                    "    impl Gate {\n"
                    "        pub fn new(vals: Vec<i32>, cut: i32) -> Self { Self { vals, cut } }\n"
                    "        pub fn pass(&self) -> Vec<i32> { self.vals.iter().filter(|x| **x >= self.cut).copied().collect() }\n"
                    "        pub fn sum_pass(&self) -> i32 { self.pass().into_iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = slice_sel::Gate::new(vec![1, 5, 3, 8], 5); assert_eq!(g.pass(), vec![5, 8]); assert_eq!(g.sum_pass(), 13); }\n"
                ),
            },
            {
                "id": "v12_c4_f13_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct BatchView { items: Vec<u16>, mask: u16, limit: usize }\n"
                    "impl BatchView {\n"
                    "    fn active(&self) -> Vec<u16> { self.items.iter().filter(|v| (**v & self.mask) == self.mask).take(self.limit).collect() }\n"
                    "    fn count(&self) -> usize { self.active().len() }\n"
                    "}\n"
                    "fn main() { let b = BatchView { items: vec![1, 3, 5, 7], mask: 3, limit: 2 }; assert_eq!(b.active(), vec![3, 7]); assert_eq!(b.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct BatchView { items: Vec<u16>, mask: u16, limit: usize }\n"
                    "impl BatchView {\n"
                    "    fn active(&self) -> Vec<u16> { self.items.iter().filter(|v| (**v & self.mask) == self.mask).take(self.limit).copied().collect() }\n"
                    "    fn count(&self) -> usize { self.active().len() }\n"
                    "}\n"
                    "fn main() { let b = BatchView { items: vec![1, 3, 5, 7], mask: 3, limit: 2 }; assert_eq!(b.active(), vec![3, 7]); assert_eq!(b.count(), 2); }\n"
                ),
            },
            {
                "id": "v12_c4_f14_opt_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod opt_log {\n"
                    "    pub struct Slot { buf: Option<String>, cap: usize }\n"
                    "    impl Slot {\n"
                    "        pub fn new(init: &str, cap: usize) -> Self { Self { buf: Some(init.to_string()), cap } }\n"
                    "        pub fn append(&mut self, tail: &str) {\n"
                    "            if self.buf.as_ref().map(|s| s.len() + tail.len()).unwrap_or(self.cap + 1) <= self.cap {\n"
                    "                self.buf.unwrap().push_str(tail);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn read(&self) -> Option<&str> { self.buf.as_deref() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = opt_log::Slot::new(\"a\", 4); s.append(\"bc\"); s.append(\"def\"); assert_eq!(s.read(), Some(\"abc\")); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_log {\n"
                    "    pub struct Slot { buf: Option<String>, cap: usize }\n"
                    "    impl Slot {\n"
                    "        pub fn new(init: &str, cap: usize) -> Self { Self { buf: Some(init.to_string()), cap } }\n"
                    "        pub fn append(&mut self, tail: &str) {\n"
                    "            if self.buf.as_ref().map(|s| s.len() + tail.len()).unwrap_or(self.cap + 1) <= self.cap {\n"
                    "                self.buf.as_mut().unwrap().push_str(tail);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn read(&self) -> Option<&str> { self.buf.as_deref() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = opt_log::Slot::new(\"a\", 4); s.append(\"bc\"); s.append(\"def\"); assert_eq!(s.read(), Some(\"abc\")); }\n"
                ),
            },
            {
                "id": "v12_c4_f14_opt_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptAcc { vals: Option<Vec<i32>>, gain: i32 }\n"
                    "impl OptAcc {\n"
                    "    fn push_scaled(&mut self, x: i32) {\n"
                    "        if self.vals.is_some() { self.vals.unwrap().push(x * self.gain); }\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.vals.as_ref().map(|v| v.iter().sum()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut a = OptAcc { vals: Some(vec![1]), gain: 4 }; a.push_scaled(3); a.push_scaled(2); assert_eq!(a.sum(), 21); }\n"
                ),
                "_oracle_gold": (
                    "struct OptAcc { vals: Option<Vec<i32>>, gain: i32 }\n"
                    "impl OptAcc {\n"
                    "    fn push_scaled(&mut self, x: i32) {\n"
                    "        if self.vals.is_some() { self.vals.as_mut().unwrap().push(x * self.gain); }\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.vals.as_ref().map(|v| v.iter().sum()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut a = OptAcc { vals: Some(vec![1]), gain: 4 }; a.push_scaled(3); a.push_scaled(2); assert_eq!(a.sum(), 21); }\n"
                ),
            },
            {
                "id": "v12_c4_f15_cow_t1",
                "family": "cow_into_owned",
                "buggy": (
                    "mod cow_wrap {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct Resolver { suffix: &'static str }\n"
                    "    impl Resolver {\n"
                    "        pub fn new(suffix: &'static str) -> Self { Self { suffix } }\n"
                    "        pub fn resolve(&self, name: Cow<'_, str>) -> String {\n"
                    "            if name.ends_with(self.suffix) { name } else { format!(\"{}{}\", name, self.suffix) }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; let r = cow_wrap::Resolver::new(\".rs\"); assert_eq!(r.resolve(Cow::Borrowed(\"a.rs\")), \"a.rs\"); assert_eq!(r.resolve(Cow::Borrowed(\"b\")), \"b.rs\"); }\n"
                ),
                "_oracle_gold": (
                    "mod cow_wrap {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct Resolver { suffix: &'static str }\n"
                    "    impl Resolver {\n"
                    "        pub fn new(suffix: &'static str) -> Self { Self { suffix } }\n"
                    "        pub fn resolve(&self, name: Cow<'_, str>) -> String {\n"
                    "            if name.ends_with(self.suffix) { name.into_owned() } else { format!(\"{}{}\", name, self.suffix) }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; let r = cow_wrap::Resolver::new(\".rs\"); assert_eq!(r.resolve(Cow::Borrowed(\"a.rs\")), \"a.rs\"); assert_eq!(r.resolve(Cow::Borrowed(\"b\")), \"b.rs\"); }\n"
                ),
            },
            {
                "id": "v12_c4_f15_cow_t2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct ByteNorm { floor: u8 }\n"
                    "impl ByteNorm {\n"
                    "    fn ensure_owned(&self, data: Cow<'_, [u8]>, clamp: bool) -> Vec<u8> {\n"
                    "        if clamp { data.iter().map(|&b| b.max(self.floor)).collect() } else { data }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = ByteNorm { floor: 5 }; assert_eq!(n.ensure_owned(Cow::Borrowed(&[2, 8]), false), vec![2, 8]); assert_eq!(n.ensure_owned(Cow::Borrowed(&[2, 8]), true), vec![5, 8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct ByteNorm { floor: u8 }\n"
                    "impl ByteNorm {\n"
                    "    fn ensure_owned(&self, data: Cow<'_, [u8]>, clamp: bool) -> Vec<u8> {\n"
                    "        if clamp { data.iter().map(|&b| b.max(self.floor)).collect() } else { data.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = ByteNorm { floor: 5 }; assert_eq!(n.ensure_owned(Cow::Borrowed(&[2, 8]), false), vec![2, 8]); assert_eq!(n.ensure_owned(Cow::Borrowed(&[2, 8]), true), vec![5, 8]); }\n"
                ),
            },
            {
                "id": "v12_c4_f16_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod slice_pack {\n"
                    "    pub struct Collector { vals: Vec<u32>, bias: u32 }\n"
                    "    impl Collector {\n"
                    "        pub fn new(bias: u32) -> Self { Self { vals: Vec::new(), bias } }\n"
                    "        pub fn add(&mut self, x: u32) { self.vals.push(x + self.bias); }\n"
                    "        pub fn freeze(self) -> Box<[u32]> { Box::new(self.vals) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = slice_pack::Collector::new(2); c.add(3); c.add(7); assert_eq!(&*c.freeze(), &[5, 9]); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_pack {\n"
                    "    pub struct Collector { vals: Vec<u32>, bias: u32 }\n"
                    "    impl Collector {\n"
                    "        pub fn new(bias: u32) -> Self { Self { vals: Vec::new(), bias } }\n"
                    "        pub fn add(&mut self, x: u32) { self.vals.push(x + self.bias); }\n"
                    "        pub fn freeze(self) -> Box<[u32]> { self.vals.into_boxed_slice() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = slice_pack::Collector::new(2); c.add(3); c.add(7); assert_eq!(&*c.freeze(), &[5, 9]); }\n"
                ),
            },
            {
                "id": "v12_c4_f16_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct TapePack { elems: Vec<i32>, mult: i32 }\n"
                    "impl TapePack {\n"
                    "    fn push(&mut self, v: i32) { self.elems.push(v * self.mult); }\n"
                    "    fn seal(self) -> Box<[i32]> { Box::new(self.elems) }\n"
                    "}\n"
                    "fn main() { let mut t = TapePack { elems: Vec::new(), mult: 2 }; t.push(4); t.push(6); assert_eq!(&*t.seal(), &[8, 12]); }\n"
                ),
                "_oracle_gold": (
                    "struct TapePack { elems: Vec<i32>, mult: i32 }\n"
                    "impl TapePack {\n"
                    "    fn push(&mut self, v: i32) { self.elems.push(v * self.mult); }\n"
                    "    fn seal(self) -> Box<[i32]> { self.elems.into_boxed_slice() }\n"
                    "}\n"
                    "fn main() { let mut t = TapePack { elems: Vec::new(), mult: 2 }; t.push(4); t.push(6); assert_eq!(&*t.seal(), &[8, 12]); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 5: Sync Init, Float Ordering, Arc Threads & Option Deref (4 families)
    # =========================================================================
    5: {
        "discover": [
            # --- Family 5.1: oncelock_get_or_init ---
            {
                "id": "v12_c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn first_product(cell: &OnceLock<i32>, a: i32, b: i32) -> i32 {\n"
                    "    *cell = a * b;\n"
                    "    *cell.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(first_product(&c, 4, 5), 20); assert_eq!(first_product(&c, 9, 9), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn first_product(cell: &OnceLock<i32>, a: i32, b: i32) -> i32 {\n"
                    "    *cell.get_or_init(|| a * b)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(first_product(&c, 4, 5), 20); assert_eq!(first_product(&c, 9, 9), 20); }\n"
                ),
            },
            {
                "id": "v12_c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct InitSum { slot: OnceLock<u32>, bias: u32 }\n"
                    "impl InitSum {\n"
                    "    fn compute(&self, xs: &[u32]) -> u32 {\n"
                    "        *self.slot = xs.iter().sum::<u32>() + self.bias;\n"
                    "        *self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = InitSum { slot: OnceLock::new(), bias: 3 }; assert_eq!(s.compute(&[2, 5]), 10); assert_eq!(s.compute(&[99]), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct InitSum { slot: OnceLock<u32>, bias: u32 }\n"
                    "impl InitSum {\n"
                    "    fn compute(&self, xs: &[u32]) -> u32 {\n"
                    "        *self.slot.get_or_init(|| xs.iter().sum::<u32>() + self.bias)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = InitSum { slot: OnceLock::new(), bias: 3 }; assert_eq!(s.compute(&[2, 5]), 10); assert_eq!(s.compute(&[99]), 10); }\n"
                ),
            },
            {
                "id": "v12_c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_upper<'a>(slot: &'a OnceLock<String>, raw: &str) -> &'a str {\n"
                    "    *slot = raw.to_uppercase();\n"
                    "    slot.get().unwrap()\n"
                    "}\n"
                    "fn main() { let l = OnceLock::new(); assert_eq!(latch_upper(&l, \"ok\"), \"OK\"); assert_eq!(latch_upper(&l, \"no\"), \"OK\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_upper<'a>(slot: &'a OnceLock<String>, raw: &str) -> &'a str {\n"
                    "    slot.get_or_init(|| raw.to_uppercase())\n"
                    "}\n"
                    "fn main() { let l = OnceLock::new(); assert_eq!(latch_upper(&l, \"ok\"), \"OK\"); assert_eq!(latch_upper(&l, \"no\"), \"OK\"); }\n"
                ),
            },
            # --- Family 5.2: f64_total_cmp_sort ---
            {
                "id": "v12_c5_f18_f64_sort_d1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn sorted_pair_sum(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort();\n"
                    "    xs[0] + xs[1]\n"
                    "}\n"
                    "fn main() { assert_eq!(sorted_pair_sum(vec![8.5, 1.5, 4.0, 2.5]), 4.0); }\n"
                ),
                "_oracle_gold": (
                    "fn sorted_pair_sum(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    xs[0] + xs[1]\n"
                    "}\n"
                    "fn main() { assert_eq!(sorted_pair_sum(vec![8.5, 1.5, 4.0, 2.5]), 4.0); }\n"
                ),
            },
            {
                "id": "v12_c5_f18_f64_sort_d2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct ReadingSet { vals: Vec<f64>, bias: f64 }\n"
                    "impl ReadingSet {\n"
                    "    fn second_lowest(&mut self) -> f64 {\n"
                    "        self.vals.sort();\n"
                    "        self.vals[1] + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = ReadingSet { vals: vec![7.0, 2.0, 4.5], bias: 0.5 }; assert_eq!(r.second_lowest(), 5.0); }\n"
                ),
                "_oracle_gold": (
                    "struct ReadingSet { vals: Vec<f64>, bias: f64 }\n"
                    "impl ReadingSet {\n"
                    "    fn second_lowest(&mut self) -> f64 {\n"
                    "        self.vals.sort_by(f64::total_cmp);\n"
                    "        self.vals[1] + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = ReadingSet { vals: vec![7.0, 2.0, 4.5], bias: 0.5 }; assert_eq!(r.second_lowest(), 5.0); }\n"
                ),
            },
            {
                "id": "v12_c5_f18_f64_sort_d3",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn top_k_floats(xs: &[f64], k: usize) -> Vec<f64> {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort();\n"
                    "    v.into_iter().rev().take(k).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(top_k_floats(&[1.5, 9.0, 4.5, 6.0], 2), vec![9.0, 6.0]); }\n"
                ),
                "_oracle_gold": (
                    "fn top_k_floats(xs: &[f64], k: usize) -> Vec<f64> {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort_by(f64::total_cmp);\n"
                    "    v.into_iter().rev().take(k).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(top_k_floats(&[1.5, 9.0, 4.5, 6.0], 2), vec![9.0, 6.0]); }\n"
                ),
            },
            # --- Family 5.3: arc_clone_thread_move ---
            {
                "id": "v12_c5_f19_arc_thread_d1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn parallel_minmax(xs: Arc<Vec<i32>>) -> i32 {\n"
                    "    let h = thread::spawn(move || xs.iter().copied().max().unwrap_or(0));\n"
                    "    let lo = xs.iter().copied().min().unwrap_or(0);\n"
                    "    h.join().unwrap() - lo\n"
                    "}\n"
                    "fn main() { assert_eq!(parallel_minmax(Arc::new(vec![3, 10, 4])), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn parallel_minmax(xs: Arc<Vec<i32>>) -> i32 {\n"
                    "    let bg = Arc::clone(&xs);\n"
                    "    let h = thread::spawn(move || bg.iter().copied().max().unwrap_or(0));\n"
                    "    let lo = xs.iter().copied().min().unwrap_or(0);\n"
                    "    h.join().unwrap() - lo\n"
                    "}\n"
                    "fn main() { assert_eq!(parallel_minmax(Arc::new(vec![3, 10, 4])), 7); }\n"
                ),
            },
            {
                "id": "v12_c5_f19_arc_thread_d2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct SharedSlice { vals: Arc<Vec<u32>>, mult: u32 }\n"
                    "impl SharedSlice {\n"
                    "    fn eval(self) -> u32 {\n"
                    "        let h = thread::spawn(move || self.vals.iter().sum::<u32>());\n"
                    "        let cnt = self.vals.len() as u32;\n"
                    "        h.join().unwrap() + cnt * self.mult\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SharedSlice { vals: Arc::new(vec![2, 4]), mult: 5 }; assert_eq!(s.eval(), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct SharedSlice { vals: Arc<Vec<u32>>, mult: u32 }\n"
                    "impl SharedSlice {\n"
                    "    fn eval(self) -> u32 {\n"
                    "        let v = Arc::clone(&self.vals);\n"
                    "        let h = thread::spawn(move || v.iter().sum::<u32>());\n"
                    "        let cnt = self.vals.len() as u32;\n"
                    "        h.join().unwrap() + cnt * self.mult\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SharedSlice { vals: Arc::new(vec![2, 4]), mult: 5 }; assert_eq!(s.eval(), 16); }\n"
                ),
            },
            {
                "id": "v12_c5_f19_arc_thread_d3",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn dual_count(txt: Arc<String>, target: u8) -> usize {\n"
                    "    let h1 = thread::spawn(move || txt.len());\n"
                    "    let h2 = thread::spawn(move || txt.bytes().filter(|&b| b == target).count());\n"
                    "    h1.join().unwrap() + h2.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(dual_count(Arc::new(String::from(\"rust_r\")), b'r'), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn dual_count(txt: Arc<String>, target: u8) -> usize {\n"
                    "    let t1 = Arc::clone(&txt);\n"
                    "    let h1 = thread::spawn(move || t1.len());\n"
                    "    let h2 = thread::spawn(move || txt.bytes().filter(|&b| b == target).count());\n"
                    "    h1.join().unwrap() + h2.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(dual_count(Arc::new(String::from(\"rust_r\")), b'r'), 8); }\n"
                ),
            },
            # --- Family 5.4: option_as_deref_str ---
            {
                "id": "v12_c5_f20_as_deref_d1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn unwrap_name<'a>(opt: &'a Option<String>, def: &'a str) -> &'a str {\n"
                    "    opt.as_ref().unwrap_or(def)\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"ok\")); assert_eq!(unwrap_name(&s, \"x\"), \"ok\"); assert_eq!(unwrap_name(&None, \"x\"), \"x\"); }\n"
                ),
                "_oracle_gold": (
                    "fn unwrap_name<'a>(opt: &'a Option<String>, def: &'a str) -> &'a str {\n"
                    "    opt.as_deref().unwrap_or(def)\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"ok\")); assert_eq!(unwrap_name(&s, \"x\"), \"ok\"); assert_eq!(unwrap_name(&None, \"x\"), \"x\"); }\n"
                ),
            },
            {
                "id": "v12_c5_f20_as_deref_d2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct UserOpt { nick: Option<String>, tier: u8, active: bool }\n"
                    "impl UserOpt {\n"
                    "    fn nick_or(&self, fb: &'static str) -> &str {\n"
                    "        if self.active { self.nick.as_ref().unwrap_or(fb) } else { fb }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = UserOpt { nick: Some(String::from(\"al\")), tier: 1, active: true }; assert_eq!(u.nick_or(\"off\"), \"al\"); assert_eq!(u.tier, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct UserOpt { nick: Option<String>, tier: u8, active: bool }\n"
                    "impl UserOpt {\n"
                    "    fn nick_or(&self, fb: &'static str) -> &str {\n"
                    "        if self.active { self.nick.as_deref().unwrap_or(fb) } else { fb }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = UserOpt { nick: Some(String::from(\"al\")), tier: 1, active: true }; assert_eq!(u.nick_or(\"off\"), \"al\"); assert_eq!(u.tier, 1); }\n"
                ),
            },
            {
                "id": "v12_c5_f20_as_deref_d3",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn is_yes(flag: &Option<String>) -> bool {\n"
                    "    matches!(flag.as_ref(), Some(\"yes\") | Some(\"y\"))\n"
                    "}\n"
                    "fn main() { assert!(is_yes(&Some(String::from(\"yes\")))); assert!(!is_yes(&Some(String::from(\"no\")))); }\n"
                ),
                "_oracle_gold": (
                    "fn is_yes(flag: &Option<String>) -> bool {\n"
                    "    matches!(flag.as_deref(), Some(\"yes\") | Some(\"y\"))\n"
                    "}\n"
                    "fn main() { assert!(is_yes(&Some(String::from(\"yes\")))); assert!(!is_yes(&Some(String::from(\"no\")))); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v12_c5_f17_oncelock_gv1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn cache_sq(c: &OnceLock<u32>, n: u32) -> u32 {\n"
                    "    *c = n * n + 1;\n"
                    "    *c.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(cache_sq(&c, 4), 17); assert_eq!(cache_sq(&c, 9), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn cache_sq(c: &OnceLock<u32>, n: u32) -> u32 {\n"
                    "    *c.get_or_init(|| n * n + 1)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(cache_sq(&c, 4), 17); assert_eq!(cache_sq(&c, 9), 17); }\n"
                ),
            },
            {
                "id": "v12_c5_f17_oncelock_gv2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyLen { len: OnceLock<usize>, pad: usize }\n"
                    "impl LazyLen {\n"
                    "    fn init_from(&self, s: &str) -> usize {\n"
                    "        *self.len = s.len() + self.pad;\n"
                    "        *self.len.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyLen { len: OnceLock::new(), pad: 2 }; assert_eq!(l.init_from(\"abc\"), 5); assert_eq!(l.init_from(\"zzzzzz\"), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyLen { len: OnceLock<usize>, pad: usize }\n"
                    "impl LazyLen {\n"
                    "    fn init_from(&self, s: &str) -> usize {\n"
                    "        *self.len.get_or_init(|| s.len() + self.pad)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyLen { len: OnceLock::new(), pad: 2 }; assert_eq!(l.init_from(\"abc\"), 5); assert_eq!(l.init_from(\"zzzzzz\"), 5); }\n"
                ),
            },
            {
                "id": "v12_c5_f18_f64_sort_gv1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn lowest_f64(mut xs: Vec<f64>, offset: f64) -> f64 {\n"
                    "    xs.sort();\n"
                    "    xs[0] + offset\n"
                    "}\n"
                    "fn main() { assert_eq!(lowest_f64(vec![5.0, 1.5, 3.0], 0.5), 2.0); }\n"
                ),
                "_oracle_gold": (
                    "fn lowest_f64(mut xs: Vec<f64>, offset: f64) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    xs[0] + offset\n"
                    "}\n"
                    "fn main() { assert_eq!(lowest_f64(vec![5.0, 1.5, 3.0], 0.5), 2.0); }\n"
                ),
            },
            {
                "id": "v12_c5_f18_f64_sort_gv2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct FloatBag { xs: Vec<f64>, scale: f64 }\n"
                    "impl FloatBag {\n"
                    "    fn sorted_top(&mut self) -> f64 { self.xs.sort(); *self.xs.last().unwrap() * self.scale }\n"
                    "}\n"
                    "fn main() { let mut b = FloatBag { xs: vec![2.25, 9.5, 4.0], scale: 2.0 }; assert_eq!(b.sorted_top(), 19.0); }\n"
                ),
                "_oracle_gold": (
                    "struct FloatBag { xs: Vec<f64>, scale: f64 }\n"
                    "impl FloatBag {\n"
                    "    fn sorted_top(&mut self) -> f64 { self.xs.sort_by(f64::total_cmp); *self.xs.last().unwrap() * self.scale }\n"
                    "}\n"
                    "fn main() { let mut b = FloatBag { xs: vec![2.25, 9.5, 4.0], scale: 2.0 }; assert_eq!(b.sorted_top(), 19.0); }\n"
                ),
            },
            {
                "id": "v12_c5_f19_arc_thread_gv1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn fork_sum_plus(v: Arc<Vec<i32>>, k: i32) -> i32 {\n"
                    "    let h = thread::spawn(move || v.iter().sum::<i32>());\n"
                    "    h.join().unwrap() + v[0] * k\n"
                    "}\n"
                    "fn main() { assert_eq!(fork_sum_plus(Arc::new(vec![2, 5, 3]), 4), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn fork_sum_plus(v: Arc<Vec<i32>>, k: i32) -> i32 {\n"
                    "    let v2 = Arc::clone(&v);\n"
                    "    let h = thread::spawn(move || v2.iter().sum::<i32>());\n"
                    "    h.join().unwrap() + v[0] * k\n"
                    "}\n"
                    "fn main() { assert_eq!(fork_sum_plus(Arc::new(vec![2, 5, 3]), 4), 18); }\n"
                ),
            },
            {
                "id": "v12_c5_f19_arc_thread_gv2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn two_str_jobs(s: Arc<String>) -> usize {\n"
                    "    let a = thread::spawn(move || s.len());\n"
                    "    let b = thread::spawn(move || s.chars().count());\n"
                    "    a.join().unwrap() + b.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(two_str_jobs(Arc::new(String::from(\"rust\"))), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn two_str_jobs(s: Arc<String>) -> usize {\n"
                    "    let s1 = Arc::clone(&s);\n"
                    "    let a = thread::spawn(move || s1.len());\n"
                    "    let b = thread::spawn(move || s.chars().count());\n"
                    "    a.join().unwrap() + b.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(two_str_jobs(Arc::new(String::from(\"rust\"))), 8); }\n"
                ),
            },
            {
                "id": "v12_c5_f20_as_deref_gv1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn check_env(e: &Option<String>) -> i32 {\n"
                    "    match e.as_ref() { Some(\"prod\") => 2, Some(\"dev\") => 1, _ => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(check_env(&Some(String::from(\"prod\"))), 2); assert_eq!(check_env(&None), 0); }\n"
                ),
                "_oracle_gold": (
                    "fn check_env(e: &Option<String>) -> i32 {\n"
                    "    match e.as_deref() { Some(\"prod\") => 2, Some(\"dev\") => 1, _ => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(check_env(&Some(String::from(\"prod\"))), 2); assert_eq!(check_env(&None), 0); }\n"
                ),
            },
            {
                "id": "v12_c5_f20_as_deref_gv2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct OptLabel { text: Option<String>, def: &'static str, code: u8 }\n"
                    "impl OptLabel {\n"
                    "    fn text_str(&self) -> &str { self.text.as_ref().unwrap_or(self.def) }\n"
                    "}\n"
                    "fn main() { let l = OptLabel { text: Some(String::from(\"hi\")), def: \"x\", code: 3 }; assert_eq!(l.text_str(), \"hi\"); assert_eq!(l.code, 3); }\n"
                ),
                "_oracle_gold": (
                    "struct OptLabel { text: Option<String>, def: &'static str, code: u8 }\n"
                    "impl OptLabel {\n"
                    "    fn text_str(&self) -> &str { self.text.as_deref().unwrap_or(self.def) }\n"
                    "}\n"
                    "fn main() { let l = OptLabel { text: Some(String::from(\"hi\")), def: \"x\", code: 3 }; assert_eq!(l.text_str(), \"hi\"); assert_eq!(l.code, 3); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v12_c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod once_mod {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct HashCache { val: OnceLock<u32>, salt: u32 }\n"
                    "    impl HashCache {\n"
                    "        pub fn new(salt: u32) -> Self { Self { val: OnceLock::new(), salt } }\n"
                    "        pub fn get_or_calc(&self, x: u32) -> u32 {\n"
                    "            *self.val = (x ^ self.salt) + 1;\n"
                    "            *self.val.get().unwrap()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = once_mod::HashCache::new(6); assert_eq!(h.get_or_calc(3), 6); assert_eq!(h.get_or_calc(99), 6); }\n"
                ),
                "_oracle_gold": (
                    "mod once_mod {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct HashCache { val: OnceLock<u32>, salt: u32 }\n"
                    "    impl HashCache {\n"
                    "        pub fn new(salt: u32) -> Self { Self { val: OnceLock::new(), salt } }\n"
                    "        pub fn get_or_calc(&self, x: u32) -> u32 {\n"
                    "            *self.val.get_or_init(|| (x ^ self.salt) + 1)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = once_mod::HashCache::new(6); assert_eq!(h.get_or_calc(3), 6); assert_eq!(h.get_or_calc(99), 6); }\n"
                ),
            },
            {
                "id": "v12_c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct BannerOnce { cached: OnceLock<String>, sep: &'static str }\n"
                    "impl BannerOnce {\n"
                    "    fn first_join(&self, a: &str, b: &str) -> &str {\n"
                    "        *self.cached = format!(\"{}{}{}\", a, self.sep, b);\n"
                    "        self.cached.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = BannerOnce { cached: OnceLock::new(), sep: \"-\" }; assert_eq!(b.first_join(\"k\", \"f\"), \"k-f\"); assert_eq!(b.first_join(\"x\", \"y\"), \"k-f\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct BannerOnce { cached: OnceLock<String>, sep: &'static str }\n"
                    "impl BannerOnce {\n"
                    "    fn first_join(&self, a: &str, b: &str) -> &str {\n"
                    "        self.cached.get_or_init(|| format!(\"{}{}{}\", a, self.sep, b))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = BannerOnce { cached: OnceLock::new(), sep: \"-\" }; assert_eq!(b.first_join(\"k\", \"f\"), \"k-f\"); assert_eq!(b.first_join(\"x\", \"y\"), \"k-f\"); }\n"
                ),
            },
            {
                "id": "v12_c5_f18_f64_sort_t1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "mod float_rank {\n"
                    "    pub struct Bucket { vals: Vec<f64>, gain: f64 }\n"
                    "    impl Bucket {\n"
                    "        pub fn new(vals: Vec<f64>, gain: f64) -> Self { Self { vals, gain } }\n"
                    "        pub fn best(&mut self) -> f64 {\n"
                    "            self.vals.sort();\n"
                    "            *self.vals.last().unwrap() * self.gain\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = float_rank::Bucket::new(vec![1.5, 4.5, 2.0], 2.0); assert_eq!(b.best(), 9.0); }\n"
                ),
                "_oracle_gold": (
                    "mod float_rank {\n"
                    "    pub struct Bucket { vals: Vec<f64>, gain: f64 }\n"
                    "    impl Bucket {\n"
                    "        pub fn new(vals: Vec<f64>, gain: f64) -> Self { Self { vals, gain } }\n"
                    "        pub fn best(&mut self) -> f64 {\n"
                    "            self.vals.sort_by(f64::total_cmp);\n"
                    "            *self.vals.last().unwrap() * self.gain\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = float_rank::Bucket::new(vec![1.5, 4.5, 2.0], 2.0); assert_eq!(b.best(), 9.0); }\n"
                ),
            },
            {
                "id": "v12_c5_f18_f64_sort_t2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Quantile { nums: Vec<f64> }\n"
                    "impl Quantile {\n"
                    "    fn add(&mut self, x: f64) { self.nums.push(x); }\n"
                    "    fn mid(&mut self) -> f64 {\n"
                    "        self.nums.sort();\n"
                    "        self.nums[self.nums.len() / 2]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = Quantile { nums: vec![8.0, 1.5] }; q.add(3.5); assert_eq!(q.mid(), 3.5); }\n"
                ),
                "_oracle_gold": (
                    "struct Quantile { nums: Vec<f64> }\n"
                    "impl Quantile {\n"
                    "    fn add(&mut self, x: f64) { self.nums.push(x); }\n"
                    "    fn mid(&mut self) -> f64 {\n"
                    "        self.nums.sort_by(f64::total_cmp);\n"
                    "        self.nums[self.nums.len() / 2]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = Quantile { nums: vec![8.0, 1.5] }; q.add(3.5); assert_eq!(q.mid(), 3.5); }\n"
                ),
            },
            {
                "id": "v12_c5_f19_arc_thread_t1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "mod par_eval {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Worker { xs: Arc<Vec<u32>>, offset: u32 }\n"
                    "    impl Worker {\n"
                    "        pub fn new(v: Vec<u32>, offset: u32) -> Self { Self { xs: Arc::new(v), offset } }\n"
                    "        pub fn compute(self) -> u32 {\n"
                    "            let h = thread::spawn(move || self.xs.iter().sum::<u32>());\n"
                    "            let n = self.xs.len() as u32;\n"
                    "            h.join().unwrap() + n + self.offset\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = par_eval::Worker::new(vec![4, 6], 5); assert_eq!(w.compute(), 17); }\n"
                ),
                "_oracle_gold": (
                    "mod par_eval {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Worker { xs: Arc<Vec<u32>>, offset: u32 }\n"
                    "    impl Worker {\n"
                    "        pub fn new(v: Vec<u32>, offset: u32) -> Self { Self { xs: Arc::new(v), offset } }\n"
                    "        pub fn compute(self) -> u32 {\n"
                    "            let x2 = Arc::clone(&self.xs);\n"
                    "            let h = thread::spawn(move || x2.iter().sum::<u32>());\n"
                    "            let n = self.xs.len() as u32;\n"
                    "            h.join().unwrap() + n + self.offset\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = par_eval::Worker::new(vec![4, 6], 5); assert_eq!(w.compute(), 17); }\n"
                ),
            },
            {
                "id": "v12_c5_f19_arc_thread_t2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct SplitJob { text: Arc<String>, bonus: usize }\n"
                    "impl SplitJob {\n"
                    "    fn score(&self) -> usize {\n"
                    "        let t1 = thread::spawn(move || self.text.len());\n"
                    "        let t2 = thread::spawn(move || self.text.bytes().filter(|&b| b == b'k').count());\n"
                    "        t1.join().unwrap() + t2.join().unwrap() + self.bonus\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = SplitJob { text: Arc::new(String::from(\"kfk\")), bonus: 1 }; assert_eq!(j.score(), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct SplitJob { text: Arc<String>, bonus: usize }\n"
                    "impl SplitJob {\n"
                    "    fn score(&self) -> usize {\n"
                    "        let a = Arc::clone(&self.text);\n"
                    "        let b = Arc::clone(&self.text);\n"
                    "        let t1 = thread::spawn(move || a.len());\n"
                    "        let t2 = thread::spawn(move || b.bytes().filter(|&b| b == b'k').count());\n"
                    "        t1.join().unwrap() + t2.join().unwrap() + self.bonus\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = SplitJob { text: Arc::new(String::from(\"kfk\")), bonus: 1 }; assert_eq!(j.score(), 6); }\n"
                ),
            },
            {
                "id": "v12_c5_f20_as_deref_t1",
                "family": "option_as_deref_str",
                "buggy": (
                    "mod cfg_opt {\n"
                    "    pub struct Entry { key: Option<String>, retries: u8 }\n"
                    "    impl Entry {\n"
                    "        pub fn new(key: Option<String>, retries: u8) -> Self { Self { key, retries } }\n"
                    "        pub fn key_or(&self, fb: &'static str) -> &str { self.key.as_ref().unwrap_or(fb) }\n"
                    "        pub fn can_retry(&self) -> bool { self.retries > 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = cfg_opt::Entry::new(Some(String::from(\"k1\")), 2); assert_eq!(e.key_or(\"no\"), \"k1\"); assert!(e.can_retry()); }\n"
                ),
                "_oracle_gold": (
                    "mod cfg_opt {\n"
                    "    pub struct Entry { key: Option<String>, retries: u8 }\n"
                    "    impl Entry {\n"
                    "        pub fn new(key: Option<String>, retries: u8) -> Self { Self { key, retries } }\n"
                    "        pub fn key_or(&self, fb: &'static str) -> &str { self.key.as_deref().unwrap_or(fb) }\n"
                    "        pub fn can_retry(&self) -> bool { self.retries > 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = cfg_opt::Entry::new(Some(String::from(\"k1\")), 2); assert_eq!(e.key_or(\"no\"), \"k1\"); assert!(e.can_retry()); }\n"
                ),
            },
            {
                "id": "v12_c5_f20_as_deref_t2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct RoleOpt { role: Option<String>, level: u32 }\n"
                    "impl RoleOpt {\n"
                    "    fn rank(&self) -> u32 {\n"
                    "        match self.role.as_ref() { Some(\"root\") => self.level * 10, Some(_) => self.level, None => 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = RoleOpt { role: Some(String::from(\"root\")), level: 3 }; assert_eq!(r.rank(), 30); }\n"
                ),
                "_oracle_gold": (
                    "struct RoleOpt { role: Option<String>, level: u32 }\n"
                    "impl RoleOpt {\n"
                    "    fn rank(&self) -> u32 {\n"
                    "        match self.role.as_deref() { Some(\"root\") => self.level * 10, Some(_) => self.level, None => 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = RoleOpt { role: Some(String::from(\"root\")), level: 3 }; assert_eq!(r.rank(), 30); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 8 BRAND-NEW ZERO-SHOT 2-BUG CROSS-CYCLE COMPOSITIONAL TASKS (NEVER TRAINED!)
# Each program simultaneously has 2 distinct bugs from 2 DIFFERENT cycles!
# =============================================================================
RAW_V12_COMPOSITIONAL_2BUG: List[Dict[str, str]] = [
    {
        "id": "v12_comp_01_c1_c2_refcell_btree",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct PairTag { a: u8, b: u8 }\n"
            "struct TagBook { set: RefCell<BTreeSet<PairTag>>, limit: usize }\n"
            "impl TagBook {\n"
            "    fn insert(&self, a: u8, b: u8) {\n"
            "        if self.set.borrow().len() < self.limit { self.set.insert(PairTag { a, b }); }\n"
            "    }\n"
            "    fn count(&self) -> usize { self.set.borrow().len() }\n"
            "}\n"
            "fn main() { let t = TagBook { set: RefCell::new(BTreeSet::new()), limit: 4 }; t.insert(1, 2); t.insert(1, 2); t.insert(3, 4); assert_eq!(t.count(), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct PairTag { a: u8, b: u8 }\n"
            "struct TagBook { set: RefCell<BTreeSet<PairTag>>, limit: usize }\n"
            "impl TagBook {\n"
            "    fn insert(&self, a: u8, b: u8) {\n"
            "        if self.set.borrow().len() < self.limit { self.set.borrow_mut().insert(PairTag { a, b }); }\n"
            "    }\n"
            "    fn count(&self) -> usize { self.set.borrow().len() }\n"
            "}\n"
            "fn main() { let t = TagBook { set: RefCell::new(BTreeSet::new()), limit: 4 }; t.insert(1, 2); t.insert(1, 2); t.insert(3, 4); assert_eq!(t.count(), 2); }\n"
        ),
    },
    {
        "id": "v12_comp_02_c2_c3_entry_mutex",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::BTreeMap;\n"
            "use std::sync::Mutex;\n"
            "struct SafeBins { bins: Mutex<BTreeMap<u16, i32>>, bonus: i32 }\n"
            "impl SafeBins {\n"
            "    fn add(&self, k: u16, v: i32) { self.bins.entry(k).or_insert(self.bonus) += v; }\n"
            "    fn read(&self, k: u16) -> i32 { *self.bins.lock().unwrap().get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let s = SafeBins { bins: Mutex::new(BTreeMap::new()), bonus: 1 }; s.add(2, 4); s.add(2, 5); assert_eq!(s.read(2), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeMap;\n"
            "use std::sync::Mutex;\n"
            "struct SafeBins { bins: Mutex<BTreeMap<u16, i32>>, bonus: i32 }\n"
            "impl SafeBins {\n"
            "    fn add(&self, k: u16, v: i32) { *self.bins.lock().unwrap().entry(k).or_insert(self.bonus) += v; }\n"
            "    fn read(&self, k: u16) -> i32 { *self.bins.lock().unwrap().get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let s = SafeBins { bins: Mutex::new(BTreeMap::new()), bonus: 1 }; s.add(2, 4); s.add(2, 5); assert_eq!(s.read(2), 10); }\n"
        ),
    },
    {
        "id": "v12_comp_03_c3_c4_rwlock_iter",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::sync::RwLock;\n"
            "struct SharedFilter { vals: RwLock<Vec<u32>>, min_v: u32 }\n"
            "impl SharedFilter {\n"
            "    fn matching(&self) -> Vec<u32> { self.vals.iter().filter(|x| **x >= self.min_v).collect() }\n"
            "    fn count(&self) -> usize { self.matching().len() }\n"
            "}\n"
            "fn main() { let f = SharedFilter { vals: RwLock::new(vec![2, 5, 1, 9]), min_v: 5 }; assert_eq!(f.matching(), vec![5, 9]); assert_eq!(f.count(), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::RwLock;\n"
            "struct SharedFilter { vals: RwLock<Vec<u32>>, min_v: u32 }\n"
            "impl SharedFilter {\n"
            "    fn matching(&self) -> Vec<u32> { self.vals.read().unwrap().iter().filter(|x| **x >= self.min_v).copied().collect() }\n"
            "    fn count(&self) -> usize { self.matching().len() }\n"
            "}\n"
            "fn main() { let f = SharedFilter { vals: RwLock::new(vec![2, 5, 1, 9]), min_v: 5 }; assert_eq!(f.matching(), vec![5, 9]); assert_eq!(f.count(), 2); }\n"
        ),
    },
    {
        "id": "v12_comp_04_c4_c5_cow_oncelock",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct CachedName { slot: OnceLock<String>, def: &'static str }\n"
            "impl CachedName {\n"
            "    fn init_name(&self, raw: Cow<'_, str>) -> &str {\n"
            "        let owned: String = if raw.is_empty() { self.def.to_string() } else { raw };\n"
            "        *self.slot = owned;\n"
            "        self.slot.get().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let c = CachedName { slot: OnceLock::new(), def: \"none\" }; assert_eq!(c.init_name(Cow::Borrowed(\"kf\")), \"kf\"); assert_eq!(c.init_name(Cow::Borrowed(\"other\")), \"kf\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct CachedName { slot: OnceLock<String>, def: &'static str }\n"
            "impl CachedName {\n"
            "    fn init_name(&self, raw: Cow<'_, str>) -> &str {\n"
            "        self.slot.get_or_init(|| if raw.is_empty() { self.def.to_string() } else { raw.into_owned() })\n"
            "    }\n"
            "}\n"
            "fn main() { let c = CachedName { slot: OnceLock::new(), def: \"none\" }; assert_eq!(c.init_name(Cow::Borrowed(\"kf\")), \"kf\"); assert_eq!(c.init_name(Cow::Borrowed(\"other\")), \"kf\"); }\n"
        ),
    },
    {
        "id": "v12_comp_05_c1_c3_cell_atomic",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicUsize, Ordering};\n"
            "struct SplitCounter { fast: Cell<usize>, shared: AtomicUsize, mult: usize }\n"
            "impl SplitCounter {\n"
            "    fn bump(&self, k: usize) {\n"
            "        *self.fast += k * self.mult;\n"
            "        *self.shared += k;\n"
            "    }\n"
            "}\n"
            "fn main() { let s = SplitCounter { fast: Cell::new(2), shared: AtomicUsize::new(5), mult: 3 }; s.bump(4); assert_eq!(s.fast.get(), 14); assert_eq!(s.shared.load(Ordering::Relaxed), 9); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicUsize, Ordering};\n"
            "struct SplitCounter { fast: Cell<usize>, shared: AtomicUsize, mult: usize }\n"
            "impl SplitCounter {\n"
            "    fn bump(&self, k: usize) {\n"
            "        self.fast.set(self.fast.get() + k * self.mult);\n"
            "        self.shared.fetch_add(k, Ordering::Relaxed);\n"
            "    }\n"
            "}\n"
            "fn main() { let s = SplitCounter { fast: Cell::new(2), shared: AtomicUsize::new(5), mult: 3 }; s.bump(4); assert_eq!(s.fast.get(), 14); assert_eq!(s.shared.load(Ordering::Relaxed), 9); }\n"
        ),
    },
    {
        "id": "v12_comp_06_c1_c4_refcell_boxed",
        "family": "comp_c1_c4",
        "buggy": (
            "use std::cell::RefCell;\n"
            "struct AccumSlice { items: RefCell<Vec<u32>>, bias: u32 }\n"
            "impl AccumSlice {\n"
            "    fn record(&self, v: u32) { self.items.push(v + self.bias); }\n"
            "    fn finish(self) -> Box<[u32]> { Box::new(self.items.into_inner()) }\n"
            "}\n"
            "fn main() { let a = AccumSlice { items: RefCell::new(Vec::new()), bias: 1 }; a.record(3); a.record(8); assert_eq!(&*a.finish(), &[4, 9]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "struct AccumSlice { items: RefCell<Vec<u32>>, bias: u32 }\n"
            "impl AccumSlice {\n"
            "    fn record(&self, v: u32) { self.items.borrow_mut().push(v + self.bias); }\n"
            "    fn finish(self) -> Box<[u32]> { self.items.into_inner().into_boxed_slice() }\n"
            "}\n"
            "fn main() { let a = AccumSlice { items: RefCell::new(Vec::new()), bias: 1 }; a.record(3); a.record(8); assert_eq!(&*a.finish(), &[4, 9]); }\n"
        ),
    },
    {
        "id": "v12_comp_07_c2_c5_btree_f64",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct TagId(u8, u8);\n"
            "struct DualReport { tags: BTreeSet<TagId>, vals: Vec<f64> }\n"
            "impl DualReport {\n"
            "    fn add_tag(&mut self, a: u8, b: u8) { self.tags.insert(TagId(a, b)); }\n"
            "    fn min_val(&mut self) -> f64 { self.vals.sort(); self.vals[0] }\n"
            "}\n"
            "fn main() { let mut r = DualReport { tags: BTreeSet::new(), vals: vec![4.5, 1.25, 3.0] }; r.add_tag(1, 2); r.add_tag(1, 2); assert_eq!(r.tags.len(), 1); assert_eq!(r.min_val(), 1.25); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct TagId(u8, u8);\n"
            "struct DualReport { tags: BTreeSet<TagId>, vals: Vec<f64> }\n"
            "impl DualReport {\n"
            "    fn add_tag(&mut self, a: u8, b: u8) { self.tags.insert(TagId(a, b)); }\n"
            "    fn min_val(&mut self) -> f64 { self.vals.sort_by(f64::total_cmp); self.vals[0] }\n"
            "}\n"
            "fn main() { let mut r = DualReport { tags: BTreeSet::new(), vals: vec![4.5, 1.25, 3.0] }; r.add_tag(1, 2); r.add_tag(1, 2); assert_eq!(r.tags.len(), 1); assert_eq!(r.min_val(), 1.25); }\n"
        ),
    },
    {
        "id": "v12_comp_08_c1_c5_refcellread_oncelock",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct MaxLatch { data: RefCell<Vec<i32>>, peak: OnceLock<i32> }\n"
            "impl MaxLatch {\n"
            "    fn current_max(&self) -> i32 { self.data.iter().copied().max().unwrap_or(0) }\n"
            "    fn latched_max(&self) -> i32 { *self.peak = self.current_max(); *self.peak.get().unwrap() }\n"
            "}\n"
            "fn main() { let m = MaxLatch { data: RefCell::new(vec![2, 7]), peak: OnceLock::new() }; assert_eq!(m.latched_max(), 7); m.data.borrow_mut().push(20); assert_eq!(m.current_max(), 20); assert_eq!(m.latched_max(), 7); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct MaxLatch { data: RefCell<Vec<i32>>, peak: OnceLock<i32> }\n"
            "impl MaxLatch {\n"
            "    fn current_max(&self) -> i32 { self.data.borrow().iter().copied().max().unwrap_or(0) }\n"
            "    fn latched_max(&self) -> i32 { *self.peak.get_or_init(|| self.current_max()) }\n"
            "}\n"
            "fn main() { let m = MaxLatch { data: RefCell::new(vec![2, 7]), peak: OnceLock::new() }; assert_eq!(m.latched_max(), 7); m.data.borrow_mut().push(20); assert_eq!(m.current_max(), 20); assert_eq!(m.latched_max(), 7); }\n"
        ),
    },
]

# 6 brand-new zero-mechanism-overlap UNTRAINED OOD families (0 overlap vs ALL 520 V8+V9+V10+V11 tasks!)
RAW_V12_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v12_u01_option_ok_or",
        "family": "ood_option_ok_or",
        "buggy": (
            "fn require_code(opt: Option<u16>, offset: u16) -> Result<u16, &'static str> {\n"
            "    let v: Result<u16, &'static str> = opt;\n"
            "    v.map(|x| x + offset)\n"
            "}\n"
            "fn main() { assert_eq!(require_code(Some(5), 3), Ok(8)); assert!(require_code(None, 3).is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn require_code(opt: Option<u16>, offset: u16) -> Result<u16, &'static str> {\n"
            "    let v: Result<u16, &'static str> = opt.ok_or(\"missing\");\n"
            "    v.map(|x| x + offset)\n"
            "}\n"
            "fn main() { assert_eq!(require_code(Some(5), 3), Ok(8)); assert!(require_code(None, 3).is_err()); }\n"
        ),
    },
    {
        "id": "v12_u02_string_push_str",
        "family": "ood_string_push_str",
        "buggy": (
            "fn build_url(scheme: &str, host: &str, path: &str) -> String {\n"
            "    let mut s = String::from(scheme);\n"
            "    s.push(\"://\");\n"
            "    s.push_str(host);\n"
            "    s.push_str(path);\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(build_url(\"http\", \"box\", \"/v12\"), \"http://box/v12\"); }\n"
        ),
        "_oracle_gold": (
            "fn build_url(scheme: &str, host: &str, path: &str) -> String {\n"
            "    let mut s = String::from(scheme);\n"
            "    s.push_str(\"://\");\n"
            "    s.push_str(host);\n"
            "    s.push_str(path);\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(build_url(\"http\", \"box\", \"/v12\"), \"http://box/v12\"); }\n"
        ),
    },
    {
        "id": "v12_u03_str_parse_turbofish",
        "family": "ood_str_parse_turbofish",
        "buggy": (
            "fn sum_two_strs(a: &str, b: &str) -> i32 {\n"
            "    a.parse().unwrap() + b.parse::<i32>().unwrap()\n"
            "}\n"
            "fn main() { assert_eq!(sum_two_strs(\"15\", \"27\"), 42); }\n"
        ),
        "_oracle_gold": (
            "fn sum_two_strs(a: &str, b: &str) -> i32 {\n"
            "    a.parse::<i32>().unwrap() + b.parse::<i32>().unwrap()\n"
            "}\n"
            "fn main() { assert_eq!(sum_two_strs(\"15\", \"27\"), 42); }\n"
        ),
    },
    {
        "id": "v12_u04_vec_extend_from_slice",
        "family": "ood_vec_extend_from_slice",
        "buggy": (
            "mod vec_append {\n"
            "    pub fn concat_slices(head: &[i32], tail: &[i32]) -> Vec<i32> {\n"
            "        let mut out = head.to_vec();\n"
            "        out.push(tail);\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(vec_append::concat_slices(&[1, 2], &[3, 4]), vec![1, 2, 3, 4]); }\n"
        ),
        "_oracle_gold": (
            "mod vec_append {\n"
            "    pub fn concat_slices(head: &[i32], tail: &[i32]) -> Vec<i32> {\n"
            "        let mut out = head.to_vec();\n"
            "        out.extend_from_slice(tail);\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(vec_append::concat_slices(&[1, 2], &[3, 4]), vec![1, 2, 3, 4]); }\n"
        ),
    },
    {
        "id": "v12_u05_option_take_noncopy",
        "family": "ood_option_take_noncopy",
        "buggy": (
            "struct Payload(Vec<u8>);\n"
            "struct MailBox { msg: Option<Payload>, seen: usize }\n"
            "impl MailBox {\n"
            "    fn drain_len(&mut self) -> usize {\n"
            "        let p = self.msg.unwrap();\n"
            "        self.seen += p.0.len();\n"
            "        self.seen\n"
            "    }\n"
            "}\n"
            "fn main() { let mut m = MailBox { msg: Some(Payload(vec![1, 2, 3])), seen: 1 }; assert_eq!(m.drain_len(), 4); assert!(m.msg.is_none()); }\n"
        ),
        "_oracle_gold": (
            "struct Payload(Vec<u8>);\n"
            "struct MailBox { msg: Option<Payload>, seen: usize }\n"
            "impl MailBox {\n"
            "    fn drain_len(&mut self) -> usize {\n"
            "        let p = self.msg.take().unwrap();\n"
            "        self.seen += p.0.len();\n"
            "        self.seen\n"
            "    }\n"
            "}\n"
            "fn main() { let mut m = MailBox { msg: Some(Payload(vec![1, 2, 3])), seen: 1 }; assert_eq!(m.drain_len(), 4); assert!(m.msg.is_none()); }\n"
        ),
    },
    {
        "id": "v12_u06_result_map_err",
        "family": "ood_result_map_err",
        "buggy": (
            "mod err_conv {\n"
            "    pub fn parse_positive(s: &str) -> Result<u32, String> {\n"
            "        let r: Result<u32, &str> = s.parse::<u32>().map_err(|_| \"bad_num\");\n"
            "        r\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(err_conv::parse_positive(\"42\"), Ok(42)); assert!(err_conv::parse_positive(\"zz\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "mod err_conv {\n"
            "    pub fn parse_positive(s: &str) -> Result<u32, String> {\n"
            "        let r: Result<u32, &str> = s.parse::<u32>().map_err(|_| \"bad_num\");\n"
            "        r.map_err(|e| e.to_string())\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(err_conv::parse_positive(\"42\"), Ok(42)); assert!(err_conv::parse_positive(\"zz\").is_err()); }\n"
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
        "rustc_full_err": concise_rustc_diag(err_b, max_lines=24),
        "error_codes": extract_error_codes(err_b),
        "required_asserts": req_asserts,
        "required_main_norm": req_main,
        "required_helper_calls": req_calls,
        "required_type_markers": req_markers,
        "skeleton": normalize_rust_skeleton(b_src),
    }


def load_verified_v12_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 154 virgin V12 tasks + prove 154/154 unique & 0 overlap against ALL 520 tasks in V8+V9+V10+V11!"""
    raw_cycles = {**RAW_V12_CYCLES_1_TO_3, **RAW_V12_CYCLES_4_TO_5}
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

    comp_2bug = [_verify_one(t, tmpdir) for t in RAW_V12_COMPOSITIONAL_2BUG]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V12_OOD_UNTRAINED]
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
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V12: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 520 tasks in V8 + V9 + V10 + V11!
    prior_skeletons = set()
    prior_count = 0
    for raw_c in (
        RAW_V8_CYCLES_1_TO_3,
        RAW_V8_CYCLES_4_TO_5,
        RAW_V9_CYCLES_1_TO_3,
        RAW_V9_CYCLES_4_TO_5,
        RAW_V10_CYCLES_1_TO_3,
        RAW_V10_CYCLES_4_TO_5,
        RAW_V11_CYCLES_1_TO_3,
        RAW_V11_CYCLES_4_TO_5,
    ):
        for c in raw_c.values():
            for sp in ("discover", "gate_val", "test"):
                for t in c[sp]:
                    prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
                    prior_count += 1
    for raw_extra in (
        RAW_V8_OOD_UNTRAINED,
        RAW_V9_OOD_UNTRAINED,
        RAW_V10_COMPOSITIONAL_2BUG,
        RAW_V10_OOD_UNTRAINED,
        RAW_V11_COMPOSITIONAL_2BUG,
        RAW_V11_OOD_UNTRAINED,
    ):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            prior_count += 1

    v12_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    assert len(v12_vs_prior_hits) == 0, f"V12 vs V8+V9+V10+V11 ({prior_count} tasks) skeleton overlap: {v12_vs_prior_hits}"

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
            "v12_vs_v8_v9_v10_v11_overlap": len(v12_vs_prior_hits),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v12_benchmark(Path(td))
        print("V12 VIRGIN 154-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG:", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
