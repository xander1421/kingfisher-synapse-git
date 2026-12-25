"""Unified Virgin 134-Task 5-Cycle + Zero-Shot 2-Bug Compositional Benchmark (`rsi_tasks_v11.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v11_cycles123.py`, 12 families)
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
  2. `134 / 134` pairwise-unique normalized AST skeletons within V11.
  3. `0 / 134` normalized AST skeleton overlap against ALL `386` tasks in `V8 + V9 + V10`!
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
from rsi_tasks_v11_cycles123 import RAW_V11_CYCLES_1_TO_3

RAW_V11_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Iterators, Option, Cow & Boxed Slices (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: iter_copied_collect ---
            {
                "id": "v11_c4_f13_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn select_in_range(xs: &[i32], lo: i32, hi: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x >= lo && **x <= hi).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(select_in_range(&[1, 4, 7, 10], 3, 8), vec![4, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn select_in_range(xs: &[i32], lo: i32, hi: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x >= lo && **x <= hi).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(select_in_range(&[1, 4, 7, 10], 3, 8), vec![4, 7]); }\n"
                ),
            },
            {
                "id": "v11_c4_f13_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct SignalBuf { samples: Vec<u16>, mask: u16 }\n"
                    "impl SignalBuf {\n"
                    "    fn matching(&self) -> Vec<u16> {\n"
                    "        self.samples.iter().filter(|s| (**s & self.mask) != 0).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = SignalBuf { samples: vec![1, 2, 4, 5], mask: 1 }; assert_eq!(b.matching(), vec![1, 5]); }\n"
                ),
                "_oracle_gold": (
                    "struct SignalBuf { samples: Vec<u16>, mask: u16 }\n"
                    "impl SignalBuf {\n"
                    "    fn matching(&self) -> Vec<u16> {\n"
                    "        self.samples.iter().filter(|s| (**s & self.mask) != 0).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = SignalBuf { samples: vec![1, 2, 4, 5], mask: 1 }; assert_eq!(b.matching(), vec![1, 5]); }\n"
                ),
            },
            {
                "id": "v11_c4_f13_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn rev_positives(xs: &[i32], cap: usize) -> Vec<i32> {\n"
                    "    xs.iter().rev().filter(|v| **v > 0).take(cap).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(rev_positives(&[-1, 2, -3, 5, 8], 2), vec![8, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn rev_positives(xs: &[i32], cap: usize) -> Vec<i32> {\n"
                    "    xs.iter().rev().filter(|v| **v > 0).take(cap).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(rev_positives(&[-1, 2, -3, 5, 8], 2), vec![8, 5]); }\n"
                ),
            },
            # --- Family 4.2: option_as_mut_modify ---
            {
                "id": "v11_c4_f14_opt_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn push_if_present(opt: &mut Option<Vec<i32>>, val: i32) {\n"
                    "    if opt.is_some() { opt.unwrap().push(val); }\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1]); push_if_present(&mut o, 7); assert_eq!(o, Some(vec![1, 7])); }\n"
                ),
                "_oracle_gold": (
                    "fn push_if_present(opt: &mut Option<Vec<i32>>, val: i32) {\n"
                    "    if opt.is_some() { opt.as_mut().unwrap().push(val); }\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1]); push_if_present(&mut o, 7); assert_eq!(o, Some(vec![1, 7])); }\n"
                ),
            },
            {
                "id": "v11_c4_f14_opt_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Draft { body: Option<String>, suffix: char, closed: bool }\n"
                    "impl Draft {\n"
                    "    fn close(&mut self) {\n"
                    "        if !self.closed && self.body.is_some() { self.body.unwrap().push(self.suffix); self.closed = true; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Draft { body: Some(String::from(\"ok\")), suffix: '.', closed: false }; d.close(); assert!(d.closed); assert_eq!(d.body.as_deref(), Some(\"ok.\")); }\n"
                ),
                "_oracle_gold": (
                    "struct Draft { body: Option<String>, suffix: char, closed: bool }\n"
                    "impl Draft {\n"
                    "    fn close(&mut self) {\n"
                    "        if !self.closed && self.body.is_some() { self.body.as_mut().unwrap().push(self.suffix); self.closed = true; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Draft { body: Some(String::from(\"ok\")), suffix: '.', closed: false }; d.close(); assert!(d.closed); assert_eq!(d.body.as_deref(), Some(\"ok.\")); }\n"
                ),
            },
            {
                "id": "v11_c4_f14_opt_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn clear_opt_str(slot: &mut Option<String>, keep: bool) -> bool {\n"
                    "    if !keep && slot.is_some() { slot.unwrap().clear(); return true; }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"tmp\")); assert!(clear_opt_str(&mut s, false)); assert_eq!(s.as_deref(), Some(\"\")); }\n"
                ),
                "_oracle_gold": (
                    "fn clear_opt_str(slot: &mut Option<String>, keep: bool) -> bool {\n"
                    "    if !keep && slot.is_some() { slot.as_mut().unwrap().clear(); return true; }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"tmp\")); assert!(clear_opt_str(&mut s, false)); assert_eq!(s.as_deref(), Some(\"\")); }\n"
                ),
            },
            # --- Family 4.3: cow_to_mut_write ---
            {
                "id": "v11_c4_f15_cow_d1",
                "family": "cow_to_mut_write",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn append_ext<'a>(mut name: Cow<'a, str>, ext: &str) -> Cow<'a, str> {\n"
                    "    if !name.ends_with(ext) { name.push_str(ext); }\n"
                    "    name\n"
                    "}\n"
                    "fn main() { assert_eq!(append_ext(Cow::Borrowed(\"mod\"), \".rs\"), \"mod.rs\"); assert_eq!(append_ext(Cow::Borrowed(\"a.rs\"), \".rs\"), \"a.rs\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn append_ext<'a>(mut name: Cow<'a, str>, ext: &str) -> Cow<'a, str> {\n"
                    "    if !name.ends_with(ext) { name.to_mut().push_str(ext); }\n"
                    "    name\n"
                    "}\n"
                    "fn main() { assert_eq!(append_ext(Cow::Borrowed(\"mod\"), \".rs\"), \"mod.rs\"); assert_eq!(append_ext(Cow::Borrowed(\"a.rs\"), \".rs\"), \"a.rs\"); }\n"
                ),
            },
            {
                "id": "v11_c4_f15_cow_d2",
                "family": "cow_to_mut_write",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct PathBufCow<'a> { seg: Cow<'a, str>, delim: char }\n"
                    "impl<'a> PathBufCow<'a> {\n"
                    "    fn join_part(&mut self, part: &str) {\n"
                    "        self.seg.push(self.delim);\n"
                    "        self.seg.to_mut().push_str(part);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PathBufCow { seg: Cow::Borrowed(\"bin\"), delim: '/' }; p.join_part(\"app\"); assert_eq!(p.seg, \"bin/app\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct PathBufCow<'a> { seg: Cow<'a, str>, delim: char }\n"
                    "impl<'a> PathBufCow<'a> {\n"
                    "    fn join_part(&mut self, part: &str) {\n"
                    "        self.seg.to_mut().push(self.delim);\n"
                    "        self.seg.to_mut().push_str(part);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PathBufCow { seg: Cow::Borrowed(\"bin\"), delim: '/' }; p.join_part(\"app\"); assert_eq!(p.seg, \"bin/app\"); }\n"
                ),
            },
            {
                "id": "v11_c4_f15_cow_d3",
                "family": "cow_to_mut_write",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn pad_slice<'a>(mut xs: Cow<'a, [u8]>, min_len: usize, fill: u8) -> Cow<'a, [u8]> {\n"
                    "    while xs.len() < min_len { xs.push(fill); }\n"
                    "    xs\n"
                    "}\n"
                    "fn main() { assert_eq!(&*pad_slice(Cow::Borrowed(&[1, 2]), 4, 0), &[1, 2, 0, 0]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn pad_slice<'a>(mut xs: Cow<'a, [u8]>, min_len: usize, fill: u8) -> Cow<'a, [u8]> {\n"
                    "    while xs.len() < min_len { xs.to_mut().push(fill); }\n"
                    "    xs\n"
                    "}\n"
                    "fn main() { assert_eq!(&*pad_slice(Cow::Borrowed(&[1, 2]), 4, 0), &[1, 2, 0, 0]); }\n"
                ),
            },
            # --- Family 4.4: vec_into_boxed_slice ---
            {
                "id": "v11_c4_f16_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn freeze_squares(n: i32) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = (1..=n).map(|x| x * x).collect();\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*freeze_squares(3), &[1, 4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn freeze_squares(n: i32) -> Box<[i32]> {\n"
                    "    let v: Vec<i32> = (1..=n).map(|x| x * x).collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*freeze_squares(3), &[1, 4, 9]); }\n"
                ),
            },
            {
                "id": "v11_c4_f16_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct PacketBuilder { buf: Vec<u8>, version: u8 }\n"
                    "impl PacketBuilder {\n"
                    "    fn seal(mut self) -> Box<[u8]> {\n"
                    "        self.buf.push(self.version);\n"
                    "        Box::new(self.buf)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PacketBuilder { buf: vec![10, 20], version: 3 }; assert_eq!(&*p.seal(), &[10, 20, 3]); }\n"
                ),
                "_oracle_gold": (
                    "struct PacketBuilder { buf: Vec<u8>, version: u8 }\n"
                    "impl PacketBuilder {\n"
                    "    fn seal(mut self) -> Box<[u8]> {\n"
                    "        self.buf.push(self.version);\n"
                    "        self.buf.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PacketBuilder { buf: vec![10, 20], version: 3 }; assert_eq!(&*p.seal(), &[10, 20, 3]); }\n"
                ),
            },
            {
                "id": "v11_c4_f16_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn compact_nonzero(xs: &[i32]) -> Box<[i32]> {\n"
                    "    let out: Vec<i32> = xs.iter().copied().filter(|&x| x != 0).collect();\n"
                    "    Box::new(out)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*compact_nonzero(&[0, 5, 0, 8]), &[5, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn compact_nonzero(xs: &[i32]) -> Box<[i32]> {\n"
                    "    let out: Vec<i32> = xs.iter().copied().filter(|&x| x != 0).collect();\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*compact_nonzero(&[0, 5, 0, 8]), &[5, 8]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v11_c4_f13_iter_copied_gv",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn filter_div(xs: &[i32], d: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x % d == 0).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(filter_div(&[2, 6, 7, 12], 6), vec![6, 12]); }\n"
                ),
                "_oracle_gold": (
                    "fn filter_div(xs: &[i32], d: i32) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x % d == 0).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(filter_div(&[2, 6, 7, 12], 6), vec![6, 12]); }\n"
                ),
            },
            {
                "id": "v11_c4_f14_opt_mut_gv",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct NoteSlot { text: Option<String>, mark: &'static str }\n"
                    "impl NoteSlot {\n"
                    "    fn stamp(&mut self) { if self.text.is_some() { self.text.unwrap().push_str(self.mark); } }\n"
                    "}\n"
                    "fn main() { let mut n = NoteSlot { text: Some(String::from(\"v\")), mark: \"11\" }; n.stamp(); assert_eq!(n.text.as_deref(), Some(\"v11\")); }\n"
                ),
                "_oracle_gold": (
                    "struct NoteSlot { text: Option<String>, mark: &'static str }\n"
                    "impl NoteSlot {\n"
                    "    fn stamp(&mut self) { if self.text.is_some() { self.text.as_mut().unwrap().push_str(self.mark); } }\n"
                    "}\n"
                    "fn main() { let mut n = NoteSlot { text: Some(String::from(\"v\")), mark: \"11\" }; n.stamp(); assert_eq!(n.text.as_deref(), Some(\"v11\")); }\n"
                ),
            },
            {
                "id": "v11_c4_f15_cow_gv",
                "family": "cow_to_mut_write",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn ensure_slash<'a>(mut p: Cow<'a, str>) -> Cow<'a, str> {\n"
                    "    if !p.ends_with('/') { p.push('/'); }\n"
                    "    p\n"
                    "}\n"
                    "fn main() { assert_eq!(ensure_slash(Cow::Borrowed(\"etc\")), \"etc/\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn ensure_slash<'a>(mut p: Cow<'a, str>) -> Cow<'a, str> {\n"
                    "    if !p.ends_with('/') { p.to_mut().push('/'); }\n"
                    "    p\n"
                    "}\n"
                    "fn main() { assert_eq!(ensure_slash(Cow::Borrowed(\"etc\")), \"etc/\"); }\n"
                ),
            },
            {
                "id": "v11_c4_f16_boxed_slice_gv",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn build_lut(vals: &[u32], bias: u32) -> Box<[u32]> {\n"
                    "    let v: Vec<u32> = vals.iter().map(|&x| x + bias).collect();\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*build_lut(&[1, 3], 5), &[6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn build_lut(vals: &[u32], bias: u32) -> Box<[u32]> {\n"
                    "    let v: Vec<u32> = vals.iter().map(|&x| x + bias).collect();\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*build_lut(&[1, 3], 5), &[6, 8]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v11_c4_f13_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod band_pass {\n"
                    "    pub struct Filter { raw: Vec<i32>, lo: i32, hi: i32 }\n"
                    "    impl Filter {\n"
                    "        pub fn new(raw: Vec<i32>, lo: i32, hi: i32) -> Self { Self { raw, lo, hi } }\n"
                    "        pub fn keep(&self) -> Vec<i32> { self.raw.iter().filter(|x| **x >= self.lo && **x <= self.hi).collect() }\n"
                    "        pub fn count(&self) -> usize { self.keep().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = band_pass::Filter::new(vec![1, 5, 9, 15], 4, 10); assert_eq!(f.keep(), vec![5, 9]); assert_eq!(f.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod band_pass {\n"
                    "    pub struct Filter { raw: Vec<i32>, lo: i32, hi: i32 }\n"
                    "    impl Filter {\n"
                    "        pub fn new(raw: Vec<i32>, lo: i32, hi: i32) -> Self { Self { raw, lo, hi } }\n"
                    "        pub fn keep(&self) -> Vec<i32> { self.raw.iter().filter(|x| **x >= self.lo && **x <= self.hi).copied().collect() }\n"
                    "        pub fn count(&self) -> usize { self.keep().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = band_pass::Filter::new(vec![1, 5, 9, 15], 4, 10); assert_eq!(f.keep(), vec![5, 9]); assert_eq!(f.count(), 2); }\n"
                ),
            },
            {
                "id": "v11_c4_f13_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Window { vals: Vec<u32>, k: usize }\n"
                    "impl Window {\n"
                    "    fn top_even(&self) -> Vec<u32> { self.vals.iter().filter(|v| **v % 2 == 0).take(self.k).collect() }\n"
                    "    fn sum_top(&self) -> u32 { self.top_even().into_iter().sum() }\n"
                    "}\n"
                    "fn main() { let w = Window { vals: vec![1, 4, 6, 8], k: 2 }; assert_eq!(w.sum_top(), 10); }\n"
                ),
                "_oracle_gold": (
                    "struct Window { vals: Vec<u32>, k: usize }\n"
                    "impl Window {\n"
                    "    fn top_even(&self) -> Vec<u32> { self.vals.iter().filter(|v| **v % 2 == 0).take(self.k).copied().collect() }\n"
                    "    fn sum_top(&self) -> u32 { self.top_even().into_iter().sum() }\n"
                    "}\n"
                    "fn main() { let w = Window { vals: vec![1, 4, 6, 8], k: 2 }; assert_eq!(w.sum_top(), 10); }\n"
                ),
            },
            {
                "id": "v11_c4_f14_opt_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod opt_acc {\n"
                    "    pub struct Bucket { items: Option<Vec<i32>>, cap: usize }\n"
                    "    impl Bucket {\n"
                    "        pub fn new(cap: usize) -> Self { Self { items: Some(Vec::new()), cap } }\n"
                    "        pub fn add(&mut self, x: i32) {\n"
                    "            if self.items.as_ref().map(|v| v.len()).unwrap_or(self.cap) < self.cap {\n"
                    "                self.items.unwrap().push(x);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn len(&self) -> usize { self.items.as_ref().map(|v| v.len()).unwrap_or(0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = opt_acc::Bucket::new(2); b.add(4); b.add(9); b.add(1); assert_eq!(b.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_acc {\n"
                    "    pub struct Bucket { items: Option<Vec<i32>>, cap: usize }\n"
                    "    impl Bucket {\n"
                    "        pub fn new(cap: usize) -> Self { Self { items: Some(Vec::new()), cap } }\n"
                    "        pub fn add(&mut self, x: i32) {\n"
                    "            if self.items.as_ref().map(|v| v.len()).unwrap_or(self.cap) < self.cap {\n"
                    "                self.items.as_mut().unwrap().push(x);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn len(&self) -> usize { self.items.as_ref().map(|v| v.len()).unwrap_or(0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = opt_acc::Bucket::new(2); b.add(4); b.add(9); b.add(1); assert_eq!(b.len(), 2); }\n"
                ),
            },
            {
                "id": "v11_c4_f14_opt_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Banner { msg: Option<String>, sep: &'static str }\n"
                    "impl Banner {\n"
                    "    fn attach(&mut self, part: &str) {\n"
                    "        if self.msg.is_some() {\n"
                    "            self.msg.unwrap().push_str(self.sep);\n"
                    "            self.msg.as_mut().unwrap().push_str(part);\n"
                    "        }\n"
                    "    }\n"
                    "    fn text(&self) -> Option<&str> { self.msg.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut b = Banner { msg: Some(String::from(\"hi\")), sep: \":\" }; b.attach(\"ok\"); assert_eq!(b.text(), Some(\"hi:ok\")); }\n"
                ),
                "_oracle_gold": (
                    "struct Banner { msg: Option<String>, sep: &'static str }\n"
                    "impl Banner {\n"
                    "    fn attach(&mut self, part: &str) {\n"
                    "        if self.msg.is_some() {\n"
                    "            self.msg.as_mut().unwrap().push_str(self.sep);\n"
                    "            self.msg.as_mut().unwrap().push_str(part);\n"
                    "        }\n"
                    "    }\n"
                    "    fn text(&self) -> Option<&str> { self.msg.as_deref() }\n"
                    "}\n"
                    "fn main() { let mut b = Banner { msg: Some(String::from(\"hi\")), sep: \":\" }; b.attach(\"ok\"); assert_eq!(b.text(), Some(\"hi:ok\")); }\n"
                ),
            },
            {
                "id": "v11_c4_f15_cow_t1",
                "family": "cow_to_mut_write",
                "buggy": (
                    "mod uri_cow {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct Endpoint<'a> { raw: Cow<'a, str>, port: &'static str }\n"
                    "    impl<'a> Endpoint<'a> {\n"
                    "        pub fn new(raw: &'a str, port: &'static str) -> Self { Self { raw: Cow::Borrowed(raw), port } }\n"
                    "        pub fn ensure_port(&mut self) {\n"
                    "            if !self.raw.contains(':') { self.raw.push_str(self.port); }\n"
                    "        }\n"
                    "        pub fn as_str(&self) -> &str { &self.raw }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut e = uri_cow::Endpoint::new(\"host\", \":8080\"); e.ensure_port(); assert_eq!(e.as_str(), \"host:8080\"); }\n"
                ),
                "_oracle_gold": (
                    "mod uri_cow {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct Endpoint<'a> { raw: Cow<'a, str>, port: &'static str }\n"
                    "    impl<'a> Endpoint<'a> {\n"
                    "        pub fn new(raw: &'a str, port: &'static str) -> Self { Self { raw: Cow::Borrowed(raw), port } }\n"
                    "        pub fn ensure_port(&mut self) {\n"
                    "            if !self.raw.contains(':') { self.raw.to_mut().push_str(self.port); }\n"
                    "        }\n"
                    "        pub fn as_str(&self) -> &str { &self.raw }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut e = uri_cow::Endpoint::new(\"host\", \":8080\"); e.ensure_port(); assert_eq!(e.as_str(), \"host:8080\"); }\n"
                ),
            },
            {
                "id": "v11_c4_f15_cow_t2",
                "family": "cow_to_mut_write",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct ByteFrame<'a> { bytes: Cow<'a, [u8]>, trailer: u8 }\n"
                    "impl<'a> ByteFrame<'a> {\n"
                    "    fn finalize(&mut self) {\n"
                    "        if self.bytes.last().copied() != Some(self.trailer) { self.bytes.push(self.trailer); }\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.bytes.len() }\n"
                    "}\n"
                    "fn main() { let mut f = ByteFrame { bytes: Cow::Borrowed(&[3, 4]), trailer: 9 }; f.finalize(); assert_eq!(f.len(), 3); assert_eq!(&*f.bytes, &[3, 4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct ByteFrame<'a> { bytes: Cow<'a, [u8]>, trailer: u8 }\n"
                    "impl<'a> ByteFrame<'a> {\n"
                    "    fn finalize(&mut self) {\n"
                    "        if self.bytes.last().copied() != Some(self.trailer) { self.bytes.to_mut().push(self.trailer); }\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.bytes.len() }\n"
                    "}\n"
                    "fn main() { let mut f = ByteFrame { bytes: Cow::Borrowed(&[3, 4]), trailer: 9 }; f.finalize(); assert_eq!(f.len(), 3); assert_eq!(&*f.bytes, &[3, 4, 9]); }\n"
                ),
            },
            {
                "id": "v11_c4_f16_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod dense_arr {\n"
                    "    pub struct Builder { vals: Vec<i32>, scale: i32 }\n"
                    "    impl Builder {\n"
                    "        pub fn new(scale: i32) -> Self { Self { vals: Vec::new(), scale } }\n"
                    "        pub fn push(&mut self, x: i32) { self.vals.push(x * self.scale); }\n"
                    "        pub fn build(self) -> Box<[i32]> { Box::new(self.vals) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = dense_arr::Builder::new(3); b.push(2); b.push(5); assert_eq!(&*b.build(), &[6, 15]); }\n"
                ),
                "_oracle_gold": (
                    "mod dense_arr {\n"
                    "    pub struct Builder { vals: Vec<i32>, scale: i32 }\n"
                    "    impl Builder {\n"
                    "        pub fn new(scale: i32) -> Self { Self { vals: Vec::new(), scale } }\n"
                    "        pub fn push(&mut self, x: i32) { self.vals.push(x * self.scale); }\n"
                    "        pub fn build(self) -> Box<[i32]> { self.vals.into_boxed_slice() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = dense_arr::Builder::new(3); b.push(2); b.push(5); assert_eq!(&*b.build(), &[6, 15]); }\n"
                ),
            },
            {
                "id": "v11_c4_f16_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct Snapshot { items: Vec<u16>, tag: u16, rev: bool }\n"
                    "impl Snapshot {\n"
                    "    fn push_pair(&mut self, a: u16, b: u16) { self.items.push(a); self.items.push(b); }\n"
                    "    fn freeze(mut self) -> Box<[u16]> {\n"
                    "        if self.rev { self.items.reverse(); }\n"
                    "        self.items.push(self.tag);\n"
                    "        Box::new(self.items)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Snapshot { items: vec![1], tag: 9, rev: true }; s.push_pair(2, 3); assert_eq!(&*s.freeze(), &[3, 2, 1, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct Snapshot { items: Vec<u16>, tag: u16, rev: bool }\n"
                    "impl Snapshot {\n"
                    "    fn push_pair(&mut self, a: u16, b: u16) { self.items.push(a); self.items.push(b); }\n"
                    "    fn freeze(mut self) -> Box<[u16]> {\n"
                    "        if self.rev { self.items.reverse(); }\n"
                    "        self.items.push(self.tag);\n"
                    "        self.items.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Snapshot { items: vec![1], tag: 9, rev: true }; s.push_pair(2, 3); assert_eq!(&*s.freeze(), &[3, 2, 1, 9]); }\n"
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
                "id": "v11_c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn cached_cube(cell: &OnceLock<i32>, x: i32) -> i32 {\n"
                    "    *cell = x * x * x;\n"
                    "    *cell.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(cached_cube(&c, 3), 27); assert_eq!(cached_cube(&c, 9), 27); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn cached_cube(cell: &OnceLock<i32>, x: i32) -> i32 {\n"
                    "    *cell.get_or_init(|| x * x * x)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(cached_cube(&c, 3), 27); assert_eq!(cached_cube(&c, 9), 27); }\n"
                ),
            },
            {
                "id": "v11_c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyKey { key: OnceLock<u32>, seed: u32 }\n"
                    "impl LazyKey {\n"
                    "    fn value(&self, salt: u32) -> u32 {\n"
                    "        *self.key = self.seed ^ salt;\n"
                    "        *self.key.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let k = LazyKey { key: OnceLock::new(), seed: 10 }; assert_eq!(k.value(3), 9); assert_eq!(k.value(99), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyKey { key: OnceLock<u32>, seed: u32 }\n"
                    "impl LazyKey {\n"
                    "    fn value(&self, salt: u32) -> u32 {\n"
                    "        *self.key.get_or_init(|| self.seed ^ salt)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let k = LazyKey { key: OnceLock::new(), seed: 10 }; assert_eq!(k.value(3), 9); assert_eq!(k.value(99), 9); }\n"
                ),
            },
            {
                "id": "v11_c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_len(slot: &OnceLock<usize>, s: &str) -> usize {\n"
                    "    *slot = s.len() + 1;\n"
                    "    *slot.get().unwrap()\n"
                    "}\n"
                    "fn main() { let l = OnceLock::new(); assert_eq!(latch_len(&l, \"rust\"), 5); assert_eq!(latch_len(&l, \"longer_text\"), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_len(slot: &OnceLock<usize>, s: &str) -> usize {\n"
                    "    *slot.get_or_init(|| s.len() + 1)\n"
                    "}\n"
                    "fn main() { let l = OnceLock::new(); assert_eq!(latch_len(&l, \"rust\"), 5); assert_eq!(latch_len(&l, \"longer_text\"), 5); }\n"
                ),
            },
            # --- Family 5.2: f64_total_cmp_sort ---
            {
                "id": "v11_c5_f18_f64_sort_d1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn rank_temps(mut vals: Vec<f64>, limit: usize) -> Vec<f64> {\n"
                    "    vals.sort();\n"
                    "    vals.truncate(limit);\n"
                    "    vals\n"
                    "}\n"
                    "fn main() { assert_eq!(rank_temps(vec![3.5, -1.0, 2.0], 2), vec![-1.0, 2.0]); }\n"
                ),
                "_oracle_gold": (
                    "fn rank_temps(mut vals: Vec<f64>, limit: usize) -> Vec<f64> {\n"
                    "    vals.sort_by(f64::total_cmp);\n"
                    "    vals.truncate(limit);\n"
                    "    vals\n"
                    "}\n"
                    "fn main() { assert_eq!(rank_temps(vec![3.5, -1.0, 2.0], 2), vec![-1.0, 2.0]); }\n"
                ),
            },
            {
                "id": "v11_c5_f18_f64_sort_d2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct LatencyLog { ms: Vec<f64>, scale: f64 }\n"
                    "impl LatencyLog {\n"
                    "    fn min_scaled(&mut self) -> f64 {\n"
                    "        self.ms.sort();\n"
                    "        self.ms[0] * self.scale\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = LatencyLog { ms: vec![9.0, 1.5, 4.0], scale: 2.0 }; assert_eq!(l.min_scaled(), 3.0); }\n"
                ),
                "_oracle_gold": (
                    "struct LatencyLog { ms: Vec<f64>, scale: f64 }\n"
                    "impl LatencyLog {\n"
                    "    fn min_scaled(&mut self) -> f64 {\n"
                    "        self.ms.sort_by(f64::total_cmp);\n"
                    "        self.ms[0] * self.scale\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = LatencyLog { ms: vec![9.0, 1.5, 4.0], scale: 2.0 }; assert_eq!(l.min_scaled(), 3.0); }\n"
                ),
            },
            {
                "id": "v11_c5_f18_f64_sort_d3",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn median_three(mut a: [f64; 3]) -> f64 {\n"
                    "    a.sort();\n"
                    "    a[1]\n"
                    "}\n"
                    "fn main() { assert_eq!(median_three([7.5, 1.25, 4.5]), 4.5); }\n"
                ),
                "_oracle_gold": (
                    "fn median_three(mut a: [f64; 3]) -> f64 {\n"
                    "    a.sort_by(f64::total_cmp);\n"
                    "    a[1]\n"
                    "}\n"
                    "fn main() { assert_eq!(median_three([7.5, 1.25, 4.5]), 4.5); }\n"
                ),
            },
            # --- Family 5.3: arc_clone_thread_move ---
            {
                "id": "v11_c5_f19_arc_thread_d1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn both_sum(nums: Arc<Vec<i32>>) -> i32 {\n"
                    "    let h = thread::spawn(move || nums.iter().sum::<i32>());\n"
                    "    let local: i32 = nums.len() as i32;\n"
                    "    h.join().unwrap() + local\n"
                    "}\n"
                    "fn main() { assert_eq!(both_sum(Arc::new(vec![4, 6, 8])), 21); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn both_sum(nums: Arc<Vec<i32>>) -> i32 {\n"
                    "    let nums_bg = Arc::clone(&nums);\n"
                    "    let h = thread::spawn(move || nums_bg.iter().sum::<i32>());\n"
                    "    let local: i32 = nums.len() as i32;\n"
                    "    h.join().unwrap() + local\n"
                    "}\n"
                    "fn main() { assert_eq!(both_sum(Arc::new(vec![4, 6, 8])), 21); }\n"
                ),
            },
            {
                "id": "v11_c5_f19_arc_thread_d2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct TextJob { txt: Arc<String>, pad: usize }\n"
                    "impl TextJob {\n"
                    "    fn run(self) -> usize {\n"
                    "        let t = thread::spawn(move || self.txt.len());\n"
                    "        let extra = self.txt.bytes().filter(|&b| b == b'a').count();\n"
                    "        t.join().unwrap() + extra + self.pad\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = TextJob { txt: Arc::new(String::from(\"abac\")), pad: 2 }; assert_eq!(j.run(), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct TextJob { txt: Arc<String>, pad: usize }\n"
                    "impl TextJob {\n"
                    "    fn run(self) -> usize {\n"
                    "        let bg = Arc::clone(&self.txt);\n"
                    "        let t = thread::spawn(move || bg.len());\n"
                    "        let extra = self.txt.bytes().filter(|&b| b == b'a').count();\n"
                    "        t.join().unwrap() + extra + self.pad\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = TextJob { txt: Arc::new(String::from(\"abac\")), pad: 2 }; assert_eq!(j.run(), 8); }\n"
                ),
            },
            {
                "id": "v11_c5_f19_arc_thread_d3",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn two_workers(data: Arc<Vec<u32>>) -> u32 {\n"
                    "    let a = thread::spawn(move || data.first().copied().unwrap_or(0));\n"
                    "    let b = thread::spawn(move || data.last().copied().unwrap_or(0));\n"
                    "    a.join().unwrap() + b.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(two_workers(Arc::new(vec![5, 9, 12])), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn two_workers(data: Arc<Vec<u32>>) -> u32 {\n"
                    "    let d1 = Arc::clone(&data);\n"
                    "    let a = thread::spawn(move || d1.first().copied().unwrap_or(0));\n"
                    "    let b = thread::spawn(move || data.last().copied().unwrap_or(0));\n"
                    "    a.join().unwrap() + b.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(two_workers(Arc::new(vec![5, 9, 12])), 17); }\n"
                ),
            },
            # --- Family 5.4: option_as_deref_str ---
            {
                "id": "v11_c5_f20_as_deref_d1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn first_tag(opt: &Option<String>) -> Option<&str> {\n"
                    "    opt.as_ref().map(|s| s)\n"
                    "}\n"
                    "fn main() { let t = Some(String::from(\"fast\")); assert_eq!(first_tag(&t), Some(\"fast\")); }\n"
                ),
                "_oracle_gold": (
                    "fn first_tag(opt: &Option<String>) -> Option<&str> {\n"
                    "    opt.as_deref()\n"
                    "}\n"
                    "fn main() { let t = Some(String::from(\"fast\")); assert_eq!(first_tag(&t), Some(\"fast\")); }\n"
                ),
            },
            {
                "id": "v11_c5_f20_as_deref_d2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct Profile { alias: Option<String>, id: u16 }\n"
                    "impl Profile {\n"
                    "    fn label(&self) -> &str {\n"
                    "        self.alias.as_ref().unwrap_or(\"anon\")\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Profile { alias: Some(String::from(\"neo\")), id: 7 }; assert_eq!(p.label(), \"neo\"); assert_eq!(p.id, 7); }\n"
                ),
                "_oracle_gold": (
                    "struct Profile { alias: Option<String>, id: u16 }\n"
                    "impl Profile {\n"
                    "    fn label(&self) -> &str {\n"
                    "        self.alias.as_deref().unwrap_or(\"anon\")\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Profile { alias: Some(String::from(\"neo\")), id: 7 }; assert_eq!(p.label(), \"neo\"); assert_eq!(p.id, 7); }\n"
                ),
            },
            {
                "id": "v11_c5_f20_as_deref_d3",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn match_role(role: &Option<String>) -> i32 {\n"
                    "    match role.as_ref() { Some(\"admin\") => 10, Some(_) => 1, None => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(match_role(&Some(String::from(\"admin\"))), 10); assert_eq!(match_role(&None), 0); }\n"
                ),
                "_oracle_gold": (
                    "fn match_role(role: &Option<String>) -> i32 {\n"
                    "    match role.as_deref() { Some(\"admin\") => 10, Some(_) => 1, None => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(match_role(&Some(String::from(\"admin\"))), 10); assert_eq!(match_role(&None), 0); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v11_c5_f17_oncelock_gv",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct BatchLatch { sum: OnceLock<i32>, scale: i32 }\n"
                    "impl BatchLatch {\n"
                    "    fn first_total(&self, xs: &[i32]) -> i32 {\n"
                    "        *self.sum = xs.iter().sum::<i32>() * self.scale;\n"
                    "        *self.sum.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = BatchLatch { sum: OnceLock::new(), scale: 2 }; assert_eq!(b.first_total(&[3, 4]), 14); assert_eq!(b.first_total(&[99]), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct BatchLatch { sum: OnceLock<i32>, scale: i32 }\n"
                    "impl BatchLatch {\n"
                    "    fn first_total(&self, xs: &[i32]) -> i32 {\n"
                    "        *self.sum.get_or_init(|| xs.iter().sum::<i32>() * self.scale)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = BatchLatch { sum: OnceLock::new(), scale: 2 }; assert_eq!(b.first_total(&[3, 4]), 14); assert_eq!(b.first_total(&[99]), 14); }\n"
                ),
            },
            {
                "id": "v11_c5_f18_f64_sort_gv",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn range_span(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort();\n"
                    "    xs[xs.len() - 1] - xs[0]\n"
                    "}\n"
                    "fn main() { assert_eq!(range_span(vec![2.5, 8.25, 1.25]), 7.0); }\n"
                ),
                "_oracle_gold": (
                    "fn range_span(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    xs[xs.len() - 1] - xs[0]\n"
                    "}\n"
                    "fn main() { assert_eq!(range_span(vec![2.5, 8.25, 1.25]), 7.0); }\n"
                ),
            },
            {
                "id": "v11_c5_f19_arc_thread_gv",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn fork_len(v: Arc<Vec<i32>>) -> usize {\n"
                    "    let h = thread::spawn(move || v.len());\n"
                    "    h.join().unwrap() + v.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(fork_len(Arc::new(vec![1, 2, 3])), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn fork_len(v: Arc<Vec<i32>>) -> usize {\n"
                    "    let v2 = Arc::clone(&v);\n"
                    "    let h = thread::spawn(move || v2.len());\n"
                    "    h.join().unwrap() + v.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(fork_len(Arc::new(vec![1, 2, 3])), 6); }\n"
                ),
            },
            {
                "id": "v11_c5_f20_as_deref_gv",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct Title { name: Option<String>, fallback: &'static str }\n"
                    "impl Title {\n"
                    "    fn display(&self) -> &str { self.name.as_ref().unwrap_or(self.fallback) }\n"
                    "}\n"
                    "fn main() { let t = Title { name: Some(String::from(\"core\")), fallback: \"none\" }; assert_eq!(t.display(), \"core\"); }\n"
                ),
                "_oracle_gold": (
                    "struct Title { name: Option<String>, fallback: &'static str }\n"
                    "impl Title {\n"
                    "    fn display(&self) -> &str { self.name.as_deref().unwrap_or(self.fallback) }\n"
                    "}\n"
                    "fn main() { let t = Title { name: Some(String::from(\"core\")), fallback: \"none\" }; assert_eq!(t.display(), \"core\"); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v11_c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod lazy_cfg {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct Seeded { slot: OnceLock<u64>, base: u64 }\n"
                    "    impl Seeded {\n"
                    "        pub fn new(base: u64) -> Self { Self { slot: OnceLock::new(), base } }\n"
                    "        pub fn resolve(&self, x: u64) -> u64 {\n"
                    "            *self.slot = self.base + x * 2;\n"
                    "            *self.slot.get().unwrap()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = lazy_cfg::Seeded::new(5); assert_eq!(s.resolve(4), 13); assert_eq!(s.resolve(99), 13); }\n"
                ),
                "_oracle_gold": (
                    "mod lazy_cfg {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct Seeded { slot: OnceLock<u64>, base: u64 }\n"
                    "    impl Seeded {\n"
                    "        pub fn new(base: u64) -> Self { Self { slot: OnceLock::new(), base } }\n"
                    "        pub fn resolve(&self, x: u64) -> u64 {\n"
                    "            *self.slot.get_or_init(|| self.base + x * 2)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = lazy_cfg::Seeded::new(5); assert_eq!(s.resolve(4), 13); assert_eq!(s.resolve(99), 13); }\n"
                ),
            },
            {
                "id": "v11_c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct TagCache { cached: OnceLock<String>, prefix: &'static str }\n"
                    "impl TagCache {\n"
                    "    fn init_tag(&self, v: &str) -> &str {\n"
                    "        *self.cached = format!(\"{}{}\", self.prefix, v);\n"
                    "        self.cached.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = TagCache { cached: OnceLock::new(), prefix: \"k_\" }; assert_eq!(c.init_tag(\"a\"), \"k_a\"); assert_eq!(c.init_tag(\"b\"), \"k_a\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct TagCache { cached: OnceLock<String>, prefix: &'static str }\n"
                    "impl TagCache {\n"
                    "    fn init_tag(&self, v: &str) -> &str {\n"
                    "        self.cached.get_or_init(|| format!(\"{}{}\", self.prefix, v))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = TagCache { cached: OnceLock::new(), prefix: \"k_\" }; assert_eq!(c.init_tag(\"a\"), \"k_a\"); assert_eq!(c.init_tag(\"b\"), \"k_a\"); }\n"
                ),
            },
            {
                "id": "v11_c5_f18_f64_sort_t1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "mod stat_ord {\n"
                    "    pub struct Series { pts: Vec<f64> }\n"
                    "    impl Series {\n"
                    "        pub fn new(pts: Vec<f64>) -> Self { Self { pts } }\n"
                    "        pub fn sorted_min(&mut self) -> f64 {\n"
                    "            self.pts.sort();\n"
                    "            self.pts[0]\n"
                    "        }\n"
                    "        pub fn sorted_max(&mut self) -> f64 {\n"
                    "            self.pts.sort_by(f64::total_cmp);\n"
                    "            *self.pts.last().unwrap()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = stat_ord::Series::new(vec![5.5, -2.0, 3.25]); assert_eq!(s.sorted_min(), -2.0); assert_eq!(s.sorted_max(), 5.5); }\n"
                ),
                "_oracle_gold": (
                    "mod stat_ord {\n"
                    "    pub struct Series { pts: Vec<f64> }\n"
                    "    impl Series {\n"
                    "        pub fn new(pts: Vec<f64>) -> Self { Self { pts } }\n"
                    "        pub fn sorted_min(&mut self) -> f64 {\n"
                    "            self.pts.sort_by(f64::total_cmp);\n"
                    "            self.pts[0]\n"
                    "        }\n"
                    "        pub fn sorted_max(&mut self) -> f64 {\n"
                    "            self.pts.sort_by(f64::total_cmp);\n"
                    "            *self.pts.last().unwrap()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = stat_ord::Series::new(vec![5.5, -2.0, 3.25]); assert_eq!(s.sorted_min(), -2.0); assert_eq!(s.sorted_max(), 5.5); }\n"
                ),
            },
            {
                "id": "v11_c5_f18_f64_sort_t2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct Scores { vals: Vec<f64>, k: usize }\n"
                    "impl Scores {\n"
                    "    fn kth(&mut self) -> f64 {\n"
                    "        self.vals.sort();\n"
                    "        self.vals[self.k]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Scores { vals: vec![9.5, 2.5, 6.0, 1.0], k: 2 }; assert_eq!(s.kth(), 6.0); }\n"
                ),
                "_oracle_gold": (
                    "struct Scores { vals: Vec<f64>, k: usize }\n"
                    "impl Scores {\n"
                    "    fn kth(&mut self) -> f64 {\n"
                    "        self.vals.sort_by(f64::total_cmp);\n"
                    "        self.vals[self.k]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Scores { vals: vec![9.5, 2.5, 6.0, 1.0], k: 2 }; assert_eq!(s.kth(), 6.0); }\n"
                ),
            },
            {
                "id": "v11_c5_f19_arc_thread_t1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "mod fan_out {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Runner { data: Arc<Vec<i32>>, bias: i32 }\n"
                    "    impl Runner {\n"
                    "        pub fn new(v: Vec<i32>, bias: i32) -> Self { Self { data: Arc::new(v), bias } }\n"
                    "        pub fn run(self) -> i32 {\n"
                    "            let h = thread::spawn(move || self.data.iter().sum::<i32>());\n"
                    "            let m = self.data.iter().copied().max().unwrap_or(0);\n"
                    "            h.join().unwrap() + m + self.bias\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = fan_out::Runner::new(vec![2, 5, 3], 1); assert_eq!(r.run(), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod fan_out {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Runner { data: Arc<Vec<i32>>, bias: i32 }\n"
                    "    impl Runner {\n"
                    "        pub fn new(v: Vec<i32>, bias: i32) -> Self { Self { data: Arc::new(v), bias } }\n"
                    "        pub fn run(self) -> i32 {\n"
                    "            let d = Arc::clone(&self.data);\n"
                    "            let h = thread::spawn(move || d.iter().sum::<i32>());\n"
                    "            let m = self.data.iter().copied().max().unwrap_or(0);\n"
                    "            h.join().unwrap() + m + self.bias\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = fan_out::Runner::new(vec![2, 5, 3], 1); assert_eq!(r.run(), 16); }\n"
                ),
            },
            {
                "id": "v11_c5_f19_arc_thread_t2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct PairCheck { items: Arc<Vec<u32>> }\n"
                    "impl PairCheck {\n"
                    "    fn total(&self) -> u32 {\n"
                    "        let h1 = thread::spawn(move || self.items.len() as u32);\n"
                    "        let h2 = thread::spawn(move || self.items.iter().sum::<u32>());\n"
                    "        h1.join().unwrap() + h2.join().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PairCheck { items: Arc::new(vec![3, 4, 5]) }; assert_eq!(p.total(), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct PairCheck { items: Arc<Vec<u32>> }\n"
                    "impl PairCheck {\n"
                    "    fn total(&self) -> u32 {\n"
                    "        let a = Arc::clone(&self.items);\n"
                    "        let b = Arc::clone(&self.items);\n"
                    "        let h1 = thread::spawn(move || a.len() as u32);\n"
                    "        let h2 = thread::spawn(move || b.iter().sum::<u32>());\n"
                    "        h1.join().unwrap() + h2.join().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PairCheck { items: Arc::new(vec![3, 4, 5]) }; assert_eq!(p.total(), 15); }\n"
                ),
            },
            {
                "id": "v11_c5_f20_as_deref_t1",
                "family": "option_as_deref_str",
                "buggy": (
                    "mod meta_opt {\n"
                    "    pub struct Record { tag: Option<String>, ver: u8 }\n"
                    "    impl Record {\n"
                    "        pub fn new(tag: Option<String>, ver: u8) -> Self { Self { tag, ver } }\n"
                    "        pub fn tag_str(&self) -> &str { self.tag.as_ref().unwrap_or(\"unset\") }\n"
                    "        pub fn is_v1(&self) -> bool { self.ver == 1 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = meta_opt::Record::new(Some(String::from(\"prod\")), 1); assert_eq!(r.tag_str(), \"prod\"); assert!(r.is_v1()); }\n"
                ),
                "_oracle_gold": (
                    "mod meta_opt {\n"
                    "    pub struct Record { tag: Option<String>, ver: u8 }\n"
                    "    impl Record {\n"
                    "        pub fn new(tag: Option<String>, ver: u8) -> Self { Self { tag, ver } }\n"
                    "        pub fn tag_str(&self) -> &str { self.tag.as_deref().unwrap_or(\"unset\") }\n"
                    "        pub fn is_v1(&self) -> bool { self.ver == 1 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = meta_opt::Record::new(Some(String::from(\"prod\")), 1); assert_eq!(r.tag_str(), \"prod\"); assert!(r.is_v1()); }\n"
                ),
            },
            {
                "id": "v11_c5_f20_as_deref_t2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct EnvOpt { mode: Option<String>, fallback: &'static str }\n"
                    "impl EnvOpt {\n"
                    "    fn active(&self) -> &str {\n"
                    "        match self.mode.as_ref() { Some(\"fast\") => \"fast\", Some(s) => s, None => self.fallback }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = EnvOpt { mode: Some(String::from(\"fast\")), fallback: \"std\" }; assert_eq!(e.active(), \"fast\"); }\n"
                ),
                "_oracle_gold": (
                    "struct EnvOpt { mode: Option<String>, fallback: &'static str }\n"
                    "impl EnvOpt {\n"
                    "    fn active(&self) -> &str {\n"
                    "        match self.mode.as_deref() { Some(\"fast\") => \"fast\", Some(s) => s, None => self.fallback }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = EnvOpt { mode: Some(String::from(\"fast\")), fallback: \"std\" }; assert_eq!(e.active(), \"fast\"); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 8 BRAND-NEW ZERO-SHOT 2-BUG CROSS-CYCLE COMPOSITIONAL TASKS (NEVER TRAINED!)
# Each program simultaneously has 2 distinct bugs from 2 DIFFERENT cycles!
# =============================================================================
RAW_V11_COMPOSITIONAL_2BUG: List[Dict[str, str]] = [
    {
        "id": "v11_comp_01_c1_c2_refcell_btree",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, Clone)]\n"
            "struct TagKey(u8, u16);\n"
            "struct Registry { keys: RefCell<BTreeSet<TagKey>> }\n"
            "impl Registry {\n"
            "    fn add(&self, a: u8, b: u16) { self.keys.insert(TagKey(a, b)); }\n"
            "    fn len(&self) -> usize { self.keys.borrow().len() }\n"
            "}\n"
            "fn main() { let r = Registry { keys: RefCell::new(BTreeSet::new()) }; r.add(1, 2); r.add(1, 2); r.add(2, 3); assert_eq!(r.len(), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
            "struct TagKey(u8, u16);\n"
            "struct Registry { keys: RefCell<BTreeSet<TagKey>> }\n"
            "impl Registry {\n"
            "    fn add(&self, a: u8, b: u16) { self.keys.borrow_mut().insert(TagKey(a, b)); }\n"
            "    fn len(&self) -> usize { self.keys.borrow().len() }\n"
            "}\n"
            "fn main() { let r = Registry { keys: RefCell::new(BTreeSet::new()) }; r.add(1, 2); r.add(1, 2); r.add(2, 3); assert_eq!(r.len(), 2); }\n"
        ),
    },
    {
        "id": "v11_comp_02_c2_c3_entry_mutex",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct SharedHits { map: Mutex<HashMap<u8, u32>> }\n"
            "impl SharedHits {\n"
            "    fn bump(&self, k: u8, d: u32) { self.map.entry(k).or_insert(0) += d; }\n"
            "    fn get(&self, k: u8) -> u32 { *self.map.lock().unwrap().get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let s = SharedHits { map: Mutex::new(HashMap::new()) }; s.bump(3, 5); s.bump(3, 7); assert_eq!(s.get(3), 12); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct SharedHits { map: Mutex<HashMap<u8, u32>> }\n"
            "impl SharedHits {\n"
            "    fn bump(&self, k: u8, d: u32) { *self.map.lock().unwrap().entry(k).or_insert(0) += d; }\n"
            "    fn get(&self, k: u8) -> u32 { *self.map.lock().unwrap().get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let s = SharedHits { map: Mutex::new(HashMap::new()) }; s.bump(3, 5); s.bump(3, 7); assert_eq!(s.get(3), 12); }\n"
        ),
    },
    {
        "id": "v11_comp_03_c3_c4_rwlock_iter",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::sync::RwLock;\n"
            "struct SharedSeries { nums: RwLock<Vec<i32>>, lo: i32 }\n"
            "impl SharedSeries {\n"
            "    fn above(&self) -> Vec<i32> { self.nums.iter().filter(|x| **x > self.lo).collect() }\n"
            "}\n"
            "fn main() { let s = SharedSeries { nums: RwLock::new(vec![1, 6, 3, 9]), lo: 4 }; assert_eq!(s.above(), vec![6, 9]); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::RwLock;\n"
            "struct SharedSeries { nums: RwLock<Vec<i32>>, lo: i32 }\n"
            "impl SharedSeries {\n"
            "    fn above(&self) -> Vec<i32> { self.nums.read().unwrap().iter().filter(|x| **x > self.lo).copied().collect() }\n"
            "}\n"
            "fn main() { let s = SharedSeries { nums: RwLock::new(vec![1, 6, 3, 9]), lo: 4 }; assert_eq!(s.above(), vec![6, 9]); }\n"
        ),
    },
    {
        "id": "v11_comp_04_c4_c5_cow_oncelock",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct CachedPath<'a> { path: Cow<'a, str>, cached_len: OnceLock<usize> }\n"
            "impl<'a> CachedPath<'a> {\n"
            "    fn append(&mut self, tail: &str) { self.path.push_str(tail); }\n"
            "    fn frozen_len(&self) -> usize { *self.cached_len = self.path.len(); *self.cached_len.get().unwrap() }\n"
            "}\n"
            "fn main() { let mut p = CachedPath { path: Cow::Borrowed(\"src\"), cached_len: OnceLock::new() }; p.append(\"/lib\"); assert_eq!(p.frozen_len(), 7); p.append(\".rs\"); assert_eq!(p.frozen_len(), 7); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct CachedPath<'a> { path: Cow<'a, str>, cached_len: OnceLock<usize> }\n"
            "impl<'a> CachedPath<'a> {\n"
            "    fn append(&mut self, tail: &str) { self.path.to_mut().push_str(tail); }\n"
            "    fn frozen_len(&self) -> usize { *self.cached_len.get_or_init(|| self.path.len()) }\n"
            "}\n"
            "fn main() { let mut p = CachedPath { path: Cow::Borrowed(\"src\"), cached_len: OnceLock::new() }; p.append(\"/lib\"); assert_eq!(p.frozen_len(), 7); p.append(\".rs\"); assert_eq!(p.frozen_len(), 7); }\n"
        ),
    },
    {
        "id": "v11_comp_05_c1_c3_cell_atomic",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicUsize, Ordering};\n"
            "struct DualMeter { local: Cell<usize>, global: AtomicUsize }\n"
            "impl DualMeter {\n"
            "    fn tick(&self, n: usize) {\n"
            "        *self.local = self.local.get() + n;\n"
            "        *self.global += n;\n"
            "    }\n"
            "}\n"
            "fn main() { let m = DualMeter { local: Cell::new(1), global: AtomicUsize::new(10) }; m.tick(4); assert_eq!(m.local.get(), 5); assert_eq!(m.global.load(Ordering::Relaxed), 14); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicUsize, Ordering};\n"
            "struct DualMeter { local: Cell<usize>, global: AtomicUsize }\n"
            "impl DualMeter {\n"
            "    fn tick(&self, n: usize) {\n"
            "        self.local.set(self.local.get() + n);\n"
            "        self.global.fetch_add(n, Ordering::Relaxed);\n"
            "    }\n"
            "}\n"
            "fn main() { let m = DualMeter { local: Cell::new(1), global: AtomicUsize::new(10) }; m.tick(4); assert_eq!(m.local.get(), 5); assert_eq!(m.global.load(Ordering::Relaxed), 14); }\n"
        ),
    },
    {
        "id": "v11_comp_06_c1_c4_refcell_boxed",
        "family": "comp_c1_c4",
        "buggy": (
            "use std::cell::RefCell;\n"
            "struct FreezeLog { vals: RefCell<Vec<i32>> }\n"
            "impl FreezeLog {\n"
            "    fn push(&self, x: i32) { self.vals.push(x); }\n"
            "    fn seal(self) -> Box<[i32]> { Box::new(self.vals.into_inner()) }\n"
            "}\n"
            "fn main() { let f = FreezeLog { vals: RefCell::new(Vec::new()) }; f.push(2); f.push(7); assert_eq!(&*f.seal(), &[2, 7]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "struct FreezeLog { vals: RefCell<Vec<i32>> }\n"
            "impl FreezeLog {\n"
            "    fn push(&self, x: i32) { self.vals.borrow_mut().push(x); }\n"
            "    fn seal(self) -> Box<[i32]> { self.vals.into_inner().into_boxed_slice() }\n"
            "}\n"
            "fn main() { let f = FreezeLog { vals: RefCell::new(Vec::new()) }; f.push(2); f.push(7); assert_eq!(&*f.seal(), &[2, 7]); }\n"
        ),
    },
    {
        "id": "v11_comp_07_c2_c5_hash_asderef",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::HashMap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct KeyId(u16);\n"
            "struct Lookup { tbl: HashMap<KeyId, String> }\n"
            "impl Lookup {\n"
            "    fn get_str(&self, id: u16) -> Option<&str> { self.tbl.get(&KeyId(id)).map(|s| s) }\n"
            "}\n"
            "fn main() { let mut tbl = HashMap::new(); tbl.insert(KeyId(4), String::from(\"ok\")); let l = Lookup { tbl }; assert_eq!(l.get_str(4), Some(\"ok\")); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "#[derive(PartialEq, Eq, Hash)]\n"
            "struct KeyId(u16);\n"
            "struct Lookup { tbl: HashMap<KeyId, String> }\n"
            "impl Lookup {\n"
            "    fn get_str(&self, id: u16) -> Option<&str> { self.tbl.get(&KeyId(id)).map(|s| s.as_str()) }\n"
            "}\n"
            "fn main() { let mut tbl = HashMap::new(); tbl.insert(KeyId(4), String::from(\"ok\")); let l = Lookup { tbl }; assert_eq!(l.get_str(4), Some(\"ok\")); }\n"
        ),
    },
    {
        "id": "v11_comp_08_c1_c5_refcellread_oncelock",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct SumLatch { nums: RefCell<Vec<i32>>, first_sum: OnceLock<i32> }\n"
            "impl SumLatch {\n"
            "    fn live_sum(&self) -> i32 { self.nums.iter().sum() }\n"
            "    fn locked_sum(&self) -> i32 { *self.first_sum = self.live_sum(); *self.first_sum.get().unwrap() }\n"
            "}\n"
            "fn main() { let s = SumLatch { nums: RefCell::new(vec![3, 4]), first_sum: OnceLock::new() }; assert_eq!(s.locked_sum(), 7); s.nums.borrow_mut().push(5); assert_eq!(s.live_sum(), 12); assert_eq!(s.locked_sum(), 7); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct SumLatch { nums: RefCell<Vec<i32>>, first_sum: OnceLock<i32> }\n"
            "impl SumLatch {\n"
            "    fn live_sum(&self) -> i32 { self.nums.borrow().iter().sum() }\n"
            "    fn locked_sum(&self) -> i32 { *self.first_sum.get_or_init(|| self.live_sum()) }\n"
            "}\n"
            "fn main() { let s = SumLatch { nums: RefCell::new(vec![3, 4]), first_sum: OnceLock::new() }; assert_eq!(s.locked_sum(), 7); s.nums.borrow_mut().push(5); assert_eq!(s.live_sum(), 12); assert_eq!(s.locked_sum(), 7); }\n"
        ),
    },
]

# 6 brand-new zero-mechanism-overlap UNTRAINED OOD families (0 overlap vs V8+V9+V10!)
RAW_V11_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v11_u01_option_ok_or",
        "family": "ood_option_ok_or",
        "buggy": (
            "mod net_opt {\n"
            "    pub struct Addr { host_id: Option<u32>, pub flag: bool }\n"
            "    impl Addr {\n"
            "        pub fn new(host_id: Option<u32>, flag: bool) -> Self { Self { host_id, flag } }\n"
            "        pub fn require(&self) -> Result<u32, &'static str> { self.host_id }\n"
            "    }\n"
            "}\n"
            "fn main() { let a = net_opt::Addr::new(Some(7), true); let b = net_opt::Addr::new(None, false); assert_eq!(a.require(), Ok(7)); assert!(b.require().is_err()); assert!(a.flag); }\n"
        ),
        "_oracle_gold": (
            "mod net_opt {\n"
            "    pub struct Addr { host_id: Option<u32>, pub flag: bool }\n"
            "    impl Addr {\n"
            "        pub fn new(host_id: Option<u32>, flag: bool) -> Self { Self { host_id, flag } }\n"
            "        pub fn require(&self) -> Result<u32, &'static str> { self.host_id.ok_or(\"missing\") }\n"
            "    }\n"
            "}\n"
            "fn main() { let a = net_opt::Addr::new(Some(7), true); let b = net_opt::Addr::new(None, false); assert_eq!(a.require(), Ok(7)); assert!(b.require().is_err()); assert!(a.flag); }\n"
        ),
    },
    {
        "id": "v11_u02_string_push_str",
        "family": "ood_string_push_str",
        "buggy": (
            "struct LineJoiner { sep: &'static str }\n"
            "impl LineJoiner {\n"
            "    fn join_pair(&self, a: &str, b: &str) -> String {\n"
            "        let mut out = String::from(a);\n"
            "        out.push(self.sep);\n"
            "        out.push_str(b);\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { let j = LineJoiner { sep: \"::\" }; assert_eq!(j.join_pair(\"std\", \"io\"), \"std::io\"); }\n"
        ),
        "_oracle_gold": (
            "struct LineJoiner { sep: &'static str }\n"
            "impl LineJoiner {\n"
            "    fn join_pair(&self, a: &str, b: &str) -> String {\n"
            "        let mut out = String::from(a);\n"
            "        out.push_str(self.sep);\n"
            "        out.push_str(b);\n"
            "        out\n"
            "    }\n"
            "}\n"
            "fn main() { let j = LineJoiner { sep: \"::\" }; assert_eq!(j.join_pair(\"std\", \"io\"), \"std::io\"); }\n"
        ),
    },
    {
        "id": "v11_u03_str_parse_turbofish",
        "family": "ood_str_parse_turbofish",
        "buggy": (
            "mod num_dec {\n"
            "    pub fn parse_scaled(raw: &str, k: i64, bias: i64) -> i64 {\n"
            "        raw.parse().unwrap() * k + bias\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(num_dec::parse_scaled(\"12\", 3, 4), 40); }\n"
        ),
        "_oracle_gold": (
            "mod num_dec {\n"
            "    pub fn parse_scaled(raw: &str, k: i64, bias: i64) -> i64 {\n"
            "        raw.parse::<i64>().unwrap() * k + bias\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(num_dec::parse_scaled(\"12\", 3, 4), 40); }\n"
        ),
    },
    {
        "id": "v11_u04_vec_extend_from_slice",
        "family": "ood_vec_extend_from_slice",
        "buggy": (
            "struct ByteSink { buf: Vec<u8>, tag: u8 }\n"
            "impl ByteSink {\n"
            "    fn write_all(&mut self, chunk: &[u8]) -> usize {\n"
            "        self.buf.push(chunk);\n"
            "        self.buf.push(self.tag);\n"
            "        self.buf.len()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = ByteSink { buf: vec![1], tag: 9 }; assert_eq!(s.write_all(&[2, 3]), 4); assert_eq!(s.buf, vec![1, 2, 3, 9]); }\n"
        ),
        "_oracle_gold": (
            "struct ByteSink { buf: Vec<u8>, tag: u8 }\n"
            "impl ByteSink {\n"
            "    fn write_all(&mut self, chunk: &[u8]) -> usize {\n"
            "        self.buf.extend_from_slice(chunk);\n"
            "        self.buf.push(self.tag);\n"
            "        self.buf.len()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = ByteSink { buf: vec![1], tag: 9 }; assert_eq!(s.write_all(&[2, 3]), 4); assert_eq!(s.buf, vec![1, 2, 3, 9]); }\n"
        ),
    },
    {
        "id": "v11_u05_option_take_noncopy",
        "family": "ood_option_take_noncopy",
        "buggy": (
            "struct Token(String);\n"
            "struct BoxHolder { held: Option<Token>, gen: u32 }\n"
            "impl BoxHolder {\n"
            "    fn eject(&mut self) -> Token {\n"
            "        self.gen += 1;\n"
            "        self.held.unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut h = BoxHolder { held: Some(Token(String::from(\"tk\"))), gen: 0 }; assert_eq!(h.eject().0, \"tk\"); assert!(h.held.is_none()); assert_eq!(h.gen, 1); }\n"
        ),
        "_oracle_gold": (
            "struct Token(String);\n"
            "struct BoxHolder { held: Option<Token>, gen: u32 }\n"
            "impl BoxHolder {\n"
            "    fn eject(&mut self) -> Token {\n"
            "        self.gen += 1;\n"
            "        self.held.take().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut h = BoxHolder { held: Some(Token(String::from(\"tk\"))), gen: 0 }; assert_eq!(h.eject().0, \"tk\"); assert!(h.held.is_none()); assert_eq!(h.gen, 1); }\n"
        ),
    },
    {
        "id": "v11_u06_result_map_err",
        "family": "ood_result_map_err",
        "buggy": (
            "struct Parser { mult: u32 }\n"
            "impl Parser {\n"
            "    fn decode(&self, s: &str) -> Result<u32, String> {\n"
            "        let r: Result<u32, &str> = s.parse::<u32>().map(|v| v * self.mult).map_err(|_| \"err\");\n"
            "        r\n"
            "    }\n"
            "}\n"
            "fn main() { let p = Parser { mult: 3 }; assert_eq!(p.decode(\"7\"), Ok(21)); assert!(p.decode(\"x\").is_err()); }\n"
        ),
        "_oracle_gold": (
            "struct Parser { mult: u32 }\n"
            "impl Parser {\n"
            "    fn decode(&self, s: &str) -> Result<u32, String> {\n"
            "        let r: Result<u32, &str> = s.parse::<u32>().map(|v| v * self.mult).map_err(|_| \"err\");\n"
            "        r.map_err(|e| e.to_string())\n"
            "    }\n"
            "}\n"
            "fn main() { let p = Parser { mult: 3 }; assert_eq!(p.decode(\"7\"), Ok(21)); assert!(p.decode(\"x\").is_err()); }\n"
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


def load_verified_v11_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 134 virgin V11 tasks + prove 134/134 unique & 0 overlap against ALL 386 tasks in V8+V9+V10!"""
    raw_cycles = {**RAW_V11_CYCLES_1_TO_3, **RAW_V11_CYCLES_4_TO_5}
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

    comp_2bug = [_verify_one(t, tmpdir) for t in RAW_V11_COMPOSITIONAL_2BUG]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V11_OOD_UNTRAINED]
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
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V11: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 386 tasks in V8 + V9 + V10!
    prior_skeletons = set()
    prior_count = 0
    for raw_c in (
        RAW_V8_CYCLES_1_TO_3,
        RAW_V8_CYCLES_4_TO_5,
        RAW_V9_CYCLES_1_TO_3,
        RAW_V9_CYCLES_4_TO_5,
        RAW_V10_CYCLES_1_TO_3,
        RAW_V10_CYCLES_4_TO_5,
    ):
        for c in raw_c.values():
            for sp in ("discover", "gate_val", "test"):
                for t in c[sp]:
                    prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
                    prior_count += 1
    for raw_extra in (RAW_V8_OOD_UNTRAINED, RAW_V9_OOD_UNTRAINED, RAW_V10_COMPOSITIONAL_2BUG, RAW_V10_OOD_UNTRAINED):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            prior_count += 1

    v11_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    assert len(v11_vs_prior_hits) == 0, f"V11 vs V8+V9+V10 ({prior_count} tasks) skeleton overlap: {v11_vs_prior_hits}"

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
            "v11_vs_v8_v9_v10_overlap": len(v11_vs_prior_hits),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v11_benchmark(Path(td))
        print("V11 VIRGIN 134-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG:", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
