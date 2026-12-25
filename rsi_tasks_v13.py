"""Unified Virgin 154-Task 5-Cycle + Zero-Shot 2-Bug Compositional Benchmark (`rsi_tasks_v13.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v13_cycles123.py`, 12 families)
  - Cycles 4–5 (below, 8 families) -> 20 distinct families across 5 sequential cycles:
      * 60 DISCOVER (3 diverse contexts × 20 families)
      * 40 GATE_VAL (2 distinct contexts × 20 families = 8/cycle)
      * 40 HELD_OUT_TEST (2 multi-method / multi-module contexts × 20 families)
  - `COMPOSITIONAL_2BUG_8` (8 brand-new multi-method/multi-struct programs containing TWO distinct bugs
    from TWO DIFFERENT CYCLES simultaneously — NEVER seen during any single-cycle training!)
  - `OOD_UNTRAINED` (6 zero-mechanism-overlap families — 100% untouched!)
  - `DEDICATED_V9_KL_RUST_SOURCES` (12 dedicated unlabeled generic Rust programs compiled via REAL `rustc`).

Programmatically enforces:
  1. Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel on every task.
  2. `154 / 154` pairwise-unique normalized AST skeletons within V13.
  3. `0 / 154` normalized AST skeleton overlap against ALL `674` tasks in `V8 + V9 + V10 + V11 + V12`!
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
from rsi_tasks_v12 import (
    RAW_V12_COMPOSITIONAL_2BUG,
    RAW_V12_CYCLES_1_TO_3,
    RAW_V12_CYCLES_4_TO_5,
    RAW_V12_OOD_UNTRAINED,
)
from rsi_tasks_v13_cycles123 import RAW_V13_CYCLES_1_TO_3

RAW_V13_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Iterators, Option, Cow & Boxed Slices (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: iter_copied_collect ---
            {
                "id": "v13_c4_f13_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn collect_in_band(xs: &[i32], lo: i32, hi: i32) -> Vec<i32> {\n"
                    "    let out: Vec<i32> = xs.iter().filter(|v| **v >= lo && **v <= hi).collect();\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(collect_in_band(&[1, 4, 8, 5, 11], 3, 8), vec![4, 8, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn collect_in_band(xs: &[i32], lo: i32, hi: i32) -> Vec<i32> {\n"
                    "    let out: Vec<i32> = xs.iter().filter(|v| **v >= lo && **v <= hi).copied().collect();\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(collect_in_band(&[1, 4, 8, 5, 11], 3, 8), vec![4, 8, 5]); }\n"
                ),
            },
            {
                "id": "v13_c4_f13_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct WindowSelect { nums: Vec<u16>, drop_n: usize, cut: u16 }\n"
                    "impl WindowSelect {\n"
                    "    fn high_tail(&self) -> Vec<u16> {\n"
                    "        self.nums.iter().skip(self.drop_n).filter(|x| **x > self.cut).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = WindowSelect { nums: vec![9, 1, 7, 3, 8], drop_n: 1, cut: 4 }; assert_eq!(w.high_tail(), vec![7, 8]); }\n"
                ),
                "_oracle_gold": (
                    "struct WindowSelect { nums: Vec<u16>, drop_n: usize, cut: u16 }\n"
                    "impl WindowSelect {\n"
                    "    fn high_tail(&self) -> Vec<u16> {\n"
                    "        self.nums.iter().skip(self.drop_n).filter(|x| **x > self.cut).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = WindowSelect { nums: vec![9, 1, 7, 3, 8], drop_n: 1, cut: 4 }; assert_eq!(w.high_tail(), vec![7, 8]); }\n"
                ),
            },
            {
                "id": "v13_c4_f13_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn pick_non_zero_rev(xs: &[i16], lim: usize) -> Vec<i16> {\n"
                    "    xs.iter().rev().filter(|x| **x != 0).take(lim).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_non_zero_rev(&[2, 0, 5, 0, 9], 2), vec![9, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_non_zero_rev(xs: &[i16], lim: usize) -> Vec<i16> {\n"
                    "    xs.iter().rev().filter(|x| **x != 0).take(lim).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(pick_non_zero_rev(&[2, 0, 5, 0, 9], 2), vec![9, 5]); }\n"
                ),
            },
            # --- Family 4.2: option_as_mut_modify ---
            {
                "id": "v13_c4_f14_opt_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn sort_and_push_opt(slot: &mut Option<Vec<i32>>, val: i32) -> usize {\n"
                    "    if slot.is_some() {\n"
                    "        slot.unwrap().push(val);\n"
                    "        slot.as_mut().unwrap().sort();\n"
                    "        return slot.as_ref().unwrap().len();\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![8, 2]); assert_eq!(sort_and_push_opt(&mut v, 5), 3); assert_eq!(v, Some(vec![2, 5, 8])); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_and_push_opt(slot: &mut Option<Vec<i32>>, val: i32) -> usize {\n"
                    "    if slot.is_some() {\n"
                    "        slot.as_mut().unwrap().push(val);\n"
                    "        slot.as_mut().unwrap().sort();\n"
                    "        return slot.as_ref().unwrap().len();\n"
                    "    }\n"
                    "    0\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![8, 2]); assert_eq!(sort_and_push_opt(&mut v, 5), 3); assert_eq!(v, Some(vec![2, 5, 8])); }\n"
                ),
            },
            {
                "id": "v13_c4_f14_opt_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptQueue { buf: Option<Vec<u32>>, mult: u32, ops: usize }\n"
                    "impl OptQueue {\n"
                    "    fn enqueue_all(&mut self, xs: &[u32]) {\n"
                    "        if self.buf.is_some() {\n"
                    "            for &x in xs { self.buf.unwrap().push(x * self.mult); }\n"
                    "            self.ops += xs.len();\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = OptQueue { buf: Some(vec![1]), mult: 2, ops: 0 }; q.enqueue_all(&[3, 5]); assert_eq!(q.buf, Some(vec![1, 6, 10])); assert_eq!(q.ops, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct OptQueue { buf: Option<Vec<u32>>, mult: u32, ops: usize }\n"
                    "impl OptQueue {\n"
                    "    fn enqueue_all(&mut self, xs: &[u32]) {\n"
                    "        if self.buf.is_some() {\n"
                    "            for &x in xs { self.buf.as_mut().unwrap().push(x * self.mult); }\n"
                    "            self.ops += xs.len();\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = OptQueue { buf: Some(vec![1]), mult: 2, ops: 0 }; q.enqueue_all(&[3, 5]); assert_eq!(q.buf, Some(vec![1, 6, 10])); assert_eq!(q.ops, 2); }\n"
                ),
            },
            {
                "id": "v13_c4_f14_opt_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn trim_opt_str(s: &mut Option<String>, keep: usize) -> bool {\n"
                    "    if s.is_some() {\n"
                    "        s.unwrap().truncate(keep);\n"
                    "        return true;\n"
                    "    }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut t = Some(String::from(\"rustlang\")); assert!(trim_opt_str(&mut t, 4)); assert_eq!(t.as_deref(), Some(\"rust\")); }\n"
                ),
                "_oracle_gold": (
                    "fn trim_opt_str(s: &mut Option<String>, keep: usize) -> bool {\n"
                    "    if s.is_some() {\n"
                    "        s.as_mut().unwrap().truncate(keep);\n"
                    "        return true;\n"
                    "    }\n"
                    "    false\n"
                    "}\n"
                    "fn main() { let mut t = Some(String::from(\"rustlang\")); assert!(trim_opt_str(&mut t, 4)); assert_eq!(t.as_deref(), Some(\"rust\")); }\n"
                ),
            },
            # --- Family 4.3: cow_into_owned ---
            {
                "id": "v13_c4_f15_cow_d1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn wrap_brackets(txt: Cow<'_, str>, wrapped: bool) -> String {\n"
                    "    if wrapped { format!(\"[{}]\", txt) } else { txt }\n"
                    "}\n"
                    "fn main() { assert_eq!(wrap_brackets(Cow::Borrowed(\"kf\"), false), \"kf\"); assert_eq!(wrap_brackets(Cow::Borrowed(\"kf\"), true), \"[kf]\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn wrap_brackets(txt: Cow<'_, str>, wrapped: bool) -> String {\n"
                    "    if wrapped { format!(\"[{}]\", txt) } else { txt.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(wrap_brackets(Cow::Borrowed(\"kf\"), false), \"kf\"); assert_eq!(wrap_brackets(Cow::Borrowed(\"kf\"), true), \"[kf]\"); }\n"
                ),
            },
            {
                "id": "v13_c4_f15_cow_d2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct SliceOwn { add_val: i32, append: bool }\n"
                    "impl SliceOwn {\n"
                    "    fn realize(&self, xs: Cow<'_, [i32]>) -> Vec<i32> {\n"
                    "        let mut v: Vec<i32> = xs;\n"
                    "        if self.append { v.push(self.add_val); }\n"
                    "        v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SliceOwn { add_val: 7, append: true }; assert_eq!(s.realize(Cow::Borrowed(&[1, 3])), vec![1, 3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct SliceOwn { add_val: i32, append: bool }\n"
                    "impl SliceOwn {\n"
                    "    fn realize(&self, xs: Cow<'_, [i32]>) -> Vec<i32> {\n"
                    "        let mut v: Vec<i32> = xs.into_owned();\n"
                    "        if self.append { v.push(self.add_val); }\n"
                    "        v\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SliceOwn { add_val: 7, append: true }; assert_eq!(s.realize(Cow::Borrowed(&[1, 3])), vec![1, 3, 7]); }\n"
                ),
            },
            {
                "id": "v13_c4_f15_cow_d3",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn own_trimmed_or_raw(src: Cow<'_, str>, max_len: usize) -> String {\n"
                    "    if src.len() > max_len { src[..max_len].to_string() } else { src }\n"
                    "}\n"
                    "fn main() { assert_eq!(own_trimmed_or_raw(Cow::Borrowed(\"abc\"), 5), \"abc\"); assert_eq!(own_trimmed_or_raw(Cow::Borrowed(\"abcdef\"), 3), \"abc\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn own_trimmed_or_raw(src: Cow<'_, str>, max_len: usize) -> String {\n"
                    "    if src.len() > max_len { src[..max_len].to_string() } else { src.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(own_trimmed_or_raw(Cow::Borrowed(\"abc\"), 5), \"abc\"); assert_eq!(own_trimmed_or_raw(Cow::Borrowed(\"abcdef\"), 3), \"abc\"); }\n"
                ),
            },
            # --- Family 4.4: vec_into_boxed_slice ---
            {
                "id": "v13_c4_f16_boxed_slice_d1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn make_squares(n: u32) -> Box<[u32]> {\n"
                    "    let mut v = Vec::new();\n"
                    "    for i in 1..=n { v.push(i * i); }\n"
                    "    Box::new(v)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_squares(3), &[1, 4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn make_squares(n: u32) -> Box<[u32]> {\n"
                    "    let mut v = Vec::new();\n"
                    "    for i in 1..=n { v.push(i * i); }\n"
                    "    v.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*make_squares(3), &[1, 4, 9]); }\n"
                ),
            },
            {
                "id": "v13_c4_f16_boxed_slice_d2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct PacketBuf { vals: Vec<i16>, bias: i16 }\n"
                    "impl PacketBuf {\n"
                    "    fn finalize(mut self) -> Box<[i16]> {\n"
                    "        for x in &mut self.vals { *x += self.bias; }\n"
                    "        Box::new(self.vals)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PacketBuf { vals: vec![2, 5, 7], bias: 1 }; assert_eq!(&*p.finalize(), &[3, 6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "struct PacketBuf { vals: Vec<i16>, bias: i16 }\n"
                    "impl PacketBuf {\n"
                    "    fn finalize(mut self) -> Box<[i16]> {\n"
                    "        for x in &mut self.vals { *x += self.bias; }\n"
                    "        self.vals.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PacketBuf { vals: vec![2, 5, 7], bias: 1 }; assert_eq!(&*p.finalize(), &[3, 6, 8]); }\n"
                ),
            },
            {
                "id": "v13_c4_f16_boxed_slice_d3",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn filter_and_box(xs: &[i32], min_v: i32) -> Box<[i32]> {\n"
                    "    let kept: Vec<i32> = xs.iter().copied().filter(|&x| x >= min_v).collect();\n"
                    "    Box::new(kept)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*filter_and_box(&[1, 6, 2, 9], 5), &[6, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn filter_and_box(xs: &[i32], min_v: i32) -> Box<[i32]> {\n"
                    "    let kept: Vec<i32> = xs.iter().copied().filter(|&x| x >= min_v).collect();\n"
                    "    kept.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*filter_and_box(&[1, 6, 2, 9], 5), &[6, 9]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v13_c4_f13_iter_copied_gv1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn take_multiples(xs: &[u32], d: u32, max_n: usize) -> Vec<u32> {\n"
                    "    xs.iter().filter(|v| **v % d == 0).take(max_n).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(take_multiples(&[3, 5, 6, 9, 12], 3, 2), vec![3, 6]); }\n"
                ),
                "_oracle_gold": (
                    "fn take_multiples(xs: &[u32], d: u32, max_n: usize) -> Vec<u32> {\n"
                    "    xs.iter().filter(|v| **v % d == 0).take(max_n).copied().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(take_multiples(&[3, 5, 6, 9, 12], 3, 2), vec![3, 6]); }\n"
                ),
            },
            {
                "id": "v13_c4_f13_iter_copied_gv2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct SignedPick { data: Vec<i32>, keep_pos: bool }\n"
                    "impl SignedPick {\n"
                    "    fn extract(&self) -> Vec<i32> {\n"
                    "        self.data.iter().filter(|v| if self.keep_pos { **v > 0 } else { **v < 0 }).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SignedPick { data: vec![-2, 4, -5, 6], keep_pos: true }; assert_eq!(s.extract(), vec![4, 6]); }\n"
                ),
                "_oracle_gold": (
                    "struct SignedPick { data: Vec<i32>, keep_pos: bool }\n"
                    "impl SignedPick {\n"
                    "    fn extract(&self) -> Vec<i32> {\n"
                    "        self.data.iter().filter(|v| if self.keep_pos { **v > 0 } else { **v < 0 }).copied().collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SignedPick { data: vec![-2, 4, -5, 6], keep_pos: true }; assert_eq!(s.extract(), vec![4, 6]); }\n"
                ),
            },
            {
                "id": "v13_c4_f14_opt_mut_gv1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptText { text: Option<String>, sep: &'static str }\n"
                    "impl OptText {\n"
                    "    fn join(&mut self, part: &str) -> usize {\n"
                    "        if self.text.is_some() {\n"
                    "            self.text.unwrap().push_str(self.sep);\n"
                    "            self.text.as_mut().unwrap().push_str(part);\n"
                    "            return self.text.as_ref().unwrap().len();\n"
                    "        }\n"
                    "        0\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = OptText { text: Some(String::from(\"a\")), sep: \"-\" }; assert_eq!(t.join(\"bc\"), 4); assert_eq!(t.text.as_deref(), Some(\"a-bc\")); }\n"
                ),
                "_oracle_gold": (
                    "struct OptText { text: Option<String>, sep: &'static str }\n"
                    "impl OptText {\n"
                    "    fn join(&mut self, part: &str) -> usize {\n"
                    "        if self.text.is_some() {\n"
                    "            self.text.as_mut().unwrap().push_str(self.sep);\n"
                    "            self.text.as_mut().unwrap().push_str(part);\n"
                    "            return self.text.as_ref().unwrap().len();\n"
                    "        }\n"
                    "        0\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = OptText { text: Some(String::from(\"a\")), sep: \"-\" }; assert_eq!(t.join(\"bc\"), 4); assert_eq!(t.text.as_deref(), Some(\"a-bc\")); }\n"
                ),
            },
            {
                "id": "v13_c4_f14_opt_mut_gv2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn retain_even_opt(opt: &mut Option<Vec<i32>>) {\n"
                    "    if opt.is_some() { opt.unwrap().retain(|&x| x % 2 == 0); }\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1, 2, 3, 4]); retain_even_opt(&mut o); assert_eq!(o, Some(vec![2, 4])); }\n"
                ),
                "_oracle_gold": (
                    "fn retain_even_opt(opt: &mut Option<Vec<i32>>) {\n"
                    "    if opt.is_some() { opt.as_mut().unwrap().retain(|&x| x % 2 == 0); }\n"
                    "}\n"
                    "fn main() { let mut o = Some(vec![1, 2, 3, 4]); retain_even_opt(&mut o); assert_eq!(o, Some(vec![2, 4])); }\n"
                ),
            },
            {
                "id": "v13_c4_f15_cow_gv1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct PathClean { root: &'static str, prepend: bool }\n"
                    "impl PathClean {\n"
                    "    fn format_path(&self, rel: Cow<'_, str>) -> String {\n"
                    "        if self.prepend { format!(\"{}/{}\", self.root, rel) } else { rel }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PathClean { root: \"src\", prepend: false }; assert_eq!(p.format_path(Cow::Borrowed(\"lib.rs\")), \"lib.rs\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct PathClean { root: &'static str, prepend: bool }\n"
                    "impl PathClean {\n"
                    "    fn format_path(&self, rel: Cow<'_, str>) -> String {\n"
                    "        if self.prepend { format!(\"{}/{}\", self.root, rel) } else { rel.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = PathClean { root: \"src\", prepend: false }; assert_eq!(p.format_path(Cow::Borrowed(\"lib.rs\")), \"lib.rs\"); }\n"
                ),
            },
            {
                "id": "v13_c4_f15_cow_gv2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "enum PadDir { None, Right(u8) }\n"
                    "fn pad_bytes(raw: Cow<'_, [u8]>, mode: PadDir) -> Vec<u8> {\n"
                    "    match mode {\n"
                    "        PadDir::None => raw,\n"
                    "        PadDir::Right(b) => { let mut v = raw.into_owned(); v.push(b); v }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(pad_bytes(Cow::Borrowed(&[1, 2]), PadDir::None), vec![1, 2]); assert_eq!(pad_bytes(Cow::Borrowed(&[1, 2]), PadDir::Right(9)), vec![1, 2, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "enum PadDir { None, Right(u8) }\n"
                    "fn pad_bytes(raw: Cow<'_, [u8]>, mode: PadDir) -> Vec<u8> {\n"
                    "    match mode {\n"
                    "        PadDir::None => raw.into_owned(),\n"
                    "        PadDir::Right(b) => { let mut v = raw.into_owned(); v.push(b); v }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(pad_bytes(Cow::Borrowed(&[1, 2]), PadDir::None), vec![1, 2]); assert_eq!(pad_bytes(Cow::Borrowed(&[1, 2]), PadDir::Right(9)), vec![1, 2, 9]); }\n"
                ),
            },
            {
                "id": "v13_c4_f16_boxed_slice_gv1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "fn zip_sums(a: &[i32], b: &[i32]) -> Box<[i32]> {\n"
                    "    let out: Vec<i32> = a.iter().zip(b.iter()).map(|(x, y)| x + y).collect();\n"
                    "    Box::new(out)\n"
                    "}\n"
                    "fn main() { assert_eq!(&*zip_sums(&[1, 2, 3], &[4, 5, 6]), &[5, 7, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn zip_sums(a: &[i32], b: &[i32]) -> Box<[i32]> {\n"
                    "    let out: Vec<i32> = a.iter().zip(b.iter()).map(|(x, y)| x + y).collect();\n"
                    "    out.into_boxed_slice()\n"
                    "}\n"
                    "fn main() { assert_eq!(&*zip_sums(&[1, 2, 3], &[4, 5, 6]), &[5, 7, 9]); }\n"
                ),
            },
            {
                "id": "v13_c4_f16_boxed_slice_gv2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct ChunkPack { data: Vec<u8>, tag: u8, keep_tag: bool }\n"
                    "impl ChunkPack {\n"
                    "    fn seal(mut self) -> Box<[u8]> {\n"
                    "        if self.keep_tag { self.data.push(self.tag); }\n"
                    "        Box::new(self.data)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = ChunkPack { data: vec![4, 5], tag: 9, keep_tag: true }; assert_eq!(&*c.seal(), &[4, 5, 9]); }\n"
                ),
                "_oracle_gold": (
                    "struct ChunkPack { data: Vec<u8>, tag: u8, keep_tag: bool }\n"
                    "impl ChunkPack {\n"
                    "    fn seal(mut self) -> Box<[u8]> {\n"
                    "        if self.keep_tag { self.data.push(self.tag); }\n"
                    "        self.data.into_boxed_slice()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = ChunkPack { data: vec![4, 5], tag: 9, keep_tag: true }; assert_eq!(&*c.seal(), &[4, 5, 9]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v13_c4_f13_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod range_pick {\n"
                    "    pub struct Band { xs: Vec<i32>, lo: i32, hi: i32, max_n: usize }\n"
                    "    impl Band {\n"
                    "        pub fn new(xs: Vec<i32>, lo: i32, hi: i32, max_n: usize) -> Self { Self { xs, lo, hi, max_n } }\n"
                    "        pub fn inside(&self) -> Vec<i32> { self.xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).take(self.max_n).collect() }\n"
                    "        pub fn count(&self) -> usize { self.inside().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = range_pick::Band::new(vec![1, 4, 9, 6, 5], 3, 7, 2); assert_eq!(b.inside(), vec![4, 6]); assert_eq!(b.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod range_pick {\n"
                    "    pub struct Band { xs: Vec<i32>, lo: i32, hi: i32, max_n: usize }\n"
                    "    impl Band {\n"
                    "        pub fn new(xs: Vec<i32>, lo: i32, hi: i32, max_n: usize) -> Self { Self { xs, lo, hi, max_n } }\n"
                    "        pub fn inside(&self) -> Vec<i32> { self.xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).take(self.max_n).copied().collect() }\n"
                    "        pub fn count(&self) -> usize { self.inside().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = range_pick::Band::new(vec![1, 4, 9, 6, 5], 3, 7, 2); assert_eq!(b.inside(), vec![4, 6]); assert_eq!(b.count(), 2); }\n"
                ),
            },
            {
                "id": "v13_c4_f13_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct StepFilter { vals: Vec<u32>, step: usize, min_v: u32 }\n"
                    "impl StepFilter {\n"
                    "    fn picked(&self) -> Vec<u32> { self.vals.iter().step_by(self.step).filter(|v| **v >= self.min_v).collect() }\n"
                    "    fn sum(&self) -> u32 { self.picked().into_iter().sum() }\n"
                    "}\n"
                    "fn main() { let s = StepFilter { vals: vec![2, 9, 5, 1, 8], step: 2, min_v: 4 }; assert_eq!(s.picked(), vec![5, 8]); assert_eq!(s.sum(), 13); }\n"
                ),
                "_oracle_gold": (
                    "struct StepFilter { vals: Vec<u32>, step: usize, min_v: u32 }\n"
                    "impl StepFilter {\n"
                    "    fn picked(&self) -> Vec<u32> { self.vals.iter().step_by(self.step).filter(|v| **v >= self.min_v).copied().collect() }\n"
                    "    fn sum(&self) -> u32 { self.picked().into_iter().sum() }\n"
                    "}\n"
                    "fn main() { let s = StepFilter { vals: vec![2, 9, 5, 1, 8], step: 2, min_v: 4 }; assert_eq!(s.picked(), vec![5, 8]); assert_eq!(s.sum(), 13); }\n"
                ),
            },
            {
                "id": "v13_c4_f14_opt_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod opt_ring {\n"
                    "    pub struct Ring { items: Option<Vec<u32>>, max_n: usize }\n"
                    "    impl Ring {\n"
                    "        pub fn new(max_n: usize) -> Self { Self { items: Some(Vec::new()), max_n } }\n"
                    "        pub fn push(&mut self, v: u32) {\n"
                    "            if self.items.as_ref().map(|x| x.len()).unwrap_or(self.max_n) < self.max_n {\n"
                    "                self.items.unwrap().push(v);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn total(&self) -> u32 { self.items.as_ref().map(|x| x.iter().sum()).unwrap_or(0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = opt_ring::Ring::new(2); r.push(4); r.push(7); r.push(99); assert_eq!(r.total(), 11); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_ring {\n"
                    "    pub struct Ring { items: Option<Vec<u32>>, max_n: usize }\n"
                    "    impl Ring {\n"
                    "        pub fn new(max_n: usize) -> Self { Self { items: Some(Vec::new()), max_n } }\n"
                    "        pub fn push(&mut self, v: u32) {\n"
                    "            if self.items.as_ref().map(|x| x.len()).unwrap_or(self.max_n) < self.max_n {\n"
                    "                self.items.as_mut().unwrap().push(v);\n"
                    "            }\n"
                    "        }\n"
                    "        pub fn total(&self) -> u32 { self.items.as_ref().map(|x| x.iter().sum()).unwrap_or(0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = opt_ring::Ring::new(2); r.push(4); r.push(7); r.push(99); assert_eq!(r.total(), 11); }\n"
                ),
            },
            {
                "id": "v13_c4_f14_opt_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct OptNote { note: Option<String>, suffix: &'static str }\n"
                    "impl OptNote {\n"
                    "    fn seal(&mut self) { if self.note.is_some() { self.note.unwrap().push_str(self.suffix); } }\n"
                    "    fn len(&self) -> usize { self.note.as_ref().map(|s| s.len()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut n = OptNote { note: Some(String::from(\"kf\")), suffix: \"_13\" }; n.seal(); assert_eq!(n.len(), 5); assert_eq!(n.note.as_deref(), Some(\"kf_13\")); }\n"
                ),
                "_oracle_gold": (
                    "struct OptNote { note: Option<String>, suffix: &'static str }\n"
                    "impl OptNote {\n"
                    "    fn seal(&mut self) { if self.note.is_some() { self.note.as_mut().unwrap().push_str(self.suffix); } }\n"
                    "    fn len(&self) -> usize { self.note.as_ref().map(|s| s.len()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut n = OptNote { note: Some(String::from(\"kf\")), suffix: \"_13\" }; n.seal(); assert_eq!(n.len(), 5); assert_eq!(n.note.as_deref(), Some(\"kf_13\")); }\n"
                ),
            },
            {
                "id": "v13_c4_f15_cow_t1",
                "family": "cow_into_owned",
                "buggy": (
                    "mod cow_pfx {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct TagFix { pfx: &'static str }\n"
                    "    impl TagFix {\n"
                    "        pub fn new(pfx: &'static str) -> Self { Self { pfx } }\n"
                    "        pub fn apply(&self, s: Cow<'_, str>) -> String {\n"
                    "            if s.starts_with(self.pfx) { s } else { format!(\"{}{}\", self.pfx, s) }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; let t = cow_pfx::TagFix::new(\"v13_\"); assert_eq!(t.apply(Cow::Borrowed(\"v13_a\")), \"v13_a\"); assert_eq!(t.apply(Cow::Borrowed(\"b\")), \"v13_b\"); }\n"
                ),
                "_oracle_gold": (
                    "mod cow_pfx {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub struct TagFix { pfx: &'static str }\n"
                    "    impl TagFix {\n"
                    "        pub fn new(pfx: &'static str) -> Self { Self { pfx } }\n"
                    "        pub fn apply(&self, s: Cow<'_, str>) -> String {\n"
                    "            if s.starts_with(self.pfx) { s.into_owned() } else { format!(\"{}{}\", self.pfx, s) }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; let t = cow_pfx::TagFix::new(\"v13_\"); assert_eq!(t.apply(Cow::Borrowed(\"v13_a\")), \"v13_a\"); assert_eq!(t.apply(Cow::Borrowed(\"b\")), \"v13_b\"); }\n"
                ),
            },
            {
                "id": "v13_c4_f15_cow_t2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct SliceCap { ceil: i32 }\n"
                    "impl SliceCap {\n"
                    "    fn own_or_cap(&self, xs: Cow<'_, [i32]>, do_cap: bool) -> Vec<i32> {\n"
                    "        if do_cap { xs.iter().map(|&x| x.min(self.ceil)).collect() } else { xs }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = SliceCap { ceil: 5 }; assert_eq!(c.own_or_cap(Cow::Borrowed(&[2, 9]), false), vec![2, 9]); assert_eq!(c.own_or_cap(Cow::Borrowed(&[2, 9]), true), vec![2, 5]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct SliceCap { ceil: i32 }\n"
                    "impl SliceCap {\n"
                    "    fn own_or_cap(&self, xs: Cow<'_, [i32]>, do_cap: bool) -> Vec<i32> {\n"
                    "        if do_cap { xs.iter().map(|&x| x.min(self.ceil)).collect() } else { xs.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = SliceCap { ceil: 5 }; assert_eq!(c.own_or_cap(Cow::Borrowed(&[2, 9]), false), vec![2, 9]); assert_eq!(c.own_or_cap(Cow::Borrowed(&[2, 9]), true), vec![2, 5]); }\n"
                ),
            },
            {
                "id": "v13_c4_f16_boxed_slice_t1",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "mod slice_seal {\n"
                    "    pub struct Builder { buf: Vec<i32>, step: i32 }\n"
                    "    impl Builder {\n"
                    "        pub fn new(step: i32) -> Self { Self { buf: Vec::new(), step } }\n"
                    "        pub fn push_next(&mut self, n: i32) { self.buf.push(n * self.step); }\n"
                    "        pub fn build(self) -> Box<[i32]> { Box::new(self.buf) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = slice_seal::Builder::new(3); b.push_next(2); b.push_next(5); assert_eq!(&*b.build(), &[6, 15]); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_seal {\n"
                    "    pub struct Builder { buf: Vec<i32>, step: i32 }\n"
                    "    impl Builder {\n"
                    "        pub fn new(step: i32) -> Self { Self { buf: Vec::new(), step } }\n"
                    "        pub fn push_next(&mut self, n: i32) { self.buf.push(n * self.step); }\n"
                    "        pub fn build(self) -> Box<[i32]> { self.buf.into_boxed_slice() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = slice_seal::Builder::new(3); b.push_next(2); b.push_next(5); assert_eq!(&*b.build(), &[6, 15]); }\n"
                ),
            },
            {
                "id": "v13_c4_f16_boxed_slice_t2",
                "family": "vec_into_boxed_slice",
                "buggy": (
                    "struct VecFreeze { items: Vec<u16>, xor_k: u16 }\n"
                    "impl VecFreeze {\n"
                    "    fn add_xor(&mut self, x: u16) { self.items.push(x ^ self.xor_k); }\n"
                    "    fn into_fixed(self) -> Box<[u16]> { Box::new(self.items) }\n"
                    "}\n"
                    "fn main() { let mut f = VecFreeze { items: Vec::new(), xor_k: 3 }; f.add_xor(5); f.add_xor(7); assert_eq!(&*f.into_fixed(), &[6, 4]); }\n"
                ),
                "_oracle_gold": (
                    "struct VecFreeze { items: Vec<u16>, xor_k: u16 }\n"
                    "impl VecFreeze {\n"
                    "    fn add_xor(&mut self, x: u16) { self.items.push(x ^ self.xor_k); }\n"
                    "    fn into_fixed(self) -> Box<[u16]> { self.items.into_boxed_slice() }\n"
                    "}\n"
                    "fn main() { let mut f = VecFreeze { items: Vec::new(), xor_k: 3 }; f.add_xor(5); f.add_xor(7); assert_eq!(&*f.into_fixed(), &[6, 4]); }\n"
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
                "id": "v13_c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_sum(cell: &OnceLock<i32>, xs: &[i32]) -> i32 {\n"
                    "    *cell = xs.iter().sum();\n"
                    "    *cell.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_sum(&c, &[3, 4, 5]), 12); assert_eq!(latch_sum(&c, &[99]), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_sum(cell: &OnceLock<i32>, xs: &[i32]) -> i32 {\n"
                    "    *cell.get_or_init(|| xs.iter().sum())\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_sum(&c, &[3, 4, 5]), 12); assert_eq!(latch_sum(&c, &[99]), 12); }\n"
                ),
            },
            {
                "id": "v13_c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyTag { slot: OnceLock<String>, pfx: &'static str, rev: u8 }\n"
                    "impl LazyTag {\n"
                    "    fn label(&self, name: &str) -> &str {\n"
                    "        *self.slot = format!(\"{}{}:{}\", self.pfx, self.rev, name);\n"
                    "        self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyTag { slot: OnceLock::new(), pfx: \"v\", rev: 13 }; assert_eq!(l.label(\"a\"), \"v13:a\"); assert_eq!(l.label(\"b\"), \"v13:a\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyTag { slot: OnceLock<String>, pfx: &'static str, rev: u8 }\n"
                    "impl LazyTag {\n"
                    "    fn label(&self, name: &str) -> &str {\n"
                    "        self.slot.get_or_init(|| format!(\"{}{}:{}\", self.pfx, self.rev, name))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LazyTag { slot: OnceLock::new(), pfx: \"v\", rev: 13 }; assert_eq!(l.label(\"a\"), \"v13:a\"); assert_eq!(l.label(\"b\"), \"v13:a\"); }\n"
                ),
            },
            {
                "id": "v13_c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn first_max(slot: &OnceLock<u32>, a: u32, b: u32, add: u32) -> u32 {\n"
                    "    *slot = a.max(b) + add;\n"
                    "    *slot.get().unwrap()\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_max(&s, 4, 9, 2), 11); assert_eq!(first_max(&s, 1, 2, 0), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn first_max(slot: &OnceLock<u32>, a: u32, b: u32, add: u32) -> u32 {\n"
                    "    *slot.get_or_init(|| a.max(b) + add)\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_max(&s, 4, 9, 2), 11); assert_eq!(first_max(&s, 1, 2, 0), 11); }\n"
                ),
            },
            # --- Family 5.2: f64_total_cmp_sort ---
            {
                "id": "v13_c5_f18_f64_sort_d1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn spread_f64(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort();\n"
                    "    *xs.last().unwrap() - xs[0]\n"
                    "}\n"
                    "fn main() { assert_eq!(spread_f64(vec![6.5, 2.0, 9.5, 4.0]), 7.5); }\n"
                ),
                "_oracle_gold": (
                    "fn spread_f64(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    *xs.last().unwrap() - xs[0]\n"
                    "}\n"
                    "fn main() { assert_eq!(spread_f64(vec![6.5, 2.0, 9.5, 4.0]), 7.5); }\n"
                ),
            },
            {
                "id": "v13_c5_f18_f64_sort_d2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct ScoreVec { nums: Vec<f64>, mult: f64, add: f64 }\n"
                    "impl ScoreVec {\n"
                    "    fn min_scaled(&mut self) -> f64 {\n"
                    "        self.nums.sort();\n"
                    "        self.nums[0] * self.mult + self.add\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = ScoreVec { nums: vec![5.0, 1.25, 3.5], mult: 4.0, add: 1.0 }; assert_eq!(s.min_scaled(), 6.0); }\n"
                ),
                "_oracle_gold": (
                    "struct ScoreVec { nums: Vec<f64>, mult: f64, add: f64 }\n"
                    "impl ScoreVec {\n"
                    "    fn min_scaled(&mut self) -> f64 {\n"
                    "        self.nums.sort_by(f64::total_cmp);\n"
                    "        self.nums[0] * self.mult + self.add\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = ScoreVec { nums: vec![5.0, 1.25, 3.5], mult: 4.0, add: 1.0 }; assert_eq!(s.min_scaled(), 6.0); }\n"
                ),
            },
            {
                "id": "v13_c5_f18_f64_sort_d3",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn bottom_k_f64(xs: &[f64], k: usize) -> Vec<f64> {\n"
                    "    let mut buf = xs.to_vec();\n"
                    "    buf.sort();\n"
                    "    buf.truncate(k);\n"
                    "    buf\n"
                    "}\n"
                    "fn main() { assert_eq!(bottom_k_f64(&[7.0, 1.5, 5.5, 2.5], 2), vec![1.5, 2.5]); }\n"
                ),
                "_oracle_gold": (
                    "fn bottom_k_f64(xs: &[f64], k: usize) -> Vec<f64> {\n"
                    "    let mut buf = xs.to_vec();\n"
                    "    buf.sort_by(f64::total_cmp);\n"
                    "    buf.truncate(k);\n"
                    "    buf\n"
                    "}\n"
                    "fn main() { assert_eq!(bottom_k_f64(&[7.0, 1.5, 5.5, 2.5], 2), vec![1.5, 2.5]); }\n"
                ),
            },
            # --- Family 5.3: arc_clone_thread_move ---
            {
                "id": "v13_c5_f19_arc_thread_d1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn parallel_prod_len(xs: Arc<Vec<u32>>) -> u32 {\n"
                    "    let h = thread::spawn(move || xs.iter().product::<u32>());\n"
                    "    let n = xs.len() as u32;\n"
                    "    h.join().unwrap() + n\n"
                    "}\n"
                    "fn main() { assert_eq!(parallel_prod_len(Arc::new(vec![2, 3, 4])), 27); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn parallel_prod_len(xs: Arc<Vec<u32>>) -> u32 {\n"
                    "    let bg = Arc::clone(&xs);\n"
                    "    let h = thread::spawn(move || bg.iter().product::<u32>());\n"
                    "    let n = xs.len() as u32;\n"
                    "    h.join().unwrap() + n\n"
                    "}\n"
                    "fn main() { assert_eq!(parallel_prod_len(Arc::new(vec![2, 3, 4])), 27); }\n"
                ),
            },
            {
                "id": "v13_c5_f19_arc_thread_d2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct ArcTask { data: Arc<Vec<i32>>, add: i32 }\n"
                    "impl ArcTask {\n"
                    "    fn run(self) -> i32 {\n"
                    "        let t = thread::spawn(move || self.data.iter().copied().max().unwrap_or(0));\n"
                    "        let first = self.data[0];\n"
                    "        t.join().unwrap() + first + self.add\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = ArcTask { data: Arc::new(vec![3, 9, 5]), add: 2 }; assert_eq!(a.run(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct ArcTask { data: Arc<Vec<i32>>, add: i32 }\n"
                    "impl ArcTask {\n"
                    "    fn run(self) -> i32 {\n"
                    "        let d = Arc::clone(&self.data);\n"
                    "        let t = thread::spawn(move || d.iter().copied().max().unwrap_or(0));\n"
                    "        let first = self.data[0];\n"
                    "        t.join().unwrap() + first + self.add\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = ArcTask { data: Arc::new(vec![3, 9, 5]), add: 2 }; assert_eq!(a.run(), 14); }\n"
                ),
            },
            {
                "id": "v13_c5_f19_arc_thread_d3",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn count_two_bytes(s: Arc<String>, a: u8, b: u8) -> usize {\n"
                    "    let t1 = thread::spawn(move || s.bytes().filter(|&x| x == a).count());\n"
                    "    let t2 = thread::spawn(move || s.bytes().filter(|&x| x == b).count());\n"
                    "    t1.join().unwrap() + t2.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_two_bytes(Arc::new(String::from(\"ababa\")), b'a', b'b'), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn count_two_bytes(s: Arc<String>, a: u8, b: u8) -> usize {\n"
                    "    let s1 = Arc::clone(&s);\n"
                    "    let t1 = thread::spawn(move || s1.bytes().filter(|&x| x == a).count());\n"
                    "    let t2 = thread::spawn(move || s.bytes().filter(|&x| x == b).count());\n"
                    "    t1.join().unwrap() + t2.join().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_two_bytes(Arc::new(String::from(\"ababa\")), b'a', b'b'), 5); }\n"
                ),
            },
            # --- Family 5.4: option_as_deref_str ---
            {
                "id": "v13_c5_f20_as_deref_d1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn mode_code(opt: &Option<String>, base: i32) -> i32 {\n"
                    "    match opt.as_ref() { Some(\"fast\") => base * 2, Some(\"safe\") => base, _ => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(mode_code(&Some(String::from(\"fast\")), 5), 10); assert_eq!(mode_code(&None, 5), 0); }\n"
                ),
                "_oracle_gold": (
                    "fn mode_code(opt: &Option<String>, base: i32) -> i32 {\n"
                    "    match opt.as_deref() { Some(\"fast\") => base * 2, Some(\"safe\") => base, _ => 0 }\n"
                    "}\n"
                    "fn main() { assert_eq!(mode_code(&Some(String::from(\"fast\")), 5), 10); assert_eq!(mode_code(&None, 5), 0); }\n"
                ),
            },
            {
                "id": "v13_c5_f20_as_deref_d2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct HostCfg { host: Option<String>, port: u16 }\n"
                    "impl HostCfg {\n"
                    "    fn host_or(&self, fallback: &'static str) -> &str {\n"
                    "        if self.port > 0 { self.host.as_ref().unwrap_or(fallback) } else { fallback }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = HostCfg { host: Some(String::from(\"box\")), port: 80 }; assert_eq!(h.host_or(\"loc\"), \"box\"); }\n"
                ),
                "_oracle_gold": (
                    "struct HostCfg { host: Option<String>, port: u16 }\n"
                    "impl HostCfg {\n"
                    "    fn host_or(&self, fallback: &'static str) -> &str {\n"
                    "        if self.port > 0 { self.host.as_deref().unwrap_or(fallback) } else { fallback }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = HostCfg { host: Some(String::from(\"box\")), port: 80 }; assert_eq!(h.host_or(\"loc\"), \"box\"); }\n"
                ),
            },
            {
                "id": "v13_c5_f20_as_deref_d3",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn opt_eq_str(opt: &Option<String>, target: &str) -> bool {\n"
                    "    opt.as_ref() == Some(target)\n"
                    "}\n"
                    "fn main() { assert!(opt_eq_str(&Some(String::from(\"ok\")), \"ok\")); assert!(!opt_eq_str(&None, \"ok\")); }\n"
                ),
                "_oracle_gold": (
                    "fn opt_eq_str(opt: &Option<String>, target: &str) -> bool {\n"
                    "    opt.as_deref() == Some(target)\n"
                    "}\n"
                    "fn main() { assert!(opt_eq_str(&Some(String::from(\"ok\")), \"ok\")); assert!(!opt_eq_str(&None, \"ok\")); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v13_c5_f17_oncelock_gv1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_len_mul(c: &OnceLock<usize>, s: &str, k: usize) -> usize {\n"
                    "    *c = s.len() * k;\n"
                    "    *c.get().unwrap()\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_len_mul(&c, \"rust\", 3), 12); assert_eq!(latch_len_mul(&c, \"x\", 1), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn latch_len_mul(c: &OnceLock<usize>, s: &str, k: usize) -> usize {\n"
                    "    *c.get_or_init(|| s.len() * k)\n"
                    "}\n"
                    "fn main() { let c = OnceLock::new(); assert_eq!(latch_len_mul(&c, \"rust\", 3), 12); assert_eq!(latch_len_mul(&c, \"x\", 1), 12); }\n"
                ),
            },
            {
                "id": "v13_c5_f17_oncelock_gv2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct InitProd { slot: OnceLock<i32>, scale: i32 }\n"
                    "impl InitProd {\n"
                    "    fn first(&self, a: i32, b: i32) -> i32 {\n"
                    "        *self.slot = (a + b) * self.scale;\n"
                    "        *self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = InitProd { slot: OnceLock::new(), scale: 2 }; assert_eq!(p.first(3, 4), 14); assert_eq!(p.first(0, 0), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct InitProd { slot: OnceLock<i32>, scale: i32 }\n"
                    "impl InitProd {\n"
                    "    fn first(&self, a: i32, b: i32) -> i32 {\n"
                    "        *self.slot.get_or_init(|| (a + b) * self.scale)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = InitProd { slot: OnceLock::new(), scale: 2 }; assert_eq!(p.first(3, 4), 14); assert_eq!(p.first(0, 0), 14); }\n"
                ),
            },
            {
                "id": "v13_c5_f18_f64_sort_gv1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "fn highest_two_f64(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort();\n"
                    "    let n = xs.len();\n"
                    "    xs[n - 1] + xs[n - 2]\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_two_f64(vec![1.0, 6.5, 2.5, 4.5]), 11.0); }\n"
                ),
                "_oracle_gold": (
                    "fn highest_two_f64(mut xs: Vec<f64>) -> f64 {\n"
                    "    xs.sort_by(f64::total_cmp);\n"
                    "    let n = xs.len();\n"
                    "    xs[n - 1] + xs[n - 2]\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_two_f64(vec![1.0, 6.5, 2.5, 4.5]), 11.0); }\n"
                ),
            },
            {
                "id": "v13_c5_f18_f64_sort_gv2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct FloatSeries { data: Vec<f64>, idx: usize }\n"
                    "impl FloatSeries {\n"
                    "    fn pick_ranked(&mut self, offset: f64) -> f64 { self.data.sort(); self.data[self.idx] + offset }\n"
                    "}\n"
                    "fn main() { let mut f = FloatSeries { data: vec![9.0, 2.5, 6.0], idx: 1 }; assert_eq!(f.pick_ranked(0.5), 6.5); }\n"
                ),
                "_oracle_gold": (
                    "struct FloatSeries { data: Vec<f64>, idx: usize }\n"
                    "impl FloatSeries {\n"
                    "    fn pick_ranked(&mut self, offset: f64) -> f64 { self.data.sort_by(f64::total_cmp); self.data[self.idx] + offset }\n"
                    "}\n"
                    "fn main() { let mut f = FloatSeries { data: vec![9.0, 2.5, 6.0], idx: 1 }; assert_eq!(f.pick_ranked(0.5), 6.5); }\n"
                ),
            },
            {
                "id": "v13_c5_f19_arc_thread_gv1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn bg_max_plus_last(v: Arc<Vec<i32>>) -> i32 {\n"
                    "    let h = thread::spawn(move || v.iter().copied().max().unwrap_or(0));\n"
                    "    h.join().unwrap() + *v.last().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(bg_max_plus_last(Arc::new(vec![2, 9, 4])), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn bg_max_plus_last(v: Arc<Vec<i32>>) -> i32 {\n"
                    "    let v2 = Arc::clone(&v);\n"
                    "    let h = thread::spawn(move || v2.iter().copied().max().unwrap_or(0));\n"
                    "    h.join().unwrap() + *v.last().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(bg_max_plus_last(Arc::new(vec![2, 9, 4])), 13); }\n"
                ),
            },
            {
                "id": "v13_c5_f19_arc_thread_gv2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn dual_vec_stats(xs: Arc<Vec<u32>>, bias: u32) -> u32 {\n"
                    "    let a = thread::spawn(move || xs.iter().sum::<u32>());\n"
                    "    let b = thread::spawn(move || xs.len() as u32);\n"
                    "    a.join().unwrap() + b.join().unwrap() + bias\n"
                    "}\n"
                    "fn main() { assert_eq!(dual_vec_stats(Arc::new(vec![5, 7]), 2), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "fn dual_vec_stats(xs: Arc<Vec<u32>>, bias: u32) -> u32 {\n"
                    "    let x1 = Arc::clone(&xs);\n"
                    "    let a = thread::spawn(move || x1.iter().sum::<u32>());\n"
                    "    let b = thread::spawn(move || xs.len() as u32);\n"
                    "    a.join().unwrap() + b.join().unwrap() + bias\n"
                    "}\n"
                    "fn main() { assert_eq!(dual_vec_stats(Arc::new(vec![5, 7]), 2), 16); }\n"
                ),
            },
            {
                "id": "v13_c5_f20_as_deref_gv1",
                "family": "option_as_deref_str",
                "buggy": (
                    "fn starts_with_opt(opt: &Option<String>, pfx: &str) -> bool {\n"
                    "    opt.as_ref().map(|s| s.starts_with(pfx)).unwrap_or(false) && opt.as_ref() != Some(\"\")\n"
                    "}\n"
                    "fn main() { assert!(starts_with_opt(&Some(String::from(\"kf13\")), \"kf\")); assert!(!starts_with_opt(&None, \"kf\")); }\n"
                ),
                "_oracle_gold": (
                    "fn starts_with_opt(opt: &Option<String>, pfx: &str) -> bool {\n"
                    "    opt.as_deref().map(|s| s.starts_with(pfx)).unwrap_or(false) && opt.as_deref() != Some(\"\")\n"
                    "}\n"
                    "fn main() { assert!(starts_with_opt(&Some(String::from(\"kf13\")), \"kf\")); assert!(!starts_with_opt(&None, \"kf\")); }\n"
                ),
            },
            {
                "id": "v13_c5_f20_as_deref_gv2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct OptAlias { alias: Option<String>, def: &'static str }\n"
                    "impl OptAlias {\n"
                    "    fn pick(&self) -> &str { self.alias.as_ref().unwrap_or(self.def) }\n"
                    "}\n"
                    "fn main() { let a = OptAlias { alias: Some(String::from(\"rs\")), def: \"none\" }; assert_eq!(a.pick(), \"rs\"); }\n"
                ),
                "_oracle_gold": (
                    "struct OptAlias { alias: Option<String>, def: &'static str }\n"
                    "impl OptAlias {\n"
                    "    fn pick(&self) -> &str { self.alias.as_deref().unwrap_or(self.def) }\n"
                    "}\n"
                    "fn main() { let a = OptAlias { alias: Some(String::from(\"rs\")), def: \"none\" }; assert_eq!(a.pick(), \"rs\"); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v13_c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod latch_mod {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct SeedLatch { val: OnceLock<i32>, gain: i32 }\n"
                    "    impl SeedLatch {\n"
                    "        pub fn new(gain: i32) -> Self { Self { val: OnceLock::new(), gain } }\n"
                    "        pub fn read_or_set(&self, x: i32) -> i32 {\n"
                    "            *self.val = x * self.gain;\n"
                    "            *self.val.get().unwrap()\n"
                    "        }\n"
                    "        pub fn is_ready(&self) -> bool { self.val.get().is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = latch_mod::SeedLatch::new(4); assert!(!l.is_ready()); assert_eq!(l.read_or_set(3), 12); assert_eq!(l.read_or_set(9), 12); assert!(l.is_ready()); }\n"
                ),
                "_oracle_gold": (
                    "mod latch_mod {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct SeedLatch { val: OnceLock<i32>, gain: i32 }\n"
                    "    impl SeedLatch {\n"
                    "        pub fn new(gain: i32) -> Self { Self { val: OnceLock::new(), gain } }\n"
                    "        pub fn read_or_set(&self, x: i32) -> i32 {\n"
                    "            *self.val.get_or_init(|| x * self.gain)\n"
                    "        }\n"
                    "        pub fn is_ready(&self) -> bool { self.val.get().is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = latch_mod::SeedLatch::new(4); assert!(!l.is_ready()); assert_eq!(l.read_or_set(3), 12); assert_eq!(l.read_or_set(9), 12); assert!(l.is_ready()); }\n"
                ),
            },
            {
                "id": "v13_c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct FirstUpper { slot: OnceLock<String>, tag: &'static str }\n"
                    "impl FirstUpper {\n"
                    "    fn init_tag(&self, raw: &str) -> &str {\n"
                    "        *self.slot = format!(\"{}_{}\", self.tag, raw.to_uppercase());\n"
                    "        self.slot.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FirstUpper { slot: OnceLock::new(), tag: \"v13\" }; assert_eq!(f.init_tag(\"ok\"), \"v13_OK\"); assert_eq!(f.init_tag(\"no\"), \"v13_OK\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct FirstUpper { slot: OnceLock<String>, tag: &'static str }\n"
                    "impl FirstUpper {\n"
                    "    fn init_tag(&self, raw: &str) -> &str {\n"
                    "        self.slot.get_or_init(|| format!(\"{}_{}\", self.tag, raw.to_uppercase()))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FirstUpper { slot: OnceLock::new(), tag: \"v13\" }; assert_eq!(f.init_tag(\"ok\"), \"v13_OK\"); assert_eq!(f.init_tag(\"no\"), \"v13_OK\"); }\n"
                ),
            },
            {
                "id": "v13_c5_f18_f64_sort_t1",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "mod f64_stat {\n"
                    "    pub struct Samples { xs: Vec<f64>, bias: f64 }\n"
                    "    impl Samples {\n"
                    "        pub fn new(xs: Vec<f64>, bias: f64) -> Self { Self { xs, bias } }\n"
                    "        pub fn smallest(&mut self) -> f64 {\n"
                    "            self.xs.sort();\n"
                    "            self.xs[0] + self.bias\n"
                    "        }\n"
                    "        pub fn len(&self) -> usize { self.xs.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = f64_stat::Samples::new(vec![6.0, 2.5, 4.0], 0.5); assert_eq!(s.smallest(), 3.0); assert_eq!(s.len(), 3); }\n"
                ),
                "_oracle_gold": (
                    "mod f64_stat {\n"
                    "    pub struct Samples { xs: Vec<f64>, bias: f64 }\n"
                    "    impl Samples {\n"
                    "        pub fn new(xs: Vec<f64>, bias: f64) -> Self { Self { xs, bias } }\n"
                    "        pub fn smallest(&mut self) -> f64 {\n"
                    "            self.xs.sort_by(f64::total_cmp);\n"
                    "            self.xs[0] + self.bias\n"
                    "        }\n"
                    "        pub fn len(&self) -> usize { self.xs.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = f64_stat::Samples::new(vec![6.0, 2.5, 4.0], 0.5); assert_eq!(s.smallest(), 3.0); assert_eq!(s.len(), 3); }\n"
                ),
            },
            {
                "id": "v13_c5_f18_f64_sort_t2",
                "family": "f64_total_cmp_sort",
                "buggy": (
                    "struct RankWindow { vals: Vec<f64>, scale: f64 }\n"
                    "impl RankWindow {\n"
                    "    fn push(&mut self, v: f64) { self.vals.push(v); }\n"
                    "    fn second_hi(&mut self) -> f64 {\n"
                    "        self.vals.sort();\n"
                    "        self.vals[self.vals.len() - 2] * self.scale\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = RankWindow { vals: vec![1.0, 9.0], scale: 2.0 }; r.push(4.5); assert_eq!(r.second_hi(), 9.0); }\n"
                ),
                "_oracle_gold": (
                    "struct RankWindow { vals: Vec<f64>, scale: f64 }\n"
                    "impl RankWindow {\n"
                    "    fn push(&mut self, v: f64) { self.vals.push(v); }\n"
                    "    fn second_hi(&mut self) -> f64 {\n"
                    "        self.vals.sort_by(f64::total_cmp);\n"
                    "        self.vals[self.vals.len() - 2] * self.scale\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = RankWindow { vals: vec![1.0, 9.0], scale: 2.0 }; r.push(4.5); assert_eq!(r.second_hi(), 9.0); }\n"
                ),
            },
            {
                "id": "v13_c5_f19_arc_thread_t1",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "mod arc_job {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Runner { data: Arc<Vec<i32>>, gain: i32 }\n"
                    "    impl Runner {\n"
                    "        pub fn new(v: Vec<i32>, gain: i32) -> Self { Self { data: Arc::new(v), gain } }\n"
                    "        pub fn run(self) -> i32 {\n"
                    "            let h = thread::spawn(move || self.data.iter().sum::<i32>());\n"
                    "            let top = self.data.iter().copied().max().unwrap_or(0);\n"
                    "            h.join().unwrap() + top * self.gain\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = arc_job::Runner::new(vec![2, 5], 3); assert_eq!(r.run(), 22); }\n"
                ),
                "_oracle_gold": (
                    "mod arc_job {\n"
                    "    use std::sync::Arc;\n"
                    "    use std::thread;\n"
                    "    pub struct Runner { data: Arc<Vec<i32>>, gain: i32 }\n"
                    "    impl Runner {\n"
                    "        pub fn new(v: Vec<i32>, gain: i32) -> Self { Self { data: Arc::new(v), gain } }\n"
                    "        pub fn run(self) -> i32 {\n"
                    "            let d2 = Arc::clone(&self.data);\n"
                    "            let h = thread::spawn(move || d2.iter().sum::<i32>());\n"
                    "            let top = self.data.iter().copied().max().unwrap_or(0);\n"
                    "            h.join().unwrap() + top * self.gain\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = arc_job::Runner::new(vec![2, 5], 3); assert_eq!(r.run(), 22); }\n"
                ),
            },
            {
                "id": "v13_c5_f19_arc_thread_t2",
                "family": "arc_clone_thread_move",
                "buggy": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct TextStat { body: Arc<String>, mult: usize }\n"
                    "impl TextStat {\n"
                    "    fn metric(&self) -> usize {\n"
                    "        let h1 = thread::spawn(move || self.body.len());\n"
                    "        let h2 = thread::spawn(move || self.body.bytes().filter(|&b| b == b'x').count());\n"
                    "        (h1.join().unwrap() + h2.join().unwrap()) * self.mult\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TextStat { body: Arc::new(String::from(\"xax\")), mult: 2 }; assert_eq!(t.metric(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Arc;\n"
                    "use std::thread;\n"
                    "struct TextStat { body: Arc<String>, mult: usize }\n"
                    "impl TextStat {\n"
                    "    fn metric(&self) -> usize {\n"
                    "        let b1 = Arc::clone(&self.body);\n"
                    "        let b2 = Arc::clone(&self.body);\n"
                    "        let h1 = thread::spawn(move || b1.len());\n"
                    "        let h2 = thread::spawn(move || b2.bytes().filter(|&b| b == b'x').count());\n"
                    "        (h1.join().unwrap() + h2.join().unwrap()) * self.mult\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TextStat { body: Arc::new(String::from(\"xax\")), mult: 2 }; assert_eq!(t.metric(), 10); }\n"
                ),
            },
            {
                "id": "v13_c5_f20_as_deref_t1",
                "family": "option_as_deref_str",
                "buggy": (
                    "mod opt_env {\n"
                    "    pub struct Flag { val: Option<String>, def: &'static str }\n"
                    "    impl Flag {\n"
                    "        pub fn new(val: Option<String>, def: &'static str) -> Self { Self { val, def } }\n"
                    "        pub fn get(&self) -> &str { self.val.as_ref().unwrap_or(self.def) }\n"
                    "        pub fn is_set(&self) -> bool { self.val.is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = opt_env::Flag::new(Some(String::from(\"on\")), \"off\"); assert_eq!(f.get(), \"on\"); assert!(f.is_set()); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_env {\n"
                    "    pub struct Flag { val: Option<String>, def: &'static str }\n"
                    "    impl Flag {\n"
                    "        pub fn new(val: Option<String>, def: &'static str) -> Self { Self { val, def } }\n"
                    "        pub fn get(&self) -> &str { self.val.as_deref().unwrap_or(self.def) }\n"
                    "        pub fn is_set(&self) -> bool { self.val.is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = opt_env::Flag::new(Some(String::from(\"on\")), \"off\"); assert_eq!(f.get(), \"on\"); assert!(f.is_set()); }\n"
                ),
            },
            {
                "id": "v13_c5_f20_as_deref_t2",
                "family": "option_as_deref_str",
                "buggy": (
                    "struct ModeOpt { mode: Option<String>, bonus: i32 }\n"
                    "impl ModeOpt {\n"
                    "    fn score(&self) -> i32 {\n"
                    "        match self.mode.as_ref() { Some(\"turbo\") => 20 + self.bonus, Some(\"std\") => 10, _ => 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = ModeOpt { mode: Some(String::from(\"turbo\")), bonus: 5 }; assert_eq!(m.score(), 25); }\n"
                ),
                "_oracle_gold": (
                    "struct ModeOpt { mode: Option<String>, bonus: i32 }\n"
                    "impl ModeOpt {\n"
                    "    fn score(&self) -> i32 {\n"
                    "        match self.mode.as_deref() { Some(\"turbo\") => 20 + self.bonus, Some(\"std\") => 10, _ => 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = ModeOpt { mode: Some(String::from(\"turbo\")), bonus: 5 }; assert_eq!(m.score(), 25); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 8 BRAND-NEW ZERO-SHOT 2-BUG CROSS-CYCLE COMPOSITIONAL TASKS (NEVER TRAINED!)
# Each program simultaneously has 2 distinct bugs from 2 DIFFERENT cycles!
# =============================================================================
RAW_V13_COMPOSITIONAL_2BUG: List[Dict[str, str]] = [
    {
        "id": "v13_comp_01_c1_c2_refcell_btree",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct CodeKey { hi: u8, lo: u16 }\n"
            "struct CodeLog { set: RefCell<BTreeSet<CodeKey>>, min_lo: u16 }\n"
            "impl CodeLog {\n"
            "    fn add(&self, hi: u8, lo: u16) -> usize {\n"
            "        if lo >= self.min_lo { self.set.insert(CodeKey { hi, lo }); }\n"
            "        self.set.borrow().len()\n"
            "    }\n"
            "}\n"
            "fn main() { let c = CodeLog { set: RefCell::new(BTreeSet::new()), min_lo: 2 }; assert_eq!(c.add(1, 5), 1); assert_eq!(c.add(1, 5), 1); assert_eq!(c.add(2, 3), 2); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::collections::BTreeSet;\n"
            "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
            "struct CodeKey { hi: u8, lo: u16 }\n"
            "struct CodeLog { set: RefCell<BTreeSet<CodeKey>>, min_lo: u16 }\n"
            "impl CodeLog {\n"
            "    fn add(&self, hi: u8, lo: u16) -> usize {\n"
            "        if lo >= self.min_lo { self.set.borrow_mut().insert(CodeKey { hi, lo }); }\n"
            "        self.set.borrow().len()\n"
            "    }\n"
            "}\n"
            "fn main() { let c = CodeLog { set: RefCell::new(BTreeSet::new()), min_lo: 2 }; assert_eq!(c.add(1, 5), 1); assert_eq!(c.add(1, 5), 1); assert_eq!(c.add(2, 3), 2); }\n"
        ),
    },
    {
        "id": "v13_comp_02_c2_c3_entry_mutex",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct SyncTally { map: Mutex<HashMap<u8, i32>>, step: i32 }\n"
            "impl SyncTally {\n"
            "    fn bump(&self, k: u8, n: i32) { self.map.entry(k).or_insert(0) += n * self.step; }\n"
            "    fn get(&self, k: u8) -> i32 { *self.map.lock().unwrap().get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let t = SyncTally { map: Mutex::new(HashMap::new()), step: 3 }; t.bump(7, 2); t.bump(7, 4); assert_eq!(t.get(7), 18); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::sync::Mutex;\n"
            "struct SyncTally { map: Mutex<HashMap<u8, i32>>, step: i32 }\n"
            "impl SyncTally {\n"
            "    fn bump(&self, k: u8, n: i32) { *self.map.lock().unwrap().entry(k).or_insert(0) += n * self.step; }\n"
            "    fn get(&self, k: u8) -> i32 { *self.map.lock().unwrap().get(&k).unwrap_or(&0) }\n"
            "}\n"
            "fn main() { let t = SyncTally { map: Mutex::new(HashMap::new()), step: 3 }; t.bump(7, 2); t.bump(7, 4); assert_eq!(t.get(7), 18); }\n"
        ),
    },
    {
        "id": "v13_comp_03_c3_c4_rwlock_iter",
        "family": "comp_c3_c4",
        "buggy": (
            "use std::sync::RwLock;\n"
            "struct LockedRange { xs: RwLock<Vec<i32>>, lo: i32, hi: i32 }\n"
            "impl LockedRange {\n"
            "    fn select(&self) -> Vec<i32> { self.xs.iter().filter(|x| **x >= self.lo && **x <= self.hi).collect() }\n"
            "    fn total(&self) -> i32 { self.select().into_iter().sum() }\n"
            "}\n"
            "fn main() { let r = LockedRange { xs: RwLock::new(vec![1, 4, 8, 6]), lo: 3, hi: 7 }; assert_eq!(r.select(), vec![4, 6]); assert_eq!(r.total(), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::sync::RwLock;\n"
            "struct LockedRange { xs: RwLock<Vec<i32>>, lo: i32, hi: i32 }\n"
            "impl LockedRange {\n"
            "    fn select(&self) -> Vec<i32> { self.xs.read().unwrap().iter().filter(|x| **x >= self.lo && **x <= self.hi).copied().collect() }\n"
            "    fn total(&self) -> i32 { self.select().into_iter().sum() }\n"
            "}\n"
            "fn main() { let r = LockedRange { xs: RwLock::new(vec![1, 4, 8, 6]), lo: 3, hi: 7 }; assert_eq!(r.select(), vec![4, 6]); assert_eq!(r.total(), 10); }\n"
        ),
    },
    {
        "id": "v13_comp_04_c4_c5_cow_oncelock",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct LatchLabel { slot: OnceLock<String>, pfx: &'static str }\n"
            "impl LatchLabel {\n"
            "    fn resolve(&self, raw: Cow<'_, str>) -> &str {\n"
            "        let txt: String = if raw.starts_with(self.pfx) { raw } else { format!(\"{}{}\", self.pfx, raw) };\n"
            "        *self.slot = txt;\n"
            "        self.slot.get().unwrap()\n"
            "    }\n"
            "}\n"
            "fn main() { let l = LatchLabel { slot: OnceLock::new(), pfx: \"rs_\" }; assert_eq!(l.resolve(Cow::Borrowed(\"rs_1\")), \"rs_1\"); assert_eq!(l.resolve(Cow::Borrowed(\"z\")), \"rs_1\"); }\n"
        ),
        "_oracle_gold": (
            "use std::borrow::Cow;\n"
            "use std::sync::OnceLock;\n"
            "struct LatchLabel { slot: OnceLock<String>, pfx: &'static str }\n"
            "impl LatchLabel {\n"
            "    fn resolve(&self, raw: Cow<'_, str>) -> &str {\n"
            "        self.slot.get_or_init(|| if raw.starts_with(self.pfx) { raw.into_owned() } else { format!(\"{}{}\", self.pfx, raw) })\n"
            "    }\n"
            "}\n"
            "fn main() { let l = LatchLabel { slot: OnceLock::new(), pfx: \"rs_\" }; assert_eq!(l.resolve(Cow::Borrowed(\"rs_1\")), \"rs_1\"); assert_eq!(l.resolve(Cow::Borrowed(\"z\")), \"rs_1\"); }\n"
        ),
    },
    {
        "id": "v13_comp_05_c1_c3_cell_atomic",
        "family": "comp_c1_c3",
        "buggy": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicU64, Ordering};\n"
            "struct DualMeter { local: Cell<u64>, global: AtomicU64, bias: u64 }\n"
            "impl DualMeter {\n"
            "    fn record(&self, v: u64) {\n"
            "        *self.local += v + self.bias;\n"
            "        *self.global += v;\n"
            "    }\n"
            "    fn sum_both(&self) -> u64 { self.local.get() + self.global.load(Ordering::Relaxed) }\n"
            "}\n"
            "fn main() { let m = DualMeter { local: Cell::new(1), global: AtomicU64::new(3), bias: 2 }; m.record(4); assert_eq!(m.local.get(), 7); assert_eq!(m.sum_both(), 14); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "use std::sync::atomic::{AtomicU64, Ordering};\n"
            "struct DualMeter { local: Cell<u64>, global: AtomicU64, bias: u64 }\n"
            "impl DualMeter {\n"
            "    fn record(&self, v: u64) {\n"
            "        self.local.set(self.local.get() + v + self.bias);\n"
            "        self.global.fetch_add(v, Ordering::Relaxed);\n"
            "    }\n"
            "    fn sum_both(&self) -> u64 { self.local.get() + self.global.load(Ordering::Relaxed) }\n"
            "}\n"
            "fn main() { let m = DualMeter { local: Cell::new(1), global: AtomicU64::new(3), bias: 2 }; m.record(4); assert_eq!(m.local.get(), 7); assert_eq!(m.sum_both(), 14); }\n"
        ),
    },
    {
        "id": "v13_comp_06_c1_c4_refcell_boxed",
        "family": "comp_c1_c4",
        "buggy": (
            "use std::cell::RefCell;\n"
            "struct CollectorBox { buf: RefCell<Vec<i32>>, mult: i32 }\n"
            "impl CollectorBox {\n"
            "    fn push_all(&self, xs: &[i32]) { for &x in xs { self.buf.push(x * self.mult); } }\n"
            "    fn seal(self) -> Box<[i32]> { Box::new(self.buf.into_inner()) }\n"
            "}\n"
            "fn main() { let c = CollectorBox { buf: RefCell::new(Vec::new()), mult: 2 }; c.push_all(&[3, 5]); assert_eq!(&*c.seal(), &[6, 10]); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "struct CollectorBox { buf: RefCell<Vec<i32>>, mult: i32 }\n"
            "impl CollectorBox {\n"
            "    fn push_all(&self, xs: &[i32]) { for &x in xs { self.buf.borrow_mut().push(x * self.mult); } }\n"
            "    fn seal(self) -> Box<[i32]> { self.buf.into_inner().into_boxed_slice() }\n"
            "}\n"
            "fn main() { let c = CollectorBox { buf: RefCell::new(Vec::new()), mult: 2 }; c.push_all(&[3, 5]); assert_eq!(&*c.seal(), &[6, 10]); }\n"
        ),
    },
    {
        "id": "v13_comp_07_c2_c5_hashmap_asderef",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::HashMap;\n"
            "#[derive(PartialEq, Eq)]\n"
            "struct SlotKey { grp: u8, idx: u8 }\n"
            "struct NamedStore { map: HashMap<SlotKey, Option<String>>, def: &'static str }\n"
            "impl NamedStore {\n"
            "    fn put(&mut self, grp: u8, idx: u8, v: Option<String>) { self.map.insert(SlotKey { grp, idx }, v); }\n"
            "    fn get_or(&self, grp: u8, idx: u8) -> &str {\n"
            "        match self.map.get(&SlotKey { grp, idx }) { Some(opt) => opt.as_ref().unwrap_or(self.def), None => self.def }\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = NamedStore { map: HashMap::new(), def: \"none\" }; s.put(1, 2, Some(String::from(\"kf\"))); s.put(2, 3, None); assert_eq!(s.get_or(1, 2), \"kf\"); assert_eq!(s.get_or(2, 3), \"none\"); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "#[derive(PartialEq, Eq, Hash)]\n"
            "struct SlotKey { grp: u8, idx: u8 }\n"
            "struct NamedStore { map: HashMap<SlotKey, Option<String>>, def: &'static str }\n"
            "impl NamedStore {\n"
            "    fn put(&mut self, grp: u8, idx: u8, v: Option<String>) { self.map.insert(SlotKey { grp, idx }, v); }\n"
            "    fn get_or(&self, grp: u8, idx: u8) -> &str {\n"
            "        match self.map.get(&SlotKey { grp, idx }) { Some(opt) => opt.as_deref().unwrap_or(self.def), None => self.def }\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = NamedStore { map: HashMap::new(), def: \"none\" }; s.put(1, 2, Some(String::from(\"kf\"))); s.put(2, 3, None); assert_eq!(s.get_or(1, 2), \"kf\"); assert_eq!(s.get_or(2, 3), \"none\"); }\n"
        ),
    },
    {
        "id": "v13_comp_08_c1_c5_refcellread_oncelock",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct SumLatch { vals: RefCell<Vec<u32>>, first_sum: OnceLock<u32>, bonus: u32 }\n"
            "impl SumLatch {\n"
            "    fn live_sum(&self) -> u32 { self.vals.iter().sum::<u32>() + self.bonus }\n"
            "    fn frozen_sum(&self) -> u32 { *self.first_sum = self.live_sum(); *self.first_sum.get().unwrap() }\n"
            "}\n"
            "fn main() { let s = SumLatch { vals: RefCell::new(vec![3, 6]), first_sum: OnceLock::new(), bonus: 1 }; assert_eq!(s.frozen_sum(), 10); s.vals.borrow_mut().push(11); assert_eq!(s.live_sum(), 21); assert_eq!(s.frozen_sum(), 10); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::RefCell;\n"
            "use std::sync::OnceLock;\n"
            "struct SumLatch { vals: RefCell<Vec<u32>>, first_sum: OnceLock<u32>, bonus: u32 }\n"
            "impl SumLatch {\n"
            "    fn live_sum(&self) -> u32 { self.vals.borrow().iter().sum::<u32>() + self.bonus }\n"
            "    fn frozen_sum(&self) -> u32 { *self.first_sum.get_or_init(|| self.live_sum()) }\n"
            "}\n"
            "fn main() { let s = SumLatch { vals: RefCell::new(vec![3, 6]), first_sum: OnceLock::new(), bonus: 1 }; assert_eq!(s.frozen_sum(), 10); s.vals.borrow_mut().push(11); assert_eq!(s.live_sum(), 21); assert_eq!(s.frozen_sum(), 10); }\n"
        ),
    },
]

# 6 brand-new zero-mechanism-overlap UNTRAINED OOD families (0 overlap vs ALL 674 V8..V12 tasks!)
RAW_V13_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v13_u01_option_ok_or",
        "family": "ood_option_ok_or",
        "buggy": (
            "fn require_even(opt: Option<i32>, scale: i32) -> Result<i32, &'static str> {\n"
            "    let r: Result<i32, &'static str> = opt;\n"
            "    r.map(|x| x * scale)\n"
            "}\n"
            "fn main() { assert_eq!(require_even(Some(4), 3), Ok(12)); assert!(require_even(None, 3).is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn require_even(opt: Option<i32>, scale: i32) -> Result<i32, &'static str> {\n"
            "    let r: Result<i32, &'static str> = opt.ok_or(\"empty\");\n"
            "    r.map(|x| x * scale)\n"
            "}\n"
            "fn main() { assert_eq!(require_even(Some(4), 3), Ok(12)); assert!(require_even(None, 3).is_err()); }\n"
        ),
    },
    {
        "id": "v13_u02_string_push_str",
        "family": "ood_string_push_str",
        "buggy": (
            "fn join_parts(a: &str, sep: &str, b: &str) -> String {\n"
            "    let mut buf = String::from(a);\n"
            "    buf.push(sep);\n"
            "    buf.push_str(b);\n"
            "    buf\n"
            "}\n"
            "fn main() { assert_eq!(join_parts(\"kf\", \"::\", \"v13\"), \"kf::v13\"); }\n"
        ),
        "_oracle_gold": (
            "fn join_parts(a: &str, sep: &str, b: &str) -> String {\n"
            "    let mut buf = String::from(a);\n"
            "    buf.push_str(sep);\n"
            "    buf.push_str(b);\n"
            "    buf\n"
            "}\n"
            "fn main() { assert_eq!(join_parts(\"kf\", \"::\", \"v13\"), \"kf::v13\"); }\n"
        ),
    },
    {
        "id": "v13_u03_str_parse_turbofish",
        "family": "ood_str_parse_turbofish",
        "buggy": (
            "fn diff_parsed(a: &str, b: &str) -> i32 {\n"
            "    let x = a.parse().unwrap();\n"
            "    let y: i32 = b.parse::<i32>().unwrap();\n"
            "    x - y\n"
            "}\n"
            "fn main() { assert_eq!(diff_parsed(\"50\", \"8\"), 42); }\n"
        ),
        "_oracle_gold": (
            "fn diff_parsed(a: &str, b: &str) -> i32 {\n"
            "    let x = a.parse::<i32>().unwrap();\n"
            "    let y: i32 = b.parse::<i32>().unwrap();\n"
            "    x - y\n"
            "}\n"
            "fn main() { assert_eq!(diff_parsed(\"50\", \"8\"), 42); }\n"
        ),
    },
    {
        "id": "v13_u04_vec_extend_from_slice",
        "family": "ood_vec_extend_from_slice",
        "buggy": (
            "mod vec_merge {\n"
            "    pub fn append_all(base: &[u16], extra: &[u16], tail: u16) -> Vec<u16> {\n"
            "        let mut v = base.to_vec();\n"
            "        v.push(extra);\n"
            "        v.push(tail);\n"
            "        v\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(vec_merge::append_all(&[1, 2], &[3, 4], 9), vec![1, 2, 3, 4, 9]); }\n"
        ),
        "_oracle_gold": (
            "mod vec_merge {\n"
            "    pub fn append_all(base: &[u16], extra: &[u16], tail: u16) -> Vec<u16> {\n"
            "        let mut v = base.to_vec();\n"
            "        v.extend_from_slice(extra);\n"
            "        v.push(tail);\n"
            "        v\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(vec_merge::append_all(&[1, 2], &[3, 4], 9), vec![1, 2, 3, 4, 9]); }\n"
        ),
    },
    {
        "id": "v13_u05_option_take_noncopy",
        "family": "ood_option_take_noncopy",
        "buggy": (
            "struct Packet(String);\n"
            "struct Inbox { pending: Option<Packet>, total: usize }\n"
            "impl Inbox {\n"
            "    fn consume_bytes(&mut self) -> usize {\n"
            "        let pkt = self.pending.unwrap();\n"
            "        self.total += pkt.0.len();\n"
            "        self.total\n"
            "    }\n"
            "}\n"
            "fn main() { let mut i = Inbox { pending: Some(Packet(String::from(\"rust\"))), total: 2 }; assert_eq!(i.consume_bytes(), 6); assert!(i.pending.is_none()); }\n"
        ),
        "_oracle_gold": (
            "struct Packet(String);\n"
            "struct Inbox { pending: Option<Packet>, total: usize }\n"
            "impl Inbox {\n"
            "    fn consume_bytes(&mut self) -> usize {\n"
            "        let pkt = self.pending.take().unwrap();\n"
            "        self.total += pkt.0.len();\n"
            "        self.total\n"
            "    }\n"
            "}\n"
            "fn main() { let mut i = Inbox { pending: Some(Packet(String::from(\"rust\"))), total: 2 }; assert_eq!(i.consume_bytes(), 6); assert!(i.pending.is_none()); }\n"
        ),
    },
    {
        "id": "v13_u06_result_map_err",
        "family": "ood_result_map_err",
        "buggy": (
            "mod parse_err {\n"
            "    pub fn parse_u16_owned(s: &str, add: u16) -> Result<u16, String> {\n"
            "        let r: Result<u16, &str> = s.parse::<u16>().map(|n| n + add).map_err(|_| \"invalid\");\n"
            "        r\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(parse_err::parse_u16_owned(\"40\", 2), Ok(42)); assert!(parse_err::parse_u16_owned(\"no\", 2).is_err()); }\n"
        ),
        "_oracle_gold": (
            "mod parse_err {\n"
            "    pub fn parse_u16_owned(s: &str, add: u16) -> Result<u16, String> {\n"
            "        let r: Result<u16, &str> = s.parse::<u16>().map(|n| n + add).map_err(|_| \"invalid\");\n"
            "        r.map_err(|e| e.to_string())\n"
            "    }\n"
            "}\n"
            "fn main() { assert_eq!(parse_err::parse_u16_owned(\"40\", 2), Ok(42)); assert!(parse_err::parse_u16_owned(\"no\", 2).is_err()); }\n"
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


def load_verified_v13_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 154 virgin V13 tasks + prove 154/154 unique & 0 overlap against ALL 674 tasks in V8+V9+V10+V11+V12!"""
    raw_cycles = {**RAW_V13_CYCLES_1_TO_3, **RAW_V13_CYCLES_4_TO_5}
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

    comp_2bug = [_verify_one(t, tmpdir) for t in RAW_V13_COMPOSITIONAL_2BUG]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V13_OOD_UNTRAINED]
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
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V13: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 674 tasks in V8 + V9 + V10 + V11 + V12!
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
    ):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            prior_count += 1

    v13_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    assert len(v13_vs_prior_hits) == 0, f"V13 vs V8..V12 ({prior_count} tasks) skeleton overlap: {v13_vs_prior_hits}"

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
            "v13_vs_v8_to_v12_overlap": len(v13_vs_prior_hits),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v13_benchmark(Path(td))
        print("V13 VIRGIN 154-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG:", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
