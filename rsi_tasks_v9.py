"""Unified Virgin 5-Cycle Zero-Skeleton-Overlap Rust Benchmark (`rsi_tasks_v9.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v9_cycles123.py`, 12 families)
  - Cycles 4–5 (below, 8 families) -> 20 distinct families across 5 sequential cycles:
      * 60 DISCOVER (3 structurally diverse contexts × 20 families)
      * 20 GATE_VAL (1 distinct structural context × 20 families)
      * 40 HELD_OUT_TEST (2 distinct multi-method / multi-module contexts × 20 families)
  - `OOD_UNTRAINED` (6 zero-mechanism-overlap families — untouched by KL, router, discovery, training!)
  - `DEDICATED_V9_KL_RUST_CALIB` (12 dedicated unlabeled generic Rust programs compiled via REAL `rustc`
    so router centering & Dual-KL see authentic `rustc` diagnostics — 100% disjoint from `NEARMISS`,
    `IMMORTAL`, `UNSEEN_OFFTOPIC`, `GATE_VAL`, `HELD_OUT_TEST`, and `OOD_UNTRAINED`!)

Programmatically enforces:
  1. Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel on every task.
  2. `126 / 126` pairwise-unique normalized AST skeletons within V9 (`0` internal overlap).
  3. `0 / 126` normalized AST skeleton overlap against ALL 126 V8 tasks (`rsi_tasks_v8.py`)!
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
from rsi_tasks_v9_cycles123 import RAW_V9_CYCLES_1_TO_3

RAW_V9_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Iterators, Option, Cow & Boxed Slices (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: iter_copied_collect ---
            {
                "id": "v9_c4_f13_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn only_neg(xs: &[i32]) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x < 0).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(only_neg(&[-3, 2, -1, 5]), vec![-3, -1]); }\n"
                ),
                "_oracle_gold": (
                    "fn only_neg(xs: &[i32]) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x < 0).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(only_neg(&[-3, 2, -1, 5]), vec![-3, -1]); }\n"
                ),
            },
            {
                "id": "v9_c4_f13_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Window { data: Vec<i32>, hi: i32 }\n"
                    "impl Window {\n"
                    "    fn below(&self) -> Vec<i32> {\n"
                    "        self.data.iter().filter(|v| **v <= self.hi).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = Window { data: vec![2, 9, 4, 12], hi: 5 }; assert_eq!(w.below(), vec![2, 4]); }\n"
                ),
                "_oracle_gold": (
                    "struct Window { data: Vec<i32>, hi: i32 }\n"
                    "impl Window {\n"
                    "    fn below(&self) -> Vec<i32> {\n"
                    "        self.data.iter().filter(|v| **v <= self.hi).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = Window { data: vec![2, 9, 4, 12], hi: 5 }; assert_eq!(w.below(), vec![2, 4]); }\n"
                ),
            },
            {
                "id": "v9_c4_f13_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn first_evens(xs: &[i32], lim: usize) -> Vec<i32> {\n"
                    "    xs.iter().filter(|v| **v % 2 == 0).take(lim).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_evens(&[1, 4, 7, 8, 10], 2), vec![4, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn first_evens(xs: &[i32], lim: usize) -> Vec<i32> {\n"
                    "    xs.iter().filter(|v| **v % 2 == 0).take(lim).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_evens(&[1, 4, 7, 8, 10], 2), vec![4, 8]); }\n"
                ),
            },
            # --- Family 4.2: option_as_mut_modify ---
            {
                "id": "v9_c4_f14_opt_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn append_bang(opt: &mut Option<String>) {\n"
                    "    if opt.is_some() { opt.unwrap().push('?'); }\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"ok\")); append_bang(&mut s); assert_eq!(s.as_deref(), Some(\"ok?\")); }\n"
                ),
                "_oracle_gold": (
                    "fn append_bang(opt: &mut Option<String>) {\n"
                    "    if opt.is_some() { opt.as_mut().unwrap().push('?'); }\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"ok\")); append_bang(&mut s); assert_eq!(s.as_deref(), Some(\"ok?\")); }\n"
                ),
            },
            {
                "id": "v9_c4_f14_opt_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Draft { body: Option<Vec<i32>>, id: u8 }\n"
                    "impl Draft {\n"
                    "    fn add(&mut self, v: i32) {\n"
                    "        if self.body.is_some() { self.body.unwrap().push(v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Draft { body: Some(vec![1]), id: 3 }; d.add(9); assert_eq!(d.body.as_deref(), Some(&[1, 9][..])); assert_eq!(d.id, 3); }\n"
                ),
                "_oracle_gold": (
                    "struct Draft { body: Option<Vec<i32>>, id: u8 }\n"
                    "impl Draft {\n"
                    "    fn add(&mut self, v: i32) {\n"
                    "        if self.body.is_some() { self.body.as_mut().unwrap().push(v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Draft { body: Some(vec![1]), id: 3 }; d.add(9); assert_eq!(d.body.as_deref(), Some(&[1, 9][..])); assert_eq!(d.id, 3); }\n"
                ),
            },
            {
                "id": "v9_c4_f14_opt_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn extend_slot(xs: &[i32], dst: &mut Option<Vec<i32>>) {\n"
                    "    if dst.is_some() {\n"
                    "        for &x in xs { dst.unwrap().push(x); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Some(vec![2]); extend_slot(&[5, 8], &mut d); assert_eq!(d, Some(vec![2, 5, 8])); }\n"
                ),
                "_oracle_gold": (
                    "fn extend_slot(xs: &[i32], dst: &mut Option<Vec<i32>>) {\n"
                    "    if dst.is_some() {\n"
                    "        for &x in xs { dst.as_mut().unwrap().push(x); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Some(vec![2]); extend_slot(&[5, 8], &mut d); assert_eq!(d, Some(vec![2, 5, 8])); }\n"
                ),
            },
            # --- Family 4.3: cow_into_owned ---
            {
                "id": "v9_c4_f15_cow_d1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn take_text(c: Cow<'_, str>, suffix: char) -> String {\n"
                    "    let mut out: String = c;\n"
                    "    out.push(suffix);\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(take_text(Cow::Borrowed(\"hi\"), '!'), String::from(\"hi!\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn take_text(c: Cow<'_, str>, suffix: char) -> String {\n"
                    "    let mut out: String = c.into_owned();\n"
                    "    out.push(suffix);\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(take_text(Cow::Borrowed(\"hi\"), '!'), String::from(\"hi!\")); }\n"
                ),
            },
            {
                "id": "v9_c4_f15_cow_d2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct Formatter { fallback: &'static str }\n"
                    "impl Formatter {\n"
                    "    fn render(&self, input: Cow<'_, str>) -> String {\n"
                    "        if input.is_empty() { self.fallback.to_string() } else { input }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Formatter { fallback: \"none\" }; assert_eq!(f.render(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(f.render(Cow::Borrowed(\"\")), \"none\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct Formatter { fallback: &'static str }\n"
                    "impl Formatter {\n"
                    "    fn render(&self, input: Cow<'_, str>) -> String {\n"
                    "        if input.is_empty() { self.fallback.to_string() } else { input.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Formatter { fallback: \"none\" }; assert_eq!(f.render(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(f.render(Cow::Borrowed(\"\")), \"none\"); }\n"
                ),
            },
            {
                "id": "v9_c4_f15_cow_d3",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn own_nums(src: Cow<'_, [i32]>, double: bool) -> Vec<i32> {\n"
                    "    if double { src.iter().map(|x| x * 2).collect() } else { src }\n"
                    "}\n"
                    "fn main() { assert_eq!(own_nums(Cow::Borrowed(&[3, 4]), false), vec![3, 4]); assert_eq!(own_nums(Cow::Borrowed(&[3, 4]), true), vec![6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn own_nums(src: Cow<'_, [i32]>, double: bool) -> Vec<i32> {\n"
                    "    if double { src.iter().map(|x| x * 2).collect() } else { src.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(own_nums(Cow::Borrowed(&[3, 4]), false), vec![3, 4]); assert_eq!(own_nums(Cow::Borrowed(&[3, 4]), true), vec![6, 8]); }\n"
                ),
            },
            # --- Family 4.4: vec_into_boxed_slice ---
            {
                "id": "v9_c4_f16_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn freeze_nums(mut v: Vec<i32>) -> Box<[i32]> {\n"
                    "    v.push(9);\n"
                    "    v\n"
                    "}\n"
                    "fn main() { let b = freeze_nums(vec![1, 2]); assert_eq!(&*b, &[1, 2, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn freeze_nums(mut v: Vec<i32>) -> Box<[i32]> {\n"
                    "    v.push(9);\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { let b = freeze_nums(vec![1, 2]); assert_eq!(&*b, &[1, 2, 9]); }\n"
                ),
            },
            {
                "id": "v9_c4_f16_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct Builder { vals: Vec<u16>, extra: u16 }\n"
                    "impl Builder {\n"
                    "    fn seal(mut self) -> Box<[u16]> {\n"
                    "        self.vals.push(self.extra);\n"
                    "        self.vals\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Builder { vals: vec![4, 5], extra: 6 }; assert_eq!(&*b.seal(), &[4, 5, 6]); }\n"
                ),
                "_oracle_gold": (
                    "struct Builder { vals: Vec<u16>, extra: u16 }\n"
                    "impl Builder {\n"
                    "    fn seal(mut self) -> Box<[u16]> {\n"
                    "        self.vals.push(self.extra);\n"
                    "        self.vals.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Builder { vals: vec![4, 5], extra: 6 }; assert_eq!(&*b.seal(), &[4, 5, 6]); }\n"
                ),
            },
            {
                "id": "v9_c4_f16_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn make_squares(n: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for i in 1..=n { out.push(i * i); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_squares(3), &[1, 4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn make_squares(n: i32) -> Box<[i32]> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for i in 1..=n { out.push(i * i); }\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_squares(3), &[1, 4, 9]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v9_c4_f13_iter_copied_gv",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Clip { min: i32 }\n"
                    "impl Clip {\n"
                    "    fn keep(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.min).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Clip { min: 4 }; assert_eq!(c.keep(&[1, 4, 7, 2]), vec![4, 7]); }\n"
                ),
                "_oracle_gold": (
                    "struct Clip { min: i32 }\n"
                    "impl Clip {\n"
                    "    fn keep(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.min).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Clip { min: 4 }; assert_eq!(c.keep(&[1, 4, 7, 2]), vec![4, 7]); }\n"
                ),
            },
            {
                "id": "v9_c4_f14_opt_mut_gv",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Note { line: Option<String>, suffix: char }\n"
                    "impl Note {\n"
                    "    fn close(&mut self) {\n"
                    "        if self.line.is_some() { self.line.unwrap().push(self.suffix); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut n = Note { line: Some(String::from(\"done\")), suffix: '.' }; n.close(); assert_eq!(n.line.as_deref(), Some(\"done.\")); }\n"
                ),
                "_oracle_gold": (
                    "struct Note { line: Option<String>, suffix: char }\n"
                    "impl Note {\n"
                    "    fn close(&mut self) {\n"
                    "        if self.line.is_some() { self.line.as_mut().unwrap().push(self.suffix); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut n = Note { line: Some(String::from(\"done\")), suffix: '.' }; n.close(); assert_eq!(n.line.as_deref(), Some(\"done.\")); }\n"
                ),
            },
            {
                "id": "v9_c4_f15_cow_gv",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct TagFmt { upper: bool }\n"
                    "impl TagFmt {\n"
                    "    fn finalize(&self, name: Cow<'_, str>) -> String {\n"
                    "        if self.upper { name.to_uppercase() } else { name }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = TagFmt { upper: false }; let b = TagFmt { upper: true }; assert_eq!(a.finalize(Cow::Borrowed(\"kit\")), \"kit\"); assert_eq!(b.finalize(Cow::Borrowed(\"kit\")), \"KIT\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct TagFmt { upper: bool }\n"
                    "impl TagFmt {\n"
                    "    fn finalize(&self, name: Cow<'_, str>) -> String {\n"
                    "        if self.upper { name.to_uppercase() } else { name.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = TagFmt { upper: false }; let b = TagFmt { upper: true }; assert_eq!(a.finalize(Cow::Borrowed(\"kit\")), \"kit\"); assert_eq!(b.finalize(Cow::Borrowed(\"kit\")), \"KIT\"); }\n"
                ),
            },
            {
                "id": "v9_c4_f16_boxed_slice_gv",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn double_boxed(xs: &[i32]) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().map(|x| x * 2).collect();\n"
                    "    v\n"
                    "}\n"
                    "fn main() { assert_eq!(&*double_boxed(&[3, 5]), &[6, 10]); }\n"
                ),
                "_oracle_gold": (
                    "fn double_boxed(xs: &[i32]) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = xs.iter().map(|x| x * 2).collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*double_boxed(&[3, 5]), &[6, 10]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v9_c4_f13_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct BandPass { lo: i32, hi: i32 }\n"
                    "impl BandPass {\n"
                    "    fn new(lo: i32, hi: i32) -> Self { Self { lo, hi } }\n"
                    "    fn select(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).collect()\n"
                    "    }\n"
                    "    fn count(&self, xs: &[i32]) -> usize { self.select(xs).len() }\n"
                    "}\n"
                    "fn main() { let bp = BandPass::new(2, 6); assert_eq!(bp.select(&[1, 3, 6, 9]), vec![3, 6]); assert_eq!(bp.count(&[1, 3, 6, 9]), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct BandPass { lo: i32, hi: i32 }\n"
                    "impl BandPass {\n"
                    "    fn new(lo: i32, hi: i32) -> Self { Self { lo, hi } }\n"
                    "    fn select(&self, xs: &[i32]) -> Vec<i32> {\n"
                    "        xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).copied().collect()\n"
                    "    }\n"
                    "    fn count(&self, xs: &[i32]) -> usize { self.select(xs).len() }\n"
                    "}\n"
                    "fn main() { let bp = BandPass::new(2, 6); assert_eq!(bp.select(&[1, 3, 6, 9]), vec![3, 6]); assert_eq!(bp.count(&[1, 3, 6, 9]), 2); }\n"
                ),
            },
            {
                "id": "v9_c4_f13_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod sampler {\n"
                    "    pub fn multiples_of(xs: &[i32], div: i32) -> Vec<i32> {\n"
                    "        xs.iter().filter(|n| **n % div == 0).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(sampler::multiples_of(&[2, 6, 7, 9], 3), vec![6, 9]); }\n"
                ),
                "_oracle_gold": (
                    "mod sampler {\n"
                    "    pub fn multiples_of(xs: &[i32], div: i32) -> Vec<i32> {\n"
                    "        xs.iter().filter(|n| **n % div == 0).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(sampler::multiples_of(&[2, 6, 7, 9], 3), vec![6, 9]); }\n"
                ),
            },
            {
                "id": "v9_c4_f14_opt_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Buffer { active: Option<String>, tag: &'static str }\n"
                    "impl Buffer {\n"
                    "    fn new(init: Option<String>, tag: &'static str) -> Self { Self { active: init, tag } }\n"
                    "    fn stamp(&mut self) {\n"
                    "        if self.active.is_some() { self.active.unwrap().push_str(self.tag); }\n"
                    "    }\n"
                    "    fn view(&self) -> Option<&str> { self.active.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut b = Buffer::new(Some(String::from(\"log\")), \"_v9\"); b.stamp(); assert_eq!(b.view(), Some(\"log_v9\")); }\n"
                ),
                "_oracle_gold": (
                    "struct Buffer { active: Option<String>, tag: &'static str }\n"
                    "impl Buffer {\n"
                    "    fn new(init: Option<String>, tag: &'static str) -> Self { Self { active: init, tag } }\n"
                    "    fn stamp(&mut self) {\n"
                    "        if self.active.is_some() { self.active.as_mut().unwrap().push_str(self.tag); }\n"
                    "    }\n"
                    "    fn view(&self) -> Option<&str> { self.active.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut b = Buffer::new(Some(String::from(\"log\")), \"_v9\"); b.stamp(); assert_eq!(b.view(), Some(\"log_v9\")); }\n"
                ),
            },
            {
                "id": "v9_c4_f14_opt_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod patcher {\n"
                    "    pub fn push_if_open(slot: &mut Option<Vec<u8>>, b: u8) -> usize {\n"
                    "        if slot.is_some() { slot.unwrap().push(b); }\n"
                    "        slot.as_ref().map_or(0, |v| v.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Some(vec![1, 2]); assert_eq!(patcher::push_if_open(&mut s, 9), 3); assert_eq!(s, Some(vec![1, 2, 9])); }\n"
                ),
                "_oracle_gold": (
                    "mod patcher {\n"
                    "    pub fn push_if_open(slot: &mut Option<Vec<u8>>, b: u8) -> usize {\n"
                    "        if slot.is_some() { slot.as_mut().unwrap().push(b); }\n"
                    "        slot.as_ref().map_or(0, |v| v.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Some(vec![1, 2]); assert_eq!(patcher::push_if_open(&mut s, 9), 3); assert_eq!(s, Some(vec![1, 2, 9])); }\n"
                ),
            },
            {
                "id": "v9_c4_f15_cow_t1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct Cleaner { trim: bool }\n"
                    "impl Cleaner {\n"
                    "    fn new(trim: bool) -> Self { Self { trim } }\n"
                    "    fn finish(&self, s: Cow<'_, str>) -> String {\n"
                    "        if self.trim { s.trim().to_string() } else { s }\n"
                    "    }\n"
                    "    fn is_trim(&self) -> bool { self.trim }\n"
                    "}\n"
                    "fn main() { let c = Cleaner::new(false); assert_eq!(c.finish(Cow::Borrowed(\" ab \")), \" ab \"); assert!(!c.is_trim()); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct Cleaner { trim: bool }\n"
                    "impl Cleaner {\n"
                    "    fn new(trim: bool) -> Self { Self { trim } }\n"
                    "    fn finish(&self, s: Cow<'_, str>) -> String {\n"
                    "        if self.trim { s.trim().to_string() } else { s.into_owned() }\n"
                    "    }\n"
                    "    fn is_trim(&self) -> bool { self.trim }\n"
                    "}\n"
                    "fn main() { let c = Cleaner::new(false); assert_eq!(c.finish(Cow::Borrowed(\" ab \")), \" ab \"); assert!(!c.is_trim()); }\n"
                ),
            },
            {
                "id": "v9_c4_f15_cow_t2",
                "family": "cow_into_owned",
                "buggy": (
                    "mod payload {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub fn materialize(buf: Cow<'_, [u8]>, pad: bool) -> Vec<u8> {\n"
                    "        if pad {\n"
                    "            let mut v = buf.into_owned();\n"
                    "            v.push(0);\n"
                    "            v\n"
                    "        } else {\n"
                    "            buf\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(payload::materialize(std::borrow::Cow::Borrowed(&[7, 8]), false), vec![7, 8]); assert_eq!(payload::materialize(std::borrow::Cow::Borrowed(&[7]), true), vec![7, 0]); }\n"
                ),
                "_oracle_gold": (
                    "mod payload {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub fn materialize(buf: Cow<'_, [u8]>, pad: bool) -> Vec<u8> {\n"
                    "        if pad {\n"
                    "            let mut v = buf.into_owned();\n"
                    "            v.push(0);\n"
                    "            v\n"
                    "        } else {\n"
                    "            buf.into_owned()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(payload::materialize(std::borrow::Cow::Borrowed(&[7, 8]), false), vec![7, 8]); assert_eq!(payload::materialize(std::borrow::Cow::Borrowed(&[7]), true), vec![7, 0]); }\n"
                ),
            },
            {
                "id": "v9_c4_f16_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct Pack { items: Vec<i32>, scale: i32 }\n"
                    "impl Pack {\n"
                    "    fn new(items: Vec<i32>, scale: i32) -> Self { Self { items, scale } }\n"
                    "    fn build(self) -> Box<[i32]> {\n"
                    "        let out: Vec<i32> = self.items.into_iter().map(|x| x * self.scale).collect();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Pack::new(vec![2, 5], 3); assert_eq!(&*p.build(), &[6, 15]); }\n"
                ),
                "_oracle_gold": (
                    "struct Pack { items: Vec<i32>, scale: i32 }\n"
                    "impl Pack {\n"
                    "    fn new(items: Vec<i32>, scale: i32) -> Self { Self { items, scale } }\n"
                    "    fn build(self) -> Box<[i32]> {\n"
                    "        let out: Vec<i32> = self.items.into_iter().map(|x| x * self.scale).collect();\n"
                    "        out.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Pack::new(vec![2, 5], 3); assert_eq!(&*p.build(), &[6, 15]); }\n"
                ),
            },
            {
                "id": "v9_c4_f16_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod compact {\n"
                    "    pub fn range_box(lo: i32, hi: i32) -> Box<[i32]> {\n"
                    "        let v: Vec<i32> = (lo..hi).collect();\n"
                    "        v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(&*compact::range_box(2, 5), &[2, 3, 4]); }\n"
                ),
                "_oracle_gold": (
                    "mod compact {\n"
                    "    pub fn range_box(lo: i32, hi: i32) -> Box<[i32]> {\n"
                    "        let v: Vec<i32> = (lo..hi).collect();\n"
                    "        v.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(&*compact::range_box(2, 5), &[2, 3, 4]); }\n"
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
                "id": "v9_c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn init_num(cell: &OnceLock<i32>, seed: i32) -> i32 {\n"
                    "    *cell = seed + 1;\n"
                    "    *cell.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(init_num(&c, 9), 10); assert_eq!(init_num(&c, 99), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn init_num(cell: &OnceLock<i32>, seed: i32) -> i32 {\n"
                    "    *cell.get_or_init(|| seed + 1)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(init_num(&c, 9), 10); assert_eq!(init_num(&c, 99), 10); }\n"
                ),
            },
            {
                "id": "v9_c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct Cache { slot: OnceLock<i32>, mult: i32 }\n"
                    "impl Cache {\n"
                    "    fn compute(&self, x: i32) -> i32 {\n"
                    "        *self.slot = x * self.mult;\n"
                    "        *self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Cache { slot: OnceLock::new(), mult: 4 }; assert_eq!(c.compute(3), 12); assert_eq!(c.compute(9), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct Cache { slot: OnceLock<i32>, mult: i32 }\n"
                    "impl Cache {\n"
                    "    fn compute(&self, x: i32) -> i32 {\n"
                    "        *self.slot.get_or_init(|| x * self.mult)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Cache { slot: OnceLock::new(), mult: 4 }; assert_eq!(c.compute(3), 12); assert_eq!(c.compute(9), 12); }\n"
                ),
            },
            {
                "id": "v9_c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn first_nonneg(xs: &[i32], cell: &OnceLock<i32>) -> i32 {\n"
                    "    for &x in xs {\n"
                    "        if x >= 0 { return *cell = x; }\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(first_nonneg(&[-2, 7, 11], &c), 7); assert_eq!(first_nonneg(&[99], &c), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn first_nonneg(xs: &[i32], cell: &OnceLock<i32>) -> i32 {\n"
                    "    for &x in xs {\n"
                    "        if x >= 0 { return *cell.get_or_init(|| x); }\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(first_nonneg(&[-2, 7, 11], &c), 7); assert_eq!(first_nonneg(&[99], &c), 7); }\n"
                ),
            },
            # --- Family 5.2: f64_total_cmp_sort ---
            {
                "id": "v9_c5_f18_f64_sort_d1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn sort_floats(mut xs: Vec<f64>) -> Vec<f64> {\n"
                    "    xs.sort();\n"
                    "    xs\n"
                    "}\n"
                    "fn main() { assert_eq!(sort_floats(vec![3.5, 1.2, 2.8]), vec![1.2, 2.8, 3.5]); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_floats(mut xs: Vec<f64>) -> Vec<f64> {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    xs\n"
                    "}\n"
                    "fn main() { assert_eq!(sort_floats(vec![3.5, 1.2, 2.8]), vec![1.2, 2.8, 3.5]); }\n"
                ),
            },
            {
                "id": "v9_c5_f18_f64_sort_d2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Series { pts: Vec<f64>, id: u8 }\n"
                    "impl Series {\n"
                    "    fn median_low(&mut self) -> f64 {\n"
                    "        self.pts.sort();\n"
                    "        self.pts[self.pts.len() / 2]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Series { pts: vec![9.0, 1.0, 4.5], id: 2 }; assert_eq!(s.median_low(), 4.5); assert_eq!(s.id, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Series { pts: Vec<f64>, id: u8 }\n"
                    "impl Series {\n"
                    "    fn median_low(&mut self) -> f64 {\n"
                    "        self.pts.sort_by(f64::total_cmp);\n"
                    "        self.pts[self.pts.len() / 2]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Series { pts: vec![9.0, 1.0, 4.5], id: 2 }; assert_eq!(s.median_low(), 4.5); assert_eq!(s.id, 2); }\n"
                ),
            },
            {
                "id": "v9_c5_f18_f64_sort_d3",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn min_float(xs: &[f64]) -> f64 {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort();\n"
                    "    v[0]\n"
                    "}\n"
                    "fn main() { assert_eq!(min_float(&[4.2, -1.5, 0.5]), -1.5); }\n"
                ),
                "_oracle_gold": (
                    "fn min_float(xs: &[f64]) -> f64 {\n"
                    "    let mut v = xs.to_vec();\n"
                    "    v.sort_by(f64::total_cmp);\n"
                    "    v[0]\n"
                    "}\n"
                    "fn main() { assert_eq!(min_float(&[4.2, -1.5, 0.5]), -1.5); }\n"
                ),
            },
            # --- Family 5.3: arc_thread_clone ---
            {
                "id": "v9_c5_f19_arc_thread_d1",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn parallel_sum(xs: Arc<Vec<i32>>) -> (i32, usize) {\n"
                    "    let h = std::thread::spawn(move || xs.iter().sum::<i32>());\n"
                    "    (h.join().unwrap(), xs.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![2, 4, 6]); assert_eq!(parallel_sum(a), (12, 3)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn parallel_sum(xs: Arc<Vec<i32>>) -> (i32, usize) {\n"
                    "    let xs_c = Arc::clone(&xs);\n"
                    "    let h = std::thread::spawn(move || xs_c.iter().sum::<i32>());\n"
                    "    (h.join().unwrap(), xs.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![2, 4, 6]); assert_eq!(parallel_sum(a), (12, 3)); }\n"
                ),
            },
            {
                "id": "v9_c5_f19_arc_thread_d2",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "struct Worker { nums: Arc<Vec<i32>> }\n"
                    "impl Worker {\n"
                    "    fn run(&self) -> (i32, usize) {\n"
                    "        let h = std::thread::spawn(move || *self.nums.iter().max().unwrap());\n"
                    "        (h.join().unwrap(), self.nums.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = Worker { nums: Arc::new(vec![3, 9, 5]) }; assert_eq!(w.run(), (9, 3)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "struct Worker { nums: Arc<Vec<i32>> }\n"
                    "impl Worker {\n"
                    "    fn run(&self) -> (i32, usize) {\n"
                    "        let n = Arc::clone(&self.nums);\n"
                    "        let h = std::thread::spawn(move || *n.iter().max().unwrap());\n"
                    "        (h.join().unwrap(), self.nums.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = Worker { nums: Arc::new(vec![3, 9, 5]) }; assert_eq!(w.run(), (9, 3)); }\n"
                ),
            },
            {
                "id": "v9_c5_f19_arc_thread_d3",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn count_in_thread(v: Arc<Vec<i32>>, lo: i32) -> (usize, i32) {\n"
                    "    let h = std::thread::spawn(move || v.iter().filter(|&&x| x >= lo).count());\n"
                    "    (h.join().unwrap(), v[0])\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![5, 1, 8]); assert_eq!(count_in_thread(a, 5), (2, 5)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn count_in_thread(v: Arc<Vec<i32>>, lo: i32) -> (usize, i32) {\n"
                    "    let vc = Arc::clone(&v);\n"
                    "    let h = std::thread::spawn(move || vc.iter().filter(|&&x| x >= lo).count());\n"
                    "    (h.join().unwrap(), v[0])\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![5, 1, 8]); assert_eq!(count_in_thread(a, 5), (2, 5)); }\n"
                ),
            },
            # --- Family 5.4: option_as_deref ---
            {
                "id": "v9_c5_f20_as_deref_d1",
                "family": "option_as_deref",
                "buggy": (
                    "fn borrow_label(opt: &Option<String>) -> &str {\n"
                    "    let inner: Option<&str> = opt;\n"
                    "    inner.unwrap_or(\"empty\")\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"go\")); assert_eq!(borrow_label(&s), \"go\"); assert_eq!(borrow_label(&None), \"empty\"); }\n"
                ),
                "_oracle_gold": (
                    "fn borrow_label(opt: &Option<String>) -> &str {\n"
                    "    let inner: Option<&str> = opt.as_deref();\n"
                    "    inner.unwrap_or(\"empty\")\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"go\")); assert_eq!(borrow_label(&s), \"go\"); assert_eq!(borrow_label(&None), \"empty\"); }\n"
                ),
            },
            {
                "id": "v9_c5_f20_as_deref_d2",
                "family": "option_as_deref",
                "buggy": (
                    "struct Account { alias: Option<String>, tier: u8 }\n"
                    "impl Account {\n"
                    "    fn display<'a>(&'a self, def: &'a str) -> &'a str {\n"
                    "        let a: Option<&str> = self.alias;\n"
                    "        a.unwrap_or(def)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Account { alias: Some(String::from(\"neo\")), tier: 2 }; assert_eq!(a.display(\"x\"), \"neo\"); assert_eq!(a.tier, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Account { alias: Option<String>, tier: u8 }\n"
                    "impl Account {\n"
                    "    fn display<'a>(&'a self, def: &'a str) -> &'a str {\n"
                    "        let a: Option<&str> = self.alias.as_deref();\n"
                    "        a.unwrap_or(def)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Account { alias: Some(String::from(\"neo\")), tier: 2 }; assert_eq!(a.display(\"x\"), \"neo\"); assert_eq!(a.tier, 2); }\n"
                ),
            },
            {
                "id": "v9_c5_f20_as_deref_d3",
                "family": "option_as_deref",
                "buggy": (
                    "fn tag_size(opt: &Option<String>) -> usize {\n"
                    "    let s: Option<&str> = opt;\n"
                    "    match s { Some(t) => t.len(), None => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(tag_size(&Some(String::from(\"abcd\"))), 4); assert_eq!(tag_size(&None), 0); }\n"
                ),
                "_oracle_gold": (
                    "fn tag_size(opt: &Option<String>) -> usize {\n"
                    "    let s: Option<&str> = opt.as_deref();\n"
                    "    match s { Some(t) => t.len(), None => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(tag_size(&Some(String::from(\"abcd\"))), 4); assert_eq!(tag_size(&None), 0); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v9_c5_f17_oncelock_gv",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyVal { cell: OnceLock<i32>, bias: i32 }\n"
                    "impl LazyVal {\n"
                    "    fn load(&self, v: i32) -> i32 {\n"
                    "        *self.cell = v + self.bias;\n"
                    "        *self.cell.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyVal { cell: OnceLock::new(), bias: 5 }; assert_eq!(l.load(10), 15); assert_eq!(l.load(100), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyVal { cell: OnceLock<i32>, bias: i32 }\n"
                    "impl LazyVal {\n"
                    "    fn load(&self, v: i32) -> i32 {\n"
                    "        *self.cell.get_or_init(|| v + self.bias)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyVal { cell: OnceLock::new(), bias: 5 }; assert_eq!(l.load(10), 15); assert_eq!(l.load(100), 15); }\n"
                ),
            },
            {
                "id": "v9_c5_f18_f64_sort_gv",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Ranker { scores: Vec<f64> }\n"
                    "impl Ranker {\n"
                    "    fn top(&mut self) -> f64 {\n"
                    "        self.scores.sort();\n"
                    "        *self.scores.last().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Ranker { scores: vec![2.5, 7.1, 4.0] }; assert_eq!(r.top(), 7.1); }\n"
                ),
                "_oracle_gold": (
                    "struct Ranker { scores: Vec<f64> }\n"
                    "impl Ranker {\n"
                    "    fn top(&mut self) -> f64 {\n"
                    "        self.scores.sort_by(f64::total_cmp);\n"
                    "        *self.scores.last().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Ranker { scores: vec![2.5, 7.1, 4.0] }; assert_eq!(r.top(), 7.1); }\n"
                ),
            },
            {
                "id": "v9_c5_f19_arc_thread_gv",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "fn spawn_len_sum(v: Arc<Vec<i32>>, bias: i32) -> (i32, usize) {\n"
                    "    let h = std::thread::spawn(move || v.iter().sum::<i32>() + bias);\n"
                    "    (h.join().unwrap(), v.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![10, 20]); assert_eq!(spawn_len_sum(a, 5), (35, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "fn spawn_len_sum(v: Arc<Vec<i32>>, bias: i32) -> (i32, usize) {\n"
                    "    let vc = Arc::clone(&v);\n"
                    "    let h = std::thread::spawn(move || vc.iter().sum::<i32>() + bias);\n"
                    "    (h.join().unwrap(), v.len())\n"
                    "}\n"
                    "fn main() { let a = Arc::new(vec![10, 20]); assert_eq!(spawn_len_sum(a, 5), (35, 2)); }\n"
                ),
            },
            {
                "id": "v9_c5_f20_as_deref_gv",
                "family": "option_as_deref",
                "buggy": (
                    "struct Record { note: Option<String>, code: u16 }\n"
                    "impl Record {\n"
                    "    fn peek(&self) -> Option<&str> {\n"
                    "        self.note\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Record { note: Some(String::from(\"yes\")), code: 5 }; assert_eq!(r.peek(), Some(\"yes\")); assert_eq!(r.code, 5); }\n"
                ),
                "_oracle_gold": (
                    "struct Record { note: Option<String>, code: u16 }\n"
                    "impl Record {\n"
                    "    fn peek(&self) -> Option<&str> {\n"
                    "        self.note.as_deref()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Record { note: Some(String::from(\"yes\")), code: 5 }; assert_eq!(r.peek(), Some(\"yes\")); assert_eq!(r.code, 5); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v9_c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct MemoBox { cell: OnceLock<i32>, scale: i32 }\n"
                    "impl MemoBox {\n"
                    "    fn new(scale: i32) -> Self { Self { cell: OnceLock::new(), scale } }\n"
                    "    fn fetch(&self, x: i32) -> i32 {\n"
                    "        *self.cell = x * self.scale;\n"
                    "        *self.cell.get().unwrap()\n"
                    "    }\n"
                    "    fn is_set(&self) -> bool { self.cell.get().is_some() }\n"
                    "}\n"
                    "fn main() { let m = MemoBox::new(5); assert_eq!(m.fetch(4), 20); assert_eq!(m.fetch(99), 20); assert!(m.is_set()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct MemoBox { cell: OnceLock<i32>, scale: i32 }\n"
                    "impl MemoBox {\n"
                    "    fn new(scale: i32) -> Self { Self { cell: OnceLock::new(), scale } }\n"
                    "    fn fetch(&self, x: i32) -> i32 {\n"
                    "        *self.cell.get_or_init(|| x * self.scale)\n"
                    "    }\n"
                    "    fn is_set(&self) -> bool { self.cell.get().is_some() }\n"
                    "}\n"
                    "fn main() { let m = MemoBox::new(5); assert_eq!(m.fetch(4), 20); assert_eq!(m.fetch(99), 20); assert!(m.is_set()); }\n"
                ),
            },
            {
                "id": "v9_c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod lazy {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub fn get_cached(slot: &OnceLock<usize>, txt: &str) -> usize {\n"
                    "        *slot = txt.len() * 2;\n"
                    "        *slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::sync::OnceLock::new(); assert_eq!(lazy::get_cached(&s, \"abc\"), 6); assert_eq!(lazy::get_cached(&s, \"longer\"), 6); }\n"
                ),
                "_oracle_gold": (
                    "mod lazy {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub fn get_cached(slot: &OnceLock<usize>, txt: &str) -> usize {\n"
                    "        *slot.get_or_init(|| txt.len() * 2)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::sync::OnceLock::new(); assert_eq!(lazy::get_cached(&s, \"abc\"), 6); assert_eq!(lazy::get_cached(&s, \"longer\"), 6); }\n"
                ),
            },
            {
                "id": "v9_c5_f18_f64_sort_t1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Telemetry { samples: Vec<f64>, tag: u8 }\n"
                    "impl Telemetry {\n"
                    "    fn new(samples: Vec<f64>, tag: u8) -> Self { Self { samples, tag } }\n"
                    "    fn ordered(&mut self) -> &[f64] {\n"
                    "        self.samples.sort();\n"
                    "        &self.samples\n"
                    "    }\n"
                    "    fn tag(&self) -> u8 { self.tag }\n"
                    "}\n"
                    "fn main() { let mut t = Telemetry::new(vec![5.5, 1.5, 3.0], 4); assert_eq!(t.ordered(), &[1.5, 3.0, 5.5]); assert_eq!(t.tag(), 4); }\n"
                ),
                "_oracle_gold": (
                    "struct Telemetry { samples: Vec<f64>, tag: u8 }\n"
                    "impl Telemetry {\n"
                    "    fn new(samples: Vec<f64>, tag: u8) -> Self { Self { samples, tag } }\n"
                    "    fn ordered(&mut self) -> &[f64] {\n"
                    "        self.samples.sort_by(f64::total_cmp);\n"
                    "        &self.samples\n"
                    "    }\n"
                    "    fn tag(&self) -> u8 { self.tag }\n"
                    "}\n"
                    "fn main() { let mut t = Telemetry::new(vec![5.5, 1.5, 3.0], 4); assert_eq!(t.ordered(), &[1.5, 3.0, 5.5]); assert_eq!(t.tag(), 4); }\n"
                ),
            },
            {
                "id": "v9_c5_f18_f64_sort_t2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "mod stats {\n"
                    "    pub fn span(xs: &[f64]) -> f64 {\n"
                    "        let mut buf = xs.to_vec();\n"
                    "        buf.sort();\n"
                    "        buf[buf.len() - 1] - buf[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(stats::span(&[6.0, 1.5, 4.0]), 4.5); }\n"
                ),
                "_oracle_gold": (
                    "mod stats {\n"
                    "    pub fn span(xs: &[f64]) -> f64 {\n"
                    "        let mut buf = xs.to_vec();\n"
                    "        buf.sort_by(f64::total_cmp);\n"
                    "        buf[buf.len() - 1] - buf[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(stats::span(&[6.0, 1.5, 4.0]), 4.5); }\n"
                ),
            },
            {
                "id": "v9_c5_f19_arc_thread_t1",
                "family": "arc_thread_clone",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "struct BatchJob { data: Arc<Vec<i32>>, id: u8 }\n"
                    "impl BatchJob {\n"
                    "    fn new(id: u8, v: Vec<i32>) -> Self { Self { data: Arc::new(v), id } }\n"
                    "    fn execute(&self) -> (i32, usize) {\n"
                    "        let h = std::thread::spawn(move || self.data.iter().sum::<i32>());\n"
                    "        (h.join().unwrap(), self.data.len())\n"
                    "    }\n"
                    "    fn id(&self) -> u8 { self.id }\n"
                    "}\n"
                    "fn main() { let j = BatchJob::new(7, vec![4, 6, 10]); assert_eq!(j.execute(), (20, 3)); assert_eq!(j.id(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "struct BatchJob { data: Arc<Vec<i32>>, id: u8 }\n"
                    "impl BatchJob {\n"
                    "    fn new(id: u8, v: Vec<i32>) -> Self { Self { data: Arc::new(v), id } }\n"
                    "    fn execute(&self) -> (i32, usize) {\n"
                    "        let d = Arc::clone(&self.data);\n"
                    "        let h = std::thread::spawn(move || d.iter().sum::<i32>());\n"
                    "        (h.join().unwrap(), self.data.len())\n"
                    "    }\n"
                    "    fn id(&self) -> u8 { self.id }\n"
                    "}\n"
                    "fn main() { let j = BatchJob::new(7, vec![4, 6, 10]); assert_eq!(j.execute(), (20, 3)); assert_eq!(j.id(), 7); }\n"
                ),
            },
            {
                "id": "v9_c5_f19_arc_thread_t2",
                "family": "arc_thread_clone",
                "buggy": (
                    "mod runner {\n"
                    "    use std::sync::Arc;\n"
                    "    pub fn max_and_first(xs: Arc<Vec<i32>>) -> (i32, i32) {\n"
                    "        let h = std::thread::spawn(move || *xs.iter().max().unwrap());\n"
                    "        (h.join().unwrap(), xs[0])\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::Arc::new(vec![4, 15, 2]); assert_eq!(runner::max_and_first(v), (15, 4)); }\n"
                ),
                "_oracle_gold": (
                    "mod runner {\n"
                    "    use std::sync::Arc;\n"
                    "    pub fn max_and_first(xs: Arc<Vec<i32>>) -> (i32, i32) {\n"
                    "        let c = Arc::clone(&xs);\n"
                    "        let h = std::thread::spawn(move || *c.iter().max().unwrap());\n"
                    "        (h.join().unwrap(), xs[0])\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::Arc::new(vec![4, 15, 2]); assert_eq!(runner::max_and_first(v), (15, 4)); }\n"
                ),
            },
            {
                "id": "v9_c5_f20_as_deref_t1",
                "family": "option_as_deref",
                "buggy": (
                    "struct Badge { title: Option<String>, rank: u8 }\n"
                    "impl Badge {\n"
                    "    fn new(title: Option<String>, rank: u8) -> Self { Self { title, rank } }\n"
                    "    fn label(&self) -> Option<&str> {\n"
                    "        self.title\n"
                    "    }\n"
                    "    fn rank(&self) -> u8 { self.rank }\n"
                    "}\n"
                    "fn main() { let b = Badge::new(Some(String::from(\"lead\")), 3); assert_eq!(b.label(), Some(\"lead\")); assert_eq!(b.rank(), 3); }\n"
                ),
                "_oracle_gold": (
                    "struct Badge { title: Option<String>, rank: u8 }\n"
                    "impl Badge {\n"
                    "    fn new(title: Option<String>, rank: u8) -> Self { Self { title, rank } }\n"
                    "    fn label(&self) -> Option<&str> {\n"
                    "        self.title.as_deref()\n"
                    "    }\n"
                    "    fn rank(&self) -> u8 { self.rank }\n"
                    "}\n"
                    "fn main() { let b = Badge::new(Some(String::from(\"lead\")), 3); assert_eq!(b.label(), Some(\"lead\")); assert_eq!(b.rank(), 3); }\n"
                ),
            },
            {
                "id": "v9_c5_f20_as_deref_t2",
                "family": "option_as_deref",
                "buggy": (
                    "mod meta {\n"
                    "    pub fn resolve_name<'a>(opt: &'a Option<String>, alt: &'a str) -> &'a str {\n"
                    "        let s: Option<&str> = opt;\n"
                    "        s.unwrap_or(alt)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Some(String::from(\"core\")); assert_eq!(meta::resolve_name(&n, \"def\"), \"core\"); assert_eq!(meta::resolve_name(&None, \"def\"), \"def\"); }\n"
                ),
                "_oracle_gold": (
                    "mod meta {\n"
                    "    pub fn resolve_name<'a>(opt: &'a Option<String>, alt: &'a str) -> &'a str {\n"
                    "        let s: Option<&str> = opt.as_deref();\n"
                    "        s.unwrap_or(alt)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Some(String::from(\"core\")); assert_eq!(meta::resolve_name(&n, \"def\"), \"core\"); assert_eq!(meta::resolve_name(&None, \"def\"), \"def\"); }\n"
                ),
            },
        ],
    },
}

# 6 brand-new UNTRAINED OOD families with ZERO mechanism overlap with Cycles 1..5!
RAW_V9_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v9_u01_option_ok_or",
        "family": "ood_option_ok_or",
        "buggy": (
            "struct Lookup { val: Option<i32> }\n"
            "impl Lookup {\n"
            "    fn require(&self) -> Result<i32, &'static str> {\n"
            "        self.val\n"
            "    }\n"
            "}\n"
            "fn main() { let a = Lookup { val: Some(9) }; let b = Lookup { val: None }; assert_eq!(a.require(), Ok(9)); assert!(b.require().is_err()); }\n"
        ),
        "_oracle_gold": (
            "struct Lookup { val: Option<i32> }\n"
            "impl Lookup {\n"
            "    fn require(&self) -> Result<i32, &'static str> {\n"
            "        self.val.ok_or(\"missing\")\n"
            "    }\n"
            "}\n"
            "fn main() { let a = Lookup { val: Some(9) }; let b = Lookup { val: None }; assert_eq!(a.require(), Ok(9)); assert!(b.require().is_err()); }\n"
        ),
    },
    {
        "id": "v9_u02_string_push_str",
        "family": "ood_string_push_str",
        "buggy": (
            "mod builder {\n"
            "    pub fn join_parts(a: &str, b: &str) -> String {\n"
            "        let mut s = String::from(a);\n"
            "        s.push(b);\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(builder::join_parts(\"syn\", \"apse\"), \"synapse\"); }\n"
        ),
        "_oracle_gold": (
            "mod builder {\n"
            "    pub fn join_parts(a: &str, b: &str) -> String {\n"
            "        let mut s = String::from(a);\n"
            "        s.push_str(b);\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(builder::join_parts(\"syn\", \"apse\"), \"synapse\"); }\n"
        ),
    },
    {
        "id": "v9_u03_str_parse_turbofish",
        "family": "ood_str_parse_turbofish",
        "buggy": (
            "struct Parser { mult: i32 }\n"
            "impl Parser {\n"
            "    fn parse_scaled(&self, raw: &str) -> i32 {\n"
            "        raw.parse().unwrap() * self.mult\n"
            "    }\n"
            "}\n"
            "fn main() { let p = Parser { mult: 3 }; assert_eq!(p.parse_scaled(\"14\"), 42); }\n"
        ),
        "_oracle_gold": (
            "struct Parser { mult: i32 }\n"
            "impl Parser {\n"
            "    fn parse_scaled(&self, raw: &str) -> i32 {\n"
            "        raw.parse::<i32>().unwrap() * self.mult\n"
            "    }\n"
            "}\n"
            "fn main() { let p = Parser { mult: 3 }; assert_eq!(p.parse_scaled(\"14\"), 42); }\n"
        ),
    },
    {
        "id": "v9_u04_vec_extend_from_slice",
        "family": "ood_vec_extend_from_slice",
        "buggy": (
            "fn append_chunk(dst: &mut Vec<i32>, chunk: &[i32]) {\n"
            "    dst.push(chunk);\n"
            "}\n"
            "fn main() { let mut v = vec![1]; append_chunk(&mut v, &[2, 3]); assert_eq!(v, vec![1, 2, 3]); }\n"
        ),
        "_oracle_gold": (
            "fn append_chunk(dst: &mut Vec<i32>, chunk: &[i32]) {\n"
            "    dst.extend_from_slice(chunk);\n"
            "}\n"
            "fn main() { let mut v = vec![1]; append_chunk(&mut v, &[2, 3]); assert_eq!(v, vec![1, 2, 3]); }\n"
        ),
    },
    {
        "id": "v9_u05_option_take_noncopy",
        "family": "ood_option_take_noncopy",
        "buggy": (
            "struct Token(u32);\n"
            "struct Vault { item: Option<Token> }\n"
            "impl Vault {\n"
            "    fn withdraw(&mut self) -> Token {\n"
            "        self.item.unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut v = Vault { item: Some(Token(88)) }; assert_eq!(v.withdraw().0, 88); assert!(v.item.is_none()); }\n"
        ),
        "_oracle_gold": (
            "struct Token(u32);\n"
            "struct Vault { item: Option<Token> }\n"
            "impl Vault {\n"
            "    fn withdraw(&mut self) -> Token {\n"
            "        self.item.take().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut v = Vault { item: Some(Token(88)) }; assert_eq!(v.withdraw().0, 88); assert!(v.item.is_none()); }\n"
        ),
    },
    {
        "id": "v9_u06_result_map_err",
        "family": "ood_result_map_err",
        "buggy": (
            "fn parse_port(s: &str) -> Result<u16, String> {\n"
            "    let r: Result<u16, &str> = s.parse::<u16>().map_err(|_| \"bad_port\");\n"
            "    r\n"
            "}\n"
            "fn main() { assert_eq!(parse_port(\"8080\"), Ok(8080)); assert!(parse_port(\"xyz\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn parse_port(s: &str) -> Result<u16, String> {\n"
            "    let r: Result<u16, &str> = s.parse::<u16>().map_err(|_| \"bad_port\");\n"
            "    r.map_err(|e| e.to_string())\n"
            "}\n"
            "fn main() { assert_eq!(parse_port(\"8080\"), Ok(8080)); assert!(parse_port(\"xyz\").is_err()); }\n"
        ),
    },
]

# 12 dedicated unlabeled generic Rust programs compiled with REAL `rustc` for router centering + Dual-KL
# (0% overlap with NEARMISS, IMMORTAL, UNSEEN_OFFTOPIC, GATE_VAL, HELD_OUT_TEST, OOD_UNTRAINED!)
DEDICATED_V9_KL_RUST_SOURCES: List[str] = [
    "struct Pt { x: i32, y: i32 }\nimpl Pt { fn shift(&mut self, dx: i32) { self.x += dx; } }\nfn main() { let p = Pt { x: 1, y: 2 }; p.shift(3); }\n",
    "struct Pair { a: i32, b: i32 }\nimpl Pair { fn sum(&self) -> i32 { self.a + self.b } }\nfn main() { let p = Pair { a: 2, b: 5 }; let s: String = p.sum(); }\n",
    "struct Tally { n: usize }\nimpl Tally { fn inc(&self) { self.n += 1; } }\nfn main() { let mut c = Tally { n: 0 }; c.inc(); }\n",
    "struct List { v: Vec<i32> }\nimpl List { fn first(&self) -> i32 { self.v.first() } }\nfn main() { let b = List { v: vec![1, 2] }; assert_eq!(b.first(), 1); }\n",
    "enum Mode { Fast, Slow }\nfn code(m: Mode) -> i32 { match m { Mode::Fast => 1 } }\nfn main() { assert_eq!(code(Mode::Fast), 1); }\n",
    "fn dbl(xs: &[i32]) -> Vec<i32> { let out = Vec::new(); for &x in xs { out.push(x * 2); } out }\nfn main() { assert_eq!(dbl(&[1, 2]), vec![2, 4]); }\n",
    "fn add_one(x: i32) -> i32 { x + 1u32 }\nfn main() { assert_eq!(add_one(3), 4); }\n",
    "fn greet(name: &str) -> String { let s = name; s }\nfn main() { assert_eq!(greet(\"hi\"), String::from(\"hi\")); }\n",
    "fn square_all(xs: &[i32]) -> Vec<i32> { xs.iter().map(|x| x * x) }\nfn main() { assert_eq!(square_all(&[2, 3]), vec![4, 9]); }\n",
    "struct Rect { w: u32, h: u32 }\nfn area(r: Rect) -> u32 { r.w * r.h }\nfn main() { let r = Rect { w: 3, h: 4 }; let a = area(r); let b = area(r); assert_eq!(a + b, 24); }\n",
    "fn half(n: i32) -> Option<i32> { if n % 2 == 0 { n / 2 } else { None } }\nfn main() { assert_eq!(half(8), Some(4)); }\n",
    "fn last_char(s: &str) -> char { s.chars().last() }\nfn main() { assert_eq!(last_char(\"abc\"), 'c'); }\n",
]


def load_verified_v9_kl_calib(tmpdir: Path) -> List[Tuple[str, str]]:
    """Compile all 12 dedicated unlabeled generic Rust calibration sources via REAL `rustc`."""
    out: List[Tuple[str, str]] = []
    for i, src in enumerate(DEDICATED_V9_KL_RUST_SOURCES):
        ok, st, err = compile_and_run_verified(src, tmpdir, f"v9_kl_{i}")
        assert (not ok) and st == "compile", f"KL calib {i} must fail compile: ok={ok} st={st}"
        out.append((src, concise_rustc_diag(err, max_lines=12)))
    return out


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


def load_verified_v9_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 126 virgin V9 tasks + prove 126/126 unique skeletons & 0 overlap with V8!"""
    raw_cycles = {**RAW_V9_CYCLES_1_TO_3, **RAW_V9_CYCLES_4_TO_5}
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

    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V9_OOD_UNTRAINED]
    for u in ood_untrained:
        assert u["family"] not in trained_families, f"OOD_UNTRAINED family leak: {u['family']}"

    ov_gv_n, ov_gv_hits = verify_zero_skeleton_overlap(all_discover, all_gv)
    ov_test_n, ov_test_hits = verify_zero_skeleton_overlap(all_discover, all_test)
    ov_ood_n, ov_ood_hits = verify_zero_skeleton_overlap(all_discover, ood_untrained)
    ov_gv_test_n, ov_gv_test_hits = verify_zero_skeleton_overlap(all_gv, all_test)

    all_tasks = all_discover + all_gv + all_test + ood_untrained
    unique_sk = len({t["skeleton"] for t in all_tasks})
    assert ov_gv_n == 0, f"DISCOVER vs GATE_VAL overlap: {ov_gv_hits}"
    assert ov_test_n == 0, f"DISCOVER vs TEST overlap: {ov_test_hits}"
    assert ov_ood_n == 0, f"DISCOVER vs OOD overlap: {ov_ood_hits}"
    assert ov_gv_test_n == 0, f"GATE_VAL vs TEST overlap: {ov_gv_test_hits}"
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V9: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 126 V8 tasks!
    v8_raw_cycles = {**RAW_V8_CYCLES_1_TO_3, **RAW_V8_CYCLES_4_TO_5}
    v8_skeletons = {
        normalize_rust_skeleton(t["buggy"])
        for c in v8_raw_cycles.values()
        for sp in ("discover", "gate_val", "test")
        for t in c[sp]
    } | {normalize_rust_skeleton(t["buggy"]) for t in RAW_V8_OOD_UNTRAINED}
    v9_vs_v8_hits = [t["id"] for t in all_tasks if t["skeleton"] in v8_skeletons]
    assert len(v9_vs_v8_hits) == 0, f"V9 vs V8 skeleton overlap: {v9_vs_v8_hits}"

    kl_calib = load_verified_v9_kl_calib(tmpdir)

    return {
        "cycles": cycles,
        "all_discover": all_discover,
        "all_gate_val": all_gv,
        "all_test": all_test,
        "ood_untrained": ood_untrained,
        "kl_rust_calib": kl_calib,
        "skeleton_checks": {
            "discover_vs_gate_val": ov_gv_n,
            "discover_vs_held_out_test": ov_test_n,
            "discover_vs_ood_untrained": ov_ood_n,
            "gate_val_vs_held_out_test": ov_gv_test_n,
            "v9_vs_v8_overlap": len(v9_vs_v8_hits),
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v9_benchmark(Path(td))
        print("V9 VIRGIN 5-CYCLE BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        for c in (1, 2, 3, 4, 5):
            print(
                f"  Cycle {c}: discover={len(b['cycles'][c]['discover'])} "
                f"gate_val={len(b['cycles'][c]['gate_val'])} test={len(b['cycles'][c]['test'])}"
            )
        print(f"  OOD_UNTRAINED: {len(b['ood_untrained'])}")
