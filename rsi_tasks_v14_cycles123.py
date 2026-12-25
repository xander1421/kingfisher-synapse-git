"""100% Virgin 5-Cycle Benchmark — Cycles 1 to 3 (`rsi_tasks_v14_cycles123.py`).

12 distinct Rust error families across Cycles 1, 2, 3 (84 tasks here: 36 DISCOVER, 24 GATE_VAL [8/cycle], 24 HELD_OUT_TEST).
Programmatically checked for:
  - `154 / 154` pairwise-unique normalized AST skeletons within V14
  - `0 / 154` overlap against ALL `828` tasks in `V8 + V9 + V10 + V11 + V12 + V13`!
"""
from __future__ import annotations

from typing import Dict, List

RAW_V14_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Interior Mutability & Single-Element Slices (4 families)
    # =========================================================================
    1: {
        "discover": [
            {
                "id": "v14_c1_f01_refcell_mut_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn collect_odd_sq(out: &RefCell<Vec<i32>>, xs: &[i32]) -> usize {\n"
                    "    for &v in xs { if v % 2 != 0 { out.push(v * v); } }\n"
                    "    out.borrow().len()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(Vec::new()); assert_eq!(collect_odd_sq(&v, &[2, 3, 4, 5]), 2); assert_eq!(*v.borrow(), vec![9, 25]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn collect_odd_sq(out: &RefCell<Vec<i32>>, xs: &[i32]) -> usize {\n"
                    "    for &v in xs { if v % 2 != 0 { out.borrow_mut().push(v * v); } }\n"
                    "    out.borrow().len()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(Vec::new()); assert_eq!(collect_odd_sq(&v, &[2, 3, 4, 5]), 2); assert_eq!(*v.borrow(), vec![9, 25]); }\n"
                ),
            },
            {
                "id": "v14_c1_f01_refcell_mut_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct TagLog { buf: RefCell<String>, pfx: &'static str, lim: usize }\n"
                    "impl TagLog {\n"
                    "    fn record(&self, msg: &str) -> usize {\n"
                    "        if self.buf.borrow().len() < self.lim {\n"
                    "            self.buf.push_str(self.pfx);\n"
                    "            self.buf.borrow_mut().push_str(msg);\n"
                    "        }\n"
                    "        self.buf.borrow().len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TagLog { buf: RefCell::new(String::new()), pfx: \"#\", lim: 8 }; assert_eq!(t.record(\"ok\"), 3); assert_eq!(*t.buf.borrow(), \"#ok\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct TagLog { buf: RefCell<String>, pfx: &'static str, lim: usize }\n"
                    "impl TagLog {\n"
                    "    fn record(&self, msg: &str) -> usize {\n"
                    "        if self.buf.borrow().len() < self.lim {\n"
                    "            self.buf.borrow_mut().push_str(self.pfx);\n"
                    "            self.buf.borrow_mut().push_str(msg);\n"
                    "        }\n"
                    "        self.buf.borrow().len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TagLog { buf: RefCell::new(String::new()), pfx: \"#\", lim: 8 }; assert_eq!(t.record(\"ok\"), 3); assert_eq!(*t.buf.borrow(), \"#ok\"); }\n"
                ),
            },
            {
                "id": "v14_c1_f01_refcell_mut_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn sort_and_trim(v: &RefCell<Vec<i32>>, keep: usize) -> i32 {\n"
                    "    v.sort();\n"
                    "    v.borrow_mut().truncate(keep);\n"
                    "    v.borrow().iter().sum()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![9, 2, 5, 1]); assert_eq!(sort_and_trim(&v, 2), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn sort_and_trim(v: &RefCell<Vec<i32>>, keep: usize) -> i32 {\n"
                    "    v.borrow_mut().sort();\n"
                    "    v.borrow_mut().truncate(keep);\n"
                    "    v.borrow().iter().sum()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![9, 2, 5, 1]); assert_eq!(sort_and_trim(&v, 2), 3); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_d1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn sum_gt_refcell(xs: &RefCell<Vec<i32>>, lo: i32) -> i32 {\n"
                    "    xs.iter().copied().filter(|&v| v > lo).sum()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![2, 8, 3, 9]); assert_eq!(sum_gt_refcell(&v, 4), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn sum_gt_refcell(xs: &RefCell<Vec<i32>>, lo: i32) -> i32 {\n"
                    "    xs.borrow().iter().copied().filter(|&v| v > lo).sum()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![2, 8, 3, 9]); assert_eq!(sum_gt_refcell(&v, 4), 17); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_d2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct NameMatch { raw: RefCell<String>, pfx: &'static str, sfx: &'static str }\n"
                    "impl NameMatch {\n"
                    "    fn valid(&self) -> bool { self.raw.starts_with(self.pfx) && self.raw.borrow().ends_with(self.sfx) }\n"
                    "}\n"
                    "fn main() { let n = NameMatch { raw: RefCell::new(String::from(\"kf_14.rs\")), pfx: \"kf_\", sfx: \".rs\" }; assert!(n.valid()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct NameMatch { raw: RefCell<String>, pfx: &'static str, sfx: &'static str }\n"
                    "impl NameMatch {\n"
                    "    fn valid(&self) -> bool { self.raw.borrow().starts_with(self.pfx) && self.raw.borrow().ends_with(self.sfx) }\n"
                    "}\n"
                    "fn main() { let n = NameMatch { raw: RefCell::new(String::from(\"kf_14.rs\")), pfx: \"kf_\", sfx: \".rs\" }; assert!(n.valid()); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_d3",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn first_plus_last(v: &RefCell<Vec<u32>>, bias: u32) -> u32 {\n"
                    "    let a = v.first().copied().unwrap_or(0);\n"
                    "    let b = v.borrow().last().copied().unwrap_or(0);\n"
                    "    a + b + bias\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![4, 1, 7]); assert_eq!(first_plus_last(&v, 2), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn first_plus_last(v: &RefCell<Vec<u32>>, bias: u32) -> u32 {\n"
                    "    let a = v.borrow().first().copied().unwrap_or(0);\n"
                    "    let b = v.borrow().last().copied().unwrap_or(0);\n"
                    "    a + b + bias\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![4, 1, 7]); assert_eq!(first_plus_last(&v, 2), 13); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_d1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn step_cell(c: &Cell<i32>, a: i32, b: i32) -> i32 {\n"
                    "    *c += a * b;\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(5); assert_eq!(step_cell(&c, 3, 4), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn step_cell(c: &Cell<i32>, a: i32, b: i32) -> i32 {\n"
                    "    c.set(c.get() + a * b);\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(5); assert_eq!(step_cell(&c, 3, 4), 17); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_d2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct FuelGauge { liters: Cell<u32>, max_l: u32 }\n"
                    "impl FuelGauge {\n"
                    "    fn refill(&self, add: u32) -> u32 {\n"
                    "        let delta = add.min(self.max_l - self.liters.get());\n"
                    "        *self.liters += delta;\n"
                    "        self.liters.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FuelGauge { liters: Cell::new(7), max_l: 10 }; assert_eq!(f.refill(5), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct FuelGauge { liters: Cell<u32>, max_l: u32 }\n"
                    "impl FuelGauge {\n"
                    "    fn refill(&self, add: u32) -> u32 {\n"
                    "        let delta = add.min(self.max_l - self.liters.get());\n"
                    "        self.liters.set(self.liters.get() + delta);\n"
                    "        self.liters.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FuelGauge { liters: Cell::new(7), max_l: 10 }; assert_eq!(f.refill(5), 10); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_d3",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn add_pairs_cell(c: &Cell<i32>, pairs: &[(i32, i32)]) -> i32 {\n"
                    "    for &(a, b) in pairs { *c += a + b; }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(1); assert_eq!(add_pairs_cell(&c, &[(2, 3), (4, 5)]), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn add_pairs_cell(c: &Cell<i32>, pairs: &[(i32, i32)]) -> i32 {\n"
                    "    for &(a, b) in pairs { c.set(c.get() + a + b); }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(1); assert_eq!(add_pairs_cell(&c, &[(2, 3), (4, 5)]), 15); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn xor_slice(xs: &[u8]) -> u8 { xs.iter().fold(0, |a, &b| a ^ b) }\n"
                    "fn eval_byte(b: &u8, mask: u8) -> u8 {\n"
                    "    let s: &[u8] = b;\n"
                    "    xor_slice(s) ^ mask\n"
                    "}\n"
                    "fn main() { let x = 0b1010u8; assert_eq!(eval_byte(&x, 0b0011), 0b1001); }\n"
                ),
                "_oracle_gold": (
                    "fn xor_slice(xs: &[u8]) -> u8 { xs.iter().fold(0, |a, &b| a ^ b) }\n"
                    "fn eval_byte(b: &u8, mask: u8) -> u8 {\n"
                    "    let s: &[u8] = std::slice::from_ref(b);\n"
                    "    xor_slice(s) ^ mask\n"
                    "}\n"
                    "fn main() { let x = 0b1010u8; assert_eq!(eval_byte(&x, 0b0011), 0b1001); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct SingleSlot { item: i32, valid: bool, bias: i32 }\n"
                    "impl SingleSlot {\n"
                    "    fn as_items(&self) -> &[i32] { if self.valid { &self.item } else { &[] } }\n"
                    "    fn value(&self) -> i32 { self.as_items().first().copied().unwrap_or(0) + self.bias }\n"
                    "}\n"
                    "fn main() { let s = SingleSlot { item: 11, valid: true, bias: 4 }; assert_eq!(s.value(), 15); }\n"
                ),
                "_oracle_gold": (
                    "struct SingleSlot { item: i32, valid: bool, bias: i32 }\n"
                    "impl SingleSlot {\n"
                    "    fn as_items(&self) -> &[i32] { if self.valid { std::slice::from_ref(&self.item) } else { &[] } }\n"
                    "    fn value(&self) -> i32 { self.as_items().first().copied().unwrap_or(0) + self.bias }\n"
                    "}\n"
                    "fn main() { let s = SingleSlot { item: 11, valid: true, bias: 4 }; assert_eq!(s.value(), 15); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn select_slice<'a>(primary: &'a [i32], def: &'a i32, use_def: bool) -> &'a [i32] {\n"
                    "    if use_def || primary.is_empty() { def } else { primary }\n"
                    "}\n"
                    "fn main() { let d = 8; assert_eq!(select_slice(&[1, 2], &d, true), &[8]); assert_eq!(select_slice(&[1, 2], &d, false), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn select_slice<'a>(primary: &'a [i32], def: &'a i32, use_def: bool) -> &'a [i32] {\n"
                    "    if use_def || primary.is_empty() { std::slice::from_ref(def) } else { primary }\n"
                    "}\n"
                    "fn main() { let d = 8; assert_eq!(select_slice(&[1, 2], &d, true), &[8]); assert_eq!(select_slice(&[1, 2], &d, false), &[1, 2]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v14_c1_f01_refcell_mut_gv1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct NotePad { lines: RefCell<Vec<u8>>, xor_k: u8 }\n"
                    "impl NotePad {\n"
                    "    fn write_all(&self, xs: &[u8]) { for &x in xs { self.lines.push(x ^ self.xor_k); } }\n"
                    "}\n"
                    "fn main() { let n = NotePad { lines: RefCell::new(Vec::new()), xor_k: 1 }; n.write_all(&[2, 5]); assert_eq!(*n.lines.borrow(), vec![3, 4]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct NotePad { lines: RefCell<Vec<u8>>, xor_k: u8 }\n"
                    "impl NotePad {\n"
                    "    fn write_all(&self, xs: &[u8]) { for &x in xs { self.lines.borrow_mut().push(x ^ self.xor_k); } }\n"
                    "}\n"
                    "fn main() { let n = NotePad { lines: RefCell::new(Vec::new()), xor_k: 1 }; n.write_all(&[2, 5]); assert_eq!(*n.lines.borrow(), vec![3, 4]); }\n"
                ),
            },
            {
                "id": "v14_c1_f01_refcell_mut_gv2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn push_if_nonempty(dst: &RefCell<String>, a: &str, b: &str) {\n"
                    "    if !a.is_empty() { dst.push_str(a); }\n"
                    "    if !b.is_empty() { dst.borrow_mut().push_str(b); }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); push_if_nonempty(&s, \"kf\", \"14\"); assert_eq!(*s.borrow(), \"kf14\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn push_if_nonempty(dst: &RefCell<String>, a: &str, b: &str) {\n"
                    "    if !a.is_empty() { dst.borrow_mut().push_str(a); }\n"
                    "    if !b.is_empty() { dst.borrow_mut().push_str(b); }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); push_if_nonempty(&s, \"kf\", \"14\"); assert_eq!(*s.borrow(), \"kf14\"); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_gv1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct VecView { xs: RefCell<Vec<i32>>, add: i32 }\n"
                    "impl VecView {\n"
                    "    fn sum_plus(&self) -> i32 { self.xs.iter().sum::<i32>() + self.add }\n"
                    "}\n"
                    "fn main() { let v = VecView { xs: RefCell::new(vec![3, 5, 2]), add: 4 }; assert_eq!(v.sum_plus(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct VecView { xs: RefCell<Vec<i32>>, add: i32 }\n"
                    "impl VecView {\n"
                    "    fn sum_plus(&self) -> i32 { self.xs.borrow().iter().sum::<i32>() + self.add }\n"
                    "}\n"
                    "fn main() { let v = VecView { xs: RefCell::new(vec![3, 5, 2]), add: 4 }; assert_eq!(v.sum_plus(), 14); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_gv2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn has_digit(s: &RefCell<String>) -> bool {\n"
                    "    s.chars().any(|c| c.is_ascii_digit())\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::from(\"v14\")); assert!(has_digit(&s)); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn has_digit(s: &RefCell<String>) -> bool {\n"
                    "    s.borrow().chars().any(|c| c.is_ascii_digit())\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::from(\"v14\")); assert!(has_digit(&s)); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_gv1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct StepAcc { val: Cell<i32>, step: i32, active: bool }\n"
                    "impl StepAcc {\n"
                    "    fn tick(&self) -> i32 { if self.active { *self.val += self.step; } self.val.get() }\n"
                    "}\n"
                    "fn main() { let s = StepAcc { val: Cell::new(2), step: 6, active: true }; assert_eq!(s.tick(), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct StepAcc { val: Cell<i32>, step: i32, active: bool }\n"
                    "impl StepAcc {\n"
                    "    fn tick(&self) -> i32 { if self.active { self.val.set(self.val.get() + self.step); } self.val.get() }\n"
                    "}\n"
                    "fn main() { let s = StepAcc { val: Cell::new(2), step: 6, active: true }; assert_eq!(s.tick(), 8); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_gv2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn accum_even_cell(c: &Cell<u32>, xs: &[u32], bias: u32) -> u32 {\n"
                    "    for &x in xs { if x % 2 == 0 { *c += x + bias; } }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(0); assert_eq!(accum_even_cell(&c, &[1, 4, 3, 6], 1), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn accum_even_cell(c: &Cell<u32>, xs: &[u32], bias: u32) -> u32 {\n"
                    "    for &x in xs { if x % 2 == 0 { c.set(c.get() + x + bias); } }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(0); assert_eq!(accum_even_cell(&c, &[1, 4, 3, 6], 1), 12); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_gv1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct FlagElem { elem: u32, on: bool, scale: u32 }\n"
                    "impl FlagElem {\n"
                    "    fn slice(&self) -> &[u32] { match self.on { true => &self.elem, false => &[] } }\n"
                    "    fn score(&self) -> u32 { self.slice().iter().sum::<u32>() * self.scale }\n"
                    "}\n"
                    "fn main() { let f = FlagElem { elem: 9, on: true, scale: 2 }; assert_eq!(f.score(), 18); }\n"
                ),
                "_oracle_gold": (
                    "struct FlagElem { elem: u32, on: bool, scale: u32 }\n"
                    "impl FlagElem {\n"
                    "    fn slice(&self) -> &[u32] { match self.on { true => std::slice::from_ref(&self.elem), false => &[] } }\n"
                    "    fn score(&self) -> u32 { self.slice().iter().sum::<u32>() * self.scale }\n"
                    "}\n"
                    "fn main() { let f = FlagElem { elem: 9, on: true, scale: 2 }; assert_eq!(f.score(), 18); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_gv2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn min_elem(xs: &[i32]) -> i32 { xs.iter().copied().min().unwrap_or(0) }\n"
                    "fn eval_one(x: &i32, k: i32) -> i32 { min_elem(x) * k }\n"
                    "fn main() { let v = 7; assert_eq!(eval_one(&v, 3), 21); }\n"
                ),
                "_oracle_gold": (
                    "fn min_elem(xs: &[i32]) -> i32 { xs.iter().copied().min().unwrap_or(0) }\n"
                    "fn eval_one(x: &i32, k: i32) -> i32 { min_elem(std::slice::from_ref(x)) * k }\n"
                    "fn main() { let v = 7; assert_eq!(eval_one(&v, 3), 21); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v14_c1_f01_refcell_mut_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod log_cell {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Journal { nums: RefCell<Vec<u32>>, bias: u32, cap: usize }\n"
                    "    impl Journal {\n"
                    "        pub fn new(bias: u32, cap: usize) -> Self { Self { nums: RefCell::new(Vec::new()), bias, cap } }\n"
                    "        pub fn append(&self, x: u32) { if self.nums.borrow().len() < self.cap { self.nums.push(x + self.bias); } }\n"
                    "        pub fn total(&self) -> u32 { self.nums.borrow().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = log_cell::Journal::new(2, 3); j.append(4); j.append(8); assert_eq!(j.total(), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod log_cell {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Journal { nums: RefCell<Vec<u32>>, bias: u32, cap: usize }\n"
                    "    impl Journal {\n"
                    "        pub fn new(bias: u32, cap: usize) -> Self { Self { nums: RefCell::new(Vec::new()), bias, cap } }\n"
                    "        pub fn append(&self, x: u32) { if self.nums.borrow().len() < self.cap { self.nums.borrow_mut().push(x + self.bias); } }\n"
                    "        pub fn total(&self) -> u32 { self.nums.borrow().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = log_cell::Journal::new(2, 3); j.append(4); j.append(8); assert_eq!(j.total(), 16); }\n"
                ),
            },
            {
                "id": "v14_c1_f01_refcell_mut_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct TextPool { data: RefCell<String>, sep: char }\n"
                    "impl TextPool {\n"
                    "    fn add_word(&self, w: &str) {\n"
                    "        if !self.data.borrow().is_empty() { self.data.push(self.sep); }\n"
                    "        self.data.borrow_mut().push_str(w);\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.data.borrow().len() }\n"
                    "}\n"
                    "fn main() { let p = TextPool { data: RefCell::new(String::new()), sep: ',' }; p.add_word(\"a\"); p.add_word(\"bc\"); assert_eq!(p.len(), 4); assert_eq!(*p.data.borrow(), \"a,bc\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct TextPool { data: RefCell<String>, sep: char }\n"
                    "impl TextPool {\n"
                    "    fn add_word(&self, w: &str) {\n"
                    "        if !self.data.borrow().is_empty() { self.data.borrow_mut().push(self.sep); }\n"
                    "        self.data.borrow_mut().push_str(w);\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.data.borrow().len() }\n"
                    "}\n"
                    "fn main() { let p = TextPool { data: RefCell::new(String::new()), sep: ',' }; p.add_word(\"a\"); p.add_word(\"bc\"); assert_eq!(p.len(), 4); assert_eq!(*p.data.borrow(), \"a,bc\"); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_t1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "mod stats_cell {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Series { vals: RefCell<Vec<i32>>, gain: i32 }\n"
                    "    impl Series {\n"
                    "        pub fn new(vals: Vec<i32>, gain: i32) -> Self { Self { vals: RefCell::new(vals), gain } }\n"
                    "        pub fn push(&self, x: i32) { self.vals.borrow_mut().push(x); }\n"
                    "        pub fn min_scaled(&self) -> i32 { self.vals.iter().copied().min().unwrap_or(0) * self.gain }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = stats_cell::Series::new(vec![9, 4], 3); s.push(2); assert_eq!(s.min_scaled(), 6); }\n"
                ),
                "_oracle_gold": (
                    "mod stats_cell {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Series { vals: RefCell<Vec<i32>>, gain: i32 }\n"
                    "    impl Series {\n"
                    "        pub fn new(vals: Vec<i32>, gain: i32) -> Self { Self { vals: RefCell::new(vals), gain } }\n"
                    "        pub fn push(&self, x: i32) { self.vals.borrow_mut().push(x); }\n"
                    "        pub fn min_scaled(&self) -> i32 { self.vals.borrow().iter().copied().min().unwrap_or(0) * self.gain }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = stats_cell::Series::new(vec![9, 4], 3); s.push(2); assert_eq!(s.min_scaled(), 6); }\n"
                ),
            },
            {
                "id": "v14_c1_f02_refcell_read_t2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct SuffixCheck { body: RefCell<String>, tail: &'static str, min_n: usize }\n"
                    "impl SuffixCheck {\n"
                    "    fn append(&self, s: &str) { self.body.borrow_mut().push_str(s); }\n"
                    "    fn ok(&self) -> bool { self.body.len() >= self.min_n && self.body.borrow().ends_with(self.tail) }\n"
                    "}\n"
                    "fn main() { let c = SuffixCheck { body: RefCell::new(String::from(\"v14\")), tail: \".rs\", min_n: 5 }; c.append(\".rs\"); assert!(c.ok()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct SuffixCheck { body: RefCell<String>, tail: &'static str, min_n: usize }\n"
                    "impl SuffixCheck {\n"
                    "    fn append(&self, s: &str) { self.body.borrow_mut().push_str(s); }\n"
                    "    fn ok(&self) -> bool { self.body.borrow().len() >= self.min_n && self.body.borrow().ends_with(self.tail) }\n"
                    "}\n"
                    "fn main() { let c = SuffixCheck { body: RefCell::new(String::from(\"v14\")), tail: \".rs\", min_n: 5 }; c.append(\".rs\"); assert!(c.ok()); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_t1",
                "family": "cell_set_get",
                "buggy": (
                    "mod budget_cell {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Tally { total: Cell<u32>, mult: u32, active: bool }\n"
                    "    impl Tally {\n"
                    "        pub fn new(init: u32, mult: u32, active: bool) -> Self { Self { total: Cell::new(init), mult, active } }\n"
                    "        pub fn record(&self, x: u32) { if self.active { *self.total += x * self.mult; } }\n"
                    "        pub fn read(&self) -> u32 { self.total.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = budget_cell::Tally::new(3, 4, true); t.record(2); t.record(3); assert_eq!(t.read(), 23); }\n"
                ),
                "_oracle_gold": (
                    "mod budget_cell {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Tally { total: Cell<u32>, mult: u32, active: bool }\n"
                    "    impl Tally {\n"
                    "        pub fn new(init: u32, mult: u32, active: bool) -> Self { Self { total: Cell::new(init), mult, active } }\n"
                    "        pub fn record(&self, x: u32) { if self.active { self.total.set(self.total.get() + x * self.mult); } }\n"
                    "        pub fn read(&self) -> u32 { self.total.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = budget_cell::Tally::new(3, 4, true); t.record(2); t.record(3); assert_eq!(t.read(), 23); }\n"
                ),
            },
            {
                "id": "v14_c1_f03_cell_set_t2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct ScoreCell { pts: Cell<i32>, floor: i32 }\n"
                    "impl ScoreCell {\n"
                    "    fn feed(&self, xs: &[i32]) {\n"
                    "        for &x in xs { if x >= self.floor { *self.pts += x; } }\n"
                    "    }\n"
                    "    fn score(&self) -> i32 { self.pts.get() }\n"
                    "}\n"
                    "fn main() { let s = ScoreCell { pts: Cell::new(2), floor: 5 }; s.feed(&[3, 5, 7]); assert_eq!(s.score(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct ScoreCell { pts: Cell<i32>, floor: i32 }\n"
                    "impl ScoreCell {\n"
                    "    fn feed(&self, xs: &[i32]) {\n"
                    "        for &x in xs { if x >= self.floor { self.pts.set(self.pts.get() + x); } }\n"
                    "    }\n"
                    "    fn score(&self) -> i32 { self.pts.get() }\n"
                    "}\n"
                    "fn main() { let s = ScoreCell { pts: Cell::new(2), floor: 5 }; s.feed(&[3, 5, 7]); assert_eq!(s.score(), 14); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod slice_tag {\n"
                    "    pub struct Frame { hdr: u16, body: Vec<u16>, extra: u16 }\n"
                    "    impl Frame {\n"
                    "        pub fn new(hdr: u16, body: Vec<u16>, extra: u16) -> Self { Self { hdr, body, extra } }\n"
                    "        pub fn hdr_slice(&self) -> &[u16] { &self.hdr }\n"
                    "        pub fn checksum(&self) -> u16 { self.hdr_slice()[0] + self.body.iter().sum::<u16>() + self.extra }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = slice_tag::Frame::new(4, vec![3, 5], 2); assert_eq!(f.hdr_slice(), &[4]); assert_eq!(f.checksum(), 14); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_tag {\n"
                    "    pub struct Frame { hdr: u16, body: Vec<u16>, extra: u16 }\n"
                    "    impl Frame {\n"
                    "        pub fn new(hdr: u16, body: Vec<u16>, extra: u16) -> Self { Self { hdr, body, extra } }\n"
                    "        pub fn hdr_slice(&self) -> &[u16] { std::slice::from_ref(&self.hdr) }\n"
                    "        pub fn checksum(&self) -> u16 { self.hdr_slice()[0] + self.body.iter().sum::<u16>() + self.extra }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = slice_tag::Frame::new(4, vec![3, 5], 2); assert_eq!(f.hdr_slice(), &[4]); assert_eq!(f.checksum(), 14); }\n"
                ),
            },
            {
                "id": "v14_c1_f04_slice_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct BackupSlice { vals: Vec<i32>, fallback: i32, use_fb: bool }\n"
                    "impl BackupSlice {\n"
                    "    fn active(&self) -> &[i32] { if self.use_fb || self.vals.is_empty() { &self.fallback } else { &self.vals } }\n"
                    "    fn max_v(&self) -> i32 { self.active().iter().copied().max().unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let a = BackupSlice { vals: vec![2, 5], fallback: 9, use_fb: true }; let b = BackupSlice { vals: vec![2, 5], fallback: 9, use_fb: false }; assert_eq!(a.max_v(), 9); assert_eq!(b.max_v(), 5); }\n"
                ),
                "_oracle_gold": (
                    "struct BackupSlice { vals: Vec<i32>, fallback: i32, use_fb: bool }\n"
                    "impl BackupSlice {\n"
                    "    fn active(&self) -> &[i32] { if self.use_fb || self.vals.is_empty() { std::slice::from_ref(&self.fallback) } else { &self.vals } }\n"
                    "    fn max_v(&self) -> i32 { self.active().iter().copied().max().unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let a = BackupSlice { vals: vec![2, 5], fallback: 9, use_fb: true }; let b = BackupSlice { vals: vec![2, 5], fallback: 9, use_fb: false }; assert_eq!(a.max_v(), 9); assert_eq!(b.max_v(), 5); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 2: Collections, Trait Derives & Dyn Compatibility (4 families)
    # =========================================================================
    2: {
        "discover": [
            {
                "id": "v14_c2_f05_btree_ord_d1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "struct EventKey { day: u16, seq: u16 }\n"
                    "fn count_after(xs: &[(u16, u16)], min_day: u16) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(day, seq) in xs { if day >= min_day { s.insert(EventKey { day, seq }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_after(&[(1, 1), (3, 2), (3, 2), (5, 0)], 3), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "struct EventKey { day: u16, seq: u16 }\n"
                    "fn count_after(xs: &[(u16, u16)], min_day: u16) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(day, seq) in xs { if day >= min_day { s.insert(EventKey { day, seq }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_after(&[(1, 1), (3, 2), (3, 2), (5, 0)], 3), 2); }\n"
                ),
            },
            {
                "id": "v14_c2_f05_btree_ord_d2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, Clone, Copy)]\n"
                    "enum Rank { Bronze, Silver, Gold }\n"
                    "fn highest_bonus(xs: &[(Rank, u32)]) -> u32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(r, b) in xs { m.insert(r, b); }\n"
                    "    *m.values().next_back().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_bonus(&[(Rank::Bronze, 10), (Rank::Gold, 90)]), 90); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone, Copy)]\n"
                    "enum Rank { Bronze, Silver, Gold }\n"
                    "fn highest_bonus(xs: &[(Rank, u32)]) -> u32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(r, b) in xs { m.insert(r, b); }\n"
                    "    *m.values().next_back().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_bonus(&[(Rank::Bronze, 10), (Rank::Gold, 90)]), 90); }\n"
                ),
            },
            {
                "id": "v14_c2_f05_btree_ord_d3",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct CoordKey { row: i16, col: i16 }\n"
                    "fn first_two_sum(xs: &[(i16, i16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(row, col, v) in xs { m.insert(CoordKey { row, col }, v); }\n"
                    "    m.values().take(2).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_two_sum(&[(3, 0, 9), (1, 0, 4), (2, 0, 6)]), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct CoordKey { row: i16, col: i16 }\n"
                    "fn first_two_sum(xs: &[(i16, i16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(row, col, v) in xs { m.insert(CoordKey { row, col }, v); }\n"
                    "    m.values().take(2).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_two_sum(&[(3, 0, 9), (1, 0, 4), (2, 0, 6)]), 10); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "struct TilePos { layer: u8, x: i16, y: i16 }\n"
                    "fn tile_cost(xs: &[(u8, i16, i16, u32)], q: TilePos) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(layer, x, y, c) in xs { m.insert(TilePos { layer, x, y }, c); }\n"
                    "    *m.get(&q).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tile_cost(&[(1, 2, 3, 12), (2, 0, 0, 5)], TilePos { layer: 1, x: 2, y: 3 }), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash, Clone)]\n"
                    "struct TilePos { layer: u8, x: i16, y: i16 }\n"
                    "fn tile_cost(xs: &[(u8, i16, i16, u32)], q: TilePos) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(layer, x, y, c) in xs { m.insert(TilePos { layer, x, y }, c); }\n"
                    "    *m.get(&q).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tile_cost(&[(1, 2, 3, 12), (2, 0, 0, 5)], TilePos { layer: 1, x: 2, y: 3 }), 12); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct EdgeKey { src: u16, dst: u16 }\n"
                    "fn unique_edges(xs: &[(u16, u16)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(src, dst) in xs { if src != dst { s.insert(EdgeKey { src, dst }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_edges(&[(1, 2), (1, 2), (3, 3), (2, 4)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct EdgeKey { src: u16, dst: u16 }\n"
                    "fn unique_edges(xs: &[(u16, u16)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(src, dst) in xs { if src != dst { s.insert(EdgeKey { src, dst }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_edges(&[(1, 2), (1, 2), (3, 3), (2, 4)]), 2); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "enum Target { Host(u16), Port(u8, u16) }\n"
                    "fn lookup_weight(t: Target, bias: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(Target::Host(4), 10);\n"
                    "    m.insert(Target::Port(2, 80), 25);\n"
                    "    *m.get(&t).unwrap_or(&0) + bias\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_weight(Target::Port(2, 80), 5), 30); assert_eq!(lookup_weight(Target::Host(9), 5), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash, Debug)]\n"
                    "enum Target { Host(u16), Port(u8, u16) }\n"
                    "fn lookup_weight(t: Target, bias: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(Target::Host(4), 10);\n"
                    "    m.insert(Target::Port(2, 80), 25);\n"
                    "    *m.get(&t).unwrap_or(&0) + bias\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_weight(Target::Port(2, 80), 5), 30); assert_eq!(lookup_weight(Target::Host(9), 5), 5); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_d1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn sum_by_len(words: &[&str], bonus: usize) -> HashMap<usize, usize> {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for w in words { m.entry(w.len()).or_insert(0) += w.len() + bonus; }\n"
                    "    m\n"
                    "}\n"
                    "fn main() { let m = sum_by_len(&[\"hi\", \"ok\", \"rust\"], 1); assert_eq!(m[&2], 6); assert_eq!(m[&4], 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn sum_by_len(words: &[&str], bonus: usize) -> HashMap<usize, usize> {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for w in words { *m.entry(w.len()).or_insert(0) += w.len() + bonus; }\n"
                    "    m\n"
                    "}\n"
                    "fn main() { let m = sum_by_len(&[\"hi\", \"ok\", \"rust\"], 1); assert_eq!(m[&2], 6); assert_eq!(m[&4], 5); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_d2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct BinCount { map: BTreeMap<u8, u32>, base: u32, active: bool }\n"
                    "impl BinCount {\n"
                    "    fn add(&mut self, k: u8, v: u32) { if self.active { self.map.entry(k).or_insert(self.base) += v; } }\n"
                    "}\n"
                    "fn main() { let mut b = BinCount { map: BTreeMap::new(), base: 2, active: true }; b.add(3, 5); b.add(3, 4); assert_eq!(b.map[&3], 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct BinCount { map: BTreeMap<u8, u32>, base: u32, active: bool }\n"
                    "impl BinCount {\n"
                    "    fn add(&mut self, k: u8, v: u32) { if self.active { *self.map.entry(k).or_insert(self.base) += v; } }\n"
                    "}\n"
                    "fn main() { let mut b = BinCount { map: BTreeMap::new(), base: 2, active: true }; b.add(3, 5); b.add(3, 4); assert_eq!(b.map[&3], 11); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_d3",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn max_bucket(pairs: &[(u16, i32)]) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(k, v) in pairs { m.entry(k).or_insert(0) += v; }\n"
                    "    m.values().copied().max().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { assert_eq!(max_bucket(&[(1, 4), (2, 7), (1, 5)]), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn max_bucket(pairs: &[(u16, i32)]) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(k, v) in pairs { *m.entry(k).or_insert(0) += v; }\n"
                    "    m.values().copied().max().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { assert_eq!(max_bucket(&[(1, 4), (2, 7), (1, 5)]), 9); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Adjuster {\n"
                    "    fn adjust(&self, x: i32) -> i32;\n"
                    "    fn identity() -> Self;\n"
                    "}\n"
                    "struct Offset { d: i32 }\n"
                    "impl Adjuster for Offset {\n"
                    "    fn adjust(&self, x: i32) -> i32 { x + self.d }\n"
                    "    fn identity() -> Self { Offset { d: 0 } }\n"
                    "}\n"
                    "fn run_adj(a: &dyn Adjuster, xs: &[i32]) -> i32 { xs.iter().map(|&x| a.adjust(x)).sum() }\n"
                    "fn main() { let o = Offset { d: 3 }; let id = Offset::identity(); assert_eq!(run_adj(&o, &[1, 2]) + run_adj(&id, &[1, 2]), 12); }\n"
                ),
                "_oracle_gold": (
                    "trait Adjuster {\n"
                    "    fn adjust(&self, x: i32) -> i32;\n"
                    "    fn identity() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Offset { d: i32 }\n"
                    "impl Adjuster for Offset {\n"
                    "    fn adjust(&self, x: i32) -> i32 { x + self.d }\n"
                    "    fn identity() -> Self { Offset { d: 0 } }\n"
                    "}\n"
                    "fn run_adj(a: &dyn Adjuster, xs: &[i32]) -> i32 { xs.iter().map(|&x| a.adjust(x)).sum() }\n"
                    "fn main() { let o = Offset { d: 3 }; let id = Offset::identity(); assert_eq!(run_adj(&o, &[1, 2]) + run_adj(&id, &[1, 2]), 12); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Matcher {\n"
                    "    fn hit(&self, v: u32) -> bool;\n"
                    "    fn never() -> Self;\n"
                    "}\n"
                    "struct DivBy(u32);\n"
                    "impl Matcher for DivBy {\n"
                    "    fn hit(&self, v: u32) -> bool { self.0 > 0 && v % self.0 == 0 }\n"
                    "    fn never() -> Self { DivBy(0) }\n"
                    "}\n"
                    "fn count_hits(m: &dyn Matcher, xs: &[u32]) -> usize { xs.iter().filter(|&&x| m.hit(x)).count() }\n"
                    "fn main() { let m = DivBy(3); let _n = DivBy::never(); assert_eq!(count_hits(&m, &[3, 4, 6, 9]), 3); }\n"
                ),
                "_oracle_gold": (
                    "trait Matcher {\n"
                    "    fn hit(&self, v: u32) -> bool;\n"
                    "    fn never() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct DivBy(u32);\n"
                    "impl Matcher for DivBy {\n"
                    "    fn hit(&self, v: u32) -> bool { self.0 > 0 && v % self.0 == 0 }\n"
                    "    fn never() -> Self { DivBy(0) }\n"
                    "}\n"
                    "fn count_hits(m: &dyn Matcher, xs: &[u32]) -> usize { xs.iter().filter(|&&x| m.hit(x)).count() }\n"
                    "fn main() { let m = DivBy(3); let _n = DivBy::never(); assert_eq!(count_hits(&m, &[3, 4, 6, 9]), 3); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Scorer {\n"
                    "    fn score(&self, s: &str) -> usize;\n"
                    "    fn zero() -> Self;\n"
                    "}\n"
                    "struct MulLen { k: usize }\n"
                    "impl Scorer for MulLen {\n"
                    "    fn score(&self, s: &str) -> usize { s.len() * self.k }\n"
                    "    fn zero() -> Self { MulLen { k: 0 } }\n"
                    "}\n"
                    "fn total_score(sc: &dyn Scorer, words: &[&str]) -> usize { words.iter().map(|w| sc.score(w)).sum() }\n"
                    "fn main() { let m = MulLen { k: 2 }; let _z = MulLen::zero(); assert_eq!(total_score(&m, &[\"a\", \"bcd\"]), 8); }\n"
                ),
                "_oracle_gold": (
                    "trait Scorer {\n"
                    "    fn score(&self, s: &str) -> usize;\n"
                    "    fn zero() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct MulLen { k: usize }\n"
                    "impl Scorer for MulLen {\n"
                    "    fn score(&self, s: &str) -> usize { s.len() * self.k }\n"
                    "    fn zero() -> Self { MulLen { k: 0 } }\n"
                    "}\n"
                    "fn total_score(sc: &dyn Scorer, words: &[&str]) -> usize { words.iter().map(|w| sc.score(w)).sum() }\n"
                    "fn main() { let m = MulLen { k: 2 }; let _z = MulLen::zero(); assert_eq!(total_score(&m, &[\"a\", \"bcd\"]), 8); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v14_c2_f05_btree_ord_gv1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "struct FrameKey(u8, u16, u16);\n"
                    "fn count_valid_frames(xs: &[(u8, u16, u16)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(a, b, c) in xs { if c > 0 { s.insert(FrameKey(a, b, c)); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_valid_frames(&[(1, 2, 3), (1, 2, 3), (2, 1, 0), (2, 1, 4)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "struct FrameKey(u8, u16, u16);\n"
                    "fn count_valid_frames(xs: &[(u8, u16, u16)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(a, b, c) in xs { if c > 0 { s.insert(FrameKey(a, b, c)); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_valid_frames(&[(1, 2, 3), (1, 2, 3), (2, 1, 0), (2, 1, 4)]), 2); }\n"
                ),
            },
            {
                "id": "v14_c2_f05_btree_ord_gv2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct TicketId { lane: u8, num: u32 }\n"
                    "fn min_ticket_cost(xs: &[(u8, u32, i32)], add: i32) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(lane, num, cost) in xs { m.insert(TicketId { lane, num }, cost); }\n"
                    "    *m.values().next().unwrap_or(&0) + add\n"
                    "}\n"
                    "fn main() { assert_eq!(min_ticket_cost(&[(2, 1, 50), (1, 3, 18)], 2), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct TicketId { lane: u8, num: u32 }\n"
                    "fn min_ticket_cost(xs: &[(u8, u32, i32)], add: i32) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(lane, num, cost) in xs { m.insert(TicketId { lane, num }, cost); }\n"
                    "    *m.values().next().unwrap_or(&0) + add\n"
                    "}\n"
                    "fn main() { assert_eq!(min_ticket_cost(&[(2, 1, 50), (1, 3, 18)], 2), 20); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_gv1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "struct NodeAddr { rack: u8, slot: u8 }\n"
                    "fn node_load(rack: u8, slot: u8, mult: u32) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(NodeAddr { rack: 2, slot: 5 }, 11);\n"
                    "    *m.get(&NodeAddr { rack, slot }).unwrap_or(&0) * mult\n"
                    "}\n"
                    "fn main() { assert_eq!(node_load(2, 5, 3), 33); assert_eq!(node_load(1, 1, 3), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash, Debug)]\n"
                    "struct NodeAddr { rack: u8, slot: u8 }\n"
                    "fn node_load(rack: u8, slot: u8, mult: u32) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(NodeAddr { rack: 2, slot: 5 }, 11);\n"
                    "    *m.get(&NodeAddr { rack, slot }).unwrap_or(&0) * mult\n"
                    "}\n"
                    "fn main() { assert_eq!(node_load(2, 5, 3), 33); assert_eq!(node_load(1, 1, 3), 0); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_gv2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Clone)]\n"
                    "struct TagPair(u8, u16);\n"
                    "fn has_tag(xs: &[(u8, u16)], q: (u8, u16)) -> bool {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b) in xs { s.insert(TagPair(a, b)); }\n"
                    "    s.contains(&TagPair(q.0, q.1))\n"
                    "}\n"
                    "fn main() { assert!(has_tag(&[(1, 9), (2, 4)], (2, 4))); assert!(!has_tag(&[(1, 9)], (3, 3))); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash, Clone)]\n"
                    "struct TagPair(u8, u16);\n"
                    "fn has_tag(xs: &[(u8, u16)], q: (u8, u16)) -> bool {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b) in xs { s.insert(TagPair(a, b)); }\n"
                    "    s.contains(&TagPair(q.0, q.1))\n"
                    "}\n"
                    "fn main() { assert!(has_tag(&[(1, 9), (2, 4)], (2, 4))); assert!(!has_tag(&[(1, 9)], (3, 3))); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_gv1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn count_char_score(s: &str, ch: char, w: u32) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for c in s.chars() { m.entry(c).or_insert(0) += w; }\n"
                    "    *m.get(&ch).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(count_char_score(\"kfkf\", 'k', 3), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn count_char_score(s: &str, ch: char, w: u32) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for c in s.chars() { *m.entry(c).or_insert(0) += w; }\n"
                    "    *m.get(&ch).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(count_char_score(\"kfkf\", 'k', 3), 6); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_gv2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Ledger { bal: BTreeMap<u32, i32>, fee: i32, active: bool }\n"
                    "impl Ledger {\n"
                    "    fn deposit(&mut self, id: u32, amt: i32) { if self.active && amt > self.fee { self.bal.entry(id).or_insert(0) += amt - self.fee; } }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { bal: BTreeMap::new(), fee: 1, active: true }; l.deposit(7, 10); l.deposit(7, 5); assert_eq!(l.bal[&7], 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Ledger { bal: BTreeMap<u32, i32>, fee: i32, active: bool }\n"
                    "impl Ledger {\n"
                    "    fn deposit(&mut self, id: u32, amt: i32) { if self.active && amt > self.fee { *self.bal.entry(id).or_insert(0) += amt - self.fee; } }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { bal: BTreeMap::new(), fee: 1, active: true }; l.deposit(7, 10); l.deposit(7, 5); assert_eq!(l.bal[&7], 13); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_gv1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait ClampFn {\n"
                    "    fn clamp(&self, v: i32) -> i32;\n"
                    "    fn wide() -> Self;\n"
                    "}\n"
                    "struct Cap(i32);\n"
                    "impl ClampFn for Cap {\n"
                    "    fn clamp(&self, v: i32) -> i32 { v.min(self.0) }\n"
                    "    fn wide() -> Self { Cap(i32::MAX) }\n"
                    "}\n"
                    "fn apply_clamp(c: &dyn ClampFn, a: i32, b: i32) -> i32 { c.clamp(a) + c.clamp(b) }\n"
                    "fn main() { let c = Cap(10); let _w = Cap::wide(); assert_eq!(apply_clamp(&c, 7, 15), 17); }\n"
                ),
                "_oracle_gold": (
                    "trait ClampFn {\n"
                    "    fn clamp(&self, v: i32) -> i32;\n"
                    "    fn wide() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Cap(i32);\n"
                    "impl ClampFn for Cap {\n"
                    "    fn clamp(&self, v: i32) -> i32 { v.min(self.0) }\n"
                    "    fn wide() -> Self { Cap(i32::MAX) }\n"
                    "}\n"
                    "fn apply_clamp(c: &dyn ClampFn, a: i32, b: i32) -> i32 { c.clamp(a) + c.clamp(b) }\n"
                    "fn main() { let c = Cap(10); let _w = Cap::wide(); assert_eq!(apply_clamp(&c, 7, 15), 17); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_gv2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Rule {\n"
                    "    fn allow(&self, n: u32) -> bool;\n"
                    "    fn open() -> Self;\n"
                    "}\n"
                    "struct MaxN(u32);\n"
                    "impl Rule for MaxN {\n"
                    "    fn allow(&self, n: u32) -> bool { n <= self.0 }\n"
                    "    fn open() -> Self { MaxN(u32::MAX) }\n"
                    "}\n"
                    "fn any_allow(rs: &[&dyn Rule], n: u32) -> bool { rs.iter().any(|r| r.allow(n)) }\n"
                    "fn main() { let r1 = MaxN(5); let r2 = MaxN::open(); assert!(any_allow(&[&r1, &r2], 9)); }\n"
                ),
                "_oracle_gold": (
                    "trait Rule {\n"
                    "    fn allow(&self, n: u32) -> bool;\n"
                    "    fn open() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct MaxN(u32);\n"
                    "impl Rule for MaxN {\n"
                    "    fn allow(&self, n: u32) -> bool { n <= self.0 }\n"
                    "    fn open() -> Self { MaxN(u32::MAX) }\n"
                    "}\n"
                    "fn any_allow(rs: &[&dyn Rule], n: u32) -> bool { rs.iter().any(|r| r.allow(n)) }\n"
                    "fn main() { let r1 = MaxN(5); let r2 = MaxN::open(); assert!(any_allow(&[&r1, &r2], 9)); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v14_c2_f05_btree_ord_t1",
                "family": "btree_ord_derive",
                "buggy": (
                    "mod btree_reg {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, Clone)]\n"
                    "    pub struct VerKey { major: u8, minor: u8, patch: u16 }\n"
                    "    pub struct Reg { map: BTreeMap<VerKey, u32> }\n"
                    "    impl Reg {\n"
                    "        pub fn new() -> Self { Self { map: BTreeMap::new() } }\n"
                    "        pub fn add(&mut self, major: u8, minor: u8, patch: u16, v: u32) { self.map.insert(VerKey { major, minor, patch }, v); }\n"
                    "        pub fn latest(&self) -> u32 { *self.map.values().next_back().unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = btree_reg::Reg::new(); r.add(1, 2, 0, 10); r.add(1, 3, 0, 44); assert_eq!(r.latest(), 44); }\n"
                ),
                "_oracle_gold": (
                    "mod btree_reg {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "    pub struct VerKey { major: u8, minor: u8, patch: u16 }\n"
                    "    pub struct Reg { map: BTreeMap<VerKey, u32> }\n"
                    "    impl Reg {\n"
                    "        pub fn new() -> Self { Self { map: BTreeMap::new() } }\n"
                    "        pub fn add(&mut self, major: u8, minor: u8, patch: u16, v: u32) { self.map.insert(VerKey { major, minor, patch }, v); }\n"
                    "        pub fn latest(&self) -> u32 { *self.map.values().next_back().unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = btree_reg::Reg::new(); r.add(1, 2, 0, 10); r.add(1, 3, 0, 44); assert_eq!(r.latest(), 44); }\n"
                ),
            },
            {
                "id": "v14_c2_f05_btree_ord_t2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "enum Sev { Info(u8), Warn(u8), Crit(u8) }\n"
                    "struct Queue { items: BTreeSet<Sev>, limit: usize }\n"
                    "impl Queue {\n"
                    "    fn push(&mut self, s: Sev) { if self.items.len() < self.limit { self.items.insert(s); } }\n"
                    "    fn len(&self) -> usize { self.items.len() }\n"
                    "}\n"
                    "fn main() { let mut q = Queue { items: BTreeSet::new(), limit: 5 }; q.push(Sev::Info(1)); q.push(Sev::Info(1)); q.push(Sev::Crit(9)); assert_eq!(q.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "enum Sev { Info(u8), Warn(u8), Crit(u8) }\n"
                    "struct Queue { items: BTreeSet<Sev>, limit: usize }\n"
                    "impl Queue {\n"
                    "    fn push(&mut self, s: Sev) { if self.items.len() < self.limit { self.items.insert(s); } }\n"
                    "    fn len(&self) -> usize { self.items.len() }\n"
                    "}\n"
                    "fn main() { let mut q = Queue { items: BTreeSet::new(), limit: 5 }; q.push(Sev::Info(1)); q.push(Sev::Info(1)); q.push(Sev::Crit(9)); assert_eq!(q.len(), 2); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod hash_idx {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Clone)]\n"
                    "    pub struct BlockKey { shard: u8, block: u32 }\n"
                    "    pub struct Index { map: HashMap<BlockKey, u32>, def: u32 }\n"
                    "    impl Index {\n"
                    "        pub fn new(def: u32) -> Self { Self { map: HashMap::new(), def } }\n"
                    "        pub fn set(&mut self, shard: u8, block: u32, v: u32) { self.map.insert(BlockKey { shard, block }, v); }\n"
                    "        pub fn get(&self, shard: u8, block: u32) -> u32 { *self.map.get(&BlockKey { shard, block }).unwrap_or(&self.def) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut i = hash_idx::Index::new(9); i.set(2, 10, 55); assert_eq!(i.get(2, 10), 55); assert_eq!(i.get(2, 11), 9); }\n"
                ),
                "_oracle_gold": (
                    "mod hash_idx {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Hash, Clone)]\n"
                    "    pub struct BlockKey { shard: u8, block: u32 }\n"
                    "    pub struct Index { map: HashMap<BlockKey, u32>, def: u32 }\n"
                    "    impl Index {\n"
                    "        pub fn new(def: u32) -> Self { Self { map: HashMap::new(), def } }\n"
                    "        pub fn set(&mut self, shard: u8, block: u32, v: u32) { self.map.insert(BlockKey { shard, block }, v); }\n"
                    "        pub fn get(&self, shard: u8, block: u32) -> u32 { *self.map.get(&BlockKey { shard, block }).unwrap_or(&self.def) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut i = hash_idx::Index::new(9); i.set(2, 10, 55); assert_eq!(i.get(2, 10), 55); assert_eq!(i.get(2, 11), 9); }\n"
                ),
            },
            {
                "id": "v14_c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct RouteKey { proto: u8, port: u16, hop: u8 }\n"
                    "struct RouteSet { seen: HashSet<RouteKey>, dropped: usize }\n"
                    "impl RouteSet {\n"
                    "    fn add(&mut self, proto: u8, port: u16, hop: u8) {\n"
                    "        if !self.seen.insert(RouteKey { proto, port, hop }) { self.dropped += 1; }\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut r = RouteSet { seen: HashSet::new(), dropped: 0 }; r.add(6, 80, 1); r.add(6, 80, 1); r.add(17, 53, 2); assert_eq!(r.count(), 2); assert_eq!(r.dropped, 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct RouteKey { proto: u8, port: u16, hop: u8 }\n"
                    "struct RouteSet { seen: HashSet<RouteKey>, dropped: usize }\n"
                    "impl RouteSet {\n"
                    "    fn add(&mut self, proto: u8, port: u16, hop: u8) {\n"
                    "        if !self.seen.insert(RouteKey { proto, port, hop }) { self.dropped += 1; }\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut r = RouteSet { seen: HashSet::new(), dropped: 0 }; r.add(6, 80, 1); r.add(6, 80, 1); r.add(17, 53, 2); assert_eq!(r.count(), 2); assert_eq!(r.dropped, 1); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_t1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "mod freq_mod {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Counter { map: HashMap<u8, i32>, init: i32 }\n"
                    "    impl Counter {\n"
                    "        pub fn new(init: i32) -> Self { Self { map: HashMap::new(), init } }\n"
                    "        pub fn bump(&mut self, k: u8, d: i32) { self.map.entry(k).or_insert(self.init) += d; }\n"
                    "        pub fn get(&self, k: u8) -> i32 { *self.map.get(&k).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = freq_mod::Counter::new(5); c.bump(2, 3); c.bump(2, 6); assert_eq!(c.get(2), 14); }\n"
                ),
                "_oracle_gold": (
                    "mod freq_mod {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Counter { map: HashMap<u8, i32>, init: i32 }\n"
                    "    impl Counter {\n"
                    "        pub fn new(init: i32) -> Self { Self { map: HashMap::new(), init } }\n"
                    "        pub fn bump(&mut self, k: u8, d: i32) { *self.map.entry(k).or_insert(self.init) += d; }\n"
                    "        pub fn get(&self, k: u8) -> i32 { *self.map.get(&k).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = freq_mod::Counter::new(5); c.bump(2, 3); c.bump(2, 6); assert_eq!(c.get(2), 14); }\n"
                ),
            },
            {
                "id": "v14_c2_f07_entry_deref_t2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct GroupAcc { bins: BTreeMap<u16, u32>, min_v: u32 }\n"
                    "impl GroupAcc {\n"
                    "    fn ingest(&mut self, xs: &[(u16, u32)]) {\n"
                    "        for &(k, v) in xs { if v >= self.min_v { self.bins.entry(k).or_insert(0) += v; } }\n"
                    "    }\n"
                    "    fn read(&self, k: u16) -> u32 { *self.bins.get(&k).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut g = GroupAcc { bins: BTreeMap::new(), min_v: 4 }; g.ingest(&[(1, 2), (1, 5), (1, 7)]); assert_eq!(g.read(1), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct GroupAcc { bins: BTreeMap<u16, u32>, min_v: u32 }\n"
                    "impl GroupAcc {\n"
                    "    fn ingest(&mut self, xs: &[(u16, u32)]) {\n"
                    "        for &(k, v) in xs { if v >= self.min_v { *self.bins.entry(k).or_insert(0) += v; } }\n"
                    "    }\n"
                    "    fn read(&self, k: u16) -> u32 { *self.bins.get(&k).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut g = GroupAcc { bins: BTreeMap::new(), min_v: 4 }; g.ingest(&[(1, 2), (1, 5), (1, 7)]); assert_eq!(g.read(1), 12); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod pipe_dyn {\n"
                    "    pub trait Stage {\n"
                    "        fn step(&self, x: i32) -> i32;\n"
                    "        fn noop() -> Self;\n"
                    "    }\n"
                    "    pub struct AddK { pub delta: i32, pub scale: i32 }\n"
                    "    impl Stage for AddK {\n"
                    "        fn step(&self, x: i32) -> i32 { x * self.scale + self.delta }\n"
                    "        fn noop() -> Self { AddK { delta: 0, scale: 1 } }\n"
                    "    }\n"
                    "    pub fn run_all(stages: &[&dyn Stage], init: i32) -> i32 {\n"
                    "        let mut cur = init;\n"
                    "        for s in stages { cur = s.step(cur); }\n"
                    "        cur\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use pipe_dyn::{AddK, Stage}; let a = AddK { delta: 5, scale: 2 }; let b = AddK::noop(); assert_eq!(pipe_dyn::run_all(&[&a, &b], 10), 25); }\n"
                ),
                "_oracle_gold": (
                    "mod pipe_dyn {\n"
                    "    pub trait Stage {\n"
                    "        fn step(&self, x: i32) -> i32;\n"
                    "        fn noop() -> Self where Self: Sized;\n"
                    "    }\n"
                    "    pub struct AddK { pub delta: i32, pub scale: i32 }\n"
                    "    impl Stage for AddK {\n"
                    "        fn step(&self, x: i32) -> i32 { x * self.scale + self.delta }\n"
                    "        fn noop() -> Self { AddK { delta: 0, scale: 1 } }\n"
                    "    }\n"
                    "    pub fn run_all(stages: &[&dyn Stage], init: i32) -> i32 {\n"
                    "        let mut cur = init;\n"
                    "        for s in stages { cur = s.step(cur); }\n"
                    "        cur\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use pipe_dyn::{AddK, Stage}; let a = AddK { delta: 5, scale: 2 }; let b = AddK::noop(); assert_eq!(pipe_dyn::run_all(&[&a, &b], 10), 25); }\n"
                ),
            },
            {
                "id": "v14_c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait TaxRate {\n"
                    "    fn tax(&self, price: u32) -> u32;\n"
                    "    fn exempt() -> Self;\n"
                    "}\n"
                    "struct Flat(u32);\n"
                    "impl TaxRate for Flat {\n"
                    "    fn tax(&self, price: u32) -> u32 { price + self.0 }\n"
                    "    fn exempt() -> Self { Flat(0) }\n"
                    "}\n"
                    "struct Invoice { rate: Box<dyn TaxRate>, qty: u32 }\n"
                    "impl Invoice { fn total(&self, unit: u32) -> u32 { self.rate.tax(unit) * self.qty } }\n"
                    "fn main() { let _e = Flat::exempt(); let i = Invoice { rate: Box::new(Flat(3)), qty: 4 }; assert_eq!(i.total(10), 52); }\n"
                ),
                "_oracle_gold": (
                    "trait TaxRate {\n"
                    "    fn tax(&self, price: u32) -> u32;\n"
                    "    fn exempt() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Flat(u32);\n"
                    "impl TaxRate for Flat {\n"
                    "    fn tax(&self, price: u32) -> u32 { price + self.0 }\n"
                    "    fn exempt() -> Self { Flat(0) }\n"
                    "}\n"
                    "struct Invoice { rate: Box<dyn TaxRate>, qty: u32 }\n"
                    "impl Invoice { fn total(&self, unit: u32) -> u32 { self.rate.tax(unit) * self.qty } }\n"
                    "fn main() { let _e = Flat::exempt(); let i = Invoice { rate: Box::new(Flat(3)), qty: 4 }; assert_eq!(i.total(10), 52); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 3: Concurrency — Mutex, RwLock & Atomics (4 families)
    # =========================================================================
    3: {
        "discover": [
            {
                "id": "v14_c3_f09_mutex_d1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn push_scaled_m(m: &Mutex<Vec<u32>>, xs: &[u32], k: u32) -> usize {\n"
                    "    for &x in xs { m.push(x * k); }\n"
                    "    m.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); assert_eq!(push_scaled_m(&m, &[2, 5], 3), 2); assert_eq!(*m.lock().unwrap(), vec![6, 15]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn push_scaled_m(m: &Mutex<Vec<u32>>, xs: &[u32], k: u32) -> usize {\n"
                    "    for &x in xs { m.lock().unwrap().push(x * k); }\n"
                    "    m.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); assert_eq!(push_scaled_m(&m, &[2, 5], 3), 2); assert_eq!(*m.lock().unwrap(), vec![6, 15]); }\n"
                ),
            },
            {
                "id": "v14_c3_f09_mutex_d2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct GuardSum { total: Mutex<i32>, floor: i32 }\n"
                    "impl GuardSum {\n"
                    "    fn sub_clamped(&self, d: i32) {\n"
                    "        let v = (*self.total.lock().unwrap() - d).max(self.floor);\n"
                    "        *self.total = v;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = GuardSum { total: Mutex::new(10), floor: 3 }; g.sub_clamped(9); assert_eq!(*g.total.lock().unwrap(), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct GuardSum { total: Mutex<i32>, floor: i32 }\n"
                    "impl GuardSum {\n"
                    "    fn sub_clamped(&self, d: i32) {\n"
                    "        let v = (*self.total.lock().unwrap() - d).max(self.floor);\n"
                    "        *self.total.lock().unwrap() = v;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = GuardSum { total: Mutex::new(10), floor: 3 }; g.sub_clamped(9); assert_eq!(*g.total.lock().unwrap(), 3); }\n"
                ),
            },
            {
                "id": "v14_c3_f09_mutex_d3",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn append_tag_m(s: &Mutex<String>, tag: &str, reps: usize) -> usize {\n"
                    "    for _ in 0..reps { s.push_str(tag); }\n"
                    "    s.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let s = Mutex::new(String::from(\"v\")); assert_eq!(append_tag_m(&s, \"4\", 3), 4); assert_eq!(*s.lock().unwrap(), \"v444\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn append_tag_m(s: &Mutex<String>, tag: &str, reps: usize) -> usize {\n"
                    "    for _ in 0..reps { s.lock().unwrap().push_str(tag); }\n"
                    "    s.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let s = Mutex::new(String::from(\"v\")); assert_eq!(append_tag_m(&s, \"4\", 3), 4); assert_eq!(*s.lock().unwrap(), \"v444\"); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_d1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn add_even_rw(slot: &RwLock<i32>, xs: &[i32]) -> i32 {\n"
                    "    for &x in xs { if x % 2 == 0 { *slot += x; } }\n"
                    "    *slot.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(1); assert_eq!(add_even_rw(&r, &[2, 3, 6]), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn add_even_rw(slot: &RwLock<i32>, xs: &[i32]) -> i32 {\n"
                    "    for &x in xs { if x % 2 == 0 { *slot.write().unwrap() += x; } }\n"
                    "    *slot.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(1); assert_eq!(add_even_rw(&r, &[2, 3, 6]), 9); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_d2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct RwLog { entries: RwLock<Vec<i32>>, scale: i32, active: bool }\n"
                    "impl RwLog {\n"
                    "    fn record(&self, v: i32) { if self.active { self.entries.push(v * self.scale); } }\n"
                    "}\n"
                    "fn main() { let l = RwLog { entries: RwLock::new(Vec::new()), scale: 4, active: true }; l.record(3); assert_eq!(*l.entries.read().unwrap(), vec![12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct RwLog { entries: RwLock<Vec<i32>>, scale: i32, active: bool }\n"
                    "impl RwLog {\n"
                    "    fn record(&self, v: i32) { if self.active { self.entries.write().unwrap().push(v * self.scale); } }\n"
                    "}\n"
                    "fn main() { let l = RwLog { entries: RwLock::new(Vec::new()), scale: 4, active: true }; l.record(3); assert_eq!(*l.entries.read().unwrap(), vec![12]); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_d3",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn sort_and_pop_rw(buf: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    buf.sort();\n"
                    "    buf.write().unwrap().pop().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![4, 9, 2]); assert_eq!(sort_and_pop_rw(&r), 9); assert_eq!(*r.read().unwrap(), vec![2, 4]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn sort_and_pop_rw(buf: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    buf.write().unwrap().sort();\n"
                    "    buf.write().unwrap().pop().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![4, 9, 2]); assert_eq!(sort_and_pop_rw(&r), 9); assert_eq!(*r.read().unwrap(), vec![2, 4]); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_d1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn sum_even_rw(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    r.iter().copied().filter(|&x| x % 2 == 0).sum()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 4, 3, 6]); assert_eq!(sum_even_rw(&r), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn sum_even_rw(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    r.read().unwrap().iter().copied().filter(|&x| x % 2 == 0).sum()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 4, 3, 6]); assert_eq!(sum_even_rw(&r), 10); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_d2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct TagRw { text: RwLock<String>, pfx: &'static str, max_n: usize }\n"
                    "impl TagRw {\n"
                    "    fn ok(&self) -> bool { self.text.starts_with(self.pfx) && self.text.read().unwrap().len() <= self.max_n }\n"
                    "}\n"
                    "fn main() { let t = TagRw { text: RwLock::new(String::from(\"kf14\")), pfx: \"kf\", max_n: 6 }; assert!(t.ok()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct TagRw { text: RwLock<String>, pfx: &'static str, max_n: usize }\n"
                    "impl TagRw {\n"
                    "    fn ok(&self) -> bool { self.text.read().unwrap().starts_with(self.pfx) && self.text.read().unwrap().len() <= self.max_n }\n"
                    "}\n"
                    "fn main() { let t = TagRw { text: RwLock::new(String::from(\"kf14\")), pfx: \"kf\", max_n: 6 }; assert!(t.ok()); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_d3",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn max_minus_min(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    let hi = r.iter().copied().max().unwrap_or(0);\n"
                    "    let lo = r.read().unwrap().iter().copied().min().unwrap_or(0);\n"
                    "    hi - lo\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![3, 11, 6]); assert_eq!(max_minus_min(&r), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn max_minus_min(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    let hi = r.read().unwrap().iter().copied().max().unwrap_or(0);\n"
                    "    let lo = r.read().unwrap().iter().copied().min().unwrap_or(0);\n"
                    "    hi - lo\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![3, 11, 6]); assert_eq!(max_minus_min(&r), 8); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_d1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_gt_atomic(c: &AtomicUsize, xs: &[usize], lo: usize, mult: usize) -> usize {\n"
                    "    for &x in xs { if x > lo { *c += x * mult; } }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(2); assert_eq!(add_gt_atomic(&a, &[1, 5, 3, 8], 4, 2), 28); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_gt_atomic(c: &AtomicUsize, xs: &[usize], lo: usize, mult: usize) -> usize {\n"
                    "    for &x in xs { if x > lo { c.fetch_add(x * mult, Ordering::Relaxed); } }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(2); assert_eq!(add_gt_atomic(&a, &[1, 5, 3, 8], 4, 2), 28); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_d2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicU32, Ordering};\n"
                    "struct HitMeter { hits: AtomicU32, weight: u32, bias: u32 }\n"
                    "impl HitMeter {\n"
                    "    fn hit(&self, n: u32) -> u32 {\n"
                    "        if n > 0 { *self.hits += n * self.weight + self.bias; }\n"
                    "        self.hits.load(Ordering::SeqCst)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = HitMeter { hits: AtomicU32::new(1), weight: 4, bias: 2 }; assert_eq!(h.hit(3), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicU32, Ordering};\n"
                    "struct HitMeter { hits: AtomicU32, weight: u32, bias: u32 }\n"
                    "impl HitMeter {\n"
                    "    fn hit(&self, n: u32) -> u32 {\n"
                    "        if n > 0 { self.hits.fetch_add(n * self.weight + self.bias, Ordering::SeqCst); }\n"
                    "        self.hits.load(Ordering::SeqCst)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = HitMeter { hits: AtomicU32::new(1), weight: 4, bias: 2 }; assert_eq!(h.hit(3), 15); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_d3",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "fn tally_signed(c: &AtomicI32, pairs: &[(i32, i32)]) -> i32 {\n"
                    "    for &(a, b) in pairs { *c += a - b; }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicI32::new(10); assert_eq!(tally_signed(&c, &[(5, 2), (4, 1)]), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "fn tally_signed(c: &AtomicI32, pairs: &[(i32, i32)]) -> i32 {\n"
                    "    for &(a, b) in pairs { c.fetch_add(a - b, Ordering::Relaxed); }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicI32::new(10); assert_eq!(tally_signed(&c, &[(5, 2), (4, 1)]), 16); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v14_c3_f09_mutex_gv1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct QueueM { vals: Mutex<Vec<i32>>, add: i32, max_n: usize }\n"
                    "impl QueueM {\n"
                    "    fn push(&self, x: i32) { if self.vals.lock().unwrap().len() < self.max_n { self.vals.push(x + self.add); } }\n"
                    "}\n"
                    "fn main() { let q = QueueM { vals: Mutex::new(Vec::new()), add: 3, max_n: 2 }; q.push(4); q.push(5); q.push(99); assert_eq!(*q.vals.lock().unwrap(), vec![7, 8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct QueueM { vals: Mutex<Vec<i32>>, add: i32, max_n: usize }\n"
                    "impl QueueM {\n"
                    "    fn push(&self, x: i32) { if self.vals.lock().unwrap().len() < self.max_n { self.vals.lock().unwrap().push(x + self.add); } }\n"
                    "}\n"
                    "fn main() { let q = QueueM { vals: Mutex::new(Vec::new()), add: 3, max_n: 2 }; q.push(4); q.push(5); q.push(99); assert_eq!(*q.vals.lock().unwrap(), vec![7, 8]); }\n"
                ),
            },
            {
                "id": "v14_c3_f09_mutex_gv2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn mul_mutex_val(m: &Mutex<i32>, factor: i32) -> i32 {\n"
                    "    *m *= factor;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(6); assert_eq!(mul_mutex_val(&m, 4), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn mul_mutex_val(m: &Mutex<i32>, factor: i32) -> i32 {\n"
                    "    *m.lock().unwrap() *= factor;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(6); assert_eq!(mul_mutex_val(&m, 4), 24); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_gv1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct RwText { line: RwLock<String>, sep: char }\n"
                    "impl RwText {\n"
                    "    fn add(&self, s: &str) {\n"
                    "        if !self.line.read().unwrap().is_empty() { self.line.push(self.sep); }\n"
                    "        self.line.write().unwrap().push_str(s);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = RwText { line: RwLock::new(String::from(\"a\")), sep: ':' }; t.add(\"b\"); assert_eq!(*t.line.read().unwrap(), \"a:b\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct RwText { line: RwLock<String>, sep: char }\n"
                    "impl RwText {\n"
                    "    fn add(&self, s: &str) {\n"
                    "        if !self.line.read().unwrap().is_empty() { self.line.write().unwrap().push(self.sep); }\n"
                    "        self.line.write().unwrap().push_str(s);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = RwText { line: RwLock::new(String::from(\"a\")), sep: ':' }; t.add(\"b\"); assert_eq!(*t.line.read().unwrap(), \"a:b\"); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_gv2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn extend_rw(dst: &RwLock<Vec<u8>>, src: &[u8]) -> usize {\n"
                    "    dst.extend_from_slice(src);\n"
                    "    dst.read().unwrap().len()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1]); assert_eq!(extend_rw(&r, &[2, 3]), 3); assert_eq!(*r.read().unwrap(), vec![1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn extend_rw(dst: &RwLock<Vec<u8>>, src: &[u8]) -> usize {\n"
                    "    dst.write().unwrap().extend_from_slice(src);\n"
                    "    dst.read().unwrap().len()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1]); assert_eq!(extend_rw(&r, &[2, 3]), 3); assert_eq!(*r.read().unwrap(), vec![1, 2, 3]); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_gv1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct SliceRw { vals: RwLock<Vec<u32>>, gain: u32 }\n"
                    "impl SliceRw {\n"
                    "    fn peak_scaled(&self) -> u32 { self.vals.iter().copied().max().unwrap_or(0) * self.gain }\n"
                    "}\n"
                    "fn main() { let s = SliceRw { vals: RwLock::new(vec![2, 7, 4]), gain: 3 }; assert_eq!(s.peak_scaled(), 21); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct SliceRw { vals: RwLock<Vec<u32>>, gain: u32 }\n"
                    "impl SliceRw {\n"
                    "    fn peak_scaled(&self) -> u32 { self.vals.read().unwrap().iter().copied().max().unwrap_or(0) * self.gain }\n"
                    "}\n"
                    "fn main() { let s = SliceRw { vals: RwLock::new(vec![2, 7, 4]), gain: 3 }; assert_eq!(s.peak_scaled(), 21); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_gv2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn contains_word_rw(r: &RwLock<String>, pat: &str, min_n: usize) -> bool {\n"
                    "    r.len() >= min_n && r.read().unwrap().contains(pat)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(String::from(\"synapse_v14\")); assert!(contains_word_rw(&r, \"v14\", 5)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn contains_word_rw(r: &RwLock<String>, pat: &str, min_n: usize) -> bool {\n"
                    "    r.read().unwrap().len() >= min_n && r.read().unwrap().contains(pat)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(String::from(\"synapse_v14\")); assert!(contains_word_rw(&r, \"v14\", 5)); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_gv1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicU64, Ordering};\n"
                    "struct ByteCtr { total: AtomicU64, overhead: u64, active: bool }\n"
                    "impl ByteCtr {\n"
                    "    fn record(&self, n: u64) -> u64 { if self.active { *self.total += n + self.overhead; } self.total.load(Ordering::Relaxed) }\n"
                    "}\n"
                    "fn main() { let b = ByteCtr { total: AtomicU64::new(0), overhead: 2, active: true }; assert_eq!(b.record(8), 10); assert_eq!(b.record(5), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicU64, Ordering};\n"
                    "struct ByteCtr { total: AtomicU64, overhead: u64, active: bool }\n"
                    "impl ByteCtr {\n"
                    "    fn record(&self, n: u64) -> u64 { if self.active { self.total.fetch_add(n + self.overhead, Ordering::Relaxed); } self.total.load(Ordering::Relaxed) }\n"
                    "}\n"
                    "fn main() { let b = ByteCtr { total: AtomicU64::new(0), overhead: 2, active: true }; assert_eq!(b.record(8), 10); assert_eq!(b.record(5), 17); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_gv2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn sum_capped_atomic(c: &AtomicUsize, xs: &[usize], hi: usize) -> usize {\n"
                    "    for &x in xs { *c += x.min(hi); }\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(1); assert_eq!(sum_capped_atomic(&a, &[2, 9, 4], 5), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn sum_capped_atomic(c: &AtomicUsize, xs: &[usize], hi: usize) -> usize {\n"
                    "    for &x in xs { c.fetch_add(x.min(hi), Ordering::SeqCst); }\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(1); assert_eq!(sum_capped_atomic(&a, &[2, 9, 4], 5), 12); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v14_c3_f09_mutex_t1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "mod sync_buf {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Pool { items: Mutex<Vec<i32>>, gain: i32, active: bool }\n"
                    "    impl Pool {\n"
                    "        pub fn new(gain: i32, active: bool) -> Self { Self { items: Mutex::new(Vec::new()), gain, active } }\n"
                    "        pub fn push(&self, x: i32) { if self.active { self.items.push(x * self.gain); } }\n"
                    "        pub fn sum(&self) -> i32 { self.items.lock().unwrap().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = sync_buf::Pool::new(4, true); p.push(2); p.push(5); assert_eq!(p.sum(), 28); }\n"
                ),
                "_oracle_gold": (
                    "mod sync_buf {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Pool { items: Mutex<Vec<i32>>, gain: i32, active: bool }\n"
                    "    impl Pool {\n"
                    "        pub fn new(gain: i32, active: bool) -> Self { Self { items: Mutex::new(Vec::new()), gain, active } }\n"
                    "        pub fn push(&self, x: i32) { if self.active { self.items.lock().unwrap().push(x * self.gain); } }\n"
                    "        pub fn sum(&self) -> i32 { self.items.lock().unwrap().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = sync_buf::Pool::new(4, true); p.push(2); p.push(5); assert_eq!(p.sum(), 28); }\n"
                ),
            },
            {
                "id": "v14_c3_f09_mutex_t2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct BatchM { vals: Mutex<Vec<u32>>, floor: u32 }\n"
                    "impl BatchM {\n"
                    "    fn feed(&self, xs: &[u32]) { for &x in xs { if x >= self.floor { self.vals.push(x); } } }\n"
                    "    fn len(&self) -> usize { self.vals.lock().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let b = BatchM { vals: Mutex::new(Vec::new()), floor: 5 }; b.feed(&[2, 5, 8]); assert_eq!(b.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct BatchM { vals: Mutex<Vec<u32>>, floor: u32 }\n"
                    "impl BatchM {\n"
                    "    fn feed(&self, xs: &[u32]) { for &x in xs { if x >= self.floor { self.vals.lock().unwrap().push(x); } } }\n"
                    "    fn len(&self) -> usize { self.vals.lock().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let b = BatchM { vals: Mutex::new(Vec::new()), floor: 5 }; b.feed(&[2, 5, 8]); assert_eq!(b.len(), 2); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_t1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "mod rw_acc {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Tally { total: RwLock<i32>, bias: i32, active: bool }\n"
                    "    impl Tally {\n"
                    "        pub fn new(init: i32, bias: i32, active: bool) -> Self { Self { total: RwLock::new(init), bias, active } }\n"
                    "        pub fn add(&self, v: i32) { if self.active { *self.total += v + self.bias; } }\n"
                    "        pub fn read(&self) -> i32 { *self.total.read().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = rw_acc::Tally::new(5, 2, true); t.add(3); t.add(4); assert_eq!(t.read(), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod rw_acc {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Tally { total: RwLock<i32>, bias: i32, active: bool }\n"
                    "    impl Tally {\n"
                    "        pub fn new(init: i32, bias: i32, active: bool) -> Self { Self { total: RwLock::new(init), bias, active } }\n"
                    "        pub fn add(&self, v: i32) { if self.active { *self.total.write().unwrap() += v + self.bias; } }\n"
                    "        pub fn read(&self) -> i32 { *self.total.read().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = rw_acc::Tally::new(5, 2, true); t.add(3); t.add(4); assert_eq!(t.read(), 16); }\n"
                ),
            },
            {
                "id": "v14_c3_f10_rwlock_w_t2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct ListRw { nums: RwLock<Vec<i32>>, cap: usize }\n"
                    "impl ListRw {\n"
                    "    fn append(&self, x: i32) { if self.nums.read().unwrap().len() < self.cap { self.nums.push(x); } }\n"
                    "    fn sum(&self) -> i32 { self.nums.read().unwrap().iter().sum() }\n"
                    "}\n"
                    "fn main() { let l = ListRw { nums: RwLock::new(Vec::new()), cap: 2 }; l.append(6); l.append(9); l.append(100); assert_eq!(l.sum(), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct ListRw { nums: RwLock<Vec<i32>>, cap: usize }\n"
                    "impl ListRw {\n"
                    "    fn append(&self, x: i32) { if self.nums.read().unwrap().len() < self.cap { self.nums.write().unwrap().push(x); } }\n"
                    "    fn sum(&self) -> i32 { self.nums.read().unwrap().iter().sum() }\n"
                    "}\n"
                    "fn main() { let l = ListRw { nums: RwLock::new(Vec::new()), cap: 2 }; l.append(6); l.append(9); l.append(100); assert_eq!(l.sum(), 15); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_t1",
                "family": "rwlock_read_get",
                "buggy": (
                    "mod rw_view {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Store { vals: RwLock<Vec<i32>>, bias: i32 }\n"
                    "    impl Store {\n"
                    "        pub fn new(vals: Vec<i32>, bias: i32) -> Self { Self { vals: RwLock::new(vals), bias } }\n"
                    "        pub fn push(&self, x: i32) { self.vals.write().unwrap().push(x); }\n"
                    "        pub fn min_plus(&self) -> i32 { self.vals.iter().copied().min().unwrap_or(0) + self.bias }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = rw_view::Store::new(vec![8, 5], 3); s.push(2); assert_eq!(s.min_plus(), 5); }\n"
                ),
                "_oracle_gold": (
                    "mod rw_view {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Store { vals: RwLock<Vec<i32>>, bias: i32 }\n"
                    "    impl Store {\n"
                    "        pub fn new(vals: Vec<i32>, bias: i32) -> Self { Self { vals: RwLock::new(vals), bias } }\n"
                    "        pub fn push(&self, x: i32) { self.vals.write().unwrap().push(x); }\n"
                    "        pub fn min_plus(&self) -> i32 { self.vals.read().unwrap().iter().copied().min().unwrap_or(0) + self.bias }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = rw_view::Store::new(vec![8, 5], 3); s.push(2); assert_eq!(s.min_plus(), 5); }\n"
                ),
            },
            {
                "id": "v14_c3_f11_rwlock_r_t2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct StrRw { body: RwLock<String>, needle: &'static str, min_n: usize }\n"
                    "impl StrRw {\n"
                    "    fn append(&self, s: &str) { self.body.write().unwrap().push_str(s); }\n"
                    "    fn valid(&self) -> bool { self.body.len() >= self.min_n && self.body.read().unwrap().contains(self.needle) }\n"
                    "}\n"
                    "fn main() { let r = StrRw { body: RwLock::new(String::from(\"kf\")), needle: \"14\", min_n: 4 }; r.append(\"14\"); assert!(r.valid()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct StrRw { body: RwLock<String>, needle: &'static str, min_n: usize }\n"
                    "impl StrRw {\n"
                    "    fn append(&self, s: &str) { self.body.write().unwrap().push_str(s); }\n"
                    "    fn valid(&self) -> bool { self.body.read().unwrap().len() >= self.min_n && self.body.read().unwrap().contains(self.needle) }\n"
                    "}\n"
                    "fn main() { let r = StrRw { body: RwLock::new(String::from(\"kf\")), needle: \"14\", min_n: 4 }; r.append(\"14\"); assert!(r.valid()); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_t1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "mod atomic_io {\n"
                    "    use std::sync::atomic::{AtomicU64, Ordering};\n"
                    "    pub struct Counter { ops: AtomicU64, mult: u64, active: bool }\n"
                    "    impl Counter {\n"
                    "        pub fn new(mult: u64, active: bool) -> Self { Self { ops: AtomicU64::new(0), mult, active } }\n"
                    "        pub fn record(&self, n: u64) { if self.active { *self.ops += n * self.mult; } }\n"
                    "        pub fn read(&self) -> u64 { self.ops.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = atomic_io::Counter::new(3, true); c.record(4); c.record(5); assert_eq!(c.read(), 27); }\n"
                ),
                "_oracle_gold": (
                    "mod atomic_io {\n"
                    "    use std::sync::atomic::{AtomicU64, Ordering};\n"
                    "    pub struct Counter { ops: AtomicU64, mult: u64, active: bool }\n"
                    "    impl Counter {\n"
                    "        pub fn new(mult: u64, active: bool) -> Self { Self { ops: AtomicU64::new(0), mult, active } }\n"
                    "        pub fn record(&self, n: u64) { if self.active { self.ops.fetch_add(n * self.mult, Ordering::Relaxed); } }\n"
                    "        pub fn read(&self) -> u64 { self.ops.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = atomic_io::Counter::new(3, true); c.record(4); c.record(5); assert_eq!(c.read(), 27); }\n"
                ),
            },
            {
                "id": "v14_c3_f12_atomic_add_t2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct FilterAtomic { sum: AtomicUsize, floor: usize }\n"
                    "impl FilterAtomic {\n"
                    "    fn feed(&self, xs: &[usize]) { for &x in xs { if x >= self.floor { *self.sum += x; } } }\n"
                    "    fn total(&self) -> usize { self.sum.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let f = FilterAtomic { sum: AtomicUsize::new(2), floor: 4 }; f.feed(&[1, 4, 7]); assert_eq!(f.total(), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct FilterAtomic { sum: AtomicUsize, floor: usize }\n"
                    "impl FilterAtomic {\n"
                    "    fn feed(&self, xs: &[usize]) { for &x in xs { if x >= self.floor { self.sum.fetch_add(x, Ordering::SeqCst); } } }\n"
                    "    fn total(&self) -> usize { self.sum.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let f = FilterAtomic { sum: AtomicUsize::new(2), floor: 4 }; f.feed(&[1, 4, 7]); assert_eq!(f.total(), 13); }\n"
                ),
            },
        ],
    },
}
