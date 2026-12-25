"""100% Virgin 5-Cycle Benchmark — Cycles 1 to 3 (`rsi_tasks_v12_cycles123.py`).

12 distinct Rust error families across Cycles 1, 2, 3 (84 tasks here: 36 DISCOVER, 24 GATE_VAL [8/cycle], 24 HELD_OUT_TEST).
Programmatically checked for:
  - `154 / 154` pairwise-unique normalized AST skeletons within V12
  - `0 / 154` overlap against ALL `520` tasks in `V8 + V9 + V10 + V11`!
"""
from __future__ import annotations

from typing import Dict, List

RAW_V12_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Interior Mutability & Single-Element Slices (4 families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: refcell_borrow_mut ---
            {
                "id": "v12_c1_f01_refcell_mut_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn collect_doubled(dst: &RefCell<Vec<i32>>, xs: &[i32], skip_neg: bool) -> usize {\n"
                    "    for &v in xs { if !skip_neg || v >= 0 { dst.push(v * 2); } }\n"
                    "    dst.borrow().len()\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); assert_eq!(collect_doubled(&d, &[-2, 3, 5], true), 2); assert_eq!(*d.borrow(), vec![6, 10]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn collect_doubled(dst: &RefCell<Vec<i32>>, xs: &[i32], skip_neg: bool) -> usize {\n"
                    "    for &v in xs { if !skip_neg || v >= 0 { dst.borrow_mut().push(v * 2); } }\n"
                    "    dst.borrow().len()\n"
                    "}\n"
                    "fn main() { let d = RefCell::new(Vec::new()); assert_eq!(collect_doubled(&d, &[-2, 3, 5], true), 2); assert_eq!(*d.borrow(), vec![6, 10]); }\n"
                ),
            },
            {
                "id": "v12_c1_f01_refcell_mut_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct ByteLog { bytes: RefCell<Vec<u8>>, xor_k: u8, cap: usize }\n"
                    "impl ByteLog {\n"
                    "    fn write_byte(&self, b: u8) -> bool {\n"
                    "        if self.bytes.borrow().len() >= self.cap { return false; }\n"
                    "        self.bytes.push(b ^ self.xor_k);\n"
                    "        true\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = ByteLog { bytes: RefCell::new(Vec::new()), xor_k: 1, cap: 2 }; assert!(l.write_byte(4)); assert_eq!(*l.bytes.borrow(), vec![5]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct ByteLog { bytes: RefCell<Vec<u8>>, xor_k: u8, cap: usize }\n"
                    "impl ByteLog {\n"
                    "    fn write_byte(&self, b: u8) -> bool {\n"
                    "        if self.bytes.borrow().len() >= self.cap { return false; }\n"
                    "        self.bytes.borrow_mut().push(b ^ self.xor_k);\n"
                    "        true\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = ByteLog { bytes: RefCell::new(Vec::new()), xor_k: 1, cap: 2 }; assert!(l.write_byte(4)); assert_eq!(*l.bytes.borrow(), vec![5]); }\n"
                ),
            },
            {
                "id": "v12_c1_f01_refcell_mut_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn append_bracketed(out: &RefCell<String>, tag: &str, body: &str) {\n"
                    "    out.push('[');\n"
                    "    out.borrow_mut().push_str(tag);\n"
                    "    out.borrow_mut().push(':');\n"
                    "    out.borrow_mut().push_str(body);\n"
                    "    out.borrow_mut().push(']');\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); append_bracketed(&s, \"k\", \"9\"); assert_eq!(*s.borrow(), \"[k:9]\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn append_bracketed(out: &RefCell<String>, tag: &str, body: &str) {\n"
                    "    out.borrow_mut().push('[');\n"
                    "    out.borrow_mut().push_str(tag);\n"
                    "    out.borrow_mut().push(':');\n"
                    "    out.borrow_mut().push_str(body);\n"
                    "    out.borrow_mut().push(']');\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); append_bracketed(&s, \"k\", \"9\"); assert_eq!(*s.borrow(), \"[k:9]\"); }\n"
                ),
            },
            # --- Family 1.2: refcell_borrow_read ---
            {
                "id": "v12_c1_f02_refcell_read_d1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn prod_nonzero(xs: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    xs.iter().copied().filter(|&v| v != 0).product()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![2, 0, 3, 4]); assert_eq!(prod_nonzero(&v), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn prod_nonzero(xs: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    xs.borrow().iter().copied().filter(|&v| v != 0).product()\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![2, 0, 3, 4]); assert_eq!(prod_nonzero(&v), 24); }\n"
                ),
            },
            {
                "id": "v12_c1_f02_refcell_read_d2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct CharStats { s: RefCell<String>, needle: char }\n"
                    "impl CharStats {\n"
                    "    fn count_needle(&self) -> usize { self.s.chars().filter(|&c| c == self.needle).count() }\n"
                    "}\n"
                    "fn main() { let st = CharStats { s: RefCell::new(String::from(\"ababa\")), needle: 'a' }; assert_eq!(st.count_needle(), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct CharStats { s: RefCell<String>, needle: char }\n"
                    "impl CharStats {\n"
                    "    fn count_needle(&self) -> usize { self.s.borrow().chars().filter(|&c| c == self.needle).count() }\n"
                    "}\n"
                    "fn main() { let st = CharStats { s: RefCell::new(String::from(\"ababa\")), needle: 'a' }; assert_eq!(st.count_needle(), 3); }\n"
                ),
            },
            {
                "id": "v12_c1_f02_refcell_read_d3",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn last_or_zero(buf: &RefCell<Vec<u32>>, bonus: u32) -> u32 {\n"
                    "    buf.last().copied().unwrap_or(0) + bonus\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![5, 11]); assert_eq!(last_or_zero(&b, 4), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn last_or_zero(buf: &RefCell<Vec<u32>>, bonus: u32) -> u32 {\n"
                    "    buf.borrow().last().copied().unwrap_or(0) + bonus\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![5, 11]); assert_eq!(last_or_zero(&b, 4), 15); }\n"
                ),
            },
            # --- Family 1.3: cell_set_get ---
            {
                "id": "v12_c1_f03_cell_set_d1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn add_scaled(c: &Cell<i32>, step: i32, mult: i32) {\n"
                    "    *c += step * mult;\n"
                    "}\n"
                    "fn main() { let c = Cell::new(5); add_scaled(&c, 3, 4); assert_eq!(c.get(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn add_scaled(c: &Cell<i32>, step: i32, mult: i32) {\n"
                    "    c.set(c.get() + step * mult);\n"
                    "}\n"
                    "fn main() { let c = Cell::new(5); add_scaled(&c, 3, 4); assert_eq!(c.get(), 17); }\n"
                ),
            },
            {
                "id": "v12_c1_f03_cell_set_d2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Budget { spent: Cell<u32>, cap: u32 }\n"
                    "impl Budget {\n"
                    "    fn charge(&self, amt: u32) -> bool {\n"
                    "        if self.spent.get() + amt > self.cap { return false; }\n"
                    "        *self.spent += amt;\n"
                    "        true\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Budget { spent: Cell::new(4), cap: 10 }; assert!(b.charge(5)); assert!(!b.charge(3)); assert_eq!(b.spent.get(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Budget { spent: Cell<u32>, cap: u32 }\n"
                    "impl Budget {\n"
                    "    fn charge(&self, amt: u32) -> bool {\n"
                    "        if self.spent.get() + amt > self.cap { return false; }\n"
                    "        self.spent.set(self.spent.get() + amt);\n"
                    "        true\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = Budget { spent: Cell::new(4), cap: 10 }; assert!(b.charge(5)); assert!(!b.charge(3)); assert_eq!(b.spent.get(), 9); }\n"
                ),
            },
            {
                "id": "v12_c1_f03_cell_set_d3",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn sum_odds_into(xs: &[i32], acc: &Cell<i32>, bias: i32) {\n"
                    "    for &x in xs { if x % 2 != 0 { *acc += x + bias; } }\n"
                    "}\n"
                    "fn main() { let a = Cell::new(0); sum_odds_into(&[1, 2, 3, 4], &a, 2); assert_eq!(a.get(), 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn sum_odds_into(xs: &[i32], acc: &Cell<i32>, bias: i32) {\n"
                    "    for &x in xs { if x % 2 != 0 { acc.set(acc.get() + x + bias); } }\n"
                    "}\n"
                    "fn main() { let a = Cell::new(0); sum_odds_into(&[1, 2, 3, 4], &a, 2); assert_eq!(a.get(), 8); }\n"
                ),
            },
            # --- Family 1.4: slice_from_ref_single ---
            {
                "id": "v12_c1_f04_slice_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn xor_slice(xs: &[u8]) -> u8 { xs.iter().fold(0u8, |a, &b| a ^ b) }\n"
                    "fn xor_one(b: &u8, mask: u8) -> u8 {\n"
                    "    let s: &[u8] = b;\n"
                    "    xor_slice(s) ^ mask\n"
                    "}\n"
                    "fn main() { let v = 6u8; assert_eq!(xor_one(&v, 3), 5); }\n"
                ),
                "_oracle_gold": (
                    "fn xor_slice(xs: &[u8]) -> u8 { xs.iter().fold(0u8, |a, &b| a ^ b) }\n"
                    "fn xor_one(b: &u8, mask: u8) -> u8 {\n"
                    "    let s: &[u8] = std::slice::from_ref(b);\n"
                    "    xor_slice(s) ^ mask\n"
                    "}\n"
                    "fn main() { let v = 6u8; assert_eq!(xor_one(&v, 3), 5); }\n"
                ),
            },
            {
                "id": "v12_c1_f04_slice_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct Sensor { reading: i32, ready: bool, id: u8 }\n"
                    "impl Sensor {\n"
                    "    fn window(&self) -> &[i32] {\n"
                    "        if self.ready { &self.reading } else { &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Sensor { reading: 19, ready: true, id: 1 }; assert_eq!(s.window(), &[19]); assert_eq!(s.id, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct Sensor { reading: i32, ready: bool, id: u8 }\n"
                    "impl Sensor {\n"
                    "    fn window(&self) -> &[i32] {\n"
                    "        if self.ready { std::slice::from_ref(&self.reading) } else { &[] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Sensor { reading: 19, ready: true, id: 1 }; assert_eq!(s.window(), &[19]); assert_eq!(s.id, 1); }\n"
                ),
            },
            {
                "id": "v12_c1_f04_slice_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "enum Src<'a> { Many(&'a [u32]), One(&'a u32) }\n"
                    "fn view_src<'a>(src: Src<'a>) -> &'a [u32] {\n"
                    "    match src { Src::Many(s) => s, Src::One(v) => v }\n"
                    "}\n"
                    "fn main() { let x = 8u32; assert_eq!(view_src(Src::One(&x)), &[8]); assert_eq!(view_src(Src::Many(&[1, 2])), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "enum Src<'a> { Many(&'a [u32]), One(&'a u32) }\n"
                    "fn view_src<'a>(src: Src<'a>) -> &'a [u32] {\n"
                    "    match src { Src::Many(s) => s, Src::One(v) => std::slice::from_ref(v) }\n"
                    "}\n"
                    "fn main() { let x = 8u32; assert_eq!(view_src(Src::One(&x)), &[8]); assert_eq!(view_src(Src::Many(&[1, 2])), &[1, 2]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v12_c1_f01_refcell_mut_gv1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct History { vals: RefCell<Vec<i32>>, gain: i32 }\n"
                    "impl History {\n"
                    "    fn record(&self, v: i32) { self.vals.push(v * self.gain); }\n"
                    "}\n"
                    "fn main() { let h = History { vals: RefCell::new(Vec::new()), gain: 3 }; h.record(4); assert_eq!(*h.vals.borrow(), vec![12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct History { vals: RefCell<Vec<i32>>, gain: i32 }\n"
                    "impl History {\n"
                    "    fn record(&self, v: i32) { self.vals.borrow_mut().push(v * self.gain); }\n"
                    "}\n"
                    "fn main() { let h = History { vals: RefCell::new(Vec::new()), gain: 3 }; h.record(4); assert_eq!(*h.vals.borrow(), vec![12]); }\n"
                ),
            },
            {
                "id": "v12_c1_f01_refcell_mut_gv2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn join_words(out: &RefCell<String>, words: &[&str]) {\n"
                    "    for w in words { out.push_str(w); }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); join_words(&s, &[\"kf\", \"12\"]); assert_eq!(*s.borrow(), \"kf12\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn join_words(out: &RefCell<String>, words: &[&str]) {\n"
                    "    for w in words { out.borrow_mut().push_str(w); }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(String::new()); join_words(&s, &[\"kf\", \"12\"]); assert_eq!(*s.borrow(), \"kf12\"); }\n"
                ),
            },
            {
                "id": "v12_c1_f02_refcell_read_gv1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct ScoreBox { xs: RefCell<Vec<i32>>, cut: i32 }\n"
                    "impl ScoreBox {\n"
                    "    fn above_count(&self) -> usize { self.xs.iter().filter(|&&v| v > self.cut).count() }\n"
                    "}\n"
                    "fn main() { let b = ScoreBox { xs: RefCell::new(vec![2, 8, 9]), cut: 5 }; assert_eq!(b.above_count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct ScoreBox { xs: RefCell<Vec<i32>>, cut: i32 }\n"
                    "impl ScoreBox {\n"
                    "    fn above_count(&self) -> usize { self.xs.borrow().iter().filter(|&&v| v > self.cut).count() }\n"
                    "}\n"
                    "fn main() { let b = ScoreBox { xs: RefCell::new(vec![2, 8, 9]), cut: 5 }; assert_eq!(b.above_count(), 2); }\n"
                ),
            },
            {
                "id": "v12_c1_f02_refcell_read_gv2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn ends_with_dot(s: &RefCell<String>) -> bool {\n"
                    "    s.ends_with('.')\n"
                    "}\n"
                    "fn main() { let a = RefCell::new(String::from(\"ok.\")); assert!(ends_with_dot(&a)); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn ends_with_dot(s: &RefCell<String>) -> bool {\n"
                    "    s.borrow().ends_with('.')\n"
                    "}\n"
                    "fn main() { let a = RefCell::new(String::from(\"ok.\")); assert!(ends_with_dot(&a)); }\n"
                ),
            },
            {
                "id": "v12_c1_f03_cell_set_gv1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Tally { n: Cell<i32>, weight: i32, bias: i32 }\n"
                    "impl Tally {\n"
                    "    fn bump(&self, k: i32) { *self.n += k * self.weight + self.bias; }\n"
                    "}\n"
                    "fn main() { let t = Tally { n: Cell::new(2), weight: 5, bias: 1 }; t.bump(3); assert_eq!(t.n.get(), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Tally { n: Cell<i32>, weight: i32, bias: i32 }\n"
                    "impl Tally {\n"
                    "    fn bump(&self, k: i32) { self.n.set(self.n.get() + k * self.weight + self.bias); }\n"
                    "}\n"
                    "fn main() { let t = Tally { n: Cell::new(2), weight: 5, bias: 1 }; t.bump(3); assert_eq!(t.n.get(), 18); }\n"
                ),
            },
            {
                "id": "v12_c1_f03_cell_set_gv2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn inc_if_below(c: &Cell<u32>, lim: u32) -> u32 {\n"
                    "    if c.get() < lim { *c += 2; }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(3); assert_eq!(inc_if_below(&c, 6), 5); assert_eq!(inc_if_below(&c, 5), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn inc_if_below(c: &Cell<u32>, lim: u32) -> u32 {\n"
                    "    if c.get() < lim { c.set(c.get() + 2); }\n"
                    "    c.get()\n"
                    "}\n"
                    "fn main() { let c = Cell::new(3); assert_eq!(inc_if_below(&c, 6), 5); assert_eq!(inc_if_below(&c, 5), 5); }\n"
                ),
            },
            {
                "id": "v12_c1_f04_slice_ref_gv1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct PinVal { item: u32, extra: u32, active: bool }\n"
                    "impl PinVal {\n"
                    "    fn items(&self) -> &[u32] { if self.active { &self.item } else { &[] } }\n"
                    "    fn sum(&self) -> u32 { self.items().iter().sum::<u32>() + self.extra }\n"
                    "}\n"
                    "fn main() { let p = PinVal { item: 55, extra: 5, active: true }; assert_eq!(p.sum(), 60); }\n"
                ),
                "_oracle_gold": (
                    "struct PinVal { item: u32, extra: u32, active: bool }\n"
                    "impl PinVal {\n"
                    "    fn items(&self) -> &[u32] { if self.active { std::slice::from_ref(&self.item) } else { &[] } }\n"
                    "    fn sum(&self) -> u32 { self.items().iter().sum::<u32>() + self.extra }\n"
                    "}\n"
                    "fn main() { let p = PinVal { item: 55, extra: 5, active: true }; assert_eq!(p.sum(), 60); }\n"
                ),
            },
            {
                "id": "v12_c1_f04_slice_ref_gv2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn count_pos(xs: &[i32]) -> usize { xs.iter().filter(|&&v| v > 0).count() }\n"
                    "fn check_one(v: &i32) -> usize { count_pos(v) }\n"
                    "fn main() { let a = 7; let b = -3; assert_eq!(check_one(&a), 1); assert_eq!(check_one(&b), 0); }\n"
                ),
                "_oracle_gold": (
                    "fn count_pos(xs: &[i32]) -> usize { xs.iter().filter(|&&v| v > 0).count() }\n"
                    "fn check_one(v: &i32) -> usize { count_pos(std::slice::from_ref(v)) }\n"
                    "fn main() { let a = 7; let b = -3; assert_eq!(check_one(&a), 1); assert_eq!(check_one(&b), 0); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v12_c1_f01_refcell_mut_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod trace_log {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Sink { msgs: RefCell<Vec<String>>, prefix: &'static str }\n"
                    "    impl Sink {\n"
                    "        pub fn new(prefix: &'static str) -> Self { Self { msgs: RefCell::new(Vec::new()), prefix } }\n"
                    "        pub fn emit(&self, txt: &str) { self.msgs.push(format!(\"{}{}\", self.prefix, txt)); }\n"
                    "        pub fn count(&self) -> usize { self.msgs.borrow().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = trace_log::Sink::new(\"v:\"); s.emit(\"a\"); s.emit(\"b\"); assert_eq!(s.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod trace_log {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Sink { msgs: RefCell<Vec<String>>, prefix: &'static str }\n"
                    "    impl Sink {\n"
                    "        pub fn new(prefix: &'static str) -> Self { Self { msgs: RefCell::new(Vec::new()), prefix } }\n"
                    "        pub fn emit(&self, txt: &str) { self.msgs.borrow_mut().push(format!(\"{}{}\", self.prefix, txt)); }\n"
                    "        pub fn count(&self) -> usize { self.msgs.borrow().len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = trace_log::Sink::new(\"v:\"); s.emit(\"a\"); s.emit(\"b\"); assert_eq!(s.count(), 2); }\n"
                ),
            },
            {
                "id": "v12_c1_f01_refcell_mut_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct RingBuf { data: RefCell<Vec<i32>>, offset: i32 }\n"
                    "impl RingBuf {\n"
                    "    fn push_all(&self, xs: &[i32]) {\n"
                    "        for &x in xs { self.data.push(x + self.offset); }\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.data.borrow().iter().sum() }\n"
                    "}\n"
                    "fn main() { let r = RingBuf { data: RefCell::new(Vec::new()), offset: 2 }; r.push_all(&[3, 5]); assert_eq!(r.total(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct RingBuf { data: RefCell<Vec<i32>>, offset: i32 }\n"
                    "impl RingBuf {\n"
                    "    fn push_all(&self, xs: &[i32]) {\n"
                    "        for &x in xs { self.data.borrow_mut().push(x + self.offset); }\n"
                    "    }\n"
                    "    fn total(&self) -> i32 { self.data.borrow().iter().sum() }\n"
                    "}\n"
                    "fn main() { let r = RingBuf { data: RefCell::new(Vec::new()), offset: 2 }; r.push_all(&[3, 5]); assert_eq!(r.total(), 12); }\n"
                ),
            },
            {
                "id": "v12_c1_f02_refcell_read_t1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "mod buf_stat {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Pool { vals: RefCell<Vec<u32>>, floor: u32 }\n"
                    "    impl Pool {\n"
                    "        pub fn new(v: Vec<u32>, floor: u32) -> Self { Self { vals: RefCell::new(v), floor } }\n"
                    "        pub fn add(&self, x: u32) { self.vals.borrow_mut().push(x); }\n"
                    "        pub fn sum_above(&self) -> u32 { self.vals.iter().copied().filter(|&v| v >= self.floor).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = buf_stat::Pool::new(vec![2, 6], 5); p.add(9); assert_eq!(p.sum_above(), 15); }\n"
                ),
                "_oracle_gold": (
                    "mod buf_stat {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub struct Pool { vals: RefCell<Vec<u32>>, floor: u32 }\n"
                    "    impl Pool {\n"
                    "        pub fn new(v: Vec<u32>, floor: u32) -> Self { Self { vals: RefCell::new(v), floor } }\n"
                    "        pub fn add(&self, x: u32) { self.vals.borrow_mut().push(x); }\n"
                    "        pub fn sum_above(&self) -> u32 { self.vals.borrow().iter().copied().filter(|&v| v >= self.floor).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = buf_stat::Pool::new(vec![2, 6], 5); p.add(9); assert_eq!(p.sum_above(), 15); }\n"
                ),
            },
            {
                "id": "v12_c1_f02_refcell_read_t2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct DocStore { body: RefCell<String>, tag: &'static str }\n"
                    "impl DocStore {\n"
                    "    fn append(&self, s: &str) { self.body.borrow_mut().push_str(s); }\n"
                    "    fn has_tag(&self) -> bool { self.body.contains(self.tag) }\n"
                    "}\n"
                    "fn main() { let d = DocStore { body: RefCell::new(String::from(\"hi_\")), tag: \"ok\" }; d.append(\"ok\"); assert!(d.has_tag()); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct DocStore { body: RefCell<String>, tag: &'static str }\n"
                    "impl DocStore {\n"
                    "    fn append(&self, s: &str) { self.body.borrow_mut().push_str(s); }\n"
                    "    fn has_tag(&self) -> bool { self.body.borrow().contains(self.tag) }\n"
                    "}\n"
                    "fn main() { let d = DocStore { body: RefCell::new(String::from(\"hi_\")), tag: \"ok\" }; d.append(\"ok\"); assert!(d.has_tag()); }\n"
                ),
            },
            {
                "id": "v12_c1_f03_cell_set_t1",
                "family": "cell_set_get",
                "buggy": (
                    "mod tick_cell {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Clock { ticks: Cell<u64>, step: u64 }\n"
                    "    impl Clock {\n"
                    "        pub fn new(step: u64) -> Self { Self { ticks: Cell::new(0), step } }\n"
                    "        pub fn advance(&self, n: u64) { *self.ticks += n * self.step; }\n"
                    "        pub fn now(&self) -> u64 { self.ticks.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = tick_cell::Clock::new(5); c.advance(2); c.advance(3); assert_eq!(c.now(), 25); }\n"
                ),
                "_oracle_gold": (
                    "mod tick_cell {\n"
                    "    use std::cell::Cell;\n"
                    "    pub struct Clock { ticks: Cell<u64>, step: u64 }\n"
                    "    impl Clock {\n"
                    "        pub fn new(step: u64) -> Self { Self { ticks: Cell::new(0), step } }\n"
                    "        pub fn advance(&self, n: u64) { self.ticks.set(self.ticks.get() + n * self.step); }\n"
                    "        pub fn now(&self) -> u64 { self.ticks.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = tick_cell::Clock::new(5); c.advance(2); c.advance(3); assert_eq!(c.now(), 25); }\n"
                ),
            },
            {
                "id": "v12_c1_f03_cell_set_t2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct BatchAcc { sum: Cell<i32>, floor: i32 }\n"
                    "impl BatchAcc {\n"
                    "    fn feed(&self, xs: &[i32]) {\n"
                    "        for &x in xs { if x >= self.floor { *self.sum += x; } }\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { self.sum.get() }\n"
                    "}\n"
                    "fn main() { let b = BatchAcc { sum: Cell::new(1), floor: 4 }; b.feed(&[2, 5, 7]); assert_eq!(b.read(), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct BatchAcc { sum: Cell<i32>, floor: i32 }\n"
                    "impl BatchAcc {\n"
                    "    fn feed(&self, xs: &[i32]) {\n"
                    "        for &x in xs { if x >= self.floor { self.sum.set(self.sum.get() + x); } }\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { self.sum.get() }\n"
                    "}\n"
                    "fn main() { let b = BatchAcc { sum: Cell::new(1), floor: 4 }; b.feed(&[2, 5, 7]); assert_eq!(b.read(), 13); }\n"
                ),
            },
            {
                "id": "v12_c1_f04_slice_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod wire_view {\n"
                    "    pub struct Chunk { tag: u16, tail: Vec<u16> }\n"
                    "    impl Chunk {\n"
                    "        pub fn new(tag: u16, tail: Vec<u16>) -> Self { Self { tag, tail } }\n"
                    "        pub fn tag_slice(&self) -> &[u16] { &self.tag }\n"
                    "        pub fn sum_all(&self) -> u16 { self.tag_slice().iter().sum::<u16>() + self.tail.iter().sum::<u16>() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = wire_view::Chunk::new(10, vec![3, 4]); assert_eq!(c.tag_slice(), &[10]); assert_eq!(c.sum_all(), 17); }\n"
                ),
                "_oracle_gold": (
                    "mod wire_view {\n"
                    "    pub struct Chunk { tag: u16, tail: Vec<u16> }\n"
                    "    impl Chunk {\n"
                    "        pub fn new(tag: u16, tail: Vec<u16>) -> Self { Self { tag, tail } }\n"
                    "        pub fn tag_slice(&self) -> &[u16] { std::slice::from_ref(&self.tag) }\n"
                    "        pub fn sum_all(&self) -> u16 { self.tag_slice().iter().sum::<u16>() + self.tail.iter().sum::<u16>() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = wire_view::Chunk::new(10, vec![3, 4]); assert_eq!(c.tag_slice(), &[10]); assert_eq!(c.sum_all(), 17); }\n"
                ),
            },
            {
                "id": "v12_c1_f04_slice_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct DefaultView { vals: Vec<i32>, default_val: i32 }\n"
                    "impl DefaultView {\n"
                    "    fn slice_or_default(&self) -> &[i32] {\n"
                    "        match self.vals.is_empty() { true => &self.default_val, false => &self.vals }\n"
                    "    }\n"
                    "    fn max_val(&self) -> i32 { self.slice_or_default().iter().copied().max().unwrap() }\n"
                    "}\n"
                    "fn main() { let a = DefaultView { vals: vec![], default_val: 9 }; let b = DefaultView { vals: vec![2, 7], default_val: 9 }; assert_eq!(a.max_val(), 9); assert_eq!(b.max_val(), 7); }\n"
                ),
                "_oracle_gold": (
                    "struct DefaultView { vals: Vec<i32>, default_val: i32 }\n"
                    "impl DefaultView {\n"
                    "    fn slice_or_default(&self) -> &[i32] {\n"
                    "        match self.vals.is_empty() { true => std::slice::from_ref(&self.default_val), false => &self.vals }\n"
                    "    }\n"
                    "    fn max_val(&self) -> i32 { self.slice_or_default().iter().copied().max().unwrap() }\n"
                    "}\n"
                    "fn main() { let a = DefaultView { vals: vec![], default_val: 9 }; let b = DefaultView { vals: vec![2, 7], default_val: 9 }; assert_eq!(a.max_val(), 9); assert_eq!(b.max_val(), 7); }\n"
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
                "id": "v12_c2_f05_btree_ord_d1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct EpochKey { epoch: u32, shard: u8, rev: u8 }\n"
                    "fn distinct_epochs(xs: &[(u32, u8, u8)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(epoch, shard, rev) in xs { s.insert(EpochKey { epoch, shard, rev }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(distinct_epochs(&[(1, 0, 1), (1, 0, 1), (2, 1, 0)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct EpochKey { epoch: u32, shard: u8, rev: u8 }\n"
                    "fn distinct_epochs(xs: &[(u32, u8, u8)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(epoch, shard, rev) in xs { s.insert(EpochKey { epoch, shard, rev }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(distinct_epochs(&[(1, 0, 1), (1, 0, 1), (2, 1, 0)]), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f05_btree_ord_d2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, Clone)]\n"
                    "enum Pri { Urgent, Normal, Idle }\n"
                    "fn first_task(xs: &[(Pri, &'static str)]) -> &'static str {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(ref p, nm) in xs { m.insert(p.clone(), nm); }\n"
                    "    *m.values().next().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_task(&[(Pri::Idle, \"z\"), (Pri::Urgent, \"a\")]), \"a\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "enum Pri { Urgent, Normal, Idle }\n"
                    "fn first_task(xs: &[(Pri, &'static str)]) -> &'static str {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(ref p, nm) in xs { m.insert(p.clone(), nm); }\n"
                    "    *m.values().next().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_task(&[(Pri::Idle, \"z\"), (Pri::Urgent, \"a\")]), \"a\"); }\n"
                ),
            },
            {
                "id": "v12_c2_f05_btree_ord_d3",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Stamp(u16, u16, u16);\n"
                    "fn earliest_score(xs: &[(u16, u16, u16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, c, v) in xs { m.insert(Stamp(a, b, c), v); }\n"
                    "    *m.values().next().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(earliest_score(&[(2, 0, 0, 9), (1, 5, 3, 4)]), 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Stamp(u16, u16, u16);\n"
                    "fn earliest_score(xs: &[(u16, u16, u16, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(a, b, c, v) in xs { m.insert(Stamp(a, b, c), v); }\n"
                    "    *m.values().next().unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(earliest_score(&[(2, 0, 0, 9), (1, 5, 3, 4)]), 4); }\n"
                ),
            },
            # --- Family 2.2: hashmap_hash_derive ---
            {
                "id": "v12_c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct NodeAddr { rack: u8, slot: u8, lane: u8 }\n"
                    "fn fetch_latency(rack: u8, slot: u8, lane: u8) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(NodeAddr { rack: 1, slot: 2, lane: 3 }, 45);\n"
                    "    *m.get(&NodeAddr { rack, slot, lane }).unwrap_or(&999)\n"
                    "}\n"
                    "fn main() { assert_eq!(fetch_latency(1, 2, 3), 45); assert_eq!(fetch_latency(0, 0, 0), 999); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct NodeAddr { rack: u8, slot: u8, lane: u8 }\n"
                    "fn fetch_latency(rack: u8, slot: u8, lane: u8) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(NodeAddr { rack: 1, slot: 2, lane: 3 }, 45);\n"
                    "    *m.get(&NodeAddr { rack, slot, lane }).unwrap_or(&999)\n"
                    "}\n"
                    "fn main() { assert_eq!(fetch_latency(1, 2, 3), 45); assert_eq!(fetch_latency(0, 0, 0), 999); }\n"
                ),
            },
            {
                "id": "v12_c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct PairKey { hi: u16, lo: u16 }\n"
                    "fn unique_pairs(xs: &[(u16, u16)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(hi, lo) in xs { s.insert(PairKey { hi, lo }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_pairs(&[(2, 3), (2, 3), (4, 5)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct PairKey { hi: u16, lo: u16 }\n"
                    "fn unique_pairs(xs: &[(u16, u16)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(hi, lo) in xs { s.insert(PairKey { hi, lo }); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_pairs(&[(2, 3), (2, 3), (4, 5)]), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "enum Channel { Tcp(u16), Udp(u16) }\n"
                    "fn channel_mtu(c: Channel) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(Channel::Tcp(443), 1500);\n"
                    "    m.insert(Channel::Udp(53), 512);\n"
                    "    *m.get(&c).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(channel_mtu(Channel::Tcp(443)), 1500); assert_eq!(channel_mtu(Channel::Udp(9)), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "enum Channel { Tcp(u16), Udp(u16) }\n"
                    "fn channel_mtu(c: Channel) -> u32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(Channel::Tcp(443), 1500);\n"
                    "    m.insert(Channel::Udp(53), 512);\n"
                    "    *m.get(&c).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(channel_mtu(Channel::Tcp(443)), 1500); assert_eq!(channel_mtu(Channel::Udp(9)), 0); }\n"
                ),
            },
            # --- Family 2.3: entry_deref_addassign ---
            {
                "id": "v12_c2_f07_entry_deref_d1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn score_letters(s: &str, bonus: u32) -> HashMap<char, u32> {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for ch in s.chars() { m.entry(ch).or_insert(bonus) += 2; }\n"
                    "    m\n"
                    "}\n"
                    "fn main() { let m = score_letters(\"aba\", 1); assert_eq!(m[&'a'], 5); assert_eq!(m[&'b'], 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn score_letters(s: &str, bonus: u32) -> HashMap<char, u32> {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for ch in s.chars() { *m.entry(ch).or_insert(bonus) += 2; }\n"
                    "    m\n"
                    "}\n"
                    "fn main() { let m = score_letters(\"aba\", 1); assert_eq!(m[&'a'], 5); assert_eq!(m[&'b'], 3); }\n"
                ),
            },
            {
                "id": "v12_c2_f07_entry_deref_d2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct BinCount { bins: BTreeMap<i32, usize>, stride: i32 }\n"
                    "impl BinCount {\n"
                    "    fn add(&mut self, x: i32) { self.bins.entry(x / self.stride).or_insert(0) += 1; }\n"
                    "}\n"
                    "fn main() { let mut b = BinCount { bins: BTreeMap::new(), stride: 10 }; b.add(12); b.add(18); b.add(25); assert_eq!(b.bins[&1], 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct BinCount { bins: BTreeMap<i32, usize>, stride: i32 }\n"
                    "impl BinCount {\n"
                    "    fn add(&mut self, x: i32) { *self.bins.entry(x / self.stride).or_insert(0) += 1; }\n"
                    "}\n"
                    "fn main() { let mut b = BinCount { bins: BTreeMap::new(), stride: 10 }; b.add(12); b.add(18); b.add(25); assert_eq!(b.bins[&1], 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f07_entry_deref_d3",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn sum_by_parity(xs: &[i32]) -> (i32, i32) {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &x in xs { m.entry(x % 2 == 0).or_insert(0) += x; }\n"
                    "    (*m.get(&true).unwrap_or(&0), *m.get(&false).unwrap_or(&0))\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_by_parity(&[1, 2, 3, 4]), (6, 4)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn sum_by_parity(xs: &[i32]) -> (i32, i32) {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &x in xs { *m.entry(x % 2 == 0).or_insert(0) += x; }\n"
                    "    (*m.get(&true).unwrap_or(&0), *m.get(&false).unwrap_or(&0))\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_by_parity(&[1, 2, 3, 4]), (6, 4)); }\n"
                ),
            },
            # --- Family 2.4: dyn_trait_sized_bound ---
            {
                "id": "v12_c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Metric {\n"
                    "    fn eval(&self, x: i32) -> i32;\n"
                    "    fn zero_metric() -> Self;\n"
                    "}\n"
                    "struct Offset(i32);\n"
                    "impl Metric for Offset {\n"
                    "    fn eval(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    fn zero_metric() -> Self { Offset(0) }\n"
                    "}\n"
                    "fn run_metric(m: &dyn Metric, x: i32, bias: i32) -> i32 { m.eval(x) + bias }\n"
                    "fn main() { let a = Offset(4); let z = Offset::zero_metric(); assert_eq!(run_metric(&a, 3, 1) + run_metric(&z, 3, 0), 11); }\n"
                ),
                "_oracle_gold": (
                    "trait Metric {\n"
                    "    fn eval(&self, x: i32) -> i32;\n"
                    "    fn zero_metric() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Offset(i32);\n"
                    "impl Metric for Offset {\n"
                    "    fn eval(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    fn zero_metric() -> Self { Offset(0) }\n"
                    "}\n"
                    "fn run_metric(m: &dyn Metric, x: i32, bias: i32) -> i32 { m.eval(x) + bias }\n"
                    "fn main() { let a = Offset(4); let z = Offset::zero_metric(); assert_eq!(run_metric(&a, 3, 1) + run_metric(&z, 3, 0), 11); }\n"
                ),
            },
            {
                "id": "v12_c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Matcher {\n"
                    "    fn matches(&self, ch: char) -> bool;\n"
                    "    fn any_match() -> Self;\n"
                    "}\n"
                    "struct Single(char);\n"
                    "impl Matcher for Single {\n"
                    "    fn matches(&self, ch: char) -> bool { ch == self.0 }\n"
                    "    fn any_match() -> Self { Single('*') }\n"
                    "}\n"
                    "fn count_matches(m: &dyn Matcher, s: &str) -> usize { s.chars().filter(|&c| m.matches(c)).count() }\n"
                    "fn main() { let m = Single('r'); let _a = Single::any_match(); assert_eq!(count_matches(&m, \"rust_r\"), 2); }\n"
                ),
                "_oracle_gold": (
                    "trait Matcher {\n"
                    "    fn matches(&self, ch: char) -> bool;\n"
                    "    fn any_match() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Single(char);\n"
                    "impl Matcher for Single {\n"
                    "    fn matches(&self, ch: char) -> bool { ch == self.0 }\n"
                    "    fn any_match() -> Self { Single('*') }\n"
                    "}\n"
                    "fn count_matches(m: &dyn Matcher, s: &str) -> usize { s.chars().filter(|&c| m.matches(c)).count() }\n"
                    "fn main() { let m = Single('r'); let _a = Single::any_match(); assert_eq!(count_matches(&m, \"rust_r\"), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait HashStep {\n"
                    "    fn step(&self, acc: u32) -> u32;\n"
                    "    fn seed(v: u32) -> Self;\n"
                    "}\n"
                    "struct XorStep(u32);\n"
                    "impl HashStep for XorStep {\n"
                    "    fn step(&self, acc: u32) -> u32 { acc ^ self.0 }\n"
                    "    fn seed(v: u32) -> Self { XorStep(v) }\n"
                    "}\n"
                    "fn fold_steps(steps: &[&dyn HashStep], init: u32) -> u32 { steps.iter().fold(init, |a, s| s.step(a)) }\n"
                    "fn main() { let s1 = XorStep::seed(3); let s2 = XorStep::seed(5); assert_eq!(fold_steps(&[&s1, &s2], 1), 7); }\n"
                ),
                "_oracle_gold": (
                    "trait HashStep {\n"
                    "    fn step(&self, acc: u32) -> u32;\n"
                    "    fn seed(v: u32) -> Self where Self: Sized;\n"
                    "}\n"
                    "struct XorStep(u32);\n"
                    "impl HashStep for XorStep {\n"
                    "    fn step(&self, acc: u32) -> u32 { acc ^ self.0 }\n"
                    "    fn seed(v: u32) -> Self { XorStep(v) }\n"
                    "}\n"
                    "fn fold_steps(steps: &[&dyn HashStep], init: u32) -> u32 { steps.iter().fold(init, |a, s| s.step(a)) }\n"
                    "fn main() { let s1 = XorStep::seed(3); let s2 = XorStep::seed(5); assert_eq!(fold_steps(&[&s1, &s2], 1), 7); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v12_c2_f05_btree_ord_gv1",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "struct BlockId(u32, u8);\n"
                    "fn unique_blocks(xs: &[(u32, u8)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(a, b) in xs { s.insert(BlockId(a, b)); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_blocks(&[(1, 1), (1, 1), (2, 0)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "struct BlockId(u32, u8);\n"
                    "fn unique_blocks(xs: &[(u32, u8)]) -> usize {\n"
                    "    let mut s = BTreeSet::new();\n"
                    "    for &(a, b) in xs { s.insert(BlockId(a, b)); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(unique_blocks(&[(1, 1), (1, 1), (2, 0)]), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f05_btree_ord_gv2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Ver { maj: u8, min: u8 }\n"
                    "fn latest_tag(xs: &[(u8, u8, &'static str)]) -> &'static str {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(maj, min, t) in xs { m.insert(Ver { maj, min }, t); }\n"
                    "    *m.values().next_back().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(latest_tag(&[(1, 2, \"old\"), (2, 0, \"new\")]), \"new\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Ver { maj: u8, min: u8 }\n"
                    "fn latest_tag(xs: &[(u8, u8, &'static str)]) -> &'static str {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(maj, min, t) in xs { m.insert(Ver { maj, min }, t); }\n"
                    "    *m.values().next_back().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(latest_tag(&[(1, 2, \"old\"), (2, 0, \"new\")]), \"new\"); }\n"
                ),
            },
            {
                "id": "v12_c2_f06_hashmap_hash_gv1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct CellCoord { r: i16, c: i16 }\n"
                    "fn get_cell(r: i16, c: i16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(CellCoord { r: 2, c: 3 }, 99);\n"
                    "    *m.get(&CellCoord { r, c }).unwrap_or(&-1)\n"
                    "}\n"
                    "fn main() { assert_eq!(get_cell(2, 3), 99); assert_eq!(get_cell(0, 0), -1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct CellCoord { r: i16, c: i16 }\n"
                    "fn get_cell(r: i16, c: i16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(CellCoord { r: 2, c: 3 }, 99);\n"
                    "    *m.get(&CellCoord { r, c }).unwrap_or(&-1)\n"
                    "}\n"
                    "fn main() { assert_eq!(get_cell(2, 3), 99); assert_eq!(get_cell(0, 0), -1); }\n"
                ),
            },
            {
                "id": "v12_c2_f06_hashmap_hash_gv2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq)]\n"
                    "struct Tag2(u8, u16);\n"
                    "fn dedup_tags(xs: &[(u8, u16)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b) in xs { s.insert(Tag2(a, b)); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(dedup_tags(&[(1, 2), (1, 2), (3, 4)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash)]\n"
                    "struct Tag2(u8, u16);\n"
                    "fn dedup_tags(xs: &[(u8, u16)]) -> usize {\n"
                    "    let mut s = HashSet::new();\n"
                    "    for &(a, b) in xs { s.insert(Tag2(a, b)); }\n"
                    "    s.len()\n"
                    "}\n"
                    "fn main() { assert_eq!(dedup_tags(&[(1, 2), (1, 2), (3, 4)]), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f07_entry_deref_gv1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn sum_len_by_first(words: &[&str]) -> usize {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for w in words { let k = w.chars().next().unwrap(); m.entry(k).or_insert(0) += w.len(); }\n"
                    "    *m.get(&'r').unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_len_by_first(&[\"rust\", \"run\", \"go\"]), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn sum_len_by_first(words: &[&str]) -> usize {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for w in words { let k = w.chars().next().unwrap(); *m.entry(k).or_insert(0) += w.len(); }\n"
                    "    *m.get(&'r').unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_len_by_first(&[\"rust\", \"run\", \"go\"]), 7); }\n"
                ),
            },
            {
                "id": "v12_c2_f07_entry_deref_gv2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct CounterMap { map: BTreeMap<u8, i32> }\n"
                    "impl CounterMap {\n"
                    "    fn inc(&mut self, k: u8, d: i32) { self.map.entry(k).or_insert(0) += d; }\n"
                    "}\n"
                    "fn main() { let mut c = CounterMap { map: BTreeMap::new() }; c.inc(4, 3); c.inc(4, 5); assert_eq!(c.map[&4], 8); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct CounterMap { map: BTreeMap<u8, i32> }\n"
                    "impl CounterMap {\n"
                    "    fn inc(&mut self, k: u8, d: i32) { *self.map.entry(k).or_insert(0) += d; }\n"
                    "}\n"
                    "fn main() { let mut c = CounterMap { map: BTreeMap::new() }; c.inc(4, 3); c.inc(4, 5); assert_eq!(c.map[&4], 8); }\n"
                ),
            },
            {
                "id": "v12_c2_f08_dyn_sized_gv1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Adder {\n"
                    "    fn add_to(&self, v: i32) -> i32;\n"
                    "    fn zero() -> Self;\n"
                    "}\n"
                    "struct Plus { step: i32, mult: i32 }\n"
                    "impl Adder for Plus {\n"
                    "    fn add_to(&self, v: i32) -> i32 { v * self.mult + self.step }\n"
                    "    fn zero() -> Self { Plus { step: 0, mult: 1 } }\n"
                    "}\n"
                    "fn run_add(a: &dyn Adder, v: i32) -> i32 { a.add_to(v) }\n"
                    "fn main() { let p = Plus { step: 6, mult: 2 }; let _z = Plus::zero(); assert_eq!(run_add(&p, 4), 14); }\n"
                ),
                "_oracle_gold": (
                    "trait Adder {\n"
                    "    fn add_to(&self, v: i32) -> i32;\n"
                    "    fn zero() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Plus { step: i32, mult: i32 }\n"
                    "impl Adder for Plus {\n"
                    "    fn add_to(&self, v: i32) -> i32 { v * self.mult + self.step }\n"
                    "    fn zero() -> Self { Plus { step: 0, mult: 1 } }\n"
                    "}\n"
                    "fn run_add(a: &dyn Adder, v: i32) -> i32 { a.add_to(v) }\n"
                    "fn main() { let p = Plus { step: 6, mult: 2 }; let _z = Plus::zero(); assert_eq!(run_add(&p, 4), 14); }\n"
                ),
            },
            {
                "id": "v12_c2_f08_dyn_sized_gv2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Codec {\n"
                    "    fn size_hint(&self) -> usize;\n"
                    "    fn empty() -> Self;\n"
                    "}\n"
                    "struct FixedBuf(usize);\n"
                    "impl Codec for FixedBuf {\n"
                    "    fn size_hint(&self) -> usize { self.0 }\n"
                    "    fn empty() -> Self { FixedBuf(0) }\n"
                    "}\n"
                    "fn total_hint(cs: &[&dyn Codec]) -> usize { cs.iter().map(|c| c.size_hint()).sum() }\n"
                    "fn main() { let a = FixedBuf(4); let b = FixedBuf::empty(); assert_eq!(total_hint(&[&a, &b]), 4); }\n"
                ),
                "_oracle_gold": (
                    "trait Codec {\n"
                    "    fn size_hint(&self) -> usize;\n"
                    "    fn empty() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct FixedBuf(usize);\n"
                    "impl Codec for FixedBuf {\n"
                    "    fn size_hint(&self) -> usize { self.0 }\n"
                    "    fn empty() -> Self { FixedBuf(0) }\n"
                    "}\n"
                    "fn total_hint(cs: &[&dyn Codec]) -> usize { cs.iter().map(|c| c.size_hint()).sum() }\n"
                    "fn main() { let a = FixedBuf(4); let b = FixedBuf::empty(); assert_eq!(total_hint(&[&a, &b]), 4); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v12_c2_f05_btree_ord_t1",
                "family": "btree_ord_derive",
                "buggy": (
                    "mod task_order {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, Clone)]\n"
                    "    pub struct Rank { level: u8, seq: u16 }\n"
                    "    pub struct Board { map: BTreeMap<Rank, u32> }\n"
                    "    impl Board {\n"
                    "        pub fn new() -> Self { Self { map: BTreeMap::new() } }\n"
                    "        pub fn put(&mut self, level: u8, seq: u16, v: u32) { self.map.insert(Rank { level, seq }, v); }\n"
                    "        pub fn top(&self) -> u32 { *self.map.values().next().unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = task_order::Board::new(); b.put(2, 1, 90); b.put(1, 5, 42); assert_eq!(b.top(), 42); }\n"
                ),
                "_oracle_gold": (
                    "mod task_order {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord, Clone)]\n"
                    "    pub struct Rank { level: u8, seq: u16 }\n"
                    "    pub struct Board { map: BTreeMap<Rank, u32> }\n"
                    "    impl Board {\n"
                    "        pub fn new() -> Self { Self { map: BTreeMap::new() } }\n"
                    "        pub fn put(&mut self, level: u8, seq: u16, v: u32) { self.map.insert(Rank { level, seq }, v); }\n"
                    "        pub fn top(&self) -> u32 { *self.map.values().next().unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = task_order::Board::new(); b.put(2, 1, 90); b.put(1, 5, 42); assert_eq!(b.top(), 42); }\n"
                ),
            },
            {
                "id": "v12_c2_f05_btree_ord_t2",
                "family": "btree_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, Debug)]\n"
                    "struct Tile { row: u16, col: u16 }\n"
                    "struct BoardSet { tiles: BTreeSet<Tile>, limit: usize }\n"
                    "impl BoardSet {\n"
                    "    fn add(&mut self, row: u16, col: u16) -> bool {\n"
                    "        if self.tiles.len() >= self.limit { return false; }\n"
                    "        self.tiles.insert(Tile { row, col })\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.tiles.len() }\n"
                    "}\n"
                    "fn main() { let mut b = BoardSet { tiles: BTreeSet::new(), limit: 3 }; assert!(b.add(0, 1)); assert!(!b.add(0, 1)); assert!(b.add(2, 3)); assert_eq!(b.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord, Debug)]\n"
                    "struct Tile { row: u16, col: u16 }\n"
                    "struct BoardSet { tiles: BTreeSet<Tile>, limit: usize }\n"
                    "impl BoardSet {\n"
                    "    fn add(&mut self, row: u16, col: u16) -> bool {\n"
                    "        if self.tiles.len() >= self.limit { return false; }\n"
                    "        self.tiles.insert(Tile { row, col })\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.tiles.len() }\n"
                    "}\n"
                    "fn main() { let mut b = BoardSet { tiles: BTreeSet::new(), limit: 3 }; assert!(b.add(0, 1)); assert!(!b.add(0, 1)); assert!(b.add(2, 3)); assert_eq!(b.len(), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod addr_cache {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq)]\n"
                    "    pub struct HostPort { ip: u32, port: u16 }\n"
                    "    pub struct Pool { weights: HashMap<HostPort, u32> }\n"
                    "    impl Pool {\n"
                    "        pub fn new() -> Self { Self { weights: HashMap::new() } }\n"
                    "        pub fn register(&mut self, ip: u32, port: u16, w: u32) { self.weights.insert(HostPort { ip, port }, w); }\n"
                    "        pub fn weight(&self, ip: u32, port: u16) -> u32 { *self.weights.get(&HostPort { ip, port }).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = addr_cache::Pool::new(); p.register(10, 80, 5); assert_eq!(p.weight(10, 80), 5); assert_eq!(p.weight(10, 81), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod addr_cache {\n"
                    "    use std::collections::HashMap;\n"
                    "    #[derive(PartialEq, Eq, Hash)]\n"
                    "    pub struct HostPort { ip: u32, port: u16 }\n"
                    "    pub struct Pool { weights: HashMap<HostPort, u32> }\n"
                    "    impl Pool {\n"
                    "        pub fn new() -> Self { Self { weights: HashMap::new() } }\n"
                    "        pub fn register(&mut self, ip: u32, port: u16, w: u32) { self.weights.insert(HostPort { ip, port }, w); }\n"
                    "        pub fn weight(&self, ip: u32, port: u16) -> u32 { *self.weights.get(&HostPort { ip, port }).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = addr_cache::Pool::new(); p.register(10, 80, 5); assert_eq!(p.weight(10, 80), 5); assert_eq!(p.weight(10, 81), 0); }\n"
                ),
            },
            {
                "id": "v12_c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Clone)]\n"
                    "enum EventKind { Read(u8), Write(u8) }\n"
                    "struct AuditSet { seen: HashSet<EventKind> }\n"
                    "impl AuditSet {\n"
                    "    fn observe(&mut self, e: EventKind) -> bool { self.seen.insert(e) }\n"
                    "    fn unique_count(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut a = AuditSet { seen: HashSet::new() }; assert!(a.observe(EventKind::Read(1))); assert!(!a.observe(EventKind::Read(1))); assert!(a.observe(EventKind::Write(1))); assert_eq!(a.unique_count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(PartialEq, Eq, Hash, Clone)]\n"
                    "enum EventKind { Read(u8), Write(u8) }\n"
                    "struct AuditSet { seen: HashSet<EventKind> }\n"
                    "impl AuditSet {\n"
                    "    fn observe(&mut self, e: EventKind) -> bool { self.seen.insert(e) }\n"
                    "    fn unique_count(&self) -> usize { self.seen.len() }\n"
                    "}\n"
                    "fn main() { let mut a = AuditSet { seen: HashSet::new() }; assert!(a.observe(EventKind::Read(1))); assert!(!a.observe(EventKind::Read(1))); assert!(a.observe(EventKind::Write(1))); assert_eq!(a.unique_count(), 2); }\n"
                ),
            },
            {
                "id": "v12_c2_f07_entry_deref_t1",
                "family": "entry_deref_addassign",
                "buggy": (
                    "mod metric_agg {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Agg { totals: HashMap<u8, i64>, bias: i64 }\n"
                    "    impl Agg {\n"
                    "        pub fn new(bias: i64) -> Self { Self { totals: HashMap::new(), bias } }\n"
                    "        pub fn add(&mut self, k: u8, v: i64) { self.totals.entry(k).or_insert(self.bias) += v; }\n"
                    "        pub fn get(&self, k: u8) -> i64 { *self.totals.get(&k).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = metric_agg::Agg::new(1); a.add(2, 4); a.add(2, 5); assert_eq!(a.get(2), 10); }\n"
                ),
                "_oracle_gold": (
                    "mod metric_agg {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub struct Agg { totals: HashMap<u8, i64>, bias: i64 }\n"
                    "    impl Agg {\n"
                    "        pub fn new(bias: i64) -> Self { Self { totals: HashMap::new(), bias } }\n"
                    "        pub fn add(&mut self, k: u8, v: i64) { *self.totals.entry(k).or_insert(self.bias) += v; }\n"
                    "        pub fn get(&self, k: u8) -> i64 { *self.totals.get(&k).unwrap_or(&0) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = metric_agg::Agg::new(1); a.add(2, 4); a.add(2, 5); assert_eq!(a.get(2), 10); }\n"
                ),
            },
            {
                "id": "v12_c2_f07_entry_deref_t2",
                "family": "entry_deref_addassign",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct FreqTbl { counts: BTreeMap<char, u32>, weight: u32 }\n"
                    "impl FreqTbl {\n"
                    "    fn ingest(&mut self, s: &str) {\n"
                    "        for ch in s.chars() { self.counts.entry(ch).or_insert(0) += self.weight; }\n"
                    "    }\n"
                    "    fn max_count(&self) -> u32 { self.counts.values().copied().max().unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut f = FreqTbl { counts: BTreeMap::new(), weight: 2 }; f.ingest(\"abaa\"); assert_eq!(f.max_count(), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct FreqTbl { counts: BTreeMap<char, u32>, weight: u32 }\n"
                    "impl FreqTbl {\n"
                    "    fn ingest(&mut self, s: &str) {\n"
                    "        for ch in s.chars() { *self.counts.entry(ch).or_insert(0) += self.weight; }\n"
                    "    }\n"
                    "    fn max_count(&self) -> u32 { self.counts.values().copied().max().unwrap_or(0) }\n"
                    "}\n"
                    "fn main() { let mut f = FreqTbl { counts: BTreeMap::new(), weight: 2 }; f.ingest(\"abaa\"); assert_eq!(f.max_count(), 6); }\n"
                ),
            },
            {
                "id": "v12_c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod calc_dyn {\n"
                    "    pub trait Rule {\n"
                    "        fn apply(&self, v: i32) -> i32;\n"
                    "        fn default_rule() -> Self;\n"
                    "    }\n"
                    "    pub struct AddK(pub i32);\n"
                    "    impl Rule for AddK {\n"
                    "        fn apply(&self, v: i32) -> i32 { v + self.0 }\n"
                    "        fn default_rule() -> Self { AddK(1) }\n"
                    "    }\n"
                    "    pub fn pipe(rules: &[&dyn Rule], x: i32) -> i32 { rules.iter().fold(x, |a, r| r.apply(a)) }\n"
                    "}\n"
                    "fn main() { use calc_dyn::{AddK, Rule}; let a = AddK::default_rule(); let b = AddK(5); assert_eq!(calc_dyn::pipe(&[&a, &b], 10), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod calc_dyn {\n"
                    "    pub trait Rule {\n"
                    "        fn apply(&self, v: i32) -> i32;\n"
                    "        fn default_rule() -> Self where Self: Sized;\n"
                    "    }\n"
                    "    pub struct AddK(pub i32);\n"
                    "    impl Rule for AddK {\n"
                    "        fn apply(&self, v: i32) -> i32 { v + self.0 }\n"
                    "        fn default_rule() -> Self { AddK(1) }\n"
                    "    }\n"
                    "    pub fn pipe(rules: &[&dyn Rule], x: i32) -> i32 { rules.iter().fold(x, |a, r| r.apply(a)) }\n"
                    "}\n"
                    "fn main() { use calc_dyn::{AddK, Rule}; let a = AddK::default_rule(); let b = AddK(5); assert_eq!(calc_dyn::pipe(&[&a, &b], 10), 16); }\n"
                ),
            },
            {
                "id": "v12_c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait WeightFn {\n"
                    "    fn weight(&self, n: u32) -> u32;\n"
                    "    fn baseline() -> Self;\n"
                    "}\n"
                    "struct Mul(u32);\n"
                    "impl WeightFn for Mul {\n"
                    "    fn weight(&self, n: u32) -> u32 { self.0 * n }\n"
                    "    fn baseline() -> Self { Mul(1) }\n"
                    "}\n"
                    "struct BoxRunner { f: Box<dyn WeightFn>, extra: u32 }\n"
                    "impl BoxRunner { fn score(&self, n: u32) -> u32 { self.f.weight(n) + self.extra } }\n"
                    "fn main() { let _b = Mul::baseline(); let r = BoxRunner { f: Box::new(Mul(3)), extra: 2 }; assert_eq!(r.score(4), 14); }\n"
                ),
                "_oracle_gold": (
                    "trait WeightFn {\n"
                    "    fn weight(&self, n: u32) -> u32;\n"
                    "    fn baseline() -> Self where Self: Sized;\n"
                    "}\n"
                    "struct Mul(u32);\n"
                    "impl WeightFn for Mul {\n"
                    "    fn weight(&self, n: u32) -> u32 { self.0 * n }\n"
                    "    fn baseline() -> Self { Mul(1) }\n"
                    "}\n"
                    "struct BoxRunner { f: Box<dyn WeightFn>, extra: u32 }\n"
                    "impl BoxRunner { fn score(&self, n: u32) -> u32 { self.f.weight(n) + self.extra } }\n"
                    "fn main() { let _b = Mul::baseline(); let r = BoxRunner { f: Box::new(Mul(3)), extra: 2 }; assert_eq!(r.score(4), 14); }\n"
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
                "id": "v12_c3_f09_mutex_d1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn add_odds(m: &Mutex<Vec<i32>>, xs: &[i32]) -> usize {\n"
                    "    for &x in xs { if x % 2 != 0 { m.push(x); } }\n"
                    "    m.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); assert_eq!(add_odds(&m, &[1, 2, 5, 6]), 2); assert_eq!(*m.lock().unwrap(), vec![1, 5]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn add_odds(m: &Mutex<Vec<i32>>, xs: &[i32]) -> usize {\n"
                    "    for &x in xs { if x % 2 != 0 { m.lock().unwrap().push(x); } }\n"
                    "    m.lock().unwrap().len()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(Vec::new()); assert_eq!(add_odds(&m, &[1, 2, 5, 6]), 2); assert_eq!(*m.lock().unwrap(), vec![1, 5]); }\n"
                ),
            },
            {
                "id": "v12_c3_f09_mutex_d2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SafeMax { best: Mutex<i32>, floor: i32 }\n"
                    "impl SafeMax {\n"
                    "    fn observe(&self, v: i32) {\n"
                    "        if v > self.floor && v > *self.best.lock().unwrap() { *self.best = v; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SafeMax { best: Mutex::new(0), floor: 5 }; s.observe(3); s.observe(9); assert_eq!(*s.best.lock().unwrap(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SafeMax { best: Mutex<i32>, floor: i32 }\n"
                    "impl SafeMax {\n"
                    "    fn observe(&self, v: i32) {\n"
                    "        if v > self.floor && v > *self.best.lock().unwrap() { *self.best.lock().unwrap() = v; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SafeMax { best: Mutex::new(0), floor: 5 }; s.observe(3); s.observe(9); assert_eq!(*s.best.lock().unwrap(), 9); }\n"
                ),
            },
            {
                "id": "v12_c3_f09_mutex_d3",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn add_all_sum(acc: &Mutex<i32>, xs: &[i32], k: i32) {\n"
                    "    for &x in xs { *acc += x * k; }\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(2); add_all_sum(&m, &[3, 4], 2); assert_eq!(*m.lock().unwrap(), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn add_all_sum(acc: &Mutex<i32>, xs: &[i32], k: i32) {\n"
                    "    for &x in xs { *acc.lock().unwrap() += x * k; }\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(2); add_all_sum(&m, &[3, 4], 2); assert_eq!(*m.lock().unwrap(), 16); }\n"
                ),
            },
            # --- Family 3.2: rwlock_write_mut ---
            {
                "id": "v12_c3_f10_rwlock_w_d1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn bump_ver(v: &RwLock<u32>, delta: u32) -> u32 {\n"
                    "    *v += delta;\n"
                    "    *v.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(1); assert_eq!(bump_ver(&r, 4), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn bump_ver(v: &RwLock<u32>, delta: u32) -> u32 {\n"
                    "    *v.write().unwrap() += delta;\n"
                    "    *v.read().unwrap()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(1); assert_eq!(bump_ver(&r, 4), 5); }\n"
                ),
            },
            {
                "id": "v12_c3_f10_rwlock_w_d2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct TagList { tags: RwLock<Vec<String>>, delim: char }\n"
                    "impl TagList {\n"
                    "    fn add_prefixed(&self, s: &str) { self.tags.push(format!(\"{}{}\", self.delim, s)); }\n"
                    "}\n"
                    "fn main() { let t = TagList { tags: RwLock::new(Vec::new()), delim: '@' }; t.add_prefixed(\"x\"); assert_eq!(*t.tags.read().unwrap(), vec![\"@x\"]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct TagList { tags: RwLock<Vec<String>>, delim: char }\n"
                    "impl TagList {\n"
                    "    fn add_prefixed(&self, s: &str) { self.tags.write().unwrap().push(format!(\"{}{}\", self.delim, s)); }\n"
                    "}\n"
                    "fn main() { let t = TagList { tags: RwLock::new(Vec::new()), delim: '@' }; t.add_prefixed(\"x\"); assert_eq!(*t.tags.read().unwrap(), vec![\"@x\"]); }\n"
                ),
            },
            {
                "id": "v12_c3_f10_rwlock_w_d3",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn clear_if_big(buf: &RwLock<Vec<u8>>, lim: usize) {\n"
                    "    if buf.read().unwrap().len() > lim { buf.clear(); }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 2, 3]); clear_if_big(&r, 2); assert!(r.read().unwrap().is_empty()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn clear_if_big(buf: &RwLock<Vec<u8>>, lim: usize) {\n"
                    "    if buf.read().unwrap().len() > lim { buf.write().unwrap().clear(); }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 2, 3]); clear_if_big(&r, 2); assert!(r.read().unwrap().is_empty()); }\n"
                ),
            },
            # --- Family 3.3: rwlock_read_get ---
            {
                "id": "v12_c3_f11_rwlock_r_d1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn count_even_rw(r: &RwLock<Vec<i32>>) -> usize {\n"
                    "    r.iter().filter(|&&x| x % 2 == 0).count()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![2, 3, 4, 8]); assert_eq!(count_even_rw(&r), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn count_even_rw(r: &RwLock<Vec<i32>>) -> usize {\n"
                    "    r.read().unwrap().iter().filter(|&&x| x % 2 == 0).count()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![2, 3, 4, 8]); assert_eq!(count_even_rw(&r), 3); }\n"
                ),
            },
            {
                "id": "v12_c3_f11_rwlock_r_d2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct BannerRw { txt: RwLock<String>, min_len: usize }\n"
                    "impl BannerRw {\n"
                    "    fn is_long(&self) -> bool { self.txt.len() >= self.min_len }\n"
                    "}\n"
                    "fn main() { let b = BannerRw { txt: RwLock::new(String::from(\"hello\")), min_len: 4 }; assert!(b.is_long()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct BannerRw { txt: RwLock<String>, min_len: usize }\n"
                    "impl BannerRw {\n"
                    "    fn is_long(&self) -> bool { self.txt.read().unwrap().len() >= self.min_len }\n"
                    "}\n"
                    "fn main() { let b = BannerRw { txt: RwLock::new(String::from(\"hello\")), min_len: 4 }; assert!(b.is_long()); }\n"
                ),
            },
            {
                "id": "v12_c3_f11_rwlock_r_d3",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn tail_sum(r: &RwLock<Vec<u32>>, k: usize) -> u32 {\n"
                    "    r.iter().rev().take(k).sum()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 5, 9, 10]); assert_eq!(tail_sum(&r, 2), 19); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn tail_sum(r: &RwLock<Vec<u32>>, k: usize) -> u32 {\n"
                    "    r.read().unwrap().iter().rev().take(k).sum()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 5, 9, 10]); assert_eq!(tail_sum(&r, 2), 19); }\n"
                ),
            },
            # --- Family 3.4: atomic_fetch_add ---
            {
                "id": "v12_c3_f12_atomic_add_d1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn sum_gt_atomic(ctr: &AtomicUsize, xs: &[usize], cut: usize) -> usize {\n"
                    "    for &x in xs { if x > cut { *ctr += x; } }\n"
                    "    ctr.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(1); assert_eq!(sum_gt_atomic(&c, &[2, 6, 3, 9], 4), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn sum_gt_atomic(ctr: &AtomicUsize, xs: &[usize], cut: usize) -> usize {\n"
                    "    for &x in xs { if x > cut { ctr.fetch_add(x, Ordering::Relaxed); } }\n"
                    "    ctr.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(1); assert_eq!(sum_gt_atomic(&c, &[2, 6, 3, 9], 4), 16); }\n"
                ),
            },
            {
                "id": "v12_c3_f12_atomic_add_d2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct OpsMeter { ops: AtomicUsize, scale: usize, bias: usize }\n"
                    "impl OpsMeter {\n"
                    "    fn tick(&self, n: usize) { *self.ops += n * self.scale + self.bias; }\n"
                    "}\n"
                    "fn main() { let m = OpsMeter { ops: AtomicUsize::new(0), scale: 3, bias: 1 }; m.tick(4); assert_eq!(m.ops.load(Ordering::Relaxed), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct OpsMeter { ops: AtomicUsize, scale: usize, bias: usize }\n"
                    "impl OpsMeter {\n"
                    "    fn tick(&self, n: usize) { self.ops.fetch_add(n * self.scale + self.bias, Ordering::Relaxed); }\n"
                    "}\n"
                    "fn main() { let m = OpsMeter { ops: AtomicUsize::new(0), scale: 3, bias: 1 }; m.tick(4); assert_eq!(m.ops.load(Ordering::Relaxed), 13); }\n"
                ),
            },
            {
                "id": "v12_c3_f12_atomic_add_d3",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn bump_if_flag(c: &AtomicUsize, ok: bool, amt: usize) -> usize {\n"
                    "    if ok { *c += amt; }\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(3); assert_eq!(bump_if_flag(&c, true, 7), 10); assert_eq!(bump_if_flag(&c, false, 9), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn bump_if_flag(c: &AtomicUsize, ok: bool, amt: usize) -> usize {\n"
                    "    if ok { c.fetch_add(amt, Ordering::SeqCst); }\n"
                    "    c.load(Ordering::SeqCst)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(3); assert_eq!(bump_if_flag(&c, true, 7), 10); assert_eq!(bump_if_flag(&c, false, 9), 10); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v12_c3_f09_mutex_gv1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct NoteMutex { log: Mutex<String>, sep: char }\n"
                    "impl NoteMutex {\n"
                    "    fn push_note(&self, s: &str) { self.log.push(self.sep); self.log.lock().unwrap().push_str(s); }\n"
                    "}\n"
                    "fn main() { let n = NoteMutex { log: Mutex::new(String::from(\"a\")), sep: '-' }; n.push_note(\"b\"); assert_eq!(*n.log.lock().unwrap(), \"a-b\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct NoteMutex { log: Mutex<String>, sep: char }\n"
                    "impl NoteMutex {\n"
                    "    fn push_note(&self, s: &str) { self.log.lock().unwrap().push(self.sep); self.log.lock().unwrap().push_str(s); }\n"
                    "}\n"
                    "fn main() { let n = NoteMutex { log: Mutex::new(String::from(\"a\")), sep: '-' }; n.push_note(\"b\"); assert_eq!(*n.log.lock().unwrap(), \"a-b\"); }\n"
                ),
            },
            {
                "id": "v12_c3_f09_mutex_gv2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn add_clamped_m(m: &Mutex<i32>, v: i32, hi: i32) -> i32 {\n"
                    "    *m += v.min(hi);\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(5); assert_eq!(add_clamped_m(&m, 9, 4), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn add_clamped_m(m: &Mutex<i32>, v: i32, hi: i32) -> i32 {\n"
                    "    *m.lock().unwrap() += v.min(hi);\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(5); assert_eq!(add_clamped_m(&m, 9, 4), 9); }\n"
                ),
            },
            {
                "id": "v12_c3_f10_rwlock_w_gv1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct ScoreRw { v: RwLock<i32>, mult: i32 }\n"
                    "impl ScoreRw {\n"
                    "    fn add_scaled(&self, x: i32) { *self.v += x * self.mult; }\n"
                    "}\n"
                    "fn main() { let s = ScoreRw { v: RwLock::new(3), mult: 4 }; s.add_scaled(2); assert_eq!(*s.v.read().unwrap(), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct ScoreRw { v: RwLock<i32>, mult: i32 }\n"
                    "impl ScoreRw {\n"
                    "    fn add_scaled(&self, x: i32) { *self.v.write().unwrap() += x * self.mult; }\n"
                    "}\n"
                    "fn main() { let s = ScoreRw { v: RwLock::new(3), mult: 4 }; s.add_scaled(2); assert_eq!(*s.v.read().unwrap(), 11); }\n"
                ),
            },
            {
                "id": "v12_c3_f10_rwlock_w_gv2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn push_if_pos(r: &RwLock<Vec<i32>>, x: i32) {\n"
                    "    if x > 0 { r.push(x); }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1]); push_if_pos(&r, 5); push_if_pos(&r, -2); assert_eq!(*r.read().unwrap(), vec![1, 5]); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn push_if_pos(r: &RwLock<Vec<i32>>, x: i32) {\n"
                    "    if x > 0 { r.write().unwrap().push(x); }\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1]); push_if_pos(&r, 5); push_if_pos(&r, -2); assert_eq!(*r.read().unwrap(), vec![1, 5]); }\n"
                ),
            },
            {
                "id": "v12_c3_f11_rwlock_r_gv1",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct NameRw { nm: RwLock<String>, pfx: &'static str }\n"
                    "impl NameRw {\n"
                    "    fn matches(&self) -> bool { self.nm.starts_with(self.pfx) }\n"
                    "}\n"
                    "fn main() { let n = NameRw { nm: RwLock::new(String::from(\"kf_12\")), pfx: \"kf_\" }; assert!(n.matches()); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct NameRw { nm: RwLock<String>, pfx: &'static str }\n"
                    "impl NameRw {\n"
                    "    fn matches(&self) -> bool { self.nm.read().unwrap().starts_with(self.pfx) }\n"
                    "}\n"
                    "fn main() { let n = NameRw { nm: RwLock::new(String::from(\"kf_12\")), pfx: \"kf_\" }; assert!(n.matches()); }\n"
                ),
            },
            {
                "id": "v12_c3_f11_rwlock_r_gv2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn min_val_rw(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    r.iter().copied().min().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![8, 3, 6]); assert_eq!(min_val_rw(&r), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn min_val_rw(r: &RwLock<Vec<i32>>) -> i32 {\n"
                    "    r.read().unwrap().iter().copied().min().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![8, 3, 6]); assert_eq!(min_val_rw(&r), 3); }\n"
                ),
            },
            {
                "id": "v12_c3_f12_atomic_add_gv1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct StepCtr { total: AtomicUsize, stride: usize, cap: usize }\n"
                    "impl StepCtr {\n"
                    "    fn step(&self, n: usize) { if n <= self.cap { *self.total += n * self.stride; } }\n"
                    "}\n"
                    "fn main() { let s = StepCtr { total: AtomicUsize::new(2), stride: 3, cap: 5 }; s.step(4); s.step(9); assert_eq!(s.total.load(Ordering::Relaxed), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct StepCtr { total: AtomicUsize, stride: usize, cap: usize }\n"
                    "impl StepCtr {\n"
                    "    fn step(&self, n: usize) { if n <= self.cap { self.total.fetch_add(n * self.stride, Ordering::Relaxed); } }\n"
                    "}\n"
                    "fn main() { let s = StepCtr { total: AtomicUsize::new(2), stride: 3, cap: 5 }; s.step(4); s.step(9); assert_eq!(s.total.load(Ordering::Relaxed), 14); }\n"
                ),
            },
            {
                "id": "v12_c3_f12_atomic_add_gv2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_lens(c: &AtomicUsize, words: &[&str]) -> usize {\n"
                    "    for w in words { *c += w.len(); }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(0); assert_eq!(add_lens(&c, &[\"rust\", \"ok\"]), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn add_lens(c: &AtomicUsize, words: &[&str]) -> usize {\n"
                    "    for w in words { c.fetch_add(w.len(), Ordering::Relaxed); }\n"
                    "    c.load(Ordering::Relaxed)\n"
                    "}\n"
                    "fn main() { let c = AtomicUsize::new(0); assert_eq!(add_lens(&c, &[\"rust\", \"ok\"]), 6); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v12_c3_f09_mutex_t1",
                "family": "mutex_lock_mut",
                "buggy": (
                    "mod mutex_pool {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Queue { xs: Mutex<Vec<i32>>, gain: i32 }\n"
                    "    impl Queue {\n"
                    "        pub fn new(gain: i32) -> Self { Self { xs: Mutex::new(Vec::new()), gain } }\n"
                    "        pub fn push_scaled(&self, x: i32) { self.xs.push(x * self.gain); }\n"
                    "        pub fn sum(&self) -> i32 { self.xs.lock().unwrap().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let q = mutex_pool::Queue::new(3); q.push_scaled(2); q.push_scaled(4); assert_eq!(q.sum(), 18); }\n"
                ),
                "_oracle_gold": (
                    "mod mutex_pool {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub struct Queue { xs: Mutex<Vec<i32>>, gain: i32 }\n"
                    "    impl Queue {\n"
                    "        pub fn new(gain: i32) -> Self { Self { xs: Mutex::new(Vec::new()), gain } }\n"
                    "        pub fn push_scaled(&self, x: i32) { self.xs.lock().unwrap().push(x * self.gain); }\n"
                    "        pub fn sum(&self) -> i32 { self.xs.lock().unwrap().iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let q = mutex_pool::Queue::new(3); q.push_scaled(2); q.push_scaled(4); assert_eq!(q.sum(), 18); }\n"
                ),
            },
            {
                "id": "v12_c3_f09_mutex_t2",
                "family": "mutex_lock_mut",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SafeLedger { bal: Mutex<i64>, bonus: i64 }\n"
                    "impl SafeLedger {\n"
                    "    fn apply_many(&self, amts: &[i64]) {\n"
                    "        for &a in amts { *self.bal += a + self.bonus; }\n"
                    "    }\n"
                    "    fn read(&self) -> i64 { *self.bal.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let l = SafeLedger { bal: Mutex::new(5), bonus: 1 }; l.apply_many(&[3, 4]); assert_eq!(l.read(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SafeLedger { bal: Mutex<i64>, bonus: i64 }\n"
                    "impl SafeLedger {\n"
                    "    fn apply_many(&self, amts: &[i64]) {\n"
                    "        for &a in amts { *self.bal.lock().unwrap() += a + self.bonus; }\n"
                    "    }\n"
                    "    fn read(&self) -> i64 { *self.bal.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let l = SafeLedger { bal: Mutex::new(5), bonus: 1 }; l.apply_many(&[3, 4]); assert_eq!(l.read(), 14); }\n"
                ),
            },
            {
                "id": "v12_c3_f10_rwlock_w_t1",
                "family": "rwlock_write_mut",
                "buggy": (
                    "mod rw_cfg {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Limit { val: RwLock<u32>, cap: u32 }\n"
                    "    impl Limit {\n"
                    "        pub fn new(init: u32, cap: u32) -> Self { Self { val: RwLock::new(init), cap } }\n"
                    "        pub fn bump(&self, d: u32) {\n"
                    "            let next = (*self.val.read().unwrap() + d).min(self.cap);\n"
                    "            *self.val = next;\n"
                    "        }\n"
                    "        pub fn get(&self) -> u32 { *self.val.read().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = rw_cfg::Limit::new(4, 10); l.bump(8); assert_eq!(l.get(), 10); }\n"
                ),
                "_oracle_gold": (
                    "mod rw_cfg {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Limit { val: RwLock<u32>, cap: u32 }\n"
                    "    impl Limit {\n"
                    "        pub fn new(init: u32, cap: u32) -> Self { Self { val: RwLock::new(init), cap } }\n"
                    "        pub fn bump(&self, d: u32) {\n"
                    "            let next = (*self.val.read().unwrap() + d).min(self.cap);\n"
                    "            *self.val.write().unwrap() = next;\n"
                    "        }\n"
                    "        pub fn get(&self) -> u32 { *self.val.read().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = rw_cfg::Limit::new(4, 10); l.bump(8); assert_eq!(l.get(), 10); }\n"
                ),
            },
            {
                "id": "v12_c3_f10_rwlock_w_t2",
                "family": "rwlock_write_mut",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct EventBuf { items: RwLock<Vec<i32>>, offset: i32 }\n"
                    "impl EventBuf {\n"
                    "    fn append_all(&self, xs: &[i32]) {\n"
                    "        for &x in xs { self.items.push(x + self.offset); }\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.items.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let e = EventBuf { items: RwLock::new(Vec::new()), offset: 1 }; e.append_all(&[2, 5, 8]); assert_eq!(e.len(), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct EventBuf { items: RwLock<Vec<i32>>, offset: i32 }\n"
                    "impl EventBuf {\n"
                    "    fn append_all(&self, xs: &[i32]) {\n"
                    "        for &x in xs { self.items.write().unwrap().push(x + self.offset); }\n"
                    "    }\n"
                    "    fn len(&self) -> usize { self.items.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let e = EventBuf { items: RwLock::new(Vec::new()), offset: 1 }; e.append_all(&[2, 5, 8]); assert_eq!(e.len(), 3); }\n"
                ),
            },
            {
                "id": "v12_c3_f11_rwlock_r_t1",
                "family": "rwlock_read_get",
                "buggy": (
                    "mod rw_stats {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Series { data: RwLock<Vec<i32>>, cut: i32 }\n"
                    "    impl Series {\n"
                    "        pub fn new(v: Vec<i32>, cut: i32) -> Self { Self { data: RwLock::new(v), cut } }\n"
                    "        pub fn push(&self, x: i32) { self.data.write().unwrap().push(x); }\n"
                    "        pub fn count_above(&self) -> usize { self.data.iter().filter(|&&v| v > self.cut).count() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = rw_stats::Series::new(vec![1, 6], 4); s.push(9); assert_eq!(s.count_above(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod rw_stats {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub struct Series { data: RwLock<Vec<i32>>, cut: i32 }\n"
                    "    impl Series {\n"
                    "        pub fn new(v: Vec<i32>, cut: i32) -> Self { Self { data: RwLock::new(v), cut } }\n"
                    "        pub fn push(&self, x: i32) { self.data.write().unwrap().push(x); }\n"
                    "        pub fn count_above(&self) -> usize { self.data.read().unwrap().iter().filter(|&&v| v > self.cut).count() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = rw_stats::Series::new(vec![1, 6], 4); s.push(9); assert_eq!(s.count_above(), 2); }\n"
                ),
            },
            {
                "id": "v12_c3_f11_rwlock_r_t2",
                "family": "rwlock_read_get",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct TextPool { text: RwLock<String>, needle: char }\n"
                    "impl TextPool {\n"
                    "    fn append(&self, s: &str) { self.text.write().unwrap().push_str(s); }\n"
                    "    fn occurrences(&self) -> usize { self.text.chars().filter(|&c| c == self.needle).count() }\n"
                    "}\n"
                    "fn main() { let t = TextPool { text: RwLock::new(String::from(\"a\")), needle: 'a' }; t.append(\"ba\"); assert_eq!(t.occurrences(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct TextPool { text: RwLock<String>, needle: char }\n"
                    "impl TextPool {\n"
                    "    fn append(&self, s: &str) { self.text.write().unwrap().push_str(s); }\n"
                    "    fn occurrences(&self) -> usize { self.text.read().unwrap().chars().filter(|&c| c == self.needle).count() }\n"
                    "}\n"
                    "fn main() { let t = TextPool { text: RwLock::new(String::from(\"a\")), needle: 'a' }; t.append(\"ba\"); assert_eq!(t.occurrences(), 2); }\n"
                ),
            },
            {
                "id": "v12_c3_f12_atomic_add_t1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "mod atomic_tally {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub struct Counter { hits: AtomicUsize, bias: usize }\n"
                    "    impl Counter {\n"
                    "        pub fn new(bias: usize) -> Self { Self { hits: AtomicUsize::new(0), bias } }\n"
                    "        pub fn record(&self, n: usize) { *self.hits += n + self.bias; }\n"
                    "        pub fn total(&self) -> usize { self.hits.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = atomic_tally::Counter::new(2); c.record(3); c.record(5); assert_eq!(c.total(), 12); }\n"
                ),
                "_oracle_gold": (
                    "mod atomic_tally {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub struct Counter { hits: AtomicUsize, bias: usize }\n"
                    "    impl Counter {\n"
                    "        pub fn new(bias: usize) -> Self { Self { hits: AtomicUsize::new(0), bias } }\n"
                    "        pub fn record(&self, n: usize) { self.hits.fetch_add(n + self.bias, Ordering::Relaxed); }\n"
                    "        pub fn total(&self) -> usize { self.hits.load(Ordering::Relaxed) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = atomic_tally::Counter::new(2); c.record(3); c.record(5); assert_eq!(c.total(), 12); }\n"
                ),
            },
            {
                "id": "v12_c3_f12_atomic_add_t2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct WorkMeter { units: AtomicUsize, cut: usize }\n"
                    "impl WorkMeter {\n"
                    "    fn record_big(&self, xs: &[usize]) {\n"
                    "        for &x in xs { if x >= self.cut { *self.units += x; } }\n"
                    "    }\n"
                    "    fn read(&self) -> usize { self.units.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let w = WorkMeter { units: AtomicUsize::new(2), cut: 5 }; w.record_big(&[2, 5, 7]); assert_eq!(w.read(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct WorkMeter { units: AtomicUsize, cut: usize }\n"
                    "impl WorkMeter {\n"
                    "    fn record_big(&self, xs: &[usize]) {\n"
                    "        for &x in xs { if x >= self.cut { self.units.fetch_add(x, Ordering::SeqCst); } }\n"
                    "    }\n"
                    "    fn read(&self) -> usize { self.units.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let w = WorkMeter { units: AtomicUsize::new(2), cut: 5 }; w.record_big(&[2, 5, 7]); assert_eq!(w.read(), 14); }\n"
                ),
            },
        ],
    },
}
