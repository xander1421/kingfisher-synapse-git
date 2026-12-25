"""Unified 5-Cycle Zero-Skeleton-Overlap Multi-Context Rust Benchmark (`rsi_tasks_v8.py`).

Combines:
  - Cycles 1–3 (`rsi_tasks_v8_cycles123.py`, 12 families)
  - Cycles 4–5 (below, 8 families) -> 20 total distinct families across 5 sequential cycles:
      * 60 DISCOVER (3 structurally diverse contexts × 20 families)
      * 20 GATE_VAL (1 distinct structural context × 20 families)
      * 40 HELD_OUT_TEST (2 distinct multi-method / multi-module structural contexts × 20 families)
  - `OOD_UNTRAINED` (6 brand-new families with ZERO mechanism overlap with Cycles 1..5!)
  - `KL_RUST_CALIB` (12 dedicated unlabeled generic Rust calibration prompts — strictly disjoint from
    `NEARMISS`, `IMMORTAL`, `UNSEEN_OFFTOPIC`, `GATE_VAL`, `HELD_OUT_TEST`, and `OOD_UNTRAINED`!)

Programmatically enforces:
  1. Dual-`bwrap` + `-F unsafe_code` + `RLIMIT` + end-of-`main` stdout sentinel on every task.
  2. `0` normalized AST/token-skeleton overlap between ALL `DISCOVER` (60) and ALL `GATE_VAL` (20)
     + `HELD_OUT_TEST` (40) + `OOD_UNTRAINED` (6) = `0 / 66`!
  3. `0` family overlap between Cycles 1..5 (20 families) and `OOD_UNTRAINED` (6 families).
  4. `_oracle_gold` stripped completely before returning verified task dicts.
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
from rsi_tasks_v8_cycles123 import RAW_V8_CYCLES_1_TO_3

RAW_V8_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Option, Cow, Iterators & Mutable Option Access (4 families)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: option_as_deref ---
            {
                "id": "c4_f13_as_deref_d1",
                "family": "option_as_deref",
                "buggy": (
                    "fn view_str(opt: &Option<String>) -> Option<&str> {\n"
                    "    opt\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"hi\")); assert_eq!(view_str(&s), Some(\"hi\")); assert_eq!(view_str(&None), None); }\n"
                ),
                "_oracle_gold": (
                    "fn view_str(opt: &Option<String>) -> Option<&str> {\n"
                    "    opt.as_deref()\n"
                    "}\n"
                    "fn main() { let s = Some(String::from(\"hi\")); assert_eq!(view_str(&s), Some(\"hi\")); assert_eq!(view_str(&None), None); }\n"
                ),
            },
            {
                "id": "c4_f13_as_deref_d2",
                "family": "option_as_deref",
                "buggy": (
                    "struct Profile { nick: Option<String>, age: u8 }\n"
                    "impl Profile {\n"
                    "    fn label<'a>(&'a self, fallback: &'a str) -> &'a str {\n"
                    "        let n: Option<&str> = self.nick;\n"
                    "        n.unwrap_or(fallback)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Profile { nick: Some(String::from(\"al\")), age: 30 }; assert_eq!(p.label(\"anon\"), \"al\"); assert_eq!(p.age, 30); }\n"
                ),
                "_oracle_gold": (
                    "struct Profile { nick: Option<String>, age: u8 }\n"
                    "impl Profile {\n"
                    "    fn label<'a>(&'a self, fallback: &'a str) -> &'a str {\n"
                    "        let n: Option<&str> = self.nick.as_deref();\n"
                    "        n.unwrap_or(fallback)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Profile { nick: Some(String::from(\"al\")), age: 30 }; assert_eq!(p.label(\"anon\"), \"al\"); assert_eq!(p.age, 30); }\n"
                ),
            },
            {
                "id": "c4_f13_as_deref_d3",
                "family": "option_as_deref",
                "buggy": (
                    "fn name_len(opt: &Option<String>) -> usize {\n"
                    "    let s: Option<&str> = opt;\n"
                    "    match s {\n"
                    "        Some(v) => v.len() + 2,\n"
                    "        None => 0,\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let x = Some(String::from(\"abc\")); assert_eq!(name_len(&x), 5); assert_eq!(name_len(&None), 0); }\n"
                ),
                "_oracle_gold": (
                    "fn name_len(opt: &Option<String>) -> usize {\n"
                    "    let s: Option<&str> = opt.as_deref();\n"
                    "    match s {\n"
                    "        Some(v) => v.len() + 2,\n"
                    "        None => 0,\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let x = Some(String::from(\"abc\")); assert_eq!(name_len(&x), 5); assert_eq!(name_len(&None), 0); }\n"
                ),
            },
            # --- Family 4.2: cow_into_owned ---
            {
                "id": "c4_f14_cow_d1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn to_owned_str(c: Cow<'_, str>) -> String {\n"
                    "    c\n"
                    "}\n"
                    "fn main() { assert_eq!(to_owned_str(Cow::Borrowed(\"a\")), \"a\"); assert_eq!(to_owned_str(Cow::Owned(String::from(\"b\"))), \"b\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn to_owned_str(c: Cow<'_, str>) -> String {\n"
                    "    c.into_owned()\n"
                    "}\n"
                    "fn main() { assert_eq!(to_owned_str(Cow::Borrowed(\"a\")), \"a\"); assert_eq!(to_owned_str(Cow::Owned(String::from(\"b\"))), \"b\"); }\n"
                ),
            },
            {
                "id": "c4_f14_cow_d2",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct Formatter { empty: &'static str }\n"
                    "impl Formatter {\n"
                    "    fn render(&self, txt: Cow<'_, str>) -> String {\n"
                    "        if txt.is_empty() { String::from(self.empty) } else { txt }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Formatter { empty: \"-\" }; assert_eq!(f.render(Cow::Borrowed(\"\")), \"-\"); assert_eq!(f.render(Cow::Borrowed(\"ok\")), \"ok\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct Formatter { empty: &'static str }\n"
                    "impl Formatter {\n"
                    "    fn render(&self, txt: Cow<'_, str>) -> String {\n"
                    "        if txt.is_empty() { String::from(self.empty) } else { txt.into_owned() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Formatter { empty: \"-\" }; assert_eq!(f.render(Cow::Borrowed(\"\")), \"-\"); assert_eq!(f.render(Cow::Borrowed(\"ok\")), \"ok\"); }\n"
                ),
            },
            {
                "id": "c4_f14_cow_d3",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn maybe_upper(s: Cow<'_, str>, loud: bool) -> String {\n"
                    "    if loud { s.to_uppercase() } else { s }\n"
                    "}\n"
                    "fn main() { assert_eq!(maybe_upper(Cow::Borrowed(\"yo\"), true), \"YO\"); assert_eq!(maybe_upper(Cow::Owned(String::from(\"yo\")), false), \"yo\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn maybe_upper(s: Cow<'_, str>, loud: bool) -> String {\n"
                    "    if loud { s.to_uppercase() } else { s.into_owned() }\n"
                    "}\n"
                    "fn main() { assert_eq!(maybe_upper(Cow::Borrowed(\"yo\"), true), \"YO\"); assert_eq!(maybe_upper(Cow::Owned(String::from(\"yo\")), false), \"yo\"); }\n"
                ),
            },
            # --- Family 4.3: iter_copied_collect ---
            {
                "id": "c4_f15_iter_copied_d1",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn positives(xs: &[i32]) -> Vec<i32> {\n"
                    "    xs.iter().filter(|x| **x > 0).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(positives(&[-1, 3, 0, 7]), vec![3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn positives(xs: &[i32]) -> Vec<i32> {\n"
                    "    xs.iter().copied().filter(|x| *x > 0).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(positives(&[-1, 3, 0, 7]), vec![3, 7]); }\n"
                ),
            },
            {
                "id": "c4_f15_iter_copied_d2",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Series { vals: Vec<i32> }\n"
                    "impl Series {\n"
                    "    fn sorted_above(&self, lo: i32) -> Vec<i32> {\n"
                    "        let mut out: Vec<i32> = self.vals.iter().filter(|v| **v >= lo).collect();\n"
                    "        out.sort();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Series { vals: vec![8, 2, 6, 1] }; assert_eq!(s.sorted_above(5), vec![6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "struct Series { vals: Vec<i32> }\n"
                    "impl Series {\n"
                    "    fn sorted_above(&self, lo: i32) -> Vec<i32> {\n"
                    "        let mut out: Vec<i32> = self.vals.iter().copied().filter(|v| *v >= lo).collect();\n"
                    "        out.sort();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Series { vals: vec![8, 2, 6, 1] }; assert_eq!(s.sorted_above(5), vec![6, 8]); }\n"
                ),
            },
            {
                "id": "c4_f15_iter_copied_d3",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn first_k_odd(xs: &[i32], k: usize) -> Vec<i32> {\n"
                    "    xs.iter().filter(|n| **n % 2 != 0).take(k).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_k_odd(&[2, 5, 4, 7, 9], 2), vec![5, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn first_k_odd(xs: &[i32], k: usize) -> Vec<i32> {\n"
                    "    xs.iter().copied().filter(|n| *n % 2 != 0).take(k).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_k_odd(&[2, 5, 4, 7, 9], 2), vec![5, 7]); }\n"
                ),
            },
            # --- Family 4.4: option_as_mut_modify ---
            {
                "id": "c4_f16_option_as_mut_d1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn append_exclaim(opt: &mut Option<String>) {\n"
                    "    opt.unwrap().push('!');\n"
                    "}\n"
                    "fn main() { let mut x = Some(String::from(\"hi\")); append_exclaim(&mut x); assert_eq!(x.as_deref(), Some(\"hi!\")); }\n"
                ),
                "_oracle_gold": (
                    "fn append_exclaim(opt: &mut Option<String>) {\n"
                    "    opt.as_mut().unwrap().push('!');\n"
                    "}\n"
                    "fn main() { let mut x = Some(String::from(\"hi\")); append_exclaim(&mut x); assert_eq!(x.as_deref(), Some(\"hi!\")); }\n"
                ),
            },
            {
                "id": "c4_f16_option_as_mut_d2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Slot { buf: Option<Vec<i32>> }\n"
                    "impl Slot {\n"
                    "    fn push_val(&mut self, v: i32) {\n"
                    "        self.buf.unwrap().push(v);\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.buf.as_ref().map(|b| b.len()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut s = Slot { buf: Some(vec![1]) }; s.push_val(5); assert_eq!(s.len(), 2); assert_eq!(s.buf.as_deref(), Some(&[1, 5][..])); }\n"
                ),
                "_oracle_gold": (
                    "struct Slot { buf: Option<Vec<i32>> }\n"
                    "impl Slot {\n"
                    "    fn push_val(&mut self, v: i32) {\n"
                    "        self.buf.as_mut().unwrap().push(v);\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.buf.as_ref().map(|b| b.len()).unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut s = Slot { buf: Some(vec![1]) }; s.push_val(5); assert_eq!(s.len(), 2); assert_eq!(s.buf.as_deref(), Some(&[1, 5][..])); }\n"
                ),
            },
            {
                "id": "c4_f16_option_as_mut_d3",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn add_all_if_some(target: &mut Option<Vec<i32>>, xs: &[i32]) {\n"
                    "    if target.is_some() {\n"
                    "        for &x in xs { target.unwrap().push(x); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = Some(vec![2]); add_all_if_some(&mut t, &[4, 6]); assert_eq!(t, Some(vec![2, 4, 6])); }\n"
                ),
                "_oracle_gold": (
                    "fn add_all_if_some(target: &mut Option<Vec<i32>>, xs: &[i32]) {\n"
                    "    if target.is_some() {\n"
                    "        for &x in xs { target.as_mut().unwrap().push(x); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = Some(vec![2]); add_all_if_some(&mut t, &[4, 6]); assert_eq!(t, Some(vec![2, 4, 6])); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "c4_f13_as_deref_gv",
                "family": "option_as_deref",
                "buggy": (
                    "fn starts_with_a(opt: &Option<String>) -> bool {\n"
                    "    let s: Option<&str> = opt;\n"
                    "    s.map(|t| t.starts_with('a')).unwrap_or(false)\n"
                    "}\n"
                    "fn main() { assert!(starts_with_a(&Some(String::from(\"ant\")))); assert!(!starts_with_a(&None)); }\n"
                ),
                "_oracle_gold": (
                    "fn starts_with_a(opt: &Option<String>) -> bool {\n"
                    "    let s: Option<&str> = opt.as_deref();\n"
                    "    s.map(|t| t.starts_with('a')).unwrap_or(false)\n"
                    "}\n"
                    "fn main() { assert!(starts_with_a(&Some(String::from(\"ant\")))); assert!(!starts_with_a(&None)); }\n"
                ),
            },
            {
                "id": "c4_f14_cow_gv",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "fn collect_owned(items: Vec<Cow<'_, str>>) -> Vec<String> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for c in items { out.push(c); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(collect_owned(vec![Cow::Borrowed(\"x\"), Cow::Owned(String::from(\"y\"))]), vec![\"x\", \"y\"]); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "fn collect_owned(items: Vec<Cow<'_, str>>) -> Vec<String> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for c in items { out.push(c.into_owned()); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(collect_owned(vec![Cow::Borrowed(\"x\"), Cow::Owned(String::from(\"y\"))]), vec![\"x\", \"y\"]); }\n"
                ),
            },
            {
                "id": "c4_f15_iter_copied_gv",
                "family": "iter_copied_collect",
                "buggy": (
                    "fn nonzero_rev(xs: &[i32]) -> Vec<i32> {\n"
                    "    xs.iter().rev().filter(|v| **v != 0).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(nonzero_rev(&[1, 0, 4, 0, 9]), vec![9, 4, 1]); }\n"
                ),
                "_oracle_gold": (
                    "fn nonzero_rev(xs: &[i32]) -> Vec<i32> {\n"
                    "    xs.iter().rev().copied().filter(|v| *v != 0).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(nonzero_rev(&[1, 0, 4, 0, 9]), vec![9, 4, 1]); }\n"
                ),
            },
            {
                "id": "c4_f16_option_as_mut_gv",
                "family": "option_as_mut_modify",
                "buggy": (
                    "fn append_suffix(opt: &mut Option<String>, suf: &str) -> usize {\n"
                    "    if opt.is_some() {\n"
                    "        opt.unwrap().push_str(suf);\n"
                    "    }\n"
                    "    opt.as_ref().map(|s| s.len()).unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"go\")); assert_eq!(append_suffix(&mut s, \"!\"), 3); assert_eq!(s.as_deref(), Some(\"go!\")); }\n"
                ),
                "_oracle_gold": (
                    "fn append_suffix(opt: &mut Option<String>, suf: &str) -> usize {\n"
                    "    if opt.is_some() {\n"
                    "        opt.as_mut().unwrap().push_str(suf);\n"
                    "    }\n"
                    "    opt.as_ref().map(|s| s.len()).unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let mut s = Some(String::from(\"go\")); assert_eq!(append_suffix(&mut s, \"!\"), 3); assert_eq!(s.as_deref(), Some(\"go!\")); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "c4_f13_as_deref_t1",
                "family": "option_as_deref",
                "buggy": (
                    "struct User { email: Option<String>, active: bool }\n"
                    "impl User {\n"
                    "    fn is_active(&self) -> bool { self.active }\n"
                    "    fn domain_len(&self) -> usize {\n"
                    "        let view: Option<&str> = self.email;\n"
                    "        match view {\n"
                    "            Some(e) => e.len(),\n"
                    "            None => 0,\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = User { email: Some(String::from(\"a@b.c\")), active: true }; assert!(u.is_active()); assert_eq!(u.domain_len(), 5); }\n"
                ),
                "_oracle_gold": (
                    "struct User { email: Option<String>, active: bool }\n"
                    "impl User {\n"
                    "    fn is_active(&self) -> bool { self.active }\n"
                    "    fn domain_len(&self) -> usize {\n"
                    "        let view: Option<&str> = self.email.as_deref();\n"
                    "        match view {\n"
                    "            Some(e) => e.len(),\n"
                    "            None => 0,\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = User { email: Some(String::from(\"a@b.c\")), active: true }; assert!(u.is_active()); assert_eq!(u.domain_len(), 5); }\n"
                ),
            },
            {
                "id": "c4_f13_as_deref_t2",
                "family": "option_as_deref",
                "buggy": (
                    "mod cfg {\n"
                    "    pub struct Opts { pub tag: Option<String> }\n"
                    "    pub fn tag_or_none<'a>(o: &'a Opts) -> &'a str {\n"
                    "        let v: Option<&str> = o.tag;\n"
                    "        v.unwrap_or(\"none\")\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let o = cfg::Opts { tag: Some(String::from(\"v1\")) }; assert_eq!(cfg::tag_or_none(&o), \"v1\"); }\n"
                ),
                "_oracle_gold": (
                    "mod cfg {\n"
                    "    pub struct Opts { pub tag: Option<String> }\n"
                    "    pub fn tag_or_none<'a>(o: &'a Opts) -> &'a str {\n"
                    "        let v: Option<&str> = o.tag.as_deref();\n"
                    "        v.unwrap_or(\"none\")\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let o = cfg::Opts { tag: Some(String::from(\"v1\")) }; assert_eq!(cfg::tag_or_none(&o), \"v1\"); }\n"
                ),
            },
            {
                "id": "c4_f14_cow_t1",
                "family": "cow_into_owned",
                "buggy": (
                    "use std::borrow::Cow;\n"
                    "struct TagBuilder { fallback: &'static str, trim: bool }\n"
                    "impl TagBuilder {\n"
                    "    fn build(&self, raw: Cow<'_, str>) -> String {\n"
                    "        if raw.is_empty() {\n"
                    "            String::from(self.fallback)\n"
                    "        } else if self.trim {\n"
                    "            raw.trim().to_string()\n"
                    "        } else {\n"
                    "            raw\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = TagBuilder { fallback: \"x\", trim: false }; assert_eq!(b.build(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(b.build(Cow::Owned(String::from(\"go\"))), \"go\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::borrow::Cow;\n"
                    "struct TagBuilder { fallback: &'static str, trim: bool }\n"
                    "impl TagBuilder {\n"
                    "    fn build(&self, raw: Cow<'_, str>) -> String {\n"
                    "        if raw.is_empty() {\n"
                    "            String::from(self.fallback)\n"
                    "        } else if self.trim {\n"
                    "            raw.trim().to_string()\n"
                    "        } else {\n"
                    "            raw.into_owned()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = TagBuilder { fallback: \"x\", trim: false }; assert_eq!(b.build(Cow::Borrowed(\"ok\")), \"ok\"); assert_eq!(b.build(Cow::Owned(String::from(\"go\"))), \"go\"); }\n"
                ),
            },
            {
                "id": "c4_f14_cow_t2",
                "family": "cow_into_owned",
                "buggy": (
                    "mod norm {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub fn materialize_pair(a: Cow<'_, str>, b: Cow<'_, str>) -> (String, String) {\n"
                    "        (a, b)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; assert_eq!(norm::materialize_pair(Cow::Borrowed(\"p\"), Cow::Owned(String::from(\"q\"))), (String::from(\"p\"), String::from(\"q\"))); }\n"
                ),
                "_oracle_gold": (
                    "mod norm {\n"
                    "    use std::borrow::Cow;\n"
                    "    pub fn materialize_pair(a: Cow<'_, str>, b: Cow<'_, str>) -> (String, String) {\n"
                    "        (a.into_owned(), b.into_owned())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use std::borrow::Cow; assert_eq!(norm::materialize_pair(Cow::Borrowed(\"p\"), Cow::Owned(String::from(\"q\"))), (String::from(\"p\"), String::from(\"q\"))); }\n"
                ),
            },
            {
                "id": "c4_f15_iter_copied_t1",
                "family": "iter_copied_collect",
                "buggy": (
                    "struct Window { samples: Vec<i32> }\n"
                    "impl Window {\n"
                    "    fn count(&self) -> usize { self.samples.len() }\n"
                    "    fn in_range(&self, lo: i32, hi: i32) -> Vec<i32> {\n"
                    "        self.samples.iter().filter(|x| **x >= lo && **x <= hi).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = Window { samples: vec![1, 5, 8, 12] }; assert_eq!(w.count(), 4); assert_eq!(w.in_range(4, 10), vec![5, 8]); }\n"
                ),
                "_oracle_gold": (
                    "struct Window { samples: Vec<i32> }\n"
                    "impl Window {\n"
                    "    fn count(&self) -> usize { self.samples.len() }\n"
                    "    fn in_range(&self, lo: i32, hi: i32) -> Vec<i32> {\n"
                    "        self.samples.iter().copied().filter(|x| *x >= lo && *x <= hi).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let w = Window { samples: vec![1, 5, 8, 12] }; assert_eq!(w.count(), 4); assert_eq!(w.in_range(4, 10), vec![5, 8]); }\n"
                ),
            },
            {
                "id": "c4_f15_iter_copied_t2",
                "family": "iter_copied_collect",
                "buggy": (
                    "mod filter_ops {\n"
                    "    pub fn skip_first_evens(xs: &[i32], skip_n: usize) -> Vec<i32> {\n"
                    "        xs.iter().skip(skip_n).filter(|v| **v % 2 == 0).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(filter_ops::skip_first_evens(&[2, 3, 4, 6], 1), vec![4, 6]); }\n"
                ),
                "_oracle_gold": (
                    "mod filter_ops {\n"
                    "    pub fn skip_first_evens(xs: &[i32], skip_n: usize) -> Vec<i32> {\n"
                    "        xs.iter().skip(skip_n).copied().filter(|v| *v % 2 == 0).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(filter_ops::skip_first_evens(&[2, 3, 4, 6], 1), vec![4, 6]); }\n"
                ),
            },
            {
                "id": "c4_f16_option_as_mut_t1",
                "family": "option_as_mut_modify",
                "buggy": (
                    "struct Draft { body: Option<String>, edits: usize }\n"
                    "impl Draft {\n"
                    "    fn edits(&self) -> usize { self.edits }\n"
                    "    fn append(&mut self, part: &str) {\n"
                    "        if self.body.is_some() {\n"
                    "            self.body.unwrap().push_str(part);\n"
                    "            self.edits += 1;\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Draft { body: Some(String::from(\"hi\")), edits: 0 }; d.append(\"!\"); assert_eq!(d.edits(), 1); assert_eq!(d.body.as_deref(), Some(\"hi!\")); }\n"
                ),
                "_oracle_gold": (
                    "struct Draft { body: Option<String>, edits: usize }\n"
                    "impl Draft {\n"
                    "    fn edits(&self) -> usize { self.edits }\n"
                    "    fn append(&mut self, part: &str) {\n"
                    "        if self.body.is_some() {\n"
                    "            self.body.as_mut().unwrap().push_str(part);\n"
                    "            self.edits += 1;\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Draft { body: Some(String::from(\"hi\")), edits: 0 }; d.append(\"!\"); assert_eq!(d.edits(), 1); assert_eq!(d.body.as_deref(), Some(\"hi!\")); }\n"
                ),
            },
            {
                "id": "c4_f16_option_as_mut_t2",
                "family": "option_as_mut_modify",
                "buggy": (
                    "mod opt_edit {\n"
                    "    pub fn sort_inside(opt: &mut Option<Vec<i32>>) {\n"
                    "        if opt.is_some() {\n"
                    "            opt.unwrap().sort();\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![9, 2, 5]); opt_edit::sort_inside(&mut v); assert_eq!(v, Some(vec![2, 5, 9])); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_edit {\n"
                    "    pub fn sort_inside(opt: &mut Option<Vec<i32>>) {\n"
                    "        if opt.is_some() {\n"
                    "            opt.as_mut().unwrap().sort();\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut v = Some(vec![9, 2, 5]); opt_edit::sort_inside(&mut v); assert_eq!(v, Some(vec![2, 5, 9])); }\n"
                ),
            },
        ],
    },

    # =========================================================================
    # CYCLE 5: Concurrency, Pinning & Non-Copy Swaps (4 families)
    # =========================================================================
    5: {
        "discover": [
            # --- Family 5.1: oncelock_get_or_init (STRICT twice-called caching!) ---
            {
                "id": "c5_f17_oncelock_d1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn seed_once(slot: &OnceLock<i32>, val: i32) -> i32 {\n"
                    "    *slot = val;\n"
                    "    *slot.get().unwrap()\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(seed_once(&s, 77), 77); assert_eq!(seed_once(&s, 999), 77); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn seed_once(slot: &OnceLock<i32>, val: i32) -> i32 {\n"
                    "    *slot.get_or_init(|| val)\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(seed_once(&s, 77), 77); assert_eq!(seed_once(&s, 999), 77); }\n"
                ),
            },
            {
                "id": "c5_f17_oncelock_d2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyVal { cell: OnceLock<i32>, scale: i32 }\n"
                    "impl LazyVal {\n"
                    "    fn compute(&self, x: i32) -> i32 {\n"
                    "        *self.cell = x * self.scale;\n"
                    "        *self.cell.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let lv = LazyVal { cell: OnceLock::new(), scale: 4 }; assert_eq!(lv.compute(5), 20); assert_eq!(lv.compute(99), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct LazyVal { cell: OnceLock<i32>, scale: i32 }\n"
                    "impl LazyVal {\n"
                    "    fn compute(&self, x: i32) -> i32 {\n"
                    "        *self.cell.get_or_init(|| x * self.scale)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let lv = LazyVal { cell: OnceLock::new(), scale: 4 }; assert_eq!(lv.compute(5), 20); assert_eq!(lv.compute(99), 20); }\n"
                ),
            },
            {
                "id": "c5_f17_oncelock_d3",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "fn first_nonneg(slot: &OnceLock<i32>, x: i32) -> i32 {\n"
                    "    let v = if x < 0 { 0 } else { x };\n"
                    "    *slot = v;\n"
                    "    *slot.get().unwrap()\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_nonneg(&s, 12), 12); assert_eq!(first_nonneg(&s, 55), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "fn first_nonneg(slot: &OnceLock<i32>, x: i32) -> i32 {\n"
                    "    let v = if x < 0 { 0 } else { x };\n"
                    "    *slot.get_or_init(|| v)\n"
                    "}\n"
                    "fn main() { let s = OnceLock::new(); assert_eq!(first_nonneg(&s, 12), 12); assert_eq!(first_nonneg(&s, 55), 12); }\n"
                ),
            },
            # --- Family 5.2: mem_replace_nondefault (STRICT non-Copy, non-Clone, non-Default!) ---
            {
                "id": "c5_f18_mem_replace_d1",
                "family": "mem_replace_nondefault",
                "buggy": (
                    "struct Token(i32);\n"
                    "fn swap_tok(slot: &mut Token, fresh: Token) -> Token {\n"
                    "    let old = *slot;\n"
                    "    *slot = fresh;\n"
                    "    old\n"
                    "}\n"
                    "fn main() { let mut t = Token(10); let prev = swap_tok(&mut t, Token(25)); assert_eq!(prev.0, 10); assert_eq!(t.0, 25); }\n"
                ),
                "_oracle_gold": (
                    "struct Token(i32);\n"
                    "fn swap_tok(slot: &mut Token, fresh: Token) -> Token {\n"
                    "    std::mem::replace(slot, fresh)\n"
                    "}\n"
                    "fn main() { let mut t = Token(10); let prev = swap_tok(&mut t, Token(25)); assert_eq!(prev.0, 10); assert_eq!(t.0, 25); }\n"
                ),
            },
            {
                "id": "c5_f18_mem_replace_d2",
                "family": "mem_replace_nondefault",
                "buggy": (
                    "struct Handle(usize);\n"
                    "struct Holder { cur: Handle, swaps: usize }\n"
                    "impl Holder {\n"
                    "    fn rotate(&mut self, next: Handle) -> Handle {\n"
                    "        self.swaps += 1;\n"
                    "        let prev = self.cur;\n"
                    "        self.cur = next;\n"
                    "        prev\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut h = Holder { cur: Handle(3), swaps: 0 }; let old = h.rotate(Handle(9)); assert_eq!(old.0, 3); assert_eq!(h.cur.0, 9); assert_eq!(h.swaps, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct Handle(usize);\n"
                    "struct Holder { cur: Handle, swaps: usize }\n"
                    "impl Holder {\n"
                    "    fn rotate(&mut self, next: Handle) -> Handle {\n"
                    "        self.swaps += 1;\n"
                    "        std::mem::replace(&mut self.cur, next)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut h = Holder { cur: Handle(3), swaps: 0 }; let old = h.rotate(Handle(9)); assert_eq!(old.0, 3); assert_eq!(h.cur.0, 9); assert_eq!(h.swaps, 1); }\n"
                ),
            },
            {
                "id": "c5_f18_mem_replace_d3",
                "family": "mem_replace_nondefault",
                "buggy": (
                    "enum Phase { Init, Run(i32) }\n"
                    "fn advance(p: &mut Phase, code: i32) -> Phase {\n"
                    "    let next = if code > 0 { Phase::Run(code) } else { Phase::Init };\n"
                    "    let old = *p;\n"
                    "    *p = next;\n"
                    "    old\n"
                    "}\n"
                    "fn main() { let mut p = Phase::Init; let prev = advance(&mut p, 7); assert!(matches!(prev, Phase::Init)); assert!(matches!(p, Phase::Run(7))); }\n"
                ),
                "_oracle_gold": (
                    "enum Phase { Init, Run(i32) }\n"
                    "fn advance(p: &mut Phase, code: i32) -> Phase {\n"
                    "    let next = if code > 0 { Phase::Run(code) } else { Phase::Init };\n"
                    "    std::mem::replace(p, next)\n"
                    "}\n"
                    "fn main() { let mut p = Phase::Init; let prev = advance(&mut p, 7); assert!(matches!(prev, Phase::Init)); assert!(matches!(p, Phase::Run(7))); }\n"
                ),
            },
            # --- Family 5.3: pin_box_selfref ---
            {
                "id": "c5_f19_pin_box_d1",
                "family": "pin_box_selfref",
                "buggy": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Task { _pin: PhantomPinned }\n"
                    "fn make_task() -> Pin<Box<Task>> {\n"
                    "    Pin::new(Box::new(Task { _pin: PhantomPinned }))\n"
                    "}\n"
                    "fn main() { let _t = make_task(); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Task { _pin: PhantomPinned }\n"
                    "fn make_task() -> Pin<Box<Task>> {\n"
                    "    Box::pin(Task { _pin: PhantomPinned })\n"
                    "}\n"
                    "fn main() { let _t = make_task(); }\n"
                ),
            },
            {
                "id": "c5_f19_pin_box_d2",
                "family": "pin_box_selfref",
                "buggy": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Fiber { id: u32, _pin: PhantomPinned }\n"
                    "impl Fiber {\n"
                    "    fn spawn(id: u32) -> Pin<Box<Self>> {\n"
                    "        let b = Box::new(Self { id, _pin: PhantomPinned });\n"
                    "        Pin::new(b)\n"
                    "    }\n"
                    "    fn id(&self) -> u32 { self.id }\n"
                    "}\n"
                    "fn main() { let f = Fiber::spawn(19); assert_eq!(f.id(), 19); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Fiber { id: u32, _pin: PhantomPinned }\n"
                    "impl Fiber {\n"
                    "    fn spawn(id: u32) -> Pin<Box<Self>> {\n"
                    "        Box::pin(Self { id, _pin: PhantomPinned })\n"
                    "    }\n"
                    "    fn id(&self) -> u32 { self.id }\n"
                    "}\n"
                    "fn main() { let f = Fiber::spawn(19); assert_eq!(f.id(), 19); }\n"
                ),
            },
            {
                "id": "c5_f19_pin_box_d3",
                "family": "pin_box_selfref",
                "buggy": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Coro { label: &'static str, _p: PhantomPinned }\n"
                    "fn build_coro(flag: bool) -> Pin<Box<Coro>> {\n"
                    "    let lbl = if flag { \"fast\" } else { \"slow\" };\n"
                    "    Pin::new(Box::new(Coro { label: lbl, _p: PhantomPinned }))\n"
                    "}\n"
                    "fn main() { let c = build_coro(true); assert_eq!(c.label, \"fast\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Coro { label: &'static str, _p: PhantomPinned }\n"
                    "fn build_coro(flag: bool) -> Pin<Box<Coro>> {\n"
                    "    let lbl = if flag { \"fast\" } else { \"slow\" };\n"
                    "    Box::pin(Coro { label: lbl, _p: PhantomPinned })\n"
                    "}\n"
                    "fn main() { let c = build_coro(true); assert_eq!(c.label, \"fast\"); }\n"
                ),
            },
            # --- Family 5.4: rwlock_write_guard ---
            {
                "id": "c5_f20_rwlock_d1",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn inc_rw(lock: &RwLock<i32>, d: i32) {\n"
                    "    *lock += d;\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(5); inc_rw(&r, 7); assert_eq!(*r.read().unwrap(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn inc_rw(lock: &RwLock<i32>, d: i32) {\n"
                    "    *lock.write().unwrap() += d;\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(5); inc_rw(&r, 7); assert_eq!(*r.read().unwrap(), 12); }\n"
                ),
            },
            {
                "id": "c5_f20_rwlock_d2",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Registry { items: RwLock<Vec<i32>> }\n"
                    "impl Registry {\n"
                    "    fn add(&self, v: i32) { self.items.push(v); }\n"
                    "    fn count(&self) -> usize { self.items.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let r = Registry { items: RwLock::new(Vec::new()) }; r.add(4); r.add(8); assert_eq!(r.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Registry { items: RwLock<Vec<i32>> }\n"
                    "impl Registry {\n"
                    "    fn add(&self, v: i32) { self.items.write().unwrap().push(v); }\n"
                    "    fn count(&self) -> usize { self.items.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let r = Registry { items: RwLock::new(Vec::new()) }; r.add(4); r.add(8); assert_eq!(r.count(), 2); }\n"
                ),
            },
            {
                "id": "c5_f20_rwlock_d3",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn add_evens(dst: &RwLock<i32>, xs: &[i32]) {\n"
                    "    for &x in xs {\n"
                    "        if x % 2 == 0 { *dst += x; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(1); add_evens(&r, &[1, 4, 3, 6]); assert_eq!(*r.read().unwrap(), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn add_evens(dst: &RwLock<i32>, xs: &[i32]) {\n"
                    "    for &x in xs {\n"
                    "        if x % 2 == 0 { *dst.write().unwrap() += x; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(1); add_evens(&r, &[1, 4, 3, 6]); assert_eq!(*r.read().unwrap(), 11); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "c5_f17_oncelock_gv",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct PortCfg { port: OnceLock<u16> }\n"
                    "impl PortCfg {\n"
                    "    fn get_or_set(&self, p: u16) -> u16 {\n"
                    "        *self.port = p + 1;\n"
                    "        *self.port.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = PortCfg { port: OnceLock::new() }; assert_eq!(c.get_or_set(8000), 8001); assert_eq!(c.get_or_set(9000), 8001); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct PortCfg { port: OnceLock<u16> }\n"
                    "impl PortCfg {\n"
                    "    fn get_or_set(&self, p: u16) -> u16 {\n"
                    "        *self.port.get_or_init(|| p + 1)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = PortCfg { port: OnceLock::new() }; assert_eq!(c.get_or_set(8000), 8001); assert_eq!(c.get_or_set(9000), 8001); }\n"
                ),
            },
            {
                "id": "c5_f18_mem_replace_gv",
                "family": "mem_replace_nondefault",
                "buggy": (
                    "struct Lease(u64);\n"
                    "fn renew_and_diff(cur: &mut Lease, nxt: Lease) -> (Lease, u64) {\n"
                    "    let n_val = nxt.0;\n"
                    "    let prev = *cur;\n"
                    "    *cur = nxt;\n"
                    "    let d = n_val - prev.0;\n"
                    "    (prev, d)\n"
                    "}\n"
                    "fn main() { let mut l = Lease(10); let (old, d) = renew_and_diff(&mut l, Lease(35)); assert_eq!(old.0, 10); assert_eq!(l.0, 35); assert_eq!(d, 25); }\n"
                ),
                "_oracle_gold": (
                    "struct Lease(u64);\n"
                    "fn renew_and_diff(cur: &mut Lease, nxt: Lease) -> (Lease, u64) {\n"
                    "    let n_val = nxt.0;\n"
                    "    let prev = std::mem::replace(cur, nxt);\n"
                    "    let d = n_val - prev.0;\n"
                    "    (prev, d)\n"
                    "}\n"
                    "fn main() { let mut l = Lease(10); let (old, d) = renew_and_diff(&mut l, Lease(35)); assert_eq!(old.0, 10); assert_eq!(l.0, 35); assert_eq!(d, 25); }\n"
                ),
            },
            {
                "id": "c5_f19_pin_box_gv",
                "family": "pin_box_selfref",
                "buggy": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Anchor { tag: usize, active: bool, _p: PhantomPinned }\n"
                    "fn open_anchor(tag: usize) -> Pin<Box<Anchor>> {\n"
                    "    let raw = Anchor { tag, active: true, _p: PhantomPinned };\n"
                    "    Pin::new(Box::new(raw))\n"
                    "}\n"
                    "fn main() { let a = open_anchor(8); assert_eq!(a.tag, 8); assert!(a.active); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Anchor { tag: usize, active: bool, _p: PhantomPinned }\n"
                    "fn open_anchor(tag: usize) -> Pin<Box<Anchor>> {\n"
                    "    let raw = Anchor { tag, active: true, _p: PhantomPinned };\n"
                    "    Box::pin(raw)\n"
                    "}\n"
                    "fn main() { let a = open_anchor(8); assert_eq!(a.tag, 8); assert!(a.active); }\n"
                ),
            },
            {
                "id": "c5_f20_rwlock_gv",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn add_scaled(r: &RwLock<i32>, x: i32, mult: i32) -> i32 {\n"
                    "    *r += x * mult;\n"
                    "    *r.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(2); assert_eq!(add_scaled(&r, 3, 4), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn add_scaled(r: &RwLock<i32>, x: i32, mult: i32) -> i32 {\n"
                    "    *r.write().unwrap() += x * mult;\n"
                    "    *r.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(2); assert_eq!(add_scaled(&r, 3, 4), 14); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "c5_f17_oncelock_t1",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "use std::sync::OnceLock;\n"
                    "struct Memo { val: OnceLock<i32>, offset: i32 }\n"
                    "impl Memo {\n"
                    "    fn is_ready(&self) -> bool { self.val.get().is_some() }\n"
                    "    fn fetch(&self, raw: i32) -> i32 {\n"
                    "        *self.val = raw + self.offset;\n"
                    "        *self.val.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Memo { val: OnceLock::new(), offset: 10 }; assert!(!m.is_ready()); assert_eq!(m.fetch(5), 15); assert!(m.is_ready()); assert_eq!(m.fetch(99), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::OnceLock;\n"
                    "struct Memo { val: OnceLock<i32>, offset: i32 }\n"
                    "impl Memo {\n"
                    "    fn is_ready(&self) -> bool { self.val.get().is_some() }\n"
                    "    fn fetch(&self, raw: i32) -> i32 {\n"
                    "        *self.val.get_or_init(|| raw + self.offset)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Memo { val: OnceLock::new(), offset: 10 }; assert!(!m.is_ready()); assert_eq!(m.fetch(5), 15); assert!(m.is_ready()); assert_eq!(m.fetch(99), 15); }\n"
                ),
            },
            {
                "id": "c5_f17_oncelock_t2",
                "family": "oncelock_get_or_init",
                "buggy": (
                    "mod lazy {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct Cache { pub cell: OnceLock<usize> }\n"
                    "    pub fn get_len(c: &Cache, s: &str) -> usize {\n"
                    "        *c.cell = s.len();\n"
                    "        *c.cell.get().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = lazy::Cache { cell: std::sync::OnceLock::new() }; assert_eq!(lazy::get_len(&c, \"rust\"), 4); assert_eq!(lazy::get_len(&c, \"longer_str\"), 4); }\n"
                ),
                "_oracle_gold": (
                    "mod lazy {\n"
                    "    use std::sync::OnceLock;\n"
                    "    pub struct Cache { pub cell: OnceLock<usize> }\n"
                    "    pub fn get_len(c: &Cache, s: &str) -> usize {\n"
                    "        *c.cell.get_or_init(|| s.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = lazy::Cache { cell: std::sync::OnceLock::new() }; assert_eq!(lazy::get_len(&c, \"rust\"), 4); assert_eq!(lazy::get_len(&c, \"longer_str\"), 4); }\n"
                ),
            },
            {
                "id": "c5_f18_mem_replace_t1",
                "family": "mem_replace_nondefault",
                "buggy": (
                    "enum State { Off, On(i32) }\n"
                    "struct Switch { cur: State, flips: usize }\n"
                    "impl Switch {\n"
                    "    fn flips(&self) -> usize { self.flips }\n"
                    "    fn set(&mut self, next: State) -> State {\n"
                    "        self.flips += 1;\n"
                    "        let old = self.cur;\n"
                    "        self.cur = next;\n"
                    "        old\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Switch { cur: State::On(5), flips: 0 }; let prev = s.set(State::Off); assert_eq!(s.flips(), 1); assert!(matches!(prev, State::On(5))); assert!(matches!(s.cur, State::Off)); }\n"
                ),
                "_oracle_gold": (
                    "enum State { Off, On(i32) }\n"
                    "struct Switch { cur: State, flips: usize }\n"
                    "impl Switch {\n"
                    "    fn flips(&self) -> usize { self.flips }\n"
                    "    fn set(&mut self, next: State) -> State {\n"
                    "        self.flips += 1;\n"
                    "        std::mem::replace(&mut self.cur, next)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Switch { cur: State::On(5), flips: 0 }; let prev = s.set(State::Off); assert_eq!(s.flips(), 1); assert!(matches!(prev, State::On(5))); assert!(matches!(s.cur, State::Off)); }\n"
                ),
            },
            {
                "id": "c5_f18_mem_replace_t2",
                "family": "mem_replace_nondefault",
                "buggy": (
                    "mod swap_ops {\n"
                    "    pub struct Ticket(pub u32);\n"
                    "    pub fn exchange(slot: &mut Ticket, next: Ticket) -> Ticket {\n"
                    "        let prev = *slot;\n"
                    "        *slot = next;\n"
                    "        prev\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = swap_ops::Ticket(11); let old = swap_ops::exchange(&mut t, swap_ops::Ticket(22)); assert_eq!(old.0, 11); assert_eq!(t.0, 22); }\n"
                ),
                "_oracle_gold": (
                    "mod swap_ops {\n"
                    "    pub struct Ticket(pub u32);\n"
                    "    pub fn exchange(slot: &mut Ticket, next: Ticket) -> Ticket {\n"
                    "        std::mem::replace(slot, next)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = swap_ops::Ticket(11); let old = swap_ops::exchange(&mut t, swap_ops::Ticket(22)); assert_eq!(old.0, 11); assert_eq!(t.0, 22); }\n"
                ),
            },
            {
                "id": "c5_f19_pin_box_t1",
                "family": "pin_box_selfref",
                "buggy": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Engine { rev: u16, tag: &'static str, _p: PhantomPinned }\n"
                    "impl Engine {\n"
                    "    fn tag(&self) -> &'static str { self.tag }\n"
                    "    fn boot(rev: u16, tag: &'static str) -> Pin<Box<Self>> {\n"
                    "        Pin::new(Box::new(Self { rev, tag, _p: PhantomPinned }))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = Engine::boot(4, \"v4\"); assert_eq!(e.rev, 4); assert_eq!(e.tag(), \"v4\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomPinned;\n"
                    "use std::pin::Pin;\n"
                    "struct Engine { rev: u16, tag: &'static str, _p: PhantomPinned }\n"
                    "impl Engine {\n"
                    "    fn tag(&self) -> &'static str { self.tag }\n"
                    "    fn boot(rev: u16, tag: &'static str) -> Pin<Box<Self>> {\n"
                    "        Box::pin(Self { rev, tag, _p: PhantomPinned })\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = Engine::boot(4, \"v4\"); assert_eq!(e.rev, 4); assert_eq!(e.tag(), \"v4\"); }\n"
                ),
            },
            {
                "id": "c5_f19_pin_box_t2",
                "family": "pin_box_selfref",
                "buggy": (
                    "mod pinned {\n"
                    "    use std::marker::PhantomPinned;\n"
                    "    use std::pin::Pin;\n"
                    "    pub struct Node { pub id: i32, _p: PhantomPinned }\n"
                    "    pub fn create(id: i32) -> Pin<Box<Node>> {\n"
                    "        let n = Node { id, _p: PhantomPinned };\n"
                    "        Pin::new(Box::new(n))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = pinned::create(33); assert_eq!(n.id, 33); }\n"
                ),
                "_oracle_gold": (
                    "mod pinned {\n"
                    "    use std::marker::PhantomPinned;\n"
                    "    use std::pin::Pin;\n"
                    "    pub struct Node { pub id: i32, _p: PhantomPinned }\n"
                    "    pub fn create(id: i32) -> Pin<Box<Node>> {\n"
                    "        let n = Node { id, _p: PhantomPinned };\n"
                    "        Box::pin(n)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = pinned::create(33); assert_eq!(n.id, 33); }\n"
                ),
            },
            {
                "id": "c5_f20_rwlock_t1",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Gauge { val: RwLock<i32>, limit: i32 }\n"
                    "impl Gauge {\n"
                    "    fn read(&self) -> i32 { *self.val.read().unwrap() }\n"
                    "    fn bump_capped(&self, d: i32) {\n"
                    "        let step = if d > self.limit { self.limit } else { d };\n"
                    "        *self.val += step;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = Gauge { val: RwLock::new(5), limit: 4 }; g.bump_capped(9); assert_eq!(g.read(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Gauge { val: RwLock<i32>, limit: i32 }\n"
                    "impl Gauge {\n"
                    "    fn read(&self) -> i32 { *self.val.read().unwrap() }\n"
                    "    fn bump_capped(&self, d: i32) {\n"
                    "        let step = if d > self.limit { self.limit } else { d };\n"
                    "        *self.val.write().unwrap() += step;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = Gauge { val: RwLock::new(5), limit: 4 }; g.bump_capped(9); assert_eq!(g.read(), 9); }\n"
                ),
            },
            {
                "id": "c5_f20_rwlock_t2",
                "family": "rwlock_write_guard",
                "buggy": (
                    "mod shared_log {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Hub { pub entries: RwLock<Vec<i32>> }\n"
                    "    pub fn record_nonzero(h: &Hub, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x != 0 { h.entries.push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = shared_log::Hub { entries: std::sync::RwLock::new(Vec::new()) }; shared_log::record_nonzero(&h, &[0, 3, 0, 7]); assert_eq!(*h.entries.read().unwrap(), vec![3, 7]); }\n"
                ),
                "_oracle_gold": (
                    "mod shared_log {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Hub { pub entries: RwLock<Vec<i32>> }\n"
                    "    pub fn record_nonzero(h: &Hub, xs: &[i32]) {\n"
                    "        for &x in xs {\n"
                    "            if x != 0 { h.entries.write().unwrap().push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = shared_log::Hub { entries: std::sync::RwLock::new(Vec::new()) }; shared_log::record_nonzero(&h, &[0, 3, 0, 7]); assert_eq!(*h.entries.read().unwrap(), vec![3, 7]); }\n"
                ),
            },
        ],
    },
}

# 6 Completely Disjoint Untrained OOD Rust Families (ZERO fix-mechanism overlap with Cycles 1..5!)
RAW_V8_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v8_u01_cell_get_set",
        "family": "cell_get_set",
        "buggy": (
            "use std::cell::Cell;\n"
            "struct Counter { n: Cell<i32> }\n"
            "impl Counter {\n"
            "    fn add(&self, k: i32) { self.n += k; }\n"
            "    fn get(&self) -> i32 { self.n.get() }\n"
            "}\n"
            "fn main() { let c = Counter { n: Cell::new(4) }; c.add(9); assert_eq!(c.get(), 13); }\n"
        ),
        "_oracle_gold": (
            "use std::cell::Cell;\n"
            "struct Counter { n: Cell<i32> }\n"
            "impl Counter {\n"
            "    fn add(&self, k: i32) { self.n.set(self.n.get() + k); }\n"
            "    fn get(&self) -> i32 { self.n.get() }\n"
            "}\n"
            "fn main() { let c = Counter { n: Cell::new(4) }; c.add(9); assert_eq!(c.get(), 13); }\n"
        ),
    },
    {
        "id": "v8_u02_option_ok_or",
        "family": "option_ok_or_result",
        "buggy": (
            "fn first_gt(xs: &[i32], lo: i32) -> Result<i32, &'static str> {\n"
            "    let v = xs.iter().copied().find(|x| *x > lo)?;\n"
            "    Ok(v)\n"
            "}\n"
            "fn main() { assert_eq!(first_gt(&[1, 6, 9], 4), Ok(6)); assert!(first_gt(&[1, 2], 4).is_err()); }\n"
        ),
        "_oracle_gold": (
            "fn first_gt(xs: &[i32], lo: i32) -> Result<i32, &'static str> {\n"
            "    let v = xs.iter().copied().find(|x| *x > lo).ok_or(\"missing\")?;\n"
            "    Ok(v)\n"
            "}\n"
            "fn main() { assert_eq!(first_gt(&[1, 6, 9], 4), Ok(6)); assert!(first_gt(&[1, 2], 4).is_err()); }\n"
        ),
    },
    {
        "id": "v8_u03_vec_drain_owned",
        "family": "vec_drain_owned",
        "buggy": (
            "struct Pile { items: Vec<i32> }\n"
            "impl Pile {\n"
            "    fn consume_sum(&mut self) -> i32 {\n"
            "        let mut s = 0;\n"
            "        for x in self.items { s += x; }\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { let mut p = Pile { items: vec![3, 7, 10] }; assert_eq!(p.consume_sum(), 20); assert!(p.items.is_empty()); }\n"
        ),
        "_oracle_gold": (
            "struct Pile { items: Vec<i32> }\n"
            "impl Pile {\n"
            "    fn consume_sum(&mut self) -> i32 {\n"
            "        let mut s = 0;\n"
            "        for x in self.items.drain(..) { s += x; }\n"
            "        s\n"
            "    }\n"
            "}\n"
            "fn main() { let mut p = Pile { items: vec![3, 7, 10] }; assert_eq!(p.consume_sum(), 20); assert!(p.items.is_empty()); }\n"
        ),
    },
    {
        "id": "v8_u04_string_push_str",
        "family": "string_push_str_ref",
        "buggy": (
            "fn concat_sep(a: &str, b: &str) -> String {\n"
            "    let mut s = String::from(a);\n"
            "    s.push(':');\n"
            "    s.push(b);\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(concat_sep(\"k\", \"v\"), \"k:v\"); }\n"
        ),
        "_oracle_gold": (
            "fn concat_sep(a: &str, b: &str) -> String {\n"
            "    let mut s = String::from(a);\n"
            "    s.push(':');\n"
            "    s.push_str(b);\n"
            "    s\n"
            "}\n"
            "fn main() { assert_eq!(concat_sep(\"k\", \"v\"), \"k:v\"); }\n"
        ),
    },
    {
        "id": "v8_u05_str_parse_turbofish",
        "family": "str_parse_turbofish",
        "buggy": (
            "fn parse_triple(raw: &str) -> i32 {\n"
            "    let n = raw.parse().unwrap();\n"
            "    n * 3\n"
            "}\n"
            "fn main() { assert_eq!(parse_triple(\"14\"), 42); }\n"
        ),
        "_oracle_gold": (
            "fn parse_triple(raw: &str) -> i32 {\n"
            "    let n: i32 = raw.parse().unwrap();\n"
            "    n * 3\n"
            "}\n"
            "fn main() { assert_eq!(parse_triple(\"14\"), 42); }\n"
        ),
    },
    {
        "id": "v8_u06_option_take_noncopy",
        "family": "option_take_noncopy",
        "buggy": (
            "struct Key(i32);\n"
            "struct Safe { item: Option<Key> }\n"
            "impl Safe {\n"
            "    fn unlock(&mut self) -> Option<Key> {\n"
            "        self.item\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = Safe { item: Some(Key(5)) }; assert_eq!(s.unlock().unwrap().0, 5); assert!(s.item.is_none()); }\n"
        ),
        "_oracle_gold": (
            "struct Key(i32);\n"
            "struct Safe { item: Option<Key> }\n"
            "impl Safe {\n"
            "    fn unlock(&mut self) -> Option<Key> {\n"
            "        self.item.take()\n"
            "    }\n"
            "}\n"
            "fn main() { let mut s = Safe { item: Some(Key(5)) }; assert_eq!(s.unlock().unwrap().0, 5); assert!(s.item.is_none()); }\n"
        ),
    },
]

# 12 Dedicated Unlabeled Rust Calibration Snippets for Dual-KL Self-Distillation ONLY
# Strictly disjoint from NEARMISS, IMMORTAL, UNSEEN_OFFTOPIC, GATE_VAL, HELD_OUT_TEST, and OOD_UNTRAINED!
DEDICATED_KL_RUST_CALIB: List[Tuple[str, str]] = [
    (
        "fn inc_val() -> i32 { let x = 5; x = x + 1; x }\nfn main() { assert_eq!(inc_val(), 6); }",
        "error[E0384]: cannot assign twice to immutable variable `x`",
    ),
    (
        "fn add_one(v: &mut i32) { *v += 1; }\nfn main() { let n = 3; add_one(&mut n); assert_eq!(n, 4); }",
        "error[E0596]: cannot borrow `n` as mutable, as it is not declared as mutable",
    ),
    (
        "struct Pt { x: i32, y: i32 }\nimpl Pt { fn shift(&mut self, dx: i32) { self.x += dx; } }\nfn main() { let p = Pt { x: 1, y: 2 }; p.shift(4); }",
        "error[E0596]: cannot borrow `p` as mutable, as it is not declared as mutable",
    ),
    (
        "struct Pair { a: i32, b: i32 }\nimpl Pair { fn sum(&self) -> i32 { self.a + self.b } }\nfn main() { let p = Pair { a: 2, b: 5 }; let s: String = p.sum(); }",
        "error[E0308]: mismatched types: expected `String`, found `i32`",
    ),
    (
        "struct Tick { n: usize }\nimpl Tick { fn step(&self) { self.n += 1; } }\nfn main() { let mut t = Tick { n: 0 }; t.step(); }",
        "error[E0594]: cannot assign to `self.n`, which is behind a `&` reference",
    ),
    (
        "struct Bag { xs: Vec<i32> }\nimpl Bag { fn head(&self) -> i32 { self.xs.first() } }\nfn main() { let b = Bag { xs: vec![1, 2] }; assert_eq!(b.head(), 1); }",
        "error[E0308]: mismatched types: expected `i32`, found `Option<&i32>`",
    ),
    (
        'enum Mode { Up, Down }\nfn name(m: Mode) -> &\'static str { match m { Mode::Up => "up" } }\nfn main() { assert_eq!(name(Mode::Up), "up"); }',
        "error[E0004]: non-exhaustive patterns: `Mode::Down` not covered",
    ),
    (
        "fn double_vec(xs: &[i32]) -> Vec<i32> { let out = Vec::new(); for &x in xs { out.push(x * 2); } out }\nfn main() { assert_eq!(double_vec(&[1, 2]), vec![2, 4]); }",
        "error[E0596]: cannot borrow `out` as mutable, as it is not declared as mutable",
    ),
    (
        "fn greet(s: String) -> usize { let a = s; s.len() + a.len() }\nfn main() { assert_eq!(greet(String::from(\"hi\")), 4); }",
        "error[E0382]: borrow of moved value: `s`",
    ),
    (
        "fn ret_sum(a: i32, b: i32) -> i32 { a + b; }\nfn main() { assert_eq!(ret_sum(2, 3), 5); }",
        "error[E0308]: mismatched types: expected `i32`, found `()`",
    ),
    (
        "fn check_pos(x: i32) -> bool { if x > 0 { true } }\nfn main() { assert!(check_pos(1)); }",
        "error[E0317]: `if` may be missing an `else` clause",
    ),
    (
        "struct Box2 { a: i32 }\nfn mk() -> Box2 { Box2 { a: 1, b: 2 } }\nfn main() { let _ = mk(); }",
        "error[E0560]: struct `Box2` has no field named `b`",
    ),
]


def _verify_one(item: Dict[str, str], cycle: int, tmpdir: Path) -> Dict:
    tid = item["id"]
    buggy = item["buggy"]
    gold = item["_oracle_gold"]
    req_asserts = extract_main_asserts(buggy)
    req_main_norm = extract_main_body_norm(buggy)
    req_helpers = extract_required_helper_calls(buggy)
    req_markers = extract_v7_type_markers(buggy)

    ok_b, st_b, err_b = compile_and_run_verified(buggy, tmpdir, f"v8_{tid}_bug")
    assert (not ok_b) and st_b == "compile", f"V8 {tid} buggy must fail compile, got {st_b}: {err_b}"
    codes = extract_error_codes(err_b)
    assert codes, f"V8 {tid} has no E0xxx code: {err_b}"

    ok_g, st_g, err_g = compile_and_run_verified(
        gold,
        tmpdir,
        f"v8_{tid}_gold",
        required_asserts=req_asserts,
        required_main_norm=req_main_norm,
        required_helper_calls=req_helpers,
        required_type_markers=req_markers,
    )
    assert ok_g, f"V8 {tid} gold failed dual-bwrap+sentinel ({st_g}): {err_g}"

    return {
        "id": tid,
        "cycle": cycle,
        "family": item["family"],
        "buggy_src": buggy,
        "rustc_err": concise_rustc_diag(err_b, max_lines=20),
        "rustc_full_err": err_b,
        "error_codes": codes,
        "required_asserts": req_asserts,
        "required_main_norm": req_main_norm,
        "required_helper_calls": req_helpers,
        "required_type_markers": req_markers,
    }


def load_verified_v8_benchmark(tmpdir: Path) -> Dict:
    """Verify all 126 V8 tasks under dual-bwrap+sentinel, assert 0% skeleton overlap, and strip `_oracle_gold`."""
    all_raw = {**RAW_V8_CYCLES_1_TO_3, **RAW_V8_CYCLES_4_TO_5}
    cycles: Dict[int, Dict[str, List[Dict]]] = {}
    all_disc: List[Dict] = []
    all_gv: List[Dict] = []
    all_test: List[Dict] = []

    for cyc in (1, 2, 3, 4, 5):
        cycles[cyc] = {}
        for split in ("discover", "gate_val", "test"):
            verified_list = [_verify_one(it, cyc, tmpdir) for it in all_raw[cyc][split]]
            cycles[cyc][split] = verified_list
            if split == "discover":
                all_disc.extend(verified_list)
            elif split == "gate_val":
                all_gv.extend(verified_list)
            else:
                all_test.extend(verified_list)

    ood_untrained = [_verify_one(it, 0, tmpdir) for it in RAW_V8_OOD_UNTRAINED]

    # Assert 0 duplicate IDs
    all_tasks = all_disc + all_gv + all_test + ood_untrained
    ids = [t["id"] for t in all_tasks]
    assert len(ids) == len(set(ids)), "Duplicate task ID in V8 benchmark!"

    # Assert 0 family overlap across cycles and OOD_UNTRAINED
    seen_fams = set()
    for cyc in (1, 2, 3, 4, 5):
        cf = {t["family"] for t in cycles[cyc]["discover"]}
        assert not (cf & seen_fams), f"Cycle {cyc} overlaps prior families: {cf & seen_fams}"
        seen_fams |= cf
    u_fams = {t["family"] for t in ood_untrained}
    assert not (u_fams & seen_fams), f"Untrained overlaps trained families: {u_fams & seen_fams}"

    # Assert 0% normalized skeleton overlap between DISCOVER and (GATE_VAL + HELD_OUT_TEST + OOD_UNTRAINED)!
    n_ov_gv, ov_gv = verify_zero_skeleton_overlap(all_disc, all_gv)
    n_ov_test, ov_test = verify_zero_skeleton_overlap(all_disc, all_test)
    n_ov_un, ov_un = verify_zero_skeleton_overlap(all_disc, ood_untrained)
    assert n_ov_gv == 0, f"GATE_VAL skeleton overlap with DISCOVER: {ov_gv}"
    assert n_ov_test == 0, f"HELD_OUT_TEST skeleton overlap with DISCOVER: {ov_test}"
    assert n_ov_un == 0, f"OOD_UNTRAINED skeleton overlap with DISCOVER: {ov_un}"

    # Also check GATE_VAL vs HELD_OUT_TEST skeleton overlap == 0!
    n_ov_gvt, ov_gvt = verify_zero_skeleton_overlap(all_gv, all_test)
    assert n_ov_gvt == 0, f"HELD_OUT_TEST skeleton overlap with GATE_VAL: {ov_gvt}"

    # Verify all 126 task skeletons are pairwise unique across the entire benchmark!
    skels = [normalize_rust_skeleton(t["buggy_src"]) for t in all_tasks]
    dup_skels = []
    seen_sk: Dict[str, str] = {}
    for t, sk in zip(all_tasks, skels):
        if sk in seen_sk:
            dup_skels.append((seen_sk[sk], t["id"]))
        else:
            seen_sk[sk] = t["id"]
    assert not dup_skels, f"Pairwise duplicate skeletons inside V8: {dup_skels}"

    return {
        "cycles": cycles,
        "all_discover": all_disc,
        "all_gate_val": all_gv,
        "all_test": all_test,
        "ood_untrained": ood_untrained,
        "skeleton_checks": {
            "discover_vs_gate_val": n_ov_gv,
            "discover_vs_held_out_test": n_ov_test,
            "discover_vs_ood_untrained": n_ov_un,
            "gate_val_vs_held_out_test": n_ov_gvt,
            "total_unique_skeletons": len(seen_sk),
            "total_tasks": len(all_tasks),
        },
    }
