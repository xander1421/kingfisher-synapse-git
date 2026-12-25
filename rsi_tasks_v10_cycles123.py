"""Virgin 5-Cycle Zero-Skeleton-Overlap Rust Benchmark — Cycles 1 to 3 (`rsi_tasks_v10_cycles123.py`).

100% virgin programs NEVER evaluated before frozen RSI v10 pre-registration commit!
Programmatically verified against ALL 252 tasks in V8 + V9 (`0` overlap) and pairwise unique (`134/134`).
"""
from __future__ import annotations

from typing import Dict, List

RAW_V10_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Interior Mutability & Single-Element Borrowing (4 families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: refcell_borrow_mut ---
            {
                "id": "v10_c1_f01_refcell_mut_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn prepend_code(buf: &RefCell<String>, code: &str) -> usize {\n"
                    "    buf.push_str(code);\n"
                    "    buf.borrow().len()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(String::from(\"id=\")); assert_eq!(prepend_code(&b, \"77\"), 5); assert_eq!(&*b.borrow(), \"id=77\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn prepend_code(buf: &RefCell<String>, code: &str) -> usize {\n"
                    "    buf.borrow_mut().push_str(code);\n"
                    "    buf.borrow().len()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(String::from(\"id=\")); assert_eq!(prepend_code(&b, \"77\"), 5); assert_eq!(&*b.borrow(), \"id=77\"); }\n"
                ),
            },
            {
                "id": "v10_c1_f01_refcell_mut_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Ring { slots: RefCell<Vec<i32>>, max_len: usize, scale: i32 }\n"
                    "impl Ring {\n"
                    "    fn insert(&self, v: i32) {\n"
                    "        if self.slots.borrow().len() < self.max_len { self.slots.push(v * self.scale); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Ring { slots: RefCell::new(Vec::new()), max_len: 2, scale: 3 }; r.insert(2); r.insert(5); r.insert(9); assert_eq!(&*r.slots.borrow(), &[6, 15]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Ring { slots: RefCell<Vec<i32>>, max_len: usize, scale: i32 }\n"
                    "impl Ring {\n"
                    "    fn insert(&self, v: i32) {\n"
                    "        if self.slots.borrow().len() < self.max_len { self.slots.borrow_mut().push(v * self.scale); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Ring { slots: RefCell::new(Vec::new()), max_len: 2, scale: 3 }; r.insert(2); r.insert(5); r.insert(9); assert_eq!(&*r.slots.borrow(), &[6, 15]); }\n"
                ),
            },
            {
                "id": "v10_c1_f01_refcell_mut_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn collect_div3(nums: &[i32], dst: &RefCell<Vec<i32>>) -> usize {\n"
                    "    for &v in nums { if v % 3 == 0 { dst.push(v); } }\n"
                    "    dst.borrow().len()\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); assert_eq!(collect_div3(&[3, 4, 9, 10], &d), 2); assert_eq!(&*d.borrow(), &[3, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn collect_div3(nums: &[i32], dst: &RefCell<Vec<i32>>) -> usize {\n"
                    "    for &v in nums { if v % 3 == 0 { dst.borrow_mut().push(v); } }\n"
                    "    dst.borrow().len()\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); assert_eq!(collect_div3(&[3, 4, 9, 10], &d), 2); assert_eq!(&*d.borrow(), &[3, 9]); }\n"
                ),
            },
            # --- Family 1.2: refcell_borrow_read ---
            {
                "id": "v10_c1_f02_refcell_read_d1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn last_or_zero(v: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    *v.last().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![4, 11, 23]); assert_eq!(last_or_zero(&b), 23); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn last_or_zero(v: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    *v.borrow().last().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![4, 11, 23]); assert_eq!(last_or_zero(&b), 23); }\n"
                ),
            },
            {
                "id": "v10_c1_f02_refcell_read_d2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Banner { msg: RefCell<String>, active: bool }\n"
                    "impl Banner {\n"
                    "    fn ends_bang(&self) -> bool {\n"
                    "        self.active && self.msg.ends_with('!')\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Banner { msg: RefCell::new(String::from(\"go!\")), active: true }; assert!(b.ends_bang()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Banner { msg: RefCell<String>, active: bool }\n"
                    "impl Banner {\n"
                    "    fn ends_bang(&self) -> bool {\n"
                    "        self.active && self.msg.borrow().ends_with('!')\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Banner { msg: RefCell::new(String::from(\"go!\")), active: true }; assert!(b.ends_bang()); }\n"
                ),
            },
            {
                "id": "v10_c1_f02_refcell_read_d3",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn count_above(xs: &RefCell<Vec<i32>>, cut: i32) -> usize {\n"
                    "    let mut n = 0;\n"
                    "    for &v in xs.iter() { if v > cut { n += 1; } }\n"
                    "    n\n"
                    "}\n"
                    "fn main() { let c = RefCell::new(vec![1, 7, 3, 9]); assert_eq!(count_above(&c, 5), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn count_above(xs: &RefCell<Vec<i32>>, cut: i32) -> usize {\n"
                    "    let mut n = 0;\n"
                    "    for &v in xs.borrow().iter() { if v > cut { n += 1; } }\n"
                    "    n\n"
                    "}\n"
                    "fn main() { let c = RefCell::new(vec![1, 7, 3, 9]); assert_eq!(count_above(&c, 5), 2); }\n"
                ),
            },
            # --- Family 1.3: cell_set_get ---
            {
                "id": "v10_c1_f03_cell_set_d1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn scale_add(c: &Cell<i32>, k: i32) -> i32 {\n"
                    "    *c += k * 2;\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(3); assert_eq!(scale_add(&c, 6), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn scale_add(c: &Cell<i32>, k: i32) -> i32 {\n"
                    "    c.set(c.get() + k * 2);\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(3); assert_eq!(scale_add(&c, 6), 15); }\n"
                ),
            },
            {
                "id": "v10_c1_f03_cell_set_d2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Fuel { liters: Cell<i32>, cap: i32 }\n"
                    "impl Fuel {\n"
                    "    fn pump(&self, amt: i32) {\n"
                    "        if self.liters.get() + amt <= self.cap { *self.liters += amt; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Fuel { liters: Cell::new(5), cap: 12 }; f.pump(4); f.pump(10); assert_eq!(f.liters.get(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Fuel { liters: Cell<i32>, cap: i32 }\n"
                    "impl Fuel {\n"
                    "    fn pump(&self, amt: i32) {\n"
                    "        if self.liters.get() + amt <= self.cap { self.liters.set(self.liters.get() + amt); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = Fuel { liters: Cell::new(5), cap: 12 }; f.pump(4); f.pump(10); assert_eq!(f.liters.get(), 9); }\n"
                ),
            },
            {
                "id": "v10_c1_f03_cell_set_d3",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn sum_below(xs: &[i32], lim: i32, acc: &Cell<i32>) -> i32 {\n"
                    "    for &x in xs { if x < lim { *acc += x; } }\n"
                    "    acc.get()\n"
                    "}\n"
                    "fn main() { let a = Cell::new(0); assert_eq!(sum_below(&[2, 9, 4, 11], 5, &a), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn sum_below(xs: &[i32], lim: i32, acc: &Cell<i32>) -> i32 {\n"
                    "    for &x in xs { if x < lim { acc.set(acc.get() + x); } }\n"
                    "    acc.get()\n"
                    "}\n"
                    "fn main() { let a = Cell::new(0); assert_eq!(sum_below(&[2, 9, 4, 11], 5, &a), 6); }\n"
                ),
            },
            # --- Family 1.4: slice_from_ref_single ---
            {
                "id": "v10_c1_f04_slice_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn single_slice(v: &u32) -> (&[u32], usize) {\n"
                    "    let s: &[u32] = v;\n"
                    "    (s, s.len())\n"
                    "}\n"
                    "fn main() { let x = 55u32; assert_eq!(single_slice(&x), (&[55u32][..], 1)); }\n"
                ),
                "_oracle_gold": (
                    "fn single_slice(v: &u32) -> (&[u32], usize) {\n"
                    "    let s: &[u32] = std::slice::from_ref(v);\n"
                    "    (s, s.len())\n"
                    "}\n"
                    "fn main() { let x = 55u32; assert_eq!(single_slice(&x), (&[55u32][..], 1)); }\n"
                ),
            },
            {
                "id": "v10_c1_f04_slice_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct Signal { amp: i32, ch: u8, active: bool }\n"
                    "impl Signal {\n"
                    "    fn samples(&self) -> &[i32] {\n"
                    "        if self.active { &self.amp } else { &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Signal { amp: 31, ch: 2, active: true }; assert_eq!(s.samples(), &[31]); assert_eq!(s.ch, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Signal { amp: i32, ch: u8, active: bool }\n"
                    "impl Signal {\n"
                    "    fn samples(&self) -> &[i32] {\n"
                    "        if self.active { std::slice::from_ref(&self.amp) } else { &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Signal { amp: 31, ch: 2, active: true }; assert_eq!(s.samples(), &[31]); assert_eq!(s.ch, 2); }\n"
                ),
            },
            {
                "id": "v10_c1_f04_slice_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn pick_or_default<'a>(buf: &'a [i32], def: &'a i32, use_def: bool) -> &'a [i32] {\n"
                    "    if use_def { def } else { buf }\n"
                    "}\n"
                    "fn main() { let d = 7; assert_eq!(pick_or_default(&[1, 2], &d, true), &[7]); assert_eq!(pick_or_default(&[1, 2], &d, false), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn pick_or_default<'a>(buf: &'a [i32], def: &'a i32, use_def: bool) -> &'a [i32] {\n"
                    "    if use_def { std::slice::from_ref(def) } else { buf }\n"
                    "}\n"
                    "fn main() { let d = 7; assert_eq!(pick_or_default(&[1, 2], &d, true), &[7]); assert_eq!(pick_or_default(&[1, 2], &d, false), &[1, 2]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v10_c1_f01_refcell_mut_gv",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Trace { msgs: RefCell<Vec<&'static str>>, enabled: bool, code: u8 }\n"
                    "impl Trace {\n"
                    "    fn emit(&self, m: &'static str) {\n"
                    "        if self.enabled { self.msgs.push(m); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Trace { msgs: RefCell::new(Vec::new()), enabled: true, code: 4 }; t.emit(\"init\"); assert_eq!(&*t.msgs.borrow(), &[\"init\"]); assert_eq!(t.code, 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Trace { msgs: RefCell<Vec<&'static str>>, enabled: bool, code: u8 }\n"
                    "impl Trace {\n"
                    "    fn emit(&self, m: &'static str) {\n"
                    "        if self.enabled { self.msgs.borrow_mut().push(m); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Trace { msgs: RefCell::new(Vec::new()), enabled: true, code: 4 }; t.emit(\"init\"); assert_eq!(&*t.msgs.borrow(), &[\"init\"]); assert_eq!(t.code, 4); }\n"
                ),
            },
            {
                "id": "v10_c1_f02_refcell_read_gv",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Archive { nums: RefCell<Vec<i32>>, bias: i32 }\n"
                    "impl Archive {\n"
                    "    fn head_plus(&self) -> i32 {\n"
                    "        self.nums.first().copied().unwrap_or(0) + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Archive { nums: RefCell::new(vec![12, 3]), bias: 5 }; assert_eq!(a.head_plus(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Archive { nums: RefCell<Vec<i32>>, bias: i32 }\n"
                    "impl Archive {\n"
                    "    fn head_plus(&self) -> i32 {\n"
                    "        self.nums.borrow().first().copied().unwrap_or(0) + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = Archive { nums: RefCell::new(vec![12, 3]), bias: 5 }; assert_eq!(a.head_plus(), 17); }\n"
                ),
            },
            {
                "id": "v10_c1_f03_cell_set_gv",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Battery { pct: Cell<i32>, drain: i32, active: bool }\n"
                    "impl Battery {\n"
                    "    fn step(&self) {\n"
                    "        if self.active { *self.pct += self.drain; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Battery { pct: Cell::new(50), drain: -8, active: true }; b.step(); assert_eq!(b.pct.get(), 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Battery { pct: Cell<i32>, drain: i32, active: bool }\n"
                    "impl Battery {\n"
                    "    fn step(&self) {\n"
                    "        if self.active { self.pct.set(self.pct.get() + self.drain); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Battery { pct: Cell::new(50), drain: -8, active: true }; b.step(); assert_eq!(b.pct.get(), 42); }\n"
                ),
            },
            {
                "id": "v10_c1_f04_slice_ref_gv",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn max_elem(xs: &[i32]) -> i32 { xs.iter().copied().max().unwrap_or(0) }\n"
                    "struct Probe { sample: i32, mult: i32 }\n"
                    "impl Probe {\n"
                    "    fn peak(&self) -> i32 {\n"
                    "        let s: &[i32] = &self.sample;\n"
                    "        max_elem(s) * self.mult\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Probe { sample: 7, mult: 4 }; assert_eq!(p.peak(), 28); }\n"
                ),
                "_oracle_gold": (
                    "fn max_elem(xs: &[i32]) -> i32 { xs.iter().copied().max().unwrap_or(0) }\n"
                    "struct Probe { sample: i32, mult: i32 }\n"
                    "impl Probe {\n"
                    "    fn peak(&self) -> i32 {\n"
                    "        let s: &[i32] = std::slice::from_ref(&self.sample);\n"
                    "        max_elem(s) * self.mult\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Probe { sample: 7, mult: 4 }; assert_eq!(p.peak(), 28); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v10_c1_f01_refcell_mut_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Recorder { buf: RefCell<Vec<i32>>, bias: i32, cap: usize }\n"
                    "impl Recorder {\n"
                    "    fn new(bias: i32, cap: usize) -> Self { Self { buf: RefCell::new(Vec::new()), bias, cap } }\n"
                    "    fn record(&self, raw: i32) {\n"
                    "        if self.buf.borrow().len() < self.cap { self.buf.push(raw + self.bias); }\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.buf.borrow().iter().sum() }\n"
                    "}\n"
                    "fn main() { let r = Recorder::new(2, 2); r.record(5); r.record(8); r.record(100); assert_eq!(r.total(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Recorder { buf: RefCell<Vec<i32>>, bias: i32, cap: usize }\n"
                    "impl Recorder {\n"
                    "    fn new(bias: i32, cap: usize) -> Self { Self { buf: RefCell::new(Vec::new()), bias, cap } }\n"
                    "    fn record(&self, raw: i32) {\n"
                    "        if self.buf.borrow().len() < self.cap { self.buf.borrow_mut().push(raw + self.bias); }\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.buf.borrow().iter().sum() }\n"
                    "}\n"
                    "fn main() { let r = Recorder::new(2, 2); r.record(5); r.record(8); r.record(100); assert_eq!(r.total(), 17); }\n"
                ),
            },
            {
                "id": "v10_c1_f01_refcell_mut_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod logger {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn keep_in_range(xs: &[i32], lo: i32, hi: i32, sink: &RefCell<Vec<i32>>) -> usize {\n"
                    "        for &x in xs {\n"
                    "            if x >= lo && x <= hi { sink.push(x); }\n"
                    "        }\n"
                    "        sink.borrow().len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::cell::RefCell::new(Vec::new()); assert_eq!(logger::keep_in_range(&[1, 4, 6, 9], 3, 7, &s), 2); assert_eq!(&*s.borrow(), &[4, 6]); }\n"
                ),
                "_oracle_gold": (
                    "mod logger {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn keep_in_range(xs: &[i32], lo: i32, hi: i32, sink: &RefCell<Vec<i32>>) -> usize {\n"
                    "        for &x in xs {\n"
                    "            if x >= lo && x <= hi { sink.borrow_mut().push(x); }\n"
                    "        }\n"
                    "        sink.borrow().len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::cell::RefCell::new(Vec::new()); assert_eq!(logger::keep_in_range(&[1, 4, 6, 9], 3, 7, &s), 2); assert_eq!(&*s.borrow(), &[4, 6]); }\n"
                ),
            },
            {
                "id": "v10_c1_f02_refcell_read_t1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct History { vals: RefCell<Vec<i32>>, offset: i32 }\n"
                    "impl History {\n"
                    "    fn new(vals: Vec<i32>, offset: i32) -> Self { Self { vals: RefCell::new(vals), offset } }\n"
                    "    fn min_shifted(&self) -> i32 {\n"
                    "        self.vals.iter().copied().min().unwrap_or(0) + self.offset\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.vals.borrow().len() }\n"
                    "}\n"
                    "fn main() { let h = History::new(vec![8, 3, 11], 4); assert_eq!(h.min_shifted(), 7); assert_eq!(h.len(), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct History { vals: RefCell<Vec<i32>>, offset: i32 }\n"
                    "impl History {\n"
                    "    fn new(vals: Vec<i32>, offset: i32) -> Self { Self { vals: RefCell::new(vals), offset } }\n"
                    "    fn min_shifted(&self) -> i32 {\n"
                    "        self.vals.borrow().iter().copied().min().unwrap_or(0) + self.offset\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.vals.borrow().len() }\n"
                    "}\n"
                    "fn main() { let h = History::new(vec![8, 3, 11], 4); assert_eq!(h.min_shifted(), 7); assert_eq!(h.len(), 3); }\n"
                ),
            },
            {
                "id": "v10_c1_f02_refcell_read_t2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "mod scanner {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn byte_count_if(buf: &RefCell<String>, pat: &str) -> usize {\n"
                    "        if buf.contains(pat) { buf.borrow().len() } else { 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::cell::RefCell::new(String::from(\"delta_42\")); assert_eq!(scanner::byte_count_if(&s, \"42\"), 8); assert_eq!(scanner::byte_count_if(&s, \"99\"), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod scanner {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn byte_count_if(buf: &RefCell<String>, pat: &str) -> usize {\n"
                    "        if buf.borrow().contains(pat) { buf.borrow().len() } else { 0 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::cell::RefCell::new(String::from(\"delta_42\")); assert_eq!(scanner::byte_count_if(&s, \"42\"), 8); assert_eq!(scanner::byte_count_if(&s, \"99\"), 0); }\n"
                ),
            },
            {
                "id": "v10_c1_f03_cell_set_t1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Odometer { miles: Cell<i32>, scale: i32, active: bool }\n"
                    "impl Odometer {\n"
                    "    fn new(init: i32, scale: i32) -> Self { Self { miles: Cell::new(init), scale, active: true } }\n"
                    "    fn drive(&self, legs: i32) {\n"
                    "        if self.active { *self.miles += legs * self.scale; }\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.miles.get() }\n"
                    "}\n"
                    "fn main() { let o = Odometer::new(100, 7); o.drive(4); assert_eq!(o.total(), 128); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Odometer { miles: Cell<i32>, scale: i32, active: bool }\n"
                    "impl Odometer {\n"
                    "    fn new(init: i32, scale: i32) -> Self { Self { miles: Cell::new(init), scale, active: true } }\n"
                    "    fn drive(&self, legs: i32) {\n"
                    "        if self.active { self.miles.set(self.miles.get() + legs * self.scale); }\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.miles.get() }\n"
                    "}\n"
                    "fn main() { let o = Odometer::new(100, 7); o.drive(4); assert_eq!(o.total(), 128); }\n"
                ),
            },
            {
                "id": "v10_c1_f03_cell_set_t2",
                "family": "cell_set_get",
                "buggy": (
                    "mod ledger {\n"
                    "    use std::cell::Cell;\n"
                    "    pub fn apply_capped(vals: &[i32], cap: i32, acc: &Cell<i32>) -> i32 {\n"
                    "        for &v in vals {\n"
                    "            if v <= cap { *acc += v; }\n"
                    "        }\n"
                    "        acc.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = std::cell::Cell::new(5); assert_eq!(ledger::apply_capped(&[2, 9, 4, 1], 5, &c), 12); }\n"
                ),
                "_oracle_gold": (
                    "mod ledger {\n"
                    "    use std::cell::Cell;\n"
                    "    pub fn apply_capped(vals: &[i32], cap: i32, acc: &Cell<i32>) -> i32 {\n"
                    "        for &v in vals {\n"
                    "            if v <= cap { acc.set(acc.get() + v); }\n"
                    "        }\n"
                    "        acc.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = std::cell::Cell::new(5); assert_eq!(ledger::apply_capped(&[2, 9, 4, 1], 5, &c), 12); }\n"
                ),
            },
            {
                "id": "v10_c1_f04_slice_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct Beacon { freq: i32, gain: i32, live: bool }\n"
                    "impl Beacon {\n"
                    "    fn new(freq: i32, gain: i32) -> Self { Self { freq, gain, live: true } }\n"
                    "    fn channels(&self) -> &[i32] {\n"
                    "        if self.live { &self.freq } else { &[] }\n"
                    "    }\n"
                    "    fn power(&self) -> i32 { self.channels().iter().sum::<i32>() * self.gain }\n"
                    "}\n"
                    "fn main() { let b = Beacon::new(11, 3); assert_eq!(b.channels(), &[11]); assert_eq!(b.power(), 33); }\n"
                ),
                "_oracle_gold": (
                    "struct Beacon { freq: i32, gain: i32, live: bool }\n"
                    "impl Beacon {\n"
                    "    fn new(freq: i32, gain: i32) -> Self { Self { freq, gain, live: true } }\n"
                    "    fn channels(&self) -> &[i32] {\n"
                    "        if self.live { std::slice::from_ref(&self.freq) } else { &[] }\n"
                    "    }\n"
                    "    fn power(&self) -> i32 { self.channels().iter().sum::<i32>() * self.gain }\n"
                    "}\n"
                    "fn main() { let b = Beacon::new(11, 3); assert_eq!(b.channels(), &[11]); assert_eq!(b.power(), 33); }\n"
                ),
            },
            {
                "id": "v10_c1_f04_slice_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod batch {\n"
                    "    fn sum_pos(xs: &[i32]) -> i32 { xs.iter().filter(|&&v| v > 0).sum() }\n"
                    "    pub fn eval_one(x: &i32, bias: i32) -> i32 {\n"
                    "        let sl: &[i32] = x;\n"
                    "        sum_pos(sl) + bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(batch::eval_one(&9, 3), 12); assert_eq!(batch::eval_one(&-4, 3), 3); }\n"
                ),
                "_oracle_gold": (
                    "mod batch {\n"
                    "    fn sum_pos(xs: &[i32]) -> i32 { xs.iter().filter(|&&v| v > 0).sum() }\n"
                    "    pub fn eval_one(x: &i32, bias: i32) -> i32 {\n"
                    "        let sl: &[i32] = std::slice::from_ref(x);\n"
                    "        sum_pos(sl) + bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(batch::eval_one(&9, 3), 12); assert_eq!(batch::eval_one(&-4, 3), 3); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 2: Collections, Traits & Dynamic Dispatch (4 families)
    # =========================================================================
    2: {
        "discover": [
            # --- Family 2.1: btreemap_ord_derive ---
            {
                "id": "v10_c2_f05_btree_ord_d1",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Level(u16);\n"
                    "fn min_and_max(items: &[(u16, i32)]) -> (i32, i32) {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(k, v) in items { m.insert(Level(k), v); }\n"
                    "    (*m.values().next().unwrap(), *m.values().last().unwrap())\n"
                    "}\n"
                    "fn main() { assert_eq!(min_and_max(&[(5, 50), (1, 10), (3, 30)]), (10, 50)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Level(u16);\n"
                    "fn min_and_max(items: &[(u16, i32)]) -> (i32, i32) {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(k, v) in items { m.insert(Level(k), v); }\n"
                    "    (*m.values().next().unwrap(), *m.values().last().unwrap())\n"
                    "}\n"
                    "fn main() { assert_eq!(min_and_max(&[(5, 50), (1, 10), (3, 30)]), (10, 50)); }\n"
                ),
            },
            {
                "id": "v10_c2_f05_btree_ord_d2",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Version { maj: u8, min: u8, pat: u8 }\n"
                    "struct Releases { set: BTreeSet<Version> }\n"
                    "impl Releases {\n"
                    "    fn add(&mut self, maj: u8, min: u8, pat: u8) { self.set.insert(Version { maj, min, pat }); }\n"
                    "}\n"
                    "fn main() { let mut r = Releases { set: BTreeSet::new() }; r.add(1, 2, 0); r.add(1, 0, 9); r.add(1, 2, 0); assert_eq!(r.set.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Version { maj: u8, min: u8, pat: u8 }\n"
                    "struct Releases { set: BTreeSet<Version> }\n"
                    "impl Releases {\n"
                    "    fn add(&mut self, maj: u8, min: u8, pat: u8) { self.set.insert(Version { maj, min, pat }); }\n"
                    "}\n"
                    "fn main() { let mut r = Releases { set: BTreeSet::new() }; r.add(1, 2, 0); r.add(1, 0, 9); r.add(1, 2, 0); assert_eq!(r.set.len(), 2); }\n"
                ),
            },
            {
                "id": "v10_c2_f05_btree_ord_d3",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Slot { lane: u8, idx: u8 }\n"
                    "fn ordered_totals(xs: &[(u8, u8, i32)]) -> Vec<i32> {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(l, i, v) in xs { *m.entry(Slot { lane: l, idx: i }).or_insert(0) += v; }\n"
                    "    m.into_values().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(ordered_totals(&[(2, 0, 7), (1, 1, 2), (2, 0, 3)]), vec![2, 10]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Slot { lane: u8, idx: u8 }\n"
                    "fn ordered_totals(xs: &[(u8, u8, i32)]) -> Vec<i32> {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(l, i, v) in xs { *m.entry(Slot { lane: l, idx: i }).or_insert(0) += v; }\n"
                    "    m.into_values().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(ordered_totals(&[(2, 0, 7), (1, 1, 2), (2, 0, 3)]), vec![2, 10]); }\n"
                ),
            },
            # --- Family 2.2: hashmap_hash_derive ---
            {
                "id": "v10_c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct DeviceId(u16, u16);\n"
                    "fn lookup_zone(a: u16, b: u16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(DeviceId(3, 8), 400);\n"
                    "    *m.get(&DeviceId(a, b)).unwrap_or(&-1)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_zone(3, 8), 400); assert_eq!(lookup_zone(1, 1), -1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct DeviceId(u16, u16);\n"
                    "fn lookup_zone(a: u16, b: u16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(DeviceId(3, 8), 400);\n"
                    "    *m.get(&DeviceId(a, b)).unwrap_or(&-1)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_zone(3, 8), 400); assert_eq!(lookup_zone(1, 1), -1); }\n"
                ),
            },
            {
                "id": "v10_c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "struct Voxel { x: i16, y: i16, z: i16 }\n"
                    "struct Cloud { pts: HashSet<Voxel> }\n"
                    "impl Cloud {\n"
                    "    fn add(&mut self, x: i16, y: i16, z: i16) { self.pts.insert(Voxel { x, y, z }); }\n"
                    "}\n"
                    "fn main() { let mut c = Cloud { pts: HashSet::new() }; c.add(1, 2, 3); c.add(1, 2, 3); c.add(4, 5, 6); assert_eq!(c.pts.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Voxel { x: i16, y: i16, z: i16 }\n"
                    "struct Cloud { pts: HashSet<Voxel> }\n"
                    "impl Cloud {\n"
                    "    fn add(&mut self, x: i16, y: i16, z: i16) { self.pts.insert(Voxel { x, y, z }); }\n"
                    "}\n"
                    "fn main() { let mut c = Cloud { pts: HashSet::new() }; c.add(1, 2, 3); c.add(1, 2, 3); c.add(4, 5, 6); assert_eq!(c.pts.len(), 2); }\n"
                ),
            },
            {
                "id": "v10_c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Link { src: u8, dst: u8 }\n"
                    "fn max_weight(edges: &[(u8, u8, i32)]) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(s, d, w) in edges { *m.entry(Link { src: s, dst: d }).or_insert(0) += w; }\n"
                    "    *m.values().max().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(max_weight(&[(1, 2, 4), (2, 3, 5), (1, 2, 6)]), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Link { src: u8, dst: u8 }\n"
                    "fn max_weight(edges: &[(u8, u8, i32)]) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(s, d, w) in edges { *m.entry(Link { src: s, dst: d }).or_insert(0) += w; }\n"
                    "    *m.values().max().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(max_weight(&[(1, 2, 4), (2, 3, 5), (1, 2, 6)]), 10); }\n"
                ),
            },
            # --- Family 2.3: hashmap_entry_deref ---
            {
                "id": "v10_c2_f07_entry_deref_d1",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn max_byte_freq(bytes: &[u8]) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &b in bytes { m.entry(b).or_insert(0u32) += 1; }\n"
                    "    *m.values().max().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(max_byte_freq(b\"banana\"), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn max_byte_freq(bytes: &[u8]) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &b in bytes { *m.entry(b).or_insert(0u32) += 1; }\n"
                    "    *m.values().max().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(max_byte_freq(b\"banana\"), 3); }\n"
                ),
            },
            {
                "id": "v10_c2_f07_entry_deref_d2",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Wallet { coins: HashMap<&'static str, i32>, fee: i32 }\n"
                    "impl Wallet {\n"
                    "    fn credit(&mut self, sym: &'static str, amt: i32) {\n"
                    "        self.coins.entry(sym).or_insert(0) += amt - self.fee;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = Wallet { coins: HashMap::new(), fee: 1 }; w.credit(\"btc\", 10); w.credit(\"btc\", 6); assert_eq!(w.coins[\"btc\"], 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Wallet { coins: HashMap<&'static str, i32>, fee: i32 }\n"
                    "impl Wallet {\n"
                    "    fn credit(&mut self, sym: &'static str, amt: i32) {\n"
                    "        *self.coins.entry(sym).or_insert(0) += amt - self.fee;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = Wallet { coins: HashMap::new(), fee: 1 }; w.credit(\"btc\", 10); w.credit(\"btc\", 6); assert_eq!(w.coins[\"btc\"], 14); }\n"
                ),
            },
            {
                "id": "v10_c2_f07_entry_deref_d3",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn bucket_sum(pairs: &[(u8, i32)], q: u8) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(k, v) in pairs { m.entry(k).or_insert(0) += v; }\n"
                    "    *m.get(&q).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(bucket_sum(&[(1, 4), (2, 9), (1, 7)], 1), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn bucket_sum(pairs: &[(u8, i32)], q: u8) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(k, v) in pairs { *m.entry(k).or_insert(0) += v; }\n"
                    "    *m.get(&q).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(bucket_sum(&[(1, 4), (2, 9), (1, 7)], 1), 11); }\n"
                ),
            },
            # --- Family 2.4: dyn_trait_sized_bound ---
            {
                "id": "v10_c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Scorer {\n"
                    "    fn zero() -> Self;\n"
                    "    fn rate(&self, n: i32) -> i32;\n"
                    "}\n"
                    "struct Boost(i32);\n"
                    "impl Scorer for Boost {\n"
                    "    fn zero() -> Self { Boost(0) }\n"
                    "    fn rate(&self, n: i32) -> i32 { n + self.0 }\n"
                    "}\n"
                    "fn eval_scorer(s: &dyn Scorer, x: i32) -> i32 { s.rate(x) }\n"
                    "fn main() { let b = Boost(5); assert_eq!(eval_scorer(&b, 10), 15); }\n"
                ),
                "_oracle_gold": (
                    "trait Scorer {\n"
                    "    fn zero() -> Self where Self: Sized;\n"
                    "    fn rate(&self, n: i32) -> i32;\n"
                    "}\n"
                    "struct Boost(i32);\n"
                    "impl Scorer for Boost {\n"
                    "    fn zero() -> Self { Boost(0) }\n"
                    "    fn rate(&self, n: i32) -> i32 { n + self.0 }\n"
                    "}\n"
                    "fn eval_scorer(s: &dyn Scorer, x: i32) -> i32 { s.rate(x) }\n"
                    "fn main() { let b = Boost(5); assert_eq!(eval_scorer(&b, 10), 15); }\n"
                ),
            },
            {
                "id": "v10_c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Gate {\n"
                    "    fn closed() -> Self;\n"
                    "    fn allow(&self, v: i32) -> bool;\n"
                    "}\n"
                    "struct Below(i32);\n"
                    "impl Gate for Below {\n"
                    "    fn closed() -> Self { Below(0) }\n"
                    "    fn allow(&self, v: i32) -> bool { v < self.0 }\n"
                    "}\n"
                    "struct Guard { g: Box<dyn Gate>, code: u8 }\n"
                    "impl Guard { fn check(&self, v: i32) -> bool { self.g.allow(v) } }\n"
                    "fn main() { let g = Guard { g: Box::new(Below(10)), code: 1 }; assert!(g.check(4)); assert!(!g.check(12)); assert_eq!(g.code, 1); }\n"
                ),
                "_oracle_gold": (
                    "trait Gate {\n"
                    "    fn closed() -> Self where Self: Sized;\n"
                    "    fn allow(&self, v: i32) -> bool;\n"
                    "}\n"
                    "struct Below(i32);\n"
                    "impl Gate for Below {\n"
                    "    fn closed() -> Self { Below(0) }\n"
                    "    fn allow(&self, v: i32) -> bool { v < self.0 }\n"
                    "}\n"
                    "struct Guard { g: Box<dyn Gate>, code: u8 }\n"
                    "impl Guard { fn check(&self, v: i32) -> bool { self.g.allow(v) } }\n"
                    "fn main() { let g = Guard { g: Box::new(Below(10)), code: 1 }; assert!(g.check(4)); assert!(!g.check(12)); assert_eq!(g.code, 1); }\n"
                ),
            },
            {
                "id": "v10_c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Transform {\n"
                    "    fn neutral() -> Self;\n"
                    "    fn step(&self, x: i32) -> i32;\n"
                    "}\n"
                    "struct Shift(i32);\n"
                    "impl Transform for Shift {\n"
                    "    fn neutral() -> Self { Shift(0) }\n"
                    "    fn step(&self, x: i32) -> i32 { x + self.0 }\n"
                    "}\n"
                    "fn chain(ts: &[&dyn Transform], start: i32) -> i32 {\n"
                    "    let mut acc = start;\n"
                    "    for t in ts { acc = t.step(acc); }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let a = Shift(3); let b = Shift(7); assert_eq!(chain(&[&a, &b], 2), 12); }\n"
                ),
                "_oracle_gold": (
                    "trait Transform {\n"
                    "    fn neutral() -> Self where Self: Sized;\n"
                    "    fn step(&self, x: i32) -> i32;\n"
                    "}\n"
                    "struct Shift(i32);\n"
                    "impl Transform for Shift {\n"
                    "    fn neutral() -> Self { Shift(0) }\n"
                    "    fn step(&self, x: i32) -> i32 { x + self.0 }\n"
                    "}\n"
                    "fn chain(ts: &[&dyn Transform], start: i32) -> i32 {\n"
                    "    let mut acc = start;\n"
                    "    for t in ts { acc = t.step(acc); }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let a = Shift(3); let b = Shift(7); assert_eq!(chain(&[&a, &b], 2), 12); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v10_c2_f05_btree_ord_gv",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct TaskKey { group: u8, rank: u8 }\n"
                    "fn highest_task(xs: &[(u8, u8, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(g, r, v) in xs { m.insert(TaskKey { group: g, rank: r }, v); }\n"
                    "    *m.values().last().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_task(&[(1, 9, 19), (2, 1, 21)]), 21); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct TaskKey { group: u8, rank: u8 }\n"
                    "fn highest_task(xs: &[(u8, u8, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(g, r, v) in xs { m.insert(TaskKey { group: g, rank: r }, v); }\n"
                    "    *m.values().last().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_task(&[(1, 9, 19), (2, 1, 21)]), 21); }\n"
                ),
            },
            {
                "id": "v10_c2_f06_hashmap_hash_gv",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Sector { gx: i8, gy: i8 }\n"
                    "fn lookup_density(xs: &[(i8, i8, u32)], qx: i8, qy: i8) -> u32 {\n"
                    "    let mut map = HashMap::new();\n"
                    "    for &(x, y, d) in xs { map.insert(Sector { gx: x, gy: y }, d); }\n"
                    "    *map.get(&Sector { gx: qx, gy: qy }).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_density(&[(2, -1, 44)], 2, -1), 44); assert_eq!(lookup_density(&[(2, -1, 44)], 0, 0), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Sector { gx: i8, gy: i8 }\n"
                    "fn lookup_density(xs: &[(i8, i8, u32)], qx: i8, qy: i8) -> u32 {\n"
                    "    let mut map = HashMap::new();\n"
                    "    for &(x, y, d) in xs { map.insert(Sector { gx: x, gy: y }, d); }\n"
                    "    *map.get(&Sector { gx: qx, gy: qy }).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_density(&[(2, -1, 44)], 2, -1), 44); assert_eq!(lookup_density(&[(2, -1, 44)], 0, 0), 0); }\n"
                ),
            },
            {
                "id": "v10_c2_f07_entry_deref_gv",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct TallyMap { counts: HashMap<u16, i32>, mult: i32 }\n"
                    "impl TallyMap {\n"
                    "    fn record(&mut self, id: u16, n: i32) {\n"
                    "        self.counts.entry(id).or_insert(0) += n * self.mult;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TallyMap { counts: HashMap::new(), mult: 2 }; t.record(4, 3); t.record(4, 5); assert_eq!(t.counts[&4], 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct TallyMap { counts: HashMap<u16, i32>, mult: i32 }\n"
                    "impl TallyMap {\n"
                    "    fn record(&mut self, id: u16, n: i32) {\n"
                    "        *self.counts.entry(id).or_insert(0) += n * self.mult;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = TallyMap { counts: HashMap::new(), mult: 2 }; t.record(4, 3); t.record(4, 5); assert_eq!(t.counts[&4], 16); }\n"
                ),
            },
            {
                "id": "v10_c2_f08_dyn_sized_gv",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Limiter {\n"
                    "    fn default_lim() -> Self;\n"
                    "    fn clamp(&self, x: i32) -> i32;\n"
                    "}\n"
                    "struct Cap(i32);\n"
                    "impl Limiter for Cap {\n"
                    "    fn default_lim() -> Self { Cap(10) }\n"
                    "    fn clamp(&self, x: i32) -> i32 { if x > self.0 { self.0 } else { x } }\n"
                    "}\n"
                    "fn apply_lim(l: &dyn Limiter, x: i32) -> i32 { l.clamp(x) }\n"
                    "fn main() { assert_eq!(apply_lim(&Cap(5), 9), 5); assert_eq!(apply_lim(&Cap(5), 3), 3); }\n"
                ),
                "_oracle_gold": (
                    "trait Limiter {\n"
                    "    fn default_lim() -> Self where Self: Sized;\n"
                    "    fn clamp(&self, x: i32) -> i32;\n"
                    "}\n"
                    "struct Cap(i32);\n"
                    "impl Limiter for Cap {\n"
                    "    fn default_lim() -> Self { Cap(10) }\n"
                    "    fn clamp(&self, x: i32) -> i32 { if x > self.0 { self.0 } else { x } }\n"
                    "}\n"
                    "fn apply_lim(l: &dyn Limiter, x: i32) -> i32 { l.clamp(x) }\n"
                    "fn main() { assert_eq!(apply_lim(&Cap(5), 9), 5); assert_eq!(apply_lim(&Cap(5), 3), 3); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v10_c2_f05_btree_ord_t1",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct BuildId { rev: u16, lane: u8 }\n"
                    "struct Registry { entries: BTreeMap<BuildId, i32> }\n"
                    "impl Registry {\n"
                    "    fn new() -> Self { Self { entries: BTreeMap::new() } }\n"
                    "    fn insert(&mut self, rev: u16, lane: u8, score: i32) { self.entries.insert(BuildId { rev, lane }, score); }\n"
                    "    fn latest_score(&self) -> i32 { *self.entries.values().last().unwrap() }\n"
                    "    fn count(&self) -> usize { self.entries.len() }\n"
                    "}\n"
                    "fn main() { let mut reg = Registry::new(); reg.insert(1, 2, 12); reg.insert(3, 0, 30); assert_eq!(reg.latest_score(), 30); assert_eq!(reg.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct BuildId { rev: u16, lane: u8 }\n"
                    "struct Registry { entries: BTreeMap<BuildId, i32> }\n"
                    "impl Registry {\n"
                    "    fn new() -> Self { Self { entries: BTreeMap::new() } }\n"
                    "    fn insert(&mut self, rev: u16, lane: u8, score: i32) { self.entries.insert(BuildId { rev, lane }, score); }\n"
                    "    fn latest_score(&self) -> i32 { *self.entries.values().last().unwrap() }\n"
                    "    fn count(&self) -> usize { self.entries.len() }\n"
                    "}\n"
                    "fn main() { let mut reg = Registry::new(); reg.insert(1, 2, 12); reg.insert(3, 0, 30); assert_eq!(reg.latest_score(), 30); assert_eq!(reg.count(), 2); }\n"
                ),
            },
            {
                "id": "v10_c2_f05_btree_ord_t2",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "mod prio {\n"
                    "    use std::collections::BTreeSet;\n"
                    "    #[derive(PartialEq, Eq)]\n"
                    "    struct Rank(u16, u8);\n"
                    "    pub fn best_code(xs: &[(u16, u8)]) -> (u16, u8) {\n"
                    "        let mut s = BTreeSet::new();\n"
                    "        for &(a, b) in xs { s.insert(Rank(a, b)); }\n"
                    "        let r = s.iter().next().unwrap();\n"
                    "        (r.0, r.1)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(prio::best_code(&[(4, 2), (2, 5), (2, 1)]), (2, 1)); }\n"
                ),
                "_oracle_gold": (
                    "mod prio {\n"
                    "    use std::collections::BTreeSet;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "    struct Rank(u16, u8);\n"
                    "    pub fn best_code(xs: &[(u16, u8)]) -> (u16, u8) {\n"
                    "        let mut s = BTreeSet::new();\n"
                    "        for &(a, b) in xs { s.insert(Rank(a, b)); }\n"
                    "        let r = s.iter().next().unwrap();\n"
                    "        (r.0, r.1)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(prio::best_code(&[(4, 2), (2, 5), (2, 1)]), (2, 1)); }\n"
                ),
            },
            {
                "id": "v10_c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Coord { x: i32, y: i32, layer: u8 }\n"
                    "struct Canvas { pixels: HashMap<Coord, u8> }\n"
                    "impl Canvas {\n"
                    "    fn new() -> Self { Self { pixels: HashMap::new() } }\n"
                    "    fn paint(&mut self, x: i32, y: i32, layer: u8, c: u8) { self.pixels.insert(Coord { x, y, layer }, c); }\n"
                    "    fn sample(&self, x: i32, y: i32, layer: u8) -> u8 { *self.pixels.get(&Coord { x, y, layer }).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut cv = Canvas::new(); cv.paint(3, 4, 1, 7); assert_eq!(cv.sample(3, 4, 1), 7); assert_eq!(cv.sample(3, 4, 0), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Coord { x: i32, y: i32, layer: u8 }\n"
                    "struct Canvas { pixels: HashMap<Coord, u8> }\n"
                    "impl Canvas {\n"
                    "    fn new() -> Self { Self { pixels: HashMap::new() } }\n"
                    "    fn paint(&mut self, x: i32, y: i32, layer: u8, c: u8) { self.pixels.insert(Coord { x, y, layer }, c); }\n"
                    "    fn sample(&self, x: i32, y: i32, layer: u8) -> u8 { *self.pixels.get(&Coord { x, y, layer }).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut cv = Canvas::new(); cv.paint(3, 4, 1, 7); assert_eq!(cv.sample(3, 4, 1), 7); assert_eq!(cv.sample(3, 4, 0), 0); }\n"
                ),
            },
            {
                "id": "v10_c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod graph {\n"
                    "    use std::collections::HashSet;\n"
                    "    struct NodeKey(u16, u16, u8);\n"
                    "    pub fn count_unique(items: &[(u16, u16, u8)]) -> usize {\n"
                    "        let mut s = HashSet::new();\n"
                    "        for &(a, b, c) in items { s.insert(NodeKey(a, b, c)); }\n"
                    "        s.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(graph::count_unique(&[(1, 2, 0), (1, 2, 1), (1, 2, 0)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod graph {\n"
                    "    use std::collections::HashSet;\n"
                    "    #[derive(Hash, Eq, PartialEq)]\n"
                    "    struct NodeKey(u16, u16, u8);\n"
                    "    pub fn count_unique(items: &[(u16, u16, u8)]) -> usize {\n"
                    "        let mut s = HashSet::new();\n"
                    "        for &(a, b, c) in items { s.insert(NodeKey(a, b, c)); }\n"
                    "        s.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(graph::count_unique(&[(1, 2, 0), (1, 2, 1), (1, 2, 0)]), 2); }\n"
                ),
            },
            {
                "id": "v10_c2_f07_entry_deref_t1",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Depot { bins: HashMap<&'static str, i32>, factor: i32 }\n"
                    "impl Depot {\n"
                    "    fn new(factor: i32) -> Self { Self { bins: HashMap::new(), factor } }\n"
                    "    fn load(&mut self, item: &'static str, n: i32) {\n"
                    "        self.bins.entry(item).or_insert(0) += n * self.factor;\n"
                    "    }\n"
                    "    fn count(&self, item: &str) -> i32 { *self.bins.get(item).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut d = Depot::new(2); d.load(\"nut\", 5); d.load(\"nut\", 4); assert_eq!(d.count(\"nut\"), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Depot { bins: HashMap<&'static str, i32>, factor: i32 }\n"
                    "impl Depot {\n"
                    "    fn new(factor: i32) -> Self { Self { bins: HashMap::new(), factor } }\n"
                    "    fn load(&mut self, item: &'static str, n: i32) {\n"
                    "        *self.bins.entry(item).or_insert(0) += n * self.factor;\n"
                    "    }\n"
                    "    fn count(&self, item: &str) -> i32 { *self.bins.get(item).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut d = Depot::new(2); d.load(\"nut\", 5); d.load(\"nut\", 4); assert_eq!(d.count(\"nut\"), 18); }\n"
                ),
            },
            {
                "id": "v10_c2_f07_entry_deref_t2",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "mod freq {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub fn weighted_max(items: &[(u8, i32)]) -> i32 {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for &(k, w) in items { m.entry(k).or_insert(0i32) += w; }\n"
                    "        *m.values().max().unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(freq::weighted_max(&[(1, 5), (2, 7), (1, 6)]), 11); }\n"
                ),
                "_oracle_gold": (
                    "mod freq {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub fn weighted_max(items: &[(u8, i32)]) -> i32 {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for &(k, w) in items { *m.entry(k).or_insert(0i32) += w; }\n"
                    "        *m.values().max().unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(freq::weighted_max(&[(1, 5), (2, 7), (1, 6)]), 11); }\n"
                ),
            },
            {
                "id": "v10_c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait FeeModel {\n"
                    "    fn base() -> Self;\n"
                    "    fn fee(&self, amt: i32) -> i32;\n"
                    "}\n"
                    "struct Fixed(i32);\n"
                    "impl FeeModel for Fixed {\n"
                    "    fn base() -> Self { Fixed(1) }\n"
                    "    fn fee(&self, amt: i32) -> i32 { amt + self.0 }\n"
                    "}\n"
                    "struct Checkout { model: Box<dyn FeeModel>, tax: i32 }\n"
                    "impl Checkout {\n"
                    "    fn new(model: Box<dyn FeeModel>, tax: i32) -> Self { Self { model, tax } }\n"
                    "    fn total(&self, amt: i32) -> i32 { self.model.fee(amt) + self.tax }\n"
                    "}\n"
                    "fn main() { let c = Checkout::new(Box::new(Fixed(3)), 2); assert_eq!(c.total(20), 25); }\n"
                ),
                "_oracle_gold": (
                    "trait FeeModel {\n"
                    "    fn base() -> Self where Self: Sized;\n"
                    "    fn fee(&self, amt: i32) -> i32;\n"
                    "}\n"
                    "struct Fixed(i32);\n"
                    "impl FeeModel for Fixed {\n"
                    "    fn base() -> Self { Fixed(1) }\n"
                    "    fn fee(&self, amt: i32) -> i32 { amt + self.0 }\n"
                    "}\n"
                    "struct Checkout { model: Box<dyn FeeModel>, tax: i32 }\n"
                    "impl Checkout {\n"
                    "    fn new(model: Box<dyn FeeModel>, tax: i32) -> Self { Self { model, tax } }\n"
                    "    fn total(&self, amt: i32) -> i32 { self.model.fee(amt) + self.tax }\n"
                    "}\n"
                    "fn main() { let c = Checkout::new(Box::new(Fixed(3)), 2); assert_eq!(c.total(20), 25); }\n"
                ),
            },
            {
                "id": "v10_c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod policy {\n"
                    "    pub trait Calc {\n"
                    "        fn init() -> Self;\n"
                    "        fn apply(&self, v: i32) -> i32;\n"
                    "    }\n"
                    "    pub struct Mul(pub i32);\n"
                    "    impl Calc for Mul {\n"
                    "        fn init() -> Self { Mul(1) }\n"
                    "        fn apply(&self, v: i32) -> i32 { v * self.0 }\n"
                    "    }\n"
                    "    pub fn run_calc(c: &dyn Calc, v: i32, bias: i32) -> i32 { c.apply(v) + bias }\n"
                    "}\n"
                    "fn main() { assert_eq!(policy::run_calc(&policy::Mul(4), 5, 2), 22); }\n"
                ),
                "_oracle_gold": (
                    "mod policy {\n"
                    "    pub trait Calc {\n"
                    "        fn init() -> Self where Self: Sized;\n"
                    "        fn apply(&self, v: i32) -> i32;\n"
                    "    }\n"
                    "    pub struct Mul(pub i32);\n"
                    "    impl Calc for Mul {\n"
                    "        fn init() -> Self { Mul(1) }\n"
                    "        fn apply(&self, v: i32) -> i32 { v * self.0 }\n"
                    "    }\n"
                    "    pub fn run_calc(c: &dyn Calc, v: i32, bias: i32) -> i32 { c.apply(v) + bias }\n"
                    "}\n"
                    "fn main() { assert_eq!(policy::run_calc(&policy::Mul(4), 5, 2), 22); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 3: Concurrency & Synchronization (4 families)
    # =========================================================================
    3: {
        "discover": [
            # --- Family 3.1: mutex_lock_guard ---
            {
                "id": "v10_c3_f09_mutex_d1",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn add_double(m: &Mutex<i32>, k: i32) -> i32 {\n"
                    "    *m += k * 2;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(4); assert_eq!(add_double(&m, 7), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn add_double(m: &Mutex<i32>, k: i32) -> i32 {\n"
                    "    *m.lock().unwrap() += k * 2;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(4); assert_eq!(add_double(&m, 7), 18); }\n"
                ),
            },
            {
                "id": "v10_c3_f09_mutex_d2",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct QueueSync { vals: Mutex<Vec<i32>>, live: bool }\n"
                    "impl QueueSync {\n"
                    "    fn push_if(&self, x: i32) { if self.live { self.vals.push(x); } }\n"
                    "}\n"
                    "fn main() { let q = QueueSync { vals: Mutex::new(Vec::new()), live: true }; q.push_if(8); assert_eq!(&*q.vals.lock().unwrap(), &[8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct QueueSync { vals: Mutex<Vec<i32>>, live: bool }\n"
                    "impl QueueSync {\n"
                    "    fn push_if(&self, x: i32) { if self.live { self.vals.lock().unwrap().push(x); } }\n"
                    "}\n"
                    "fn main() { let q = QueueSync { vals: Mutex::new(Vec::new()), live: true }; q.push_if(8); assert_eq!(&*q.vals.lock().unwrap(), &[8]); }\n"
                ),
            },
            {
                "id": "v10_c3_f09_mutex_d3",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn sum_mult3(xs: &[i32], acc: &Mutex<i32>) -> i32 {\n"
                    "    for &x in xs { if x % 3 == 0 { *acc += x; } }\n"
                    "    *acc.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let a = Mutex::new(1); assert_eq!(sum_mult3(&[3, 4, 9], &a), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn sum_mult3(xs: &[i32], acc: &Mutex<i32>) -> i32 {\n"
                    "    for &x in xs { if x % 3 == 0 { *acc.lock().unwrap() += x; } }\n"
                    "    *acc.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let a = Mutex::new(1); assert_eq!(sum_mult3(&[3, 4, 9], &a), 13); }\n"
                ),
            },
            # --- Family 3.2: rwlock_write_guard ---
            {
                "id": "v10_c3_f10_rwlock_w_d1",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn add_rw_scaled(lk: &RwLock<i32>, k: i32) -> i32 {\n"
                    "    *lk += k * 3;\n"
                    "    *lk.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(2); assert_eq!(add_rw_scaled(&r, 4), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn add_rw_scaled(lk: &RwLock<i32>, k: i32) -> i32 {\n"
                    "    *lk.write().unwrap() += k * 3;\n"
                    "    *lk.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(2); assert_eq!(add_rw_scaled(&r, 4), 14); }\n"
                ),
            },
            {
                "id": "v10_c3_f10_rwlock_w_d2",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Feed { rows: RwLock<Vec<i32>>, open: bool }\n"
                    "impl Feed {\n"
                    "    fn record(&self, v: i32) { if self.open { self.rows.push(v); } }\n"
                    "}\n"
                    "fn main() { let f = Feed { rows: RwLock::new(Vec::new()), open: true }; f.record(6); assert_eq!(&*f.rows.read().unwrap(), &[6]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Feed { rows: RwLock<Vec<i32>>, open: bool }\n"
                    "impl Feed {\n"
                    "    fn record(&self, v: i32) { if self.open { self.rows.write().unwrap().push(v); } }\n"
                    "}\n"
                    "fn main() { let f = Feed { rows: RwLock::new(Vec::new()), open: true }; f.record(6); assert_eq!(&*f.rows.read().unwrap(), &[6]); }\n"
                ),
            },
            {
                "id": "v10_c3_f10_rwlock_w_d3",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn accum_even(vals: &[i32], tot: &RwLock<i32>) -> i32 {\n"
                    "    for &v in vals { if v % 2 == 0 { *tot += v; } }\n"
                    "    *tot.read().unwrap()\n"
                    "}\n"
                    "fn main() { let t = RwLock::new(1); assert_eq!(accum_even(&[2, 5, 8], &t), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn accum_even(vals: &[i32], tot: &RwLock<i32>) -> i32 {\n"
                    "    for &v in vals { if v % 2 == 0 { *tot.write().unwrap() += v; } }\n"
                    "    *tot.read().unwrap()\n"
                    "}\n"
                    "fn main() { let t = RwLock::new(1); assert_eq!(accum_even(&[2, 5, 8], &t), 11); }\n"
                ),
            },
            # --- Family 3.3: rwlock_read_guard ---
            {
                "id": "v10_c3_f11_rwlock_r_d1",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn is_empty_rw(shared: &RwLock<Vec<i32>>) -> bool {\n"
                    "    shared.is_empty()\n"
                    "}\n"
                    "fn main() { let a = RwLock::new(Vec::<i32>::new()); let b = RwLock::new(vec![1]); assert!(is_empty_rw(&a)); assert!(!is_empty_rw(&b)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn is_empty_rw(shared: &RwLock<Vec<i32>>) -> bool {\n"
                    "    shared.read().unwrap().is_empty()\n"
                    "}\n"
                    "fn main() { let a = RwLock::new(Vec::<i32>::new()); let b = RwLock::new(vec![1]); assert!(is_empty_rw(&a)); assert!(!is_empty_rw(&b)); }\n"
                ),
            },
            {
                "id": "v10_c3_f11_rwlock_r_d2",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Settings { name: RwLock<String>, rev: u8 }\n"
                    "impl Settings {\n"
                    "    fn has_prefix(&self, p: &str) -> bool { self.name.starts_with(p) }\n"
                    "}\n"
                    "fn main() { let s = Settings { name: RwLock::new(String::from(\"prod_1\")), rev: 3 }; assert!(s.has_prefix(\"prod\")); assert_eq!(s.rev, 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Settings { name: RwLock<String>, rev: u8 }\n"
                    "impl Settings {\n"
                    "    fn has_prefix(&self, p: &str) -> bool { self.name.read().unwrap().starts_with(p) }\n"
                    "}\n"
                    "fn main() { let s = Settings { name: RwLock::new(String::from(\"prod_1\")), rev: 3 }; assert!(s.has_prefix(\"prod\")); assert_eq!(s.rev, 3); }\n"
                ),
            },
            {
                "id": "v10_c3_f11_rwlock_r_d3",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn clamped_read(val: &RwLock<i32>, hi: i32) -> i32 {\n"
                    "    let v = *val;\n"
                    "    if v > hi { hi } else { v }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(25); assert_eq!(clamped_read(&r, 10), 10); assert_eq!(clamped_read(&r, 40), 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn clamped_read(val: &RwLock<i32>, hi: i32) -> i32 {\n"
                    "    let v = *val.read().unwrap();\n"
                    "    if v > hi { hi } else { v }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(25); assert_eq!(clamped_read(&r, 10), 10); assert_eq!(clamped_read(&r, 40), 25); }\n"
                ),
            },
            # --- Family 3.4: atomic_fetch_add ---
            {
                "id": "v10_c3_f12_atomic_add_d1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn bump_count(c: &AtomicUsize, n: usize) -> usize {\n"
                    "    *c += n;\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(3); assert_eq!(bump_count(&a, 8), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn bump_count(c: &AtomicUsize, n: usize) -> usize {\n"
                    "    c.fetch_add(n, Ordering::SeqCst);\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(3); assert_eq!(bump_count(&a, 8), 11); }\n"
                ),
            },
            {
                "id": "v10_c3_f12_atomic_add_d2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct Pulse { ticks: AtomicI32, stride: i32 }\n"
                    "impl Pulse {\n"
                    "    fn fire(&self, reps: i32) {\n"
                    "        *self.ticks += reps * self.stride;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Pulse { ticks: AtomicI32::new(1), stride: 4 }; p.fire(3); assert_eq!(p.ticks.load(Ordering::SeqCst), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct Pulse { ticks: AtomicI32, stride: i32 }\n"
                    "impl Pulse {\n"
                    "    fn fire(&self, reps: i32) {\n"
                    "        self.ticks.fetch_add(reps * self.stride, Ordering::SeqCst);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Pulse { ticks: AtomicI32::new(1), stride: 4 }; p.fire(3); assert_eq!(p.ticks.load(Ordering::SeqCst), 13); }\n"
                ),
            },
            {
                "id": "v10_c3_f12_atomic_add_d3",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_ge(xs: &[i32], lo: i32, out: &AtomicUsize) -> usize {\n"
                    "    for &x in xs { if x >= lo { *out += 1; } }\n"
                    "    out.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let o = AtomicUsize::new(0); assert_eq!(count_ge(&[2, 7, 5, 1], 5, &o), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_ge(xs: &[i32], lo: i32, out: &AtomicUsize) -> usize {\n"
                    "    for &x in xs { if x >= lo { out.fetch_add(1, Ordering::SeqCst); } }\n"
                    "    out.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let o = AtomicUsize::new(0); assert_eq!(count_ge(&[2, 7, 5, 1], 5, &o), 2); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v10_c3_f09_mutex_gv",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct BankSync { bal: Mutex<i32>, bonus: i32, open: bool }\n"
                    "impl BankSync {\n"
                    "    fn deposit(&self, v: i32) { if self.open { *self.bal += v + self.bonus; } }\n"
                    "}\n"
                    "fn main() { let b = BankSync { bal: Mutex::new(10), bonus: 2, open: true }; b.deposit(5); assert_eq!(*b.bal.lock().unwrap(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct BankSync { bal: Mutex<i32>, bonus: i32, open: bool }\n"
                    "impl BankSync {\n"
                    "    fn deposit(&self, v: i32) { if self.open { *self.bal.lock().unwrap() += v + self.bonus; } }\n"
                    "}\n"
                    "fn main() { let b = BankSync { bal: Mutex::new(10), bonus: 2, open: true }; b.deposit(5); assert_eq!(*b.bal.lock().unwrap(), 17); }\n"
                ),
            },
            {
                "id": "v10_c3_f10_rwlock_w_gv",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct SharedPool { count: RwLock<i32>, step: i32, active: bool }\n"
                    "impl SharedPool {\n"
                    "    fn inc(&self, n: i32) { if self.active { *self.count += n * self.step; } }\n"
                    "}\n"
                    "fn main() { let p = SharedPool { count: RwLock::new(4), step: 3, active: true }; p.inc(2); assert_eq!(*p.count.read().unwrap(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct SharedPool { count: RwLock<i32>, step: i32, active: bool }\n"
                    "impl SharedPool {\n"
                    "    fn inc(&self, n: i32) { if self.active { *self.count.write().unwrap() += n * self.step; } }\n"
                    "}\n"
                    "fn main() { let p = SharedPool { count: RwLock::new(4), step: 3, active: true }; p.inc(2); assert_eq!(*p.count.read().unwrap(), 10); }\n"
                ),
            },
            {
                "id": "v10_c3_f11_rwlock_r_gv",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Directory { items: RwLock<Vec<i32>>, offset: usize }\n"
                    "impl Directory {\n"
                    "    fn total_len(&self) -> usize { self.items.len() + self.offset }\n"
                    "}\n"
                    "fn main() { let d = Directory { items: RwLock::new(vec![1, 2, 3]), offset: 4 }; assert_eq!(d.total_len(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Directory { items: RwLock<Vec<i32>>, offset: usize }\n"
                    "impl Directory {\n"
                    "    fn total_len(&self) -> usize { self.items.read().unwrap().len() + self.offset }\n"
                    "}\n"
                    "fn main() { let d = Directory { items: RwLock::new(vec![1, 2, 3]), offset: 4 }; assert_eq!(d.total_len(), 7); }\n"
                ),
            },
            {
                "id": "v10_c3_f12_atomic_add_gv",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct Counter { hits: AtomicUsize, mult: usize, live: bool }\n"
                    "impl Counter {\n"
                    "    fn bump(&self, k: usize) { if self.live { *self.hits += k * self.mult; } }\n"
                    "}\n"
                    "fn main() { let c = Counter { hits: AtomicUsize::new(1), mult: 3, live: true }; c.bump(4); assert_eq!(c.hits.load(Ordering::SeqCst), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct Counter { hits: AtomicUsize, mult: usize, live: bool }\n"
                    "impl Counter {\n"
                    "    fn bump(&self, k: usize) { if self.live { self.hits.fetch_add(k * self.mult, Ordering::SeqCst); } }\n"
                    "}\n"
                    "fn main() { let c = Counter { hits: AtomicUsize::new(1), mult: 3, live: true }; c.bump(4); assert_eq!(c.hits.load(Ordering::SeqCst), 13); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v10_c3_f09_mutex_t1",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SyncTotal { acc: Mutex<i32>, bias: i32, active: bool }\n"
                    "impl SyncTotal {\n"
                    "    fn new(init: i32, bias: i32) -> Self { Self { acc: Mutex::new(init), bias, active: true } }\n"
                    "    fn push_val(&self, x: i32) {\n"
                    "        if self.active { *self.acc += x + self.bias; }\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { *self.acc.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let s = SyncTotal::new(10, 2); s.push_val(5); s.push_val(3); assert_eq!(s.read(), 22); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SyncTotal { acc: Mutex<i32>, bias: i32, active: bool }\n"
                    "impl SyncTotal {\n"
                    "    fn new(init: i32, bias: i32) -> Self { Self { acc: Mutex::new(init), bias, active: true } }\n"
                    "    fn push_val(&self, x: i32) {\n"
                    "        if self.active { *self.acc.lock().unwrap() += x + self.bias; }\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { *self.acc.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let s = SyncTotal::new(10, 2); s.push_val(5); s.push_val(3); assert_eq!(s.read(), 22); }\n"
                ),
            },
            {
                "id": "v10_c3_f09_mutex_t2",
                "family": "mutex_lock_guard",
                "buggy": (
                    "mod pipe {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub fn gather_even(xs: &[i32], dst: &Mutex<Vec<i32>>) -> usize {\n"
                    "        for &x in xs {\n"
                    "            if x % 2 == 0 { dst.push(x); }\n"
                    "        }\n"
                    "        dst.lock().unwrap().len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = std::sync::Mutex::new(Vec::new()); assert_eq!(pipe::gather_even(&[1, 4, 7, 8], &d), 2); assert_eq!(&*d.lock().unwrap(), &[4, 8]); }\n"
                ),
                "_oracle_gold": (
                    "mod pipe {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub fn gather_even(xs: &[i32], dst: &Mutex<Vec<i32>>) -> usize {\n"
                    "        for &x in xs {\n"
                    "            if x % 2 == 0 { dst.lock().unwrap().push(x); }\n"
                    "        }\n"
                    "        dst.lock().unwrap().len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = std::sync::Mutex::new(Vec::new()); assert_eq!(pipe::gather_even(&[1, 4, 7, 8], &d), 2); assert_eq!(&*d.lock().unwrap(), &[4, 8]); }\n"
                ),
            },
            {
                "id": "v10_c3_f10_rwlock_w_t1",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct EventStore { buf: RwLock<Vec<i32>>, offset: i32, cap: usize }\n"
                    "impl EventStore {\n"
                    "    fn new(offset: i32, cap: usize) -> Self { Self { buf: RwLock::new(Vec::new()), offset, cap } }\n"
                    "    fn write_val(&self, v: i32) {\n"
                    "        if self.buf.read().unwrap().len() < self.cap { self.buf.push(v + self.offset); }\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.buf.read().unwrap().iter().sum() }\n"
                    "}\n"
                    "fn main() { let e = EventStore::new(1, 2); e.write_val(4); e.write_val(6); e.write_val(99); assert_eq!(e.sum(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct EventStore { buf: RwLock<Vec<i32>>, offset: i32, cap: usize }\n"
                    "impl EventStore {\n"
                    "    fn new(offset: i32, cap: usize) -> Self { Self { buf: RwLock::new(Vec::new()), offset, cap } }\n"
                    "    fn write_val(&self, v: i32) {\n"
                    "        if self.buf.read().unwrap().len() < self.cap { self.buf.write().unwrap().push(v + self.offset); }\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.buf.read().unwrap().iter().sum() }\n"
                    "}\n"
                    "fn main() { let e = EventStore::new(1, 2); e.write_val(4); e.write_val(6); e.write_val(99); assert_eq!(e.sum(), 12); }\n"
                ),
            },
            {
                "id": "v10_c3_f10_rwlock_w_t2",
                "family": "rwlock_write_guard",
                "buggy": (
                    "mod vault {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn add_above(vals: &[i32], lo: i32, dst: &RwLock<i32>) -> i32 {\n"
                    "        for &v in vals {\n"
                    "            if v >= lo { *dst += v; }\n"
                    "        }\n"
                    "        *dst.read().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = std::sync::RwLock::new(3); assert_eq!(vault::add_above(&[1, 5, 8], 5, &d), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod vault {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn add_above(vals: &[i32], lo: i32, dst: &RwLock<i32>) -> i32 {\n"
                    "        for &v in vals {\n"
                    "            if v >= lo { *dst.write().unwrap() += v; }\n"
                    "        }\n"
                    "        *dst.read().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = std::sync::RwLock::new(3); assert_eq!(vault::add_above(&[1, 5, 8], 5, &d), 16); }\n"
                ),
            },
            {
                "id": "v10_c3_f11_rwlock_r_t1",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct IndexBox { nums: RwLock<Vec<i32>>, scale: i32 }\n"
                    "impl IndexBox {\n"
                    "    fn new(nums: Vec<i32>, scale: i32) -> Self { Self { nums: RwLock::new(nums), scale } }\n"
                    "    fn scaled_sum(&self) -> i32 {\n"
                    "        self.nums.iter().sum::<i32>() * self.scale\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.nums.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let ix = IndexBox::new(vec![2, 3, 5], 4); assert_eq!(ix.scaled_sum(), 40); assert_eq!(ix.count(), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct IndexBox { nums: RwLock<Vec<i32>>, scale: i32 }\n"
                    "impl IndexBox {\n"
                    "    fn new(nums: Vec<i32>, scale: i32) -> Self { Self { nums: RwLock::new(nums), scale } }\n"
                    "    fn scaled_sum(&self) -> i32 {\n"
                    "        self.nums.read().unwrap().iter().sum::<i32>() * self.scale\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.nums.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let ix = IndexBox::new(vec![2, 3, 5], 4); assert_eq!(ix.scaled_sum(), 40); assert_eq!(ix.count(), 3); }\n"
                ),
            },
            {
                "id": "v10_c3_f11_rwlock_r_t2",
                "family": "rwlock_read_guard",
                "buggy": (
                    "mod sensor {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn above_limit(val: &RwLock<i32>, lim: i32, bonus: i32) -> i32 {\n"
                    "        let cur = *val;\n"
                    "        if cur > lim { cur + bonus } else { cur }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::RwLock::new(12); assert_eq!(sensor::above_limit(&v, 10, 5), 17); assert_eq!(sensor::above_limit(&v, 20, 5), 12); }\n"
                ),
                "_oracle_gold": (
                    "mod sensor {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn above_limit(val: &RwLock<i32>, lim: i32, bonus: i32) -> i32 {\n"
                    "        let cur = *val.read().unwrap();\n"
                    "        if cur > lim { cur + bonus } else { cur }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = std::sync::RwLock::new(12); assert_eq!(sensor::above_limit(&v, 10, 5), 17); assert_eq!(sensor::above_limit(&v, 20, 5), 12); }\n"
                ),
            },
            {
                "id": "v10_c3_f12_atomic_add_t1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct MeterSync { total: AtomicI32, step: i32, live: bool }\n"
                    "impl MeterSync {\n"
                    "    fn new(init: i32, step: i32) -> Self { Self { total: AtomicI32::new(init), step, live: true } }\n"
                    "    fn tick(&self, n: i32) {\n"
                    "        if self.live { *self.total += n * self.step; }\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { self.total.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let m = MeterSync::new(2, 6); m.tick(3); assert_eq!(m.read(), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct MeterSync { total: AtomicI32, step: i32, live: bool }\n"
                    "impl MeterSync {\n"
                    "    fn new(init: i32, step: i32) -> Self { Self { total: AtomicI32::new(init), step, live: true } }\n"
                    "    fn tick(&self, n: i32) {\n"
                    "        if self.live { self.total.fetch_add(n * self.step, Ordering::SeqCst); }\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { self.total.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let m = MeterSync::new(2, 6); m.tick(3); assert_eq!(m.read(), 20); }\n"
                ),
            },
            {
                "id": "v10_c3_f12_atomic_add_t2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "mod ops {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub fn add_min_batch(xs: &[usize], lo: usize, acc: &AtomicUsize) -> usize {\n"
                    "        for &x in xs {\n"
                    "            if x >= lo { *acc += x; }\n"
                    "        }\n"
                    "        acc.load(Ordering::SeqCst)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = std::sync::atomic::AtomicUsize::new(2); assert_eq!(ops::add_min_batch(&[1, 5, 3, 7], 4, &a), 14); }\n"
                ),
                "_oracle_gold": (
                    "mod ops {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub fn add_min_batch(xs: &[usize], lo: usize, acc: &AtomicUsize) -> usize {\n"
                    "        for &x in xs {\n"
                    "            if x >= lo { acc.fetch_add(x, Ordering::SeqCst); }\n"
                    "        }\n"
                    "        acc.load(Ordering::SeqCst)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = std::sync::atomic::AtomicUsize::new(2); assert_eq!(ops::add_min_batch(&[1, 5, 3, 7], 4, &a), 14); }\n"
                ),
            },
        ],
    },
}
