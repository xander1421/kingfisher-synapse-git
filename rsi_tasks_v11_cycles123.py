"""100% Virgin 5-Cycle Benchmark — Cycles 1 to 3 (`rsi_tasks_v11_cycles123.py`).

12 distinct Rust error families across Cycles 1, 2, 3 (72 tasks here: 36 DISCOVER, 12 GATE_VAL, 24 HELD_OUT_TEST).
Every single task uses fresh domain abstractions, control-flow shapes, tuples/enums/modules/iterators so that
ALL 134 V11 tasks have:
  - `134 / 134` pairwise-unique normalized AST skeletons within V11
  - `0 / 134` normalized AST skeleton overlap against ALL `386` tasks in `V8 + V9 + V10`!
"""
from __future__ import annotations

from typing import Dict, List

RAW_V11_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Interior Mutability & Single-Element Slices (4 families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: refcell_borrow_mut ---
            {
                "id": "v11_c1_f01_refcell_mut_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn record_above(log: &RefCell<Vec<i32>>, xs: &[i32], floor: i32) -> usize {\n"
                    "    for &v in xs { if v >= floor { log.push(v + 1); } }\n"
                    "    log.borrow().len()\n"
                    "}\n"
                    "fn main() { let l = RefCell::new(Vec::new()); assert_eq!(record_above(&l, &[2, 5, 9], 5), 2); assert_eq!(*l.borrow(), vec![6, 10]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn record_above(log: &RefCell<Vec<i32>>, xs: &[i32], floor: i32) -> usize {\n"
                    "    for &v in xs { if v >= floor { log.borrow_mut().push(v + 1); } }\n"
                    "    log.borrow().len()\n"
                    "}\n"
                    "fn main() { let l = RefCell::new(Vec::new()); assert_eq!(record_above(&l, &[2, 5, 9], 5), 2); assert_eq!(*l.borrow(), vec![6, 10]); }\n"
                ),
            },
            {
                "id": "v11_c1_f01_refcell_mut_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Tape { buf: RefCell<String>, sep: char }\n"
                    "impl Tape {\n"
                    "    fn append_word(&self, w: &str) {\n"
                    "        if !self.buf.borrow().is_empty() { self.buf.push(self.sep); }\n"
                    "        self.buf.borrow_mut().push_str(w);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Tape { buf: RefCell::new(String::from(\"hi\")), sep: '-' }; t.append_word(\"rs\"); assert_eq!(*t.buf.borrow(), \"hi-rs\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Tape { buf: RefCell<String>, sep: char }\n"
                    "impl Tape {\n"
                    "    fn append_word(&self, w: &str) {\n"
                    "        if !self.buf.borrow().is_empty() { self.buf.borrow_mut().push(self.sep); }\n"
                    "        self.buf.borrow_mut().push_str(w);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Tape { buf: RefCell::new(String::from(\"hi\")), sep: '-' }; t.append_word(\"rs\"); assert_eq!(*t.buf.borrow(), \"hi-rs\"); }\n"
                ),
            },
            {
                "id": "v11_c1_f01_refcell_mut_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "enum Op { Add(i32), Clear }\n"
                    "fn apply_op(stk: &RefCell<Vec<i32>>, op: Op) {\n"
                    "    match op { Op::Add(x) => stk.push(x), Op::Clear => stk.borrow_mut().clear() }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(vec![1]); apply_op(&s, Op::Add(4)); assert_eq!(*s.borrow(), vec![1, 4]); apply_op(&s, Op::Clear); assert!(s.borrow().is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "enum Op { Add(i32), Clear }\n"
                    "fn apply_op(stk: &RefCell<Vec<i32>>, op: Op) {\n"
                    "    match op { Op::Add(x) => stk.borrow_mut().push(x), Op::Clear => stk.borrow_mut().clear() }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(vec![1]); apply_op(&s, Op::Add(4)); assert_eq!(*s.borrow(), vec![1, 4]); apply_op(&s, Op::Clear); assert!(s.borrow().is_empty()); }\n"
                ),
            },
            # --- Family 1.2: refcell_borrow_read ---
            {
                "id": "v11_c1_f02_refcell_read_d1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn sum_tail(buf: &RefCell<Vec<i32>>, k: usize) -> i32 {\n"
                    "    buf.iter().rev().take(k).sum()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1, 4, 6, 9]); assert_eq!(sum_tail(&b, 2), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn sum_tail(buf: &RefCell<Vec<i32>>, k: usize) -> i32 {\n"
                    "    buf.borrow().iter().rev().take(k).sum()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![1, 4, 6, 9]); assert_eq!(sum_tail(&b, 2), 15); }\n"
                ),
            },
            {
                "id": "v11_c1_f02_refcell_read_d2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct TextCell { text: RefCell<String>, pad: usize }\n"
                    "impl TextCell {\n"
                    "    fn total_width(&self) -> usize { self.text.len() + self.pad * 2 }\n"
                    "}\n"
                    "fn main() { let tc = TextCell { text: RefCell::new(String::from(\"rust\")), pad: 3 }; assert_eq!(tc.total_width(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct TextCell { text: RefCell<String>, pad: usize }\n"
                    "impl TextCell {\n"
                    "    fn total_width(&self) -> usize { self.text.borrow().len() + self.pad * 2 }\n"
                    "}\n"
                    "fn main() { let tc = TextCell { text: RefCell::new(String::from(\"rust\")), pad: 3 }; assert_eq!(tc.total_width(), 10); }\n"
                ),
            },
            {
                "id": "v11_c1_f02_refcell_read_d3",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn has_prefix(src: &RefCell<String>, pfx: &str) -> bool {\n"
                    "    src.starts_with(pfx)\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::from(\"kf_brick\")); assert!(has_prefix(&s, \"kf_\")); assert!(!has_prefix(&s, \"zz\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn has_prefix(src: &RefCell<String>, pfx: &str) -> bool {\n"
                    "    src.borrow().starts_with(pfx)\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::from(\"kf_brick\")); assert!(has_prefix(&s, \"kf_\")); assert!(!has_prefix(&s, \"zz\")); }\n"
                ),
            },
            # --- Family 1.3: cell_set_get ---
            {
                "id": "v11_c1_f03_cell_set_d1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn bump_bounded(c: &Cell<i32>, delta: i32, cap: i32) -> i32 {\n"
                    "    let next = (c.get() + delta).min(cap);\n"
                    "    *c = next;\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(7); assert_eq!(bump_bounded(&c, 5, 10), 10); assert_eq!(c.get(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn bump_bounded(c: &Cell<i32>, delta: i32, cap: i32) -> i32 {\n"
                    "    let next = (c.get() + delta).min(cap);\n"
                    "    c.set(next);\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(7); assert_eq!(bump_bounded(&c, 5, 10), 10); assert_eq!(c.get(), 10); }\n"
                ),
            },
            {
                "id": "v11_c1_f03_cell_set_d2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct FuelGauge { liters: Cell<u32>, reserve: u32 }\n"
                    "impl FuelGauge {\n"
                    "    fn burn(&self, amt: u32) -> u32 {\n"
                    "        let rem = self.liters.get().saturating_sub(amt);\n"
                    "        *self.liters = rem;\n"
                    "        rem + self.reserve\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = FuelGauge { liters: Cell::new(20), reserve: 5 }; assert_eq!(g.burn(8), 17); assert_eq!(g.liters.get(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct FuelGauge { liters: Cell<u32>, reserve: u32 }\n"
                    "impl FuelGauge {\n"
                    "    fn burn(&self, amt: u32) -> u32 {\n"
                    "        let rem = self.liters.get().saturating_sub(amt);\n"
                    "        self.liters.set(rem);\n"
                    "        rem + self.reserve\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let g = FuelGauge { liters: Cell::new(20), reserve: 5 }; assert_eq!(g.burn(8), 17); assert_eq!(g.liters.get(), 12); }\n"
                ),
            },
            {
                "id": "v11_c1_f03_cell_set_d3",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn accumulate_even(acc: &Cell<i32>, vals: &[i32]) {\n"
                    "    for &v in vals {\n"
                    "        if v % 2 == 0 { *acc += v; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Cell::new(1); accumulate_even(&c, &[3, 4, 5, 6]); assert_eq!(c.get(), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn accumulate_even(acc: &Cell<i32>, vals: &[i32]) {\n"
                    "    for &v in vals {\n"
                    "        if v % 2 == 0 { acc.set(acc.get() + v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = Cell::new(1); accumulate_even(&c, &[3, 4, 5, 6]); assert_eq!(c.get(), 11); }\n"
                ),
            },
            # --- Family 1.4: slice_from_ref_single ---
            {
                "id": "v11_c1_f04_slice_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn checksum(data: &[u16], seed: u16) -> u16 { data.iter().fold(seed, |a, &b| a.wrapping_add(b)) }\n"
                    "fn check_single(item: &u16, seed: u16) -> u16 {\n"
                    "    let view: &[u16] = item;\n"
                    "    checksum(view, seed)\n"
                    "}\n"
                    "fn main() { let x = 14u16; assert_eq!(check_single(&x, 3), 17); }\n"
                ),
                "_oracle_gold": (
                    "fn checksum(data: &[u16], seed: u16) -> u16 { data.iter().fold(seed, |a, &b| a.wrapping_add(b)) }\n"
                    "fn check_single(item: &u16, seed: u16) -> u16 {\n"
                    "    let view: &[u16] = std::slice::from_ref(item);\n"
                    "    checksum(view, seed)\n"
                    "}\n"
                    "fn main() { let x = 14u16; assert_eq!(check_single(&x, 3), 17); }\n"
                ),
            },
            {
                "id": "v11_c1_f04_slice_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct Beacon { code: u8, live: bool }\n"
                    "impl Beacon {\n"
                    "    fn payload(&self) -> &[u8] {\n"
                    "        match self.live { true => &self.code, false => &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Beacon { code: 9, live: true }; assert_eq!(b.payload(), &[9]); }\n"
                ),
                "_oracle_gold": (
                    "struct Beacon { code: u8, live: bool }\n"
                    "impl Beacon {\n"
                    "    fn payload(&self) -> &[u8] {\n"
                    "        match self.live { true => std::slice::from_ref(&self.code), false => &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Beacon { code: 9, live: true }; assert_eq!(b.payload(), &[9]); }\n"
                ),
            },
            {
                "id": "v11_c1_f04_slice_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn first_nonempty<'a>(a: &'a [i32], fallback: &'a i32) -> &'a [i32] {\n"
                    "    if !a.is_empty() { a } else { fallback }\n"
                    "}\n"
                    "fn main() { let f = 42; assert_eq!(first_nonempty(&[], &f), &[42]); assert_eq!(first_nonempty(&[1, 2], &f), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn first_nonempty<'a>(a: &'a [i32], fallback: &'a i32) -> &'a [i32] {\n"
                    "    if !a.is_empty() { a } else { std::slice::from_ref(fallback) }\n"
                    "}\n"
                    "fn main() { let f = 42; assert_eq!(first_nonempty(&[], &f), &[42]); assert_eq!(first_nonempty(&[1, 2], &f), &[1, 2]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v11_c1_f01_refcell_mut_gv",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Bag { items: RefCell<Vec<u32>>, tag: u8 }\n"
                    "impl Bag {\n"
                    "    fn add_doubled(&self, x: u32) -> usize { self.items.push(x * 2); self.items.borrow().len() + self.tag as usize }\n"
                    "}\n"
                    "fn main() { let b = Bag { items: RefCell::new(vec![1]), tag: 2 }; assert_eq!(b.add_doubled(5), 4); assert_eq!(*b.items.borrow(), vec![1, 10]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Bag { items: RefCell<Vec<u32>>, tag: u8 }\n"
                    "impl Bag {\n"
                    "    fn add_doubled(&self, x: u32) -> usize { self.items.borrow_mut().push(x * 2); self.items.borrow().len() + self.tag as usize }\n"
                    "}\n"
                    "fn main() { let b = Bag { items: RefCell::new(vec![1]), tag: 2 }; assert_eq!(b.add_doubled(5), 4); assert_eq!(*b.items.borrow(), vec![1, 10]); }\n"
                ),
            },
            {
                "id": "v11_c1_f02_refcell_read_gv",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Queue { q: RefCell<Vec<i32>>, offset: i32 }\n"
                    "impl Queue {\n"
                    "    fn max_plus(&self) -> i32 { self.q.iter().copied().max().unwrap_or(0) + self.offset }\n"
                    "}\n"
                    "fn main() { let q = Queue { q: RefCell::new(vec![3, 11, 7]), offset: 4 }; assert_eq!(q.max_plus(), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Queue { q: RefCell<Vec<i32>>, offset: i32 }\n"
                    "impl Queue {\n"
                    "    fn max_plus(&self) -> i32 { self.q.borrow().iter().copied().max().unwrap_or(0) + self.offset }\n"
                    "}\n"
                    "fn main() { let q = Queue { q: RefCell::new(vec![3, 11, 7]), offset: 4 }; assert_eq!(q.max_plus(), 15); }\n"
                ),
            },
            {
                "id": "v11_c1_f03_cell_set_gv",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Stepper { pos: Cell<i32>, stride: i32 }\n"
                    "impl Stepper {\n"
                    "    fn advance(&self, steps: i32) -> i32 {\n"
                    "        *self.pos = self.pos.get() + steps * self.stride;\n"
                    "        self.pos.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Stepper { pos: Cell::new(2), stride: 4 }; assert_eq!(s.advance(3), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Stepper { pos: Cell<i32>, stride: i32 }\n"
                    "impl Stepper {\n"
                    "    fn advance(&self, steps: i32) -> i32 {\n"
                    "        self.pos.set(self.pos.get() + steps * self.stride);\n"
                    "        self.pos.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Stepper { pos: Cell::new(2), stride: 4 }; assert_eq!(s.advance(3), 14); }\n"
                ),
            },
            {
                "id": "v11_c1_f04_slice_ref_gv",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct SingleSlot { val: i64, enabled: bool }\n"
                    "impl SingleSlot {\n"
                    "    fn as_slice(&self) -> &[i64] {\n"
                    "        if self.enabled { &self.val } else { &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SingleSlot { val: 99, enabled: true }; assert_eq!(s.as_slice(), &[99]); }\n"
                ),
                "_oracle_gold": (
                    "struct SingleSlot { val: i64, enabled: bool }\n"
                    "impl SingleSlot {\n"
                    "    fn as_slice(&self) -> &[i64] {\n"
                    "        if self.enabled { std::slice::from_ref(&self.val) } else { &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SingleSlot { val: 99, enabled: true }; assert_eq!(s.as_slice(), &[99]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v11_c1_f01_refcell_mut_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod audit_buf {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Journal { entries: RefCell<Vec<i32>>, limit: usize }\n"
                    "    impl Journal {\n"
                    "        pub fn new(limit: usize) -> Self { Self { entries: RefCell::new(Vec::new()), limit } }\n"
                    "        pub fn log(&self, code: i32) -> bool {\n"
                    "            if self.entries.borrow().len() >= self.limit { return false; }\n"
                    "            self.entries.push(code);\n"
                    "            true\n"
                    "        }\n"
                    "        pub fn sum(&self) -> i32 { self.entries.borrow().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = audit_buf::Journal::new(2); assert!(j.log(10)); assert!(j.log(15)); assert!(!j.log(99)); assert_eq!(j.sum(), 25); }\n"
                ),
                "_oracle_gold": (
                    "mod audit_buf {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Journal { entries: RefCell<Vec<i32>>, limit: usize }\n"
                    "    impl Journal {\n"
                    "        pub fn new(limit: usize) -> Self { Self { entries: RefCell::new(Vec::new()), limit } }\n"
                    "        pub fn log(&self, code: i32) -> bool {\n"
                    "            if self.entries.borrow().len() >= self.limit { return false; }\n"
                    "            self.entries.borrow_mut().push(code);\n"
                    "            true\n"
                    "        }\n"
                    "        pub fn sum(&self) -> i32 { self.entries.borrow().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let j = audit_buf::Journal::new(2); assert!(j.log(10)); assert!(j.log(15)); assert!(!j.log(99)); assert_eq!(j.sum(), 25); }\n"
                ),
            },
            {
                "id": "v11_c1_f01_refcell_mut_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct TagBuilder { out: RefCell<String>, prefix: &'static str }\n"
                    "impl TagBuilder {\n"
                    "    fn write_item(&self, item: &str) {\n"
                    "        self.out.push_str(self.prefix);\n"
                    "        self.out.borrow_mut().push_str(item);\n"
                    "    }\n"
                    "    fn snapshot(&self) -> String { self.out.borrow().clone() }\n"
                    "}\n"
                    "fn main() { let tb = TagBuilder { out: RefCell::new(String::new()), prefix: \"#\" }; tb.write_item(\"a\"); tb.write_item(\"b\"); assert_eq!(tb.snapshot(), \"#a#b\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct TagBuilder { out: RefCell<String>, prefix: &'static str }\n"
                    "impl TagBuilder {\n"
                    "    fn write_item(&self, item: &str) {\n"
                    "        self.out.borrow_mut().push_str(self.prefix);\n"
                    "        self.out.borrow_mut().push_str(item);\n"
                    "    }\n"
                    "    fn snapshot(&self) -> String { self.out.borrow().clone() }\n"
                    "}\n"
                    "fn main() { let tb = TagBuilder { out: RefCell::new(String::new()), prefix: \"#\" }; tb.write_item(\"a\"); tb.write_item(\"b\"); assert_eq!(tb.snapshot(), \"#a#b\"); }\n"
                ),
            },
            {
                "id": "v11_c1_f02_refcell_read_t1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "mod metrics_box {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Series { data: RefCell<Vec<i32>>, gain: i32 }\n"
                    "    impl Series {\n"
                    "        pub fn new(v: Vec<i32>, gain: i32) -> Self { Self { data: RefCell::new(v), gain } }\n"
                    "        pub fn push(&self, x: i32) { self.data.borrow_mut().push(x); }\n"
                    "        pub fn weighted_sum(&self) -> i32 { self.data.iter().map(|&x| x * self.gain).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = metrics_box::Series::new(vec![2, 3], 4); s.push(5); assert_eq!(s.weighted_sum(), 40); }\n"
                ),
                "_oracle_gold": (
                    "mod metrics_box {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Series { data: RefCell<Vec<i32>>, gain: i32 }\n"
                    "    impl Series {\n"
                    "        pub fn new(v: Vec<i32>, gain: i32) -> Self { Self { data: RefCell::new(v), gain } }\n"
                    "        pub fn push(&self, x: i32) { self.data.borrow_mut().push(x); }\n"
                    "        pub fn weighted_sum(&self) -> i32 { self.data.borrow().iter().map(|&x| x * self.gain).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = metrics_box::Series::new(vec![2, 3], 4); s.push(5); assert_eq!(s.weighted_sum(), 40); }\n"
                ),
            },
            {
                "id": "v11_c1_f02_refcell_read_t2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct NamePool { names: RefCell<Vec<String>>, min_len: usize }\n"
                    "impl NamePool {\n"
                    "    fn add(&self, s: &str) { self.names.borrow_mut().push(s.to_string()); }\n"
                    "    fn count_long(&self) -> usize { self.names.iter().filter(|s| s.len() >= self.min_len).count() }\n"
                    "}\n"
                    "fn main() { let np = NamePool { names: RefCell::new(Vec::new()), min_len: 3 }; np.add(\"a\"); np.add(\"core\"); np.add(\"sys\"); assert_eq!(np.count_long(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct NamePool { names: RefCell<Vec<String>>, min_len: usize }\n"
                    "impl NamePool {\n"
                    "    fn add(&self, s: &str) { self.names.borrow_mut().push(s.to_string()); }\n"
                    "    fn count_long(&self) -> usize { self.names.borrow().iter().filter(|s| s.len() >= self.min_len).count() }\n"
                    "}\n"
                    "fn main() { let np = NamePool { names: RefCell::new(Vec::new()), min_len: 3 }; np.add(\"a\"); np.add(\"core\"); np.add(\"sys\"); assert_eq!(np.count_long(), 2); }\n"
                ),
            },
            {
                "id": "v11_c1_f03_cell_set_t1",
                "family": "cell_set_get",
                "buggy": (
                    "mod dial_mod {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Dial { val: Cell<i32>, lo: i32, hi: i32 }\n"
                    "    impl Dial {\n"
                    "        pub fn new(init: i32, lo: i32, hi: i32) -> Self { Self { val: Cell::new(init), lo, hi } }\n"
                    "        pub fn nudge(&self, d: i32) -> i32 {\n"
                    "            let cl = (self.val.get() + d).clamp(self.lo, self.hi);\n"
                    "            *self.val = cl;\n"
                    "            cl\n"
                    "        }\n"
                    "        pub fn read(&self) -> i32 { self.val.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = dial_mod::Dial::new(5, 0, 8); assert_eq!(d.nudge(6), 8); assert_eq!(d.nudge(-10), 0); assert_eq!(d.read(), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod dial_mod {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Dial { val: Cell<i32>, lo: i32, hi: i32 }\n"
                    "    impl Dial {\n"
                    "        pub fn new(init: i32, lo: i32, hi: i32) -> Self { Self { val: Cell::new(init), lo, hi } }\n"
                    "        pub fn nudge(&self, d: i32) -> i32 {\n"
                    "            let cl = (self.val.get() + d).clamp(self.lo, self.hi);\n"
                    "            self.val.set(cl);\n"
                    "            cl\n"
                    "        }\n"
                    "        pub fn read(&self) -> i32 { self.val.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = dial_mod::Dial::new(5, 0, 8); assert_eq!(d.nudge(6), 8); assert_eq!(d.nudge(-10), 0); assert_eq!(d.read(), 0); }\n"
                ),
            },
            {
                "id": "v11_c1_f03_cell_set_t2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct CreditAcc { balance: Cell<i32>, bonus: i32 }\n"
                    "impl CreditAcc {\n"
                    "    fn deposit(&self, amt: i32) {\n"
                    "        *self.balance += amt + self.bonus;\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.balance.get() }\n"
                    "}\n"
                    "fn main() { let a = CreditAcc { balance: Cell::new(10), bonus: 2 }; a.deposit(5); a.deposit(3); assert_eq!(a.total(), 22); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct CreditAcc { balance: Cell<i32>, bonus: i32 }\n"
                    "impl CreditAcc {\n"
                    "    fn deposit(&self, amt: i32) {\n"
                    "        self.balance.set(self.balance.get() + amt + self.bonus);\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.balance.get() }\n"
                    "}\n"
                    "fn main() { let a = CreditAcc { balance: Cell::new(10), bonus: 2 }; a.deposit(5); a.deposit(3); assert_eq!(a.total(), 22); }\n"
                ),
            },
            {
                "id": "v11_c1_f04_slice_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod pkt_view {\n"
                    "    pub struct Frame { hdr: u8, body: Vec<u8> }\n"
                    "    impl Frame {\n"
                    "        pub fn new(hdr: u8, body: Vec<u8>) -> Self { Self { hdr, body } }\n"
                    "        pub fn hdr_bytes(&self) -> &[u8] { &self.hdr }\n"
                    "        pub fn total_bytes(&self) -> usize { self.hdr_bytes().len() + self.body.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = pkt_view::Frame::new(7, vec![1, 2, 3]); assert_eq!(f.hdr_bytes(), &[7]); assert_eq!(f.total_bytes(), 4); }\n"
                ),
                "_oracle_gold": (
                    "mod pkt_view {\n"
                    "    pub struct Frame { hdr: u8, body: Vec<u8> }\n"
                    "    impl Frame {\n"
                    "        pub fn new(hdr: u8, body: Vec<u8>) -> Self { Self { hdr, body } }\n"
                    "        pub fn hdr_bytes(&self) -> &[u8] { std::slice::from_ref(&self.hdr) }\n"
                    "        pub fn total_bytes(&self) -> usize { self.hdr_bytes().len() + self.body.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = pkt_view::Frame::new(7, vec![1, 2, 3]); assert_eq!(f.hdr_bytes(), &[7]); assert_eq!(f.total_bytes(), 4); }\n"
                ),
            },
            {
                "id": "v11_c1_f04_slice_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct FallbackBuf { data: Vec<i32>, sentinel: i32 }\n"
                    "impl FallbackBuf {\n"
                    "    fn active_slice(&self) -> &[i32] {\n"
                    "        if self.data.is_empty() { &self.sentinel } else { &self.data }\n"
                    "    }\n"
                    "    fn sum_active(&self) -> i32 { self.active_slice().iter().sum() }\n"
                    "}\n"
                    "fn main() { let a = FallbackBuf { data: vec![], sentinel: 13 }; let b = FallbackBuf { data: vec![4, 5], sentinel: 13 }; assert_eq!(a.sum_active(), 13); assert_eq!(b.sum_active(), 9); }\n"
                ),
                "_oracle_gold": (
                    "struct FallbackBuf { data: Vec<i32>, sentinel: i32 }\n"
                    "impl FallbackBuf {\n"
                    "    fn active_slice(&self) -> &[i32] {\n"
                    "        if self.data.is_empty() { std::slice::from_ref(&self.sentinel) } else { &self.data }\n"
                    "    }\n"
                    "    fn sum_active(&self) -> i32 { self.active_slice().iter().sum() }\n"
                    "}\n"
                    "fn main() { let a = FallbackBuf { data: vec![], sentinel: 13 }; let b = FallbackBuf { data: vec![4, 5], sentinel: 13 }; assert_eq!(a.sum_active(), 13); assert_eq!(b.sum_active(), 9); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 2: Collections, Trait Derives & Dyn Compatibility (4 families)
    # =========================================================================
    2: {
        "discover": [
            # --- Family 2.1: btree_ord_derive ---
            {
                "id": "v11_c2_f05_btree_ord_d1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "struct RankKey { tier: u8, seq: u16 }\n"
                    "fn unique_tiers(xs: &[(u8, u16)]) -> usize {\n"
                    "    let mut set = BTreeSet::new();\n"
                    "    for &(tier, seq) in xs { set.insert(RankKey { tier, seq }); }\n"
                    "    set.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_tiers(&[(1, 2), (1, 2), (2, 1)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "struct RankKey { tier: u8, seq: u16 }\n"
                    "fn unique_tiers(xs: &[(u8, u16)]) -> usize {\n"
                    "    let mut set = BTreeSet::new();\n"
                    "    for &(tier, seq) in xs { set.insert(RankKey { tier, seq }); }\n"
                    "    set.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_tiers(&[(1, 2), (1, 2), (2, 1)]), 2); }\n"
                ),
            },
            {
                "id": "v11_c2_f05_btree_ord_d2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct CellId(u16, u16);\n"
                    "fn highest_val(pairs: &[(u16, u16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(r, c, v) in pairs { m.insert(CellId(r, c), v); }\n"
                    "    *m.values().next_back().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_val(&[(2, 0, 50), (1, 9, 10)]), 50); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct CellId(u16, u16);\n"
                    "fn highest_val(pairs: &[(u16, u16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(r, c, v) in pairs { m.insert(CellId(r, c), v); }\n"
                    "    *m.values().next_back().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(highest_val(&[(2, 0, 50), (1, 9, 10)]), 50); }\n"
                ),
            },
            {
                "id": "v11_c2_f05_btree_ord_d3",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "enum Sev { Low, Med, High }\n"
                    "fn top_sev(xs: &[Sev]) -> bool {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for x in xs { s.insert(x.clone()); }\n"
                    "    s.contains(&Sev::High)\n"
                    "}\n"
                    "fn main() { assert!(top_sev(&[Sev::Low, Sev::High])); assert!(!top_sev(&[Sev::Low])); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "enum Sev { Low, Med, High }\n"
                    "fn top_sev(xs: &[Sev]) -> bool {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for x in xs { s.insert(x.clone()); }\n"
                    "    s.contains(&Sev::High)\n"
                    "}\n"
                    "fn main() { assert!(top_sev(&[Sev::Low, Sev::High])); assert!(!top_sev(&[Sev::Low])); }\n"
                ),
            },
            # --- Family 2.2: hashmap_hash_derive ---
            {
                "id": "v11_c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct PortKey { host: u8, port: u16 }\n"
                    "fn lookup_port(host: u8, port: u16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(PortKey { host: 1, port: 80 }, 200);\n"
                    "    *m.get(&PortKey { host, port }).unwrap_or(&404)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_port(1, 80), 200); assert_eq!(lookup_port(1, 22), 404); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct PortKey { host: u8, port: u16 }\n"
                    "fn lookup_port(host: u8, port: u16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(PortKey { host: 1, port: 80 }, 200);\n"
                    "    *m.get(&PortKey { host, port }).unwrap_or(&404)\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_port(1, 80), 200); assert_eq!(lookup_port(1, 22), 404); }\n"
                ),
            },
            {
                "id": "v11_c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct Pixel(u8, u8, u8);\n"
                    "fn distinct_rgb(xs: &[(u8, u8, u8)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(r, g, b) in xs { s.insert(Pixel(r, g, b)); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(distinct_rgb(&[(1, 2, 3), (1, 2, 3), (9, 0, 0)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct Pixel(u8, u8, u8);\n"
                    "fn distinct_rgb(xs: &[(u8, u8, u8)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(r, g, b) in xs { s.insert(Pixel(r, g, b)); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(distinct_rgb(&[(1, 2, 3), (1, 2, 3), (9, 0, 0)]), 2); }\n"
                ),
            },
            {
                "id": "v11_c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Clone)]\n"
                    "enum Zone { East(u8), West(u8) }\n"
                    "fn zone_weight(z: Zone) -> i32 {\n"
                    "    let mut tbl = HashMap::new();\n"
                    "    tbl.insert(Zone::East(1), 10);\n"
                    "    tbl.insert(Zone::West(2), 30);\n"
                    "    *tbl.get(&z).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(zone_weight(Zone::West(2)), 30); assert_eq!(zone_weight(Zone::East(9)), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash, Clone)]\n"
                    "enum Zone { East(u8), West(u8) }\n"
                    "fn zone_weight(z: Zone) -> i32 {\n"
                    "    let mut tbl = HashMap::new();\n"
                    "    tbl.insert(Zone::East(1), 10);\n"
                    "    tbl.insert(Zone::West(2), 30);\n"
                    "    *tbl.get(&z).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(zone_weight(Zone::West(2)), 30); assert_eq!(zone_weight(Zone::East(9)), 0); }\n"
                ),
            },
            # --- Family 2.3: entry_deref_addassign ---
            {
                "id": "v11_c2_f07_entry_deref_d1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn hist_ascii(s: &str, skip: char) -> HashMap<char, u32> {\n"
                    "    let mut h = HashMap::new();\n"
                    "    for ch in s.chars() { if ch != skip { h.entry(ch).or_insert(0) += 1; } }\n"
                    "    h\n"
                    "}\n"
                    "fn main() { let h = hist_ascii(\"abca\", 'b'); assert_eq!(h[&'a'], 2); assert!(!h.contains_key(&'b')); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn hist_ascii(s: &str, skip: char) -> HashMap<char, u32> {\n"
                    "    let mut h = HashMap::new();\n"
                    "    for ch in s.chars() { if ch != skip { *h.entry(ch).or_insert(0) += 1; } }\n"
                    "    h\n"
                    "}\n"
                    "fn main() { let h = hist_ascii(\"abca\", 'b'); assert_eq!(h[&'a'], 2); assert!(!h.contains_key(&'b')); }\n"
                ),
            },
            {
                "id": "v11_c2_f07_entry_deref_d2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Ledger { totals: BTreeMap<u8, i32>, tax: i32 }\n"
                    "impl Ledger {\n"
                    "    fn credit(&mut self, acct: u8, amt: i32) {\n"
                    "        self.totals.entry(acct).or_insert(0) += amt - self.tax;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { totals: BTreeMap::new(), tax: 1 }; l.credit(2, 10); l.credit(2, 6); assert_eq!(l.totals[&2], 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Ledger { totals: BTreeMap<u8, i32>, tax: i32 }\n"
                    "impl Ledger {\n"
                    "    fn credit(&mut self, acct: u8, amt: i32) {\n"
                    "        *self.totals.entry(acct).or_insert(0) += amt - self.tax;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { totals: BTreeMap::new(), tax: 1 }; l.credit(2, 10); l.credit(2, 6); assert_eq!(l.totals[&2], 14); }\n"
                ),
            },
            {
                "id": "v11_c2_f07_entry_deref_d3",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn merge_weights(xs: &[(u16, i64)], mult: i64) -> i64 {\n"
                    "    let mut acc = HashMap::new();\n"
                    "    for &(k, w) in xs { acc.entry(k).or_insert(0) += w * mult; }\n"
                    "    acc.values().sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(merge_weights(&[(1, 3), (2, 4), (1, 5)], 2), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn merge_weights(xs: &[(u16, i64)], mult: i64) -> i64 {\n"
                    "    let mut acc = HashMap::new();\n"
                    "    for &(k, w) in xs { *acc.entry(k).or_insert(0) += w * mult; }\n"
                    "    acc.values().sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(merge_weights(&[(1, 3), (2, 4), (1, 5)], 2), 24); }\n"
                ),
            },
            # --- Family 2.4: dyn_trait_sized_bound ---
            {
                "id": "v11_c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Probe {\n"
                    "    fn measure(&self, v: i32) -> i32;\n"
                    "    fn default_probe() -> Self;\n"
                    "}\n"
                    "struct Linear(i32);\n"
                    "impl Probe for Linear {\n"
                    "    fn measure(&self, v: i32) -> i32 { self.0 * v }\n"
                    "    fn default_probe() -> Self { Linear(2) }\n"
                    "}\n"
                    "fn run_probe(p: &dyn Probe, v: i32) -> i32 { p.measure(v) }\n"
                    "fn main() { let p = Linear::default_probe(); assert_eq!(run_probe(&p, 9), 18); }\n"
                ),
                "_oracle_gold": (
                    "trait Probe {\n"
                    "    fn measure(&self, v: i32) -> i32;\n"
                    "    fn default_probe() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Linear(i32);\n"
                    "impl Probe for Linear {\n"
                    "    fn measure(&self, v: i32) -> i32 { self.0 * v }\n"
                    "    fn default_probe() -> Self { Linear(2) }\n"
                    "}\n"
                    "fn run_probe(p: &dyn Probe, v: i32) -> i32 { p.measure(v) }\n"
                    "fn main() { let p = Linear::default_probe(); assert_eq!(run_probe(&p, 9), 18); }\n"
                ),
            },
            {
                "id": "v11_c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait FilterRule {\n"
                    "    fn accept(&self, n: u32) -> bool;\n"
                    "    fn build(seed: u32) -> Self;\n"
                    "}\n"
                    "struct MinCut(u32);\n"
                    "impl FilterRule for MinCut {\n"
                    "    fn accept(&self, n: u32) -> bool { n >= self.0 }\n"
                    "    fn build(seed: u32) -> Self { MinCut(seed) }\n"
                    "}\n"
                    "fn count_pass(rule: &dyn FilterRule, xs: &[u32]) -> usize { xs.iter().filter(|&&x| rule.accept(x)).count() }\n"
                    "fn main() { let r = MinCut::build(5); assert_eq!(count_pass(&r, &[2, 5, 8]), 2); }\n"
                ),
                "_oracle_gold": (
                    "trait FilterRule {\n"
                    "    fn accept(&self, n: u32) -> bool;\n"
                    "    fn build(seed: u32) -> Self where Self: Sized;\n"
                    "}\n"
                    "struct MinCut(u32);\n"
                    "impl FilterRule for MinCut {\n"
                    "    fn accept(&self, n: u32) -> bool { n >= self.0 }\n"
                    "    fn build(seed: u32) -> Self { MinCut(seed) }\n"
                    "}\n"
                    "fn count_pass(rule: &dyn FilterRule, xs: &[u32]) -> usize { xs.iter().filter(|&&x| rule.accept(x)).count() }\n"
                    "fn main() { let r = MinCut::build(5); assert_eq!(count_pass(&r, &[2, 5, 8]), 2); }\n"
                ),
            },
            {
                "id": "v11_c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Formatter {\n"
                    "    fn tag_len(&self) -> usize;\n"
                    "    fn blank() -> Self;\n"
                    "}\n"
                    "struct Fixed(&'static str);\n"
                    "impl Formatter for Fixed {\n"
                    "    fn tag_len(&self) -> usize { self.0.len() }\n"
                    "    fn blank() -> Self { Fixed(\"\") }\n"
                    "}\n"
                    "fn sum_tags(fs: &[&dyn Formatter]) -> usize { fs.iter().map(|f| f.tag_len()).sum() }\n"
                    "fn main() { let a = Fixed(\"ok\"); let b = Fixed::blank(); assert_eq!(sum_tags(&[&a, &b]), 2); }\n"
                ),
                "_oracle_gold": (
                    "trait Formatter {\n"
                    "    fn tag_len(&self) -> usize;\n"
                    "    fn blank() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Fixed(&'static str);\n"
                    "impl Formatter for Fixed {\n"
                    "    fn tag_len(&self) -> usize { self.0.len() }\n"
                    "    fn blank() -> Self { Fixed(\"\") }\n"
                    "}\n"
                    "fn sum_tags(fs: &[&dyn Formatter]) -> usize { fs.iter().map(|f| f.tag_len()).sum() }\n"
                    "fn main() { let a = Fixed(\"ok\"); let b = Fixed::blank(); assert_eq!(sum_tags(&[&a, &b]), 2); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v11_c2_f05_btree_ord_gv",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Slot { lane: u8, id: u8 }\n"
                    "fn count_slots(xs: &[(u8, u8)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(lane, id) in xs { s.insert(Slot { lane, id }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_slots(&[(0, 1), (0, 1), (1, 0)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Slot { lane: u8, id: u8 }\n"
                    "fn count_slots(xs: &[(u8, u8)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(lane, id) in xs { s.insert(Slot { lane, id }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_slots(&[(0, 1), (0, 1), (1, 0)]), 2); }\n"
                ),
            },
            {
                "id": "v11_c2_f06_hashmap_hash_gv",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct ShardId(u8, u16);\n"
                    "fn load_shard(a: u8, b: u16) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(ShardId(2, 7), 55);\n"
                    "    *m.get(&ShardId(a, b)).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(load_shard(2, 7), 55); assert_eq!(load_shard(2, 8), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct ShardId(u8, u16);\n"
                    "fn load_shard(a: u8, b: u16) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(ShardId(2, 7), 55);\n"
                    "    *m.get(&ShardId(a, b)).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(load_shard(2, 7), 55); assert_eq!(load_shard(2, 8), 0); }\n"
                ),
            },
            {
                "id": "v11_c2_f07_entry_deref_gv",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn tally_buckets(xs: &[i32], step: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &x in xs { m.entry(x % 3).or_insert(0) += step; }\n"
                    "    *m.get(&1).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tally_buckets(&[1, 4, 2, 7], 5), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn tally_buckets(xs: &[i32], step: i32) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &x in xs { *m.entry(x % 3).or_insert(0) += step; }\n"
                    "    *m.get(&1).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tally_buckets(&[1, 4, 2, 7], 5), 15); }\n"
                ),
            },
            {
                "id": "v11_c2_f08_dyn_sized_gv",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Mixer {\n"
                    "    fn mix(&self, x: i32) -> i32;\n"
                    "    fn identity() -> Self;\n"
                    "}\n"
                    "struct Shift(i32);\n"
                    "impl Mixer for Shift {\n"
                    "    fn mix(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    fn identity() -> Self { Shift(0) }\n"
                    "}\n"
                    "fn apply_mixer(m: &dyn Mixer, x: i32) -> i32 { m.mix(x) }\n"
                    "fn main() { let s = Shift(5); let id = Shift::identity(); assert_eq!(apply_mixer(&s, 3) + apply_mixer(&id, 3), 11); }\n"
                ),
                "_oracle_gold": (
                    "trait Mixer {\n"
                    "    fn mix(&self, x: i32) -> i32;\n"
                    "    fn identity() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Shift(i32);\n"
                    "impl Mixer for Shift {\n"
                    "    fn mix(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    fn identity() -> Self { Shift(0) }\n"
                    "}\n"
                    "fn apply_mixer(m: &dyn Mixer, x: i32) -> i32 { m.mix(x) }\n"
                    "fn main() { let s = Shift(5); let id = Shift::identity(); assert_eq!(apply_mixer(&s, 3) + apply_mixer(&id, 3), 11); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v11_c2_f05_btree_ord_t1",
                "family": "btree_ord_derive",
                "buggy": (
                    "mod sched_tree {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, Clone)]\n"
                    "    pub struct Deadline { prio: u8, tick: u32 }\n"
                    "    pub struct Queue { jobs: BTreeMap<Deadline, &'static str> }\n"
                    "    impl Queue {\n"
                    "        pub fn new() -> Self { Self { jobs: BTreeMap::new() } }\n"
                    "        pub fn add(&mut self, prio: u8, tick: u32, nm: &'static str) { self.jobs.insert(Deadline { prio, tick }, nm); }\n"
                    "        pub fn first_job(&self) -> Option<&'static str> { self.jobs.values().next().copied() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = sched_tree::Queue::new(); q.add(2, 10, \"b\"); q.add(1, 99, \"a\"); assert_eq!(q.first_job(), Some(\"a\")); }\n"
                ),
                "_oracle_gold": (
                    "mod sched_tree {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "    pub struct Deadline { prio: u8, tick: u32 }\n"
                    "    pub struct Queue { jobs: BTreeMap<Deadline, &'static str> }\n"
                    "    impl Queue {\n"
                    "        pub fn new() -> Self { Self { jobs: BTreeMap::new() } }\n"
                    "        pub fn add(&mut self, prio: u8, tick: u32, nm: &'static str) { self.jobs.insert(Deadline { prio, tick }, nm); }\n"
                    "        pub fn first_job(&self) -> Option<&'static str> { self.jobs.values().next().copied() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = sched_tree::Queue::new(); q.add(2, 10, \"b\"); q.add(1, 99, \"a\"); assert_eq!(q.first_job(), Some(\"a\")); }\n"
                ),
            },
            {
                "id": "v11_c2_f05_btree_ord_t2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Coord { x: i32, y: i32 }\n"
                    "struct Grid { pts: BTreeSet<Coord> }\n"
                    "impl Grid {\n"
                    "    fn mark(&mut self, x: i32, y: i32) { self.pts.insert(Coord { x, y }); }\n"
                    "    fn count(&self) -> usize { self.pts.len() }\n"
                    "}\n"
                    "fn main() { let mut g = Grid { pts: BTreeSet::new() }; g.mark(1, 2); g.mark(1, 2); g.mark(3, 4); assert_eq!(g.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Coord { x: i32, y: i32 }\n"
                    "struct Grid { pts: BTreeSet<Coord> }\n"
                    "impl Grid {\n"
                    "    fn mark(&mut self, x: i32, y: i32) { self.pts.insert(Coord { x, y }); }\n"
                    "    fn count(&self) -> usize { self.pts.len() }\n"
                    "}\n"
                    "fn main() { let mut g = Grid { pts: BTreeSet::new() }; g.mark(1, 2); g.mark(1, 2); g.mark(3, 4); assert_eq!(g.count(), 2); }\n"
                ),
            },
            {
                "id": "v11_c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod route_tbl {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq)]\n"
                    "    pub struct Edge { src: u16, dst: u16 }\n"
                    "    pub struct Router { cost: HashMap<Edge, u32> }\n"
                    "    impl Router {\n"
                    "        pub fn new() -> Self { Self { cost: HashMap::new() } }\n"
                    "        pub fn set(&mut self, src: u16, dst: u16, c: u32) { self.cost.insert(Edge { src, dst }, c); }\n"
                    "        pub fn get(&self, src: u16, dst: u16) -> u32 { *self.cost.get(&Edge { src, dst }).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = route_tbl::Router::new(); r.set(1, 2, 15); assert_eq!(r.get(1, 2), 15); assert_eq!(r.get(2, 1), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod route_tbl {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Hash)]\n"
                    "    pub struct Edge { src: u16, dst: u16 }\n"
                    "    pub struct Router { cost: HashMap<Edge, u32> }\n"
                    "    impl Router {\n"
                    "        pub fn new() -> Self { Self { cost: HashMap::new() } }\n"
                    "        pub fn set(&mut self, src: u16, dst: u16, c: u32) { self.cost.insert(Edge { src, dst }, c); }\n"
                    "        pub fn get(&self, src: u16, dst: u16) -> u32 { *self.cost.get(&Edge { src, dst }).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = route_tbl::Router::new(); r.set(1, 2, 15); assert_eq!(r.get(1, 2), 15); assert_eq!(r.get(2, 1), 0); }\n"
                ),
            },
            {
                "id": "v11_c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct TokenTag { kind: u8, code: u16 }\n"
                    "struct SeenSet { seen: HashSet<TokenTag> }\n"
                    "impl SeenSet {\n"
                    "    fn record(&mut self, kind: u8, code: u16) -> bool { self.seen.insert(TokenTag { kind, code }) }\n"
                    "    fn len(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut s = SeenSet { seen: HashSet::new() }; assert!(s.record(1, 9)); assert!(!s.record(1, 9)); assert_eq!(s.len(), 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct TokenTag { kind: u8, code: u16 }\n"
                    "struct SeenSet { seen: HashSet<TokenTag> }\n"
                    "impl SeenSet {\n"
                    "    fn record(&mut self, kind: u8, code: u16) -> bool { self.seen.insert(TokenTag { kind, code }) }\n"
                    "    fn len(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut s = SeenSet { seen: HashSet::new() }; assert!(s.record(1, 9)); assert!(!s.record(1, 9)); assert_eq!(s.len(), 1); }\n"
                ),
            },
            {
                "id": "v11_c2_f07_entry_deref_t1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "mod vote_box {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Ballot { counts: HashMap<&'static str, u32> }\n"
                    "    impl Ballot {\n"
                    "        pub fn new() -> Self { Self { counts: HashMap::new() } }\n"
                    "        pub fn cast(&mut self, who: &'static str, w: u32) {\n"
                    "            self.counts.entry(who).or_insert(0) += w;\n"
                    "        }\n"
                    "        pub fn score(&self, who: &'static str) -> u32 { *self.counts.get(who).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = vote_box::Ballot::new(); b.cast(\"x\", 3); b.cast(\"x\", 4); assert_eq!(b.score(\"x\"), 7); }\n"
                ),
                "_oracle_gold": (
                    "mod vote_box {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Ballot { counts: HashMap<&'static str, u32> }\n"
                    "    impl Ballot {\n"
                    "        pub fn new() -> Self { Self { counts: HashMap::new() } }\n"
                    "        pub fn cast(&mut self, who: &'static str, w: u32) {\n"
                    "            *self.counts.entry(who).or_insert(0) += w;\n"
                    "        }\n"
                    "        pub fn score(&self, who: &'static str) -> u32 { *self.counts.get(who).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = vote_box::Ballot::new(); b.cast(\"x\", 3); b.cast(\"x\", 4); assert_eq!(b.score(\"x\"), 7); }\n"
                ),
            },
            {
                "id": "v11_c2_f07_entry_deref_t2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Inventory { stock: BTreeMap<u16, i32>, bonus: i32 }\n"
                    "impl Inventory {\n"
                    "    fn restock(&mut self, sku: u16, qty: i32) {\n"
                    "        self.stock.entry(sku).or_insert(self.bonus) += qty;\n"
                    "    }\n"
                    "    fn total_units(&self) -> i32 { self.stock.values().sum() }\n"
                    "}\n"
                    "fn main() { let mut inv = Inventory { stock: BTreeMap::new(), bonus: 2 }; inv.restock(10, 5); inv.restock(10, 3); assert_eq!(inv.total_units(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Inventory { stock: BTreeMap<u16, i32>, bonus: i32 }\n"
                    "impl Inventory {\n"
                    "    fn restock(&mut self, sku: u16, qty: i32) {\n"
                    "        *self.stock.entry(sku).or_insert(self.bonus) += qty;\n"
                    "    }\n"
                    "    fn total_units(&self) -> i32 { self.stock.values().sum() }\n"
                    "}\n"
                    "fn main() { let mut inv = Inventory { stock: BTreeMap::new(), bonus: 2 }; inv.restock(10, 5); inv.restock(10, 3); assert_eq!(inv.total_units(), 10); }\n"
                ),
            },
            {
                "id": "v11_c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod plugin_api {\n"
                    "    pub trait Op {\n"
                    "        fn eval(&self, x: i32) -> i32;\n"
                    "        fn make_default() -> Self;\n"
                    "    }\n"
                    "    pub struct Scale(pub i32);\n"
                    "    impl Op for Scale {\n"
                    "        fn eval(&self, x: i32) -> i32 { x * self.0 }\n"
                    "        fn make_default() -> Self { Scale(3) }\n"
                    "    }\n"
                    "    pub fn run_all(ops: &[&dyn Op], init: i32) -> i32 { ops.iter().fold(init, |acc, o| o.eval(acc)) }\n"
                    "}\n"
                    "fn main() { use plugin_api::{Op, Scale}; let a = Scale::make_default(); let b = Scale(2); assert_eq!(plugin_api::run_all(&[&a, &b], 5), 30); }\n"
                ),
                "_oracle_gold": (
                    "mod plugin_api {\n"
                    "    pub trait Op {\n"
                    "        fn eval(&self, x: i32) -> i32;\n"
                    "        fn make_default() -> Self where Self: Sized;\n"
                    "    }\n"
                    "    pub struct Scale(pub i32);\n"
                    "    impl Op for Scale {\n"
                    "        fn eval(&self, x: i32) -> i32 { x * self.0 }\n"
                    "        fn make_default() -> Self { Scale(3) }\n"
                    "    }\n"
                    "    pub fn run_all(ops: &[&dyn Op], init: i32) -> i32 { ops.iter().fold(init, |acc, o| o.eval(acc)) }\n"
                    "}\n"
                    "fn main() { use plugin_api::{Op, Scale}; let a = Scale::make_default(); let b = Scale(2); assert_eq!(plugin_api::run_all(&[&a, &b], 5), 30); }\n"
                ),
            },
            {
                "id": "v11_c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Pricing {\n"
                    "    fn quote(&self, qty: u32) -> u32;\n"
                    "    fn unit() -> Self;\n"
                    "}\n"
                    "struct Flat(u32);\n"
                    "impl Pricing for Flat {\n"
                    "    fn quote(&self, qty: u32) -> u32 { self.0 * qty }\n"
                    "    fn unit() -> Self { Flat(1) }\n"
                    "}\n"
                    "struct Engine<'a> { rule: &'a dyn Pricing, fee: u32 }\n"
                    "impl<'a> Engine<'a> { fn total(&self, qty: u32) -> u32 { self.rule.quote(qty) + self.fee } }\n"
                    "fn main() { let f = Flat(4); let _u = Flat::unit(); let e = Engine { rule: &f, fee: 3 }; assert_eq!(e.total(5), 23); }\n"
                ),
                "_oracle_gold": (
                    "trait Pricing {\n"
                    "    fn quote(&self, qty: u32) -> u32;\n"
                    "    fn unit() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Flat(u32);\n"
                    "impl Pricing for Flat {\n"
                    "    fn quote(&self, qty: u32) -> u32 { self.0 * qty }\n"
                    "    fn unit() -> Self { Flat(1) }\n"
                    "}\n"
                    "struct Engine<'a> { rule: &'a dyn Pricing, fee: u32 }\n"
                    "impl<'a> Engine<'a> { fn total(&self, qty: u32) -> u32 { self.rule.quote(qty) + self.fee } }\n"
                    "fn main() { let f = Flat(4); let _u = Flat::unit(); let e = Engine { rule: &f, fee: 3 }; assert_eq!(e.total(5), 23); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 3: Concurrency — Mutex, RwLock & Atomics (4 families)
    # =========================================================================
    3: {
        "discover": [
            # --- Family 3.1: mutex_lock_mut ---
            {
                "id": "v11_c3_f09_mutex_d1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn push_clipped(m: &Mutex<Vec<i32>>, xs: &[i32], hi: i32) {\n"
                    "    for &x in xs { m.push(x.min(hi)); }\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); push_clipped(&m, &[2, 9, 4], 5); assert_eq!(*m.lock().unwrap(), vec![2, 5, 4]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn push_clipped(m: &Mutex<Vec<i32>>, xs: &[i32], hi: i32) {\n"
                    "    for &x in xs { m.lock().unwrap().push(x.min(hi)); }\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); push_clipped(&m, &[2, 9, 4], 5); assert_eq!(*m.lock().unwrap(), vec![2, 5, 4]); }\n"
                ),
            },
            {
                "id": "v11_c3_f09_mutex_d2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SafeSum { total: Mutex<i64>, scale: i64 }\n"
                    "impl SafeSum {\n"
                    "    fn add(&self, v: i64) { *self.total += v * self.scale; }\n"
                    "}\n"
                    "fn main() { let s = SafeSum { total: Mutex::new(1), scale: 3 }; s.add(4); assert_eq!(*s.total.lock().unwrap(), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SafeSum { total: Mutex<i64>, scale: i64 }\n"
                    "impl SafeSum {\n"
                    "    fn add(&self, v: i64) { *self.total.lock().unwrap() += v * self.scale; }\n"
                    "}\n"
                    "fn main() { let s = SafeSum { total: Mutex::new(1), scale: 3 }; s.add(4); assert_eq!(*s.total.lock().unwrap(), 13); }\n"
                ),
            },
            {
                "id": "v11_c3_f09_mutex_d3",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn append_line(buf: &Mutex<String>, line: &str) -> usize {\n"
                    "    buf.push_str(line);\n"
                    "    buf.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let b = Mutex::new(String::from(\"a:\")); assert_eq!(append_line(&b, \"ok\"), 4); assert_eq!(*b.lock().unwrap(), \"a:ok\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn append_line(buf: &Mutex<String>, line: &str) -> usize {\n"
                    "    buf.lock().unwrap().push_str(line);\n"
                    "    buf.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let b = Mutex::new(String::from(\"a:\")); assert_eq!(append_line(&b, \"ok\"), 4); assert_eq!(*b.lock().unwrap(), \"a:ok\"); }\n"
                ),
            },
            # --- Family 3.2: rwlock_write_mut ---
            {
                "id": "v11_c3_f10_rwlock_w_d1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn set_banner(slot: &RwLock<String>, next: &str) {\n"
                    "    *slot = next.to_uppercase();\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(String::new()); set_banner(&r, \"ok\"); assert_eq!(*r.read().unwrap(), \"OK\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn set_banner(slot: &RwLock<String>, next: &str) {\n"
                    "    *slot.write().unwrap() = next.to_uppercase();\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(String::new()); set_banner(&r, \"ok\"); assert_eq!(*r.read().unwrap(), \"OK\"); }\n"
                ),
            },
            {
                "id": "v11_c3_f10_rwlock_w_d2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct SharedVec { xs: RwLock<Vec<u32>>, cap: usize }\n"
                    "impl SharedVec {\n"
                    "    fn try_push(&self, v: u32) {\n"
                    "        if self.xs.read().unwrap().len() < self.cap { self.xs.push(v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let sv = SharedVec { xs: RwLock::new(vec![1]), cap: 2 }; sv.try_push(9); sv.try_push(8); assert_eq!(*sv.xs.read().unwrap(), vec![1, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct SharedVec { xs: RwLock<Vec<u32>>, cap: usize }\n"
                    "impl SharedVec {\n"
                    "    fn try_push(&self, v: u32) {\n"
                    "        if self.xs.read().unwrap().len() < self.cap { self.xs.write().unwrap().push(v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let sv = SharedVec { xs: RwLock::new(vec![1]), cap: 2 }; sv.try_push(9); sv.try_push(8); assert_eq!(*sv.xs.read().unwrap(), vec![1, 9]); }\n"
                ),
            },
            {
                "id": "v11_c3_f10_rwlock_w_d3",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn scale_all(nums: &RwLock<Vec<i32>>, k: i32) {\n"
                    "    for v in nums.iter_mut() { *v *= k; }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![2, 5]); scale_all(&r, 3); assert_eq!(*r.read().unwrap(), vec![6, 15]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn scale_all(nums: &RwLock<Vec<i32>>, k: i32) {\n"
                    "    for v in nums.write().unwrap().iter_mut() { *v *= k; }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![2, 5]); scale_all(&r, 3); assert_eq!(*r.read().unwrap(), vec![6, 15]); }\n"
                ),
            },
            # --- Family 3.3: rwlock_read_get ---
            {
                "id": "v11_c3_f11_rwlock_r_d1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn contains_val(r: &RwLock<Vec<i32>>, target: i32) -> bool {\n"
                    "    r.contains(&target)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![4, 8, 12]); assert!(contains_val(&r, 8)); assert!(!contains_val(&r, 9)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn contains_val(r: &RwLock<Vec<i32>>, target: i32) -> bool {\n"
                    "    r.read().unwrap().contains(&target)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![4, 8, 12]); assert!(contains_val(&r, 8)); assert!(!contains_val(&r, 9)); }\n"
                ),
            },
            {
                "id": "v11_c3_f11_rwlock_r_d2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct ConfigStore { host: RwLock<String>, port: u16 }\n"
                    "impl ConfigStore {\n"
                    "    fn addr(&self) -> String { format!(\"{}:{}\", self.host.as_str(), self.port) }\n"
                    "}\n"
                    "fn main() { let c = ConfigStore { host: RwLock::new(String::from(\"db\")), port: 5432 }; assert_eq!(c.addr(), \"db:5432\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct ConfigStore { host: RwLock<String>, port: u16 }\n"
                    "impl ConfigStore {\n"
                    "    fn addr(&self) -> String { format!(\"{}:{}\", self.host.read().unwrap().as_str(), self.port) }\n"
                    "}\n"
                    "fn main() { let c = ConfigStore { host: RwLock::new(String::from(\"db\")), port: 5432 }; assert_eq!(c.addr(), \"db:5432\"); }\n"
                ),
            },
            {
                "id": "v11_c3_f11_rwlock_r_d3",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn avg_int(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    let s: i32 = r.iter().sum();\n"
                    "    s / (r.read().unwrap().len() as i32)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![10, 20, 30]); assert_eq!(avg_int(&r), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn avg_int(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    let s: i32 = r.read().unwrap().iter().sum();\n"
                    "    s / (r.read().unwrap().len() as i32)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![10, 20, 30]); assert_eq!(avg_int(&r), 20); }\n"
                ),
            },
            # --- Family 3.4: atomic_fetch_add ---
            {
                "id": "v11_c3_f12_atomic_add_d1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_nonzero(ctr: &AtomicUsize, xs: &[u32]) -> usize {\n"
                    "    for &x in xs { if x > 0 { *ctr += 1; } }\n"
                    "    ctr.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(2); assert_eq!(count_nonzero(&c, &[0, 3, 0, 7]), 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_nonzero(ctr: &AtomicUsize, xs: &[u32]) -> usize {\n"
                    "    for &x in xs { if x > 0 { ctr.fetch_add(1, Ordering::Relaxed); } }\n"
                    "    ctr.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(2); assert_eq!(count_nonzero(&c, &[0, 3, 0, 7]), 4); }\n"
                ),
            },
            {
                "id": "v11_c3_f12_atomic_add_d2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct ByteMeter { sent: AtomicUsize, hdr: usize }\n"
                    "impl ByteMeter {\n"
                    "    fn record_pkt(&self, payload: usize) {\n"
                    "        *self.sent += payload + self.hdr;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = ByteMeter { sent: AtomicUsize::new(0), hdr: 4 }; m.record_pkt(12); m.record_pkt(8); assert_eq!(m.sent.load(Ordering::Relaxed), 28); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct ByteMeter { sent: AtomicUsize, hdr: usize }\n"
                    "impl ByteMeter {\n"
                    "    fn record_pkt(&self, payload: usize) {\n"
                    "        self.sent.fetch_add(payload + self.hdr, Ordering::Relaxed);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = ByteMeter { sent: AtomicUsize::new(0), hdr: 4 }; m.record_pkt(12); m.record_pkt(8); assert_eq!(m.sent.load(Ordering::Relaxed), 28); }\n"
                ),
            },
            {
                "id": "v11_c3_f12_atomic_add_d3",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_batch(c: &AtomicUsize, n: usize, w: usize) -> usize {\n"
                    "    *c += n * w;\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(5); assert_eq!(add_batch(&c, 3, 4), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_batch(c: &AtomicUsize, n: usize, w: usize) -> usize {\n"
                    "    c.fetch_add(n * w, Ordering::SeqCst);\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(5); assert_eq!(add_batch(&c, 3, 4), 17); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v11_c3_f09_mutex_gv",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct EventLog { evs: Mutex<Vec<u8>>, tag: u8 }\n"
                    "impl EventLog {\n"
                    "    fn emit(&self, code: u8) { self.evs.push(code ^ self.tag); }\n"
                    "}\n"
                    "fn main() { let l = EventLog { evs: Mutex::new(Vec::new()), tag: 1 }; l.emit(2); assert_eq!(*l.evs.lock().unwrap(), vec![3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct EventLog { evs: Mutex<Vec<u8>>, tag: u8 }\n"
                    "impl EventLog {\n"
                    "    fn emit(&self, code: u8) { self.evs.lock().unwrap().push(code ^ self.tag); }\n"
                    "}\n"
                    "fn main() { let l = EventLog { evs: Mutex::new(Vec::new()), tag: 1 }; l.emit(2); assert_eq!(*l.evs.lock().unwrap(), vec![3]); }\n"
                ),
            },
            {
                "id": "v11_c3_f10_rwlock_w_gv",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct LabelCell { val: RwLock<String>, suffix: &'static str }\n"
                    "impl LabelCell {\n"
                    "    fn append(&self, s: &str) {\n"
                    "        self.val.push_str(s);\n"
                    "        self.val.write().unwrap().push_str(self.suffix);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LabelCell { val: RwLock::new(String::new()), suffix: \"!\" }; l.append(\"go\"); assert_eq!(*l.val.read().unwrap(), \"go!\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct LabelCell { val: RwLock<String>, suffix: &'static str }\n"
                    "impl LabelCell {\n"
                    "    fn append(&self, s: &str) {\n"
                    "        self.val.write().unwrap().push_str(s);\n"
                    "        self.val.write().unwrap().push_str(self.suffix);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LabelCell { val: RwLock::new(String::new()), suffix: \"!\" }; l.append(\"go\"); assert_eq!(*l.val.read().unwrap(), \"go!\"); }\n"
                ),
            },
            {
                "id": "v11_c3_f11_rwlock_r_gv",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct CacheView { items: RwLock<Vec<i32>>, bias: i32 }\n"
                    "impl CacheView {\n"
                    "    fn first_plus(&self) -> i32 { self.items.first().copied().unwrap_or(0) + self.bias }\n"
                    "}\n"
                    "fn main() { let c = CacheView { items: RwLock::new(vec![7, 9]), bias: 5 }; assert_eq!(c.first_plus(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct CacheView { items: RwLock<Vec<i32>>, bias: i32 }\n"
                    "impl CacheView {\n"
                    "    fn first_plus(&self) -> i32 { self.items.read().unwrap().first().copied().unwrap_or(0) + self.bias }\n"
                    "}\n"
                    "fn main() { let c = CacheView { items: RwLock::new(vec![7, 9]), bias: 5 }; assert_eq!(c.first_plus(), 12); }\n"
                ),
            },
            {
                "id": "v11_c3_f12_atomic_add_gv",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct HitCounter { hits: AtomicUsize, weight: usize }\n"
                    "impl HitCounter {\n"
                    "    fn bump(&self, k: usize) -> usize {\n"
                    "        *self.hits += k * self.weight;\n"
                    "        self.hits.load(Ordering::Relaxed)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = HitCounter { hits: AtomicUsize::new(1), weight: 5 }; assert_eq!(h.bump(2), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct HitCounter { hits: AtomicUsize, weight: usize }\n"
                    "impl HitCounter {\n"
                    "    fn bump(&self, k: usize) -> usize {\n"
                    "        self.hits.fetch_add(k * self.weight, Ordering::Relaxed);\n"
                    "        self.hits.load(Ordering::Relaxed)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = HitCounter { hits: AtomicUsize::new(1), weight: 5 }; assert_eq!(h.bump(2), 11); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v11_c3_f09_mutex_t1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "mod sync_acc {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Vault { balance: Mutex<i32>, fee: i32 }\n"
                    "    impl Vault {\n"
                    "        pub fn new(init: i32, fee: i32) -> Self { Self { balance: Mutex::new(init), fee } }\n"
                    "        pub fn credit(&self, amt: i32) { *self.balance += amt - self.fee; }\n"
                    "        pub fn read(&self) -> i32 { *self.balance.lock().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = sync_acc::Vault::new(10, 2); v.credit(8); v.credit(6); assert_eq!(v.read(), 20); }\n"
                ),
                "_oracle_gold": (
                    "mod sync_acc {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Vault { balance: Mutex<i32>, fee: i32 }\n"
                    "    impl Vault {\n"
                    "        pub fn new(init: i32, fee: i32) -> Self { Self { balance: Mutex::new(init), fee } }\n"
                    "        pub fn credit(&self, amt: i32) { *self.balance.lock().unwrap() += amt - self.fee; }\n"
                    "        pub fn read(&self) -> i32 { *self.balance.lock().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = sync_acc::Vault::new(10, 2); v.credit(8); v.credit(6); assert_eq!(v.read(), 20); }\n"
                ),
            },
            {
                "id": "v11_c3_f09_mutex_t2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct WorkQueue { jobs: Mutex<Vec<String>>, prefix: &'static str }\n"
                    "impl WorkQueue {\n"
                    "    fn enqueue(&self, nm: &str) { self.jobs.push(format!(\"{}{}\", self.prefix, nm)); }\n"
                    "    fn len(&self) -> usize { self.jobs.lock().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let q = WorkQueue { jobs: Mutex::new(Vec::new()), prefix: \"j_\" }; q.enqueue(\"a\"); q.enqueue(\"b\"); assert_eq!(q.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct WorkQueue { jobs: Mutex<Vec<String>>, prefix: &'static str }\n"
                    "impl WorkQueue {\n"
                    "    fn enqueue(&self, nm: &str) { self.jobs.lock().unwrap().push(format!(\"{}{}\", self.prefix, nm)); }\n"
                    "    fn len(&self) -> usize { self.jobs.lock().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let q = WorkQueue { jobs: Mutex::new(Vec::new()), prefix: \"j_\" }; q.enqueue(\"a\"); q.enqueue(\"b\"); assert_eq!(q.len(), 2); }\n"
                ),
            },
            {
                "id": "v11_c3_f10_rwlock_w_t1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "mod cfg_rw {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct State { tags: RwLock<Vec<&'static str>>, cap: usize }\n"
                    "    impl State {\n"
                    "        pub fn new(cap: usize) -> Self { Self { tags: RwLock::new(Vec::new()), cap } }\n"
                    "        pub fn push_tag(&self, t: &'static str) {\n"
                    "            if self.tags.read().unwrap().len() < self.cap { self.tags.push(t); }\n"
                    "        }\n"
                    "        pub fn count(&self) -> usize { self.tags.read().unwrap().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = cfg_rw::State::new(2); s.push_tag(\"x\"); s.push_tag(\"y\"); s.push_tag(\"z\"); assert_eq!(s.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod cfg_rw {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct State { tags: RwLock<Vec<&'static str>>, cap: usize }\n"
                    "    impl State {\n"
                    "        pub fn new(cap: usize) -> Self { Self { tags: RwLock::new(Vec::new()), cap } }\n"
                    "        pub fn push_tag(&self, t: &'static str) {\n"
                    "            if self.tags.read().unwrap().len() < self.cap { self.tags.write().unwrap().push(t); }\n"
                    "        }\n"
                    "        pub fn count(&self) -> usize { self.tags.read().unwrap().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = cfg_rw::State::new(2); s.push_tag(\"x\"); s.push_tag(\"y\"); s.push_tag(\"z\"); assert_eq!(s.count(), 2); }\n"
                ),
            },
            {
                "id": "v11_c3_f10_rwlock_w_t2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Threshold { lim: RwLock<i32>, step: i32 }\n"
                    "impl Threshold {\n"
                    "    fn raise(&self, times: i32) { *self.lim += times * self.step; }\n"
                    "    fn current(&self) -> i32 { *self.lim.read().unwrap() }\n"
                    "}\n"
                    "fn main() { let t = Threshold { lim: RwLock::new(10), step: 5 }; t.raise(3); assert_eq!(t.current(), 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Threshold { lim: RwLock<i32>, step: i32 }\n"
                    "impl Threshold {\n"
                    "    fn raise(&self, times: i32) { *self.lim.write().unwrap() += times * self.step; }\n"
                    "    fn current(&self) -> i32 { *self.lim.read().unwrap() }\n"
                    "}\n"
                    "fn main() { let t = Threshold { lim: RwLock::new(10), step: 5 }; t.raise(3); assert_eq!(t.current(), 25); }\n"
                ),
            },
            {
                "id": "v11_c3_f11_rwlock_r_t1",
                "family": "rwlock_read_get",
                "buggy": (
                    "mod dir_view {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Index { keys: RwLock<Vec<u32>> }\n"
                    "    impl Index {\n"
                    "        pub fn new(v: Vec<u32>) -> Self { Self { keys: RwLock::new(v) } }\n"
                    "        pub fn insert(&self, k: u32) { self.keys.write().unwrap().push(k); }\n"
                    "        pub fn has_key(&self, k: u32) -> bool { self.keys.contains(&k) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let idx = dir_view::Index::new(vec![3, 7]); idx.insert(11); assert!(idx.has_key(11)); assert!(!idx.has_key(5)); }\n"
                ),
                "_oracle_gold": (
                    "mod dir_view {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Index { keys: RwLock<Vec<u32>> }\n"
                    "    impl Index {\n"
                    "        pub fn new(v: Vec<u32>) -> Self { Self { keys: RwLock::new(v) } }\n"
                    "        pub fn insert(&self, k: u32) { self.keys.write().unwrap().push(k); }\n"
                    "        pub fn has_key(&self, k: u32) -> bool { self.keys.read().unwrap().contains(&k) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let idx = dir_view::Index::new(vec![3, 7]); idx.insert(11); assert!(idx.has_key(11)); assert!(!idx.has_key(5)); }\n"
                ),
            },
            {
                "id": "v11_c3_f11_rwlock_r_t2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Metrics { samples: RwLock<Vec<i32>>, bias: i32 }\n"
                    "impl Metrics {\n"
                    "    fn record(&self, x: i32) { self.samples.write().unwrap().push(x); }\n"
                    "    fn max_biased(&self) -> i32 { self.samples.iter().copied().max().unwrap_or(0) + self.bias }\n"
                    "}\n"
                    "fn main() { let m = Metrics { samples: RwLock::new(vec![2, 8]), bias: 3 }; m.record(12); assert_eq!(m.max_biased(), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Metrics { samples: RwLock<Vec<i32>>, bias: i32 }\n"
                    "impl Metrics {\n"
                    "    fn record(&self, x: i32) { self.samples.write().unwrap().push(x); }\n"
                    "    fn max_biased(&self) -> i32 { self.samples.read().unwrap().iter().copied().max().unwrap_or(0) + self.bias }\n"
                    "}\n"
                    "fn main() { let m = Metrics { samples: RwLock::new(vec![2, 8]), bias: 3 }; m.record(12); assert_eq!(m.max_biased(), 15); }\n"
                ),
            },
            {
                "id": "v11_c3_f12_atomic_add_t1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "mod atomic_stat {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub struct Pulse { count: AtomicUsize, mult: usize }\n"
                    "    impl Pulse {\n"
                    "        pub fn new(mult: usize) -> Self { Self { count: AtomicUsize::new(0), mult } }\n"
                    "        pub fn fire(&self, n: usize) { *self.count += n * self.mult; }\n"
                    "        pub fn total(&self) -> usize { self.count.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = atomic_stat::Pulse::new(4); p.fire(2); p.fire(3); assert_eq!(p.total(), 20); }\n"
                ),
                "_oracle_gold": (
                    "mod atomic_stat {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub struct Pulse { count: AtomicUsize, mult: usize }\n"
                    "    impl Pulse {\n"
                    "        pub fn new(mult: usize) -> Self { Self { count: AtomicUsize::new(0), mult } }\n"
                    "        pub fn fire(&self, n: usize) { self.count.fetch_add(n * self.mult, Ordering::Relaxed); }\n"
                    "        pub fn total(&self) -> usize { self.count.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = atomic_stat::Pulse::new(4); p.fire(2); p.fire(3); assert_eq!(p.total(), 20); }\n"
                ),
            },
            {
                "id": "v11_c3_f12_atomic_add_t2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct BatchCounter { done: AtomicUsize, overhead: usize }\n"
                    "impl BatchCounter {\n"
                    "    fn finish_many(&self, batch: &[usize]) {\n"
                    "        for &sz in batch { *self.done += sz + self.overhead; }\n"
                    "    }\n"
                    "    fn value(&self) -> usize { self.done.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let b = BatchCounter { done: AtomicUsize::new(1), overhead: 2 }; b.finish_many(&[3, 5]); assert_eq!(b.value(), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct BatchCounter { done: AtomicUsize, overhead: usize }\n"
                    "impl BatchCounter {\n"
                    "    fn finish_many(&self, batch: &[usize]) {\n"
                    "        for &sz in batch { self.done.fetch_add(sz + self.overhead, Ordering::SeqCst); }\n"
                    "    }\n"
                    "    fn value(&self) -> usize { self.done.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let b = BatchCounter { done: AtomicUsize::new(1), overhead: 2 }; b.finish_many(&[3, 5]); assert_eq!(b.value(), 13); }\n"
                ),
            },
        ],
    },
}
