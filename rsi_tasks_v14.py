"""Unified Virgin 154-Task 5-Cycle + Multi-Diagnostic Zero-Shot 2-Bug Compositional Benchmark (`rsi_tasks_v14.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v14_cycles123.py`, 12 families)
  - Cycles 4–5 (below, 8 families) -> 20 distinct families across 5 sequential cycles:
      * 60 DISCOVER (3 diverse contexts × 20 families)
      * 40 GATE_VAL (2 distinct contexts × 20 families = 8/cycle)
      * 40 HELD_OUT_TEST (2 multi-method / multi-module contexts × 20 families)
  - `COMPOSITIONAL_2BUG_8` (8 brand-new multi-method/multi-struct programs containing TWO distinct bugs
    from TWO DIFFERENT CYCLES simultaneously — NEVER seen during any single-cycle training! —
    programmatically verified to emit `>= 2` simultaneous `rustc` error diagnostics in 1 shot!)
  - `OOD_UNTRAINED` (6 zero-mechanism-overlap families — 100% untouched!)
  - `DEDICATED_V9_KL_RUST_SOURCES` (12 dedicated unlabeled generic Rust programs compiled via REAL `rustc`).

Programmatically enforces:
  1. Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel on every task.
  2. `154 / 154` pairwise-unique normalized AST skeletons within V14.
  3. `0 / 154` normalized AST skeleton overlap against ALL `828` tasks in `V8 + V9 + V10 + V11 + V12 + V13`!
  4. `0` family overlap between Cycles 1..5 (20 families) and `OOD_UNTRAINED` (6 families).
  5. Every `COMPOSITIONAL_2BUG_8` task emits `>= 2` simultaneous `error[E...]` diagnostics in `rustc_full_err`.
  6. `_oracle_gold` stripped completely before returning verified task dicts.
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
from rsi_tasks_v12 import (
    RAW_V12_COMPOSITIONAL_2BUG,
    RAW_V12_CYCLES_1_TO_3,
    RAW_V12_CYCLES_4_TO_5,
    RAW_V12_OOD_UNTRAINED,
)
from rsi_tasks_v13 import (
    RAW_V13_COMPOSITIONAL_2BUG,
    RAW_V13_CYCLES_1_TO_3,
    RAW_V13_CYCLES_4_TO_5,
    RAW_V13_OOD_UNTRAINED,
)
from rsi_tasks_v14_cycles123 import RAW_V14_CYCLES_1_TO_3

RAW_V14_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Iterators, Option, Cow & Boxed Slices (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: iter_copied_collect ---
            {
                "id": "v14_c4_f13_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn keep_non_neg(xs: &[i32], lim: usize) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x >= 0).take(lim).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_non_neg(&[-3, 4, -1, 7, 9], 2), vec![4, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn keep_non_neg(xs: &[i32], lim: usize) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x >= 0).take(lim).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_non_neg(&[-3, 4, -1, 7, 9], 2), vec![4, 7]); }\n"
                ),
            },
            {
                "id": "v14_c4_f13_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct EvenTail { vals: Vec<i32>, skip_n: usize, lo: i32 }\n"
                    "impl EvenTail {\n"
                    "    fn collect_evens(&self) -> Vec<i32> {\n"
                    "        self.vals.iter().skip(self.skip_n).filter(|v| **v % 2 == 0 && **v >= self.lo).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = EvenTail { vals: vec![8, 2, 5, 6, 4], skip_n: 1, lo: 4 }; assert_eq!(e.collect_evens(), vec![6, 4]); }\n"
                ),
                "_oracle_gold": (
                    "struct EvenTail { vals: Vec<i32>, skip_n: usize, lo: i32 }\n"
                    "impl EvenTail {\n"
                    "    fn collect_evens(&self) -> Vec<i32> {\n"
                    "        self.vals.iter().skip(self.skip_n).filter(|v| **v % 2 == 0 && **v >= self.lo).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = EvenTail { vals: vec![8, 2, 5, 6, 4], skip_n: 1, lo: 4 }; assert_eq!(e.collect_evens(), vec![6, 4]); }\n"
                ),
            },
            {
                "id": "v14_c4_f13_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn pick_gt_rev(xs: &[u32], cut: u32) -> Vec<u32> {\n"
                    "    let res: Vec<u32> = xs.iter().rev().filter(|v| **v > cut).collect();\n"
                    "    res\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_gt_rev(&[2, 7, 1, 9], 5), vec![9, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_gt_rev(xs: &[u32], cut: u32) -> Vec<u32> {\n"
                    "    let res: Vec<u32> = xs.iter().rev().filter(|v| **v > cut).copied().collect();\n"
                    "    res\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_gt_rev(&[2, 7, 1, 9], 5), vec![9, 7]); }\n"
                ),
            },
            # --- Family 4.2: option_as_mut_modify ---
            {
                "id": "v14_c4_f14_opt_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn push_pair_opt(slot: &mut Option<Vec<i32>>, a: i32, b: i32) -> usize {\n"
                    "    if slot.is_some() {\n"
                    "        slot.unwrap().push(a);\n"
                    "        slot.as_mut().unwrap().push(b);\n"
                    "        return slot.as_ref().unwrap().len();\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1]); assert_eq!(push_pair_opt(&mut o, 4, 7), 3); assert_eq!(o, Some(vec![1, 4, 7])); }\n"
                ),
                "_oracle_gold": (
                    "fn push_pair_opt(slot: &mut Option<Vec<i32>>, a: i32, b: i32) -> usize {\n"
                    "    if slot.is_some() {\n"
                    "        slot.as_mut().unwrap().push(a);\n"
                    "        slot.as_mut().unwrap().push(b);\n"
                    "        return slot.as_ref().unwrap().len();\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1]); assert_eq!(push_pair_opt(&mut o, 4, 7), 3); assert_eq!(o, Some(vec![1, 4, 7])); }\n"
                ),
            },
            {
                "id": "v14_c4_f14_opt_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptLog { line: Option<String>, sep: char, edits: u32 }\n"
                    "impl OptLog {\n"
                    "    fn append_word(&mut self, w: &str) {\n"
                    "        if self.line.is_some() {\n"
                    "            self.line.unwrap().push(self.sep);\n"
                    "            self.line.as_mut().unwrap().push_str(w);\n"
                    "            self.edits += 1;\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = OptLog { line: Some(String::from(\"a\")), sep: '_', edits: 0 }; l.append_word(\"b\"); assert_eq!(l.line.as_deref(), Some(\"a_b\")); assert_eq!(l.edits, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct OptLog { line: Option<String>, sep: char, edits: u32 }\n"
                    "impl OptLog {\n"
                    "    fn append_word(&mut self, w: &str) {\n"
                    "        if self.line.is_some() {\n"
                    "            self.line.as_mut().unwrap().push(self.sep);\n"
                    "            self.line.as_mut().unwrap().push_str(w);\n"
                    "            self.edits += 1;\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = OptLog { line: Some(String::from(\"a\")), sep: '_', edits: 0 }; l.append_word(\"b\"); assert_eq!(l.line.as_deref(), Some(\"a_b\")); assert_eq!(l.edits, 1); }\n"
                ),
            },
            {
                "id": "v14_c4_f14_opt_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn dedup_opt_vec(v: &mut Option<Vec<u8>>, extra: u8) -> usize {\n"
                    "    if v.is_some() {\n"
                    "        v.unwrap().dedup();\n"
                    "        v.as_mut().unwrap().push(extra);\n"
                    "        return v.as_ref().unwrap().len();\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![1, 1, 2, 2]); assert_eq!(dedup_opt_vec(&mut v, 9), 3); assert_eq!(v, Some(vec![1, 2, 9])); }\n"
                ),
                "_oracle_gold": (
                    "fn dedup_opt_vec(v: &mut Option<Vec<u8>>, extra: u8) -> usize {\n"
                    "    if v.is_some() {\n"
                    "        v.as_mut().unwrap().dedup();\n"
                    "        v.as_mut().unwrap().push(extra);\n"
                    "        return v.as_ref().unwrap().len();\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![1, 1, 2, 2]); assert_eq!(dedup_opt_vec(&mut v, 9), 3); assert_eq!(v, Some(vec![1, 2, 9])); }\n"
                ),
            },
            # --- Family 4.3: cow_into_owned ---
            {
                "id": "v14_c4_f15_cow_d1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn maybe_lower(s: Cow<'_, str>, lower: bool, pfx: &str) -> String {\n"
                    "    if lower { format!(\"{}{}\", pfx, s.to_lowercase()) } else { s }\n"
                    "}\n"
                    "fn main() { assert_eq!(maybe_lower(Cow::Borrowed(\"KF\"), false, \"#\"), \"KF\"); assert_eq!(maybe_lower(Cow::Borrowed(\"KF\"), true, \"#\"), \"#kf\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn maybe_lower(s: Cow<'_, str>, lower: bool, pfx: &str) -> String {\n"
                    "    if lower { format!(\"{}{}\", pfx, s.to_lowercase()) } else { s.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(maybe_lower(Cow::Borrowed(\"KF\"), false, \"#\"), \"KF\"); assert_eq!(maybe_lower(Cow::Borrowed(\"KF\"), true, \"#\"), \"#kf\"); }\n"
                ),
            },
            {
                "id": "v14_c4_f15_cow_d2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct ByteOwn { xor_k: u8, apply: bool }\n"
                    "impl ByteOwn {\n"
                    "    fn convert(&self, xs: Cow<'_, [u8]>) -> Vec<u8> {\n"
                    "        if self.apply { xs.iter().map(|&b| b ^ self.xor_k).collect() } else { xs }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = ByteOwn { xor_k: 1, apply: false }; assert_eq!(b.convert(Cow::Borrowed(&[2, 4])), vec![2, 4]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct ByteOwn { xor_k: u8, apply: bool }\n"
                    "impl ByteOwn {\n"
                    "    fn convert(&self, xs: Cow<'_, [u8]>) -> Vec<u8> {\n"
                    "        if self.apply { xs.iter().map(|&b| b ^ self.xor_k).collect() } else { xs.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = ByteOwn { xor_k: 1, apply: false }; assert_eq!(b.convert(Cow::Borrowed(&[2, 4])), vec![2, 4]); }\n"
                ),
            },
            {
                "id": "v14_c4_f15_cow_d3",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn own_with_tail(c: Cow<'_, str>, sep: char, tail: &str) -> String {\n"
                    "    let mut out: String = c;\n"
                    "    out.push(sep);\n"
                    "    out.push_str(tail);\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(own_with_tail(Cow::Borrowed(\"kf\"), '_', \"14\"), \"kf_14\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn own_with_tail(c: Cow<'_, str>, sep: char, tail: &str) -> String {\n"
                    "    let mut out: String = c.into_owned();\n"
                    "    out.push(sep);\n"
                    "    out.push_str(tail);\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(own_with_tail(Cow::Borrowed(\"kf\"), '_', \"14\"), \"kf_14\"); }\n"
                ),
            },
            # --- Family 4.4: vec_into_boxed_slice ---
            {
                "id": "v14_c4_f16_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn make_odds(n: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for i in 0..n { out.push(i * 2 + 1); }\n"
                    "    Box::new(out)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_odds(3), &[1, 3, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn make_odds(n: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for i in 0..n { out.push(i * 2 + 1); }\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_odds(3), &[1, 3, 5]); }\n"
                ),
            },
            {
                "id": "v14_c4_f16_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct BlockPack { data: Vec<u32>, mult: u32, tail: u32 }\n"
                    "impl BlockPack {\n"
                    "    fn seal(mut self) -> Box<[u32]> {\n"
                    "        for v in &mut self.data { *v *= self.mult; }\n"
                    "        self.data.push(self.tail);\n"
                    "        Box::new(self.data)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = BlockPack { data: vec![2, 3], mult: 4, tail: 9 }; assert_eq!(&*b.seal(), &[8, 12, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct BlockPack { data: Vec<u32>, mult: u32, tail: u32 }\n"
                    "impl BlockPack {\n"
                    "    fn seal(mut self) -> Box<[u32]> {\n"
                    "        for v in &mut self.data { *v *= self.mult; }\n"
                    "        self.data.push(self.tail);\n"
                    "        self.data.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = BlockPack { data: vec![2, 3], mult: 4, tail: 9 }; assert_eq!(&*b.seal(), &[8, 12, 9]); }\n"
                ),
            },
            {
                "id": "v14_c4_f16_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn add_bias_box(xs: &[i32], bias: i32, mult: i32) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().map(|&x| x * mult + bias).collect();\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*add_bias_box(&[1, 4, 7], 2, 2), &[4, 10, 16]); }\n"
                ),
                "_oracle_gold": (
                    "fn add_bias_box(xs: &[i32], bias: i32, mult: i32) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().map(|&x| x * mult + bias).collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*add_bias_box(&[1, 4, 7], 2, 2), &[4, 10, 16]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v14_c4_f13_iter_copied_gv1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn keep_not_eq(xs: &[u16], ban: u16, skip_n: usize) -> Vec<u16> {\n"
                    "    xs.iter().skip(skip_n).filter(|v| **v != ban).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_not_eq(&[9, 2, 5, 2, 7], 2, 1), vec![5, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn keep_not_eq(xs: &[u16], ban: u16, skip_n: usize) -> Vec<u16> {\n"
                    "    xs.iter().skip(skip_n).filter(|v| **v != ban).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(keep_not_eq(&[9, 2, 5, 2, 7], 2, 1), vec![5, 7]); }\n"
                ),
            },
            {
                "id": "v14_c4_f13_iter_copied_gv2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct RangePick { nums: Vec<i32>, lo: i32, hi: i32 }\n"
                    "impl RangePick {\n"
                    "    fn inside(&self) -> Vec<i32> { self.nums.iter().filter(|x| **x > self.lo && **x < self.hi).collect() }\n"
                    "}\n"
                    "fn main() { let r = RangePick { nums: vec![1, 4, 6, 9], lo: 2, hi: 8 }; assert_eq!(r.inside(), vec![4, 6]); }\n"
                ),
                "_oracle_gold": (
                    "struct RangePick { nums: Vec<i32>, lo: i32, hi: i32 }\n"
                    "impl RangePick {\n"
                    "    fn inside(&self) -> Vec<i32> { self.nums.iter().filter(|x| **x > self.lo && **x < self.hi).copied().collect() }\n"
                    "}\n"
                    "fn main() { let r = RangePick { nums: vec![1, 4, 6, 9], lo: 2, hi: 8 }; assert_eq!(r.inside(), vec![4, 6]); }\n"
                ),
            },
            {
                "id": "v14_c4_f14_opt_mut_gv1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptStack { xs: Option<Vec<u32>>, gain: u32 }\n"
                    "impl OptStack {\n"
                    "    fn push_if(&mut self, v: u32, ok: bool) {\n"
                    "        if ok && self.xs.is_some() { self.xs.unwrap().push(v * self.gain); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = OptStack { xs: Some(vec![1]), gain: 3 }; s.push_if(4, true); assert_eq!(s.xs, Some(vec![1, 12])); }\n"
                ),
                "_oracle_gold": (
                    "struct OptStack { xs: Option<Vec<u32>>, gain: u32 }\n"
                    "impl OptStack {\n"
                    "    fn push_if(&mut self, v: u32, ok: bool) {\n"
                    "        if ok && self.xs.is_some() { self.xs.as_mut().unwrap().push(v * self.gain); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = OptStack { xs: Some(vec![1]), gain: 3 }; s.push_if(4, true); assert_eq!(s.xs, Some(vec![1, 12])); }\n"
                ),
            },
            {
                "id": "v14_c4_f14_opt_mut_gv2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn clear_if_big(opt: &mut Option<Vec<i32>>, max_len: usize) -> bool {\n"
                    "    if opt.as_ref().map(|v| v.len()).unwrap_or(0) > max_len { opt.unwrap().clear(); return true; }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1, 2, 3]); assert!(clear_if_big(&mut o, 2)); assert_eq!(o, Some(vec![])); }\n"
                ),
                "_oracle_gold": (
                    "fn clear_if_big(opt: &mut Option<Vec<i32>>, max_len: usize) -> bool {\n"
                    "    if opt.as_ref().map(|v| v.len()).unwrap_or(0) > max_len { opt.as_mut().unwrap().clear(); return true; }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1, 2, 3]); assert!(clear_if_big(&mut o, 2)); assert_eq!(o, Some(vec![])); }\n"
                ),
            },
            {
                "id": "v14_c4_f15_cow_gv1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct TrimOwn { max_len: usize, tag: &'static str }\n"
                    "impl TrimOwn {\n"
                    "    fn finish(&self, raw: Cow<'_, str>) -> String {\n"
                    "        if raw.len() > self.max_len { format!(\"{}{}\", &raw[..self.max_len], self.tag) } else { raw }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TrimOwn { max_len: 3, tag: \"..\" }; assert_eq!(t.finish(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(t.finish(Cow::Borrowed(\"rust\")), \"rus..\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct TrimOwn { max_len: usize, tag: &'static str }\n"
                    "impl TrimOwn {\n"
                    "    fn finish(&self, raw: Cow<'_, str>) -> String {\n"
                    "        if raw.len() > self.max_len { format!(\"{}{}\", &raw[..self.max_len], self.tag) } else { raw.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TrimOwn { max_len: 3, tag: \"..\" }; assert_eq!(t.finish(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(t.finish(Cow::Borrowed(\"rust\")), \"rus..\"); }\n"
                ),
            },
            {
                "id": "v14_c4_f15_cow_gv2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "enum Op { Keep, Scale(i32) }\n"
                    "fn apply_cow(xs: Cow<'_, [i32]>, op: Op) -> Vec<i32> {\n"
                    "    match op { Op::Keep => xs, Op::Scale(k) => xs.iter().map(|&x| x * k).collect() }\n"
                    "}\n"
                    "fn main() { assert_eq!(apply_cow(Cow::Borrowed(&[2, 3]), Op::Keep), vec![2, 3]); assert_eq!(apply_cow(Cow::Borrowed(&[2, 3]), Op::Scale(4)), vec![8, 12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "enum Op { Keep, Scale(i32) }\n"
                    "fn apply_cow(xs: Cow<'_, [i32]>, op: Op) -> Vec<i32> {\n"
                    "    match op { Op::Keep => xs.into_owned(), Op::Scale(k) => xs.iter().map(|&x| x * k).collect() }\n"
                    "}\n"
                    "fn main() { assert_eq!(apply_cow(Cow::Borrowed(&[2, 3]), Op::Keep), vec![2, 3]); assert_eq!(apply_cow(Cow::Borrowed(&[2, 3]), Op::Scale(4)), vec![8, 12]); }\n"
                ),
            },
            {
                "id": "v14_c4_f16_boxed_slice_gv1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn take_sorted_box(xs: &[i32], k: usize) -> Box<[i32]> {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort();\n"
                    "    v.truncate(k);\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*take_sorted_box(&[9, 2, 5, 1], 2), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn take_sorted_box(xs: &[i32], k: usize) -> Box<[i32]> {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort();\n"
                    "    v.truncate(k);\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*take_sorted_box(&[9, 2, 5, 1], 2), &[1, 2]); }\n"
                ),
            },
            {
                "id": "v14_c4_f16_boxed_slice_gv2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct SliceWrap { vals: Vec<i32>, rev: bool }\n"
                    "impl SliceWrap {\n"
                    "    fn freeze(mut self) -> Box<[i32]> {\n"
                    "        if self.rev { self.vals.reverse(); }\n"
                    "        Box::new(self.vals)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = SliceWrap { vals: vec![1, 2, 3], rev: true }; assert_eq!(&*w.freeze(), &[3, 2, 1]); }\n"
                ),
                "_oracle_gold": (
                    "struct SliceWrap { vals: Vec<i32>, rev: bool }\n"
                    "impl SliceWrap {\n"
                    "    fn freeze(mut self) -> Box<[i32]> {\n"
                    "        if self.rev { self.vals.reverse(); }\n"
                    "        self.vals.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = SliceWrap { vals: vec![1, 2, 3], rev: true }; assert_eq!(&*w.freeze(), &[3, 2, 1]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v14_c4_f13_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod slice_filter {\n"
                    "    pub struct Picker { vals: Vec<u32>, rem: u32, div: u32, lim: usize }\n"
                    "    impl Picker {\n"
                    "        pub fn new(vals: Vec<u32>, rem: u32, div: u32, lim: usize) -> Self { Self { vals, rem, div, lim } }\n"
                    "        pub fn matched(&self) -> Vec<u32> { self.vals.iter().filter(|x| **x % self.div == self.rem).take(self.lim).collect() }\n"
                    "        pub fn sum(&self) -> u32 { self.matched().into_iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = slice_filter::Picker::new(vec![1, 4, 5, 7, 10], 1, 3, 3); assert_eq!(p.matched(), vec![1, 4, 7]); assert_eq!(p.sum(), 12); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_filter {\n"
                    "    pub struct Picker { vals: Vec<u32>, rem: u32, div: u32, lim: usize }\n"
                    "    impl Picker {\n"
                    "        pub fn new(vals: Vec<u32>, rem: u32, div: u32, lim: usize) -> Self { Self { vals, rem, div, lim } }\n"
                    "        pub fn matched(&self) -> Vec<u32> { self.vals.iter().filter(|x| **x % self.div == self.rem).take(self.lim).copied().collect() }\n"
                    "        pub fn sum(&self) -> u32 { self.matched().into_iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = slice_filter::Picker::new(vec![1, 4, 5, 7, 10], 1, 3, 3); assert_eq!(p.matched(), vec![1, 4, 7]); assert_eq!(p.sum(), 12); }\n"
                ),
            },
            {
                "id": "v14_c4_f13_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct RevSelect { xs: Vec<i32>, cut: i32, lim: usize }\n"
                    "impl RevSelect {\n"
                    "    fn top(&self) -> Vec<i32> { self.xs.iter().rev().filter(|v| **v > self.cut).take(self.lim).collect() }\n"
                    "    fn count(&self) -> usize { self.top().len() }\n"
                    "}\n"
                    "fn main() { let r = RevSelect { xs: vec![2, 6, 1, 8, 9], cut: 5, lim: 2 }; assert_eq!(r.top(), vec![9, 8]); assert_eq!(r.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct RevSelect { xs: Vec<i32>, cut: i32, lim: usize }\n"
                    "impl RevSelect {\n"
                    "    fn top(&self) -> Vec<i32> { self.xs.iter().rev().filter(|v| **v > self.cut).take(self.lim).copied().collect() }\n"
                    "    fn count(&self) -> usize { self.top().len() }\n"
                    "}\n"
                    "fn main() { let r = RevSelect { xs: vec![2, 6, 1, 8, 9], cut: 5, lim: 2 }; assert_eq!(r.top(), vec![9, 8]); assert_eq!(r.count(), 2); }\n"
                ),
            },
            {
                "id": "v14_c4_f14_opt_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod opt_pool {\n"
                    "    pub struct Pool { buf: Option<Vec<i32>>, gain: i32, cap: usize }\n"
                    "    impl Pool {\n"
                    "        pub fn new(gain: i32, cap: usize) -> Self { Self { buf: Some(Vec::new()), gain, cap } }\n"
                    "        pub fn add(&mut self, v: i32) {\n"
                    "            if self.buf.as_ref().map(|x| x.len()).unwrap_or(self.cap) < self.cap {\n"
                    "                self.buf.unwrap().push(v * self.gain);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn sum(&self) -> i32 { self.buf.as_ref().map(|x| x.iter().sum()).unwrap_or(0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = opt_pool::Pool::new(3, 2); p.add(2); p.add(5); p.add(9); assert_eq!(p.sum(), 21); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_pool {\n"
                    "    pub struct Pool { buf: Option<Vec<i32>>, gain: i32, cap: usize }\n"
                    "    impl Pool {\n"
                    "        pub fn new(gain: i32, cap: usize) -> Self { Self { buf: Some(Vec::new()), gain, cap } }\n"
                    "        pub fn add(&mut self, v: i32) {\n"
                    "            if self.buf.as_ref().map(|x| x.len()).unwrap_or(self.cap) < self.cap {\n"
                    "                self.buf.as_mut().unwrap().push(v * self.gain);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn sum(&self) -> i32 { self.buf.as_ref().map(|x| x.iter().sum()).unwrap_or(0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = opt_pool::Pool::new(3, 2); p.add(2); p.add(5); p.add(9); assert_eq!(p.sum(), 21); }\n"
                ),
            },
            {
                "id": "v14_c4_f14_opt_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptBuf { text: Option<String>, pfx: char, edits: usize }\n"
                    "impl OptBuf {\n"
                    "    fn append(&mut self, s: &str) {\n"
                    "        if self.text.is_some() { self.text.unwrap().push(self.pfx); self.text.as_mut().unwrap().push_str(s); self.edits += 1; }\n"
                    "    }\n"
                    "    fn read(&self) -> Option<&str> { self.text.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut b = OptBuf { text: Some(String::from(\"v\")), pfx: '-', edits: 0 }; b.append(\"14\"); assert_eq!(b.read(), Some(\"v-14\")); assert_eq!(b.edits, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct OptBuf { text: Option<String>, pfx: char, edits: usize }\n"
                    "impl OptBuf {\n"
                    "    fn append(&mut self, s: &str) {\n"
                    "        if self.text.is_some() { self.text.as_mut().unwrap().push(self.pfx); self.text.as_mut().unwrap().push_str(s); self.edits += 1; }\n"
                    "    }\n"
                    "    fn read(&self) -> Option<&str> { self.text.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut b = OptBuf { text: Some(String::from(\"v\")), pfx: '-', edits: 0 }; b.append(\"14\"); assert_eq!(b.read(), Some(\"v-14\")); assert_eq!(b.edits, 1); }\n"
                ),
            },
            {
                "id": "v14_c4_f15_cow_t1",
                "family": "cow_into_owned",
                "buggy": (
                    "mod cow_ext {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct ExtNorm { ext: &'static str, upper: bool }\n"
                    "    impl ExtNorm {\n"
                    "        pub fn new(ext: &'static str, upper: bool) -> Self { Self { ext, upper } }\n"
                    "        pub fn build(&self, raw: Cow<'_, str>) -> String {\n"
                    "            if self.upper { format!(\"{}{}\", raw.to_uppercase(), self.ext) } else { raw }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; let e = cow_ext::ExtNorm::new(\".rs\", false); assert_eq!(e.build(Cow::Borrowed(\"kf\")), \"kf\"); }\n"
                ),
                "_oracle_gold": (
                    "mod cow_ext {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct ExtNorm { ext: &'static str, upper: bool }\n"
                    "    impl ExtNorm {\n"
                    "        pub fn new(ext: &'static str, upper: bool) -> Self { Self { ext, upper } }\n"
                    "        pub fn build(&self, raw: Cow<'_, str>) -> String {\n"
                    "            if self.upper { format!(\"{}{}\", raw.to_uppercase(), self.ext) } else { raw.into_owned() }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; let e = cow_ext::ExtNorm::new(\".rs\", false); assert_eq!(e.build(Cow::Borrowed(\"kf\")), \"kf\"); }\n"
                ),
            },
            {
                "id": "v14_c4_f15_cow_t2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct ByteShift { add: u8 }\n"
                    "impl ByteShift {\n"
                    "    fn convert(&self, xs: Cow<'_, [u8]>, shift: bool) -> Vec<u8> {\n"
                    "        if shift { xs.iter().map(|&b| b + self.add).collect() } else { xs }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = ByteShift { add: 3 }; assert_eq!(s.convert(Cow::Borrowed(&[1, 4]), false), vec![1, 4]); assert_eq!(s.convert(Cow::Borrowed(&[1, 4]), true), vec![4, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct ByteShift { add: u8 }\n"
                    "impl ByteShift {\n"
                    "    fn convert(&self, xs: Cow<'_, [u8]>, shift: bool) -> Vec<u8> {\n"
                    "        if shift { xs.iter().map(|&b| b + self.add).collect() } else { xs.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = ByteShift { add: 3 }; assert_eq!(s.convert(Cow::Borrowed(&[1, 4]), false), vec![1, 4]); assert_eq!(s.convert(Cow::Borrowed(&[1, 4]), true), vec![4, 7]); }\n"
                ),
            },
            {
                "id": "v14_c4_f16_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod box_pack {\n"
                    "    pub struct Pack { vals: Vec<u32>, bias: u32, cap: usize }\n"
                    "    impl Pack {\n"
                    "        pub fn new(bias: u32, cap: usize) -> Self { Self { vals: Vec::new(), bias, cap } }\n"
                    "        pub fn push(&mut self, x: u32) { if self.vals.len() < self.cap { self.vals.push(x + self.bias); } }\n"
                    "        pub fn seal(self) -> Box<[u32]> { Box::new(self.vals) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = box_pack::Pack::new(1, 2); p.push(4); p.push(8); p.push(99); assert_eq!(&*p.seal(), &[5, 9]); }\n"
                ),
                "_oracle_gold": (
                    "mod box_pack {\n"
                    "    pub struct Pack { vals: Vec<u32>, bias: u32, cap: usize }\n"
                    "    impl Pack {\n"
                    "        pub fn new(bias: u32, cap: usize) -> Self { Self { vals: Vec::new(), bias, cap } }\n"
                    "        pub fn push(&mut self, x: u32) { if self.vals.len() < self.cap { self.vals.push(x + self.bias); } }\n"
                    "        pub fn seal(self) -> Box<[u32]> { self.vals.into_boxed_slice() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = box_pack::Pack::new(1, 2); p.push(4); p.push(8); p.push(99); assert_eq!(&*p.seal(), &[5, 9]); }\n"
                ),
            },
            {
                "id": "v14_c4_f16_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct AccumBox { data: Vec<i32>, floor: i32 }\n"
                    "impl AccumBox {\n"
                    "    fn feed(&mut self, xs: &[i32]) { for &x in xs { if x >= self.floor { self.data.push(x); } } }\n"
                    "    fn finish(self) -> Box<[i32]> { Box::new(self.data) }\n"
                    "}\n"
                    "fn main() { let mut a = AccumBox { data: Vec::new(), floor: 3 }; a.feed(&[1, 3, 7]); assert_eq!(&*a.finish(), &[3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "struct AccumBox { data: Vec<i32>, floor: i32 }\n"
                    "impl AccumBox {\n"
                    "    fn feed(&mut self, xs: &[i32]) { for &x in xs { if x >= self.floor { self.data.push(x); } } }\n"
                    "    fn finish(self) -> Box<[i32]> { self.data.into_boxed_slice() }\n"
                    "}\n"
                    "fn main() { let mut a = AccumBox { data: Vec::new(), floor: 3 }; a.feed(&[1, 3, 7]); assert_eq!(&*a.finish(), &[3, 7]); }\n"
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
                "id": "v14_c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_min(cell: &OnceLock<i32>, xs: &[i32], bias: i32) -> i32 {\n"
                    "    *cell = xs.iter().copied().min().unwrap_or(0) + bias;\n"
                    "    *cell.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_min(&c, &[8, 3, 5], 2), 5); assert_eq!(latch_min(&c, &[99], 0), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_min(cell: &OnceLock<i32>, xs: &[i32], bias: i32) -> i32 {\n"
                    "    *cell.get_or_init(|| xs.iter().copied().min().unwrap_or(0) + bias)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_min(&c, &[8, 3, 5], 2), 5); assert_eq!(latch_min(&c, &[99], 0), 5); }\n"
                ),
            },
            {
                "id": "v14_c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyHost { slot: OnceLock<String>, port: u16 }\n"
                    "impl LazyHost {\n"
                    "    fn addr(&self, host: &str) -> &str {\n"
                    "        *self.slot = format!(\"{}:{}\", host, self.port);\n"
                    "        self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyHost { slot: OnceLock::new(), port: 80 }; assert_eq!(l.addr(\"kf\"), \"kf:80\"); assert_eq!(l.addr(\"other\"), \"kf:80\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyHost { slot: OnceLock<String>, port: u16 }\n"
                    "impl LazyHost {\n"
                    "    fn addr(&self, host: &str) -> &str {\n"
                    "        self.slot.get_or_init(|| format!(\"{}:{}\", host, self.port))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyHost { slot: OnceLock::new(), port: 80 }; assert_eq!(l.addr(\"kf\"), \"kf:80\"); assert_eq!(l.addr(\"other\"), \"kf:80\"); }\n"
                ),
            },
            {
                "id": "v14_c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn first_xor(slot: &OnceLock<u32>, a: u32, b: u32) -> u32 {\n"
                    "    *slot = (a ^ b) * 2;\n"
                    "    *slot.get().unwrap()\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_xor(&s, 5, 3), 12); assert_eq!(first_xor(&s, 1, 1), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn first_xor(slot: &OnceLock<u32>, a: u32, b: u32) -> u32 {\n"
                    "    *slot.get_or_init(|| (a ^ b) * 2)\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_xor(&s, 5, 3), 12); assert_eq!(first_xor(&s, 1, 1), 12); }\n"
                ),
            },
            # --- Family 5.2: f64_total_cmp_sort ---
            {
                "id": "v14_c5_f18_f64_sort_d1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn median_odd(mut xs: Vec<f64>, gain: f64) -> f64 {\n"
                    "    xs.sort();\n"
                    "    xs[xs.len() / 2] * gain\n"
                    "}\n"
                    "fn main() { assert_eq!(median_odd(vec![9.0, 2.5, 4.0], 2.0), 8.0); }\n"
                ),
                "_oracle_gold": (
                    "fn median_odd(mut xs: Vec<f64>, gain: f64) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    xs[xs.len() / 2] * gain\n"
                    "}\n"
                    "fn main() { assert_eq!(median_odd(vec![9.0, 2.5, 4.0], 2.0), 8.0); }\n"
                ),
            },
            {
                "id": "v14_c5_f18_f64_sort_d2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct FloatRange { vals: Vec<f64> }\n"
                    "impl FloatRange {\n"
                    "    fn span(&mut self) -> f64 {\n"
                    "        self.vals.sort();\n"
                    "        *self.vals.last().unwrap() - self.vals[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = FloatRange { vals: vec![5.5, 1.5, 8.0] }; assert_eq!(r.span(), 6.5); }\n"
                ),
                "_oracle_gold": (
                    "struct FloatRange { vals: Vec<f64> }\n"
                    "impl FloatRange {\n"
                    "    fn span(&mut self) -> f64 {\n"
                    "        self.vals.sort_by(f64::total_cmp);\n"
                    "        *self.vals.last().unwrap() - self.vals[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = FloatRange { vals: vec![5.5, 1.5, 8.0] }; assert_eq!(r.span(), 6.5); }\n"
                ),
            },
            {
                "id": "v14_c5_f18_f64_sort_d3",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn kth_smallest(xs: &[f64], k: usize, add: f64) -> f64 {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort();\n"
                    "    v[k] + add\n"
                    "}\n"
                    "fn main() { assert_eq!(kth_smallest(&[8.0, 2.0, 5.5, 3.5], 1, 0.5), 4.0); }\n"
                ),
                "_oracle_gold": (
                    "fn kth_smallest(xs: &[f64], k: usize, add: f64) -> f64 {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort_by(f64::total_cmp);\n"
                    "    v[k] + add\n"
                    "}\n"
                    "fn main() { assert_eq!(kth_smallest(&[8.0, 2.0, 5.5, 3.5], 1, 0.5), 4.0); }\n"
                ),
            },
            # --- Family 5.3: arc_clone_thread_move ---
            {
                "id": "v14_c5_f19_arc_thread_d1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn par_min_and_len(xs: Arc<Vec<i32>>, scale: i32) -> i32 {\n"
                    "    let h = thread::spawn(move || xs.iter().copied().min().unwrap_or(0));\n"
                    "    let n = xs.len() as i32;\n"
                    "    h.join().unwrap() * scale + n\n"
                    "}\n"
                    "fn main() { assert_eq!(par_min_and_len(Arc::new(vec![8, 2, 5]), 3), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn par_min_and_len(xs: Arc<Vec<i32>>, scale: i32) -> i32 {\n"
                    "    let bg = Arc::clone(&xs);\n"
                    "    let h = thread::spawn(move || bg.iter().copied().min().unwrap_or(0));\n"
                    "    let n = xs.len() as i32;\n"
                    "    h.join().unwrap() * scale + n\n"
                    "}\n"
                    "fn main() { assert_eq!(par_min_and_len(Arc::new(vec![8, 2, 5]), 3), 9); }\n"
                ),
            },
            {
                "id": "v14_c5_f19_arc_thread_d2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct ParBuf { nums: Arc<Vec<u32>>, bias: u32 }\n"
                    "impl ParBuf {\n"
                    "    fn eval(self) -> u32 {\n"
                    "        let t = thread::spawn(move || self.nums.iter().copied().min().unwrap_or(0));\n"
                    "        let last = *self.nums.last().unwrap_or(&0);\n"
                    "        t.join().unwrap() + last + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = ParBuf { nums: Arc::new(vec![5, 2, 7]), bias: 1 }; assert_eq!(p.eval(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct ParBuf { nums: Arc<Vec<u32>>, bias: u32 }\n"
                    "impl ParBuf {\n"
                    "    fn eval(self) -> u32 {\n"
                    "        let n = Arc::clone(&self.nums);\n"
                    "        let t = thread::spawn(move || n.iter().copied().min().unwrap_or(0));\n"
                    "        let last = *self.nums.last().unwrap_or(&0);\n"
                    "        t.join().unwrap() + last + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = ParBuf { nums: Arc::new(vec![5, 2, 7]), bias: 1 }; assert_eq!(p.eval(), 10); }\n"
                ),
            },
            {
                "id": "v14_c5_f19_arc_thread_d3",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn par_two_sums(xs: Arc<Vec<i32>>, lo: i32) -> i32 {\n"
                    "    let h1 = thread::spawn(move || xs.iter().copied().filter(|&v| v >= lo).sum::<i32>());\n"
                    "    let h2 = thread::spawn(move || xs.iter().copied().filter(|&v| v < lo).sum::<i32>());\n"
                    "    h1.join().unwrap() - h2.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(par_two_sums(Arc::new(vec![1, 6, 2, 7]), 5), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn par_two_sums(xs: Arc<Vec<i32>>, lo: i32) -> i32 {\n"
                    "    let x1 = Arc::clone(&xs);\n"
                    "    let h1 = thread::spawn(move || x1.iter().copied().filter(|&v| v >= lo).sum::<i32>());\n"
                    "    let h2 = thread::spawn(move || xs.iter().copied().filter(|&v| v < lo).sum::<i32>());\n"
                    "    h1.join().unwrap() - h2.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(par_two_sums(Arc::new(vec![1, 6, 2, 7]), 5), 10); }\n"
                ),
            },
            # --- Family 5.4: option_as_deref_str ---
            {
                "id": "v14_c5_f20_as_deref_d1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn pick_str<'a>(opt: &'a Option<String>, def: &'a str, active: bool) -> &'a str {\n"
                    "    if active { opt.as_ref().unwrap_or(def) } else { def }\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"kf\")); assert_eq!(pick_str(&s, \"x\", true), \"kf\"); assert_eq!(pick_str(&s, \"x\", false), \"x\"); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_str<'a>(opt: &'a Option<String>, def: &'a str, active: bool) -> &'a str {\n"
                    "    if active { opt.as_deref().unwrap_or(def) } else { def }\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"kf\")); assert_eq!(pick_str(&s, \"x\", true), \"kf\"); assert_eq!(pick_str(&s, \"x\", false), \"x\"); }\n"
                ),
            },
            {
                "id": "v14_c5_f20_as_deref_d2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct TierOpt { tier: Option<String>, mult: u32 }\n"
                    "impl TierOpt {\n"
                    "    fn weight(&self) -> u32 {\n"
                    "        match self.tier.as_ref() { Some(\"pro\") => 5 * self.mult, Some(\"std\") => self.mult, _ => 1 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TierOpt { tier: Some(String::from(\"pro\")), mult: 4 }; assert_eq!(t.weight(), 20); }\n"
                ),
                "_oracle_gold": (
                    "struct TierOpt { tier: Option<String>, mult: u32 }\n"
                    "impl TierOpt {\n"
                    "    fn weight(&self) -> u32 {\n"
                    "        match self.tier.as_deref() { Some(\"pro\") => 5 * self.mult, Some(\"std\") => self.mult, _ => 1 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TierOpt { tier: Some(String::from(\"pro\")), mult: 4 }; assert_eq!(t.weight(), 20); }\n"
                ),
            },
            {
                "id": "v14_c5_f20_as_deref_d3",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn is_prod_mode(m: &Option<String>, allow_stage: bool) -> bool {\n"
                    "    match m.as_ref() { Some(\"prod\") => true, Some(\"stage\") => allow_stage, _ => false }\n"
                    "}\n"
                    "fn main() { assert!(is_prod_mode(&Some(String::from(\"prod\")), false)); assert!(is_prod_mode(&Some(String::from(\"stage\")), true)); }\n"
                ),
                "_oracle_gold": (
                    "fn is_prod_mode(m: &Option<String>, allow_stage: bool) -> bool {\n"
                    "    match m.as_deref() { Some(\"prod\") => true, Some(\"stage\") => allow_stage, _ => false }\n"
                    "}\n"
                    "fn main() { assert!(is_prod_mode(&Some(String::from(\"prod\")), false)); assert!(is_prod_mode(&Some(String::from(\"stage\")), true)); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v14_c5_f17_oncelock_gv1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_diff(c: &OnceLock<i32>, a: i32, b: i32) -> i32 {\n"
                    "    *c = (a - b).abs();\n"
                    "    *c.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_diff(&c, 3, 10), 7); assert_eq!(latch_diff(&c, 0, 100), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_diff(c: &OnceLock<i32>, a: i32, b: i32) -> i32 {\n"
                    "    *c.get_or_init(|| (a - b).abs())\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_diff(&c, 3, 10), 7); assert_eq!(latch_diff(&c, 0, 100), 7); }\n"
                ),
            },
            {
                "id": "v14_c5_f17_oncelock_gv2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct CachedCode { val: OnceLock<u32>, mask: u32, add: u32 }\n"
                    "impl CachedCode {\n"
                    "    fn init(&self, x: u32) -> u32 {\n"
                    "        *self.val = (x & self.mask) + self.add;\n"
                    "        *self.val.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = CachedCode { val: OnceLock::new(), mask: 7, add: 10 }; assert_eq!(c.init(13), 15); assert_eq!(c.init(0), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct CachedCode { val: OnceLock<u32>, mask: u32, add: u32 }\n"
                    "impl CachedCode {\n"
                    "    fn init(&self, x: u32) -> u32 {\n"
                    "        *self.val.get_or_init(|| (x & self.mask) + self.add)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = CachedCode { val: OnceLock::new(), mask: 7, add: 10 }; assert_eq!(c.init(13), 15); assert_eq!(c.init(0), 15); }\n"
                ),
            },
            {
                "id": "v14_c5_f18_f64_sort_gv1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn avg_ends(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort();\n"
                    "    (xs[0] + *xs.last().unwrap()) / 2.0\n"
                    "}\n"
                    "fn main() { assert_eq!(avg_ends(vec![5.0, 1.0, 9.0, 3.0]), 5.0); }\n"
                ),
                "_oracle_gold": (
                    "fn avg_ends(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    (xs[0] + *xs.last().unwrap()) / 2.0\n"
                    "}\n"
                    "fn main() { assert_eq!(avg_ends(vec![5.0, 1.0, 9.0, 3.0]), 5.0); }\n"
                ),
            },
            {
                "id": "v14_c5_f18_f64_sort_gv2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct FloatWin { xs: Vec<f64>, keep: usize }\n"
                    "impl FloatWin {\n"
                    "    fn smallest_sum(&mut self) -> f64 {\n"
                    "        self.xs.sort();\n"
                    "        self.xs.iter().take(self.keep).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = FloatWin { xs: vec![7.0, 1.5, 2.5, 9.0], keep: 2 }; assert_eq!(w.smallest_sum(), 4.0); }\n"
                ),
                "_oracle_gold": (
                    "struct FloatWin { xs: Vec<f64>, keep: usize }\n"
                    "impl FloatWin {\n"
                    "    fn smallest_sum(&mut self) -> f64 {\n"
                    "        self.xs.sort_by(f64::total_cmp);\n"
                    "        self.xs.iter().take(self.keep).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = FloatWin { xs: vec![7.0, 1.5, 2.5, 9.0], keep: 2 }; assert_eq!(w.smallest_sum(), 4.0); }\n"
                ),
            },
            {
                "id": "v14_c5_f19_arc_thread_gv1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn bg_prod_plus(v: Arc<Vec<u32>>, add: u32) -> u32 {\n"
                    "    let h = thread::spawn(move || v.iter().product::<u32>());\n"
                    "    h.join().unwrap() + v[0] + add\n"
                    "}\n"
                    "fn main() { assert_eq!(bg_prod_plus(Arc::new(vec![2, 3, 4]), 1), 27); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn bg_prod_plus(v: Arc<Vec<u32>>, add: u32) -> u32 {\n"
                    "    let v2 = Arc::clone(&v);\n"
                    "    let h = thread::spawn(move || v2.iter().product::<u32>());\n"
                    "    h.join().unwrap() + v[0] + add\n"
                    "}\n"
                    "fn main() { assert_eq!(bg_prod_plus(Arc::new(vec![2, 3, 4]), 1), 27); }\n"
                ),
            },
            {
                "id": "v14_c5_f19_arc_thread_gv2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn dual_str_check(s: Arc<String>, pfx: &'static str) -> usize {\n"
                    "    let a = thread::spawn(move || if s.starts_with(pfx) { 10 } else { 0 });\n"
                    "    let b = thread::spawn(move || s.len());\n"
                    "    a.join().unwrap() + b.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(dual_str_check(Arc::new(String::from(\"kf14\")), \"kf\"), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn dual_str_check(s: Arc<String>, pfx: &'static str) -> usize {\n"
                    "    let s1 = Arc::clone(&s);\n"
                    "    let a = thread::spawn(move || if s1.starts_with(pfx) { 10 } else { 0 });\n"
                    "    let b = thread::spawn(move || s.len());\n"
                    "    a.join().unwrap() + b.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(dual_str_check(Arc::new(String::from(\"kf14\")), \"kf\"), 14); }\n"
                ),
            },
            {
                "id": "v14_c5_f20_as_deref_gv1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn opt_len_or_tag<'a>(opt: &'a Option<String>, fb: &'a str) -> &'a str {\n"
                    "    match opt.as_ref() { Some(\"\") => fb, _ => opt.as_deref().unwrap_or(fb) }\n"
                    "}\n"
                    "fn main() { assert_eq!(opt_len_or_tag(&Some(String::from(\"\")), \"def\"), \"def\"); assert_eq!(opt_len_or_tag(&Some(String::from(\"ok\")), \"def\"), \"ok\"); }\n"
                ),
                "_oracle_gold": (
                    "fn opt_len_or_tag<'a>(opt: &'a Option<String>, fb: &'a str) -> &'a str {\n"
                    "    match opt.as_deref() { Some(\"\") => fb, _ => opt.as_deref().unwrap_or(fb) }\n"
                    "}\n"
                    "fn main() { assert_eq!(opt_len_or_tag(&Some(String::from(\"\")), \"def\"), \"def\"); assert_eq!(opt_len_or_tag(&Some(String::from(\"ok\")), \"def\"), \"ok\"); }\n"
                ),
            },
            {
                "id": "v14_c5_f20_as_deref_gv2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct OptPath { dir: Option<String>, def: &'static str, ok: bool }\n"
                    "impl OptPath {\n"
                    "    fn resolve(&self) -> &str { if self.ok { self.dir.as_ref().unwrap_or(self.def) } else { self.def } }\n"
                    "}\n"
                    "fn main() { let p = OptPath { dir: Some(String::from(\"/tmp\")), def: \"/\", ok: true }; assert_eq!(p.resolve(), \"/tmp\"); }\n"
                ),
                "_oracle_gold": (
                    "struct OptPath { dir: Option<String>, def: &'static str, ok: bool }\n"
                    "impl OptPath {\n"
                    "    fn resolve(&self) -> &str { if self.ok { self.dir.as_deref().unwrap_or(self.def) } else { self.def } }\n"
                    "}\n"
                    "fn main() { let p = OptPath { dir: Some(String::from(\"/tmp\")), def: \"/\", ok: true }; assert_eq!(p.resolve(), \"/tmp\"); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v14_c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod once_calc {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct Cache { cell: OnceLock<u32>, bias: u32 }\n"
                    "    impl Cache {\n"
                    "        pub fn new(bias: u32) -> Self { Self { cell: OnceLock::new(), bias } }\n"
                    "        pub fn compute(&self, a: u32, b: u32) -> u32 {\n"
                    "            *self.cell = a * b + self.bias;\n"
                    "            *self.cell.get().unwrap()\n"
                    "        }\n"
                    "        pub fn ready(&self) -> bool { self.cell.get().is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = once_calc::Cache::new(2); assert!(!c.ready()); assert_eq!(c.compute(3, 4), 14); assert_eq!(c.compute(9, 9), 14); assert!(c.ready()); }\n"
                ),
                "_oracle_gold": (
                    "mod once_calc {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct Cache { cell: OnceLock<u32>, bias: u32 }\n"
                    "    impl Cache {\n"
                    "        pub fn new(bias: u32) -> Self { Self { cell: OnceLock::new(), bias } }\n"
                    "        pub fn compute(&self, a: u32, b: u32) -> u32 {\n"
                    "            *self.cell.get_or_init(|| a * b + self.bias)\n"
                    "        }\n"
                    "        pub fn ready(&self) -> bool { self.cell.get().is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = once_calc::Cache::new(2); assert!(!c.ready()); assert_eq!(c.compute(3, 4), 14); assert_eq!(c.compute(9, 9), 14); assert!(c.ready()); }\n"
                ),
            },
            {
                "id": "v14_c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct KeyLatch { slot: OnceLock<String>, pfx: &'static str, sfx: &'static str }\n"
                    "impl KeyLatch {\n"
                    "    fn first_key(&self, mid: &str) -> &str {\n"
                    "        *self.slot = format!(\"{}{}{}\", self.pfx, mid, self.sfx);\n"
                    "        self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let k = KeyLatch { slot: OnceLock::new(), pfx: \"[\", sfx: \"]\" }; assert_eq!(k.first_key(\"14\"), \"[14]\"); assert_eq!(k.first_key(\"99\"), \"[14]\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct KeyLatch { slot: OnceLock<String>, pfx: &'static str, sfx: &'static str }\n"
                    "impl KeyLatch {\n"
                    "    fn first_key(&self, mid: &str) -> &str {\n"
                    "        self.slot.get_or_init(|| format!(\"{}{}{}\", self.pfx, mid, self.sfx))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let k = KeyLatch { slot: OnceLock::new(), pfx: \"[\", sfx: \"]\" }; assert_eq!(k.first_key(\"14\"), \"[14]\"); assert_eq!(k.first_key(\"99\"), \"[14]\"); }\n"
                ),
            },
            {
                "id": "v14_c5_f18_f64_sort_t1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "mod float_box {\n"
                    "    pub struct Series { vals: Vec<f64>, mult: f64 }\n"
                    "    impl Series {\n"
                    "        pub fn new(vals: Vec<f64>, mult: f64) -> Self { Self { vals, mult } }\n"
                    "        pub fn top_diff(&mut self) -> f64 {\n"
                    "            self.vals.sort();\n"
                    "            (*self.vals.last().unwrap() - self.vals[0]) * self.mult\n"
                    "        }\n"
                    "        pub fn count(&self) -> usize { self.vals.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = float_box::Series::new(vec![5.0, 1.5, 4.0], 2.0); assert_eq!(s.top_diff(), 7.0); assert_eq!(s.count(), 3); }\n"
                ),
                "_oracle_gold": (
                    "mod float_box {\n"
                    "    pub struct Series { vals: Vec<f64>, mult: f64 }\n"
                    "    impl Series {\n"
                    "        pub fn new(vals: Vec<f64>, mult: f64) -> Self { Self { vals, mult } }\n"
                    "        pub fn top_diff(&mut self) -> f64 {\n"
                    "            self.vals.sort_by(f64::total_cmp);\n"
                    "            (*self.vals.last().unwrap() - self.vals[0]) * self.mult\n"
                    "        }\n"
                    "        pub fn count(&self) -> usize { self.vals.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = float_box::Series::new(vec![5.0, 1.5, 4.0], 2.0); assert_eq!(s.top_diff(), 7.0); assert_eq!(s.count(), 3); }\n"
                ),
            },
            {
                "id": "v14_c5_f18_f64_sort_t2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct FloatTrack { xs: Vec<f64>, bias: f64 }\n"
                    "impl FloatTrack {\n"
                    "    fn add(&mut self, v: f64) { self.xs.push(v); }\n"
                    "    fn lowest_two(&mut self) -> f64 {\n"
                    "        self.xs.sort();\n"
                    "        self.xs[0] + self.xs[1] + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = FloatTrack { xs: vec![8.0, 2.5], bias: 1.0 }; t.add(1.5); assert_eq!(t.lowest_two(), 5.0); }\n"
                ),
                "_oracle_gold": (
                    "struct FloatTrack { xs: Vec<f64>, bias: f64 }\n"
                    "impl FloatTrack {\n"
                    "    fn add(&mut self, v: f64) { self.xs.push(v); }\n"
                    "    fn lowest_two(&mut self) -> f64 {\n"
                    "        self.xs.sort_by(f64::total_cmp);\n"
                    "        self.xs[0] + self.xs[1] + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = FloatTrack { xs: vec![8.0, 2.5], bias: 1.0 }; t.add(1.5); assert_eq!(t.lowest_two(), 5.0); }\n"
                ),
            },
            {
                "id": "v14_c5_f19_arc_thread_t1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "mod par_sum {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Task { xs: Arc<Vec<u32>>, bias: u32 }\n"
                    "    impl Task {\n"
                    "        pub fn new(v: Vec<u32>, bias: u32) -> Self { Self { xs: Arc::new(v), bias } }\n"
                    "        pub fn run(self) -> u32 {\n"
                    "            let h = thread::spawn(move || self.xs.iter().copied().min().unwrap_or(0));\n"
                    "            let total: u32 = self.xs.iter().sum();\n"
                    "            h.join().unwrap() + total + self.bias\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = par_sum::Task::new(vec![4, 2, 6], 3); assert_eq!(t.run(), 17); }\n"
                ),
                "_oracle_gold": (
                    "mod par_sum {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Task { xs: Arc<Vec<u32>>, bias: u32 }\n"
                    "    impl Task {\n"
                    "        pub fn new(v: Vec<u32>, bias: u32) -> Self { Self { xs: Arc::new(v), bias } }\n"
                    "        pub fn run(self) -> u32 {\n"
                    "            let x2 = Arc::clone(&self.xs);\n"
                    "            let h = thread::spawn(move || x2.iter().copied().min().unwrap_or(0));\n"
                    "            let total: u32 = self.xs.iter().sum();\n"
                    "            h.join().unwrap() + total + self.bias\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = par_sum::Task::new(vec![4, 2, 6], 3); assert_eq!(t.run(), 17); }\n"
                ),
            },
            {
                "id": "v14_c5_f19_arc_thread_t2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct ParScan { line: Arc<String>, target: u8, add: usize }\n"
                    "impl ParScan {\n"
                    "    fn count(&self) -> usize {\n"
                    "        let tgt = self.target;\n"
                    "        let a = thread::spawn(move || self.line.bytes().filter(|&b| b == tgt).count());\n"
                    "        let b = thread::spawn(move || self.line.len());\n"
                    "        a.join().unwrap() + b.join().unwrap() + self.add\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = ParScan { line: Arc::new(String::from(\"abab\")), target: b'a', add: 1 }; assert_eq!(s.count(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct ParScan { line: Arc<String>, target: u8, add: usize }\n"
                    "impl ParScan {\n"
                    "    fn count(&self) -> usize {\n"
                    "        let tgt = self.target;\n"
                    "        let l1 = Arc::clone(&self.line);\n"
                    "        let l2 = Arc::clone(&self.line);\n"
                    "        let a = thread::spawn(move || l1.bytes().filter(|&b| b == tgt).count());\n"
                    "        let b = thread::spawn(move || l2.len());\n"
                    "        a.join().unwrap() + b.join().unwrap() + self.add\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = ParScan { line: Arc::new(String::from(\"abab\")), target: b'a', add: 1 }; assert_eq!(s.count(), 7); }\n"
                ),
            },
            {
                "id": "v14_c5_f20_as_deref_t1",
                "family": "option_as_deref_str",
                "buggy": (
                    "mod cfg_name {\n"
                    "    pub struct EnvCfg { name: Option<String>, def: &'static str, active: bool }\n"
                    "    impl EnvCfg {\n"
                    "        pub fn new(name: Option<String>, def: &'static str, active: bool) -> Self { Self { name, def, active } }\n"
                    "        pub fn label(&self) -> &str { if self.active { self.name.as_ref().unwrap_or(self.def) } else { self.def } }\n"
                    "        pub fn has_custom(&self) -> bool { self.name.is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = cfg_name::EnvCfg::new(Some(String::from(\"kf14\")), \"def\", true); assert_eq!(e.label(), \"kf14\"); assert!(e.has_custom()); }\n"
                ),
                "_oracle_gold": (
                    "mod cfg_name {\n"
                    "    pub struct EnvCfg { name: Option<String>, def: &'static str, active: bool }\n"
                    "    impl EnvCfg {\n"
                    "        pub fn new(name: Option<String>, def: &'static str, active: bool) -> Self { Self { name, def, active } }\n"
                    "        pub fn label(&self) -> &str { if self.active { self.name.as_deref().unwrap_or(self.def) } else { self.def } }\n"
                    "        pub fn has_custom(&self) -> bool { self.name.is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = cfg_name::EnvCfg::new(Some(String::from(\"kf14\")), \"def\", true); assert_eq!(e.label(), \"kf14\"); assert!(e.has_custom()); }\n"
                ),
            },
            {
                "id": "v14_c5_f20_as_deref_t2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct LevelOpt { tag: Option<String>, mult: i32, bias: i32 }\n"
                    "impl LevelOpt {\n"
                    "    fn value(&self) -> i32 {\n"
                    "        match self.tag.as_ref() { Some(\"hi\") => 10 * self.mult + self.bias, Some(\"lo\") => self.mult, _ => 0 }\n"
                    "    }\n"
                    "    fn is_hi(&self) -> bool { self.tag.as_deref() == Some(\"hi\") }\n"
                    "}\n"
                    "fn main() { let l = LevelOpt { tag: Some(String::from(\"hi\")), mult: 3, bias: 2 }; assert_eq!(l.value(), 32); assert!(l.is_hi()); }\n"
                ),
                "_oracle_gold": (
                    "struct LevelOpt { tag: Option<String>, mult: i32, bias: i32 }\n"
                    "impl LevelOpt {\n"
                    "    fn value(&self) -> i32 {\n"
                    "        match self.tag.as_deref() { Some(\"hi\") => 10 * self.mult + self.bias, Some(\"lo\") => self.mult, _ => 0 }\n"
                    "    }\n"
                    "    fn is_hi(&self) -> bool { self.tag.as_deref() == Some(\"hi\") }\n"
                    "}\n"
                    "fn main() { let l = LevelOpt { tag: Some(String::from(\"hi\")), mult: 3, bias: 2 }; assert_eq!(l.value(), 32); assert!(l.is_hi()); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 8 BRAND-NEW ZERO-SHOT 2-BUG CROSS-CYCLE COMPOSITIONAL TASKS (NEVER TRAINED!)
# Every task simultaneously contains TWO distinct bugs from TWO DIFFERENT CYCLES
# AND is programmatically verified to emit >= 2 simultaneous `rustc` errors!
# =============================================================================
RAW_V14_COMPOSITIONAL_2BUG: List[Dict[str, str]] = [
    {
        "id": "v14_comp_01_c1_c2_refcell_btree",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct TagKey { grp: u8, num: u16 }\n"
            "struct AuditSet { tags: BTreeSet<TagKey>, log: RefCell<Vec<u16>> }\n"
            "impl AuditSet {\n"
            "    fn add_tag(&mut self, grp: u8, num: u16) { self.tags.insert(TagKey { grp, num }); }\n"
            "    fn note(&self, n: u16) { self.log.push(n); }\n"
            "}\n"
            "fn main() { let mut a = AuditSet { tags: BTreeSet::new(), log: RefCell::new(Vec::new()) }; a.add_tag(1, 5); a.add_tag(1, 5); a.note(7); assert_eq!(a.tags.len(), 1); assert_eq!(*a.log.borrow(), vec![7]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct TagKey { grp: u8, num: u16 }\n"
            "struct AuditSet { tags: BTreeSet<TagKey>, log: RefCell<Vec<u16>> }\n"
            "impl AuditSet {\n"
            "    fn add_tag(&mut self, grp: u8, num: u16) { self.tags.insert(TagKey { grp, num }); }\n"
            "    fn note(&self, n: u16) { self.log.borrow_mut().push(n); }\n"
            "}\n"
            "fn main() { let mut a = AuditSet { tags: BTreeSet::new(), log: RefCell::new(Vec::new()) }; a.add_tag(1, 5); a.add_tag(1, 5); a.note(7); assert_eq!(a.tags.len(), 1); assert_eq!(*a.log.borrow(), vec![7]); }\n"
        ),
    },
    {
        "id": "v14_comp_02_c2_c3_entry_mutex",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct MetricHub { bins: HashMap<u8, i32>, total: Mutex<i32> }\n"
            "impl MetricHub {\n"
            "    fn add_bin(&mut self, k: u8, v: i32) {\n"
            "        self.bins.entry(k).or_insert(0) += v;\n"
            "        *self.total += v;\n"
            "    }\n"
            "    fn read_total(&self) -> i32 { *self.total.lock().unwrap() }\n"
            "}\n"
            "fn main() { let mut h = MetricHub { bins: HashMap::new(), total: Mutex::new(0) }; h.add_bin(2, 5); h.add_bin(2, 4); assert_eq!(h.bins[&2], 9); assert_eq!(h.read_total(), 9); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct MetricHub { bins: HashMap<u8, i32>, total: Mutex<i32> }\n"
            "impl MetricHub {\n"
            "    fn add_bin(&mut self, k: u8, v: i32) {\n"
            "        *self.bins.entry(k).or_insert(0) += v;\n"
            "        *self.total.lock().unwrap() += v;\n"
            "    }\n"
            "    fn read_total(&self) -> i32 { *self.total.lock().unwrap() }\n"
            "}\n"
            "fn main() { let mut h = MetricHub { bins: HashMap::new(), total: Mutex::new(0) }; h.add_bin(2, 5); h.add_bin(2, 4); assert_eq!(h.bins[&2], 9); assert_eq!(h.read_total(), 9); }\n"
        ),
    },
    {
        "id": "v14_comp_03_c3_c4_rwlock_iter",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::sync::RwLock;\n"
            "struct DualFilter { src: Vec<i32>, tag: RwLock<String>, min_v: i32 }\n"
            "impl DualFilter {\n"
            "    fn keep(&self) -> Vec<i32> { self.src.iter().filter(|x| **x >= self.min_v).collect() }\n"
            "    fn tag_len(&self) -> usize { self.tag.len() }\n"
            "}\n"
            "fn main() { let d = DualFilter { src: vec![2, 6, 1, 8], tag: RwLock::new(String::from(\"kf14\")), min_v: 5 }; assert_eq!(d.keep(), vec![6, 8]); assert_eq!(d.tag_len(), 4); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::RwLock;\n"
            "struct DualFilter { src: Vec<i32>, tag: RwLock<String>, min_v: i32 }\n"
            "impl DualFilter {\n"
            "    fn keep(&self) -> Vec<i32> { self.src.iter().filter(|x| **x >= self.min_v).copied().collect() }\n"
            "    fn tag_len(&self) -> usize { self.tag.read().unwrap().len() }\n"
            "}\n"
            "fn main() { let d = DualFilter { src: vec![2, 6, 1, 8], tag: RwLock::new(String::from(\"kf14\")), min_v: 5 }; assert_eq!(d.keep(), vec![6, 8]); assert_eq!(d.tag_len(), 4); }\n"
        ),
    },
    {
        "id": "v14_comp_04_c4_c5_cow_oncelock",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct NameLatch { slot: OnceLock<String>, upper: bool }\n"
            "impl NameLatch {\n"
            "    fn normalize(&self, raw: Cow<'_, str>) -> String { if self.upper { raw.to_uppercase() } else { raw } }\n"
            "    fn latch(&self, raw: Cow<'_, str>) -> &str {\n"
            "        *self.slot = self.normalize(raw);\n"
            "        self.slot.get().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let n = NameLatch { slot: OnceLock::new(), upper: false }; assert_eq!(n.latch(Cow::Borrowed(\"kf14\")), \"kf14\"); assert_eq!(n.latch(Cow::Borrowed(\"other\")), \"kf14\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct NameLatch { slot: OnceLock<String>, upper: bool }\n"
            "impl NameLatch {\n"
            "    fn normalize(&self, raw: Cow<'_, str>) -> String { if self.upper { raw.to_uppercase() } else { raw.into_owned() } }\n"
            "    fn latch(&self, raw: Cow<'_, str>) -> &str {\n"
            "        self.slot.get_or_init(|| self.normalize(raw))\n"
            "    }\n"
            "}\n"
            "fn main() { let n = NameLatch { slot: OnceLock::new(), upper: false }; assert_eq!(n.latch(Cow::Borrowed(\"kf14\")), \"kf14\"); assert_eq!(n.latch(Cow::Borrowed(\"other\")), \"kf14\"); }\n"
        ),
    },
    {
        "id": "v14_comp_05_c1_c3_cell_atomic",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicU32, Ordering};\n"
            "struct SplitGauge { local: Cell<u32>, shared: AtomicU32, gain: u32 }\n"
            "impl SplitGauge {\n"
            "    fn tick(&self, n: u32) {\n"
            "        *self.local += n * self.gain;\n"
            "        *self.shared += n;\n"
            "    }\n"
            "    fn total(&self) -> u32 { self.local.get() + self.shared.load(Ordering::Relaxed) }\n"
            "}\n"
            "fn main() { let g = SplitGauge { local: Cell::new(2), shared: AtomicU32::new(5), gain: 3 }; g.tick(4); assert_eq!(g.local.get(), 14); assert_eq!(g.total(), 23); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicU32, Ordering};\n"
            "struct SplitGauge { local: Cell<u32>, shared: AtomicU32, gain: u32 }\n"
            "impl SplitGauge {\n"
            "    fn tick(&self, n: u32) {\n"
            "        self.local.set(self.local.get() + n * self.gain);\n"
            "        self.shared.fetch_add(n, Ordering::Relaxed);\n"
            "    }\n"
            "    fn total(&self) -> u32 { self.local.get() + self.shared.load(Ordering::Relaxed) }\n"
            "}\n"
            "fn main() { let g = SplitGauge { local: Cell::new(2), shared: AtomicU32::new(5), gain: 3 }; g.tick(4); assert_eq!(g.local.get(), 14); assert_eq!(g.total(), 23); }\n"
        ),
    },
    {
        "id": "v14_comp_06_c1_c4_refcell_boxed",
        "family": "comp_c1_c4",
        "buggy": (
            "use std::cell::RefCell;\n"
            "struct PackLog { vals: RefCell<Vec<u32>>, extra: Vec<u32>, bias: u32 }\n"
            "impl PackLog {\n"
            "    fn push_val(&self, v: u32) { self.vals.push(v + self.bias); }\n"
            "    fn seal_extra(self) -> Box<[u32]> { Box::new(self.extra) }\n"
            "}\n"
            "fn main() { let p = PackLog { vals: RefCell::new(Vec::new()), extra: vec![8, 9], bias: 2 }; p.push_val(5); assert_eq!(*p.vals.borrow(), vec![7]); assert_eq!(&*p.seal_extra(), &[8, 9]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "struct PackLog { vals: RefCell<Vec<u32>>, extra: Vec<u32>, bias: u32 }\n"
            "impl PackLog {\n"
            "    fn push_val(&self, v: u32) { self.vals.borrow_mut().push(v + self.bias); }\n"
            "    fn seal_extra(self) -> Box<[u32]> { self.extra.into_boxed_slice() }\n"
            "}\n"
            "fn main() { let p = PackLog { vals: RefCell::new(Vec::new()), extra: vec![8, 9], bias: 2 }; p.push_val(5); assert_eq!(*p.vals.borrow(), vec![7]); assert_eq!(&*p.seal_extra(), &[8, 9]); }\n"
        ),
    },
    {
        "id": "v14_comp_07_c2_c5_hashmap_asderef",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::HashMap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct KeyId { a: u8, b: u8 }\n"
            "struct LookupTable { map: HashMap<KeyId, u32>, label: Option<String>, def: &'static str }\n"
            "impl LookupTable {\n"
            "    fn put(&mut self, a: u8, b: u8, v: u32) { self.map.insert(KeyId { a, b }, v); }\n"
            "    fn title(&self) -> &str { self.label.as_ref().unwrap_or(self.def) }\n"
            "}\n"
            "fn main() { let mut t = LookupTable { map: HashMap::new(), label: Some(String::from(\"kf14\")), def: \"none\" }; t.put(1, 2, 9); assert_eq!(t.map[&KeyId { a: 1, b: 2 }], 9); assert_eq!(t.title(), \"kf14\"); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "#[derive(PartialEq, Eq, Hash)]\n"
            "struct KeyId { a: u8, b: u8 }\n"
            "struct LookupTable { map: HashMap<KeyId, u32>, label: Option<String>, def: &'static str }\n"
            "impl LookupTable {\n"
            "    fn put(&mut self, a: u8, b: u8, v: u32) { self.map.insert(KeyId { a, b }, v); }\n"
            "    fn title(&self) -> &str { self.label.as_deref().unwrap_or(self.def) }\n"
            "}\n"
            "fn main() { let mut t = LookupTable { map: HashMap::new(), label: Some(String::from(\"kf14\")), def: \"none\" }; t.put(1, 2, 9); assert_eq!(t.map[&KeyId { a: 1, b: 2 }], 9); assert_eq!(t.title(), \"kf14\"); }\n"
        ),
    },
    {
        "id": "v14_comp_08_c1_c5_refcellread_oncelock",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct PeakLatch { nums: RefCell<Vec<i32>>, first_peak: OnceLock<i32>, scale: i32 }\n"
            "impl PeakLatch {\n"
            "    fn cur_peak(&self) -> i32 { self.nums.iter().copied().max().unwrap_or(0) * self.scale }\n"
            "    fn latched(&self) -> i32 { *self.first_peak = self.cur_peak(); *self.first_peak.get().unwrap() }\n"
            "}\n"
            "fn main() { let p = PeakLatch { nums: RefCell::new(vec![2, 5]), first_peak: OnceLock::new(), scale: 2 }; assert_eq!(p.latched(), 10); p.nums.borrow_mut().push(9); assert_eq!(p.cur_peak(), 18); assert_eq!(p.latched(), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct PeakLatch { nums: RefCell<Vec<i32>>, first_peak: OnceLock<i32>, scale: i32 }\n"
            "impl PeakLatch {\n"
            "    fn cur_peak(&self) -> i32 { self.nums.borrow().iter().copied().max().unwrap_or(0) * self.scale }\n"
            "    fn latched(&self) -> i32 { *self.first_peak.get_or_init(|| self.cur_peak()) }\n"
            "}\n"
            "fn main() { let p = PeakLatch { nums: RefCell::new(vec![2, 5]), first_peak: OnceLock::new(), scale: 2 }; assert_eq!(p.latched(), 10); p.nums.borrow_mut().push(9); assert_eq!(p.cur_peak(), 18); assert_eq!(p.latched(), 10); }\n"
        ),
    },
]

# 6 brand-new zero-mechanism-overlap UNTRAINED OOD families (0 overlap vs ALL 828 V8..V13 tasks!)
RAW_V14_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v14_u01_option_ok_or",
        "family": "ood_option_ok_or",
        "buggy": (
            "fn require_nonzero(opt: Option<u32>, mult: u32, bias: u32) -> Result<u32, &'static str> {\n"
            "    let r: Result<u32, &'static str> = opt;\n"
            "    r.map(|x| x * mult + bias)\n"
            "}\n"
            "fn main() { assert_eq!(require_nonzero(Some(6), 2, 4), Ok(16)); assert!(require_nonzero(None, 2, 4).is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn require_nonzero(opt: Option<u32>, mult: u32, bias: u32) -> Result<u32, &'static str> {\n"
            "    let r: Result<u32, &'static str> = opt.ok_or(\"none\");\n"
            "    r.map(|x| x * mult + bias)\n"
            "}\n"
            "fn main() { assert_eq!(require_nonzero(Some(6), 2, 4), Ok(16)); assert!(require_nonzero(None, 2, 4).is_err()); }\n"
        ),
    },
    {
        "id": "v14_u02_string_push_str",
        "family": "ood_string_push_str",
        "buggy": (
            "fn wrap_tag(open: &str, mid: &str, close: &str, reps: usize) -> String {\n"
            "    let mut out = String::from(open);\n"
            "    for _ in 0..reps { out.push(mid); }\n"
            "    out.push_str(close);\n"
            "    out\n"
            "}\n"
            "fn main() { assert_eq!(wrap_tag(\"<\", \"v4\", \">\", 2), \"<v4v4>\"); }\n"
        ),
        "_oracle_gold": (
            "fn wrap_tag(open: &str, mid: &str, close: &str, reps: usize) -> String {\n"
            "    let mut out = String::from(open);\n"
            "    for _ in 0..reps { out.push_str(mid); }\n"
            "    out.push_str(close);\n"
            "    out\n"
            "}\n"
            "fn main() { assert_eq!(wrap_tag(\"<\", \"v4\", \">\", 2), \"<v4v4>\"); }\n"
        ),
    },
    {
        "id": "v14_u03_str_parse_turbofish",
        "family": "ood_str_parse_turbofish",
        "buggy": (
            "fn prod_parsed(a: &str, b: &str, add: u32) -> u32 {\n"
            "    let x = a.parse().unwrap();\n"
            "    let y: u32 = b.parse::<u32>().unwrap();\n"
            "    x * y + add\n"
            "}\n"
            "fn main() { assert_eq!(prod_parsed(\"6\", \"7\", 2), 44); }\n"
        ),
        "_oracle_gold": (
            "fn prod_parsed(a: &str, b: &str, add: u32) -> u32 {\n"
            "    let x = a.parse::<u32>().unwrap();\n"
            "    let y: u32 = b.parse::<u32>().unwrap();\n"
            "    x * y + add\n"
            "}\n"
            "fn main() { assert_eq!(prod_parsed(\"6\", \"7\", 2), 44); }\n"
        ),
    },
    {
        "id": "v14_u04_vec_extend_from_slice",
        "family": "ood_vec_extend_from_slice",
        "buggy": (
            "mod slice_join {\n"
            "    pub fn join_with_sep(a: &[i32], sep: i32, b: &[i32]) -> Vec<i32> {\n"
            "        let mut out = a.to_vec();\n"
            "        out.push(sep);\n"
            "        out.push(b);\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(slice_join::join_with_sep(&[1, 2], 0, &[3, 4]), vec![1, 2, 0, 3, 4]); }\n"
        ),
        "_oracle_gold": (
            "mod slice_join {\n"
            "    pub fn join_with_sep(a: &[i32], sep: i32, b: &[i32]) -> Vec<i32> {\n"
            "        let mut out = a.to_vec();\n"
            "        out.push(sep);\n"
            "        out.extend_from_slice(b);\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(slice_join::join_with_sep(&[1, 2], 0, &[3, 4]), vec![1, 2, 0, 3, 4]); }\n"
        ),
    },
    {
        "id": "v14_u05_option_take_noncopy",
        "family": "ood_option_take_noncopy",
        "buggy": (
            "struct Blob(Vec<u16>);\n"
            "struct SlotBox { item: Option<Blob>, count: usize, bias: usize }\n"
            "impl SlotBox {\n"
            "    fn take_count(&mut self) -> usize {\n"
            "        let b = self.item.unwrap();\n"
            "        self.count += b.0.len() + self.bias;\n"
            "        self.count\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = SlotBox { item: Some(Blob(vec![1, 2, 3])), count: 0, bias: 2 }; assert_eq!(s.take_count(), 5); assert!(s.item.is_none()); }\n"
        ),
        "_oracle_gold": (
            "struct Blob(Vec<u16>);\n"
            "struct SlotBox { item: Option<Blob>, count: usize, bias: usize }\n"
            "impl SlotBox {\n"
            "    fn take_count(&mut self) -> usize {\n"
            "        let b = self.item.take().unwrap();\n"
            "        self.count += b.0.len() + self.bias;\n"
            "        self.count\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = SlotBox { item: Some(Blob(vec![1, 2, 3])), count: 0, bias: 2 }; assert_eq!(s.take_count(), 5); assert!(s.item.is_none()); }\n"
        ),
    },
    {
        "id": "v14_u06_result_map_err",
        "family": "ood_result_map_err",
        "buggy": (
            "mod res_conv {\n"
            "    pub fn parse_scaled(s: &str, mult: i32) -> Result<i32, String> {\n"
            "        let r: Result<i32, &str> = s.parse::<i32>().map(|x| x * mult).map_err(|_| \"bad\");\n"
            "        r\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(res_conv::parse_scaled(\"7\", 6), Ok(42)); assert!(res_conv::parse_scaled(\"x\", 6).is_err()); }\n"
        ),
        "_oracle_gold": (
            "mod res_conv {\n"
            "    pub fn parse_scaled(s: &str, mult: i32) -> Result<i32, String> {\n"
            "        let r: Result<i32, &str> = s.parse::<i32>().map(|x| x * mult).map_err(|_| \"bad\");\n"
            "        r.map_err(|e| e.to_string())\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(res_conv::parse_scaled(\"7\", 6), Ok(42)); assert!(res_conv::parse_scaled(\"x\", 6).is_err()); }\n"
        ),
    },
]


def _verify_one(raw: Dict[str, str], tmpdir: Path, require_multi_err: bool = False) -> Dict:
    tid = raw["id"]
    b_src = raw["buggy"]
    g_src = raw["_oracle_gold"]
    req_asserts = extract_main_asserts(b_src)
    req_main = extract_main_body_norm(b_src)
    req_calls = extract_required_helper_calls(b_src)
    req_markers = extract_v7_type_markers(b_src)

    ok_b, st_b, err_b = compile_and_run_verified(b_src, tmpdir, f"{tid}_bug")
    assert (not ok_b) and st_b == "compile", f"{tid} buggy must fail compile: ok={ok_b} st={st_b}\n{err_b}"

    diag_concise = concise_rustc_diag(err_b, max_lines=32 if require_multi_err else 24)
    if require_multi_err:
        n_errs = len(re.findall(r"^error\[E\d{4}\]:", diag_concise, flags=re.M))
        assert n_errs >= 2, f"{tid} COMP2BUG must emit >= 2 simultaneous rustc diagnostics (got {n_errs}):\n{diag_concise}"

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
        "rustc_full_err": diag_concise,
        "error_codes": extract_error_codes(err_b),
        "required_asserts": req_asserts,
        "required_main_norm": req_main,
        "required_helper_calls": req_calls,
        "required_type_markers": req_markers,
        "skeleton": normalize_rust_skeleton(b_src),
    }


def load_verified_v14_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 154 virgin V14 tasks + prove 154/154 unique & 0 overlap against ALL 828 tasks in V8..V13!"""
    raw_cycles = {**RAW_V14_CYCLES_1_TO_3, **RAW_V14_CYCLES_4_TO_5}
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

    comp_2bug = [_verify_one(t, tmpdir, require_multi_err=True) for t in RAW_V14_COMPOSITIONAL_2BUG]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V14_OOD_UNTRAINED]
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
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V14: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 828 tasks in V8 + V9 + V10 + V11 + V12 + V13!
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
        RAW_V12_CYCLES_1_TO_3,
        RAW_V12_CYCLES_4_TO_5,
        RAW_V13_CYCLES_1_TO_3,
        RAW_V13_CYCLES_4_TO_5,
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
        RAW_V12_COMPOSITIONAL_2BUG,
        RAW_V12_OOD_UNTRAINED,
        RAW_V13_COMPOSITIONAL_2BUG,
        RAW_V13_OOD_UNTRAINED,
    ):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            prior_count += 1

    v14_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    assert len(v14_vs_prior_hits) == 0, f"V14 vs V8..V13 ({prior_count} tasks) skeleton overlap: {v14_vs_prior_hits}"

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
            "v14_vs_v8_to_v13_overlap": len(v14_vs_prior_hits),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v14_benchmark(Path(td))
        print("V14 VIRGIN 154-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG (all >= 2 simultaneous rustc errors):", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
