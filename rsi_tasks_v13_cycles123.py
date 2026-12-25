"""100% Virgin 5-Cycle Benchmark — Cycles 1 to 3 (`rsi_tasks_v13_cycles123.py`).

12 distinct Rust error families across Cycles 1, 2, 3 (84 tasks here: 36 DISCOVER, 24 GATE_VAL [8/cycle], 24 HELD_OUT_TEST).
Programmatically checked for:
  - `154 / 154` pairwise-unique normalized AST skeletons within V13
  - `0 / 154` overlap against ALL `674` tasks in `V8 + V9 + V10 + V11 + V12`!
"""
from __future__ import annotations

from typing import Dict, List

RAW_V13_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Interior Mutability & Single-Element Slices (4 families)
    # =========================================================================
    1: {
        "discover": [
            {
                "id": "v13_c1_f01_refcell_mut_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn append_scaled_even(dst: &RefCell<Vec<i32>>, xs: &[i32], k: i32) -> i32 {\n"
                    "    for &v in xs { if v % 2 == 0 { dst.push(v * k); } }\n"
                    "    dst.borrow().iter().sum()\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); assert_eq!(append_scaled_even(&d, &[1, 2, 3, 4], 3), 18); assert_eq!(*d.borrow(), vec![6, 12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn append_scaled_even(dst: &RefCell<Vec<i32>>, xs: &[i32], k: i32) -> i32 {\n"
                    "    for &v in xs { if v % 2 == 0 { dst.borrow_mut().push(v * k); } }\n"
                    "    dst.borrow().iter().sum()\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); assert_eq!(append_scaled_even(&d, &[1, 2, 3, 4], 3), 18); assert_eq!(*d.borrow(), vec![6, 12]); }\n"
                ),
            },
            {
                "id": "v13_c1_f01_refcell_mut_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct LineBuf { text: RefCell<String>, max_len: usize, sep: &'static str }\n"
                    "impl LineBuf {\n"
                    "    fn try_append(&self, s: &str) -> bool {\n"
                    "        if self.text.borrow().len() + s.len() > self.max_len { return false; }\n"
                    "        if !self.text.borrow().is_empty() { self.text.push_str(self.sep); }\n"
                    "        self.text.borrow_mut().push_str(s);\n"
                    "        true\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = LineBuf { text: RefCell::new(String::from(\"a\")), max_len: 5, sep: \":\" }; assert!(b.try_append(\"bc\")); assert_eq!(*b.text.borrow(), \"a:bc\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct LineBuf { text: RefCell<String>, max_len: usize, sep: &'static str }\n"
                    "impl LineBuf {\n"
                    "    fn try_append(&self, s: &str) -> bool {\n"
                    "        if self.text.borrow().len() + s.len() > self.max_len { return false; }\n"
                    "        if !self.text.borrow().is_empty() { self.text.borrow_mut().push_str(self.sep); }\n"
                    "        self.text.borrow_mut().push_str(s);\n"
                    "        true\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = LineBuf { text: RefCell::new(String::from(\"a\")), max_len: 5, sep: \":\" }; assert!(b.try_append(\"bc\")); assert_eq!(*b.text.borrow(), \"a:bc\"); }\n"
                ),
            },
            {
                "id": "v13_c1_f01_refcell_mut_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn reverse_and_push(v: &RefCell<Vec<u32>>, tail: u32) -> usize {\n"
                    "    v.borrow_mut().reverse();\n"
                    "    v.push(tail);\n"
                    "    v.borrow().len()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![1, 2]); assert_eq!(reverse_and_push(&v, 9), 3); assert_eq!(*v.borrow(), vec![2, 1, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn reverse_and_push(v: &RefCell<Vec<u32>>, tail: u32) -> usize {\n"
                    "    v.borrow_mut().reverse();\n"
                    "    v.borrow_mut().push(tail);\n"
                    "    v.borrow().len()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![1, 2]); assert_eq!(reverse_and_push(&v, 9), 3); assert_eq!(*v.borrow(), vec![2, 1, 9]); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_d1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn span_diff(xs: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    let hi = xs.iter().copied().max().unwrap_or(0);\n"
                    "    let lo = xs.borrow().iter().copied().min().unwrap_or(0);\n"
                    "    hi - lo\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![3, 12, 5]); assert_eq!(span_diff(&v), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn span_diff(xs: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    let hi = xs.borrow().iter().copied().max().unwrap_or(0);\n"
                    "    let lo = xs.borrow().iter().copied().min().unwrap_or(0);\n"
                    "    hi - lo\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![3, 12, 5]); assert_eq!(span_diff(&v), 9); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_d2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct WordCheck { text: RefCell<String>, pat: &'static str, min_n: usize }\n"
                    "impl WordCheck {\n"
                    "    fn ok(&self) -> bool { self.text.len() >= self.min_n && self.text.borrow().contains(self.pat) }\n"
                    "}\n"
                    "fn main() { let w = WordCheck { text: RefCell::new(String::from(\"rust13\")), pat: \"13\", min_n: 4 }; assert!(w.ok()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct WordCheck { text: RefCell<String>, pat: &'static str, min_n: usize }\n"
                    "impl WordCheck {\n"
                    "    fn ok(&self) -> bool { self.text.borrow().len() >= self.min_n && self.text.borrow().contains(self.pat) }\n"
                    "}\n"
                    "fn main() { let w = WordCheck { text: RefCell::new(String::from(\"rust13\")), pat: \"13\", min_n: 4 }; assert!(w.ok()); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_d3",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn count_matching(xs: &RefCell<Vec<u8>>, target: u8) -> usize {\n"
                    "    xs.iter().filter(|&&b| b == target).count()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1, 3, 1, 5, 1]); assert_eq!(count_matching(&b, 1), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn count_matching(xs: &RefCell<Vec<u8>>, target: u8) -> usize {\n"
                    "    xs.borrow().iter().filter(|&&b| b == target).count()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1, 3, 1, 5, 1]); assert_eq!(count_matching(&b, 1), 3); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_d1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn add_double_cell(c: &Cell<i32>, x: i32, bias: i32) -> i32 {\n"
                    "    *c += x * 2 + bias;\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(4); assert_eq!(add_double_cell(&c, 3, 1), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn add_double_cell(c: &Cell<i32>, x: i32, bias: i32) -> i32 {\n"
                    "    c.set(c.get() + x * 2 + bias);\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(4); assert_eq!(add_double_cell(&c, 3, 1), 11); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_d2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Energy { units: Cell<i32>, drain: i32 }\n"
                    "impl Energy {\n"
                    "    fn recharge(&self, amt: i32) -> i32 {\n"
                    "        *self.units += amt - self.drain;\n"
                    "        self.units.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = Energy { units: Cell::new(10), drain: 2 }; assert_eq!(e.recharge(7), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Energy { units: Cell<i32>, drain: i32 }\n"
                    "impl Energy {\n"
                    "    fn recharge(&self, amt: i32) -> i32 {\n"
                    "        self.units.set(self.units.get() + amt - self.drain);\n"
                    "        self.units.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = Energy { units: Cell::new(10), drain: 2 }; assert_eq!(e.recharge(7), 15); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_d3",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn add_capped_slice(c: &Cell<u32>, xs: &[u32], hi: u32) {\n"
                    "    for &x in xs { *c += x.min(hi); }\n"
                    "}\n"
                    "fn main() { let c = Cell::new(1); add_capped_slice(&c, &[2, 9, 4], 5); assert_eq!(c.get(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn add_capped_slice(c: &Cell<u32>, xs: &[u32], hi: u32) {\n"
                    "    for &x in xs { c.set(c.get() + x.min(hi)); }\n"
                    "}\n"
                    "fn main() { let c = Cell::new(1); add_capped_slice(&c, &[2, 9, 4], 5); assert_eq!(c.get(), 12); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn sum_u32(xs: &[u32]) -> u32 { xs.iter().sum() }\n"
                    "fn eval_ref(x: &u32, mult: u32) -> u32 {\n"
                    "    let s: &[u32] = x;\n"
                    "    sum_u32(s) * mult\n"
                    "}\n"
                    "fn main() { let n = 6u32; assert_eq!(eval_ref(&n, 4), 24); }\n"
                ),
                "_oracle_gold": (
                    "fn sum_u32(xs: &[u32]) -> u32 { xs.iter().sum() }\n"
                    "fn eval_ref(x: &u32, mult: u32) -> u32 {\n"
                    "    let s: &[u32] = std::slice::from_ref(x);\n"
                    "    sum_u32(s) * mult\n"
                    "}\n"
                    "fn main() { let n = 6u32; assert_eq!(eval_ref(&n, 4), 24); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct ProbeVal { v: i32, active: bool, scale: i32 }\n"
                    "impl ProbeVal {\n"
                    "    fn active_vals(&self) -> &[i32] { if self.active { &self.v } else { &[] } }\n"
                    "    fn scaled(&self) -> i32 { self.active_vals().iter().sum::<i32>() * self.scale }\n"
                    "}\n"
                    "fn main() { let p = ProbeVal { v: 7, active: true, scale: 3 }; assert_eq!(p.scaled(), 21); }\n"
                ),
                "_oracle_gold": (
                    "struct ProbeVal { v: i32, active: bool, scale: i32 }\n"
                    "impl ProbeVal {\n"
                    "    fn active_vals(&self) -> &[i32] { if self.active { std::slice::from_ref(&self.v) } else { &[] } }\n"
                    "    fn scaled(&self) -> i32 { self.active_vals().iter().sum::<i32>() * self.scale }\n"
                    "}\n"
                    "fn main() { let p = ProbeVal { v: 7, active: true, scale: 3 }; assert_eq!(p.scaled(), 21); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn pick_or_single<'a>(xs: &'a [u16], fb: &'a u16, min_len: usize) -> &'a [u16] {\n"
                    "    if xs.len() >= min_len { xs } else { fb }\n"
                    "}\n"
                    "fn main() { let f = 9u16; assert_eq!(pick_or_single(&[1], &f, 2), &[9]); assert_eq!(pick_or_single(&[1, 2], &f, 2), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_or_single<'a>(xs: &'a [u16], fb: &'a u16, min_len: usize) -> &'a [u16] {\n"
                    "    if xs.len() >= min_len { xs } else { std::slice::from_ref(fb) }\n"
                    "}\n"
                    "fn main() { let f = 9u16; assert_eq!(pick_or_single(&[1], &f, 2), &[9]); assert_eq!(pick_or_single(&[1, 2], &f, 2), &[1, 2]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v13_c1_f01_refcell_mut_gv1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct EventSink { ids: RefCell<Vec<u16>>, bias: u16, cap: usize }\n"
                    "impl EventSink {\n"
                    "    fn push_id(&self, id: u16) { if self.ids.borrow().len() < self.cap { self.ids.push(id + self.bias); } }\n"
                    "}\n"
                    "fn main() { let s = EventSink { ids: RefCell::new(Vec::new()), bias: 10, cap: 2 }; s.push_id(1); s.push_id(2); assert_eq!(*s.ids.borrow(), vec![11, 12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct EventSink { ids: RefCell<Vec<u16>>, bias: u16, cap: usize }\n"
                    "impl EventSink {\n"
                    "    fn push_id(&self, id: u16) { if self.ids.borrow().len() < self.cap { self.ids.borrow_mut().push(id + self.bias); } }\n"
                    "}\n"
                    "fn main() { let s = EventSink { ids: RefCell::new(Vec::new()), bias: 10, cap: 2 }; s.push_id(1); s.push_id(2); assert_eq!(*s.ids.borrow(), vec![11, 12]); }\n"
                ),
            },
            {
                "id": "v13_c1_f01_refcell_mut_gv2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn append_upper(out: &RefCell<String>, parts: &[&str]) -> usize {\n"
                    "    for p in parts { out.push_str(&p.to_uppercase()); }\n"
                    "    out.borrow().len()\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); assert_eq!(append_upper(&s, &[\"k\", \"f\"]), 2); assert_eq!(*s.borrow(), \"KF\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn append_upper(out: &RefCell<String>, parts: &[&str]) -> usize {\n"
                    "    for p in parts { out.borrow_mut().push_str(&p.to_uppercase()); }\n"
                    "    out.borrow().len()\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); assert_eq!(append_upper(&s, &[\"k\", \"f\"]), 2); assert_eq!(*s.borrow(), \"KF\"); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_gv1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct NumList { vals: RefCell<Vec<i32>>, mult: i32 }\n"
                    "impl NumList {\n"
                    "    fn min_scaled(&self) -> i32 { self.vals.iter().copied().min().unwrap_or(0) * self.mult }\n"
                    "}\n"
                    "fn main() { let n = NumList { vals: RefCell::new(vec![7, 3, 9]), mult: 4 }; assert_eq!(n.min_scaled(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct NumList { vals: RefCell<Vec<i32>>, mult: i32 }\n"
                    "impl NumList {\n"
                    "    fn min_scaled(&self) -> i32 { self.vals.borrow().iter().copied().min().unwrap_or(0) * self.mult }\n"
                    "}\n"
                    "fn main() { let n = NumList { vals: RefCell::new(vec![7, 3, 9]), mult: 4 }; assert_eq!(n.min_scaled(), 12); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_gv2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn count_spaces(s: &RefCell<String>) -> usize {\n"
                    "    s.bytes().filter(|&b| b == b' ').count()\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::from(\"a b c\")); assert_eq!(count_spaces(&s), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn count_spaces(s: &RefCell<String>) -> usize {\n"
                    "    s.borrow().bytes().filter(|&b| b == b' ').count()\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::from(\"a b c\")); assert_eq!(count_spaces(&s), 2); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_gv1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct PulseCtr { cnt: Cell<u32>, gain: u32 }\n"
                    "impl PulseCtr {\n"
                    "    fn hit(&self, n: u32) -> u32 { *self.cnt += n * self.gain; self.cnt.get() }\n"
                    "}\n"
                    "fn main() { let p = PulseCtr { cnt: Cell::new(1), gain: 3 }; assert_eq!(p.hit(4), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct PulseCtr { cnt: Cell<u32>, gain: u32 }\n"
                    "impl PulseCtr {\n"
                    "    fn hit(&self, n: u32) -> u32 { self.cnt.set(self.cnt.get() + n * self.gain); self.cnt.get() }\n"
                    "}\n"
                    "fn main() { let p = PulseCtr { cnt: Cell::new(1), gain: 3 }; assert_eq!(p.hit(4), 13); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_gv2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn sum_gt_cell(c: &Cell<i32>, xs: &[i32], lo: i32) -> i32 {\n"
                    "    for &x in xs { if x > lo { *c += x; } }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(2); assert_eq!(sum_gt_cell(&c, &[1, 5, 3, 6], 4), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn sum_gt_cell(c: &Cell<i32>, xs: &[i32], lo: i32) -> i32 {\n"
                    "    for &x in xs { if x > lo { c.set(c.get() + x); } }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(2); assert_eq!(sum_gt_cell(&c, &[1, 5, 3, 6], 4), 13); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_gv1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct ScalarSlice { val: i16, live: bool }\n"
                    "impl ScalarSlice {\n"
                    "    fn view(&self) -> &[i16] { match self.live { true => &self.val, false => &[] } }\n"
                    "    fn first_or(&self, d: i16) -> i16 { self.view().first().copied().unwrap_or(d) }\n"
                    "}\n"
                    "fn main() { let s = ScalarSlice { val: 33, live: true }; assert_eq!(s.first_or(0), 33); }\n"
                ),
                "_oracle_gold": (
                    "struct ScalarSlice { val: i16, live: bool }\n"
                    "impl ScalarSlice {\n"
                    "    fn view(&self) -> &[i16] { match self.live { true => std::slice::from_ref(&self.val), false => &[] } }\n"
                    "    fn first_or(&self, d: i16) -> i16 { self.view().first().copied().unwrap_or(d) }\n"
                    "}\n"
                    "fn main() { let s = ScalarSlice { val: 33, live: true }; assert_eq!(s.first_or(0), 33); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_gv2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn max_elem(xs: &[u64]) -> u64 { xs.iter().copied().max().unwrap_or(0) }\n"
                    "fn check_single(v: &u64, add: u64) -> u64 { max_elem(v) + add }\n"
                    "fn main() { let x = 11u64; assert_eq!(check_single(&x, 5), 16); }\n"
                ),
                "_oracle_gold": (
                    "fn max_elem(xs: &[u64]) -> u64 { xs.iter().copied().max().unwrap_or(0) }\n"
                    "fn check_single(v: &u64, add: u64) -> u64 { max_elem(std::slice::from_ref(v)) + add }\n"
                    "fn main() { let x = 11u64; assert_eq!(check_single(&x, 5), 16); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v13_c1_f01_refcell_mut_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod audit_tape {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Tape { ops: RefCell<Vec<i32>>, gain: i32 }\n"
                    "    impl Tape {\n"
                    "        pub fn new(gain: i32) -> Self { Self { ops: RefCell::new(Vec::new()), gain } }\n"
                    "        pub fn push_op(&self, v: i32) { self.ops.push(v * self.gain); }\n"
                    "        pub fn sum_ops(&self) -> i32 { self.ops.borrow().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = audit_tape::Tape::new(5); t.push_op(2); t.push_op(4); assert_eq!(t.sum_ops(), 30); }\n"
                ),
                "_oracle_gold": (
                    "mod audit_tape {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Tape { ops: RefCell<Vec<i32>>, gain: i32 }\n"
                    "    impl Tape {\n"
                    "        pub fn new(gain: i32) -> Self { Self { ops: RefCell::new(Vec::new()), gain } }\n"
                    "        pub fn push_op(&self, v: i32) { self.ops.borrow_mut().push(v * self.gain); }\n"
                    "        pub fn sum_ops(&self) -> i32 { self.ops.borrow().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = audit_tape::Tape::new(5); t.push_op(2); t.push_op(4); assert_eq!(t.sum_ops(), 30); }\n"
                ),
            },
            {
                "id": "v13_c1_f01_refcell_mut_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct BatchBuf { items: RefCell<Vec<u32>>, floor: u32 }\n"
                    "impl BatchBuf {\n"
                    "    fn ingest(&self, xs: &[u32]) {\n"
                    "        for &x in xs { if x >= self.floor { self.items.push(x); } }\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.items.borrow().len() }\n"
                    "}\n"
                    "fn main() { let b = BatchBuf { items: RefCell::new(Vec::new()), floor: 4 }; b.ingest(&[2, 4, 7]); assert_eq!(b.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct BatchBuf { items: RefCell<Vec<u32>>, floor: u32 }\n"
                    "impl BatchBuf {\n"
                    "    fn ingest(&self, xs: &[u32]) {\n"
                    "        for &x in xs { if x >= self.floor { self.items.borrow_mut().push(x); } }\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.items.borrow().len() }\n"
                    "}\n"
                    "fn main() { let b = BatchBuf { items: RefCell::new(Vec::new()), floor: 4 }; b.ingest(&[2, 4, 7]); assert_eq!(b.count(), 2); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_t1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "mod series_rd {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Store { xs: RefCell<Vec<i32>>, offset: i32 }\n"
                    "    impl Store {\n"
                    "        pub fn new(xs: Vec<i32>, offset: i32) -> Self { Self { xs: RefCell::new(xs), offset } }\n"
                    "        pub fn add(&self, x: i32) { self.xs.borrow_mut().push(x); }\n"
                    "        pub fn peak(&self) -> i32 { self.xs.iter().copied().max().unwrap_or(0) + self.offset }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = series_rd::Store::new(vec![2, 6], 3); s.add(11); assert_eq!(s.peak(), 14); }\n"
                ),
                "_oracle_gold": (
                    "mod series_rd {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Store { xs: RefCell<Vec<i32>>, offset: i32 }\n"
                    "    impl Store {\n"
                    "        pub fn new(xs: Vec<i32>, offset: i32) -> Self { Self { xs: RefCell::new(xs), offset } }\n"
                    "        pub fn add(&self, x: i32) { self.xs.borrow_mut().push(x); }\n"
                    "        pub fn peak(&self) -> i32 { self.xs.borrow().iter().copied().max().unwrap_or(0) + self.offset }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = series_rd::Store::new(vec![2, 6], 3); s.add(11); assert_eq!(s.peak(), 14); }\n"
                ),
            },
            {
                "id": "v13_c1_f02_refcell_read_t2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct TextCheck { txt: RefCell<String>, pfx: &'static str }\n"
                    "impl TextCheck {\n"
                    "    fn write(&self, s: &str) { self.txt.borrow_mut().push_str(s); }\n"
                    "    fn has_prefix(&self) -> bool { self.txt.starts_with(self.pfx) }\n"
                    "}\n"
                    "fn main() { let t = TextCheck { txt: RefCell::new(String::from(\"kf_\")), pfx: \"kf_\" }; t.write(\"13\"); assert!(t.has_prefix()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct TextCheck { txt: RefCell<String>, pfx: &'static str }\n"
                    "impl TextCheck {\n"
                    "    fn write(&self, s: &str) { self.txt.borrow_mut().push_str(s); }\n"
                    "    fn has_prefix(&self) -> bool { self.txt.borrow().starts_with(self.pfx) }\n"
                    "}\n"
                    "fn main() { let t = TextCheck { txt: RefCell::new(String::from(\"kf_\")), pfx: \"kf_\" }; t.write(\"13\"); assert!(t.has_prefix()); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_t1",
                "family": "cell_set_get",
                "buggy": (
                    "mod cell_meter {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Meter { total: Cell<i32>, bias: i32 }\n"
                    "    impl Meter {\n"
                    "        pub fn new(init: i32, bias: i32) -> Self { Self { total: Cell::new(init), bias } }\n"
                    "        pub fn add(&self, x: i32) { *self.total += x + self.bias; }\n"
                    "        pub fn value(&self) -> i32 { self.total.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = cell_meter::Meter::new(4, 2); m.add(3); m.add(5); assert_eq!(m.value(), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod cell_meter {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Meter { total: Cell<i32>, bias: i32 }\n"
                    "    impl Meter {\n"
                    "        pub fn new(init: i32, bias: i32) -> Self { Self { total: Cell::new(init), bias } }\n"
                    "        pub fn add(&self, x: i32) { self.total.set(self.total.get() + x + self.bias); }\n"
                    "        pub fn value(&self) -> i32 { self.total.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = cell_meter::Meter::new(4, 2); m.add(3); m.add(5); assert_eq!(m.value(), 16); }\n"
                ),
            },
            {
                "id": "v13_c1_f03_cell_set_t2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Quota { used: Cell<u32>, cap: u32 }\n"
                    "impl Quota {\n"
                    "    fn consume(&self, xs: &[u32]) {\n"
                    "        for &x in xs { if self.used.get() + x <= self.cap { *self.used += x; } }\n"
                    "    }\n"
                    "    fn current(&self) -> u32 { self.used.get() }\n"
                    "}\n"
                    "fn main() { let q = Quota { used: Cell::new(0), cap: 10 }; q.consume(&[4, 5, 3]); assert_eq!(q.current(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Quota { used: Cell<u32>, cap: u32 }\n"
                    "impl Quota {\n"
                    "    fn consume(&self, xs: &[u32]) {\n"
                    "        for &x in xs { if self.used.get() + x <= self.cap { self.used.set(self.used.get() + x); } }\n"
                    "    }\n"
                    "    fn current(&self) -> u32 { self.used.get() }\n"
                    "}\n"
                    "fn main() { let q = Quota { used: Cell::new(0), cap: 10 }; q.consume(&[4, 5, 3]); assert_eq!(q.current(), 9); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod slice_hdr {\n"
                    "    pub struct Record { marker: u32, payload: Vec<u32> }\n"
                    "    impl Record {\n"
                    "        pub fn new(marker: u32, payload: Vec<u32>) -> Self { Self { marker, payload } }\n"
                    "        pub fn marker_slice(&self) -> &[u32] { &self.marker }\n"
                    "        pub fn total(&self) -> u32 { self.marker_slice()[0] + self.payload.iter().sum::<u32>() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = slice_hdr::Record::new(5, vec![2, 8]); assert_eq!(r.marker_slice(), &[5]); assert_eq!(r.total(), 15); }\n"
                ),
                "_oracle_gold": (
                    "mod slice_hdr {\n"
                    "    pub struct Record { marker: u32, payload: Vec<u32> }\n"
                    "    impl Record {\n"
                    "        pub fn new(marker: u32, payload: Vec<u32>) -> Self { Self { marker, payload } }\n"
                    "        pub fn marker_slice(&self) -> &[u32] { std::slice::from_ref(&self.marker) }\n"
                    "        pub fn total(&self) -> u32 { self.marker_slice()[0] + self.payload.iter().sum::<u32>() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = slice_hdr::Record::new(5, vec![2, 8]); assert_eq!(r.marker_slice(), &[5]); assert_eq!(r.total(), 15); }\n"
                ),
            },
            {
                "id": "v13_c1_f04_slice_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct FallbackSlice { xs: Vec<u16>, def: u16, min_n: usize }\n"
                    "impl FallbackSlice {\n"
                    "    fn view(&self) -> &[u16] { if self.xs.len() < self.min_n { &self.def } else { &self.xs } }\n"
                    "    fn sum(&self) -> u16 { self.view().iter().sum() }\n"
                    "}\n"
                    "fn main() { let a = FallbackSlice { xs: vec![1], def: 8, min_n: 2 }; let b = FallbackSlice { xs: vec![3, 4], def: 8, min_n: 2 }; assert_eq!(a.sum(), 8); assert_eq!(b.sum(), 7); }\n"
                ),
                "_oracle_gold": (
                    "struct FallbackSlice { xs: Vec<u16>, def: u16, min_n: usize }\n"
                    "impl FallbackSlice {\n"
                    "    fn view(&self) -> &[u16] { if self.xs.len() < self.min_n { std::slice::from_ref(&self.def) } else { &self.xs } }\n"
                    "    fn sum(&self) -> u16 { self.view().iter().sum() }\n"
                    "}\n"
                    "fn main() { let a = FallbackSlice { xs: vec![1], def: 8, min_n: 2 }; let b = FallbackSlice { xs: vec![3, 4], def: 8, min_n: 2 }; assert_eq!(a.sum(), 8); assert_eq!(b.sum(), 7); }\n"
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
                "id": "v13_c2_f05_btree_ord_d1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "struct TaskKey { group: u8, id: u32 }\n"
                    "fn count_groups(xs: &[(u8, u32)], skip_g: u8) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(group, id) in xs { if group != skip_g { s.insert(TaskKey { group, id }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_groups(&[(1, 2), (1, 2), (0, 9), (2, 1)], 0), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "struct TaskKey { group: u8, id: u32 }\n"
                    "fn count_groups(xs: &[(u8, u32)], skip_g: u8) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(group, id) in xs { if group != skip_g { s.insert(TaskKey { group, id }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_groups(&[(1, 2), (1, 2), (0, 9), (2, 1)], 0), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f05_btree_ord_d2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "enum Stage { Init, Run, Done }\n"
                    "fn last_code(xs: &[(Stage, u32)]) -> u32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for (st, c) in xs { m.insert(match st { Stage::Init => Stage::Init, Stage::Run => Stage::Run, Stage::Done => Stage::Done }, *c); }\n"
                    "    *m.values().next_back().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(last_code(&[(Stage::Init, 1), (Stage::Done, 9)]), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "enum Stage { Init, Run, Done }\n"
                    "fn last_code(xs: &[(Stage, u32)]) -> u32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for (st, c) in xs { m.insert(match st { Stage::Init => Stage::Init, Stage::Run => Stage::Run, Stage::Done => Stage::Done }, *c); }\n"
                    "    *m.values().next_back().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(last_code(&[(Stage::Init, 1), (Stage::Done, 9)]), 9); }\n"
                ),
            },
            {
                "id": "v13_c2_f05_btree_ord_d3",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Slot3 { a: u8, b: u8, c: u16 }\n"
                    "fn sum_top_two(xs: &[(u8, u8, u16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, c, v) in xs { m.insert(Slot3 { a, b, c }, v); }\n"
                    "    m.values().rev().take(2).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_top_two(&[(1, 0, 1, 2), (2, 0, 1, 5), (3, 0, 1, 7)]), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Slot3 { a: u8, b: u8, c: u16 }\n"
                    "fn sum_top_two(xs: &[(u8, u8, u16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, c, v) in xs { m.insert(Slot3 { a, b, c }, v); }\n"
                    "    m.values().rev().take(2).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_top_two(&[(1, 0, 1, 2), (2, 0, 1, 5), (3, 0, 1, 7)]), 12); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct GridPos { x: i16, y: i16, z: i16 }\n"
                    "fn lookup_voxel(xs: &[(i16, i16, i16, u8)], q: GridPos) -> u8 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(x, y, z, v) in xs { m.insert(GridPos { x, y, z }, v); }\n"
                    "    *m.get(&q).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_voxel(&[(1, 2, 3, 7), (4, 5, 6, 9)], GridPos { x: 1, y: 2, z: 3 }), 7); assert_eq!(lookup_voxel(&[(1, 2, 3, 7)], GridPos { x: 0, y: 0, z: 0 }), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct GridPos { x: i16, y: i16, z: i16 }\n"
                    "fn lookup_voxel(xs: &[(i16, i16, i16, u8)], q: GridPos) -> u8 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(x, y, z, v) in xs { m.insert(GridPos { x, y, z }, v); }\n"
                    "    *m.get(&q).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_voxel(&[(1, 2, 3, 7), (4, 5, 6, 9)], GridPos { x: 1, y: 2, z: 3 }), 7); assert_eq!(lookup_voxel(&[(1, 2, 3, 7)], GridPos { x: 0, y: 0, z: 0 }), 0); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct KeyPair { a: u8, b: u32 }\n"
                    "fn count_nonempty(xs: &[(u8, u32)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b) in xs { if b > 0 { s.insert(KeyPair { a, b }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_nonempty(&[(1, 5), (1, 5), (2, 0), (2, 3)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct KeyPair { a: u8, b: u32 }\n"
                    "fn count_nonempty(xs: &[(u8, u32)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b) in xs { if b > 0 { s.insert(KeyPair { a, b }); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_nonempty(&[(1, 5), (1, 5), (2, 0), (2, 3)]), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "enum Endpoint { Local(u8), Remote(u8, u16) }\n"
                    "fn endpoint_ttl(e: Endpoint) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(Endpoint::Local(1), 60);\n"
                    "    m.insert(Endpoint::Remote(2, 80), 300);\n"
                    "    *m.get(&e).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(endpoint_ttl(Endpoint::Remote(2, 80)), 300); assert_eq!(endpoint_ttl(Endpoint::Local(9)), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "enum Endpoint { Local(u8), Remote(u8, u16) }\n"
                    "fn endpoint_ttl(e: Endpoint) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(Endpoint::Local(1), 60);\n"
                    "    m.insert(Endpoint::Remote(2, 80), 300);\n"
                    "    *m.get(&e).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(endpoint_ttl(Endpoint::Remote(2, 80)), 300); assert_eq!(endpoint_ttl(Endpoint::Local(9)), 0); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_d1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn tally_bytes(xs: &[u8], weight: u32) -> HashMap<u8, u32> {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &b in xs { m.entry(b).or_insert(0) += weight; }\n"
                    "    m\n"
                    "}\n"
                    "fn main() { let m = tally_bytes(&[1, 2, 1], 3); assert_eq!(m[&1], 6); assert_eq!(m[&2], 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn tally_bytes(xs: &[u8], weight: u32) -> HashMap<u8, u32> {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &b in xs { *m.entry(b).or_insert(0) += weight; }\n"
                    "    m\n"
                    "}\n"
                    "fn main() { let m = tally_bytes(&[1, 2, 1], 3); assert_eq!(m[&1], 6); assert_eq!(m[&2], 3); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_d2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct ScoreMap { scores: BTreeMap<u16, i32>, mult: i32 }\n"
                    "impl ScoreMap {\n"
                    "    fn record(&mut self, id: u16, pts: i32) { self.scores.entry(id).or_insert(0) += pts * self.mult; }\n"
                    "}\n"
                    "fn main() { let mut s = ScoreMap { scores: BTreeMap::new(), mult: 2 }; s.record(5, 3); s.record(5, 4); assert_eq!(s.scores[&5], 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct ScoreMap { scores: BTreeMap<u16, i32>, mult: i32 }\n"
                    "impl ScoreMap {\n"
                    "    fn record(&mut self, id: u16, pts: i32) { *self.scores.entry(id).or_insert(0) += pts * self.mult; }\n"
                    "}\n"
                    "fn main() { let mut s = ScoreMap { scores: BTreeMap::new(), mult: 2 }; s.record(5, 3); s.record(5, 4); assert_eq!(s.scores[&5], 14); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_d3",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn group_sum(pairs: &[(u8, i32)], floor: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(k, v) in pairs { if v >= floor { m.entry(k).or_insert(0) += v; } }\n"
                    "    m.values().sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(group_sum(&[(1, 2), (1, 6), (2, 5)], 4), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn group_sum(pairs: &[(u8, i32)], floor: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(k, v) in pairs { if v >= floor { *m.entry(k).or_insert(0) += v; } }\n"
                    "    m.values().sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(group_sum(&[(1, 2), (1, 6), (2, 5)], 4), 11); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Scaler {\n"
                    "    fn scale(&self, x: i32) -> i32;\n"
                    "    fn unit_scaler() -> Self;\n"
                    "}\n"
                    "struct Gain { k: i32, bias: i32 }\n"
                    "impl Scaler for Gain {\n"
                    "    fn scale(&self, x: i32) -> i32 { x * self.k + self.bias }\n"
                    "    fn unit_scaler() -> Self { Gain { k: 1, bias: 0 } }\n"
                    "}\n"
                    "fn apply_scaler(s: &dyn Scaler, xs: &[i32]) -> i32 { xs.iter().map(|&x| s.scale(x)).sum() }\n"
                    "fn main() { let g = Gain { k: 2, bias: 1 }; let _u = Gain::unit_scaler(); assert_eq!(apply_scaler(&g, &[3, 4]), 16); }\n"
                ),
                "_oracle_gold": (
                    "trait Scaler {\n"
                    "    fn scale(&self, x: i32) -> i32;\n"
                    "    fn unit_scaler() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Gain { k: i32, bias: i32 }\n"
                    "impl Scaler for Gain {\n"
                    "    fn scale(&self, x: i32) -> i32 { x * self.k + self.bias }\n"
                    "    fn unit_scaler() -> Self { Gain { k: 1, bias: 0 } }\n"
                    "}\n"
                    "fn apply_scaler(s: &dyn Scaler, xs: &[i32]) -> i32 { xs.iter().map(|&x| s.scale(x)).sum() }\n"
                    "fn main() { let g = Gain { k: 2, bias: 1 }; let _u = Gain::unit_scaler(); assert_eq!(apply_scaler(&g, &[3, 4]), 16); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Validator {\n"
                    "    fn valid(&self, s: &str) -> bool;\n"
                    "    fn permissive() -> Self;\n"
                    "}\n"
                    "struct MinLen(usize);\n"
                    "impl Validator for MinLen {\n"
                    "    fn valid(&self, s: &str) -> bool { s.len() >= self.0 }\n"
                    "    fn permissive() -> Self { MinLen(0) }\n"
                    "}\n"
                    "fn count_valid(v: &dyn Validator, xs: &[&str]) -> usize { xs.iter().filter(|&&s| v.valid(s)).count() }\n"
                    "fn main() { let v = MinLen(3); let _p = MinLen::permissive(); assert_eq!(count_valid(&v, &[\"a\", \"abc\", \"rust\"]), 2); }\n"
                ),
                "_oracle_gold": (
                    "trait Validator {\n"
                    "    fn valid(&self, s: &str) -> bool;\n"
                    "    fn permissive() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct MinLen(usize);\n"
                    "impl Validator for MinLen {\n"
                    "    fn valid(&self, s: &str) -> bool { s.len() >= self.0 }\n"
                    "    fn permissive() -> Self { MinLen(0) }\n"
                    "}\n"
                    "fn count_valid(v: &dyn Validator, xs: &[&str]) -> usize { xs.iter().filter(|&&s| v.valid(s)).count() }\n"
                    "fn main() { let v = MinLen(3); let _p = MinLen::permissive(); assert_eq!(count_valid(&v, &[\"a\", \"abc\", \"rust\"]), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait MixerFn {\n"
                    "    fn combine(&self, a: u32, b: u32) -> u32;\n"
                    "    fn default_fn() -> Self;\n"
                    "}\n"
                    "struct Weighted(u32);\n"
                    "impl MixerFn for Weighted {\n"
                    "    fn combine(&self, a: u32, b: u32) -> u32 { a * self.0 + b }\n"
                    "    fn default_fn() -> Self { Weighted(1) }\n"
                    "}\n"
                    "fn eval_mix(m: &dyn MixerFn, a: u32, b: u32) -> u32 { m.combine(a, b) }\n"
                    "fn main() { let w = Weighted(3); let d = Weighted::default_fn(); assert_eq!(eval_mix(&w, 2, 5) + eval_mix(&d, 2, 5), 18); }\n"
                ),
                "_oracle_gold": (
                    "trait MixerFn {\n"
                    "    fn combine(&self, a: u32, b: u32) -> u32;\n"
                    "    fn default_fn() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Weighted(u32);\n"
                    "impl MixerFn for Weighted {\n"
                    "    fn combine(&self, a: u32, b: u32) -> u32 { a * self.0 + b }\n"
                    "    fn default_fn() -> Self { Weighted(1) }\n"
                    "}\n"
                    "fn eval_mix(m: &dyn MixerFn, a: u32, b: u32) -> u32 { m.combine(a, b) }\n"
                    "fn main() { let w = Weighted(3); let d = Weighted::default_fn(); assert_eq!(eval_mix(&w, 2, 5) + eval_mix(&d, 2, 5), 18); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v13_c2_f05_btree_ord_gv1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct ChunkKey { part: u8, off: u32, len: u16 }\n"
                    "fn count_chunks(xs: &[(u8, u32, u16)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(part, off, len) in xs { s.insert(ChunkKey { part, off, len }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_chunks(&[(0, 4, 8), (0, 4, 8), (1, 0, 4)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct ChunkKey { part: u8, off: u32, len: u16 }\n"
                    "fn count_chunks(xs: &[(u8, u32, u16)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(part, off, len) in xs { s.insert(ChunkKey { part, off, len }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_chunks(&[(0, 4, 8), (0, 4, 8), (1, 0, 4)]), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f05_btree_ord_gv2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "struct JobId(u8, u32);\n"
                    "fn min_job_val(xs: &[(u8, u32, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, v) in xs { m.insert(JobId(a, b), v); }\n"
                    "    *m.values().next().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(min_job_val(&[(2, 1, 80), (1, 9, 25)]), 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "struct JobId(u8, u32);\n"
                    "fn min_job_val(xs: &[(u8, u32, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, v) in xs { m.insert(JobId(a, b), v); }\n"
                    "    *m.values().next().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(min_job_val(&[(2, 1, 80), (1, 9, 25)]), 25); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_gv1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "struct BucketId { zone: u8, num: u16 }\n"
                    "fn bucket_cap(z: u8, n: u16) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(BucketId { zone: 3, num: 9 }, 128);\n"
                    "    *m.get(&BucketId { zone: z, num: n }).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(bucket_cap(3, 9), 128); assert_eq!(bucket_cap(1, 1), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash, Clone)]\n"
                    "struct BucketId { zone: u8, num: u16 }\n"
                    "fn bucket_cap(z: u8, n: u16) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(BucketId { zone: 3, num: 9 }, 128);\n"
                    "    *m.get(&BucketId { zone: z, num: n }).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(bucket_cap(3, 9), 128); assert_eq!(bucket_cap(1, 1), 0); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_gv2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct SpanId(u16, u16, u8);\n"
                    "fn distinct_spans(xs: &[(u16, u16, u8)], min_len: u16) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b, c) in xs { if b >= min_len { s.insert(SpanId(a, b, c)); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(distinct_spans(&[(1, 2, 0), (1, 2, 0), (3, 1, 1), (4, 5, 1)], 2), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct SpanId(u16, u16, u8);\n"
                    "fn distinct_spans(xs: &[(u16, u16, u8)], min_len: u16) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b, c) in xs { if b >= min_len { s.insert(SpanId(a, b, c)); } }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(distinct_spans(&[(1, 2, 0), (1, 2, 0), (3, 1, 1), (4, 5, 1)], 2), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_gv1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn tally_mods(xs: &[i32], m_div: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &x in xs { m.entry(x.rem_euclid(m_div)).or_insert(0) += x; }\n"
                    "    *m.get(&0).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tally_mods(&[3, 5, 6, 9], 3), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn tally_mods(xs: &[i32], m_div: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &x in xs { *m.entry(x.rem_euclid(m_div)).or_insert(0) += x; }\n"
                    "    *m.get(&0).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tally_mods(&[3, 5, 6, 9], 3), 18); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_gv2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct TagWeight { tbl: BTreeMap<char, u32>, bonus: u32 }\n"
                    "impl TagWeight {\n"
                    "    fn add(&mut self, c: char, w: u32) { self.tbl.entry(c).or_insert(self.bonus) += w; }\n"
                    "}\n"
                    "fn main() { let mut t = TagWeight { tbl: BTreeMap::new(), bonus: 1 }; t.add('k', 4); t.add('k', 2); assert_eq!(t.tbl[&'k'], 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct TagWeight { tbl: BTreeMap<char, u32>, bonus: u32 }\n"
                    "impl TagWeight {\n"
                    "    fn add(&mut self, c: char, w: u32) { *self.tbl.entry(c).or_insert(self.bonus) += w; }\n"
                    "}\n"
                    "fn main() { let mut t = TagWeight { tbl: BTreeMap::new(), bonus: 1 }; t.add('k', 4); t.add('k', 2); assert_eq!(t.tbl[&'k'], 7); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_gv1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Transform {\n"
                    "    fn map_u32(&self, v: u32) -> u32;\n"
                    "    fn nop() -> Self;\n"
                    "}\n"
                    "struct ShiftL(u32);\n"
                    "impl Transform for ShiftL {\n"
                    "    fn map_u32(&self, v: u32) -> u32 { v << self.0 }\n"
                    "    fn nop() -> Self { ShiftL(0) }\n"
                    "}\n"
                    "fn run_tf(t: &dyn Transform, v: u32) -> u32 { t.map_u32(v) }\n"
                    "fn main() { let s = ShiftL(2); let _n = ShiftL::nop(); assert_eq!(run_tf(&s, 3), 12); }\n"
                ),
                "_oracle_gold": (
                    "trait Transform {\n"
                    "    fn map_u32(&self, v: u32) -> u32;\n"
                    "    fn nop() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct ShiftL(u32);\n"
                    "impl Transform for ShiftL {\n"
                    "    fn map_u32(&self, v: u32) -> u32 { v << self.0 }\n"
                    "    fn nop() -> Self { ShiftL(0) }\n"
                    "}\n"
                    "fn run_tf(t: &dyn Transform, v: u32) -> u32 { t.map_u32(v) }\n"
                    "fn main() { let s = ShiftL(2); let _n = ShiftL::nop(); assert_eq!(run_tf(&s, 3), 12); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_gv2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Check {\n"
                    "    fn ok(&self, x: i32) -> bool;\n"
                    "    fn always() -> Self;\n"
                    "}\n"
                    "struct Above(i32);\n"
                    "impl Check for Above {\n"
                    "    fn ok(&self, x: i32) -> bool { x > self.0 }\n"
                    "    fn always() -> Self { Above(i32::MIN) }\n"
                    "}\n"
                    "fn all_ok(cs: &[&dyn Check], x: i32) -> bool { cs.iter().all(|c| c.ok(x)) }\n"
                    "fn main() { let a = Above(3); let b = Above::always(); assert!(all_ok(&[&a, &b], 5)); }\n"
                ),
                "_oracle_gold": (
                    "trait Check {\n"
                    "    fn ok(&self, x: i32) -> bool;\n"
                    "    fn always() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Above(i32);\n"
                    "impl Check for Above {\n"
                    "    fn ok(&self, x: i32) -> bool { x > self.0 }\n"
                    "    fn always() -> Self { Above(i32::MIN) }\n"
                    "}\n"
                    "fn all_ok(cs: &[&dyn Check], x: i32) -> bool { cs.iter().all(|c| c.ok(x)) }\n"
                    "fn main() { let a = Above(3); let b = Above::always(); assert!(all_ok(&[&a, &b], 5)); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v13_c2_f05_btree_ord_t1",
                "family": "btree_ord_derive",
                "buggy": (
                    "mod ordered_idx {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, Debug)]\n"
                    "    pub struct SlotKey { bank: u8, slot: u16 }\n"
                    "    pub struct Table { rows: BTreeMap<SlotKey, i32> }\n"
                    "    impl Table {\n"
                    "        pub fn new() -> Self { Self { rows: BTreeMap::new() } }\n"
                    "        pub fn insert(&mut self, bank: u8, slot: u16, v: i32) { self.rows.insert(SlotKey { bank, slot }, v); }\n"
                    "        pub fn last_val(&self) -> i32 { *self.rows.values().next_back().unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = ordered_idx::Table::new(); t.insert(1, 5, 10); t.insert(2, 1, 77); assert_eq!(t.last_val(), 77); }\n"
                ),
                "_oracle_gold": (
                    "mod ordered_idx {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "    pub struct SlotKey { bank: u8, slot: u16 }\n"
                    "    pub struct Table { rows: BTreeMap<SlotKey, i32> }\n"
                    "    impl Table {\n"
                    "        pub fn new() -> Self { Self { rows: BTreeMap::new() } }\n"
                    "        pub fn insert(&mut self, bank: u8, slot: u16, v: i32) { self.rows.insert(SlotKey { bank, slot }, v); }\n"
                    "        pub fn last_val(&self) -> i32 { *self.rows.values().next_back().unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = ordered_idx::Table::new(); t.insert(1, 5, 10); t.insert(2, 1, 77); assert_eq!(t.last_val(), 77); }\n"
                ),
            },
            {
                "id": "v13_c2_f05_btree_ord_t2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "enum Level { Low(u8), High(u8) }\n"
                    "struct AlertSet { set: BTreeSet<Level> }\n"
                    "impl AlertSet {\n"
                    "    fn record(&mut self, l: Level) { self.set.insert(l); }\n"
                    "    fn count(&self) -> usize { self.set.len() }\n"
                    "}\n"
                    "fn main() { let mut a = AlertSet { set: BTreeSet::new() }; a.record(Level::Low(1)); a.record(Level::Low(1)); a.record(Level::High(2)); assert_eq!(a.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "enum Level { Low(u8), High(u8) }\n"
                    "struct AlertSet { set: BTreeSet<Level> }\n"
                    "impl AlertSet {\n"
                    "    fn record(&mut self, l: Level) { self.set.insert(l); }\n"
                    "    fn count(&self) -> usize { self.set.len() }\n"
                    "}\n"
                    "fn main() { let mut a = AlertSet { set: BTreeSet::new() }; a.record(Level::Low(1)); a.record(Level::Low(1)); a.record(Level::High(2)); assert_eq!(a.count(), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod hash_dir {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Debug)]\n"
                    "    pub struct CellKey { page: u16, row: u16 }\n"
                    "    pub struct Cache { vals: HashMap<CellKey, i32> }\n"
                    "    impl Cache {\n"
                    "        pub fn new() -> Self { Self { vals: HashMap::new() } }\n"
                    "        pub fn put(&mut self, page: u16, row: u16, v: i32) { self.vals.insert(CellKey { page, row }, v); }\n"
                    "        pub fn get(&self, page: u16, row: u16) -> i32 { *self.vals.get(&CellKey { page, row }).unwrap_or(&-1) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = hash_dir::Cache::new(); c.put(3, 4, 88); assert_eq!(c.get(3, 4), 88); assert_eq!(c.get(3, 5), -1); }\n"
                ),
                "_oracle_gold": (
                    "mod hash_dir {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Hash, Debug)]\n"
                    "    pub struct CellKey { page: u16, row: u16 }\n"
                    "    pub struct Cache { vals: HashMap<CellKey, i32> }\n"
                    "    impl Cache {\n"
                    "        pub fn new() -> Self { Self { vals: HashMap::new() } }\n"
                    "        pub fn put(&mut self, page: u16, row: u16, v: i32) { self.vals.insert(CellKey { page, row }, v); }\n"
                    "        pub fn get(&self, page: u16, row: u16) -> i32 { *self.vals.get(&CellKey { page, row }).unwrap_or(&-1) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = hash_dir::Cache::new(); c.put(3, 4, 88); assert_eq!(c.get(3, 4), 88); assert_eq!(c.get(3, 5), -1); }\n"
                ),
            },
            {
                "id": "v13_c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct SigKey { op: u8, arg: u32 }\n"
                    "struct Dedup { seen: HashSet<SigKey>, total: usize }\n"
                    "impl Dedup {\n"
                    "    fn feed(&mut self, op: u8, arg: u32) { self.total += 1; self.seen.insert(SigKey { op, arg }); }\n"
                    "    fn unique(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut d = Dedup { seen: HashSet::new(), total: 0 }; d.feed(1, 7); d.feed(1, 7); d.feed(2, 7); assert_eq!(d.unique(), 2); assert_eq!(d.total, 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct SigKey { op: u8, arg: u32 }\n"
                    "struct Dedup { seen: HashSet<SigKey>, total: usize }\n"
                    "impl Dedup {\n"
                    "    fn feed(&mut self, op: u8, arg: u32) { self.total += 1; self.seen.insert(SigKey { op, arg }); }\n"
                    "    fn unique(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut d = Dedup { seen: HashSet::new(), total: 0 }; d.feed(1, 7); d.feed(1, 7); d.feed(2, 7); assert_eq!(d.unique(), 2); assert_eq!(d.total, 3); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_t1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "mod hist_mod {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Tally { counts: HashMap<u16, u32>, scale: u32 }\n"
                    "    impl Tally {\n"
                    "        pub fn new(scale: u32) -> Self { Self { counts: HashMap::new(), scale } }\n"
                    "        pub fn hit(&mut self, id: u16, n: u32) { self.counts.entry(id).or_insert(0) += n * self.scale; }\n"
                    "        pub fn read(&self, id: u16) -> u32 { *self.counts.get(&id).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = hist_mod::Tally::new(3); t.hit(7, 2); t.hit(7, 4); assert_eq!(t.read(7), 18); }\n"
                ),
                "_oracle_gold": (
                    "mod hist_mod {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Tally { counts: HashMap<u16, u32>, scale: u32 }\n"
                    "    impl Tally {\n"
                    "        pub fn new(scale: u32) -> Self { Self { counts: HashMap::new(), scale } }\n"
                    "        pub fn hit(&mut self, id: u16, n: u32) { *self.counts.entry(id).or_insert(0) += n * self.scale; }\n"
                    "        pub fn read(&self, id: u16) -> u32 { *self.counts.get(&id).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = hist_mod::Tally::new(3); t.hit(7, 2); t.hit(7, 4); assert_eq!(t.read(7), 18); }\n"
                ),
            },
            {
                "id": "v13_c2_f07_entry_deref_t2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct BucketSum { sums: BTreeMap<i32, i32>, width: i32 }\n"
                    "impl BucketSum {\n"
                    "    fn feed(&mut self, xs: &[i32]) {\n"
                    "        for &x in xs { self.sums.entry(x / self.width).or_insert(0) += x; }\n"
                    "    }\n"
                    "    fn bucket(&self, idx: i32) -> i32 { *self.sums.get(&idx).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut b = BucketSum { sums: BTreeMap::new(), width: 10 }; b.feed(&[12, 15, 21]); assert_eq!(b.bucket(1), 27); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct BucketSum { sums: BTreeMap<i32, i32>, width: i32 }\n"
                    "impl BucketSum {\n"
                    "    fn feed(&mut self, xs: &[i32]) {\n"
                    "        for &x in xs { *self.sums.entry(x / self.width).or_insert(0) += x; }\n"
                    "    }\n"
                    "    fn bucket(&self, idx: i32) -> i32 { *self.sums.get(&idx).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut b = BucketSum { sums: BTreeMap::new(), width: 10 }; b.feed(&[12, 15, 21]); assert_eq!(b.bucket(1), 27); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod filter_dyn {\n"
                    "    pub trait Pred {\n"
                    "        fn test(&self, x: i32) -> bool;\n"
                    "        fn allow_all() -> Self;\n"
                    "    }\n"
                    "    pub struct MinV(pub i32);\n"
                    "    impl Pred for MinV {\n"
                    "        fn test(&self, x: i32) -> bool { x >= self.0 }\n"
                    "        fn allow_all() -> Self { MinV(i32::MIN) }\n"
                    "    }\n"
                    "    pub fn count_pass(preds: &[&dyn Pred], xs: &[i32]) -> usize {\n"
                    "        xs.iter().filter(|&&x| preds.iter().all(|p| p.test(x))).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use filter_dyn::{MinV, Pred}; let a = MinV(4); let b = MinV::allow_all(); assert_eq!(filter_dyn::count_pass(&[&a, &b], &[1, 4, 7]), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod filter_dyn {\n"
                    "    pub trait Pred {\n"
                    "        fn test(&self, x: i32) -> bool;\n"
                    "        fn allow_all() -> Self where Self: Sized;\n"
                    "    }\n"
                    "    pub struct MinV(pub i32);\n"
                    "    impl Pred for MinV {\n"
                    "        fn test(&self, x: i32) -> bool { x >= self.0 }\n"
                    "        fn allow_all() -> Self { MinV(i32::MIN) }\n"
                    "    }\n"
                    "    pub fn count_pass(preds: &[&dyn Pred], xs: &[i32]) -> usize {\n"
                    "        xs.iter().filter(|&&x| preds.iter().all(|p| p.test(x))).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use filter_dyn::{MinV, Pred}; let a = MinV(4); let b = MinV::allow_all(); assert_eq!(filter_dyn::count_pass(&[&a, &b], &[1, 4, 7]), 2); }\n"
                ),
            },
            {
                "id": "v13_c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait FeeCalc {\n"
                    "    fn fee(&self, amt: u32) -> u32;\n"
                    "    fn free() -> Self;\n"
                    "}\n"
                    "struct Pct(u32);\n"
                    "impl FeeCalc for Pct {\n"
                    "    fn fee(&self, amt: u32) -> u32 { amt * self.0 / 100 }\n"
                    "    fn free() -> Self { Pct(0) }\n"
                    "}\n"
                    "struct Checkout { calc: Box<dyn FeeCalc>, base: u32 }\n"
                    "impl Checkout { fn due(&self, amt: u32) -> u32 { amt + self.calc.fee(amt) + self.base } }\n"
                    "fn main() { let _f = Pct::free(); let c = Checkout { calc: Box::new(Pct(10)), base: 2 }; assert_eq!(c.due(50), 57); }\n"
                ),
                "_oracle_gold": (
                    "trait FeeCalc {\n"
                    "    fn fee(&self, amt: u32) -> u32;\n"
                    "    fn free() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Pct(u32);\n"
                    "impl FeeCalc for Pct {\n"
                    "    fn fee(&self, amt: u32) -> u32 { amt * self.0 / 100 }\n"
                    "    fn free() -> Self { Pct(0) }\n"
                    "}\n"
                    "struct Checkout { calc: Box<dyn FeeCalc>, base: u32 }\n"
                    "impl Checkout { fn due(&self, amt: u32) -> u32 { amt + self.calc.fee(amt) + self.base } }\n"
                    "fn main() { let _f = Pct::free(); let c = Checkout { calc: Box::new(Pct(10)), base: 2 }; assert_eq!(c.due(50), 57); }\n"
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
                "id": "v13_c3_f09_mutex_d1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn collect_gt_m(m: &Mutex<Vec<i32>>, xs: &[i32], lo: i32) -> i32 {\n"
                    "    for &x in xs { if x > lo { m.push(x); } }\n"
                    "    m.lock().unwrap().iter().sum()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); assert_eq!(collect_gt_m(&m, &[1, 6, 3, 8], 4), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn collect_gt_m(m: &Mutex<Vec<i32>>, xs: &[i32], lo: i32) -> i32 {\n"
                    "    for &x in xs { if x > lo { m.lock().unwrap().push(x); } }\n"
                    "    m.lock().unwrap().iter().sum()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); assert_eq!(collect_gt_m(&m, &[1, 6, 3, 8], 4), 14); }\n"
                ),
            },
            {
                "id": "v13_c3_f09_mutex_d2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SyncAcc { sum: Mutex<i32>, cap: i32 }\n"
                    "impl SyncAcc {\n"
                    "    fn add_capped(&self, v: i32) {\n"
                    "        let next = (*self.sum.lock().unwrap() + v).min(self.cap);\n"
                    "        *self.sum = next;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SyncAcc { sum: Mutex::new(6), cap: 10 }; s.add_capped(8); assert_eq!(*s.sum.lock().unwrap(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SyncAcc { sum: Mutex<i32>, cap: i32 }\n"
                    "impl SyncAcc {\n"
                    "    fn add_capped(&self, v: i32) {\n"
                    "        let next = (*self.sum.lock().unwrap() + v).min(self.cap);\n"
                    "        *self.sum.lock().unwrap() = next;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SyncAcc { sum: Mutex::new(6), cap: 10 }; s.add_capped(8); assert_eq!(*s.sum.lock().unwrap(), 10); }\n"
                ),
            },
            {
                "id": "v13_c3_f09_mutex_d3",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn join_into_m(buf: &Mutex<String>, parts: &[&str], sep: char) -> usize {\n"
                    "    for (i, p) in parts.iter().enumerate() {\n"
                    "        if i > 0 { buf.push(sep); }\n"
                    "        buf.lock().unwrap().push_str(p);\n"
                    "    }\n"
                    "    buf.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let b = Mutex::new(String::new()); assert_eq!(join_into_m(&b, &[\"a\", \"bc\"], '-'), 4); assert_eq!(*b.lock().unwrap(), \"a-bc\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn join_into_m(buf: &Mutex<String>, parts: &[&str], sep: char) -> usize {\n"
                    "    for (i, p) in parts.iter().enumerate() {\n"
                    "        if i > 0 { buf.lock().unwrap().push(sep); }\n"
                    "        buf.lock().unwrap().push_str(p);\n"
                    "    }\n"
                    "    buf.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let b = Mutex::new(String::new()); assert_eq!(join_into_m(&b, &[\"a\", \"bc\"], '-'), 4); assert_eq!(*b.lock().unwrap(), \"a-bc\"); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_d1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn add_scaled_rw(slot: &RwLock<i32>, xs: &[i32], mult: i32) -> i32 {\n"
                    "    for &x in xs { *slot += x * mult; }\n"
                    "    *slot.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(2); assert_eq!(add_scaled_rw(&r, &[1, 2], 5), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn add_scaled_rw(slot: &RwLock<i32>, xs: &[i32], mult: i32) -> i32 {\n"
                    "    for &x in xs { *slot.write().unwrap() += x * mult; }\n"
                    "    *slot.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(2); assert_eq!(add_scaled_rw(&r, &[1, 2], 5), 17); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_d2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct LogRw { items: RwLock<Vec<u16>>, tag: u16 }\n"
                    "impl LogRw {\n"
                    "    fn record(&self, v: u16) { self.items.push(v ^ self.tag); }\n"
                    "}\n"
                    "fn main() { let l = LogRw { items: RwLock::new(Vec::new()), tag: 3 }; l.record(5); assert_eq!(*l.items.read().unwrap(), vec![6]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct LogRw { items: RwLock<Vec<u16>>, tag: u16 }\n"
                    "impl LogRw {\n"
                    "    fn record(&self, v: u16) { self.items.write().unwrap().push(v ^ self.tag); }\n"
                    "}\n"
                    "fn main() { let l = LogRw { items: RwLock::new(Vec::new()), tag: 3 }; l.record(5); assert_eq!(*l.items.read().unwrap(), vec![6]); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_d3",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn reverse_rw(buf: &RwLock<Vec<i32>>, trim: usize) {\n"
                    "    buf.reverse();\n"
                    "    buf.write().unwrap().truncate(trim);\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 2, 3, 4]); reverse_rw(&r, 2); assert_eq!(*r.read().unwrap(), vec![4, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn reverse_rw(buf: &RwLock<Vec<i32>>, trim: usize) {\n"
                    "    buf.write().unwrap().reverse();\n"
                    "    buf.write().unwrap().truncate(trim);\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 2, 3, 4]); reverse_rw(&r, 2); assert_eq!(*r.read().unwrap(), vec![4, 3]); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_d1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn count_gt_rw(r: &RwLock<Vec<i32>>, lo: i32) -> usize {\n"
                    "    r.iter().filter(|&&x| x > lo).count()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 6, 4, 9]); assert_eq!(count_gt_rw(&r, 5), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn count_gt_rw(r: &RwLock<Vec<i32>>, lo: i32) -> usize {\n"
                    "    r.read().unwrap().iter().filter(|&&x| x > lo).count()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 6, 4, 9]); assert_eq!(count_gt_rw(&r, 5), 2); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_d2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct SuffixRw { txt: RwLock<String>, tail: &'static str, min_len: usize }\n"
                    "impl SuffixRw {\n"
                    "    fn has_tail(&self) -> bool { self.txt.len() >= self.min_len && self.txt.read().unwrap().ends_with(self.tail) }\n"
                    "}\n"
                    "fn main() { let s = SuffixRw { txt: RwLock::new(String::from(\"mod.rs\")), tail: \".rs\", min_len: 4 }; assert!(s.has_tail()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct SuffixRw { txt: RwLock<String>, tail: &'static str, min_len: usize }\n"
                    "impl SuffixRw {\n"
                    "    fn has_tail(&self) -> bool { self.txt.read().unwrap().len() >= self.min_len && self.txt.read().unwrap().ends_with(self.tail) }\n"
                    "}\n"
                    "fn main() { let s = SuffixRw { txt: RwLock::new(String::from(\"mod.rs\")), tail: \".rs\", min_len: 4 }; assert!(s.has_tail()); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_d3",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn last_plus(r: &RwLock<Vec<i32>>, bias: i32) -> i32 {\n"
                    "    r.last().copied().unwrap_or(0) + bias\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![3, 8]); assert_eq!(last_plus(&r, 4), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn last_plus(r: &RwLock<Vec<i32>>, bias: i32) -> i32 {\n"
                    "    r.read().unwrap().last().copied().unwrap_or(0) + bias\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![3, 8]); assert_eq!(last_plus(&r, 4), 12); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_d1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_even_atomic(c: &AtomicUsize, xs: &[usize]) -> usize {\n"
                    "    for &x in xs { if x % 2 == 0 { *c += x; } }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(3); assert_eq!(add_even_atomic(&c, &[1, 4, 5, 6]), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_even_atomic(c: &AtomicUsize, xs: &[usize]) -> usize {\n"
                    "    for &x in xs { if x % 2 == 0 { c.fetch_add(x, Ordering::Relaxed); } }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(3); assert_eq!(add_even_atomic(&c, &[1, 4, 5, 6]), 13); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_d2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct FrameCtr { frames: AtomicUsize, pad: usize }\n"
                    "impl FrameCtr {\n"
                    "    fn send(&self, bytes: usize) -> usize { *self.frames += bytes + self.pad; self.frames.load(Ordering::Relaxed) }\n"
                    "}\n"
                    "fn main() { let f = FrameCtr { frames: AtomicUsize::new(1), pad: 2 }; assert_eq!(f.send(7), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct FrameCtr { frames: AtomicUsize, pad: usize }\n"
                    "impl FrameCtr {\n"
                    "    fn send(&self, bytes: usize) -> usize { self.frames.fetch_add(bytes + self.pad, Ordering::Relaxed); self.frames.load(Ordering::Relaxed) }\n"
                    "}\n"
                    "fn main() { let f = FrameCtr { frames: AtomicUsize::new(1), pad: 2 }; assert_eq!(f.send(7), 10); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_d3",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn bump_twice(c: &AtomicUsize, a: usize, b: usize) -> usize {\n"
                    "    *c += a + b;\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(4); assert_eq!(bump_twice(&c, 2, 5), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn bump_twice(c: &AtomicUsize, a: usize, b: usize) -> usize {\n"
                    "    c.fetch_add(a + b, Ordering::SeqCst);\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(4); assert_eq!(bump_twice(&c, 2, 5), 11); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v13_c3_f09_mutex_gv1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SafeVec { xs: Mutex<Vec<u32>>, mult: u32 }\n"
                    "impl SafeVec {\n"
                    "    fn add(&self, x: u32) { self.xs.push(x * self.mult); }\n"
                    "}\n"
                    "fn main() { let s = SafeVec { xs: Mutex::new(Vec::new()), mult: 4 }; s.add(3); assert_eq!(*s.xs.lock().unwrap(), vec![12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SafeVec { xs: Mutex<Vec<u32>>, mult: u32 }\n"
                    "impl SafeVec {\n"
                    "    fn add(&self, x: u32) { self.xs.lock().unwrap().push(x * self.mult); }\n"
                    "}\n"
                    "fn main() { let s = SafeVec { xs: Mutex::new(Vec::new()), mult: 4 }; s.add(3); assert_eq!(*s.xs.lock().unwrap(), vec![12]); }\n"
                ),
            },
            {
                "id": "v13_c3_f09_mutex_gv2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn sub_safe(m: &Mutex<i32>, d: i32) -> i32 {\n"
                    "    *m -= d;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(15); assert_eq!(sub_safe(&m, 6), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn sub_safe(m: &Mutex<i32>, d: i32) -> i32 {\n"
                    "    *m.lock().unwrap() -= d;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(15); assert_eq!(sub_safe(&m, 6), 9); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_gv1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct TallyRw { sum: RwLock<i64>, bias: i64 }\n"
                    "impl TallyRw {\n"
                    "    fn feed(&self, xs: &[i64]) { for &x in xs { *self.sum += x + self.bias; } }\n"
                    "}\n"
                    "fn main() { let t = TallyRw { sum: RwLock::new(0), bias: 2 }; t.feed(&[3, 5]); assert_eq!(*t.sum.read().unwrap(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct TallyRw { sum: RwLock<i64>, bias: i64 }\n"
                    "impl TallyRw {\n"
                    "    fn feed(&self, xs: &[i64]) { for &x in xs { *self.sum.write().unwrap() += x + self.bias; } }\n"
                    "}\n"
                    "fn main() { let t = TallyRw { sum: RwLock::new(0), bias: 2 }; t.feed(&[3, 5]); assert_eq!(*t.sum.read().unwrap(), 12); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_gv2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn extend_rw(r: &RwLock<Vec<u8>>, tail: &[u8]) {\n"
                    "    r.extend_from_slice(tail);\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1]); extend_rw(&r, &[2, 3]); assert_eq!(*r.read().unwrap(), vec![1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn extend_rw(r: &RwLock<Vec<u8>>, tail: &[u8]) {\n"
                    "    r.write().unwrap().extend_from_slice(tail);\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1]); extend_rw(&r, &[2, 3]); assert_eq!(*r.read().unwrap(), vec![1, 2, 3]); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_gv1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct BufRw { xs: RwLock<Vec<u32>>, k: usize }\n"
                    "impl BufRw {\n"
                    "    fn head_sum(&self) -> u32 { self.xs.iter().take(self.k).sum() }\n"
                    "}\n"
                    "fn main() { let b = BufRw { xs: RwLock::new(vec![3, 4, 9]), k: 2 }; assert_eq!(b.head_sum(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct BufRw { xs: RwLock<Vec<u32>>, k: usize }\n"
                    "impl BufRw {\n"
                    "    fn head_sum(&self) -> u32 { self.xs.read().unwrap().iter().take(self.k).sum() }\n"
                    "}\n"
                    "fn main() { let b = BufRw { xs: RwLock::new(vec![3, 4, 9]), k: 2 }; assert_eq!(b.head_sum(), 7); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_gv2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn contains_sub(s: &RwLock<String>, sub: &str) -> bool {\n"
                    "    s.contains(sub)\n"
                    "}\n"
                    "fn main() { let s = RwLock::new(String::from(\"synapse_v13\")); assert!(contains_sub(&s, \"v13\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn contains_sub(s: &RwLock<String>, sub: &str) -> bool {\n"
                    "    s.read().unwrap().contains(sub)\n"
                    "}\n"
                    "fn main() { let s = RwLock::new(String::from(\"synapse_v13\")); assert!(contains_sub(&s, \"v13\")); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_gv1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct TickAtomic { n: AtomicUsize, mult: usize, bias: usize }\n"
                    "impl TickAtomic {\n"
                    "    fn bump(&self, k: usize) -> usize { *self.n += k * self.mult + self.bias; self.n.load(Ordering::Relaxed) }\n"
                    "}\n"
                    "fn main() { let t = TickAtomic { n: AtomicUsize::new(1), mult: 2, bias: 3 }; assert_eq!(t.bump(4), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct TickAtomic { n: AtomicUsize, mult: usize, bias: usize }\n"
                    "impl TickAtomic {\n"
                    "    fn bump(&self, k: usize) -> usize { self.n.fetch_add(k * self.mult + self.bias, Ordering::Relaxed); self.n.load(Ordering::Relaxed) }\n"
                    "}\n"
                    "fn main() { let t = TickAtomic { n: AtomicUsize::new(1), mult: 2, bias: 3 }; assert_eq!(t.bump(4), 12); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_gv2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_nonempty_strs(c: &AtomicUsize, xs: &[&str]) -> usize {\n"
                    "    for s in xs { if !s.is_empty() { *c += 1; } }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(0); assert_eq!(count_nonempty_strs(&c, &[\"a\", \"\", \"bc\"]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_nonempty_strs(c: &AtomicUsize, xs: &[&str]) -> usize {\n"
                    "    for s in xs { if !s.is_empty() { c.fetch_add(1, Ordering::Relaxed); } }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(0); assert_eq!(count_nonempty_strs(&c, &[\"a\", \"\", \"bc\"]), 2); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v13_c3_f09_mutex_t1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "mod safe_log {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Ring { vals: Mutex<Vec<u32>>, cap: usize }\n"
                    "    impl Ring {\n"
                    "        pub fn new(cap: usize) -> Self { Self { vals: Mutex::new(Vec::new()), cap } }\n"
                    "        pub fn push(&self, x: u32) {\n"
                    "            if self.vals.lock().unwrap().len() < self.cap { self.vals.push(x); }\n"
                    "        }\n"
                    "        pub fn sum(&self) -> u32 { self.vals.lock().unwrap().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = safe_log::Ring::new(2); r.push(4); r.push(6); r.push(9); assert_eq!(r.sum(), 10); }\n"
                ),
                "_oracle_gold": (
                    "mod safe_log {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Ring { vals: Mutex<Vec<u32>>, cap: usize }\n"
                    "    impl Ring {\n"
                    "        pub fn new(cap: usize) -> Self { Self { vals: Mutex::new(Vec::new()), cap } }\n"
                    "        pub fn push(&self, x: u32) {\n"
                    "            if self.vals.lock().unwrap().len() < self.cap { self.vals.lock().unwrap().push(x); }\n"
                    "        }\n"
                    "        pub fn sum(&self) -> u32 { self.vals.lock().unwrap().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = safe_log::Ring::new(2); r.push(4); r.push(6); r.push(9); assert_eq!(r.sum(), 10); }\n"
                ),
            },
            {
                "id": "v13_c3_f09_mutex_t2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SafeText { out: Mutex<String>, sep: &'static str }\n"
                    "impl SafeText {\n"
                    "    fn append(&self, s: &str) {\n"
                    "        if !self.out.lock().unwrap().is_empty() { self.out.push_str(self.sep); }\n"
                    "        self.out.lock().unwrap().push_str(s);\n"
                    "    }\n"
                    "    fn read(&self) -> String { self.out.lock().unwrap().clone() }\n"
                    "}\n"
                    "fn main() { let t = SafeText { out: Mutex::new(String::new()), sep: \",\" }; t.append(\"a\"); t.append(\"b\"); assert_eq!(t.read(), \"a,b\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SafeText { out: Mutex<String>, sep: &'static str }\n"
                    "impl SafeText {\n"
                    "    fn append(&self, s: &str) {\n"
                    "        if !self.out.lock().unwrap().is_empty() { self.out.lock().unwrap().push_str(self.sep); }\n"
                    "        self.out.lock().unwrap().push_str(s);\n"
                    "    }\n"
                    "    fn read(&self) -> String { self.out.lock().unwrap().clone() }\n"
                    "}\n"
                    "fn main() { let t = SafeText { out: Mutex::new(String::new()), sep: \",\" }; t.append(\"a\"); t.append(\"b\"); assert_eq!(t.read(), \"a,b\"); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_t1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "mod rw_store {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Acc { total: RwLock<i32>, scale: i32 }\n"
                    "    impl Acc {\n"
                    "        pub fn new(init: i32, scale: i32) -> Self { Self { total: RwLock::new(init), scale } }\n"
                    "        pub fn add(&self, x: i32) { *self.total += x * self.scale; }\n"
                    "        pub fn read(&self) -> i32 { *self.total.read().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = rw_store::Acc::new(3, 4); a.add(2); a.add(5); assert_eq!(a.read(), 31); }\n"
                ),
                "_oracle_gold": (
                    "mod rw_store {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Acc { total: RwLock<i32>, scale: i32 }\n"
                    "    impl Acc {\n"
                    "        pub fn new(init: i32, scale: i32) -> Self { Self { total: RwLock::new(init), scale } }\n"
                    "        pub fn add(&self, x: i32) { *self.total.write().unwrap() += x * self.scale; }\n"
                    "        pub fn read(&self) -> i32 { *self.total.read().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = rw_store::Acc::new(3, 4); a.add(2); a.add(5); assert_eq!(a.read(), 31); }\n"
                ),
            },
            {
                "id": "v13_c3_f10_rwlock_w_t2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct NoteRw { text: RwLock<String>, suffix: char }\n"
                    "impl NoteRw {\n"
                    "    fn push_word(&self, w: &str) {\n"
                    "        self.text.push_str(w);\n"
                    "        self.text.write().unwrap().push(self.suffix);\n"
                    "    }\n"
                    "    fn snapshot(&self) -> String { self.text.read().unwrap().clone() }\n"
                    "}\n"
                    "fn main() { let n = NoteRw { text: RwLock::new(String::new()), suffix: ';' }; n.push_word(\"x\"); n.push_word(\"y\"); assert_eq!(n.snapshot(), \"x;y;\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct NoteRw { text: RwLock<String>, suffix: char }\n"
                    "impl NoteRw {\n"
                    "    fn push_word(&self, w: &str) {\n"
                    "        self.text.write().unwrap().push_str(w);\n"
                    "        self.text.write().unwrap().push(self.suffix);\n"
                    "    }\n"
                    "    fn snapshot(&self) -> String { self.text.read().unwrap().clone() }\n"
                    "}\n"
                    "fn main() { let n = NoteRw { text: RwLock::new(String::new()), suffix: ';' }; n.push_word(\"x\"); n.push_word(\"y\"); assert_eq!(n.snapshot(), \"x;y;\"); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_t1",
                "family": "rwlock_read_get",
                "buggy": (
                    "mod rw_query {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Pool { nums: RwLock<Vec<u32>>, floor: u32 }\n"
                    "    impl Pool {\n"
                    "        pub fn new(v: Vec<u32>, floor: u32) -> Self { Self { nums: RwLock::new(v), floor } }\n"
                    "        pub fn add(&self, x: u32) { self.nums.write().unwrap().push(x); }\n"
                    "        pub fn sum_ok(&self) -> u32 { self.nums.iter().copied().filter(|&v| v >= self.floor).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = rw_query::Pool::new(vec![2, 5], 4); p.add(8); assert_eq!(p.sum_ok(), 13); }\n"
                ),
                "_oracle_gold": (
                    "mod rw_query {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Pool { nums: RwLock<Vec<u32>>, floor: u32 }\n"
                    "    impl Pool {\n"
                    "        pub fn new(v: Vec<u32>, floor: u32) -> Self { Self { nums: RwLock::new(v), floor } }\n"
                    "        pub fn add(&self, x: u32) { self.nums.write().unwrap().push(x); }\n"
                    "        pub fn sum_ok(&self) -> u32 { self.nums.read().unwrap().iter().copied().filter(|&v| v >= self.floor).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = rw_query::Pool::new(vec![2, 5], 4); p.add(8); assert_eq!(p.sum_ok(), 13); }\n"
                ),
            },
            {
                "id": "v13_c3_f11_rwlock_r_t2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct PrefixRw { s: RwLock<String>, pfx: &'static str }\n"
                    "impl PrefixRw {\n"
                    "    fn set(&self, v: &str) { *self.s.write().unwrap() = v.to_string(); }\n"
                    "    fn matches(&self) -> bool { self.s.starts_with(self.pfx) }\n"
                    "}\n"
                    "fn main() { let p = PrefixRw { s: RwLock::new(String::new()), pfx: \"v13\" }; p.set(\"v13_ok\"); assert!(p.matches()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct PrefixRw { s: RwLock<String>, pfx: &'static str }\n"
                    "impl PrefixRw {\n"
                    "    fn set(&self, v: &str) { *self.s.write().unwrap() = v.to_string(); }\n"
                    "    fn matches(&self) -> bool { self.s.read().unwrap().starts_with(self.pfx) }\n"
                    "}\n"
                    "fn main() { let p = PrefixRw { s: RwLock::new(String::new()), pfx: \"v13\" }; p.set(\"v13_ok\"); assert!(p.matches()); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_t1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "mod atomic_net {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub struct Meter { bytes: AtomicUsize, hdr: usize, enabled: bool }\n"
                    "    impl Meter {\n"
                    "        pub fn new(hdr: usize, enabled: bool) -> Self { Self { bytes: AtomicUsize::new(0), hdr, enabled } }\n"
                    "        pub fn send(&self, n: usize) { if self.enabled { *self.bytes += n + self.hdr; } }\n"
                    "        pub fn sent(&self) -> usize { self.bytes.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = atomic_net::Meter::new(4, true); m.send(10); m.send(6); assert_eq!(m.sent(), 24); }\n"
                ),
                "_oracle_gold": (
                    "mod atomic_net {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub struct Meter { bytes: AtomicUsize, hdr: usize, enabled: bool }\n"
                    "    impl Meter {\n"
                    "        pub fn new(hdr: usize, enabled: bool) -> Self { Self { bytes: AtomicUsize::new(0), hdr, enabled } }\n"
                    "        pub fn send(&self, n: usize) { if self.enabled { self.bytes.fetch_add(n + self.hdr, Ordering::Relaxed); } }\n"
                    "        pub fn sent(&self) -> usize { self.bytes.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = atomic_net::Meter::new(4, true); m.send(10); m.send(6); assert_eq!(m.sent(), 24); }\n"
                ),
            },
            {
                "id": "v13_c3_f12_atomic_add_t2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct BatchAtomic { total: AtomicUsize, scale: usize }\n"
                    "impl BatchAtomic {\n"
                    "    fn ingest(&self, xs: &[usize]) {\n"
                    "        for &x in xs { *self.total += x * self.scale; }\n"
                    "    }\n"
                    "    fn read(&self) -> usize { self.total.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let b = BatchAtomic { total: AtomicUsize::new(1), scale: 3 }; b.ingest(&[2, 5]); assert_eq!(b.read(), 22); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct BatchAtomic { total: AtomicUsize, scale: usize }\n"
                    "impl BatchAtomic {\n"
                    "    fn ingest(&self, xs: &[usize]) {\n"
                    "        for &x in xs { self.total.fetch_add(x * self.scale, Ordering::SeqCst); }\n"
                    "    }\n"
                    "    fn read(&self) -> usize { self.total.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let b = BatchAtomic { total: AtomicUsize::new(1), scale: 3 }; b.ingest(&[2, 5]); assert_eq!(b.read(), 22); }\n"
                ),
            },
        ],
    },
}
